"""A typed, content-addressed DAG of total strategies. No executable payloads."""
from hashlib import sha256
import json


def require(condition, message):
    if not condition:
        raise ValueError(message)


def encode(obj):
    return (json.dumps(obj, separators=(',', ':'), sort_keys=True, allow_nan=False)+'\n').encode()


def digest(obj):
    return sha256(encode(obj)).hexdigest()


class Library:
    """Every internal node selects between two methods of its own type."""

    def __init__(self, spec):
        self.spec = spec
        self.records, self.sizes, self.depths = {}, {}, {}
        self.atoms = {}
        rules = spec['atoms'] + spec['tests']
        require(len(set(rules)) == len(rules) and len(spec['atoms']) >= 2
                and spec['tests'] and all(type(s) is str and s for s in rules), 'bad grammar')
        for rule in spec['atoms']:
            self.atoms[rule] = self._add(self._body(rule, []))

    def _body(self, rule, parents):
        return dict(type=self.spec['type'], rule=rule, parents=parents)

    def binary(self, test, left, right):
        require(test in self.spec['tests'] and left != right and
                left in self.records and right in self.records, 'invalid composition')
        return self._body(test, [left, right])

    def _add(self, body):
        key = digest(body)
        self.records[key] = body
        self.depths[key] = 1 + max((self.depths[p] for p in body['parents']), default=0)
        self.sizes[key] = 1 + sum(self.sizes[p] for p in body['parents'])
        return key

    def admit(self, key, body):
        require(key == digest(body) and key not in self.records, 'changed or duplicate method')
        parents = body.get('parents')
        require(type(parents) is list and len(parents) == 2 and
                body == self.binary(body['rule'], *parents), 'method type or ancestry')
        return self._add(self._body(body['rule'], parents.copy()))

    def export(self, key):
        """Minimal, parent-first portable closure. Primitives belong to the verifier."""
        require(key in self.records, 'unknown method')
        needed = {key}
        out = []
        for k, body in reversed(self.records.items()):
            if k in needed:
                require(digest(body) == k, 'changed record')
                if body['parents']:
                    needed.update(body['parents'])
                    out.append([k, self._body(body['rule'], body['parents'].copy())])
        return dict(grammar=digest(self.spec), root=key, nodes=out[::-1])

    @classmethod
    def load(cls, spec, archive):
        require(archive['grammar'] == digest(spec), 'grammar mismatch')
        fresh = cls(spec)
        for key, body in archive['nodes']:
            fresh.admit(key, body)
        require(fresh.export(archive['root']) == archive, 'unreachable or reordered methods')
        return fresh

    def withdraw(self, key):
        """Remove the exact dependency closure. A restored branch reloads its original log."""
        require(key in self.records and self.records[key]['parents'], 'derived method required')
        removed = []
        for k, body in list(self.records.items()):
            if k == key or any(p not in self.records for p in body['parents']):
                removed.append(k)
                del self.records[k], self.sizes[k], self.depths[k]
        return removed

    def route(self, key, features):
        """Only public features are visible to a deployed method."""
        steps = 0
        while True:
            node = self.records[key]
            require(digest(node) == key, 'changed record')
            rule, parents = node['rule'], node['parents']
            if not parents:
                return rule, steps
            flag = features[rule]
            require(type(flag) is bool, 'non-boolean observation')
            key = parents[0 if flag else 1]
            steps += 1
