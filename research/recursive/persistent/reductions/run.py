"""Learn, verify, export and use certified operations on polynomial coefficient systems."""
import argparse
from collections import Counter
import json
from pathlib import Path
import secrets

from ..library import encode, require
from .engine import ReductionEngine, load, settings
from .rules import apply
from .solver import solve


def positive(s):
    x = int(s)
    if x < 1:
        raise argparse.ArgumentTypeError('positive number required')
    return x


def derive(book, example):
    """Use a synthesized operation on arbitrary integer rows, independent of the pilot."""
    key = example['key']
    require(key in book.records, 'unknown operation')
    body = book.records[key]
    rows = example['rows']
    require(len(rows) == len(body['weights']) and rows and
            all(type(r) is list and len(r) == len(rows[0]) >= len(rows) and
                all(type(x) is int for x in r) for r in rows), 'rectangular integer block')
    matrix = [{i: c for i, c in enumerate(r) if c} for r in rows]
    result = apply(body, matrix, tuple(range(len(rows))), tuple(range(len(rows)-1)), Counter())
    if result is None:
        return dict(applicable=False)
    row, coeff = result
    return dict(applicable=True, multipliers=coeff,
                equation=[row.get(j, 0) for j in range(len(rows[0]))])


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='action', required=True)
    for action in ('start', 'resume', 'verify', 'status', 'fork', 'export', 'solve', 'derive'):
        p = sub.add_parser(action)
        p.add_argument('path', type=Path)
        if action in ('start', 'resume'):
            p.add_argument('--steps', type=positive, default=1)
        if action == 'start':
            p.add_argument('--seed')
            p.add_argument('--keep', type=positive, default=3)
        if action in ('fork', 'export'):
            p.add_argument('destination', type=Path)
        if action == 'fork':
            p.add_argument('--remove', nargs=2, metavar=('GENERATION', 'KEY'))
        if action in ('solve', 'derive'):
            p.add_argument('input', type=Path)
    args = parser.parse_args(argv)
    if args.action in ('solve', 'derive'):
        book = load(json.loads(args.path.read_bytes()))
        data = json.loads(args.input.read_bytes())
        result = solve(data, book) if args.action == 'solve' else derive(book, data)
        print(json.dumps(result))
        return
    if args.action == 'start':
        run = ReductionEngine.start(args.path, settings(args.seed or secrets.token_hex(16),
                                                       keep=args.keep))
    else:
        run = ReductionEngine(args.path, verify=args.action in ('verify', 'export', 'resume'))
    if args.action in ('start', 'resume'):
        for event in run.run(args.steps):
            print(json.dumps(dict(generation=event['generation'], proposals=event['proposals'],
                                  admitted=[a['key'] for a in event['admitted']])), flush=True)
    elif args.action == 'fork':
        cut = [int(args.remove[0]), args.remove[1]] if args.remove else None
        run = run.fork(args.destination, cut=cut)
    elif args.action == 'export':
        archive = run.export()
        load(archive)
        with args.destination.open('xb') as f:
            f.write(encode(archive))
    print(json.dumps(run.status()))


if __name__ == '__main__':
    main()
