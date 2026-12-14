"""Per-deployment accounting and paired comparisons for Study 8H-A."""
from base64 import b64encode, b64decode
from random import Random
import numpy as np

from ..residual.development import sweeps
from ..scaling.policy import digest, key, require
from .domain import banks
from .native import ARMS, FIELDS, prepare, execute

N, WAVES = 256,12
PANELS = ('ten','eleven')
PRIMARY = (('reuse','direct'),('combined','memo'),('reuse','removed'))
OTHER = (('reuse','fresh'),('reuse','memo'),('memo','direct'),('combined','direct'))


def trial(i,seed,bank,names=PANELS):
    laws,pools = banks()
    blocks,clocks = {},{}
    for name in names:
        s = key(seed,i,name)
        tasks = sweeps(pools[name],None,s,WAVES)
        m = len(tasks[0])
        batch = prepare(sum(tasks,[]),laws)
        order = list(ARMS)
        Random(key(s,'order')).shuffle(order)
        stats,times = {},{}
        trace = None
        for arm in order:
            codes,values,load_work,load_ns = execute(batch,arm,bank)
            if trace is None:
                trace = codes
            require(np.array_equal(trace,codes),'witness or decision drift')
            marks = values[m-1::m]
            stats[arm] = dict(load=load_work,counts=marks[:,:-1].tolist())
            times[arm] = dict(load=load_ns,ns=marks[:,-1].tolist())
        blocks[name] = dict(tasks=digest(tasks),n=m,offers=len(trace),arms=stats,
                            trace=b64encode(trace.astype('<i2').tobytes()).decode('ascii'))
        clocks[name] = times
    return dict(i=i,panels=blocks),clocks


def decisions(block):
    log = np.frombuffer(b64decode(block['trace'],validate=True),dtype='<i2')
    require(len(log)==block['offers'],'trace length')
    return log


def score(block,times):
    z = dict(n=block['n']*WAVES,offers=block['offers'])
    log = decisions(block)
    z['visits'] = int((log!=-2).sum())
    z['hits'] = int((log==0).sum())
    for arm in ARMS:
        data,stamps = block['arms'][arm],times[arm]
        rows = [row+[ns] for row,ns in zip(data['counts'],stamps['ns'],strict=True)]
        require(len(rows)==WAVES and all(len(r)==len(FIELDS) for r in rows)
                and all(0<=v<=w for a,b in zip(rows,rows[1:]) for v,w in zip(a,b)), 'counters')
        current = z[arm] = dict(zip(FIELDS,rows[-1],strict=True))
        current.update(load_work=data['load'],load_ns=stamps['load'])
        for k in ('work','ns'):
            cold = current['cold_'+k] = rows[0][FIELDS.index(k)]
            current['warm_'+k] = current[k]-cold
            require(0<=current['load_'+k]<=cold,'loading cost')
    return z


def summary(reports,build_ns):
    result = dict(runs=len(reports),sweeps=WAVES,build_ns=build_ns)
    for p in PANELS:
        rows = [rec[p] for rec in reports]
        b = result[p] = {k:sum(r[k] for r in rows) for k in ('n','offers','visits','hits')}
        for a in ARMS:
            b[a] = {k:sum(r[a][k] for r in rows) for k in rows[0][a]}
        for a,c in OTHER:
            b[a+'_vs_'+c] = {k:1-b[a][k]/b[c][k] for k in ('work','ns')}
    cols = [(p,a,c,k) for p in PANELS for a,c in PRIMARY for k in ('work','ns')]
    x = np.array([[r[p][a][k] for p,a,c,k in cols] for r in reports],dtype=np.int64)
    y = np.array([[r[p][c][k] for p,a,c,k in cols] for r in reports],dtype=np.int64)
    rng = np.random.default_rng(808151)
    draws = []
    for _ in range(200):
        idx = rng.integers(len(x),size=(100,len(x)))
        draws.append(1-x[idx].sum(axis=1)/y[idx].sum(axis=1))
    alpha = result['alpha'] = .025/len(cols)
    lo,hi = np.quantile(np.vstack(draws),[alpha,1-alpha],axis=0)
    for j,(p,a,c,k) in enumerate(cols):
        z = result[p].setdefault(a+'_vs_'+c,{})
        z[k] = dict(saving=float(1-x[:,j].sum()/y[:,j].sum()),interval=[float(lo[j]),float(hi[j])],
                    wins=int(sum(x[:,j]<y[:,j])),passed=bool(lo[j]>.05))
    for a,c in PRIMARY[:2]:
        spent = sum(result[p][a]['ns'] for p in PANELS)
        base = sum(result[p][c]['ns'] for p in PANELS)
        avoided = base-spent
        result[a+'_lifetime'] = dict(charged_ns=spent+build_ns,reference_ns=base,
            saving=1-(spent+build_ns)/base,
            break_even_runs=build_ns*len(x)/avoided if avoided>0 else None)
    result['passed'] = int(sum(lo>.05))
    result['required'] = len(cols)
    result['performance'] = bool((lo>.05).all())
    return result
