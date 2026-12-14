"""Autonomous and counterfactual agendas. Decisions are functions of practice alone."""
from collections import Counter
from pathlib import Path
from random import Random

from .calculus import restore, verify
from .field import Field
from .research import propose, trial
from ..library import require, digest
from ..engine import commit, records

CYCLES = 10
PROBES = 60
LIMITS = dict(masks=1800, unify=400000, plans=40000, probes=PROBES, papers=CYCLES)
FIXED = ('rank', 'cover')
RANDOM = ('random', 'tournament')
CONTROLS = (*FIXED, 'focus', *RANDOM, 'stale')
ARMS = ('auto', *CONTROLS, 'frequency', 'flat', 'half')


def paper(p):
    return {'if':[list(pt) for pt in p['rule']], 'proof':p['proof']}


def priority(p):
    return -p['bid'], p['cost'], len(p['rule']), p['rule']


def forecast(plans, experience):
    # Calibrate the number of affected sites per unit of observed delay.
    # Virtual initial data stabilize the estimates when the first probes disagree.
    for p in plans:
        gained, seen = experience.get((len(p['rule']), p['cost']), (20, 40))
        p['bid'] = 100*p['estimate']*gained//seen


def choose_fixed(plans, field, book, history, method):
    # Commit every target and method before applying the first publication.
    ranked = sorted(range(len(plans)), key=lambda i:priority(plans[i]))
    masks = {i:trial(field, book, history, plans[i]) for i in ranked[:PROBES]}
    agenda, covered = [], 0
    results = [[i, mask.bit_count()] for i, mask in masks.items()]
    while masks and len(agenda) < CYCLES:
        pick = max(masks, key=lambda i:(masks[i] & ~covered).bit_count())
        sites = masks.pop(pick)
        if method == 'cover':
            covered |= sites
        agenda.append(pick)
        # Subsumed rules can no longer improve any future result.
        antecedent = set(plans[pick]['rule'])
        masks = {i:h for i, h in masks.items() if not antecedent.issubset(plans[i]['rule'])}
    return agenda, results


def lottery(plans, root, turn):
    # Sample questions uniformly, then one competing method for each.
    r = Random(digest([root, 'lottery', turn]))
    groups = {}
    for i, p in enumerate(plans):
        groups.setdefault(p['q'], []).append(i)
    order = list(groups)
    r.shuffle(order)
    return [r.choice(groups[g]) for g in order]


def curriculum(plans):
    """Commit ten topics in order of initial predicted benefit, allowing returns."""
    return [plans[i]['proof'][-1][0] for i in
            sorted(range(len(plans)), key=lambda i:priority(plans[i]))[:CYCLES]]


def reasons(row, method, schedule):
    """One explicit disposition for every plan that passed the structural filters."""
    selected = set(schedule if method in FIXED else [row['chosen']])
    tested = dict(row['tests'])
    best = max(tested.values(), default=0)
    result = []
    for q in row['questions']:
        codes = set()
        for *_, key in q['plans']:
            if type(key) is str:
                codes.add(key)
            elif key in selected:
                codes.add('scheduled')
            elif key in tested:
                if method in FIXED:
                    codes.add('outside initial portfolio')
                elif not tested[key]:
                    codes.add('no gain')
                elif tested[key] == best:
                    codes.add('tie lost')
                else:
                    codes.add('lower measured gain')
            elif method == 'focus' and q['goal'][0] != schedule[row['cycle']-1]:
                codes.add('outside fixed topic')
            elif method in RANDOM:
                codes.add('not sampled')
            elif method in FIXED:
                codes.add('below initial cutoff')
            else:
                codes.add('low forecast' if row['stop'].startswith('forecast') else 'probe limit')
        result.append(sorted(codes))
    return result


