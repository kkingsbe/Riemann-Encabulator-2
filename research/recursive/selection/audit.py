"""Check every assessment path, independently reconstruct choices and rescore budgets."""
from collections import Counter
import gzip
import json

from ..economy.audit import decision
from ..economy.domain import original, row
from ..scaling.policy import digest, key, require
from .domain import lemmas, transfer
from .experiment import N, NANOS, UNITS, SCALE, decode, scores, summary, waves
from .native import ACTIONS, ARMS, HERE
from .reference import Policy, check_fit, groups, verification
from .run import load, save, stream, validate

FIXED = dict(direct=0, order=0, hand=1, compact=2, group_hand=1, group_compact=2)


def trace(arm, policy, batches, args, truth, log, tally):
    pos = 0
    for zs in batches:
        tally['groups'] += 1
        if arm in FIXED:
            action = FIXED[arm]
        elif arm == 'size':
            k = sum(args[zs[0]][:3:2])-1
            action = 0 if len(zs)==1 else 2 if k>=10 or len(zs)>=4 else 1
        else:
            action = policy.choose([args[z] for z in zs], arm == 'blocked')
        tally[ACTIONS[action]] += 1
        program = policy.programs[action]
        for z in zs:
            expected = decision(args[z], truth[z], program)
            require(pos < len(log) and decode(log[pos]) == (action, expected), 'action or proof drift')
            pos += 1
            tally['visits'] += 1
            tally['screened'] += int(expected > 0)
            if arm in ('learned', 'blocked'):
                policy.compile(args[z], action, expected)
            if expected == 0:
                require(pos == len(log), 'continued after success')
                tally['hits'] += 1
                return z
    require(pos == len(log), 'incomplete search')
    return None


def check_budget(data, times, work, n, price, fit_ns, scale, solved):
    for k, cost, stream_, limit in [('work', price, work, UNITS), ('time', fit_ns, times, NANOS)]:
        require(len(stream_) == 2*n and min(stream_) >= 0 and sorted(stream_) == stream_, 'clock')
        cap = n*scale*limit
        cold = sum(solved[i] for i in range(n) if stream_[i] <= cap-cost)
        joint = sum(solved[i] for i in range(2*n) if stream_[i] <= 2*cap-cost)
        repeat = sum(solved[i] for i in range(n, 2*n) if stream_[i] <= stream_[n-1]+cap)
        require((cold, joint, repeat) == (data['cold_'+k], data['joint_'+k], data['repeat_'+k]),
                'budget drift')


def panel_check(name, bank, fit, test, seed, programs, fit_ns, clocks, report, totals, pairs):
    laws, pool, args, truth = bank
    held = fit['groups']['held'] if name == 'held' else None
    batches = waves(pool, held, key(seed, fit['i'], name))
    panel = test['panels'][name]
    n = len(batches[0])
    tasks = batches[0]+batches[1]
    require(panel['tasks'] == digest(batches) and panel['offers'] == sum(len(z) for _,z in tasks),
            'list drift')
    grouped = [groups(z, laws) for _,z in tasks]
    raw = [[[z] for z in choices] for _,choices in tasks]
    solved = [any(not truth[z] for z in choices) for _,choices in tasks]
    for arm in ARMS:
        policy = Policy(fit['model'], programs)
        logs, work, mid, last = panel['arms'][arm]
        trained = arm in ('learned','blocked')
        check_budget(report[arm], clocks[arm], work, n, fit['model'][34] if trained else 0,
                     fit_ns if trained else 0, SCALE[name], solved)
        order = raw if arm in ('direct','hand','compact') else grouped
        require(len(logs) == 2*n, 'log length')
        tally = Counter()
        direct_cost = 0
        built = set()
        for j, buckets in enumerate(order):
            hit = trace(arm, policy, buckets, args, truth, logs[j], tally)
            require(bool(hit) == solved[j], 'unbounded outcome')
            if arm == 'direct':
                for (z,) in buckets:
                    direct_cost += verification(args[z], truth[z])
                    if not truth[z]:
                        p, f, q, g, r, t = args[z]
                        k = p+q-1
                        if r not in built:
                            direct_cost += (k+1)*(4 << k)
                            built.add(r)
                        break
                require(work[j] == direct_cost, 'direct meter')
            if name == 'transfer':
                pair = tasks[j][0]
                z = pairs.setdefault(pair, Counter())
                if arm == 'learned':
                    z['assigned'] += 1
                    z['available'] += solved[j]
                if solved[j] and work[j]+(fit['model'][34] if trained else 0) <= 2*n*SCALE[name]*UNITS:
                    z[arm] += 1
            if j in (n-1, 2*n-1):
                counters = mid if j == n-1 else last
                require(tally['visits']-tally['screened'] == counters[0] and
                        tally['groups'] == counters[4], 'group or verification count')
                if j == n-1:
                    totals[arm]['first'].update(tally)
        totals[arm]['both'].update(tally)


def audit(out):
    fit, test = [validate(out, tag) for tag in ('fit','test')]
    require(fit['seed'] != test['seed'], 'seed collision')
    inventory = load(out/'inventory.json')
    with gzip.open(out/'witnesses.json.gz') as f:
        witnesses = json.load(f)
    banks, totals = {}, {}
    for name in SCALE:
        laws, pool = ((lemmas(), original()) if name == 'held' else
                      transfer(out/'transfer.json', test['generator']))
        data = witnesses[name]
        require(inventory[name]['digest'] == digest(data), 'witness drift')
        truth = {(i,j): loss for i,j,loss,table in data}
        require(all(bool(table) == (loss == 0) for i,j,loss,table in data), 'proof mismatch')
        args = {z: row(laws,z) for zs in pool.values() for z in zs}
        require(truth.keys() == args.keys(), 'missing premise')
        banks[name] = laws, pool, args, truth
        totals[name] = {a: dict(first=Counter(), both=Counter()) for a in ARMS}
    pairs, programs, reports = {}, Counter(), []
    streams = [stream(out, tag) for tag in ('fit', 'test', 'fit-times', 'test-times')]
    for rec, block, fit_time, eval_time in zip(*streams, strict=True):
        options = check_fit(rec, fit['seed'], banks['held'][-1])
        programs[tuple(rec['model'][8:10])] += 1
        require(block['startup'] == rec['model'][34], 'deployment charge')
        fit_ns, times = fit_time['times'], eval_time['times']
        report = scores(block, fit_ns, times)
        for name in SCALE:
            panel_check(name, banks[name], rec, block, test['seed'], options, fit_ns,
                        times[name], report[name], totals[name], pairs)
        reports.append(report)
        if len(reports)%128 == 0:
            print('Checked', len(reports), flush=True)
    require(len(reports)==N and summary(reports)==load(out/'summary.json'), 'summary drift')
    require(set(pairs)==set(banks['transfer'][1]) and all(v['assigned']==2*N for v in pairs.values()),
            'omitted transfer case')
    return dict(totals=totals, masks=[[i,j,n] for (i,j),n in programs.most_common()],
                pairs=[[r,t,v] for (r,t),v in sorted(pairs.items())],
                visits=sum(s['both']['visits'] for b in totals.values() for s in b.values()),
                screened=sum(s['both']['screened'] for b in totals.values() for s in b.values()))


if __name__ == '__main__':
    import argparse
    from pathlib import Path
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('out', type=Path, nargs='?', default=HERE/'results')
    result = audit(dest := parser.parse_args().out)
    path = dest/'audit.json'
    if path.exists():
        require(result == load(path), 'audit drift')
    else:
        save(path, result)
    print('PASS', result['visits'], 'visits,', result['screened'], 'rejections')
