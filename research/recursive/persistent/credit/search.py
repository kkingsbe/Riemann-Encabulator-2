"""Charge both sides of a matched comparison and deploy only in later generations."""
from collections import Counter
from random import Random

from ...discovery.independent import draws
from ..language.algebra import LIMIT, Vocabulary, rotate
from ..language.environment import CAP, ROUNDS, bill, seed
from ..language.search import BASE, KEEP, MUTANTS, initial, merit, mine, propose
from ..language.vm import apply, evaluate
from ..library import digest, encode, require
from .environment import ARMS, panel

SLOTS = 4
FLAT = Vocabulary()  # Never receives admissions.


def context(programs, best, proposal, rng):
    """Same insertion site, same length, same surviving suffix, one different span."""
    binding = proposal['occurrences'][0][2]
    word = [rotate(x, binding) for x in proposal['body']['expansion']]
    n = len(word)
    donor = rng.choice([j for j, p in enumerate(programs) if len(p) >= n])
    start = rng.randrange(len(programs[donor])-n+1)
    parent = programs[best]
    at = min(rng.randrange(len(parent)+1), LIMIT-n)
    return dict(parent=parent, at=at, word=word, binding=binding, donor=donor, start=start,
                copy=programs[donor][start:start+n])


def descendant(parent, at, word, tape, edit=True):
    child = (parent[:at]+word+parent[at:])[:LIMIT]
    if edit:
        other = [j for j in range(len(child)) if not at <= j < at+len(word)]
        rng = Random(tape)
        j = rng.choice(other)
        child[j] = (child[j]+rng.randint(1, 223)) % 224
    return child


def pair(plan, tape, edit=True):
    return [descendant(plan['parent'], plan['at'], plan[k], tape, edit)
            for k in ('word', 'copy')]


def effects(results):
    """Return the net additional successes, raw successes, gains and losses."""
    positive, control = [{i for i, _ in r['hits']} for r in results]
    return [len(positive)-len(control), len(positive), len(positive-control), len(control-positive)]


def combine(parts):
    return [[sum(column) for column in zip(*rows)] for rows in zip(*parts)]


def top(values, column):
    if values:
        i = max(range(len(values)), key=lambda j: values[j][column])
        if values[i][column] > 0:
            return i
    return None


def masks(values):
    picks = (top(values, 0), top(values, 1), 0, top(values, 2))
    return [0 if i is None else 1 << i for i in picks]


def select(code, values, g, tape):
    if not values:
        return None
    chosen = apply(code, masks(values), len(values), g-1, g-1, ROUNDS, draws(tape))
    return (chosen & -chosen).bit_length()-1 if chosen else None


def decision(arm, values, code, g, tape):
    if not values:
        return None
    if arm in ('M', 'F'):
        return 0
    if arm in ('I', 'H'):
        return top(values, 1)
    if arm == 'D':
        return top(values, 0)
    require(arm == 'R', 'unknown decision')
    return select(code, values, g, tape)


def challenge(lib, controller, history, rng, work):
    """Learn to predict the other half of a practice comparison, in both directions."""
    def reward(candidate):
        code = lib.expand(candidate)
        net = 0
        for g, halves, tape in history:
            for k in (0, 1):
                pick = select(code, halves[k], g, tape)
                if pick is not None:
                    net += halves[1-k][pick][0]
                work['meta'] += len(code)+4*len(halves[k])
        return net

    winner = controller
    high = previous = reward(controller)
    keys = list(lib.images)
    if keys:
        for i in range(8):
            call = [rng.choice(keys), rng.randrange(4)]
            trial = ([call] if i % 3 == 0 else
                     controller+[call] if i % 3 == 1 else [call]+controller)
            size = sum(1 if type(t) is int else len(lib.images[t[0]][0]) for t in trial)
            work['meta'] += size
            if size <= LIMIT:
                score = reward(trial)
                if score > high:
                    winner, high = trial, score
    return winner, previous, high


def trial(root, g, arm, plans, work):
    halves, logs = [], []
    tasks = panel(root, 'credit', g)
    for h in (0, 1):
        rows = tasks[3*h:3*h+3]
        tape = seed(root, g, 'offspring', h)
        programs = [p for plan in plans for p in pair(plan, tape, arm != 'I')]
        results = evaluate(programs, rows)
        work['comparisons'] += bill(programs, rows, results)
        work['edits'] += sum(map(len, programs))
        work['credit'] += 3*len(programs)
        halves.append([effects(results[j:j+2]) for j in range(0, len(results), 2)])
        logs.append(dict(rows=digest(rows), programs=programs, results=results))
    return halves, logs


