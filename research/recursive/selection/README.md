# Study 8G. Can the solver learn when a proof is worth computing?

**13 December 2026 · 1,024 paired runs · [Protocol](PROTOCOL.md) · [Results](results/summary.json) · [Proof and limits](BOUND.md) · [Roadmap](../ROADMAP.md)**

**Keep Study 9 on hold.** The learned chooser passed **9 of 64** comparisons. All nine wins came against direct verification or its reordered version. None came against the same chooser with the new tests disabled. On ten-bit problems the new tests added 1.64 percentage points under the first work budget. Across two sweeps their effect was −0.01 points.

The solver did derive some stronger tests. In the ten-bit search it encountered **423** candidates where a test in that run's menu could prove a failure missed by the compact 8E rule. It made **zero** such extra rejections. An extra rejection would avoid a direct call, though it might cost more than that call. These are complete search paths through first success or exhaustion.

The [post-run upper bound](BOUND.md) also found a flaw in the assessment. Even a solver that finds every available answer at zero cost cannot pass nine comparisons. The compact rule reached all 218,764 available ten-bit successes under the joint work budget. The chooser failed 46 further comparisons where the bound left room to pass. The original decision stands.

## What the solver chose

The [engine](chooser.cpp) groups proposals sharing the same first map within an ordered list. It can verify immediately, apply an existing check, or use a proof derived from earlier failures. A group can share the cost of compiling one table. A hit ends the search early, so some of those potential savings may never materialize.

