"""Use a catalog, advance a new experiment or rebuild an earlier run."""
import argparse
import json
from pathlib import Path
import secrets

from ..library import encode, require
from .engine import GuardEngine, settings
from ..scheduling.environment import check
from .scheduler import Guarded, MODES


def deploy(doc, case):
    scheduler = Guarded.load(doc)
    result = scheduler.process(case)
    check(case, result)
    return dict(result=result, load=len(encode(doc)) + sum(e.program.n for e in scheduler.table.values()))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='action', required=True)
    for action in ('start', 'resume', 'status', 'verify', 'fork', 'export', 'solve'):
        cmd = commands.add_parser(action)
        cmd.add_argument('path', type=Path)
        if action in ('start', 'resume'):
            cmd.add_argument('--steps', required=True, type=int)
        if action == 'start':
            cmd.add_argument('--seed')
            cmd.add_argument('--method', choices=MODES, default='patched_fixed')
        if action == 'fork':
            cmd.add_argument('--remove', nargs=3, metavar=('TYPE', 'EVENT', 'POSITION_OR_KEY'))
        if action in ('fork', 'export'):
            cmd.add_argument('destination', type=Path)
        if action == 'solve':
            cmd.add_argument('case', type=Path)
    args = parser.parse_args()
    if args.action == 'solve':
        print(json.dumps(deploy(json.loads(args.path.read_bytes()), json.loads(args.case.read_bytes()))))
        return
    if args.action in ('start', 'resume'):
        require(args.steps > 0, 'positive step budget')
    if args.action == 'start':
        engine = GuardEngine.start(args.path, settings(args.seed or secrets.token_hex(16), method=args.method))
    else:
        engine = GuardEngine(args.path)
    if args.action in ('start', 'resume'):
        for _ in engine.run(args.steps):
            print(json.dumps(engine.status()), flush=True)
        return
    if args.action == 'fork':
        cut = [args.remove[0], int(args.remove[1]), args.remove[2]] if args.remove else None
        engine = engine.fork(args.destination, cut=cut)
    if args.action == 'export':
        with args.destination.open('xb') as f:
            f.write(encode(engine.export()))
    print(json.dumps(engine.status()))


if __name__ == '__main__':
    main()