def use(lib, grant, pool, root, g, j):
    """Two new mutations at the learned site, two on freshly chosen elite parents."""
    word = lib.expand([grant['call']])
    if j < 2:
        parent, at = grant['parent'], grant['at']
    else:
        rng = Random(seed(root, g, 'move', j))
        parent = rng.choice(pool)
        at = min(rng.randrange(len(parent)+1), LIMIT-len(word))
    return descendant(parent, at, word, seed(root, g, 'use', j))


def survivors(programs, results):
    ranked = sorted(range(len(programs)), key=lambda j: merit(results[j]))
    best = list(dict.fromkeys(tuple(programs[i]) for i in ranked))[:KEEP]
    return [list(p) for p in best+[best[0]]*(KEEP-len(best))]


def admit(lib, proposal, plan, work):
    body = proposal['body']
    key = digest(body)
    lib.admit(key, body)
    work['registration'] += len(encode(body))+4*len(body['expansion'])
    return dict(call=[key, plan['binding']], parent=plan['parent'], at=plan['at'])


class Search:
    def __init__(self, root, arm, cut=None):
        require(arm in ARMS, 'unknown arm')
        self.root, self.arm, self.cut = root, arm, cut
        self.lib = Vocabulary()
        self.controller = BASE.copy()
        self.pool = initial(root)
        self.history = []
        self.round = 0
        self.grant = None

    def step(self, *, override='policy'):
        self.round += 1
        root, g, arm, lib = self.root, self.round, self.arm, self.lib
        rows = panel(root, 'core', g)
        work = Counter()
        programs = self.pool.copy()
        for j in range(MUTANTS):
            rng = Random(seed(root, g, 'mutate', j))
            programs.append(propose(self.pool, FLAT, 'B', rng, work))
        for j in range(SLOTS):
            rng = Random(seed(root, g, 'probe', j))
            if self.grant:
                program = use(lib, self.grant, self.pool, root, g, j)
                work['expand'] += len(lib.images[self.grant['call'][0]][0])
                work['edits'] += len(program)
                programs.append(program)
            else:
                programs.append(propose(self.pool, FLAT, 'B', rng, work))
        results = evaluate(programs, rows)
        work['core'] = bill(programs, rows, results)
        proposals, plans, logs, halves = [], [], [], []
        if arm != 'B':
            available = mine(lib, programs, results, work)
            proposals = [b for b in available if len(b['body']['expansion']) <= 12][:SLOTS]
            best = min(range(len(programs)), key=lambda j: merit(results[j]))
            for b in proposals:
                width = len(b['body']['expansion'])
                plans.append(context(programs, best, b, Random(seed(root, g, 'plan', width))))
                work['context'] += 2*width+len(programs)
        before = self.controller
        tape = seed(root, g, 'controller')
        if plans and arm not in ('B', 'F'):
            halves, logs = trial(root, g, arm, plans, work)
        values = combine(halves) if halves else [[0]*4 for _ in plans]
        pick = decision(arm, values, lib.expand(before), g, tape)
        if override != 'policy':
            require(arm == 'M' and (override is None or type(override) is int
                    and 0 <= override < len(plans)), 'illegal foresight action')
            pick = override
        work['selection'] += len(plans)*4+(len(lib.expand(before)) if arm == 'R' else 0)
        # Ordinary mutations take all slots left over from the credit tournament.
        extra = []
        for j in range(len(plans) if logs else 0, SLOTS):
            rng = Random(seed(root, g, 'probe', j+SLOTS))
            extra.append(propose(self.pool, FLAT, 'B', rng, work))
        if extra:
            response = evaluate(extra, rows)
            work['extra'] = bill(extra, rows, response)
            programs.extend(extra)
            results.extend(response)
        work['rank'] += len(programs)*len(rows)
        pool = survivors(programs, results)
        admissions, grant = [], None
        if pick is not None:
            key = digest(proposals[pick]['body'])
            withdrawn = self.cut == [g, key]
            if not withdrawn:
                grant = admit(lib, proposals[pick], plans[pick], work)
            admissions.append(dict(index=pick, key=key, withdrawn=withdrawn))
        old = new = 0
        if arm == 'R' and halves:
            self.history.append((g, halves, tape))
            self.history = self.history[-ROUNDS:]
            self.controller, old, new = challenge(lib, before, self.history,
                                                  Random(seed(root, g, 'edit')), work)
        require(len(programs)*12+sum(len(h['programs'])*3 for h in logs) == 240, 'unequal trials')
        require(sum(work.values()) <= CAP, 'work cap')
        event = dict(generation=g, rows=digest(rows), programs=programs, results=results,
                     proposals=proposals, plans=plans, comparisons=logs, values=values, pick=pick,
                     before=before, after=self.controller, old=old, new=new,
                     used=self.grant, grant=grant, admissions=admissions, pool=pool,
                     vocabulary=digest(lib.export()), work=sum(work.values()), charges=dict(work))
        self.pool, self.grant = pool, grant
        return event
