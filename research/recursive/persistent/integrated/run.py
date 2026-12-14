"""Start, interrupt, resume and deploy a Study 9 investigator."""
from argparse import ArgumentParser
from pathlib import Path

from .calculus import Bill
from .engine import Journal
from .examiner import restore
from .problems import FAMILIES, practice, source, crossing
from .solve import check, prove
from ..language.study import read, write
from ..library import digest, require


def deploy(path, key):
    j = Journal(path)
    config = read(Path(path)/'00000000.json')['body']['data']
    for f in FAMILIES:
        grammar = source(j.root,f)
        if j.words==practice(grammar,j.root):
            break
    else:
        raise ValueError('unrecognized generator')
    require(config['mode']=='recursive','unknown policy')
    question = crossing(grammar,f,digest([j.root,key]))
    receipt = prove(question,j.book)
    return dict(book=j.book,question=question,receipt=receipt)


def main():
    parser = ArgumentParser(description=__doc__)
    cmds = parser.add_subparsers(dest='mode',required=True)
    for name in ('start','resume','deploy'):
        cmd = cmds.add_parser(name)
        cmd.add_argument('journal',type=Path)
        if name=='start':
            cmd.add_argument('family',choices=FAMILIES)
            cmd.add_argument('seed')
        if name=='deploy':
            cmd.add_argument('key')
            cmd.add_argument('output',type=Path)
        else:
            cmd.add_argument('--steps',type=int,default=1)
    cmds.add_parser('verify').add_argument('file',type=Path)
    args = parser.parse_args()
    if args.mode in ('verify','deploy'):
        if args.mode=='verify':
            result = read(args.file)
        else:
            result = deploy(args.journal,args.key)
            write(args.output,result)
        restore(result['book'],Bill())
        check(result['question'],result['book'],result['receipt'])
        print('Verified',result['question']['family'],result['receipt']['products'],'products')
        return
    require(1<=args.steps<=6,'steps')
    if args.mode=='start':
        words = practice(source(args.seed,args.family),args.seed)
        journal = Journal.start(args.journal,words,args.seed)
    else:
        journal = Journal(args.journal)
    require(journal.index+args.steps<=6,'requested past final cycle')
    for _ in range(args.steps):
        event = journal.step()
        print('Cycle',journal.index,'programs',len(journal.book),'practice products',
              event['before'],'to',min(event['before'],event['after']),'head',journal.head)


if __name__=='__main__':
    main()
