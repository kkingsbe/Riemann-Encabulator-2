"""Reconstruct recorded joins, collisions, independent certificates and paired scores."""
from collections import Counter
from functools import lru_cache
import gzip
import json

from ..scaling.policy import digest, key, require
from .domain import challenge, lemmas, original, row, samples, split, transfer
from .experiment import FIT, TUNE, N, NANOS, SCALE, UNITS, scores, summary
from .native import ARMS, BASE, HERE
from .reference import first, proof, right_words
from .run import load, save, stream, validate


def cut(left, right, n, high):
    """Recreate the counterexample sequence using ordered words and Python dicts."""
    def mismatch(mask):
        seen = {x & mask: x for x in left}
        for y in right:
            if y & mask in seen:
                return seen[y & mask] ^ y
        return None
    mask = 0
    while (difference := mismatch(mask)) is not None:
        require(difference != 0, 'the training sets intersect')
        mask |= 1 << (difference.bit_length()-1) if high else difference & -difference
    for bit in range(n):
        candidate = mask & ~(1 << bit)
        if mismatch(candidate) is None:
            mask = candidate
    return mask


@lru_cache(None)
def infer(args, defect):
    p, f, q, g = args[:4]
    middle, center = first(p, f, q)
    found = []
    for event in range(10):
        if not defect & (1 << event):
            continue
        if event >= 8:
            step = 1 if event == 8 else len(center)//2
            left = dict.fromkeys(int(w) for j, w in enumerate(center) if center[j ^ step] != w)
        else:
            left = dict.fromkeys(middle.tolist())
        right = sorted(right_words(q, g)[event])
        n = q if event >= 8 else q+2
        codes = set()
        for high in (False, True):
            mask = cut(left, right, n, high)
            if not mask:
                continue
            rev = int(format(mask, f'0{n}b')[::-1], 2)
            mirrored = event < 8 and rev < mask
            use = rev if mirrored or event == 9 else mask
            code = event*1024+256*int(mirrored)+use
            require(proof(p, f, q, g, code) == 1 << event, 'incorrect training proof')
            codes.add(code)
        found.extend(sorted(codes))
    return tuple(found)


def check_fit(record, seed, truth):
    i = record['i']
    base = key(seed, i)
    groups = split(key(base, 'families'))
    require(groups == record['groups'] and len(set(sum(groups.values(), []))) == 24, 'family overlap')
    for name, field, count in [('fit', 'training', FIT), ('tune', 'tuning', TUNE)]:
        require(samples(groups[name], key(base, name), count) == list(map(tuple, record[field])), 'sample')
    votes = Counter()
    for pair in record['training']:
        z = tuple(pair)
        votes.update(infer(row(lemmas(), z), truth[z]))
    slate = sorted(votes, key=lambda z: (-votes[z], z))[:6]
    model = record['model']
    require(model['proposed'] == slate and record['restored'] == digest(model), 'proposal drift')
    options = model['tuning']
    require([z[0] for z in options] == sorted({0, min(1,len(slate)), min(2,len(slate)), len(slate)}),
            'tuning alternatives')
    eligible = options[1:] or options
    length = min(eligible, key=lambda z: (z[1], z[0]))[0]
    require(model['selected'] == slate[:length], 'prefix selection')
    require(model['learned'] == model['derive']+sum(z[1] for z in eligible), 'training charge')
    require(model['blocked'] == model['derive']+options[0][1], 'blocked charge')


@lru_cache(700000)
def decision(args, defect, code):
    p, f, q, g = args[:4]
    for op in code:
        reason = proof(p, f, q, g, op)
        if reason:
            require(reason & defect, 'false certificate')
            return op
    if defect & 256:
        return -256
    if defect & 512:
        return -512
    return -defect


def expected(args, defect, arm, learned):
    q = args[2]
    if arm == 'bound':
        program = (8192+(1 << q)-1, 9216+(1 << q)-1, 10240+63)
    elif arm == 'learned':
        program = learned
    else:
        program = tuple(BASE[arm])
    return decision(args, defect, program)


