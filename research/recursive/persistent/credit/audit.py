"""Audit local laws, exact contrasts and stage separation independently of the optimizer."""
import argparse
from collections import Counter
from itertools import combinations
from pathlib import Path
from random import Random

from ...codes.truth import REPS
from ..language.audit import seal, witnesses
from ..language.checker import check_occurrences, inline
from ..language.environment import CAP, ROUNDS, assessment, seed
from ..language.study import entries, read, write
from ..language.vm import scalar
from ..library import digest, encode, require
from .environment import ARMS, OUT, panel, split
from .study import COUNTS, design


def verify_pair(programs, parent, at, plan, edited):
    named, copied = programs
    word, copy = plan['word'], plan['copy']
    n = len(word)
    require(n == len(copy) and 2 <= n <= 12 and 0 <= at <= min(len(parent), 16-n),
            'unmatched length or site')
    require(named[at:at+n] == word and copied[at:at+n] == copy, 'altered span')
    def outside(code):
        return code[:at]+code[at+n:]
    rest = outside(named)
    require(rest == outside(copied) and len(rest) == min(len(parent), 16-n) and
            sum(x != y for x, y in zip(rest, parent)) == int(edited), 'unmatched outside edit')


def proof(stats, data, rows, name):
    hits = 0
    for result in data:
        witnesses(result, rows)
        hits += len(result['hits'])
    stats[name+'_hits'] += hits
    return (64*96+16*92)*len(data)*len(rows)+64*hits


def audit_event(stats, e, arm, root, archive):
    g = e['generation']
    tasks = panel(root, 'core', g)
    programs = e['programs']
    logs, plans = e['comparisons'], e['plans']
    require(digest(tasks) == e['rows'] and len(programs) == len(e['results']) and
            len(logs) == (2 if plans and arm not in ('B', 'F') else 0), 'wrong trial set')
    require(len(programs)+(len(plans) if logs else 0) == 20 and
            sum(e['charges'].values()) == e['work'] <= CAP, 'wrong budget')
    cost = proof(stats, e['results'], tasks, 'core')
    require(cost == e['charges']['core']+e['charges'].get('extra', 0), 'core charge')
    stats['rounds'] += 1
    best = min(range(16), key=lambda i: (-len(e['results'][i]['hits']), e['results'][i]['loss']))
    for p, b in zip(plans, e['proposals'], strict=True):
        check_occurrences(b, programs[:16], e['results'][:16], archive)
        start = p['start']
        word = inline(b['body']['tokens'], archive, p['binding'])
        require(p['parent'] == programs[best] and word == p['word'] and
                programs[p['donor']][start:start+len(word)] == p['copy'], 'unsupported insertion')
    totals = [[0, 0, 0, 0] for _ in plans]
    paid = 0
    for h, trial in enumerate(logs):
        rows = panel(root, 'credit', g)[h*3:h*3+3]
        require(digest(rows) == trial['rows'] and
                len(trial['programs']) == len(trial['results']) == 2*len(plans), 'wrong pairing')
        paid += proof(stats, trial['results'], rows, 'credit')
        for i, p in enumerate(plans):
            verify_pair(trial['programs'][2*i:2*i+2], p['parent'], p['at'], p, arm != 'I')
            left, right = [{j for j, _ in r['hits']} for r in trial['results'][2*i:2*i+2]]
            stats['matched_trials'] += 1
            for j, z in enumerate([len(left)-len(right), len(left), len(left-right), len(right-left)]):
                totals[i][j] += z
    require(totals == e['values'] and paid == e['charges'].get('comparisons', 0), 'incorrect credit')
    if arm != 'R':
        expected = None
        if plans:
            if arm in ('F', 'M'):
                expected = 0
            else:
                counts = [v[0 if arm == 'D' else 1] for v in totals]
                if max(counts) > 0:
                    expected = counts.index(max(counts))
        require(expected == e['pick'] and e['after'] == e['before'] == [2], 'bad fixed choice')
    elif e['after'] != e['before']:
        require(e['new'] > e['old'] and any(isinstance(t, list) for t in e['after']),
                'unsupported edit')
    if e['pick'] is None:
        require(not e['admissions'] and not e['grant'], 'unexpected admission')
    else:
        i = e['pick']
        b = e['proposals'][i]['body']
        key = digest(b)
        require(key not in archive and e['admissions'] == [dict(index=i, key=key, withdrawn=False)]
                and e['grant']['call'] == [key, plans[i]['binding']], 'bad admission')
        for arg in range(4):
            image = inline(b['tokens'], archive, arg)
            require(image == inline(b['expansion'], {}, arg), 'changed expansion')
            stats['specializations'] += 1
        archive[key] = b


def deployment(stats, row, tasks, package, trained, index=None):
    bill = row['result']
    result = bill['result']
    cost = proof(stats, [result], tasks, 'snapshot')
    definitions = package['library']['definitions']
    code = inline(package['solver'], dict(definitions))
    load = len(encode(package))+sum(4*len(b['expansion']) for _, b in definitions)
    require(code == bill['code'] and bill['load'] == load and row['total'] == trained+cost+load and
            len({tuple(tasks[i][:2]) for i, _ in result['hits']}) == row['solved'], 'snapshot error')
    if index is not None:
        j = index % len(tasks)
        loss, f = scalar(code, tasks[j])
        require(dict(result['hits']).get(j) == (f if loss == 0 else None), 'scalar disagreement')
        stats['scalar_checks'] += 1


