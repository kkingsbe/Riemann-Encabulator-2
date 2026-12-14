"""Append checked views, then infer new operations and prove a conserved polynomial."""
import json
from pathlib import Path
from hashlib import sha256

from ..engine import commit, records
from ..library import digest, encode, require
from .checker import parse, verify_chain, verify_solution, verify_view
from .core import Exhausted, Meter, pack, unpack
from .discover import extend, flattened, induce, lift, peel, propose, solve

HERE = Path(__file__).resolve().parent
ARMS = ('raw', 'ordered', 'peel', 'seeds', 'one', 'flat', 'cold', 'recover', 'full')
BOUND = 4


def sources():
    files = ('__init__.py', 'core.py', 'checker.py', 'discover.py', 'engine.py',
             '../engine.py', '../library.py')
    return {p: sha256((HERE/p).read_bytes()).hexdigest() for p in files}


def receipt(meter, status, **data):
    return dict(status=status, work=meter.work, charges=dict(meter.partial), **data)


class Library:
    """A child is another system with the same signature and its own variables."""
    def __init__(self, source, meter):
        meter.phase = 'input'
        parse(source, meter)
        self.objects = [source]
        self.links = []
        self.head = digest(source)

    def admit(self, view, meter):
        verify_view(self.objects[-1], view, meter)
        row = dict(parent=self.head, **view)
        self.head = digest(row)
        self.links.append(row)
        self.objects.append(view['reduced'])

    def export(self):
        return dict(root=self.objects[0], links=self.links, head=self.head)

    @classmethod
    def load(cls, doc, meter):
        require(type(doc) is dict and set(doc) == {'root', 'links', 'head'}, 'archive')
        meter.phase = 'load'
        meter.pay(len(encode(doc)))
        lib = cls(doc['root'], meter)
        for row in doc['links']:
            require(set(row) == {'parent', 'features', 'reduced'} and row['parent'] == lib.head,
                    'broken dependency')
            lib.admit(dict(features=row['features'], reduced=row['reduced']), meter)
        require(doc['head'] == lib.head, 'changed archive')
        return lib

    def discover(self, meter):
        view = extend(self.objects[-1], meter)
        if view is None:
            return False
        self.admit(view, meter)
        return True

    def transfer(self, source, meter):
        """Re-synthesize every operator in the new problem. No calibration formula reuse."""
        require(source['arity'] == self.objects[0]['arity'], 'coordinate mismatch')
        result = Library(source, meter)
        for link in self.links:
            features = link['features']
            reduced, _ = induce(result.objects[-1], list(map(unpack, features)), meter)
            if reduced is None:
                return None
            result.admit(dict(features=features, reduced=reduced), meter)
        return result


def learn(calibration, mode, meter):
    lib = Library(calibration, meter)
    if mode == 'seeds':
        features = propose(calibration, meter)
        if 0 < len(features) < calibration['arity']:
            system, _ = induce(calibration, features, meter)
            if system:
                lib.admit(dict(features=list(map(pack, features)), reduced=system), meter)
    else:
        while lib.discover(meter):
            if mode == 'one':
                break
    archive = encode(lib.export())
    meter.phase = 'save'
    meter.pay(len(archive))
    # A fresh interpreter knows only the serialized definitions.
    return Library.load(json.loads(archive), meter)


def base_weights(lib):
    weights = [1]*lib.objects[0]['arity']
    for row in lib.links:
        weights = [max(sum(weights[i] for i in m) for m, _ in p) for p in row['features']]
    return weights


def solve_with(lib, meter, ordered=False):
    result = solve(lib.objects[-1], base_weights(lib), BOUND, meter, optimized=ordered)
    if not result:
        return None
    integrals = [pack(result)]
    for row in reversed(lib.links):
        result = lift(row, result, meter)
        integrals.insert(0, pack(result))
    # The new integral is itself an ordinary one-coordinate reduction. Each
    # operator on this representation is inferred from its exact action.
    if lib.links and lib.objects[-1]['arity'] > 1:
        reduced, _ = induce(lib.objects[-1], [unpack(integrals[-1])], meter)
        require(reduced is not None, 'unclosed invariant')
        lib.admit(dict(features=[integrals[-1]], reduced=reduced), meter)
        integrals.append([[[0], 1]])
    return dict(archive=lib.export(), integrals=integrals)


