"""Source lock, sealed conditional statements, independent draws and replay."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
from pathlib import Path
from secrets import token_hex
from time import perf_counter, process_time

from .experiment import cases, evaluate, summary, STAGES, SIZES
from .learn import learn, SOURCE
from .tasks import FAMILIES
from .verify import source_proof
from ..language.study import write, read, stream, entries
from ..library import digest, require

HERE = Path(__file__).resolve().parent
OUT = HERE/'results'


def design():
    files = ['__init__.py', 'learn.py', 'tasks.py', 'policy.py', 'solve.py', 'verify.py',
             'experiment.py', 'study.py', 'PROTOCOL.md', '../library.py', '../engine.py',
             '../search.py', '../language/study.py']
    files += ['../envelopes/'+s+'.py' for s in ('engine', 'core', 'search', 'checker', 'direct')]
    files += ['../envelopes/results/example/'+f.name for f in sorted(SOURCE.glob('*.json'))]
    return dict(sources={f: sha256((HERE/f).read_bytes()).hexdigest() for f in files},
                stages=STAGES, sizes=SIZES)


def store(path, obj, replay):
    if replay:
        require(digest(obj) == digest(read(path)), 'different '+str(path))
    else:
        write(path, obj)


def prepare(folder, replay):
    start = perf_counter()
    cpu = process_time()
    result = learn()
    elapsed = perf_counter()-start
    audit = source_proof(SOURCE, result)
    compressed = stream(folder/'source.jsonl.gz', [result], replay)
    seal = dict(design=digest(design()), publication=compressed, book=digest(result['frozen']),
                statistics=result['stats'], audit=audit)
    store(folder/'seal.json', seal, replay)
    if not replay:
        write(folder/'source-time.json', dict(fit_wall=elapsed, wall=perf_counter()-start,
                                             cpu=process_time()-cpu))
    print('Frozen', seal, flush=True)


def sealed(folder):
    items = list(entries(folder/'source.jsonl.gz'))
    seal = read(folder/'seal.json')
    require(len(items) == 1 and seal['design'] == digest(design()) and
            seal['publication'] == digest(items[0]) and seal['book'] == digest(items[0]['frozen']),
            'broken seal')
    return items[0]['frozen']


def stage(out, name, workers, replay):
    book = sealed(out)
    used = set()
    for prior in STAGES:
        if prior == name:
            break
        require(read(out/prior/'summary.json')['passed'], 'gate closed')
        for family in FAMILIES:
            used.update(x['shape'] for x in entries(out/prior/(family+'.jsonl.gz')))
    path = out/name
    if not replay:
        path.mkdir()
    keys = read(path/'keys.json')['keys'] if replay else {
        f: ('7f-public-'+f if name == 'pilot' else token_hex(32)) for f in FAMILIES}
    require(len(set(keys.values())) == 2, 'nonindependent keys')
    store(path/'keys.json', dict(keys=keys, seal=digest(read(out/'seal.json'))), replay)
    reports = {}
    timing = {}
    with ProcessPoolExecutor(workers) as pool:
        for f in FAMILIES:
            start = perf_counter()
            draws = cases(keys[f], f, STAGES[name], used)
            rows, cpu = zip(*pool.map(evaluate, ((x, book) for x in draws)))
            h = stream(path/(f+'.jsonl.gz'), rows, replay)
            reports[f] = dict(**summary(rows), stream=h)
            timing[f] = dict(seconds=perf_counter()-start,
                             worker_cpu={k:sum(x[k] for x in cpu)/1e9 for k in cpu[0]})
            print(name, f, reports[f]['checks'], reports[f]['savings']['best'],
                  reports[f]['wrong_if_blind'], timing[f], flush=True)
    passed = all(reports[f]['passed'] for f in FAMILIES)
    store(path/'summary.json', dict(passed=passed, **reports), replay)
    if not replay:
        write(path/'time.json', dict(workers=workers, **timing))
    return passed


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('action', choices=['lock', 'prepare', 'run', 'replay', *STAGES])
    parser.add_argument('--out', type=Path, default=OUT)
    parser.add_argument('--workers', type=int, default=4)
    args = parser.parse_args()
    mode, out = args.action, args.out
    if mode in ('run', 'lock'):
        out.mkdir(parents=True, exist_ok=True)
        write(out/'lock.json', design())
        print('Design', digest(design()), flush=True)
    require(read(out/'lock.json') == design(), 'source drift')
    if mode in ('prepare', 'replay', 'run'):
        prepare(out, mode == 'replay')
    for name in STAGES:
        if mode in ('run', 'replay', name) and not stage(out, name, args.workers, mode == 'replay'):
            print('Stopped at', name)
            break


if __name__ == '__main__':
    main()