def trace(rows, truth, log, arm, program):
    require(0 < len(log) <= len(rows), 'overrun')
    for j, (recipe, args) in enumerate(rows[:len(log)]):
        value = expected(args, truth[recipe], arm, program)
        require(value == log[j], 'wrong rejection or score')
        require(value or j == len(log)-1, 'continued after proof')
    require(not log[-1] or len(log) == len(rows), 'stopped early')


def audit(out):
    fit, test = [validate(out, name) for name in ('fit', 'test')]
    require(fit['seed'] != test['seed'], 'seed collision')
    inv = load(out/'inventory.json')
    with gzip.open(out/'witnesses.json.gz') as file:
        evidence = json.load(file)
    truths = {}
    for name, entries in evidence.items():
        require(inv[name]['digest'] == digest(entries), 'changed inventory')
        truths[name] = {(a, b): mask for a, b, mask, _ in entries}
        require(all((not mask) == bool(witness) for a, b, mask, witness in entries), 'proof mismatch')
    banks = {'held': (lemmas(), original()), 'transfer': transfer(out/'transfer.json', test['generator'])}
    counts, programs, reports, per_pair = Counter(), Counter(), [], {}
    arms = {a: Counter() for a in ARMS}
    streams = (stream(out, label) for label in ('fit', 'test', 'fit-times', 'test-times'))
    for rec, block, cost, times in zip(*streams, strict=True):
        check_fit(rec, fit['seed'], truths['held'])
        model = rec['model']
        require(block['costs'] == {a: model[a] for a in ('learned', 'blocked')}, 'missing cost')
        program = tuple(model['selected'])
        programs[program] += 1
        counts['derive'] += model['derive']
        counts['runs'] += 1
        result = scores(block, cost['times'], times['times'])
        reports.append(result)
        for name, (laws, pool) in banks.items():
            held = rec['groups']['held'] if name == 'held' else None
            tasks = challenge(pool, held, key(test['seed'], rec['i'], name))
            panel = block['panels'][name]
            require(panel['tasks'] == digest(tasks) and panel['offers'] == sum(len(z) for _,z in tasks),
                    'task list')
            cases = [[(z, row(laws, z)) for z in group] for _, group in tasks]
            for arm in ARMS:
                logs, stats = panel['arms'][arm]
                ns = times['times'][name][arm]
                cold = elapsed = equal = checks = 0
                previous = [0]*5
                last = 0
                for (pair, group), rows, log, totals, stamp in zip(tasks, cases, logs, stats, ns, strict=True):
                    trace(rows, truths[name], log, arm, program)
                    require(all(x >= y for x, y in zip(totals, previous)) and stamp >= last, 'clock drift')
                    previous, last = totals, stamp
                    calls = sum(v <= 0 for v in log)
                    checks += calls
                    require(totals[1] == checks, 'direct-call count')
                    won = log[-1] == 0
                    arms[arm]['visits'] += len(log)
                    arms[arm]['rejections'] += len(log)-calls
                    arms[arm]['hits'] += won
                    units = len(tasks)*SCALE[name]
                    in_work = totals[0] <= units*UNITS-block['costs'].get(arm, 0)
                    in_time = stamp <= units*NANOS-cost['times'].get(arm, 0)
                    cold += int(won and in_work)
                    elapsed += int(won and in_time)
                    equal += int(won and calls <= 3)
                    if name == 'transfer':
                        data = per_pair.setdefault(pair, Counter())
                        data[arm] += int(won and in_work)
                        if arm == 'learned':
                            data['trials'] += 1
                            data['available'] += int(won)
                observed = result[name][arm]
                require((cold, elapsed, equal) == (observed['cold'], observed['elapsed'], observed['three']),
                        'budget accounting')
        if counts['runs'] % 256 == 0:
            print('Checked', counts['runs'], flush=True)
    require(len(reports) == N and summary(reports) == load(out/'summary.json'), 'summary drift')
    require(all(z['trials'] == N for z in per_pair.values()) and set(per_pair) == set(banks['transfer'][1]),
            'omitted transfer statement')
    return dict(counts=dict(counts), arms={a: dict(z) for a,z in arms.items()},
                programs=[[list(prog), n] for prog,n in programs.most_common()],
                pairs=[[*p, dict(z)] for p,z in sorted(per_pair.items())])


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
    print('PASS', result['counts'], result['arms'])