def audit_transfer(stats, e, following, trials, root, tape):
    require(len(trials) == 4, 'missing descendant')
    g = e['generation']+1
    for j, trial in enumerate(trials):
        rows = panel(root, 'validation', [tape, 'transfer', g, j])
        require(digest(rows) == trial['tasks'] and
                len(trial['programs']) == len(trial['results']) == 2*len(e['plans']), 'transfer drift')
        proof(stats, trial['results'], rows, 'transfer')
        for i, plan in enumerate(e['plans']):
            if j < 2:
                parent, at = plan['parent'], plan['at']
            else:
                rng = Random(seed(root, g, 'move', j))
                parent = rng.choice(e['pool'])
                at = min(rng.randrange(len(parent)+1), 16-len(plan['copy']))
            pair = trial['programs'][2*i:2*i+2]
            verify_pair(pair, parent, at, plan, True)
            stats['transfer_pairs'] += 1
            if i == e['pick']:
                require(pair[0] == following['programs'][12+j], 'wrong carrier')


def audit_stage(folder, name, parent, stats):
    draw = read(folder/'seed.json')
    tape = read(folder/'evaluation.json')
    summary = read(folder/'summary.json')
    require(draw['parent'] == parent and digest(draw) == summary['draw'] and
            seal(folder/'fit.jsonl.gz') == tape['parent'] and digest(tape) == summary['evaluation']
            and seal(folder/'scores.jsonl.gz') == summary['scores'], 'broken stage seal')
    roots = set()
    records = zip(entries(folder/'fit.jsonl.gz'), entries(folder/'scores.jsonl.gz'), strict=True)
    solved = Counter()
    for index, (fit, scores) in enumerate(records):
        root = digest([name, draw, index])
        require(root == fit['root'] == scores['root'] and root not in roots, 'unpaired run')
        roots.add(root)
        buckets = split(root)
        require(all(not set(a) & set(b) for a, b in combinations(buckets.values(), 2)), 'family leak')
        tasks = scores['tasks']
        reserve = name == 'assessment'
        expected = (assessment(root, tape['seed']) if reserve else
                    panel(root, 'validation', [tape['seed'], 'snapshot'], 2))
        require(tasks == expected and {REPS[r[0]] for r in tasks} ==
                set(buckets['reserve' if reserve else 'validation']), 'wrong evaluation')
        for arm in ('BFM' if name == 'opportunity' else ARMS):
            part = fit['arms'][arm]
            events, docs = part['events'], part['snapshots']
            require(len(events) == ROUNDS and len(docs) == ROUNDS+1, 'lost generation')
            archive, paid = {}, 0
            for g, doc in enumerate(docs):
                if g:
                    e = events[g-1]
                    require(e['generation'] == g and
                            e['used'] == (events[g-2]['grant'] if g > 1 else None) and
                            e['before'] == docs[g-1]['selector'], 'broken transition')
                    audit_event(stats, e, arm, root, archive)
                    require(inline(doc['solver'], archive) == e['pool'][0] and
                            doc['selector'] == e['after'] and e['vocabulary'] == digest(doc['library']),
                            'wrong champion')
                    paid += e['work']
                require([[k, v] for k, v in archive.items()] == doc['library']['definitions'],
                        'stale archive')
                if name == 'opportunity' and g < ROUNDS:
                    continue
                row = scores[arm] if name == 'opportunity' else scores['arms'][arm]['scores'][g]
                deployment(stats, row, tasks, doc, paid, index if g == ROUNDS else None)
                if g == ROUNDS:
                    solved[arm] += row['solved']
            if name == 'development' and arm in ('D', 'R'):
                logs = scores['arms'][arm]['transfers']
                for e, n, trials in zip(events[:-1], events[1:], logs, strict=True):
                    audit_transfer(stats, e, n, trials, root, tape['seed'])
        if name == 'opportunity':
            for path, result in zip(fit['paths'], scores['paths'], strict=True):
                deployment(stats, result, tasks, path['champion'], path['cost'])
                stats['paths'] += 1
            require(scores['oracle'] == max(scores['paths'], key=lambda r: r['solved']/r['total']),
                    'false ceiling')
            solved['oracle'] += scores['oracle']['solved']
    require(len(roots) == COUNTS[name] == summary['pairs'], 'wrong paired count')
    for a, count in solved.items():
        reported = summary['metrics'][a] if name == 'opportunity' else summary['curves'][a][-1]
        require(count == reported['solved'], 'coverage mismatch')
    return summary


def audit(out):
    stats = Counter()
    require(read(out/'lock.json') == design(), 'design drift')
    parent = digest(design())
    for name in COUNTS:
        result = audit_stage(out/name, name, parent, stats)
        parent = digest(result)
        if not result['passed']:
            for later in list(COUNTS)[list(COUNTS).index(name)+1:]:
                require(not (out/later).exists(), 'unexpected post-gate stage')
            break
    require(read(out/'decision.json') == dict(last_stage=name, result=parent,
                                             passed=result['passed']), 'changed decision')
    return dict(stats)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, default=OUT)
    parser.add_argument('--save', action='store_true')
    args = parser.parse_args()
    evidence = audit(args.out)
    target = args.out/'audit.json'
    if args.save:
        write(target, evidence)
    else:
        require(read(target) == evidence, 'audit drift')
    print(evidence)
