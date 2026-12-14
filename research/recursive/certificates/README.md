# Study 8H-A. Reusing verified mathematical proofs

**Passed all 12 performance comparisons.** The solver used two verified maps to prove part of a new map's correctness. Against direct verification this saved **23.93% of search time at ten bits** and **30.57% at eleven bits** with the same proposals, rejections and solutions. The benefit survived a comparison where both methods cached complete decisions. Including the one-time cost of building the premise library left a **13.50%** saving over direct verification across all 256 paired runs.

The [composition theorem](THEOREM.md) was supplied. The solver now has a way to preserve a result and use it as a premise in a later proof. It still needs to discover useful rules for itself. Study 9 remains on hold.

[Protocol](PROTOCOL.md) · [Scores](results/summary.json) · [Library manifest](results/library.json) · [Counterexamples](results/counterexamples.json) · [Roadmap](../ROADMAP.md)

## What the solver can reuse

Each map changes one cellular automaton into another. Its update identity says that translating a configuration and then advancing it gives the same result as advancing it before translating. Matching the target of the first proof to the source of the second proves this identity for their composition. This saves a complete pass over all input words two bits longer than the new map's width.

The [checker](graph.py) binds a proof to the exact table, rules, width and ordered parents. It validates every imported leaf, reconstructs each composition and checks the remaining conditions, including both endpoint dependencies and all eight output triples. A SHA-256 digest identifies a particular record or snapshot. The checker requires the mathematical evidence as well. Proofs are data. The loader only accepts versioned rules it implements.

The [native experiment](verify.cpp) reads the [208,416-byte projection](results/parents.bin) of 6,513 [verified premises](results/premises.jsonl.gz). It matches the literal proposal to the pinned rows and verifies the parents on first use. The [exporter](publish.py) saves observed successes as a checked graph with **38,664 distinct derivations and 45,177 total records**. Derivations with different parents can prove the same table. The [audit](results/audit.json) records the use count of every successful recipe. Full verification of the saved graph passed.

In the [worked example](THEOREM.md), the program reloaded a ten-bit proof for 4 → 68 and composed it with a three-bit proof for 76 → 4. It obtained and independently verified a twelve-bit proof for 76 → 68. Removing the original 4 → 200 premise invalidated both descendants. Reconstruction reproduced the same identifiers. This demonstration used the most frequently successful recipe after assessment, outside the timing comparison.

## Controlled experiment

Each trial deployed a new solver per panel for twelve sweeps. Each sweep shuffled the statements and offered up to 16 different compatible joins per statement. Every method saw the same proposals, stopped at the first success and used the bounded path checks from [8H](../residual/README.md). The 256 trials varied order and sampling on two finite catalogues. The eleven-bit set joins six-bit premises from [8G](../selection/results/transfer.json), excluding the six-bit tables from [8F](../economy/results/transfer.json) in either position. Both panels had an engineering check before lock. There was no training or blind test of discovery.

| Width | Source families | Statements | Solvable | Joins | Valid joins | Assignments | Solves |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 10 | 25 | 235 | 110 | 42,174 | 12,518 | 721,920 | 328,285 |
| 11 | 20 | 192 | 97 | 95,522 | 32,018 | 589,824 | 290,030 |

All six methods agreed on every visited position, rejection reason, first solution and unsolved assignment. The independent [census](inventory.py) checked all 137,696 joins. The [trace audit](audit.py) matched all 10,092,651 visits per method against that census. In the reuse method, screening rejected 9,473,899 visits. The remaining checks caught 437 invalid proposals, leaving 618,315 successful assignments. Repeated assignments are counted each time.

* **Direct** fully verifies each surviving candidate. **Memo** also caches final decisions, including failures.
* **Fresh** infers the update identity after verifying both parents every time. **Reuse** verifies each distinct parent once per deployment. Both recompute the remaining checks on repeat visits.
* **Combined** adds Memo's decision cache to Reuse. **Removed** pays Reuse's proof loading, checking and matching costs, with inference disabled and full verification restored.

### Relative savings

