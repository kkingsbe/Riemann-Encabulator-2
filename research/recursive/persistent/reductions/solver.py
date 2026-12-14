"""Use a learned equation as an extra premise, then lift and check the original polynomial."""
from collections import Counter
import json
from pathlib import Path

from ..library import Library, require
from ...deductions.algebra import System
from ...integrals.solver import inputs
from ...loop3.domain import SPEC, certificate, features, verify_answer
from .miner import walk

POLICY = json.loads((Path(__file__).parent/'policy.json').read_bytes())
LEGACY = Library.load(SPEC, POLICY)


def prepare(case):
    require(not case.get('known'), 'known integrals not supported')
    node = System(*inputs(case))
    initial, _ = node.sweep('S')
    return node, initial


def add_equations(system, rows):
    # Preserve all original equations. Short deductions are the only additions.
    index = max(system.rows, default=-1)+1
    for row in rows:
        require(1 <= len(row) <= 2 and row.keys() <= system.cols.keys(), 'invalid consequence')
        system.rows[index] = row.copy()
        for col in row:
            system.cols[col].add(index)
        system.cost += 2*len(row)
        index += 1


def finish(node, name):
    if name == 'complete' and node.rows:
        node.sweep('complete')
    answer, price = node.finish()
    return dict(answer=answer, work=node.cost+price)


def solve(case, book, *, mode='learned', prepared=None, cert=None):
    require(mode in ('learned', 'direct', 'none'), 'unknown solver')
    root, first = prepared or prepare(case)
    s = root.clone()
    flags, inspect = features(s.field, case['degree'])
    name, depth = LEGACY.route(POLICY['root'], flags)
    require(name in ('complete', 'short'), 'unexpected generation-eight strategy')
    s.cost += depth+inspect
    work, facts, pivots = Counter(), [], []
    if mode != 'none' and s.rows:
        facts = walk(s.rows, book, work, direct=mode == 'direct')
        short = [t.fact.row for t in facts if len(t.fact.row) <= 2]
        if short:
            add_equations(s, short)
            pivots, _ = s.sweep('S')
    s.cost += sum(work.values())
    remaining = len(s.cols)
    result = finish(s, name)
    verify_answer(cert or certificate(case), result)
    return dict(**result, strategy=name, before=len(root.cols), after=remaining,
                initial=first, extra=pivots, charges=dict(work),
                trace=[t.record() for t in facts])
