"""Content-addressed operations on one type of coefficient system."""
from ..integrals.fields import digest, require
from .algebra import ATOMS

GUARDS = '*><'


def enabled(guard, remaining, initial):
    """Use the residual dimension. The caller never gets the planted answer."""
    require(guard in tuple(GUARDS) and 0 <= remaining <= initial, 'invalid branch')
    return remaining > 0 and (guard == '*' or (guard == '>') == (2*remaining > initial))


def extensions(prefix):
    return [prefix+g+op for g in GUARDS for op in ATOMS if op != prefix[-1]]


class Registry:
    """The same checker handles primitives, earlier winners and new candidates."""
    def __init__(self):
        self.records = {}
        self.names = {}
        for c in ATOMS:
            self.admit(c, ())

    def admit(self, rule, parents):
        parents = list(parents)
        if not parents:
            require(rule in tuple(ATOMS), 'unrecognized premise')
            code = rule
        else:
            require(len(parents) == 2 and rule in tuple(GUARDS) and
                    all(k in self.records for k in parents), 'invalid derivation')
            a, b = [self.expand(k) for k in parents]
            require(len(b) == 1 and a[-1] != b, 'append one distinct tactic')
            code = a+rule+b
        body = dict(type='equations-v1', rule=rule, parents=parents)
        key = digest(body)
        self.records[key] = body
        self.names[code] = key
        return key

    def expand(self, key):
        require(key in self.records and digest(self.records[key]) == key, 'absent or corrupt method')
        body = self.records[key]
        return body['rule'].join(self.expand(i) for i in body['parents']) if body['parents'] else body['rule']

    def propose(self, code):
        require(code in self.names, 'missing parent')
        for text in extensions(code):
            yield self.admit(text[-2], [self.names[code], self.names[text[-1]]])

    def withdraw(self, key):
        require(key in self.records and self.records[key]['parents'], 'withdraw derived rules only')
        removed = []
        for k, v in list(self.records.items()):
            if k == key or any(p not in self.records for p in v['parents']):
                removed.append([k, self.records.pop(k)])
        self.names = {name: k for name, k in self.names.items() if k in self.records}
        return removed

    def load(self, archive):
        for key, body in archive:
            require(body.get('type') == 'equations-v1' and digest(body) == key
                    and set(body) == {'rule', 'parents', 'type'}, 'invalid record')
            require(key == self.admit(body['rule'], body['parents']), 'replay binding')

    def apply(self, key, system):
        """Execute a loaded operation directly, without consulting a pilot ledger."""
        code = self.expand(key)
        node = system.clone()
        path = ''
        for i in range(0, len(code), 2):
            if i:
                node.cost += 1
                if not enabled(code[i-1], len(node.cols), len(node.terms)):
                    continue
            tape, _ = node.sweep(code[i])
            if tape:
                path += code[i]
        answer, terminal = node.finish()
        return dict(path=path, answer=answer, work=node.cost+terminal)


def build():
    reg = Registry()
    levels = [list(ATOMS)]
    for _ in range(3):
        levels.append([reg.expand(k) for name in levels[-1] for k in reg.propose(name)])
    return reg, levels
