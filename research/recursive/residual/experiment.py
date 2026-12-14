"""Matched searches through exhaustion. Only development rows enter the learner."""
from base64 import b64encode, b64decode
from random import Random

import numpy as np

from ..economy.experiment import prepare
from ..scaling.policy import digest, key, require
from .development import original, split, sweeps
from .domain import transfer
from .ledger import feed
from .native import ARMS, TRAINED, execute, fit

N, WAVES = 256, 12
UNITS, NANOS = 44000, 14400
SCALE = dict(held=1, transfer=2)


def train(i, master):
    dev,held = split(key(master,i,'families'))
    data = feed(i+64,dev)
    record,ns = fit(*data)
    restored,_ = fit(*data)
    require(restored==record, 'restore')
    return dict(i=i,dev=dev,held=held,history=i+64,fit=record,restored=digest(restored)), ns


def export(rec):
    return rec['i'],rec['held'],rec['fit']['model']


def pack(data, dtype):
    return b64encode(np.asarray(data,dtype=dtype).tobytes()).decode('ascii')


def unpack(blob, dtype):
    return np.frombuffer(b64decode(blob,validate=True),dtype=dtype)


def clock(values):
    delta = np.diff(values,prepend=np.uint64(0))
    require(int(delta.max())<2**32,'counter overflow')
    return pack(delta,'<u4')


def totals(blob):
    return np.cumsum(unpack(blob,'<u4'),dtype=np.int64)


def encode(logs, stamps, m):
    compact = logs['compact']
    arms, times = {}, {}
    for a in ARMS:
        log = logs[a]
        require(np.array_equal(log<=0, compact<=0) and np.array_equal(log==0, compact==0),
                'mismatched candidate path')
        if a in ('compact','wide'):
            visits = pack(log,'<i2')
        else:
            changed = np.flatnonzero(log!=compact)
            require(np.all(compact[changed]>=16384) and
                    np.all((12000<=log[changed]) & (log[changed]<12010)), 'unexpected intervention')
            visits = pack((changed<<4)+(log[changed]-12000),'<u4')
        s = stamps[a]
        arms[a] = dict(log=visits, work=clock(s[:,0]), counters=s[m-1::m,1:5].tolist())
        times[a] = clock(s[:,5])
    return arms,times


def decode(arms):
    logs = {a:unpack(arms[a]['log'],'<i2') for a in ('compact','wide')}
    for a in ARMS:
        if a in logs:
            continue
        logs[a] = logs['compact'].copy()
        codes = unpack(arms[a]['log'],'<u4')
        positions = codes>>4
        require(np.all(positions < len(logs[a])) and np.all(positions[1:]>positions[:-1])
                and np.all(codes%16<10) and np.all(logs[a][positions]>=16384), 'bad changes')
        logs[a][positions] = 12000+codes%16
    return logs


def test(spec, master, bank=None):
    i,held,model = spec
    panels, timing = {}, {}
    for name in (SCALE if bank else ('held',)):
        laws,pool = original() if name=='held' else transfer(*bank)
        seed = key(master,i,name)
        batches = sweeps(pool,held if name=='held' else None, seed, WAVES)
        m = len(batches[0])
        rows,idx = prepare(sum(batches,[]),laws)
        offsets = np.asarray(idx,dtype=np.int32)
        order = list(ARMS)
        Random(key(seed,'schedule')).shuffle(order)
        logs, stamps = {}, {}
        for a in order:
            state = model if a in TRAINED else [0]*15
            logs[a],stamps[a] = execute(rows,offsets,a,state)
        require(np.array_equal(logs['compact'],logs['removed']), 'removal drift')
        arms,times = encode(logs,stamps,m)
        hits = np.add.reduceat(logs['compact']==0,offsets[:-1],dtype=np.uint8)
        require(np.all(hits<=1), 'multiple hits')
        panels[name] = dict(tasks=digest(batches),n=m,offers=len(rows),arms=arms,hits=pack(hits,'u1'))
        timing[name] = times
    return dict(i=i,startup=model[14],panels=panels), timing


def score(hits, m, record, times, charge, ns, scale):
    require(len(hits)==m*WAVES and len(record['counters'])==WAVES, 'incomplete sweeps')
    d = dict(fit_work=charge,fit_ns=ns)
    for label, increments, cost, allowance in [('work',record['work'],charge,UNITS),
                                               ('ns',times,ns,NANOS)]:
        steps = totals(increments)
        require(len(steps)==len(hits) and steps[-1]>0, 'wrong counter length')
        d['cold_'+label] = cost+int(steps[m-1])
        d['reuse_'+label] = int(steps[-1]-steps[m-1])
        d['total_'+label] = cost+int(steps[-1])
        d['covered_'+label] = int(hits[steps+cost<=len(hits)*scale*allowance].sum())
    for k,v in zip(('calls','probes','extension','payload'),record['counters'][-1],strict=True):
        d[k] = v
    return d


def scores(record, ns, execution):
    report = {}
    for name, panel in record['panels'].items():
        hits = unpack(panel['hits'],'u1')
        z = report[name] = dict(n=len(hits),hits=int(hits.sum()),offers=panel['offers'])
        for a in ARMS:
            z[a] = score(hits,panel['n'],panel['arms'][a],execution[name][a],
                         record['startup'] if a in TRAINED else 0,
                         ns if a in TRAINED else 0,SCALE[name])
    return report


def summary(records):
    n = len(records)
    result = dict(runs=n,waves=WAVES,units=UNITS,nanoseconds=NANOS)
    for p in SCALE:
        blocks = [r[p] for r in records]
        z = result[p] = {k:sum(b[k] for b in blocks) for k in ('n','offers','hits')}
        for a in ARMS:
            z[a] = {k:sum(b[a][k] for b in blocks) for k in blocks[0][a]}
    columns = [(p,a,k) for p in SCALE for a in ARMS[1:] for k in ('total_work','total_ns')]
    alpha = result['alpha'] = .025/len(columns)
    # Compare pooled work and elapsed time on the same completed lists.
    base = np.asarray([[r[p][a][k] for p,a,k in columns] for r in records],dtype=np.int64)
    cost = np.asarray([[r[p]['learned'][k] for p,a,k in columns] for r in records],dtype=np.int64)
    effects = 1-cost.sum(axis=0)/base.sum(axis=0)
    rng = np.random.default_rng(80815)
    draws = []
    for _ in range(200):
        idx = rng.integers(n,size=(100,n))
        draws.append(1-cost[idx].sum(axis=1)/base[idx].sum(axis=1))
    lower,upper = np.quantile(np.vstack(draws),[alpha,1-alpha],axis=0)
    for j,(p,a,k) in enumerate(columns):
        z = result.setdefault(p+'_'+k,{})
        z[a] = dict(saving=float(effects[j]),interval=[float(lower[j]),float(upper[j])],
                    wins=int((cost[:,j]<base[:,j]).sum()),passed=bool(lower[j]>0))
    result['required']=len(columns)
    result['passed']=int((lower>0).sum())
    result['advance']=result['passed']==len(columns)
    return result
