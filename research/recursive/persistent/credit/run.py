"""Start, export, continue or intervene in a downstream credit journal."""
import argparse
import json
from pathlib import Path
import secrets

from ..library import encode, require
from ..language.engine import deploy
from .engine import CreditEngine
from .environment import ARMS


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='cmd', required=True)
    for name in ('start', 'resume', 'verify', 'fork', 'export', 'solve'):
        cmd = commands.add_parser(name)
        cmd.add_argument('path', type=Path)
        if name in ('start', 'resume'):
            cmd.add_argument('--steps', type=int, required=True)
        if name == 'start':
            cmd.add_argument('--seed')
            cmd.add_argument('--arm', choices=ARMS, default='R')
        if name == 'fork':
            group = cmd.add_mutually_exclusive_group()
            group.add_argument('--remove', nargs=2, metavar=('GENERATION', 'KEY'))
            group.add_argument('--arm', choices=ARMS)
        if name in ('fork', 'export', 'solve'):
            cmd.add_argument('file', type=Path)
    a = parser.parse_args()
    if a.cmd == 'solve':
        print(json.dumps(deploy(json.loads(a.path.read_bytes()), json.loads(a.file.read_bytes()))))
        return
    if a.cmd in ('start', 'resume'):
        require(a.steps > 0, 'positive step count')
    if a.cmd == 'start':
        obj = CreditEngine.start(a.path, a.seed or secrets.token_hex(16), a.arm)
    else:
        obj = CreditEngine(a.path)
    if a.cmd in ('start', 'resume'):
        for _ in obj.run(a.steps):
            print(json.dumps(obj.status()), flush=True)
        return
    if a.cmd == 'fork':
        cut = [int(a.remove[0]), a.remove[1]] if a.remove else None
        obj = obj.fork(a.file, cut=cut, arm=a.arm)
    if a.cmd == 'export':
        with a.file.open('xb') as f:
            f.write(encode(obj.export()))
    print(json.dumps(obj.status()))


if __name__ == '__main__':
    main()
