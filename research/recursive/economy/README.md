# Study 8F. Does a learned rejection test pay for itself?

**13 December 2026 · 1,024 paired runs · [Protocol](PROTOCOL.md) · [Results](results/summary.json) · [Roadmap](../ROADMAP.md)**

**Keep Study 9 on hold.** The learner derived sound tests for rejecting compositions. It improved coverage at three direct verifications. Once we charged for discovering, tuning and applying the tests, it passed only **two of 28** required comparisons. Both wins were against the expensive full dictionary on the eight-bit panel.

The most effective approach depended on problem width. At eight bits the 8D rule led under the operation budget and direct verification led under the elapsed-time budget. At eleven bits the compact 8E rule led under both. The learned program screened out 122,932 longer candidates. The compact rule screened out 590,091 on the same search paths.

## What the system derived

Two verified shorter maps may fit together and still produce an unusable encoding. A proposed composition must depend on both endpoints and emit every binary triple. For a failed requirement the learner asks which intermediate bit positions separate the words the first map can provide from the words the second map requires.

Starting with no positions, the [search](engine.cpp) finds two words that still agree on all retained positions. It adds a bit that distinguishes them, repeats until the sets are disjoint and deletes redundant positions. The program proposes explicit projections from failures, including the affected triple or endpoint. On test maps it must establish disjointness again before rejecting anything. The supplied language, refinement algorithm and proof criterion remain human-designed.

Training used eight short examples and tuning used another eight per split. The system selected 90 distinct programs across runs. It chose one instruction in 808 runs, two in 207 and more in nine. The most frequent program, chosen 299 times, tests just the second bit from the right for evidence that the rightmost input cannot influence the result. The [mathematical note](THEOREM.md) proves the certificate and gives a counterexample to the earlier six-symbol bound.

## What counted as a problem

**Held families.** All 236 eight-bit rule pairs with compatible compositions were eligible. The 4,278 joins contain 1,574 valid candidates. Only 131 pairs have a solution in the full population. Each run partitions the 24 source symmetry families into eight for deriving programs, four for tuning and twelve for assessment.

**Transfer.** After sealing training, the [generator](domain.py) expanded two disjoint inputs of each of 324 verified four-bit maps. It produced 46,760 distinct tables and 1,559 verified six-bit claims. Joining the new premises gave 14,704 eleven-bit candidates for 73 pairs in twelve families. Only 47 pairs had any valid join. Every run includes all 73 pairs, including the 26 with no solution. Sixty-one rule pairs also occur in the eight-bit catalogue. Transfer concerns longer compositions from a separate generator within the same mathematical domain.

Each arm saw the same randomly ordered problems with up to 16 sampled candidates per problem. It searched each list until its first success or exhaustion. No unsolved problems were dropped. With no budget cap every method found exactly the same 67,172 held and 42,717 transfer solutions, including repetitions. Different costs changed how far each search got. Studies 8D and 8E scored different populations and budgets.

## Measured solve counts

Each budget applies to a whole panel in each run. Unfinished and unreached problems count against the denominator. The work budget allows 11,000 metered operations per assigned eight-bit task and 88,000 per eleven-bit task. The separate elapsed allowances are 3.6 and 28.8 microseconds per task. Both include the applicable up-front costs. The last column instead limits only the number of direct verifications per problem, allowing all preceding screens.

### Held families · 120,665 problem occurrences

| Method | Work budget | Time budget | Three verifications |
| --- | ---: | ---: | ---: |
| Learned | 37,197 (30.83%) | 22,797 (18.89%) | 55,821 (46.26%) |
| Removed | 44,902 (37.21%) | 40,876 (33.88%) | 52,382 (43.41%) |
| Direct | 51,033 (42.29%) | 50,006 (41.44%) | 52,382 (43.41%) |
| 8D hand rule | 61,842 (51.25%) | 44,211 (36.64%) | 60,372 (50.03%) |
| 8E compact | 55,574 (46.06%) | 32,351 (26.81%) | 66,962 (55.49%) |
| 8E full | 22,506 (18.65%) | 13,103 (10.86%) | 67,172 (55.67%) |
| 8E minimal | 53,079 (43.99%) | 30,469 (25.25%) | 67,172 (55.67%) |
| 8E bound | 41,192 (34.14%) | 25,236 (20.91%) | 67,172 (55.67%) |

### Transfer · 74,752 problem occurrences

