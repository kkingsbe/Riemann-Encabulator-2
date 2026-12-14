# Study 8H-A2. Recursion depth and saturation

**We verified ten successive compositions. All reachable rule pairs were already present after two.** A search from 512 original maps built a 16,860-map library under a fixed proposal budget. A separate depth-first probe reached width 34. A [proof of saturation](THEOREM.md) gives the exact limit of 220 directed rule pairs at any depth for these seeds and this rule. The maximum possible chain length is still open.

[Protocol](PROTOCOL.md) · [Search scores](results/summary.json) · [Independent audit](results/audit.json) · [Deep proof](results/descent.json) · [Counterexample](results/counterexample.json) · [Roadmap](../ROADMAP.md)

## How much did recursion buy?

A directed pair asks whether an encoding can translate the dynamics of one binary cellular automaton into another. Different widths or truth functions can solve the same pair. Collapsing each rule to its symmetry class gives a coarser measure of novelty. The test of usefulness was at least one new directed pair beyond a complete search using two original maps. That test passed, with six. All six belonged to already represented symmetry-class pairs.

| Knowledge available | Distinct maps | Width-specific problems | Directed pairs | Symmetry-class pairs | Recovered after hiding a pair |
| --- | ---: | ---: | ---: | ---: | ---: |
| Original catalogue | 512 | 218 | 172 | 54 | 0 |
| All one-step compositions | 1,280 | 369 | 214 | 72 | 63 |
| Through generation two | 2,954 | 465 | 220 | 72 | 65 |
| At the proposal limit | 16,860 | 492 | 220 | 72 | 65 |

The six additional directed pairs were 29 → 200, 71 → 200, 171 → 46, 207 → 4, 221 → 4 and 241 → 116. Withholding all original maps for each of the 172 pairs in turn, recursion restored two additional pairs, 175 → 46 and 245 → 116. Recovery here means proving the same directed relation at any width. Search on the same finite catalogue does not measure transfer to an independent domain.

A stronger, exploratory control tried three original maps directly and checked only the complete result for admission. Together with the one-step library it covered **221 directed pairs**. It found all six and one more, 237 → 4. The [explanation](THEOREM.md) identifies an intermediate missing 111 in one grouping and a symmetry-equivalent pair in the other. All 4,096 local inputs passed the final scalar update check. There is no evidence here that recursive storage is uniquely necessary to reach the six pairs.

## Every generation

The [search](closure.py) starts from the complete earlier [two- to four-bit catalogue](../codes/results/fit.json.gz). This choice includes the original four-step pilot and makes complete early generations feasible. The previous 8H-A benchmark used a different set of 6,513 wider premises. Both sides of a join may be derived, so generation means tree height. We visit each eligible ordered pair once. A repeated full statement records an alternative proof without creating another entry. The one-step control and the first recursive wave matched exactly.

| Generation | Proposals | New maps | Duplicates | Lost endpoint | Missing triple | Max new width | New pairs | New width-specific problems | Seconds |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | 1,712 | 768 | 86 | 562 | 296 | 7 | 42 | 151 | 0.180 |
| 2 | 7,712 | 1,674 | 288 | 5,182 | 568 | 13 | 6 | 96 | 1.129 |
| 3 | 25,016 | 2,700 | 144 | 21,268 | 904 | 13 | 0 | 14 | 6.166 |
| 4 | 35,820 | 3,978 | 176 | 31,062 | 604 | 16 | 0 | 6 | 9.583 |
| 5 | 47,148 | 5,976 | 92 | 39,274 | 1,806 | 19 | 0 | 6 | 22.381 |
| 6* | 7,592 | 1,252 | 0 | 5,389 | 951 | 22 | 0 | 1 | 7.514 |

| Generation | Prior frontier | Productive parents | New maps per frontier entry | Symbolic operations | Most leaves in first proof | Pairs recovered |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | 512 | 350 | 1.50 | 436,322 | 2 | 63 |
| 2 | 768 | 406 | 2.18 | 2,782,990 | 4 | 65 |
| 3 | 1,674 | 682 | 1.61 | 14,004,716 | 4 | 65 |
| 4 | 2,700 | 906 | 1.47 | 19,052,134 | 5 | 65 |
| 5 | 3,978 | 1,448 | 1.50 | 44,888,140 | 6 | 65 |
| 6* | 5,976 | 382 | — | 13,321,107 | 7 | 65 |

\* Generation six stopped at 7,592 of 82,512 eligible proposals. This left 74,920 untried. Its counts are partial and depend on the deterministic order. The last column gives cumulative recoveries. A productive parent contributes to a newly seen map in that wave. The branching ratio divides the number of new maps by the entire preceding frontier, including parents that produced none. Each problem is a triple of width, source rule and target rule.