Each value is one minus the ratio of total costs, with a Bonferroni-adjusted paired bootstrap interval in parentheses. The [scorer](experiment.py) resampled whole trials jointly 20,000 times. All 12 lower endpoints exceeded the predeclared 5% margin. Wins count trials with lower elapsed time out of 256. Each work comparison won all 256 trials. These intervals describe variation across the paired trials on these panels and machine.

| Width | Comparison | Work saved | Time saved | Time wins |
| ---: | --- | ---: | ---: | ---: |
| 10 | Reuse vs Direct | 49.13% (49.09 to 49.16%) | 23.93% (22.35 to 25.82%) | 256 |
| 10 | Combined vs Memo | 44.46% (44.43 to 44.50%) | 20.47% (19.00 to 21.84%) | 253 |
| 10 | Reuse vs Removed | 50.93% (50.90 to 50.96%) | 26.47% (24.65 to 28.81%) | 253 |
| 11 | Reuse vs Direct | 54.59% (54.57 to 54.62%) | 30.57% (28.83 to 32.35%) | 252 |
| 11 | Combined vs Memo | 53.03% (53.00 to 53.06%) | 30.07% (28.65 to 31.55%) | 255 |
| 11 | Reuse vs Removed | 55.86% (55.84 to 55.89%) | 32.64% (30.93 to 33.93%) | 254 |

The comparison with Fresh isolates the additional benefit of remembering verified parents. Reuse saved 9.79% of work and 5.44% of time at ten bits, and 7.84% of work and 4.06% of time at eleven bits. Most of the gain came from the theorem itself. Caching final decisions alone saved 16.76% and 5.20% of direct time respectively.

### Cost per assigned statement

