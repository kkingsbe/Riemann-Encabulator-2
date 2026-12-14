# Study 8H-C · Can a saved partial proof open a new family?

**Four maps reach two family relations that strict composition cannot reach at any depth.** The system can reuse a verified three-map result to reach both. The learned ordering still loses to a fixed order, and empirical selection produces exactly the same executable checks. We have evidence for reuse of a mathematical result. We still lack evidence that a discovered method improves the next discovery.

[Protocol](PROTOCOL.md) · [Proof and finite bounds](THEOREM.md) · [Fitted program and derivation](results/fit.json) · [Paired results](results/summary.json) · [Audit](results/audit.json) · [Roadmap](../ROADMAP.md)

## What changed

A map translates the local update rule of one cellular automaton into another. Width is the size of its input window. A family groups rules related by reflection or color exchange. Finding a wider translation between known families is different from finding a new directed relation between families.

The [compiler](compiler.py) rechecks the [8H-B proof record](../conjectures/results/fit.json), derives necessary conditions on the five interior intervals of ABCD and searches for an order of checks. The [interpreter](engine.py) carries a pending table, its leaf indices and open obligations. Only a final call to the unchanged [verifier](../depth/enumerate.cpp) after exact rule matching and the outer family check can issue a verified result. We supplied the construction, proof rules, grammar and objective.

All 37,904 eligible development paths yielded just 12 successes. The certified search scored 11,085 programs. The empirical search scored 26,196 including unproved alternatives. Both chose to check whether the two extreme input bits matter in AB, BC, CD and then BCD. Neither chose a word test. The [source lock](results/lock.json) preceded fitting and the [random seed](results/seed.json) followed it. See the [protocol](PROTOCOL.md) for prior exploration and costs.

## What is reachable

Before fitting, two exploratory examples established opportunity. The [strict closure](results/reach.json) tested all 14,604 eligible joins in the relevant part of the 7,025-map bank. It stopped at 632 maps. No strict tree reaches **36 → 200** or **72 → 200** at any depth. Neither pair occurs among the 82 starting family pairs or the 93 in the union with the three comparison archives. Four leaves suffice and are necessary here. Direct four-map construction can also reach both.

For example, leaves 105, 78 and 69 make a valid width-10 map from 4 to 200. Prepending leaf 321 reaches 72 → 200 at width 13. Prepending leaf 539 reaches 36 → 200 at width 14. In both paths the first two maps together never output 111. That defect would disqualify the intermediate as a standalone answer. The complete result passes every check.

## Fresh assessment

All nine deployments ran in separate processes. The five panels contained 14,602 paths. The compiled operation preserved all 54 direct successes. The target panels used fresh paths for the two known opportunities. The transfer panels used other source families excluded from fitting and the target search.

| Panel | Leaf widths | Paths tested | Valid | Family relations beyond the starting bank | Budgeted solves, compiled / fixed nested |
| --- | --- | ---: | ---: | ---: | ---: |
| Target 15 | 6444 | 4,096 | 51 | 2 | 257 / 289 |
| Target 16 | 6544 | 4,096 | 0 | 0 | 0 / 0 |
| Transfer 15 | 6444 | 1,292 | 1 | 0 | 82 / 128 |
| Transfer 17 | 6644 | 2,106 | 0 | 0 | 0 / 0 |
| Transfer 19 | 6664 | 3,012 | 2 | 0 | 256 / 256 |

The 51 target successes include 34 for family 36 and 17 for family 72. The three transfer successes widen familiar relations 76 → 4, 162 → 160 and 232 → 160. Only three of 217 transfer tasks contained a solution. Even an oracle could solve at most 384 of the 27,776 repeated assignments. The 46-solve deficit comes entirely from the width-15 task 76 → 4. The shuffles are repeated orders of the same lists. This sparse sample cannot support broad claims about generalization.

## What did the proof buy?

All methods saw the same paths and the same 128 orders per literal pair. The budget was 24 × 2^k row units per assignment at width k. Work below is in millions of logical units on transfer. The first sweep includes synthesis once. Ten sweeps reuse the fitted program. Fixed methods receive free selection. The solve column counts execution within the paired budgets, with the synthesis cost assessed separately.

