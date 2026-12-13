"""Audit every stored certificate and a sampled end-to-end search in each run."""
import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from ..codes.truth import REPS, verify
from ..scaling.policy import digest, key, require
from .discovery import ARMS, SIZE, SLOTS, evaluate, propose, rank
from .experiment import N, freeze, problems, scores, summary
from .reference import independent, substitute
from .run import load, save, stream, validate
from .tools import RESERVED, compose, expand, split


def certificates(k, pairs, rules):
    count = 0
    for f, laws in pairs:
        require(laws and len(laws) == len({r for r, s in laws}), 'empty or duplicate laws')
        for r, s in laws:
            require(r in rules and verify(k, f, r, s), 'unverified tool')
            count += 1
    return count


def inspect(job):
    fit, test, develop, assess = job
    i = fit['i']
    stats = Counter()
    cp = fit['checkpoint']
    methods = fit['methods']
    groups = fit['groups']
    rules = cp['rules']
    require(i == test['i'] and cp['seed'] == key(develop, i), 'seed order')
    require(groups == split(key(cp['seed'], 'split')), 'split mismatch')
    require(len({j for g in groups.values() for j in g} | set(RESERVED)) == 33,
            'overlap between populations')
    require(all(REPS[r] in groups['dev'] for r in rules), 'development leakage')
    require(freeze(fit) == test['methods'], 'unfrozen choice')
    require(digest(methods['growing']) == fit['restore'], 'restoration digest')
    require(cp['victim'] not in methods['blocked']['active'], 'removed tool survived')
    stats['blocked_runs'] = int(cp['victim'] is not None)
    stats['changed_winner'] = int(methods['growing']['best'] != methods['blocked']['best'])
    stats['changed_slate'] = int(methods['growing']['slate'] != methods['blocked']['slate'])
    stats['A_claims'] = certificates(4, cp['A'], rules)
    stats['memory_claims'] = certificates(5, cp['memory'], rules)
    stats['discovery_source_rules'] = len(rules)
    for a, b, c, ok in cp['composition']:
        require(a[2] in rules and b[2] in rules and compose(a, b) == tuple(c), 'composition')
        if ok:
            verify(*c)
    for arm in ARMS:
        m = methods[arm]
        active, proposals = propose(cp, arm)
        require(active == m['active'] and proposals == m['proposals'] and len(proposals) == SLOTS,
                'bad proposal list')
        if active:
            require(len(set(active)) == len(active) == SIZE and set(active) <= set(dict(cp['A'])),
                    'unknown or repeated parent')
            require(proposals == [h for f in active for h in substitute(4, f)], 'compiler drift')
        stats['B_claims'] += certificates(5, m['B'], rules)
        laws, saved = dict(m['B']), dict(cp['memory'])
        require(set(laws) <= set(proposals), 'foreign B')
        options = rank(laws, proposals) + [f for f in rank(saved, saved) if f not in laws]
        require(options[:SIZE] == m['slate'], 'slate mismatch')
        stats[arm+'_short'] = int(len(m['slate']) < SIZE)
        stats[arm+'_failed_slots'] = sum(f not in laws for f in proposals)
        tuning = dict(m['tune'])
        require(list(tuning) == [0]+m['slate'], 'tuning set')
        best = min(m['slate'], key=lambda f: (-tuning[f]['hit'], tuning[f]['loss']), default=0)
        slot = proposals.index(best) if best in laws else None
        parent = active[slot//20] if active and slot is not None else None
        require(best == m['best'] and m['slot'] == slot and parent == m['parent'], 'bad lineage')
        require(m['accepted'] == (m['guard'][1]['hit'] > m['guard'][0]['hit']), 'bad gate')
        require(not best or substitute(5, best) == expand(5, best), 'export compiler drift')

    panels = problems(groups['main'], key(assess, i))
    require(set(test['outcomes']) == set(panels), 'panel drift')
    for name, tasks in panels.items():
        runs = test['outcomes'][name]
        require(test['n'][name] == len(tasks), 'missing tasks')
        require([f for f, _, _ in runs] == sorted({0} | {m['best'] for m in methods.values()}),
                'wrong exported tools')
        hits = {}
        for f, info, wins in runs:
            hits[f] = {j for j, _, _ in wins}
            require(info['hit'] == len(wins) == len(hits[f]), 'duplicate wins')
            stats['evaluations'] += len(tasks)
            stats['verified_six'] += len(wins)
            for j, w, first in wins:
                require(0 <= j < len(tasks) and 4 <= first <= 512, 'bad index')
                _, r, s, _, _ = tasks[j]
                verify(6, 2*w, r, s)
                if f and first > 487:
                    require(substitute(5, f)[first-488] == 2*w, 'tool output mismatch')
                    stats[name+'_tool_hits'] += 1
        selected = methods['growing']
        deployed = hits[selected['best']] if selected['accepted'] else hits[0]
        stats[name+'_added'] = len(deployed-hits[0])
        stats[name+'_lost'] = len(hits[0]-deployed)
        if name == ('main' if i % 2 == 0 else 'transfer'):
            task = tasks[key(assess, 'sample', i) % len(tasks)]
            f = selected['best']
            got = evaluate([f] if f else [], [task])[f][0].tolist()
            require(got == independent(task, f), 'independent trajectory mismatch')
            stats['trajectories'] += 1
    return stats, scores(test)


def audit(out, jobs):
    fit, test = (validate(out, stage) for stage in ('fit', 'test'))
    require(fit['seed'] != test['seed'], 'seed reuse')
    inputs = ((f, t, fit['seed'], test['seed']) for f, t in
              zip(stream(out, 'fit'), stream(out, 'test'), strict=True))
    stats = Counter()
    rows = []
    with ProcessPoolExecutor(jobs) as pool:
        for part, row in pool.map(inspect, inputs, chunksize=8):
            stats.update(part)
            rows.append(row)
    require(len(rows) == N and summary(rows) == load(out/'summary.json'), 'summary drift')
    stats['runs'] = len(rows)
    stats['charged_4_per_arm'] = 32520*stats['discovery_source_rules']
    stats['charged_5_per_arm'] = 160*256*N + 320*stats['discovery_source_rules']
    stats['charged_6_per_arm'] = (9*30+2*80+2*304)*512*N
    stats['construction_lookup_cap_per_arm'] = (160*32*5+8*25*64*2)*N
    return dict(stats)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('out', type=Path)
    parser.add_argument('--jobs', type=int, default=6)
    args = parser.parse_args()
    result = audit(args.out, args.jobs)
    path = args.out/'audit.json'
    if path.exists():
        require(result == load(path), 'audit drift')
    else:
        save(path, result)
    print('PASS', result)
