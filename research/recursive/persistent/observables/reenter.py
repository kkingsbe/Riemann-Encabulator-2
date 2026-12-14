"""Feed a published invariant back into the same operator synthesis path."""
import argparse
from pathlib import Path

from ..language.study import read, write
from ..library import digest, encode, require
from .core import Meter, add, operators, system, term
from .engine import Library
from .study import BUDGET, OUT


def changed(question):
    # Post-run question. Rescale each update and add radial drift to each field.
    actions = []
    for kind, images in operators(question):
        if kind == 'map':
            images = [add(p, p) for p in images]
        else:
            images = [add(p, term(i)) for i, p in enumerate(images)]
        actions.append((kind, images))
    return system(question['arity'], actions)


def transport(archive, source, budget=BUDGET):
    meter = Meter(budget)
    basis = Library.load(archive, meter)
    projected = basis.transfer(source, meter)
    require(projected is not None, 'new actions do not close')
    published = projected.export()
    meter.pay(len(encode(published)))
    # Start over, independently checking every link in the newly exported tower.
    Library.load(published, meter)
    return dict(source_library=digest(archive), result=published, work=meter.work)


def example(folder):
    package = read(folder/'solution.json')
    old = read(folder/'operators.json')
    require(package['archive'] == old, 'not the original publication')
    source = changed(read(folder/'question.json'))
    result = transport(old, source)
    require(old['root'] != source and old['links'][-1]['reduced'] !=
            result['result']['links'][-1]['reduced'], 'unchanged action')
    return result


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--folder', type=Path, default=OUT/'example')
    p.add_argument('--save', action='store_true')
    a = p.parse_args()
    obj = example(a.folder)
    file = a.folder/'followup.json'
    if a.save:
        write(file, obj)
    else:
        require(read(file) == obj, 'changed follow-up')
    print('New induced actions', obj['result']['links'][-1]['reduced'], 'work', obj['work'])
