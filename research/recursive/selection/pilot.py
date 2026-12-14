"""Development-only feasibility check using previously studied eight-bit cases."""
from collections import Counter
import json
import numpy as np

from .experiment import ARMS, decode, export, scores, test, train


def pilot():
    rows, actions = [], Counter()
    for i in range(64):
        fit, ns = train(i, '8g pilot fit')
        record, times = test(export(fit), '8g pilot offers')
        for log in record['panels']['held']['arms']['learned'][0]:
            actions.update(decode(v)[0] for v in log)
        rows.append(scores(record, ns, times)['held'])
    result = dict(runs=len(rows), visits=dict(actions))
    for arm in ARMS:
        data = np.array([[z[arm][k]/z['n'] for k in
                          ('first_work','second_work','startup','first_time','second_time',
                           'cold_work','repeat_work','joint_work')] for z in rows])
        delta = np.array([(z['learned']['cold_work']-z[arm]['cold_work'])/z['n'] for z in rows])
        result[arm] = dict(means=data.mean(axis=0).tolist(), sd=float(delta.std(ddof=1)))
    return result


if __name__ == '__main__':
    print(json.dumps(pilot(), sort_keys=True, indent=2))
