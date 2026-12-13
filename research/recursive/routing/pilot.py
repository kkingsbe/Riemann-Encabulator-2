"""Pre-lock paired pilot on independent fixed seeds."""
from concurrent.futures import ProcessPoolExecutor
import json

import numpy as np

from .experiment import export, scores, summary, test
from .policy import ARMS, train


def pilot(i):
    fit = train((i, '8b final development pilot'))
    return scores(test((export(fit), '8b final assessment pilot')))


if __name__ == '__main__':
    with ProcessPoolExecutor(6) as pool:
        data = list(pool.map(pilot, range(48)))
    result = summary(data)
    result['paired_sd'] = {a: float(np.std([int(x['main']['learned']['useful']) -
                                            int(x['main'][a]['useful']) for x in data], ddof=1))
                           for a in ARMS[1:]}
    result['quantiles'] = {a: np.quantile([x['main'][a]['gain']/x['main']['n'] for x in data],
                                          [.25, .5, .75]).tolist() for a in ARMS}
    print(json.dumps(result, sort_keys=True, indent=2))
