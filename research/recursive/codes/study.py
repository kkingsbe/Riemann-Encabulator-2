"""Frozen two-stage test and exact replay of the recoding experiment."""
import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
import gzip
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import numpy as np

from learn import (ARMS, CONFIG, N, STEPS, bank_at, canonical, deck, descendants,
                   digest, fit_one, full, key, lift, raw_library, select, split)
from truth import HERE, REPS, catalogue, scan, verify

FINAL = f'recursive-{STEPS}'
SOURCES = ['protocol.json', 'scan.c', 'truth.py', 'learn.py', 'study.py']


def hashes():
    return {p: digest((HERE/p).read_bytes()) for p in SOURCES}


def dump(path, obj):
    data = canonical(obj)
    with path.open('xb') as stream:
        stream.write(gzip.compress(data, compresslevel=6, mtime=0) if path.suffix=='.gz' else data)
    return digest(data)


def read(path):
    buf = path.read_bytes()
    return gzip.decompress(buf) if path.suffix == '.gz' else buf


def train_ref(run, small):
    train = set(run['train'])
    hits = {}
    for k, f, r, s in small:
        if r in train and k == 4 and full(f):
            hits.setdefault(f, []).append((r, s))
    return select(list(hits), hits, descendants(list(hits), run['train']))


def measure(width, bank, cards, test, short):
    candidates = [lift(b, j, a, width-3) for b in bank for j, a in cards]
    if len(candidates) != N * CONFIG['cards']:
        raise RuntimeError('test budget mismatch')
    laws = scan(width, candidates, test)
    winners, sources, links = [], set(), set()
    for pos, (f, pairs) in enumerate(zip(candidates, laws, strict=True)):
        if not pairs:
            continue
        for r,s in pairs:
            verify(width, f, r, s)
            sources.add(REPS[r])
            links.add((REPS[r], REPS[s]))
        winners.append([pos, f, pairs])
    return dict(winners=winners, unique=len(set(candidates)), tried=len(candidates),
                tables=digest(canonical(candidates)), sources=sorted(sources), links=sorted(links),
                new=sorted(links-short), witnesses=len({(f,r,s) for _,f,ps in winners for r,s in ps}))


def test_one(args):
    run, small, seed = args
    i = run['i']
    train, test = split(i)
    if list(train)!=run['train'] or not set(train).isdisjoint(test):
        raise ValueError('unexpected split')
    short = {(REPS[r],REPS[s]) for _,_,r,s in small}
    banks = {'initial':run['start'], 'simple':raw_library(i), 'catalogue':train_ref(run, small)}
    for arm in ARMS:
        for step in range(1, STEPS+1) if arm=='recursive' else [STEPS]:
            banks[f'{arm}-{step}'] = bank_at(run,arm,step)
    rows = []
    for width in CONFIG['widths']:
        cards = deck(key(seed,'test',i,width),width)
        # Neither table construction nor the card deck observes any test outcomes.
        out = {name:measure(width, b, cards, test, short) for name,b in banks.items()}
        rows.append(dict(i=i, width=width, test=test, cards=cards, banks=banks, out=out))
    return rows