class Investigator:
    def __init__(self, data, method='auto', root=''):
        require(method in ARMS, 'unknown agenda')
        self.data, self.method, self.root = data, method, root
        self.field = Field(data['boards'])
        self.book = restore(data['axioms'], [])
        require(len(self.book) == 5 and len(set(self.book)) == 5, 'axiom budget')
        self.history, self.papers = [], []
        self.totals, self.scale = Counter(), {}
        self.frozen = self.reference = None
        self.schedule = []
        self.halt = False

    def charge(self, counts):
        self.totals.update(counts)
        require(all(0 <= self.totals[k] <= LIMITS[k] for k in self.totals), 'research cap')

    def investigate(self, plans, history):
        method = self.method
        turn = len(self.history)
        available = PROBES-self.totals['probes']
        if method in RANDOM:
            order = lottery(plans, self.root, turn)
        else:
            order = sorted(range(len(plans)), key=lambda i:priority(plans[i]))
        if method in ('random', 'frequency'):
            cap = 1
        elif method in ('tournament', 'flat', 'focus'):
            cap = PROBES//CYCLES
        else:
            # Preserve one experiment per remaining decision. When predictions
            # are poor, draw down the reserve for another competing direction.
            cap = min(12, available-(CYCLES-turn-1))
        trials, winner, best = [], None, -1
        stop = 'exhausted'
        if method == 'focus':
            order = [k for k in order if plans[k]['proof'][-1][0] == self.schedule[turn]]
            if not order:
                return None, [], 'committed question has no active proof'
        for index in order:
            p = plans[index]
            if len(trials) >= cap:
                stop = 'quota'
                break
            if (method in ('auto', 'stale', 'half') and len(trials) >= 2
                    and p['bid']*5 < best*400):
                stop = 'forecast below 80 percent of incumbent'
                break
            hits = trial(self.field, self.book, history, p, self.reference).bit_count()
            trials.append([index, hits])
            key = len(p['rule']), p['cost']
            gain, seen = self.scale.get(key, (20, 40))
            self.scale[key] = gain+hits, seen+p['estimate']
            if hits > best:
                winner, best = index, hits
        if best <= 0 and method not in RANDOM:
            return None, trials, 'no measured progress'
        return winner, trials, stop

    def step(self):
        require(not self.halt and len(self.history) < CYCLES, 'closed research run')
        turn, method = len(self.history), self.method
        row = dict(cycle=turn+1, receipt=None, questions=[], forecasts=[], tests=[],
                   schedule=[], chosen=None, paper=None)
        if method in FIXED and turn:
            pick, selected = self.schedule.pop(0)
            row.update(chosen=pick, stop='committed in cycle 1')
        else:
            history, questions, plans, counts = propose(self.field, self.book, self.frozen)
            self.charge(counts)
            if (method == 'stale' and not turn) or (method == 'half' and turn == CYCLES//2):
                self.frozen = history
                self.reference = self.book.copy()
            receipt = dict(reach=[x.bit_count() for x in history], hash=digest(history),
                           frozen_at=len(self.reference)-5 if self.reference else None)
            forecast(plans, {} if method in ('frequency', 'flat') else self.scale)
            row.update(receipt=receipt, questions=questions, work=counts,
                       forecasts=[[*p['signal'], p['bid']] for p in plans])
            if method in FIXED:
                agenda, tests = choose_fixed(plans, self.field, self.book, history, method)
                self.schedule = [(i, plans[i]) for i in agenda[1:]]
                pick = agenda[0] if agenda else None
                row.update(schedule=agenda, stop='initial ranking' if method == 'rank'
                           else 'initial marginal coverage')
            else:
                if method == 'focus' and not turn:
                    self.schedule = curriculum(plans)
                    row['schedule'] = self.schedule.copy()
                    if not self.schedule:
                        self.halt = True
                if self.halt:
                    pick, tests, row['stop'] = None, [], 'no initial targets'
                else:
                    pick, tests, row['stop'] = self.investigate(plans, history)
            self.charge(dict(probes=len(tests)))
            row.update(chosen=pick, tests=tests)
            outcomes = reasons(row, method, row['schedule'] if method in FIXED else self.schedule)
            for question, outcomes_here in zip(questions, outcomes, strict=True):
                question['reasons'] = outcomes_here
            selected = None if pick is None else plans[pick]
        if selected is not None:
            verify(self.book, selected['rule'], selected['proof'])
            self.book.append(selected['rule'])
            self.charge(dict(papers=1))
            row['paper'] = paper(selected)
            self.papers.append(row['paper'])
        elif method != 'focus':
            self.halt = True
        if method == 'focus' and turn+1 >= len(self.schedule):
            self.halt = True
        self.halt |= turn+1 == CYCLES or (method in FIXED and not self.schedule)
        row.update(total=dict(self.totals), done=self.halt)
        self.history.append(row)
        return row

    def run(self):
        while not self.halt:
            self.step()
        return self.history

    def export(self):
        return dict(axioms=self.data['axioms'], papers=self.papers.copy())


class Journal:
    """Append-only practice sessions with full replay on every restart."""
    @classmethod
    def start(cls, path, data, method='auto', root=''):
        path = Path(path)
        Investigator(data, method, root)
        path.mkdir(parents=True, exist_ok=False)
        commit(path, 0, None, dict(data=data, method=method, root=root))
        return cls(path)

    def __init__(self, path):
        self.path = Path(path)
        log = records(self.path)
        self.head, config = next(log)
        self.agent = Investigator(**config)
        for head, event in log:
            require(self.agent.step() == event, 'research decision changed')
            self.head = head

    def advance(self, steps):
        require(type(steps) is int and steps >= 0, 'invalid cycle count')
        for _ in range(steps):
            if self.agent.halt:
                break
            event = self.agent.step()
            self.head = commit(self.path, len(self.agent.history), self.head, event)
        return self.agent.export()
