"""Descriptive comparisons with leaving the starting program alone, after the test."""
import json

import numpy as np

from .experiment import GROUPS, N, STARTS, WIDTHS, BUDGETS
from .native import HERE
from .run import stream, validate


def describe(out):
    validate(out, 'test')
    cells = [f'{w}/{b}' for w in WIDTHS for b in BUDGETS] + ['graphs']
    kept = {start: 0 for start in STARTS}
    paired = []
    for row in stream(out, 'test'):
        for start in STARTS:
            kept[start] += sum(c['selected']['focused'] == c['selected']['unedited']
                               for c in row['groups'][start])
        per_run = []
        for name in cells:
            cell = row['blocks'][name]
            differences = []
            for start in STARTS:
                hits = cell['totals'][start]
                differences.append((hits['focused']-hits['unedited'])*100/(len(cell['rows'])*GROUPS))
            per_run.append(differences)
        paired.append(per_run)
    values = np.array(paired)
    if len(values) != N:
        raise ValueError('missing run')
    # Same paired run draws at every width and for both starting populations.
    rng = np.random.default_rng(702)
    draws = np.empty((10000, len(cells), 2))
    for j in range(0, len(draws), 50):
        draws[j:j+50] = values[rng.integers(0, N, size=(50, N))].mean(axis=1)
    limits = np.percentile(draws, [2.5, 97.5], axis=0)
    return dict(description='Exploratory focused minus unedited, unadjusted paired 95% intervals',
                groups_per_start=N*GROUPS, unedited_retained=kept,
                contrasts={cell: {start: dict(pp=float(values[:, j, k].mean()),
                                              ci=limits[:, j, k].tolist())
                                  for k, start in enumerate(STARTS)}
                           for j, cell in enumerate(cells)})


if __name__ == '__main__':
    print(json.dumps(describe(HERE/'results'), indent=2))
