"""Inspect and extend a checked local proof graph without rewriting its input."""
import argparse
import json
from pathlib import Path

from .graph import Library
from .native import HERE


def describe(lib,identifier):
    x = lib[identifier]
    return dict(id=identifier,source=x.r,target=x.t,width=x.k,rule=x.rule,parents=x.parents)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--file',type=Path,default=HERE/'results/chain.jsonl.gz')
    parser.add_argument('--root',help='expected manifest SHA-256')
    commands = parser.add_subparsers(dest='action',required=True)
    commands.add_parser('verify')
    show = commands.add_parser('list')
    show.add_argument('--source',type=int)
    show.add_argument('--target',type=int)
    trace = commands.add_parser('trace')
    trace.add_argument('id')
    combine = commands.add_parser('compose')
    combine.add_argument('first')
    combine.add_argument('second')
    combine.add_argument('out',type=Path)
    remove = commands.add_parser('remove')
    remove.add_argument('id')
    remove.add_argument('out',type=Path)
    a = parser.parse_args()
    lib = Library.load(a.file,a.root,full=a.action=='verify')
    if a.action=='verify':
        print('Verified',len(lib),'complete truth tables')
    if a.action=='list':
        for key in lib:
            x = lib[key]
            if (a.source is None or x.r==a.source) and (a.target is None or x.t==a.target):
                print(json.dumps(describe(lib,key)))
    if a.action=='trace':
        for key in lib.ancestors(a.id):
            print(json.dumps(describe(lib,key)))
    if a.action=='compose':
        child = lib.compose(a.first,a.second)
        print(json.dumps(dict(claim=child,root=lib.save(a.out))))
    if a.action=='remove':
        remaining = lib.without([a.id])
        print(json.dumps(dict(removed=len(lib)-len(remaining),root=remaining.save(a.out))))


if __name__=='__main__':
    main()