Cold measures sweep one, including proof loading where applicable. Warm averages sweeps two through twelve. All weights each assignment equally. Work is the [protocol's logical count](PROTOCOL.md), rounded here to the nearest unit. Time is in microseconds.

| Width | Method | Cold work | Warm work | All work | Cold µs | Warm µs | All µs |
| ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 10 | Direct | 43,805 | 20,559 | 22,497 | 36.46 | 15.71 | 17.44 |
| 10 | Memo | 43,820 | 15,973 | 18,293 | 37.12 | 12.46 | 14.52 |
| 10 | Fresh | 26,711 | 11,412 | 12,687 | 27.85 | 12.77 | 14.03 |
| 10 | Reuse | 26,563 | 10,071 | 11,445 | 27.39 | 11.98 | 13.27 |
| 10 | Combined | 26,577 | 8,667 | 10,159 | 29.22 | 9.94 | 11.55 |
| 10 | Removed | 45,930 | 21,269 | 23,324 | 39.57 | 16.08 | 18.04 |
| 11 | Direct | 87,122 | 41,593 | 45,387 | 66.43 | 26.24 | 29.58 |
| 11 | Memo | 87,138 | 36,647 | 40,854 | 68.55 | 24.36 | 28.05 |
| 11 | Fresh | 43,726 | 20,422 | 22,364 | 40.91 | 19.64 | 21.41 |
| 11 | Reuse | 43,545 | 18,524 | 20,609 | 41.01 | 18.68 | 20.54 |
| 11 | Combined | 43,561 | 16,974 | 19,190 | 42.52 | 17.53 | 19.61 |
| 11 | Removed | 90,251 | 42,737 | 46,696 | 69.80 | 26.92 | 30.50 |

### When does the library pay for itself?

Building the registry from the available input maps with a cold verifier took **4.289558 seconds**. Each pair of deployments contains twelve sweeps on each panel, or 5,124 assignments. Break-even divides the build cost by the observed mean saving per pair, rounded up. It is an estimate for this workload. A single short job starting without a library would lose time.

| Comparison over 256 pairs | Reference | With build | Time saved | Estimated break-even |
| --- | ---: | ---: | ---: | ---: |
| Reuse vs Direct | 30.040 s | 25.983 s | 13.50% | 132 pairs |
| Combined vs Memo | 27.022 s | 24.193 s | 10.47% | 155 pairs |

These clocks include reading, hashing and using the projection in each applicable deployment. They exclude common inputs, compilation, Python orchestration, later graph export and independent audit. The [test runner](results/test.json) recorded 219.55 seconds across all methods and orchestration. Timing depends on the machine. Replay checks deterministic decisions and work, then rescores the archived clocks.

## A useful failure for 8H-B

The old bounded rule missed 14 invalid eleven-bit joins. The remaining obligations caught every one. A [post-run calculation](counterexample.py) found the least complete vector (3, 2, 6, 0) on this population. The [proof and examples](THEOREM.md) explain why the ten-bit limits do not extend. These data can support development of conjectures and counterexample search. Future assessment needs fresh families kept out of that process.

## Inspect and reproduce

Run from the fork root with Python 3.12, NumPy and a C++17 compiler. The archived run used Windows 11, Python 3.12.14, NumPy 2.3.5 and Clang 22.1.1. The native loader uses clang++ on Windows and CXX or g++ on Linux. Set OPENBLAS_NUM_THREADS, MKL_NUM_THREADS and OMP_NUM_THREADS to 1 for the same thread limits. Preserve LF endings for the locked sources.

The [library CLI](library.py) opens the [five-record example](results/chain.jsonl.gz) by default. The last command checks the entire [published graph](results/library.jsonl.gz) against its expected digest and independently verifies every table.

```sh
python -B -m research.recursive.certificates.library verify
python -B -m research.recursive.certificates.library list
python -B -m research.recursive.certificates.library trace 24edaf618501c4b309a09989ce58ecbd99f8c77a8ffe608946487713d7322f30
python -B -m research.recursive.certificates.library --file research/recursive/certificates/results/library.jsonl.gz --root 067fe743c3dd43f5ca37fb80334966bfa60b7331f94e61d30f3a8a80388ed14b verify
```

To try the intervention, run these commands in a directory where the two output filenames are unused. They leave the source example intact. Removing the first premise leaves two independent leaves. Rebuilding from the intact example returns the original descendant and graph digest.

```sh
python -B -m research.recursive.certificates.library remove 35803fb5a2fe19b9a9b30ec85be11210e59a5d6d45cf73678a8c6d200a4c82b4 reduced.jsonl.gz
python -B -m research.recursive.certificates.library --file reduced.jsonl.gz verify
python -B -m research.recursive.certificates.library compose 72366c1e2b3bac57d051211f471c9ddff2734555d298c03771ac25fb6b252a1d 6265074b92ff8427825579e4218a021aa0c621ad1e5267914ae2e74a92fe3eda rebuilt.jsonl.gz
```

The [source lock](results/lock.json) and [registry receipt](results/registry.json) precede the [seed](results/seed.json) in the local runner. This is a local record with no external timestamp. The [pilot](pilot.json) was separate. Replay compares [trial records](results/trials.jsonl.gz), [clocks](results/times.jsonl.gz) and scores. Rebuilding the [inventory](results/inventory.json) checks the [saved witnesses](results/witnesses.json.gz). The publish command only builds or checks local files.

```sh
python -B -m unittest research.recursive.certificates.test_certificates
python -B -m research.recursive.certificates.run replay
python -B -m research.recursive.certificates.inventory
python -B -m research.recursive.certificates.audit
python -B -m research.recursive.certificates.publish
python -B -m research.recursive.certificates.counterexample
```

For a new seed, start with an empty destination. Then run the same inventory, audit, publish and counterexample commands with `fresh-dir` as their final argument. The original archive stays intact.

```sh
python -B -m research.recursive.certificates.run lock fresh-dir
python -B -m research.recursive.certificates.run test fresh-dir
```

The local regression run passed all 132 tests, including 18 for this study.

```sh
python -B -m unittest research.recursive.certificates.test_certificates research.recursive.residual.test_residual research.recursive.selection.test_selection research.recursive.economy.test_economy research.recursive.constraints.test_constraints research.recursive.structural.test_structural research.recursive.ranking.test_ranking research.recursive.routing.test_routing research.recursive.library.test_library research.recursive.scaling.test_scaling
```
