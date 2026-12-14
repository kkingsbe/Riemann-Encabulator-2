"""Post-run finite closure bound and an original-only, three-map control."""
import argparse
import json
from collections import Counter, defaultdict
from pathlib import Path
from time import perf_counter_ns

from ..codes.truth import REPS
from ..scaling.policy import canonical, digest, require
from .run import OUT, archive, catalogue, read, write
from .symbolic import Diagram, Map


def recover(maps, logs, n):
    """Slow independent alternative to the bit-set intervention."""
    edges = [(r, t) for k, r, t, _ in maps]
    links = [(i, j, x) for log in logs for i, j, _, x, _ in log if x >= 0]
    links.sort(key=lambda ijx: maps[ijx[2]][0])
    answers = set()
    for removed in set(edges[:n]):
        active = {i for i in range(n) if edges[i] != removed}
        for i, j, x in links:
            if i in active and j in active:
                active.add(x)
                if edges[x] == removed:
                    answers.add(removed)
                    break
    return answers


def bound(data, audit, summary, n, cut=4):
    require(audit['graph'] == digest(data), 'wrong audit')
    require(len(audit['waves']) >= cut and all(z['remaining'] == 0 for z in audit['waves'][:cut]),
            'incomplete wave')
    maps = data['maps']
    logs = data['waves'][:cut]
    end = audit['waves'][cut-1]['maps']
    lo = audit['waves'][cut-2]['maps']
    edges = [(r, t) for k, r, t, _ in maps[:end]]
    familiar = set(edges)
    frontier = set(edges[lo:])
    # Every untried join has at least one endpoint in the frontier or its descendants.
    future = frontier.copy()
    while True:
        next_edges = {(r, t) for f in future for e in familiar | future
                      for (r, s), (u, t) in ((f, e), (e, f))
                      if s == u and REPS[r] != REPS[t]}
        if next_edges <= future:
            break
        future |= next_edges
    require(future <= familiar, 'possible new directed pair')
    require(all((r, t) in future for _, r, t, _ in maps[end:]), 'bound violated')
    recovered = recover(maps, logs, n)
    require(sorted(map(list, recovered)) == summary['waves'][cut-1]['recovered'], 'recovery drift')
    require(future.intersection(edges[:n]) <= recovered, 'possible new recovery')
    require(len(familiar) == summary['pairs'] and len(recovered) == len(summary['waves'][-1]['recovered']),
            'upper bound mismatch')
    return dict(complete_waves=cut, checked=sum(map(len, logs)), frontier=sorted(frontier),
                future=sorted(future), possible_hidden=sorted(future.intersection(edges[:n])),
                pairs=len(familiar), families=len({(REPS[r], REPS[t]) for r, t in familiar}),
                recoveries=len(recovered))


def flat(rows, frozen_pairs):
    """Enumerate triples of original maps directly with no intermediate admissions."""
    sources = defaultdict(list)
    for i, (_, _, r, _) in enumerate(rows):
        sources[r].append(i)
    count = Counter()
    output, statements = set(), set()
    work = 0
    samples = {}
    d = Diagram()
    for i, (_, _, r, s) in enumerate(rows):
        for j in sources[s]:
            for l in sources[rows[j][3]]:
                t = rows[l][3]
                if REPS[r] == REPS[t]:
                    continue
                if len(d.ops) > 100_000:
                    d = Diagram()
                a, b, c = [d.admit(*rows[x]) for x in (i, j, l)]
                before = d.work
                h = d.substitute(d.substitute(a.h, b.h), c.h)
                m = Map(a.k+b.k+c.k-2, r, t, h)
                kind = d.shape(m)
                work += d.work-before
                count[kind] += 1
                if kind == 'valid':
                    d.check_identity(m)
                    statements.add(tuple(d.statement(m)))
                    output.add((r, t))
                    if (r, t) not in frozen_pairs:
                        samples.setdefault((r, t), [i, j, l])
    return dict(counts=dict(count), paths=count.total(), work=work, maps=len(statements),
                all_pairs=len(frozen_pairs | output), new_pairs=sorted(output-frozen_pairs),
                witnesses=[[pair, samples[pair]] for pair in sorted(samples)])


def analyze(out):
    data = archive(out)
    rows = catalogue()
    n = len(rows)
    summary = read(out/'summary.json')
    proof = bound(data, read(out/'audit.json'), summary['recursive'], n)
    base = {(r, t) for _, r, t, _ in data['maps'][:summary['fixed']['total']]}
    start = perf_counter_ns()
    control = flat(rows, base)
    print('Flat control seconds', (perf_counter_ns()-start)/1e9)
    return dict(bound=proof, flat=control)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('out', type=Path, nargs='?', default=OUT)
    out = parser.parse_args().out
    result = analyze(out)
    path = out/'bounds.json'
    if path.exists():
        require(read(path) == json.loads(canonical(result)), 'bound drift')
    else:
        write(path, result)
    print(result)
