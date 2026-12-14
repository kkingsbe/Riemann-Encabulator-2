"""Cost and opportunity diagnostics on Loop 4 public traces. No fitting."""
from collections import Counter
import gzip
import json

from ..library import digest, encode, require
from ..reductions.checker import certify, verify_use
from ..reductions.engine import load
from ..reductions.miner import BEAM, PAIR_LIMIT, binding, sources
from ..reductions.rules import Fact, normalize
from ..reductions.solver import prepare, add_equations, finish, LEGACY, POLICY, features
from ..reductions.study import OUT, read
from ...deductions.algebra import cancel
from ...loop3.domain import certificate, verify_answer

SUMMARY = read(OUT/'summary.json')
PAYLOAD = read(OUT/'operations.json')
BOOK = load(PAYLOAD)


def prior():
    with gzip.open(OUT/'proofs.json.gz') as f:
        records = json.load(f)
    require(digest(records) == SUMMARY['evidence'] and digest(PAYLOAD) == SUMMARY['operations'],
            'prior drift')
    return records


def overlap_budget(rows, work):
    """An inverted bit index identifies pairs with two or more common positions."""
    slots = {}
    for i, row in enumerate(rows):
        once = twice = 0
        for c in row:
            mask = slots.get(c, 0)
            twice |= once & mask
            once |= mask
            slots[c] = mask | (1 << i)
            work['index'] += 2
        while twice:
            bit = twice & -twice
            twice ^= bit
            work['hits'] += 1
            yield bit.bit_length()-1, i


def products(root, key, ids, pivots, cache, stats):
    """Share equal partial products within one field. Keep the separate use checker."""
    body = BOOK.records[key]
    rows = [root.rows[i] for i in ids]
    weights = []
    for polynomial in body['weights']:
        weight = 0
        for term in polynomial:
            slots = sorted((ids[k], p) for k, p in zip(term[1:], pivots))
            factor = root.rows[slots[0][0]][slots[0][1]]
            stats['factors'] += 1
            for j, (r, p) in enumerate(slots[1:], 2):
                key = tuple(slots[:j])
                stats['factors'] += 1
                stats['possible_multiplies'] += 1
                if key in cache:
                    factor = cache[key]
                    stats['reused'] += 1
                else:
                    factor *= root.rows[r][p]
                    cache[key] = factor
            weight += term[0]*factor
        weights.append(weight)
    if not all(weights):
        return None
    total = Counter()
    for r, w in zip(rows, weights):
        for k, v in r.items():
            total[k] += w*v
    out = {j: v for j, v in total.items() if v}
    if not out:
        return None
    verify_use(body, rows, pivots, weights, out)
    stats['combine'] += sum(map(len, rows))
    stats['verification'] += (sum(map(len, rows))+sum(map(len, body['weights']))*len(pivots)
                              + len(ids)*len(pivots)+len(out))
    return normalize(out), weights


