"""Reformat old, already recorded ten-bit visits without selecting failures."""
from functools import lru_cache
import gzip
from hashlib import sha256
import json
from pathlib import Path

from ..codes.truth import REPS
from ..scaling.policy import canonical, digest, key, require
from ..selection.experiment import decode, waves
from ..selection.run import load, stream, validate
from .development import PREVIOUS, original, row

FILE = Path(__file__).with_name('history.jsonl.gz')


def reconstruct():
    source = PREVIOUS/'results'
    seed = validate(source,'test')['seed']
    laws, pool = original()
    for record in stream(source,'test'):
        i = record['i']
        if i >= 576:
            return
        panel = record['panels']['transfer']
        batches = waves(pool,None,key(seed,i,'transfer'))
        require(panel['tasks']==digest(batches), 'earlier task drift')
        logs = panel['arms']['compact'][0]
        visits = []
        for ((r,t),zs),log in zip(batches[0],logs):
            for (a,b),entry in zip(zs,log):
                require(laws[a][2]==r and laws[b][3]==t, 'earlier join')
                action,result = decode(entry)
                require(action==2, 'earlier compact')
                visits.append([REPS[r],a,b,result])
        yield visits


@lru_cache(None)
def history():
    with gzip.open(FILE) as f:
        return [json.loads(line) for line in f]


def feed(i, families):
    laws,_ = original()
    source = [z for z in history()[i] if z[0] in families]
    return [row(laws,(a,b)) for _,a,b,_ in source], [v for _,_,_,v in source]


if __name__ == '__main__':
    h = sha256()
    if FILE.exists():
        for new,recorded in zip(reconstruct(),history(),strict=True):
            require(new==recorded, 'archived inputs')
            h.update(canonical(new))
    else:
        with gzip.open(FILE,'xb') as f:
            for visits in reconstruct():
                h.update(canonical(visits))
                f.write(canonical(visits))
    print('Earlier visit stream',h.hexdigest())
