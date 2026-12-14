"""Specialist comparison. Inline the longest proved window in an ordinary DFS."""
from .core import G, INF, PAIRS


def solve(k, known, table, blocked, meter):
    last = max(known, default=2)
    costs = {j: [cell[0] for cell in row] for j, row in known.items()}
    minima = {j: min(row) for j, row in costs.items()}
    meter.pay('index', len(costs)*G*G*2)
    holes = sum(1 << x for x in blocked)
    result = []

    def go(marks, todo, forbidden):
        nonlocal answer, limit
        x = marks[-1]
        previous = x-marks[-2]
        size = min(todo+1, last)
        row = costs.get(size)
        extra = todo+1-size
        rest = minima.get(extra, extra+extra//2)
        start = (previous-1)*G
        meter.pay('expand', 10)
        for d in range(1, G+1):
            meter.pay('guard', 3)
            z = x+d
            if (forbidden >> z) & 1:
                continue
            if row:
                if marks[-2]+row[start+d-1]+rest >= limit:
                    continue
            elif z+todo-1 >= limit:
                break
            if todo == 1:
                answer = marks+[z]
                limit = z
                meter.pay('incumbent', k+1)
                break
            mask = forbidden
            for v in marks:
                mask |= table[z][v]
            meter.pay('propagate', 2*len(marks)+3)
            go(marks+[z], todo-1, mask)

    for a, b in PAIRS:
        limit, answer = INF, None
        meter.pay('prefix', 10)
        if not (holes >> a & 1 or (holes | table[a][0]) >> (a+b) & 1):
            go([0, a, a+b], k-2, holes | table[a][0] | table[a+b][0] | table[a+b][a])
        result.append([limit, answer])
    return result
