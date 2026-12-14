# Closed Loop 7E · A learned proof rule helps discover a better one

[Blocker register](../../BLOCKERS.md) · [Frozen protocol](PROTOCOL.md) · [Worked proof](THEOREM.md) · [Assessment](results/assessment/summary.json) · [Independent audit](results/audit.json) · [Further tests](results/stress.json)

**Blocker 2 passes its bounded exit test.** The engine found necessary conditions on moves in a combinatorial proof search. Each condition became an executable rule for discovering further conditions of the same type. On 64 new theories, removing the first improvement reduced on-budget discoveries of its successor from 56 to three. Removing the second reduced discoveries of the third from 58 to 35. The final procedure reduced work on new problems by 7.62% relative to its predecessor.

This is evidence for two causal improvements within a supplied proof language. The underlying enumeration, rule format and choice of the next mathematical problem remain human designs. The experiment does not establish open-ended progress or show that the polynomial learner from [Loop 7D](../observables/README.md) improves its own coordinate proposals.

## What improved

Find the shortest increasing sequence of integers with given first two gaps, all gaps between one and six, no three-term arithmetic progressions and additional forbidden triples. Prove an optimum or impossibility for every possible initial pair. A proof for one window bounds the width required to place that same sequence of gaps anywhere inside a longer word.

The output is a proof-carrying proposal program. When considering a move, the solver can now exclude it before opening a branch. In [one example](THEOREM.md), after a gap of one, the first program raised the width required to try a gap of two from nine to 13. The next search used rules like this to prove sharper conditions on longer windows. A single loop ran from three to eleven gaps, recording A after seven, B after nine and C after eleven. Each checkpoint is a cumulative procedure with multiple rules. No interpreter change intervened.

## Six primary comparisons

Each entry is the mean fractional reduction in modeled work across paired theories. Intervals are paired 99.2% bootstrap intervals. The [development](results/development/summary.json) and [pilot](results/pilot/summary.json) gates passed before assessment. Each assessment family contained 32 distinct theories. The direction replicated in both families for every primary comparison.

| Objective | Comparator | Mean saved | Interval | Wins / 64 |
| --- | --- | ---: | --- | ---: |
| Discover B using A | Cheapest withdrawal of A | 30.88% | 29.71–32.16% | 64 |
| Discover B using A | Best fixed or reduced policy | 10.92% | 9.24–12.59% | 64 |
| Discover C using B | Cheapest withdrawal of B | 21.30% | 19.66–22.98% | 64 |
| Discover C using B | Best fixed or reduced policy | 17.07% | 15.18–18.97% | 64 |
| Fresh solver using C | B | 7.62% | 6.04–9.22% | 63 |
| Fresh solver using C | Best fixed or reduced policy | 8.13% | 6.50–9.81% | 62 |

At 230,000 units, B was complete in **56** runs with A, **3** after withdrawal and **38** for the strongest fixed or reduced comparison. At 560,000, C was complete in **58**, **35** and **45** respectively. All searches eventually proved the same full tables within the larger measurement ceiling. The gains concern how soon verified methods become available. They do not imply the other searches could never discover them.

## Could the solver recover?

Rebuild the rest of the chain from the same problem after removing the selected publication. Permit immediate continuation with new admissions, recovery of the last missing row or complete rediscovery. Give the comparator the cheapest of the three on each theory. Complete regeneration was cheapest in 56 of 64 withdrawals of A. Proceeding immediately was cheapest in the other eight and all 64 withdrawals of B. Restoring either publication reproduced the original descendants, including their ledgers. All 128 full rediscoveries also reproduced the originals.

The effect persists without any verifier charges. The proposal costs fell 26.63% and 16.78% at the two links. In a separate [diagnostic](stress.py), leave every proof with the checker and hide only the corresponding change to the proposal generator. The original generator saved 19.85% and 11.29% of total work relative to those two interventions, with a gain on every theory. This directly tests whether the machine changed the way it searched.

## Practical alternatives and limits

Mean work in thousands of units, rounded. Training includes all three publications. The fresh questions add a previously unseen forbidden triple and three blocked absolute positions. Every solver proves the 72 new optima or impossibilities for twelve and thirteen gaps. All measures include internal proof checks, failed branches and book handling. [Timing](results/assessment/time.json) covers all assessment arms and interventions together, about 26 seconds elapsed and 97 worker CPU seconds on the original four-worker run.

| Procedure | Training | Fresh | Combined |
| --- | ---: | ---: | ---: |
| Flat search with forward checking | 1,464 | 1,393 | 2,857 |
| Fixed adjacent-gap bound | 1,210 | 1,258 | 2,468 |
| Learned uniform span | 1,061 | 1,173 | 2,233 |
| First-gap bounds, ascending | 932 | 1,099 | 2,031 |
| First-gap bounds, price order | 933 | 1,102 | 2,035 |
| Fixed progression rules supplied free | 829 | 1,046 | 1,875 |
| Direct implementation with two-gap feedback | 738 | 1,017 | 1,755 |
| Learned two-gap rules, price order | 719 | 970 | 1,688 |
| **Learned two-gap rules, ascending** | **715** | **960** | **1,675** |

The direct implementation also uses the earlier discoveries. The full system saved only 4.36% against it on average across complete paired runs. Price ordering cost less than full while discovering B. Learning C cost about 431,000 work units, while using C saved about 76,000 units per fresh batch compared with B. Stopping after B is cheaper for a single subsequent batch if C has no independent value. This leaves [blocker 4](../../BLOCKERS.md) open.

The strongest single transfer reversal against B occurred on assessment run 44, counting from one. C used 714,679 units to B's 709,430. The post-assessment test at fourteen and fifteen gaps reduced the mean saving to 5.39%, with 55 wins in 64 cases. The smaller advantage on longer inputs cautions against extrapolating the trend. Logical costs approximate compute and exclude orchestration. Both families share the same progression condition. Fresh tasks strengthen the hypotheses, a favorable condition for reusing necessity proofs. Generalization outside this setting is [blocker 3](../../BLOCKERS.md).

## Reproduce

From the Encabulator checkout with Python 3.12 and its standard library, run the following commands. Add `--workers 1` to the last three commands for low-memory machines.

```text
python -m unittest research.recursive.persistent.envelopes.test_envelopes
python -m research.recursive.persistent.envelopes.study replay
python -m research.recursive.persistent.envelopes.audit
python -m research.recursive.persistent.envelopes.stress
```

Replay checks the [source lock](results/lock.json), both compressed streams in each stage and the [first assessment journal](results/example/00000003.json). The separate audit searched for counterexamples to 25,344 distinct assessment claims directly, including 4,736 impossibilities. It also checked 255,167 saved witness occurrences across searches and rebuilds. To generate an independent experiment in a new directory use `python -m research.recursive.persistent.envelopes.study run --out ../envelope-replication`. Files are created exclusively.

To reload the first journal and inspect the program for the next horizon, run this Python snippet from the same directory. Use `certify` before compiling an externally supplied book. A hash alone does not establish validity.

```python
from research.recursive.persistent.envelopes import engine, search
from research.recursive.persistent.envelopes.core import Meter
from research.recursive.persistent.envelopes.study import OUT

book = engine.restart(OUT / "example")
engine.certify(book)
moves = search.program(engine.unpack(book), 12, "full", Meter())
print(moves[10, 1])  # pairs of required width and proposed gap
```
