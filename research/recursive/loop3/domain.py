"""Polynomial strategy grammar and the trusted boundary around a public experiment."""
from collections import Counter
from hashlib import sha256
from pathlib import Path

from ..deductions.algebra import System, trace
from ..deductions.audit import equations, step
from ..integrals.audit import identity, kernel, symbols, word
from ..integrals.fields import digest, monomials, require
from ..integrals.solver import inputs, solve
from .bank import panel_data

HERE = Path(__file__).resolve().parent
SPEC = dict(type='polynomial-strategy-v1',
            atoms=['sparse', 'peel', 'reverse', 'short', 'complete', 'cancel'],
            tests=['quartic', 'linear', 'quadratic', 'low', 'dense', 'wide',
                   'balanced', 'mixed', 'even', 'few_top', 'pure', 'small'])
PROGRAMS = {'short': ('S',), 'complete': ('complete',), 'cancel': ('D', 'S')}
LIMIT = 20


def sources():
    paths = ('__init__.py', 'domain.py', 'bank.py', '../deductions/algebra.py',
             '../deductions/audit.py', '../deductions/bank.py', '../integrals/audit.py',
             '../integrals/fields.py', '../integrals/solver.py')
    return {k: sha256((HERE/k).read_bytes()).hexdigest() for k in paths}


def features(field, degree):
    sizes = list(map(len, field))
    support = [m for component in field for m in component]
    n = len(support)
    degrees = Counter(map(sum, support))
    top = degrees[max(degrees)]
    flags = dict(quartic=degree == 4, linear=degrees[1] > 0, quadratic=degrees[2] > 0,
                 low=min(degrees) < degree-1, dense=n >= 70, wide=max(sizes) >= 30,
                 balanced=max(sizes)-min(sizes) <= 3, mixed=sum(min(m) > 0 for m in support)*5 >= n,
                 even=n % 2 == 0, few_top=2*top < n,
                 pure=any(m.count(0) == 2 for m in support), small=n <= 54)
    return flags, n+len(flags)


def execute(name, field, terms):
    if name in PROGRAMS:
        return trace(PROGRAMS[name], System(field, terms))
    require(name in SPEC['atoms'], 'unsupported strategy')
    if name == 'reverse':
        return solve(field, terms[::-1], 'peel')
    return solve(field, terms, name)


def certificate(case):
    """Independent derivative and rank computation. No supplied answer is needed."""
    field = [symbols(p) for p in case['field']]
    terms = [word(t) for t in monomials(case['degree'])]
    nullity, _ = kernel(field, terms)
    return field, terms, nullity


def verify_answer(cert, result):
    field, terms, bound = cert
    if result['answer']:
        poly = identity(field, result['answer'])
        require(all(w in terms for w in poly), 'out of degree')
    else:
        require(bound == 0, 'unproved absence')


def deploy(library, key, case):
    """Run one selected solver. No labels, scores or training data are required."""
    require(library.spec == SPEC and not case.get('known'), 'wrong strategy or premises')
    field, terms = inputs(case)
    flags, inspect = features(field, case['degree'])
    name, depth = library.route(key, flags)
    result = execute(name, field, terms)
    verify_answer(certificate(case), result)
    work = result['work'] + (depth+inspect if depth else 0)
    return dict(strategy=name, decisions=depth, work=work, answer=result['answer'])


def measure(entry):
    case = entry['case']
    field, terms = inputs(case)
    cert = certificate(case)
    flag, inspect = features(field, case['degree'])
    require(cert[2] == int(bool(entry['witness'])), 'rank mismatch')
    if entry['witness']:
        verify_answer(cert, dict(answer=entry['witness']))
    original = equations(cert[0], cert[1])
    results, counts = {}, Counter()
    residual = None
    for name in SPEC['atoms']:
        result = execute(name, field, terms)
        verify_answer(cert, result)
        require(bool(result['answer']) == bool(entry['witness']), 'classification mismatch')
        if name in PROGRAMS:
            matrix, active = original, set(range(len(terms)))
            for op, tape in zip(PROGRAMS[name], result['tapes'], strict=True):
                matrix, active = step(matrix, active, op, tape, counts)
            if name == 'short':
                residual = dict(rows=len(matrix), variables=len(active))
        results[name] = result
    row = dict(features=flag, inspect=inspect, positive=bool(entry['witness']),
               cap=LIMIT*len(terms)**2, costs={k: v['work'] for k, v in results.items()},
               proof=digest([entry, results]), residual=residual)
    return dict(entry=entry, results=results, operations=counts['operations'], row=row)


def panel(seed, number, per_family=10):
    return [measure(e) for e in panel_data(seed, number, per_family)]


class Polynomial:
    spec = SPEC

    def __init__(self, per_family=2):
        require(type(per_family) is int and 1 <= per_family <= 10, 'invalid sampling rate')
        self.per_family = per_family
        self.version = digest([sources(), per_family])

    def observe(self, index, seed):
        return [m['row'] for m in panel(seed, 2*index-1, self.per_family)]
