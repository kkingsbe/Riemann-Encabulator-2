"""Start, continue, inspect and export an autonomous practice journal."""
from argparse import ArgumentParser
from pathlib import Path
import json

from .engine import Journal
from .field import practice
from .score import FAMILIES
from ..library import encode, require


def describe(entry):
    if entry['paper'] is None:
        return dict(cycle=entry['cycle'], stop=entry['stop'])
    chosen = entry['chosen']
    q, = [x for x in entry['questions'] if 'scheduled' in x['reasons']]
    return dict(cycle=entry['cycle'], question=q['goal'], late_sites=q['lag'],
                alternatives=len(entry['questions'])-1, forecast=entry['forecasts'][chosen][2]/100,
                first_choice=entry['tests'][0][0], selected=chosen, probes=len(entry['tests']),
                measured=dict(entry['tests'])[chosen], proof=entry['paper'],
                stop=entry['stop'])


def main():
    p = ArgumentParser()
    p.add_argument('action', choices=['start', 'resume', 'status', 'verify', 'export'])
    p.add_argument('path', type=Path)
    p.add_argument('--family', choices=FAMILIES, default='pairs')
    p.add_argument('--seed', default='open-practice-1')
    p.add_argument('--steps', type=int, default=10)
    p.add_argument('--out', type=Path)
    args = p.parse_args()
    journal = (Journal.start(args.path, practice(args.seed, args.family), root=args.seed)
               if args.action == 'start' else Journal(args.path))
    if args.action in ('start', 'resume'):
        journal.advance(args.steps)
    agent = journal.agent
    if args.action == 'export':
        require(args.out is not None, 'supply --out FILE outside the journal')
        require(not args.out.resolve().is_relative_to(args.path.resolve()), 'export outside journal')
        with args.out.open('xb') as f:
            f.write(encode(agent.export()))
    if args.action != 'verify':
        for event in agent.history:
            print(json.dumps(describe(event)))
    print(json.dumps(dict(head=journal.head, cycles=len(agent.history),
                          done=agent.halt, used=dict(agent.totals))))


if __name__ == '__main__':
    main()
