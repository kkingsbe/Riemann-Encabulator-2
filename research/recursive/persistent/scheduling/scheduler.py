"""Online selection of reusable, conditional elimination plans."""
from collections import Counter, defaultdict
from dataclasses import dataclass

from ..library import digest, encode, require
from .kernel import KIND, Program, learn
from .pivots import eliminate, prepare

ARMS = ('cold', 'always', 'fixed', 'capped', 'adaptive', 'direct', 'no_repair', 'no_inherit')
CAPACITY = 48
THRESHOLD = 90


def signature(case):
    # Three 6 x 6 x 6 grids. No coefficients, case tags or expected answers.
    mask = 0
    for i, f in enumerate(case['field']):
        for a, b, c, _ in f:
            require(0 <= a <= 5 and 0 <= b <= 5 and 0 <= c <= 5, 'field outside feature grid')
            mask |= 1 << (216*i+36*a+6*b+c)
    return mask


def band(sim):
    return next(x for x in (100, 96, 90, 80, 0) if sim >= x)


@dataclass
class Entry:
    program: Program
    anchor: int
    cold: int
    parent: str | None


class Scheduler:
    """Only observed costs and public features affect routing. All answers need checking."""

    def __init__(self, arm, coefficient, cut=None):
        require(arm in ARMS and coefficient == -1, 'bad scheduler')
        self.arm = arm
        self.coefficient = coefficient
        self.table = {}
        self.feedback = defaultdict(Counter)
        self.cut = cut
        self.events = 0

    def nearest(self, degree, mask, cost):
        best, score = None, -1
        for entry in reversed(self.table.values()):
            cost['lookup'] += 1
            if entry.program.degree != degree:
                continue
            ref = entry.anchor
            cost['lookup'] += 2*((max(ref, mask).bit_length()+63)//64)
            sim = 100*(ref & mask).bit_count()//(ref | mask).bit_count()
            if sim > score:
                best, score = entry, sim
            if sim == 100:
                break
        return best, score

    def choose(self, degree, sim):
        if sim < 0:
            return False
        if self.arm == 'always':
            return True
        if self.arm in ('fixed', 'capped'):
            return sim >= THRESHOLD
        cell = self.feedback[degree, band(sim)]
        if cell['trials'] < 2:
            # Explore borderline matches but never unrelated fields.
            return sim >= 80
        if cell['net'] > 0:
            return True
        # Retry every eighth declined opportunity, so early misses are reversible.
        cell['declines'] += 1
        return cell['declines'] % 8 == 0

    def remember(self, body, mask, cold, parent, cost):
        program = Program(body)
        key = program.key
        cost['register'] += len(encode(body)) + program.n
        if self.cut == [self.events, key]:
            return 'withdrawn'
        if key in self.table:
            return 'retained'
        if len(self.table) == CAPACITY:
            del self.table[next(iter(self.table))]
        self.table[key] = Entry(program, mask, cold, parent)
        return 'saved'

    def process(self, case):
        require(case.get('degree') in (4, 5) and not case.get('known'), 'unsupported task')
        self.events += 1
        if self.arm == 'cold':
            node, _ = prepare(case)
            rec = eliminate(node, (100, 'fresh', 'rare'))
            return dict(answer=rec['answer'], work=rec['work'], charges=rec['charges'],
                        event='cold', tape=rec['tape'], attempt=None, saved=None)
        cost = Counter(features=sum(map(len, case['field'])), decision=1)
        degree, mask = case['degree'], signature(case)
        require(mask, 'empty field')
        best, sim = self.nearest(degree, mask, cost)
        try_it = self.choose(degree, sim)
        attempt = None
        if try_it:
            capped = self.arm not in ('always', 'fixed')
            attempt = best.program.execute(case, self.coefficient, repair=self.arm != 'no_repair',
                                           ceiling=best.cold*3//4 if capped else None)
            cost['attempt'] = attempt['work']
        saved = None
        if attempt and attempt['answer'] is not None:
            tape, answer = [], attempt['answer']
            event = attempt['outcome']
            if attempt['successor'] and self.arm != 'no_inherit':
                body = attempt['successor']
                # Keep the old plan as a candidate. This does not change its proof.
                saved = self.remember(body, mask, best.cold, best.program.key, cost)
        else:
            event = 'fallback' if attempt else 'skip'
            result, body, price = learn(case, self.coefficient)
            cost['cold'] = result['work']
            cost['extract'] = price
            tape, answer = result['tape'], result['answer']
            if body:
                saved = self.remember(body, mask, result['work'], None, cost)
        if attempt and self.arm not in ('fixed', 'always', 'capped'):
            cell = self.feedback[degree, band(sim)]
            cell['trials'] += 1
            # Forecast four uses of compiled geometry. The receipt bills the full cost.
            cell['net'] -= attempt['work'] - 3*attempt['charges'].get('compile', 0)//4
            cost['feedback'] += 2
            if attempt['answer'] is not None:
                cell['net'] += best.cold - cost['register']
                cost['feedback'] += 1
        return dict(answer=answer, work=sum(cost.values()), charges=dict(cost), event=event,
                    tape=tape, attempt=attempt, saved=saved, similarity=sim,
                    proposal=digest(body) if saved else None)

    def export(self):
        return dict(type=KIND, plans=[dict(key=k, anchor=e.anchor, cold=e.cold, parent=e.parent,
                                degree=e.program.degree, steps=[[list(t), j] for t, j in e.program.steps])
                           for k, e in self.table.items()],
                    feedback=[[d, b, dict(cell)] for (d, b), cell in sorted(self.feedback.items())],
                    events=self.events)

    @classmethod
    def load(cls, doc, coefficient, arm='adaptive'):
        """Deploy without the warm geometry cache. A journal replay restores it too."""
        obj = cls(arm, coefficient)
        require(type(doc['events']) is int and doc['events'] >= 0 and
                len(doc['plans']) <= CAPACITY, 'malformed catalog')
        obj.events = doc['events']
        for item in doc['plans']:
            program = Program(dict(type=KIND, steps=item['steps'], degree=item['degree']))
            require(type(item['anchor']) is int and 0 < item['anchor'] < 1 << 648 and
                    type(item['cold']) is int and item['cold'] > 0 and
                    (item['parent'] is None or type(item['parent']) is str), 'invalid entry')
            obj.table[program.key] = Entry(program, item['anchor'], item['cold'], item['parent'])
        for d, b, counts in doc['feedback']:
            require(d in (4, 5) and b in (100, 96, 90, 80, 0)
                    and counts.keys() <= {'trials', 'declines', 'net'}
                    and all(type(v) is int for v in counts.values()), 'invalid feedback')
            obj.feedback[d, b] = Counter(counts)
        require(encode(obj.export()) == encode(doc), 'catalog mismatch')
        return obj
