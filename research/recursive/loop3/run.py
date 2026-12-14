"""Operate a local journal. Every command works without a network or extra dependencies."""
import argparse
import json
from pathlib import Path
import secrets

from ..persistent.engine import Engine, records, settings
from ..persistent.library import Library, encode, require
from .domain import Polynomial, SPEC, deploy


def positive(s):
    n = int(s)
    if n < 1:
        raise argparse.ArgumentTypeError('positive integer required')
    return n


def open_run(path, verify=False):
    _, header = next(records(path))
    return Engine(path, Polynomial(header['config']['examples']//4), verify=verify)


def advance(engine, count):
    for row in engine.run(count):
        print(json.dumps(dict(round=row['generation'], evaluated=row['evaluated'],
                              admissions=len(row['admitted']), best=row['best'],
                              work=row['cost']['total'])), flush=True)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='action', required=True)
    commands = {}
    for action in ('start', 'resume', 'status', 'verify', 'fork', 'export', 'solve'):
        commands[action] = p = sub.add_parser(action)
        if action != 'solve':
            p.add_argument('path', type=Path)
        if action in ('start', 'resume'):
            p.add_argument('--steps', type=positive, default=1)
    start = commands['start']
    start.add_argument('--seed')
    start.add_argument('--sample', type=int, default=2, choices=range(1, 11),
                       help='fields per family')
    start.add_argument('--proposals', type=positive, default=300)
    start.add_argument('--nodes', type=positive, default=127)
    start.add_argument('--keep', type=positive, default=6)
    start.add_argument('--arm', choices=['recursive', 'flat', 'random'], default='recursive')
    fork = commands['fork']
    fork.add_argument('destination', type=Path)
    group = fork.add_mutually_exclusive_group()
    group.add_argument('--remove', nargs=2, metavar=('ROUND', 'KEY'))
    group.add_argument('--arm', choices=['recursive', 'flat', 'random'])
    export = commands['export']
    export.add_argument('destination', type=Path)
    export.add_argument('--key', help='defaults to the last development winner')
    solve = commands['solve']
    solve.add_argument('method', type=Path)
    solve.add_argument('case', type=Path)
    args = parser.parse_args(argv)
    if args.action == 'solve':
        doc = json.loads(args.method.read_bytes())
        lib = Library.load(SPEC, doc)
        result = deploy(lib, doc['root'], json.loads(args.case.read_bytes()))
        print(json.dumps(result))
        return
    if args.action == 'start':
        config = settings(args.seed or secrets.token_hex(16), arm=args.arm, keep=args.keep,
                          proposals=args.proposals, nodes=args.nodes, examples=4*args.sample)
        engine = Engine.start(args.path, Polynomial(args.sample), config)
        advance(engine, args.steps)
    else:
        engine = open_run(args.path, verify=args.action in ('verify', 'export'))
        if args.action == 'resume':
            advance(engine, args.steps)
        elif args.action == 'fork':
            cut = [int(args.remove[0]), args.remove[1]] if args.remove else None
            engine = engine.fork(args.destination, cut=cut, arm=args.arm)
        elif args.action == 'export':
            require(engine.history or args.key, 'no completed generation')
            key = args.key or engine.history[-1]['best']['key']
            doc = engine.lib.export(key)
            Library.load(SPEC, doc)
            with args.destination.open('xb') as f:
                f.write(encode(doc))
    print(json.dumps(dict(**engine.status(), config=engine.config,
                          last=engine.history[-1]['best'] if engine.history else None)))


if __name__ == '__main__':
    main()
