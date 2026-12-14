"""Frozen source, fresh draws, sealed training before each transfer and full replay."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
from pathlib import Path
from secrets import token_hex
from time import perf_counter

from ..language.study import write, read, stream, entries
from ..library import digest, require
from .core import problem
from .engine import checkpoint, restart
from .trial import fit, test, lineage
from .score import FAMILIES, summary

HERE = Path(__file__).resolve().parent
OUT = HERE/'results'
SIZES = dict(pilot=3, development=8, assessment=32)


def design():
    files = [p.name for p in sorted(HERE.glob('*.py')) if not p.name.startswith('test_')
             and p.name not in ('audit.py', 'stress.py')]
    files += ['PROTOCOL.md', '../engine.py', '../library.py', '../search.py', '../language/study.py']
    return dict(sources={p: sha256((HERE/p).read_bytes()).hexdigest() for p in files}, sizes=SIZES)


def inputs(root, n, used):
    draws = []
    for family in FAMILIES:
        i = 0
        while len([d for d in draws if d['family'] == family]) < n:
            seed = digest([root, family, i])
            i += 1
            p = problem(seed, family)
            if digest(p) not in used:
                used.add(digest(p))
                draws.append(dict(seed=seed, patterns=p, family=family))
    return draws


def store(path, obj, replay):
    if replay:
        require(digest(read(path)) == digest(obj), 'record changed '+str(path))
    else:
        write(path, obj)
    return obj


def run(out, name, workers, replay):
    order = list(SIZES)
    seen = set()
    for prior in order[:order.index(name)]:
        require(read(out/prior/'summary.json')['passed'], 'previous gate closed')
        seen.update(digest(t['patterns']) for t in entries(out/prior/'training.jsonl.gz'))
    folder = out/name
    if not replay:
        folder.mkdir()
    lock = digest(read(out/'lock.json'))
    root = read(folder/'root.json')['key'] if replay else (
        'public-examples-loop-7e' if name == 'pilot' else token_hex(32))
    store(folder/'root.json', dict(key=root, lock=lock), replay)
    draws = inputs(root, SIZES[name], seen)
    start = perf_counter()
    with ProcessPoolExecutor(max_workers=workers) as pool:
        trained, cpu1 = zip(*pool.map(fit, draws))
        train_hash = stream(folder/'training.jsonl.gz', trained, replay)
        seal = store(folder/'seal.json', dict(training=train_hash, root=root, lock=lock), replay)
        # No challenge randomness exists in the original run until every
        # control, counterfactual and learned program has been sealed.
        key = read(folder/'transfer.json')['key'] if replay else (
            'public-transfer-loop-7e' if name == 'pilot' else token_hex(32))
        store(folder/'transfer.json', dict(key=key, seal=digest(seal)), replay)
        trained = list(entries(folder/'training.jsonl.gz'))
        tested, cpu2 = zip(*pool.map(test, ((t, key) for t in trained)))
        test_hash = stream(folder/'evaluation.jsonl.gz', tested, replay)
    stats = summary(trained, tested)
    stats.update(training=train_hash, evaluation=test_hash)
    store(folder/'summary.json', stats, replay)
    timing = dict(wall=perf_counter()-start, workers=workers,
                  fit_worker_cpu=sum(cpu1), evaluation_worker_cpu=sum(cpu2))
    if not replay:
        write(folder/'time.json', timing)
    print(name, stats['checks'], timing, flush=True)
    for tag, record in stats['pooled']['comparisons']['total'].items():
        print(tag, round(record['mean_saving']*100, 2), record.get('at_cut'), flush=True)
    if name == 'assessment':
        item = trained[0]
        path = out/'example'
        if not replay:
            checkpoint(path, item['patterns'], item['arms']['full'])
        require(restart(path) == lineage(item['patterns'], item['arms']['full'])[-1], 'bad checkpoint')
    return stats['passed']


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('action', choices=['lock', 'replay', 'run', *SIZES])
    parser.add_argument('--out', type=Path, default=OUT)
    parser.add_argument('--workers', type=int, default=4)
    options = parser.parse_args()
    out = options.out
    action = options.action
    if action in ('lock', 'run'):
        out.mkdir(parents=True, exist_ok=True)
        write(out/'lock.json', design())
        print('Locked', digest(design()), flush=True)
        if action == 'lock':
            return
    require(read(out/'lock.json') == design(), 'different source')
    for name in SIZES if action in ('run', 'replay') else [action]:
        if not run(out, name, options.workers, action == 'replay'):
            print('Gate closed at', name)
            break


if __name__ == '__main__':
    main()