def indexed(root, mode, stats):
    """Preserve the original pair order and beam for both algorithms."""
    old, layer, results, cache = [], sources(root.rows), [], {}
    stats['scan'] += len(root.rows)+sum(len(f.row) for f in layer)
    known = {f.signature() for f in layer}
    for _ in range(max(BOOK.depths.values())):
        n = len(old)
        facts = old+layer
        positions = []
        for i, j in overlap_budget([f.row for f in facts], stats):
            if j < n:
                continue
            # Same ordinal as combinations(layer, 2), then layer x old.
            m, x, y = len(layer), i-n, j-n
            position = (x*(2*m-x-1)//2+y-x-1 if i >= n else m*(m-1)//2+y*n+i)
            if position < PAIR_LIMIT:
                positions.append((position, i, j))
        pending = {}
        for _, i, j in sorted(positions):
            a, b = facts[i], facts[j]
            match = binding(root.rows, a, b, stats)
            if match is None:
                continue
            masks, ids, pivots, width = match
            if mode == 'direct':
                p, = set(pivots)-set(a.pivots)-set(b.pivots)
                out, bill = cancel(a.row, b.row, p)
                stats['combine'] += bill
                key, row = 'direct', normalize(out)
            else:
                key = BOOK.dispatch.get(masks)
                if not key or BOOK.records[key]['parents'] != sorted([a.producer, b.producer]):
                    continue
                hit = products(root, key, ids, pivots, cache, stats)
                if not hit or len(hit[0]) != width:
                    continue
                row = hit[0]
            item = Fact(key, ids, pivots, row)
            sig = item.signature()
            if sig not in known:
                pending.setdefault(sig, item)
        layer = [pending[s] for s in sorted(pending, key=lambda s: (len(s), s))[:BEAM]]
        if not layer:
            break
        known.update(f.signature() for f in layer)
        results.extend(layer)
        old = facts
    return results


def prefixes(entry, stats):
    """Price every recorded prefix. Grant free choice, lookup, checking and stopping."""
    original = entry['runs']['none']['work']
    best = original
    case = entry['entry']['case']
    root, _ = prepare(case)
    run = entry['runs']['learned']
    stats['skip'] += original
    stats['all'] += run['work']
    stats['free_choice'] += min(original, run['work'])
    stats['free_bundle'] += min(original, run['work']-sum(run['charges'].values()))
    if not root.rows:
        return
    for mode in ('learned', 'direct'):
        cost = Counter()
        facts = indexed(root, mode, cost)
        old = entry['runs'][mode]
        require([f.signature() for f in facts] ==
                [tuple(map(tuple, t['result'])) for t in old['trace']], 'index drift')
        price = sum(v for k, v in cost.items() if k not in ('possible_multiplies', 'reused'))
        stats[mode+'_index_delta'] += price-sum(old['charges'].values())
        if mode == 'learned':
            stats.update(cost)
    flags, inspect = features(root.field, case['degree'])
    _, depth = LEGACY.route(POLICY['root'], flags)
    root.cost += inspect+depth
    short = []
    cert = certificate(case)
    solved = False
    for trace in run['trace']:
        if len(trace['result']) > 2:
            continue
        stats['prefixes'] += 1
        stats['after_solved'] += int(solved)
        short.append(dict(trace['result']))
        node = root.clone()
        add_equations(node, short)
        node.sweep('S')
        solved |= not node.rows
        result = finish(node, run['strategy'])
        verify_answer(cert, result)
        require(bool(result['answer']) == bool(run['answer']), 'prefix drift')
        best = min(best, result['work'])
    stats['prefix_saving'] += original-best


def profile():
    records = prior()
    stats = Counter()
    for item in records:
        prefixes(item, stats)
        stats.update({'old_overlap': item['runs']['learned']['charges'].get('overlap', 0)})
    stats['discovery'] = SUMMARY['status']['work']
    stats['load'] = len(encode(PAYLOAD))
    stats['prove'] = sum(certify(body, BOOK.records)*len(body['masks'])
                         for _, body in PAYLOAD['operations'])
    stats['lower'] = 2
    stats['direct'] = sum(item['runs']['direct']['work'] for item in records)
    stats['at_50'] = 50*stats['prefix_saving']
    return dict(stats)


def opportunity():
    """Fix the 90% rule's old state trajectory. Price the better isolated action."""
    from .scheduler import Scheduler
    records = sorted(prior(), key=lambda e: digest(['development', e['entry']['case']]))
    fixed, cold = Scheduler('fixed', -1), Scheduler('cold', -1)
    total = Counter()
    for item in records:
        case = item['entry']['case']
        a, b = fixed.process(case), cold.process(case)
        require(a['answer'] == b['answer'], 'development decision drift')
        total['fixed'] += a['work']
        total['cold'] += b['work']
        total['best_individual'] += min(a['work'], b['work'])
        total['failed_attempts'] += int(a['event'] == 'fallback')
    total['margin'] = total['fixed'] - total['best_individual']
    return dict(total)