def summary(rows):
    names = sorted(rows[0]['out'])
    W = CONFIG['widths']
    n = CONFIG['lineages']
    if [(row['i'],row['width']) for row in rows] != [(i,w) for i in range(n) for w in W]:
        raise ValueError('incomplete trial')
    count = [len({REPS[r] for r in row['test']}) for row in rows]
    if min(count) != max(count):
        raise ValueError('unequal split size')
    scores = {a:np.array([len(row['out'][a]['sources'])*100/count[0] for row in rows])
                    .reshape(n,len(W)) for a in names}
    ids = np.random.default_rng(4100).integers(0,n,size=(CONFIG['bootstrap'],n))
    def interval(delta):
        avg = delta.mean(axis=1)
        dist = avg[ids].mean(axis=1)
        return dict(pp=float(avg.mean()), ci=np.percentile(dist,[2.5,97.5]).tolist(),
                    width_pp=delta.mean(axis=0).tolist(), wins=int((avg>1e-9).sum()),
                    ties=int((abs(avg)<=1e-9).sum()), losses=int((avg < -1e-9).sum()))
    contrasts = {a:interval(scores[FINAL]-scores[a]) for a in names if a!=FINAL}
    metrics = {}
    for a in names:
        runs = [r['out'][a] for r in rows]
        metrics[a] = dict(percent=float(scores[a].mean()), by_width=scores[a].mean(axis=0).tolist(),
            solved=sum(len(t['sources']) for t in runs),
            new_links=sorted({tuple(z) for t in runs for z in t['new']}),
            distinct_laws=len({(r['width'],f,x,y) for r in rows
                   for pos,f,ps in r['out'][a]['winners'] for x,y in ps}),
            mean_unique=sum(t['unique'] for t in runs)/len(runs))
    seq = ['initial']+[f'recursive-{g}' for g in range(1,STEPS+1)]
    changes = [interval(scores[b]-scores[a]) for a,b in zip(seq,seq[1:])]
    flags = {a: (contrasts[a]['ci'][0]>0 and min(contrasts[a]['width_pp'])>0)
             for a in ['initial',f'fixed-{STEPS}']}
    flags.update({a:contrasts[a]['pp']>0 for a in [f'mutation-{STEPS}',f'restart-{STEPS}','simple']})
    flags['three_steps'] = any(all(t['pp']>1e-9 for t in changes[g:g+3]) for g in range(STEPS-2))
    return dict(splits=n, widths=W, test_families=count[0], instances=sum(count),
                passed=all(flags.values()), criteria=flags, metrics=metrics, versus=contrasts, steps=changes)


def fit(out, jobs):
    out.mkdir(parents=True, exist_ok=True)
    if any(out.iterdir()):
        raise ValueError('fit requires an empty destination')
    small = list(catalogue())
    with ProcessPoolExecutor(jobs) as pool:
        runs = list(pool.map(fit_one, range(CONFIG['lineages'])))
    data = dict(files=hashes(), catalogue=small, runs=runs)
    print('training archive SHA-256 (uncompressed)',dump(out/'fit.json.gz', data),flush=True)
    print('small catalogue',Counter(k for k,f,r,s in small))


def test(out, jobs, seed):
    buf = read(out/'fit.json.gz')
    archive = json.loads(buf)
    if archive['files']!=hashes() or len(bytes.fromhex(seed))!=16:
        raise ValueError('source drift or invalid seed')
    with ProcessPoolExecutor(jobs) as pool:
        batches = pool.map(test_one, [(run, archive['catalogue'], seed) for run in archive['runs']])
        rows = [row for batch in batches for row in batch]
    report = summary(rows)
    dump(out/'holdout.json.gz',dict(fit=digest(buf), seed=seed, rows=rows))
    with (out/'report.json').open('x') as f:
        json.dump(report,f,indent=2,sort_keys=True)
        f.write('\n')
    print('criteria',report['criteria'])
    for a,v in report['metrics'].items():
        print(a,v['solved'],round(v['percent'],4),v['distinct_laws'],len(v['new_links']))
    for a in ('initial',f'fixed-{STEPS}',f'mutation-{STEPS}'):
        print(a, report['versus'][a])


def replay(out, jobs):
    seed = json.loads(read(out/'holdout.json.gz'))['seed']
    with TemporaryDirectory() as tmp:
        dest = Path(tmp)
        fit(dest,jobs)
        test(dest,jobs,seed)
        for suffix in ['fit.json.gz','holdout.json.gz','report.json']:
            if read(dest/suffix)!=read(out/suffix):
                raise ValueError('replay failed for '+suffix)
    print('PASS. Exact development, holdout and summary replay.')


if __name__ == '__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('stage',choices=['fit','test','replay'])
    p.add_argument('output',type=Path)
    p.add_argument('--jobs',type=int,default=6)
    p.add_argument('--seed')
    args=p.parse_args()
    if (args.stage=='test') != bool(args.seed):
        p.error('provide a 128-bit hex --seed only at test time')
    if args.stage=='test':
        test(args.output,args.jobs,args.seed)
    else:
        (fit if args.stage=='fit' else replay)(args.output,args.jobs)