| Method | Work budget | Time budget | Three verifications |
| --- | ---: | ---: | ---: |
| Learned | 14,520 (19.42%) | 11,511 (15.40%) | 29,125 (38.96%) |
| Removed | 13,578 (18.16%) | 11,302 (15.12%) | 24,520 (32.80%) |
| Direct | 13,906 (18.60%) | 11,758 (15.73%) | 24,520 (32.80%) |
| 8D hand rule | 27,606 (36.93%) | 21,529 (28.80%) | 31,010 (41.48%) |
| 8E compact | 33,771 (45.18%) | 24,579 (32.88%) | 42,562 (56.94%) |
| 8E full | 20,552 (27.49%) | 15,922 (21.30%) | 42,695 (57.12%) |
| 8E minimal | 30,461 (40.75%) | 22,485 (30.08%) | 42,695 (57.12%) |
| 8E bound | 24,358 (32.59%) | 18,462 (24.70%) | 42,713 (57.14%) |

**Removed** pays for derivation but removes the instructions before tuning and rebuilds with the empty program. Restoring the program reproduced all 1,024 construction records. **Direct** starts immediately without a screen. The [8D hand rule](../structural/OBSTRUCTION.md) tests four-symbol output coverage. **Compact** is the most common 8E program, which tests output span five and endpoint span four. **Full** uses all 32 original tests with early exit. **Minimal** uses the three tests equivalent to that dictionary at width eight. **Bound** uses the [8E six-symbol test](../constraints/THEOREM.md) and complete endpoint tests.

### Did the cost of discovery explain the loss?

Only partly. We measured 84,184,677 units for derivation across the runs and 326,402,925 including enabled prefix tuning. We charged that total separately to each panel. If the entire program were already available, the learned method would reach **42.02%** on held tasks and **20.48%** on transfer under the same work budgets. The best fixed methods reached 51.25% and 45.18%. The reuse diagnostic removes learning costs while keeping table caches cold.

The following measurements cover complete searches, including work beyond the budget thresholds. Units and microseconds are per assigned problem including start-up. Verification counts are totals. An early negative check can save a direct call and still take more time than the call would have cost.

| Method | Held units | Held µs | Held verifications | Transfer units | Transfer µs | Transfer verifications |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Learned | 16,975 | 7.13 | 308,132 | 231,121 | 89.55 | 518,633 |
| Removed | 15,327 | 5.23 | 405,559 | 252,579 | 95.44 | 641,565 |
| Direct | 14,129 | 4.68 | 405,559 | 250,645 | 94.15 | 641,565 |
| 8D hand rule | 11,635 | 4.96 | 172,665 | 124,907 | 49.38 | 173,285 |
| 8E compact | 12,691 | 6.35 | 72,455 | 104,120 | 43.08 | 51,474 |
| 8E full | 26,658 | 15.23 | 67,252 | 161,195 | 65.10 | 46,375 |
| 8E minimal | 13,136 | 6.65 | 67,252 | 112,864 | 46.51 | 46,375 |
| 8E bound | 16,047 | 7.80 | 67,172 | 135,611 | 55.19 | 43,774 |

The [meter](engine.cpp) counts executed table accesses, projections, intersections and search operations. It abstracts container internals, allocation and arithmetic. The native monotonic clock measures execution through the end of each task, excluding common preparation and final teardown. Code runs serially with shuffled method order, a fresh engine per method and lazy compilation of the tables each method uses. The [full results](results/summary.json) include the numbers of instructions visited, cache entries, data payloads and program costs. Payload bytes exclude container overhead. Elapsed measurements are hardware- and load-dependent.

## Paired decision

Each entry is the learned method minus a control, in percentage points, with simultaneous 95% Bonferroni-adjusted percentile intervals. **Bold** marks adjusted lower bounds above the required two points. The [analysis](experiment.py) averages within-run differences and resamples entire paired runs 20,000 times. Unequal run sizes cause differences from the pooled values above. The intervals describe variation within this finite experiment, including the recorded timing variation. They do not extrapolate to unrelated automata or other hardware.

| Control | Held work | Held time | Transfer work | Transfer time |
| --- | ---: | ---: | ---: | ---: |
| Removed | −6.73 [−7.36, −6.08] | −15.08 [−15.66, −14.52] | 1.26 [1.06, 1.46] | 0.28 [0.08, 0.48] |
| Direct | −12.05 [−12.81, −11.29] | −23.06 [−23.90, −22.25] | 0.82 [0.63, 1.02] | −0.33 [−0.54, −0.11] |
| 8D hand rule | −20.93 [−21.69, −20.16] | −18.25 [−19.03, −17.47] | −17.51 [−17.93, −17.08] | −13.40 [−13.80, −12.99] |
| 8E compact | −15.63 [−16.33, −14.90] | −8.55 [−9.28, −7.85] | −25.75 [−26.13, −25.35] | −17.48 [−17.88, −17.09] |
| 8E full | **11.40 [10.61, 12.20]** | **7.21 [6.47, 7.95]** | −8.07 [−8.43, −7.70] | −5.90 [−6.21, −5.58] |
| 8E minimal | −13.63 [−14.35, −12.90] | −7.06 [−7.77, −6.34] | −21.33 [−21.71, −20.94] | −14.68 [−15.05, −14.30] |
| 8E bound | −3.91 [−4.63, −3.17] | −2.75 [−3.48, −2.05] | −13.16 [−13.52, −12.79] | −9.30 [−9.64, −8.95] |