Each run used eight development joins to derive separating positions with [8F's algorithm](../economy/THEOREM.md). Another sixteen joins from separate source families supplied the average direct work avoided by each test. The model differentiates first maps by whether their rarer output occurs at most a quarter of the time. It estimates gross savings for the group and deducts the predicted cost of probes and compiling missing tables. Direct verification wins a tie at zero. The menu construction, estimation formula and grouping strategy were human-designed. The positions and savings estimates came from development data only.

The [fit archive](results/fit.jsonl.gz) contains 42 different pairs of fitted masks. The commonest pair (381 runs) inspected the second symbol from each end and four-symbol windows. Across the two ten-bit sweeps the chooser made 1,815,180 group decisions.

| Choice | Eight-bit groups | Ten-bit groups |
| --- | ---: | ---: |
| Immediate verification | 127,082 | 188,009 |
| Existing 8D output test | 38,754 | 249,196 |
| Existing 8E compact rule | 7,568 | 147,609 |
| Derived endpoint checks | 265,478 | 1,024,456 |
| Derived output check | 750 | 5,408 |
| Both derived checks | 18,936 | 200,502 |

The blocked intervention retained the same fitting costs, forecasts and group order and disabled derived choices at selection. Rebuilding recovered all 1,024 fits. The order-only control grouped candidates without screening. The size rule verified singletons immediately and otherwise used compact at ten bits or in groups of at least four, and 8D elsewhere. The two strongest earlier work rules ran in both original and grouped order.

## What counted

**Held families.** Each run split 24 source symmetry families into eight for discovery, four for calibration and twelve for assessment. The [eight-bit population](../economy/README.md) has 236 statements and 4,278 joins, including 1,574 valid joins. Only 131 statements have a valid solution in the complete catalogue.

**Transfer.** After sealing the fit, the [generator](domain.py) expanded each input of 324 verified four-bit maps by each of 109 normalized ternary gates with all inputs essential. It scanned 139,964 distinct tables. Combining 5,610 verified six-bit claims with 903 five-bit premises in both orders yielded 42,174 ten-bit joins, including 12,518 valid ones. Of 235 rule pairs, 110 had any solution and 198 were also present at width eight. This tests a new construction and width in the same domain. The [inventory](results/inventory.json) also identifies 72 joins that needed seven-symbol output checks after testing both endpoints in full.

Each panel had two independently shuffled sweeps, with fresh samples of up to 16 distinct joins per statement. Everyone received the same lists. Compiled tables persisted across sweeps within a method and panel. No completed answers or outcome labels carried over. All unsolved, infeasible and unreached problems stayed in the denominator.

* **Cold** scores the first sweep and charges learning once. The limits per assigned problem were 11,000 metered operations or 3.6 microseconds at eight bits and four times each at ten bits. Each budget was shared across the panel.
* **Joint** scores both sweeps under twice the first budget. Learning is charged once. Work from sweep one uses the joint allowance before sweep two starts.
* **Repeat** measures just the incremental second sweep after a completed first sweep. It has the original allowance and warm caches. This diagnostic did not affect passage.

### Held families · 120,850 assignments per sweep

| Method | Cold work | Cold time | Joint work | Joint time | Repeat work | Repeat time |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Learned | 39.77% | 16.94% | 49.76% | 21.23% | 54.70% | 29.41% |
| Blocked | 38.09% | 19.97% | 47.77% | 25.16% | 53.78% | 33.89% |
| Direct | 41.70% | 40.96% | 45.62% | 47.56% | 49.90% | 53.00% |
| Order only | 41.27% | 40.16% | 45.11% | 46.51% | 49.40% | 52.19% |
| Size rule | 49.92% | 37.48% | 54.85% | 49.05% | 55.21% | 54.98% |
| 8D | 50.58% | 37.11% | 54.99% | 50.84% | 55.21% | 55.11% |
| 8E compact | 45.77% | 27.33% | 54.77% | 37.06% | 55.21% | 54.80% |
| Grouped 8D | 50.19% | 36.73% | 54.88% | 50.01% | 55.21% | 55.01% |
| Grouped compact | 46.26% | 27.66% | 54.81% | 37.29% | 55.21% | 54.75% |

### Transfer · 240,640 assignments per sweep

| Method | Cold work | Cold time | Joint work | Joint time | Repeat work | Repeat time |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Learned | 33.66% | 18.88% | 38.50% | 21.17% | 41.68% | 27.38% |
| Blocked | 32.02% | 18.82% | 38.51% | 21.12% | 43.33% | 27.61% |
| Direct | 18.51% | 16.72% | 19.32% | 17.83% | 21.10% | 20.63% |
| Order only | 18.37% | 16.58% | 19.16% | 17.63% | 20.89% | 20.38% |
| Size rule | 35.08% | 27.01% | 41.13% | 33.45% | 45.45% | 43.84% |
| 8D | 33.11% | 25.14% | 39.51% | 31.16% | 45.44% | 42.46% |
| 8E compact | 44.06% | 29.58% | 45.45% | 41.99% | 45.45% | 45.44% |
| Grouped 8D | 32.96% | 24.94% | 39.19% | 30.82% | 45.42% | 41.69% |
| Grouped compact | 44.57% | 29.84% | 45.45% | 42.30% | 45.45% | 45.44% |

These rates pool assignments. With no budget cap every arm solved 133,438 of 241,700 held occurrences and 218,764 of 481,280 transfer occurrences. The compact screen in grouped order rejected 3,290,920 of 3,572,665 ten-bit candidate visits, versus 2,308,572 by the learner. Across complete ten-bit searches, including fitting once, the learner averaged 51,201 units and 27.69 microseconds per assigned problem. Grouped compact averaged 35,518 units and 15.13 microseconds. The blocked chooser averaged 51,345 units and 27.33 microseconds. The costs include discovery, calibration, selection, compiling the mathematical tables and checking candidates as applicable. The operation meter abstracts container and allocation costs. Timings depend on hardware and load.

## Paired comparisons

Each cell gives the mean learned advantage in percentage points and its simultaneous 95% interval. Bold cells passed the strict two-point lower-bound criterion. The analysis resampled whole runs together 20,000 times with Bonferroni tails across 64 comparisons. The run-weighted means can differ from pooled rates when held panels vary in size. The uncertainty describes this experiment within fixed catalogues. [Full counts, intervals and costs](results/summary.json).

### Eight bits

| Control | Cold work | Cold time | Joint work | Joint time |
| --- | ---: | ---: | ---: | ---: |
| Blocked | 1.66 [1.32, 1.98] | -2.88 [-3.21, -2.56] | 2.01 [1.58, 2.45] | -3.77 [-4.22, -3.37] |
| Direct | -2.36 [-2.88, -1.90] | -23.99 [-24.66, -23.31] | **4.05 [3.54, 4.54]** | -26.12 [-26.88, -25.39] |
| Order only | -1.92 [-2.41, -1.45] | -23.18 [-23.84, -22.51] | **4.58 [4.09, 5.06]** | -25.05 [-25.79, -24.29] |
| Size rule | -10.48 [-10.95, -10.01] | -20.40 [-20.94, -19.86] | -5.74 [-6.30, -5.17] | -27.35 [-27.99, -26.71] |
| 8D | -11.16 [-11.69, -10.67] | -20.22 [-20.84, -19.64] | -5.96 [-6.53, -5.36] | -29.42 [-30.04, -28.73] |
| 8E compact | -6.26 [-6.72, -5.83] | -10.58 [-11.05, -10.10] | -5.60 [-6.14, -5.04] | -15.43 [-16.01, -14.82] |
| Grouped 8D | -10.75 [-11.26, -10.25] | -19.86 [-20.44, -19.27] | -5.80 [-6.37, -5.22] | -28.57 [-29.18, -27.92] |
| Grouped compact | -6.77 [-7.23, -6.32] | -10.93 [-11.39, -10.46] | -5.67 [-6.22, -5.10] | -15.67 [-16.25, -15.07] |

### Ten bits

| Control | Cold work | Cold time | Joint work | Joint time |
| --- | ---: | ---: | ---: | ---: |
| Blocked | 1.64 [1.14, 2.15] | 0.06 [-0.12, 0.25] | -0.01 [-0.57, 0.50] | 0.06 [-0.16, 0.26] |
| Direct | **15.15 [14.42, 15.85]** | 2.16 [1.93, 2.39] | **19.18 [18.43, 19.89]** | **3.35 [3.06, 3.62]** |
| Order only | **15.29 [14.57, 15.98]** | **2.30 [2.07, 2.53]** | **19.35 [18.59, 20.07]** | **3.54 [3.25, 3.82]** |
| Size rule | -1.42 [-2.12, -0.73] | -8.14 [-8.42, -7.86] | -2.63 [-3.40, -1.90] | -12.27 [-12.61, -11.94] |
| 8D | 0.55 [-0.13, 1.23] | -6.26 [-6.56, -5.97] | -1.01 [-1.76, -0.27] | -9.99 [-10.32, -9.64] |
| 8E compact | -10.40 [-11.08, -9.69] | -10.71 [-11.00, -10.42] | -6.95 [-7.71, -6.24] | -20.81 [-21.17, -20.46] |
| Grouped 8D | 0.70 [0.01, 1.39] | -6.06 [-6.35, -5.76] | -0.69 [-1.43, 0.05] | -9.65 [-9.96, -9.30] |
| Grouped compact | -10.91 [-11.60, -10.21] | -10.97 [-11.28, -10.67] | -6.95 [-7.71, -6.24] | -21.13 [-21.49, -20.75] |

## Evidence and replay

The [source lock](results/lock.json) preceded the [fit seed](results/fit-seed.json). The [test seed](results/test-seed.json) binds the [fit receipt](results/fit.json). The [test receipt](results/test.json) records both stream hashes and the [transfer generator output](results/transfer.json) digest. These are local records without an external timestamp. The [pilot](pilot.json) used only eight-bit development cases.

The [independent audit](audit.py) reconstructed the development masks, calibration costs, group choices, certificates, direct verification work and scores. It checked **39,560,319 visits** including **21,003,219 certified rejections**, with no false rejections. The [audit record](results/audit.json) includes per-pair transfer availability and joint work solves. The [census](inventory.py) independently checked every local identity and saved [all witnesses](results/witnesses.json.gz). Full replay reproduced both deterministic archives and rescored the original [training](results/fit-times.jsonl.gz) and [assessment](results/test-times.jsonl.gz) timings.

The [decision archive](results/test.jsonl.gz) stores task digests and, for each arm, per-list logs, cumulative work and two sets of counters for direct checks, instructions, compiled payload bytes, planning work and groups. Divide each visit by 16,384 to recover the zero-based menu index. Subtract 1,024 from the remainder to obtain a positive rejection instruction, a negative direct defect or zero for a verified hit. The fit vector stores derivation work, slate length, six slots, two masks, twelve calibration counts and sums, twelve shrunken estimates and total start-up work.

The recorded run used Windows 11, clang++ 22.1.1, Python 3.12.14 and NumPy 2.3.5. Fit took 0.51 seconds and assessment 148.49 seconds (146.86 process CPU seconds). These stage times exclude native compilation, shared bank generation and subsequent audits. All 99 local tests for Studies 7 through 8G passed. The [Linux workflow](../../../.github/workflows/recursive-research.yml) includes this study and has not run here.

From the fork root, use Python 3.12 and NumPy 2.3.5 with a C++17 compiler, g++ on Linux or clang++ with MSVC on Windows. Set the three environment variables individually with `$env:` on PowerShell.

~~~sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
python -B -m unittest research.recursive.selection.test_selection research.recursive.economy.test_economy research.recursive.constraints.test_constraints research.recursive.structural.test_structural research.recursive.ranking.test_ranking research.recursive.routing.test_routing research.recursive.library.test_library research.recursive.scaling.test_scaling
python -B -m research.recursive.selection.run replay research/recursive/selection/results
python -B -m research.recursive.selection.inventory
python -B -m research.recursive.selection.audit
python -B -m research.recursive.selection.ceiling
python -B -m research.recursive.selection.coverage
~~~

Use a separate empty directory for new measurements. The [protocol](PROTOCOL.md) specifies the full analysis. To repeat the pilot separately use `python -B -m research.recursive.selection.pilot`.

~~~sh
python -B -m research.recursive.selection.run lock fresh-study8g
python -B -m research.recursive.selection.run fit fresh-study8g
python -B -m research.recursive.selection.run test fresh-study8g
python -B -m research.recursive.selection.inventory fresh-study8g
python -B -m research.recursive.selection.audit fresh-study8g
python -B -m research.recursive.selection.ceiling fresh-study8g
python -B -m research.recursive.selection.coverage fresh-study8g
~~~