def audit_solution(source, package, meter):
    doc = package['archive']
    require(doc['root'] == source, 'wrong problem')
    chain = []
    head = digest(source)
    for link in doc['links']:
        require(link['parent'] == head, 'unbound solution')
        head = digest(link)
        chain.append(dict(features=link['features'], reduced=link['reduced']))
    require(head == doc['head'], 'solution head')
    require(len(package['integrals']) == len(chain)+1, 'incomplete lift')
    if chain:
        verify_chain(source, chain, package['integrals'], meter)
    # This independent check expands the answer in the original variables,
    # even when the cheaper compositional certificate would already suffice.
    verify_solution(source, package['integrals'][0], meter)
    return True


def experiment(calibration, question, mode, budget):
    require(mode in ARMS, 'unknown mode')
    meter = Meter(budget)
    data = {}
    try:
        if mode in ('raw', 'ordered', 'peel'):
            lib = Library(question, meter)
        elif mode == 'cold':
            lib = learn(question, mode, meter)
            data.update(learned=lib.export(), learning=meter.work)
        else:
            learned = learn(calibration, 'one' if mode == 'recover' else mode, meter)
            data.update(learned=learned.export(), learning=meter.work)
            lib = Library(question, meter) if mode == 'flat' else learned.transfer(question, meter)
            if lib is None:
                data['fallback'] = 'unsupported'
                lib = Library(question, meter)
            if mode == 'recover':
                while lib.discover(meter):
                    pass
        if mode in ('peel', 'flat'):
            p = (peel(question, BOUND, meter) if mode == 'peel' else
                 flattened(question, learned.links, base_weights(learned), BOUND, meter))
            result = dict(archive=lib.export(), integrals=[pack(p)]) if p else None
        else:
            result = solve_with(lib, meter, ordered=mode != 'raw')
        if result is None and (lib.links or mode == 'flat'):
            data['fallback'] = 'empty kernel in view'
            result = solve_with(Library(question, meter), meter, ordered=True)
        if result is None:
            return receipt(meter, 'no_kernel_in_view', **data)
        meter.phase = 'publish'
        meter.pay(len(encode(result)))
        audit_solution(question, result, meter)
        return receipt(meter, 'proved', solution=result, **data)
    except Exhausted:
        return receipt(meter, 'budget', stopped=meter.phase, **data)
    except ValueError as error:
        # Rejected proofs earn no credit. Keep the reason visible in the ledger.
        return receipt(meter, 'rejected', stopped=meter.phase, reason=str(error), **data)


class Journal:
    """A bounded sequence of discoveries with checked re-entry after restart."""
    @classmethod
    def start(cls, path, source):
        path = Path(path)
        initial = dict(format=7, interpreter=digest(sources()), problem=source)
        Library(source, Meter(10**8))
        path.mkdir(exist_ok=False, parents=True)
        commit(path, 0, None, initial)
        return cls(path)

    def __init__(self, path):
        self.path = Path(path)
        log = records(self.path)
        self.head, initial = next(log)
        require(initial['format'] == 7 and initial['interpreter'] == digest(sources()), 'source drift')
        self.lib = Library(initial['problem'], Meter(10**8))
        for key, entry in log:
            expected = self.plan(entry['budget'])
            require(expected is not None and encode(expected) == encode(entry), 'invalid discovery')
            self.lib.admit(entry['view'], Meter(entry['budget']))
            self.head = key

    def plan(self, budget):
        meter = Meter(budget)
        view = extend(self.lib.objects[-1], meter)
        if view:
            verify_view(self.lib.objects[-1], view, meter)
            return dict(budget=budget, work=meter.work, view=view)

    def step(self, budget):
        entry = self.plan(budget)
        if not entry:
            return False
        key = commit(self.path, len(self.lib.links)+1, self.head, entry)
        self.lib.admit(entry['view'], Meter(budget))
        self.head = key
        return True
