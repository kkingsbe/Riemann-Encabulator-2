"""Pre-lock feasibility of a routing advantage over all matching joins first."""
from collections import Counter
from .catalogue import HERE
from .policy import ALLOCATIONS, VARIANTS, attempt, bank
from .reach import save


def counts(k, variant):
    def pattern(r, t):
        return ''.join(str(int(bool(attempt(k, r, t, a, variant)[0]))) for a in ALLOCATIONS)
    table = Counter(pattern(*pair) for pair in bank()[k])
    return dict(counts=table, extra=sum(n for s, n in table.items() if '1' in s and s[-1] == '0'))


if __name__ == '__main__':
    result = {str(k): [counts(k, j) for j in range(VARIANTS)] for k in (6, 7)}
    save('ceiling.json', result)
    print({k: [row['extra'] for row in data] for k, data in result.items()})
