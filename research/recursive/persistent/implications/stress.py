"""Post-assessment robustness checks. Preserve structural caches across questions."""
from statistics import mean
from .study import OUT, read, write, entries, sealed
from .tasks import FAMILIES
from .policy import MODES
from .solve import solve
from ..library import require


def evaluate(rows, frozen):
    caches = {m: {} for m in MODES}
    passes = []
    for cycle in range(2):
        data = []
        for row in rows:
            charges = {}
            for mode in MODES:
                event = solve(row['question'], frozen if mode == 'transfer' else None,
                              mode, cache=caches[mode])
                for k in ('moves', 'proof', 'nodes', 'result'):
                    require(event[k] == row['scores'][mode][k], 'cache changed answer')
                charges[mode] = event['total']
            data.append(charges)
        methods = [m for m in MODES if m != 'transfer']
        reference = [min(line[m] for m in methods) for line in data]
        actual = [line['transfer'] for line in data]
        equal = sum(x == y for x, y in zip(actual, reference))
        if cycle:
            require(all(x == line['direct8'] for x, line in zip(actual, data)), 'warm mismatch')
        passes.append(dict(best_control_saving=mean(1-x/y for x, y in zip(actual, reference)),
                           batch_saving=1-sum(actual)/sum(reference),
                           directed_rebuild_saving=mean(1-x/line['direct8'] for x, line in zip(actual, data)),
                           wins=sum(x < y for x, y in zip(actual, reference)), ties=equal,
                           costs=data))
    return dict(retained=passes[0], hot=passes[1], profiles=len(caches['transfer']))


if __name__ == '__main__':
    frozen = sealed(OUT)
    doc = {}
    for f in FAMILIES:
        doc[f] = evaluate(list(entries(OUT/'assessment'/(f+'.jsonl.gz'))), frozen)
        for part in ('retained', 'hot'):
            print(f, part, doc[f]['profiles'], {k:v for k,v in doc[f][part].items() if k != 'costs'})
    path = OUT/'stress.json'
    if path.exists():
        require(doc == read(path), 'different cache diagnostic')
    else:
        write(path, doc)
