"""Typed conditional checks. A guard can veto a trial, never decide the problem."""
from ..library import digest, encode, require
from ...integrals.fields import monomials

KIND = 'dependent-row-watch-v1'


def extend(degree, parent, previous, position):
    """The new rule runs the previous tests and one more test of the same kind."""
    require(type(degree) is int and degree in (4, 5) and type(position) is int
            and 0 <= position < len(monomials(degree))-1, 'invalid guard position')
    require((previous is None and parent is None) or
            (parent == digest(previous) and previous['degree'] == degree), 'bad guard premise')
    positions = previous['positions'] if previous else []
    require(position not in positions, 'duplicate observation')
    return dict(type=KIND, degree=degree, parent=parent, added=position,
                positions=sorted(positions+[position]))


class Guards:
    """Position numbers generalize across plans. Every firing needs a fresh proof."""
    def __init__(self):
        self.records, self.latest = {}, {}

    def current(self, degree):
        key = self.latest.get(degree)
        return key, self.records.get(key)

    def admit(self, degree, position, cost, suppress=False):
        parent, previous = self.current(degree)
        if previous and position in previous['positions']:
            return None
        body = extend(degree, parent, previous, position)
        key = digest(body)
        cost['synthesis'] += len(body['positions'])+len(encode(body))
        if not suppress:
            self.records[key] = body
            self.latest[degree] = key
        return dict(key=key, body=body, withdrawn=suppress)

    def export(self):
        return [[k, dict(b, positions=b['positions'].copy())] for k, b in self.records.items()]

    @classmethod
    def load(cls, records):
        obj = cls()
        for k, b in records:
            result = obj.admit(b['degree'], b['added'], {'synthesis': 0})
            require(result and result['key'] == k and encode(result['body']) == encode(b),
                    'invalid guard')
        return obj


class Remedies:
    """When that plan loses that row again, try the most recent proven replacement."""
    def __init__(self):
        self.items, self.latest = {}, {}

    def propose(self, plan, pos, cost):
        cost['remedy_lookup'] += 1
        key = self.latest.get((plan, pos))
        return (key, tuple(self.items[key]['equation'])) if key else (None, None)

    def learn(self, plan, pos, equation, cost, suppress=False):
        require(type(plan) is str and len(plan) == 64 and
                type(pos) is int and 0 <= pos < 54 and len(equation) == 3 and
                all(type(x) is int and x >= 0 for x in equation), 'bad remedy')
        parent = self.latest.get((plan, pos))
        if parent and self.items[parent]['equation'] == list(equation):
            return None
        body = dict(type='replace-dependent-row-v1', plan=plan, position=pos,
                    equation=list(equation), parent=parent)
        key = digest(body)
        cost['synthesis'] += len(encode(body))
        if not suppress:
            self.items[key] = body
            self.latest[plan, pos] = key
        return dict(key=key, body=body, withdrawn=suppress)

    def export(self):
        return [[k, dict(b, equation=b['equation'].copy())] for k, b in self.items.items()]

    @classmethod
    def load(cls, data):
        obj = cls()
        for k, b in data:
            a = obj.learn(b['plan'], b['position'], b['equation'], {'synthesis': 0})
            require(a and a['key'] == k and encode(a['body']) == encode(b), 'invalid remedy')
        return obj