| Method | Execution | First sweep | Ten sweeps | Solves |
| --- | ---: | ---: | ---: | ---: |
| Direct construction | 3,839.11 | 3,839.11 | 38,391.12 | 73 |
| 8H-B fixed order on ABC and BCD | 533.17 | 533.17 | 5,331.65 | 363 |
| 8H-B empirical order on ABC and BCD | 191.80 | 191.80 | 1,918.02 | 384 |
| Balanced prefix first | 338.82 | 338.82 | 3,388.22 | 331 |
| Fixed nested checks | 88.25 | 88.25 | 882.46 | 384 |
| Compiled with proof | 116.31 | 2,059.24 | 3,106.04 | 338 |
| Empirical selection | 116.31 | 2,066.72 | 3,113.52 | 338 |
| Proof removed | 88.25 | 88.25 | 882.46 | 384 |
| Proof restored | 116.31 | 2,059.24 | 3,106.04 | 338 |

The proof-guided search used 46.36% less charged work than direct construction on the first sweep. Execution alone used 31.80% more work than the strongest fixed method. Withdrawal disabled the certified operation and activated the development-selected nested fallback. Restoration reproduced the entire original trace. The empirical match shows the same order could be learned without the certificate. The proof supplies a reason to trust a rejection. No comparison met every prespecified superiority requirement.

The fixed nested method also tests CD coverage and the endpoints of ABC before BCD, then BCD coverage. On transfer it sent 34 candidates to the final checker, against 133 for the fitted method. The independent [audit](audit.py) reconstructed all decisions and bills in natural word order and checked the local update equation on 9,200,730,112 assessment inputs, including rejected paths.

The [training clock](results/training_clock.json) recorded 6.12 seconds of common evidence generation, 1.76 for proof checking and certified selection and 1.51 for empirical selection. The [compiled deployment](results/compiled_clock.json) took 0.450 seconds to load and 0.240 to execute on transfer. The [nested method](results/nested_clock.json) took under 0.001 seconds to load and 0.204 to execute. These are single observations excluding shared setup. Replay checks exact decisions and logical bills. It does not demand equal elapsed times.

## What the samples missed

A separate [post-run census](results/cascade.json) tried all 273,760 four-leaf paths to the two target families. It found 1,194 successful paths and **398 distinct statements**. Only widths 13 through 15 succeeded. No four-leaf path to either target succeeds at widths 16 through 19 in this bank. Longer chains remain open.

Of 6,380 possible three-leaf endings, 874 passed complete verification. A fresh process rechecked and reused the [saved tables](results/suffixes.json.gz) with ordinary strict composition. Exactly 90 helped and 45 served both relations. We recovered all 398 outputs using only 30 saved tables in 1,260 joins. The [minimum certificate](results/cover.json) exhibits 30 disjoint sets of alternatives, each forced by at least one requested output. This is a hindsight bound for that one-join reconstruction task. Finding the library prospectively is still an open search problem.

## Reproduce

Run from the fork root with Python 3.12, NumPy 2.3.5 and a C++17 compiler. The archived Windows run used Clang. On Linux set CXX if needed. No network or model calls are required. The [workflow](../../../.github/workflows/recursive-research.yml) includes these steps.

```sh
python -B -m unittest research.recursive.operations.test_operations
python -B -m research.recursive.operations.run replay
python -B -m research.recursive.operations.audit
python -B -m research.recursive.operations.cascade library
python -B -m research.recursive.operations.cascade census
python -B -m research.recursive.operations.cover
```

For a fresh assessment pass the same new directory to each command. Keep the independent target census separate from fitting.

```sh
python -B -m research.recursive.operations.run lock --out fresh-dir
python -B -m research.recursive.operations.run fit --out fresh-dir
python -B -m research.recursive.operations.run test --out fresh-dir
python -B -m research.recursive.operations.audit --out fresh-dir
```

All 193 local regression tests passed, including 21 new ones. Replay reproduced the fitted programs, intervention logs, proposal lists and scores. Remote Linux CI remains untested.

## Decision

Keep Study 9 on hold. For 8I, first establish headroom against the fixed methods. Reserve multiple independently solvable sources. Give the proof-guided method a chance to avoid building tables altogether, and compare against an empirical search with the same options. The minimum library can serve as a separate diagnostic for predicting useful intermediates without access to their descendants.