The learned program beat immediate verification by two points or more under the work budget in 22 held and 220 transfer runs. It did not clear that margin against direct verification on either primary panel in aggregate.

## Mathematical result and next study

A [post-run enumeration](inventory.py) found **50 invalid eleven-bit joins** that passed the previously sufficient six-symbol test with full endpoint checks. A seven-symbol test detected all 50 and rejected no valid joins. The exact finite minimum increased from six to seven within this class of tests. [The proof](THEOREM.md) exhibits an intermediate word whose six-symbol windows are individually possible but mutually incompatible. The result did not change the locked experiment.

**Study 8G** should let the solver choose whether to verify immediately or compile a screen. Estimate savings across related candidates that reuse a map and compare with a fixed rule based on width and group size. Require the learned additions to outperform that baseline and to survive removal and restoration.

## Evidence and replay

The [source lock](results/lock.json) preceded the [fit seed](results/fit-seed.json). The [test seed](results/test-seed.json) binds the [fit receipt](results/fit.json). The [assessment receipt](results/test.json) includes the generator digest and hashes of the decision and timing archives. These local records have no external timestamp. The [64-run pilot](pilot.json) used earlier eight-bit cases. Its mean columns give deployment work per task, start-up work per task, rejections per run, three-check rate, work-budget rate and elapsed nanoseconds per task.

The [fit archive](results/fit.jsonl.gz) stores splits, example indices, prefix costs, proposed programs and interventions. The [test archive](results/test.jsonl.gz) stores list digests, per-candidate decisions and cumulative counters. Positive codes certify rejection, zero denotes a proof, and negative codes identify defects found directly. The [transfer bank](results/transfer.json) supplies the construction of every premise and the full list of statements. The [census](results/inventory.json) binds the [witness archive](results/witnesses.json.gz) by digest. Each row identifies the two map indices, defect mask and, for a valid map, the complete truth table as little-endian packed hexadecimal bytes. The [audit](results/audit.json) includes all 73 transfer pairs and their work-budget results.

Full replay regenerated the population and matched both deterministic archive hashes, operation counts and statistical report. It rescored elapsed budgets from the original [fit](results/fit-times.jsonl.gz) and [test](results/test-times.jsonl.gz) clock streams. A new timing run will vary. The [audit](audit.py) independently reconstructed all training projections and checked 8,376,992 candidate visits across all methods, including 4,647,900 certified rejections. The [reference checker](reference.py) verified the update identity on every local input for every join. These are internal checks without external replication.

Training took 0.66 elapsed seconds and 0.64 process CPU seconds. Assessment took 58.93 elapsed seconds and 58.47 process CPU seconds. The stage timers exclude native compilation, common population generation, pilot, audit and replay. The original run used Windows 11, clang++ 22.1.1, Python 3.12.14 and NumPy 2.3.5. All 84 local tests for Studies 7 through 8F passed. The [Linux workflow](../../../.github/workflows/recursive-research.yml) was updated and has not run here.

From the fork root use Python 3.12, NumPy 2.3.5 and C++17 with g++ on Linux or clang++ with MSVC on Windows. Set the environment variables individually with `$env:` on PowerShell.

~~~sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
python -B -m unittest research.recursive.economy.test_economy research.recursive.constraints.test_constraints research.recursive.structural.test_structural research.recursive.ranking.test_ranking research.recursive.routing.test_routing research.recursive.library.test_library research.recursive.scaling.test_scaling
python -B -m research.recursive.economy.run replay research/recursive/economy/results
python -B -m research.recursive.economy.inventory
python -B -m research.recursive.economy.audit
~~~

Use a new empty directory for a fresh timing sample. The separate pilot command is `python -B -m research.recursive.economy.pilot`.

~~~sh
python -B -m research.recursive.economy.run lock fresh-study8f
python -B -m research.recursive.economy.run fit fresh-study8f
python -B -m research.recursive.economy.run test fresh-study8f
python -B -m research.recursive.economy.inventory fresh-study8f
python -B -m research.recursive.economy.audit fresh-study8f
~~~
