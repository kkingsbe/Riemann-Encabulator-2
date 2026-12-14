"""Apply the sealed method to an external question, or verify a saved proof."""
import argparse
import json
from pathlib import Path

from .domains import draw, LEVELS, validate
from .learn import deploy
from .native import laboratory
from .study import OUT
from ..library import require, digest
from ..language.study import read, write


def item(question):
    validate(question)
    return dict(id=digest(question), question=question, planted=False)


def publish(lab, question):
    record = read(OUT/'training'/'method.json')
    require(record['id'] == read(OUT/'training'/'summary.json')['method'], 'method drift')
    q = item(question)
    rows = lab.prove([q], {record['id']:deploy(record)})
    return dict(question=question, **rows[0])


def verify(lab, doc):
    q = item(doc['question'])
    names = list(doc['claims'])
    require(len(names)==1 and names[0]==read(OUT/'training'/'summary.json')['method'],
            'unexpected method label')
    lab.verify([q],[doc],names)
    # Validity and provenance are separate. Require both for this command.
    require(doc == publish(lab,doc['question']), 'valid proof differs from deployment')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='mode',required=True)
    sample = commands.add_parser('sample')
    sample.add_argument('domain',choices=LEVELS)
    sample.add_argument('level',type=int,choices=[1,2,3])
    sample.add_argument('seed')
    custom = commands.add_parser('prove')
    custom.add_argument('question',type=Path)
    for cmd in (custom,sample):
        cmd.add_argument('output',type=Path)
    commands.add_parser('verify').add_argument('file',type=Path)
    args = parser.parse_args()
    with laboratory() as lab, lab.measure('example'):
        if args.mode=='verify':
            doc = read(args.file)
            verify(lab,doc)
        else:
            if args.mode=='sample':
                domain = args.domain
                question,_ = draw(args.seed,domain,LEVELS[domain][args.level-1])
            else:
                question = read(args.question)
            doc = publish(lab,question)
            write(args.output,doc)
        claim = next(iter(doc['claims'].values()))
        print(json.dumps(dict(verified=doc['id'], count=claim['count'], nodes=claim['cost'])))


if __name__ == '__main__':
    main()
