"""Validate the new generator and exhaustively check every compatible join."""
import gzip

from ..economy.domain import original
from ..economy.inventory import enumerate_bank
from ..scaling.policy import canonical, require
from .domain import check_premises, lemmas, transfer
from .native import HERE
from .run import load, save, validate


def inventory(out):
    receipt = validate(out, 'test')
    file = out/'transfer.json'
    check_premises(load(file))
    extended = transfer(file, receipt['generator'])
    evidence = {}
    result = dict(common_pairs=len(set(original()) & set(extended[1])))
    for panel, laws, pool in [('held', lemmas(), original()), ('transfer', *extended)]:
        result[panel], evidence[panel] = enumerate_bank(laws, pool)
        print(panel, result[panel]['counts'], result[panel]['spans'], flush=True)
        print(result[panel]['examples'], flush=True)
    path = out/'witnesses.json.gz'
    if path.exists():
        with gzip.open(path) as archive:
            require(archive.read() == canonical(evidence), 'witness drift')
    else:
        with gzip.open(path, 'xb') as archive:
            archive.write(canonical(evidence))
    path = out/'inventory.json'
    if path.exists():
        require(result == load(path), 'inventory drift')
    else:
        save(path, result)


if __name__ == '__main__':
    import argparse
    from pathlib import Path
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('out', type=Path, nargs='?', default=HERE/'results')
    inventory(parser.parse_args().out)
