"""Disjoint seed namespace. Print descriptive pilot data without choosing arms."""
from concurrent.futures import ProcessPoolExecutor
import json
import argparse

import numpy as np

from . import native
from .discovery import ARMS, train
from .experiment import export, scores, summary, test


def pilot(job):
    i, early = job
    native.EARLY_PILOT = early
    prefix = 'pilot-8-' if early else 'pilot-8-late-'
    f = train((i, prefix+'development'))
    t = test((export(f), prefix+'assessment'))
    return scores(t), len(f['checkpoint']['A']), [len(m['slate']) for m in f['methods'].values()]


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--early', action='store_true')
    args = parser.parse_args()
    with ProcessPoolExecutor(6) as pool:
        trials = list(pool.map(pilot, [(i, args.early) for i in range(32)]))
    records = [row[0] for row in trials]
    stats = summary(records)
    stats['min_A'] = min(row[1] for row in trials)
    stats['min_slate'] = min(min(row[2]) for row in trials)
    stats['paired_sd'] = {a: float(np.std([int(x['main']['growing']['useful']) -
                                        int(x['main'][a]['useful']) for x in records], ddof=1))
                          for a in ARMS[1:]}
    print(json.dumps(stats, sort_keys=True, indent=2))