The fixed control exhausted all 1,712 permitted proposals in 0.172 seconds of search. The recursive search used all 125,000 proposals and 94,485,409 counted symbolic operations. The [timing receipt](results/receipt.json) gives individual clocks, setup and system details. The two arms ran serially with the same input verifier cache. Setup took about 56 ms and 2 ms respectively. Reported wave times exclude setup, evidence export and independent checking. Operations count calls to substitution, variable shifting and Boolean choice. These units differ from 8H-A's truth-table meter. This experiment compares reachability under different rules and does not test an equal-time speedup.

## How far did the longest branch go?

The main run reached six steps and width 22. The [post-run depth-first probe](descent.py) sampled 100 of the 5,976 generation-five maps using seed 447. It tried up to 70 further proposals per start, with backtracking, an 18-leaf limit and an ordering informed by observed successes. It spent 2,706 attempts, with 147 valid joins, 2,443 endpoint failures and 116 coverage failures. It used the same 512 premises, with no tuning on a new test set. The results describe this exploratory search.

| Longest composition depth reached | 5 | 6 | 7 | 8 | 9 | 10 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Sampled starts | 73 | 13 | 6 | 7 | 0 | 1 |

The longest verified path starts with 205 → 223, then reaches 200 and alternates between 4 and 200. Its widths are 4, 7, 10, 13, 16, 19, 22, 25, 28, 31 and 34. The [certificate](results/descent.json) includes both endpoint witnesses and an input producing each required output triple at every step. All ten possible extensions of the last result lost an endpoint. The four-step pilot also exhausted its ten continuations. Other branches remain open. The solver repeated the supplied inference rule throughout. This is proof reuse, with no measured improvement in the way it makes discoveries.

## Verification and follow-up

* The [symbolic checker](symbolic.py) represents truth functions with reduced ordered binary decision diagrams. It allows widths through 96, subject to resource limits. It uses one variable order, merges identical subfunctions and eliminates irrelevant inputs. Function equality during search is exact. Hashes bind the exported records. The sealed [8H-A kernel](../certificates/graph.py) remains untouched.
* The [independent enumerator](enumerate.cpp) and [audit](audit.py) rebuilt the candidate sets, evaluated 60,123,040,960 local input words across all 125,000 joins and checked 54,838,166,784 update words for candidates that retained both endpoints. Every reason, duplicate and accepted function matched. The audit covers all widths reached in the main run through 22. It stores wide inputs packed and releases each after its last use. The longer probe has its own symbolic identity checks and scalar witnesses.
* The [bound](bounds.py) uses only the first four complete waves and the resulting finite graph to prove the pair ceiling. It also rebuilds the removal results one at a time. Its [three-map comparison](results/bounds.json) tried 31,052 paths, of which 3,898 were valid and 3,554 represented distinct maps. This diagnostic uses no saved intermediate solutions. It was added after the main run. The [scalar proof](counterexample.py) independently verifies the extra result.
* The [design seal](results/lock.json) covers the main protocol, inputs, search and scoring code. The first two waves had an engineering check before lock. The independent audit, proof of saturation, direct control, counterexample and depth-first probe are later analyses. The archive is local with no independent timestamp. Replay matches the [graph](results/graph.json.gz), counts and scores, excluding machine-dependent timings.

## Reproduce

Run from the fork root. The local run used Windows 11, Python 3.12.14, NumPy 2.3.5 and Clang 22.1.1. The audit compiles C++17 in a temporary directory with clang++ on Windows or CXX (default g++) on Linux. Preserve LF line endings. The archived verification uses one thread for OpenBLAS, MKL and OpenMP.

```sh
python -B -m unittest research.recursive.depth.test_depth
python -B -m research.recursive.depth.run replay
python -B -m research.recursive.depth.audit
python -B -m research.recursive.depth.bounds
python -B -m research.recursive.depth.descent
python -B -m research.recursive.depth.counterexample
```

A fresh deterministic run takes a new empty directory. Supply the same directory as the last argument to audit, bounds, descent and counterexample in that order.

```sh
python -B -m research.recursive.depth.run lock fresh-dir
python -B -m research.recursive.depth.run test fresh-dir
```

The local regression run passed 152 tests including 20 for this study. A separate Linux job has been added to the [workflow](../../../.github/workflows/recursive-research.yml). It has not been run remotely.

```sh
python -B -m unittest research.recursive.depth.test_depth research.recursive.certificates.test_certificates research.recursive.residual.test_residual research.recursive.selection.test_selection research.recursive.economy.test_economy research.recursive.constraints.test_constraints research.recursive.structural.test_structural research.recursive.ranking.test_ranking research.recursive.routing.test_routing research.recursive.library.test_library research.recursive.scaling.test_scaling
```

## Decision

Use 237 → 4 as a development example in 8H-B. Ask the solver to discover when a proven update identity can be carried forward with pending conditions. Keep those partial results separate from fully accepted maps. Require all final conditions and compare with direct three-map construction on fresh problems. The limiting factor for directed coverage here is which intermediate claims can be used.
