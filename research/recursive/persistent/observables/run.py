"""Discover, persist, transfer and independently check polynomial operators."""
import argparse
import json
from pathlib import Path

from ..language.study import entries, read, write
from ..library import digest, require
from .core import Meter
from .engine import Journal, Library, audit_solution, solve_with
from .study import BUDGET, OUT


def solve(archive, problem, budget):
    meter = Meter(budget)
    learned = Library.load(archive, meter)
    projected = learned.transfer(problem, meter)
    require(projected is not None, 'operations do not close in these coordinates')
    package = solve_with(projected, meter, ordered=True)
    require(package is not None, 'no invariant in this bounded search')
    audit_solution(problem, package, meter)
    return package


def example(out):
    folder = OUT/'assessment'
    for lib, case in zip(entries(folder/'libraries.jsonl.gz'), entries(folder/'proofs.jsonl.gz'),
                         strict=True):
        if lib['kind'] == 'tandem':
            out.mkdir(parents=True, exist_ok=False)
            package = case['results']['full']['solution']
            write(out/'calibration.json', lib['learned']['root'])
            write(out/'library.json', lib['learned'])
            write(out/'question.json', case['question'])
            write(out/'solution.json', package)
            write(out/'operators.json', package['archive'])
            write(out/'invariant.json', package['integrals'][0])
            return dict(example=case['root'], proof=digest(package))
    raise ValueError('missing tandem record')


def main():
    p = argparse.ArgumentParser(description=__doc__)
    cmds = p.add_subparsers(dest='command', required=True)
    for name in ('start', 'resume', 'verify', 'export', 'solve', 'check', 'example'):
        cmd = cmds.add_parser(name)
        cmd.add_argument('path', type=Path, help='journal, library or example directory')
        if name in ('start', 'solve', 'check'):
            cmd.add_argument('problem', type=Path)
        if name in ('export', 'solve'):
            cmd.add_argument('output', type=Path)
        if name in ('start', 'resume'):
            cmd.add_argument('--steps', type=int, default=1)
        if name in ('start', 'resume', 'solve', 'check'):
            cmd.add_argument('--budget', type=int, default=BUDGET)
    a = p.parse_args()
    if a.command == 'example':
        print(json.dumps(example(a.path)))
        return
    if a.command == 'solve':
        package = solve(read(a.path), read(a.problem), a.budget)
        write(a.output, package)
        print(json.dumps(dict(terms=len(package['integrals'][0]), proof=digest(package))))
        return
    if a.command == 'check':
        package = read(a.path)
        problem = read(a.problem)
        meter = Meter(a.budget)
        Library.load(package['archive'], meter)
        audit_solution(problem, package, meter)
        print(json.dumps(dict(verified=digest(package), work=meter.work)))
        return
    if a.command == 'start':
        job = Journal.start(a.path, read(a.problem))
    else:
        job = Journal(a.path)
    if a.command in ('start', 'resume'):
        require(a.steps > 0, 'positive number of steps')
        for _ in range(a.steps):
            if not job.step(a.budget):
                break
    if a.command == 'export':
        write(a.output, job.lib.export())
    print(json.dumps(dict(head=job.head, arities=[v['arity'] for v in job.lib.objects])))


if __name__ == '__main__':
    main()
