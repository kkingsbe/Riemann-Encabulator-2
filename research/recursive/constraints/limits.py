"""Post-run finite bounds and comparison on identical transfer recipes."""
from itertools import combinations

from ..codes.truth import REPS
from ..routing.catalogue import index, joins, lemmas
from ..scaling.policy import digest, require
from ..structural.audit import independent
from .domain import HERE, construct, panels
from .proof import reference_mask, parents
from .run import load, save, stream, validate
from .synthesis import HAND, LITERALS, predictions


def minimum(bits):
    target = 0
    for mask in bits:
        target |= mask
    for size in range(4):
        answers = []
        for choice in combinations(range(len(bits)), size):
            hits = 0
            for i in choice:
                hits |= bits[i]
            if hits == target:
                answers.append(list(choice))
        if answers:
            return answers
    raise ValueError('expected coverage by three consecutive tests')


def calculate(out):
    validate(out, 'fit')
    validate(out, 'test')
    proof = load(out/'proof.json')
    src, dst, _ = index()
    bits = [0]*len(LITERALS)
    remaining = []
    transfer = set(panels()['transfer'])
    fresh = union = number = 0
    for r in sorted(src):
        for t in sorted(dst):
            if REPS[r] == REPS[t]:
                continue
            for i, j in joins(8, r, t):
                flag = 1 << number
                number += 1
                if (r, t) in transfer:
                    fresh |= flag
                answers = predictions(i, j)
                for n, result in enumerate(answers):
                    if result:
                        bits[n] |= flag
                        union |= flag
                if not any(answers):
                    table = construct((i, j))
                    cost, _, _, missing, ends = independent(8, r, t, table)
                    if not cost:
                        continue
                    p, f = lemmas()[i][:2]
                    q, g = lemmas()[j][:2]
                    require(not ends and missing, 'unexpected endpoint')
                    for d in range(6, q+3):
                        possible = reference_mask(p, f, q, (1 << d)-1)
                        reached = {o for x, o in parents(q, g) if x in possible}
                        if len(reached) != 8:
                            remaining.append(dict(pair=[r, t], join=[i, j], span=d, missing=missing))
                            break
    require(number == proof['counts']['joins'] and
            len(remaining)+union.bit_count()+proof['counts']['valid'] == number, 'partition')
    hand = bits[HAND[0]]
    differences = []
    for model in proof['programs']:
        a, b = model['program']
        rejected = bits[a] | bits[b]
        require(rejected.bit_count() == model['rejected'], 'count mismatch')
        differences.append(dict(program=[a, b], vs_hand=((rejected ^ hand) & fresh).bit_count(),
                                vs_union=((rejected ^ union) & fresh).bit_count()))
    # Factor the difference between rankers into actual menu choices and the
    # effect of changing only the rejection rule on a fixed list.
    matched = different = wins = losses = fallback = matched_fallback = 0
    for fit, test in zip(stream(out, 'fit'), stream(out, 'test'), strict=True):
        learned, other = (fit['methods'][a] for a in ('learned', 'hand'))
        same = learned['spec'][0] == other['spec'][0]
        active = learned['accepted'] and other['accepted']
        for _, _, tools, _ in test['panels']['transfer']:
            delta = int(bool(tools[0][1]))-int(bool(tools[2][1]))
            if same and active:
                matched += 1
                different += int(tools[0] != tools[2])
            if not active:
                fallback += delta
                if same:
                    matched_fallback += delta
            wins += delta > 0
            losses += delta < 0
    return dict(minimal=minimum(bits), union=union.bit_count(), remaining=remaining,
                fresh_joins=fresh.bit_count(), fresh_rejections=(union & fresh).bit_count(),
                differences=differences, matched=matched, different=different, wins=wins, losses=losses,
                fallback_net=fallback, same_menu_fallback_net=matched_fallback)


if __name__ == '__main__':
    dest = HERE/'results'
    path = dest/'limits.json'
    data = calculate(dest)
    if path.exists():
        require(digest(load(path)) == digest(data), 'finite bounds drift')
    else:
        save(path, data)
    print(data)
