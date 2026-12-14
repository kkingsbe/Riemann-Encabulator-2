"""Exact cost and derivation for every reachable prefix of an operation."""
from ..integrals.fields import digest, require
from ..integrals.solver import inputs, solve
from .algebra import ATOMS, System, trace


def measure(case):
    field, terms = inputs(case)
    full = {k: solve(field, terms, k) for k in ('sparse', 'peel')}
    known = bool(full['sparse']['answer'])
    face = solve(field, [m for m in terms if 0 in m], 'peel')
    full['face'] = dict(work=len(terms)+face['work']+(0 if face['answer'] else full['peel']['work']),
                        answer=face['answer'] or full['peel']['answer'])
    node = System(field, terms)
    full['complete'] = trace(('complete',), node)
    require(all(bool(x['answer']) == known for x in full.values()), 'fixed disagreement')
    states = {}

    def visit(s, name, proof):
        answer, terminal = s.finish()
        require(bool(answer) == known, 'changed decision')
        record = states[name] = dict(dim=len(s.cols), rows=len(s.rows), answer=answer,
                                     finish=terminal, effect=proof, steps={})
        if len(name) == 4 or not s.cols:
            return
        for op in ATOMS:
            out = s.clone()
            tape, price = out.sweep(op)
            record['steps'][op] = [price, tape]
            if tape:
                visit(out, name+op, digest([proof, op == 'D', tape]))

    visit(node, '', '')
    return dict(full=full, face_only=face['answer'], setup=node.cost,
                positive=known, states=states)


def evaluate(row, code):
    from .language import enabled
    states = row['states']
    bill = row['setup']
    initial = states['']['dim']
    path = ''
    for i in range(0, len(code), 2):
        if i:
            bill += 1
            if not enabled(code[i-1], states[path]['dim'], initial):
                continue
        price, steps = states[path]['steps'][code[i]]
        bill += price
        if steps:
            path += code[i]
    return dict(path=path, answer=states[path]['answer'], work=bill+states[path]['finish'])
