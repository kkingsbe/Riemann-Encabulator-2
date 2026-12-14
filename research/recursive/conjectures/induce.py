"""Counterexample-guided search for necessary conditions of a successful completion."""
from .evidence import unpack
from ..scaling.policy import require

ROLES = ('prefix', 'suffix')
FEATURES = ('low', 'high', 'coverage', 'classes')
FULL = (1 << 16)-1


def bits(mask):
    return [1 << i for i in range(16) if mask >> i & 1]


def refine(candidates, model):
    """Restore consistency by all one-literal extensions, then keep the strongest clauses."""
    require(0 < model <= FULL, 'empty output language')
    options = set()
    for candidate in candidates:
        if model & candidate:
            options.add(candidate)
        else:
            options.update(candidate | bit for bit in bits(model))
    minimal = []
    for m in sorted(options, key=lambda a: (a.bit_count(), a)):
        if not any(a & m == a for a in minimal):
            minimal.append(m)
    return minimal


def reachable(mask, reverse):
    # A 4-bit word goes from its high three bits to its low three bits.
    seen = {0}
    for _ in range(8):
        for i in range(16):
            a, b = i >> 1, i & 7
            if reverse:
                a, b = b, a
            if mask >> i & 1 and a in seen:
                seen.add(b)
    return seen


def countermodel(role, clause):
    """Maximal possible support after forbidding every word named by the conjecture."""
    allowed = FULL ^ clause
    live = reachable(allowed, False) & reachable(allowed, True)
    if not (allowed & 1) or len(live) < (8 if role == 'suffix' else 2):
        return None
    return sum(1 << i for i in range(16)
               if allowed >> i & 1 and i >> 1 in live and i & 7 in live)


def learn_role(role, examples, generalize=True):
    candidates = bits(FULL)
    history = []
    atoms = set(FEATURES)
    atom_log = {}
    for path, value in examples:
        for feature in value.pending:
            if feature in atoms:
                atoms.remove(feature)
                atom_log[feature] = path
        wrong = [m for m in candidates if m & value.words == 0]
        if wrong:
            history.append(dict(kind='concrete', path=path, support=value.words,
                                refuted=wrong))
            candidates = refine(candidates, value.words)
    empirical = list(candidates)
    while generalize:
        for m in candidates:
            model = countermodel(role, m)
            if model is not None:
                history.append(dict(kind='abstract', support=model,
                                    refuted=[v for v in candidates if not (model & v)]))
                candidates = refine(candidates, model)
                break
        else:
            break
    # Any unrefuted atom still needs an independent proof rule before use.
    return dict(atoms=sorted(atoms), rejected=atom_log, empirical=empirical, proven=candidates,
                history=history)


def induce(evidence, generalize=True):
    halves = unpack(evidence)
    good = [row[:3] for row in evidence['paths'] if row[4] == 0]
    require(good, 'no positive examples')
    return {name: learn_role(name, [(p, halves[tuple(p[j:j+2])]) for p in good], generalize)
            for j, name in enumerate(ROLES)}
