"""Record and reproduce a finite saturation calculation without replacing prior evidence."""
import argparse
import gzip
from hashlib import sha256
import json
from pathlib import Path
import platform
import time

from ..scaling.policy import canonical, digest, require
from .closure import catalogue, close, summarize

HERE = Path(__file__).resolve().parent
OUT = HERE / 'results'


def sources():
    paths = ('__init__.py', 'PROTOCOL.md', 'closure.py', 'symbolic.py', 'run.py',
             '../codes/results/fit.json.gz', '../codes/truth.py', '../scaling/policy.py',
             '../scaling/bank.py')
    return {p: sha256((HERE/p).read_bytes()).hexdigest() for p in paths}


def read(path):
    return json.loads(path.read_bytes())


def write(path, value):
    with path.open('x', encoding='utf8', newline='\n') as f:
        json.dump(value, f, indent=2, sort_keys=True)
        f.write('\n')


def lock(out):
    out.mkdir(exist_ok=True, parents=True)
    require(not any(out.iterdir()), 'destination not empty')
    write(out/'lock.json', sources())
    print('Design', digest(sources()))


def validate(out):
    require(read(out/'lock.json') == sources(), 'design changed')


def archive(out):
    validate(out)
    with gzip.open(out/'graph.json.gz') as f:
        result = json.load(f)
    require(digest(result) == read(out/'receipt.json')['graph'], 'graph drift')
    return result


def run(out, replay):
    validate(out)
    rows = catalogue()
    start = time.perf_counter_ns()
    fixed, t0 = close(rows, frozen=True)
    data, t1 = close(rows, report=True)
    require(fixed['stop'] == 'frozen' and data['waves'][0] == fixed['waves'][0] and
            data['maps'][:len(fixed['maps'])] == fixed['maps'], 'control mismatch')
    summary = dict(fixed=summarize(fixed, len(rows)), recursive=summarize(data, len(rows)))
    elapsed = time.perf_counter_ns() - start
    validate(out)
    seal = dict(design=digest(sources()), graph=digest(data), fixed=digest(fixed),
                summary=digest(summary))
    if replay:
        require(archive(out) == data and read(out/'summary.json') == summary, 'replay drift')
        require(all(read(out/'receipt.json')[k] == v for k, v in seal.items()), 'receipt')
    else:
        with gzip.open(out/'graph.json.gz', 'xb') as f:
            f.write(canonical(data))
        write(out/'summary.json', summary)
        write(out/'receipt.json', dict(**seal, fixed_ns=t0, recursive_ns=t1, elapsed_ns=elapsed,
                                      python=platform.python_version(), system=platform.platform()))
    print('Verified' if replay else 'Recorded', seal, data['stop'])


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode', choices=('lock', 'test', 'replay'))
    parser.add_argument('out', type=Path, nargs='?', default=OUT)
    args = parser.parse_args()
    if args.mode == 'lock':
        lock(args.out)
    else:
        run(args.out, args.mode == 'replay')
