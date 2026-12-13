"""Analyse paired episodes using entire independent runs as resampling units."""
import gzip
import json
from pathlib import Path
import sys
import numpy as np
from experiment import SPEC, DOMAINS, digest, verify_archive


def summarize(directory):
    archive=(directory/'archive.json').read_bytes()
    verify_archive(json.loads(archive))
    tests=json.loads(gzip.decompress((directory/'pairs.json.gz').read_bytes()))
    if digest(archive)!=tests['archive']:
        raise ValueError('archive digest mismatch')
    n=SPEC['lineages']
    N=SPEC['generations']
    expected={(i,d,b,t) for i in range(n) for d in DOMAINS
              for b in range(SPEC['batches']) for t in range(4)}
    names={'base','original','random','sweep'}
    names.update(f'{a}-{g}' for g in range(1,N+1) for a in ['recursive','fixed','restart'])
    costs={k:np.zeros((n,len(DOMAINS)),dtype=int) for k in names}
    for row in tests['rows']:
        i,d,b,t=(row[x] for x in ('lineage','domain','batch','target'))
        expected.remove((i,d,b,t))
        if set(row['editors'])!=names-{'base'}:
            raise ValueError('incomplete treatment group')
        panels={'base':row['base'],**{k:v[1] for k,v in row['editors'].items()}}
        for key,ps in panels.items():
            if len(ps)!=SPEC['tasks_per_split'] or any(p[0]<=0 for p in ps):
                raise ValueError('bad costs')
            costs[key][i,DOMAINS.index(d)]+=sum(p[0] for p in ps)
    if expected:
        raise ValueError('unpaired runs')
    draw=np.random.default_rng(1677).integers(n,size=(SPEC['bootstrap_draws'],n))
    def compare(a,b):
        change=(1-costs[a]/costs[b])*100
        per_run=change.mean(axis=1)
        lo,hi=np.percentile(per_run[draw].mean(axis=1),[2.5,97.5])
        return dict(mean=float(per_run.mean()),ci=[float(lo),float(hi)],
                    domains=dict(zip(DOMAINS,change.mean(axis=0).tolist())),
                    positive_runs=int((per_run>0).sum()))
    end=f'recursive-{N}'
    relative={k:compare(end,k) for k in sorted(names) if k!=end}
    vs_start={k:compare(k,'original') for k in sorted(names)}
    progress=[compare(f'recursive-{j}',f'recursive-{j-1}' if j>1 else 'original')
              for j in range(1,N+1)]
    winning=any(all(x['mean']>0 for x in progress[j:j+3]) for j in range(N-2))
    success=winning and all(relative[k]['ci'][0]>0 and min(relative[k]['domains'].values())>0
                            for k in ('original',f'fixed-{N}'))
    return dict(seed=tests['seed'],archive=digest(archive),pairs=len(tests['rows']),
                passed=success,three_positive_steps=winning,transitions=progress,
                final_vs=relative,vs_original=vs_start,
                raw_totals={k:v.sum(axis=0).tolist() for k,v in sorted(costs.items())})


if __name__=='__main__':
    directory=Path(sys.argv[1])
    summary=summarize(directory)
    (directory/'report.json').write_text(json.dumps(summary,sort_keys=True,indent=2)+'\n')
    print('Pass:',summary['passed'],'paired episodes:',summary['pairs'])
    for label,detail in summary['final_vs'].items():
        print(f"{label:14} {detail['mean']:+6.2f}%  [{detail['ci'][0]:+.2f}, {detail['ci'][1]:+.2f}]",
              *(f"{d} {x:+.2f}%" for d,x in detail['domains'].items()))
