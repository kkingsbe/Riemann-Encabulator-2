# Study 8H. Can earlier failures improve a proof?

**13 December 2026 · 256 paired runs · 12 sweeps per run · [Protocol](PROTOCOL.md) · [Results](results/summary.json) · [Proof](THEOREM.md) · [Roadmap](../ROADMAP.md)**

**Keep Study 9 on hold.** The solver learned from recorded failures and used the resulting checks to avoid direct work. Over twelve sweeps it used **3.96% less work** than compact on held ten-bit problems and **1.97% less** on the eleven-bit transfer set. Neither elapsed-time comparison with compact was conclusive. A fixed rule for small witness sets used less work on both panels. The learner passed **10 of 24** required comparisons.

The strongest evidence that prior failures helped comes from removing the rules while retaining training costs. Restoring them saved 4.32% of work and 3.52% of elapsed time on held problems. It saved 5.43% of work on transfer, where the time difference remained inconclusive. This is a bounded improvement over removal. It does not establish recursive self-improvement.

## From failures to cheaper checks

[Study 8G](../selection/README.md) found 423 visits where a stronger learned test could have ruled out a ten-bit candidate that passed the compact screen. Its chooser used that extra capability zero times. Study 8H restricts the learning problem to proposals that pass compact. It has a new assessment, order and population. Its counts cannot be compared directly to 423.

A verified composition must depend on both extreme inputs and emit all eight binary triples. For each requirement the existing screen leaves a set of intermediate words that may work. The [path checker](paths.cpp) asks whether any of those words can actually be produced by a single sequence of overlapping input windows. If none can, the candidate fails. Every positive answer is still verified directly. The [proof](THEOREM.md) explains why the search can use at most 32 overlap states here.

Each fit read a previous ten-bit compact search restricted to ten development families. It counted direct failures and successes and rechecked up to three failures and one success. The solver proposed a limit on remaining word count for each group of events observed to fail. It selected an ordered set of checks by estimated direct work saved after deducting the extra proof cost. Researchers supplied the groups, the path algorithm and the selection procedure. The learner selected the groups, order and limits from evidence. It produced 13 distinct programs. The most common, in 156 runs, checked only endpoints with a single remaining representative.

All methods searched the same ordered lists until first success or exhaustion. A fresh engine was used for each arm and panel. Twelve independently shuffled sweeps shared compiled tables and never cached final answers. All methods returned the same verified candidate or the same failure on every assigned problem.

| Arm | After compact |
| --- | --- |
| Learned | Apply the derived sequence with its learned word limits. |
| Removed | Pay the same training bill, then delete the sequence. |
| Unguarded | Pay the same training bill and run the selected checks without limits. |
| Compact | Stop screening and verify directly. No training. |
| Bounded | Check up to two endpoint representatives or four output words for each obligation. These limits came from the earlier ten-bit catalogue. |
| Complete | Try every path obligation without any word-count limit. |
| Wide | Use full endpoint checks and a seven-symbol output screen in place of compact. |

## Assessment

**Held.** Each split reserved fifteen of 25 ten-bit source families for assessment. Their outcomes did not enter that run's fit. The full development population had 42,174 joins across 235 pairs, including 12,518 valid joins. Compact left 2,182 invalid joins for direct verification. Bounded was informed by the full prior catalogue and received no new training charge. The held comparison tests the learned policy against a previously available rule on a familiar domain.

**Transfer.** The [generator](domain.py) expanded 513 distinct five-bit tables with binary gates, excluding six-bit tables already in the 8F and 8G transfer banks. Scanning 8,863 tables yielded just 12 new claims. Joining each with compatible older six-bit claims in both orders gave 804 joins across 20 pairs, all from **one source symmetry family**. Four pairs had a solution. Of 704 invalid joins, compact missed 32. This is a narrow construction test. Repeating the same 20 pairs cannot establish broad transfer.

### Costs per assigned problem

Cold includes fitting and sweep one. Reuse covers sweeps two through twelve. Total averages all twelve with one training charge per panel. Work counts logical operations. Time is native elapsed microseconds on the recorded machine. The two final columns are **secondary** solve counts under a single shared allowance of 44,000 operations or 14.4 µs per ten-bit problem, doubled at eleven bits. They include all assigned problems, even those without solutions or beyond the budget.

**Held ten-bit problems.** All arms solved 196,728 of 439,920 assignments without a budget limit.

| Method | Cold work | Cold µs | Reuse work | Reuse µs | Total work | Total µs | Work hits | Time hits |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Learned | 45,406 | 23.35 | 20,760 | 9.31 | 22,813 | 10.48 | 196,728 | 195,137 |
| Removed | 46,442 | 23.68 | 21,789 | 9.70 | 23,843 | 10.87 | 196,728 | 193,960 |
| Unguarded | 45,420 | 23.42 | 20,769 | 9.30 | 22,824 | 10.48 | 196,728 | 195,275 |
| Compact | 45,378 | 23.14 | 21,789 | 9.55 | 23,755 | 10.69 | 196,728 | 195,059 |
| Bounded | 44,210 | 23.18 | 20,591 | 9.58 | 22,559 | 10.72 | 196,728 | 195,342 |
| Complete | 44,395 | 22.97 | 20,776 | 9.60 | 22,745 | 10.72 | 196,728 | 195,159 |
| Wide | 81,781 | 40.81 | 29,209 | 13.42 | 33,590 | 15.70 | 196,701 | 171,426 |

**Eleven-bit transfer.** All arms solved 12,288 of 61,440 assignments without a budget limit.

| Method | Cold work | Cold µs | Reuse work | Reuse µs | Total work | Total µs | Work hits | Time hits |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Learned | 49,028 | 26.54 | 14,089 | 5.81 | 17,001 | 7.54 | 12,288 | 12,288 |
| Removed | 50,124 | 26.87 | 15,055 | 6.07 | 17,977 | 7.81 | 12,288 | 12,288 |
| Unguarded | 48,939 | 26.54 | 13,983 | 5.66 | 16,896 | 7.40 | 12,288 | 12,288 |
| Compact | 42,508 | 22.67 | 15,055 | 6.17 | 17,343 | 7.55 | 12,288 | 12,288 |
| Bounded | 41,326 | 22.22 | 13,960 | 5.82 | 16,240 | 7.19 | 12,288 | 12,288 |
| Complete | 41,422 | 22.20 | 14,056 | 5.87 | 16,336 | 7.23 | 12,288 | 12,288 |
| Wide | 56,451 | 29.88 | 13,892 | 5.97 | 17,439 | 7.96 | 12,288 | 12,288 |

### Paired savings

Each cell is the percentage saved by the learner relative to the control, followed by a simultaneous 95% interval. Negative values mean the learner cost more. The analysis compares sums over identical completed searches, resampling paired runs 20,000 times with Bonferroni tails across all 24 cells. **Bold** means the adjusted lower bound exceeded zero. All cells were required. [Pooled counts, run wins and intervals](results/summary.json).

| Control | Held work | Held time | Transfer work | Transfer time |
| --- | ---: | ---: | ---: | ---: |
| Removed | **4.320 [4.022, 4.610]** | **3.520 [0.910, 6.087]** | **5.433 [5.061, 5.786]** | 3.426 [-0.191, 7.094] |
| Unguarded | **0.044 [0.015, 0.072]** | -0.056 [-2.425, 2.377] | -0.618 [-0.751, -0.494] | -1.894 [-5.284, 1.234] |
| Compact | **3.963 [3.666, 4.251]** | 1.895 [-0.790, 4.565] | **1.972 [1.555, 2.368]** | 0.150 [-3.449, 3.672] |
| Bounded | -1.127 [-1.340, -0.947] | 2.183 [-0.396, 4.710] | -4.680 [-5.018, -4.409] | -4.853 [-8.885, -0.914] |
| Complete | -0.303 [-0.514, -0.124] | 2.168 [-0.539, 4.983] | -4.066 [-4.401, -3.797] | -4.248 [-7.790, -0.843] |
| Wide | **32.082 [31.455, 32.689]** | **33.250 [31.544, 34.868]** | **2.512 [2.195, 2.766]** | **5.333 [2.129, 8.400]** |

## What limited the improvement?

| Complete search paths | Held | Transfer |
| --- | ---: | ---: |
| Visits that passed compact | 254,557 | 16,126 |
| Failures among them | 57,829 | 3,838 |
| Failures caught by learned rules | 50,348 | 3,312 |
| Failures caught with learned limits removed | 52,072 | 3,721 |
| Failures caught by bounded | 57,829 | 3,838 |
| Direct work avoided by learning | 469,324,540 | 61,277,574 |
| Extra proof work | 16,236,094 | 1,272,355 |
| Cost of fitting | 38,996,112 | 38,996,112 |
| Net work saved over compact | 414,092,334 | 21,009,107 |

Training was expensive relative to the transfer set. Even if selection and proof were free and caught every residual failure, keeping the actual training bill would cost **3.58% more** than bounded on transfer. The same ideal could beat bounded by at most 0.216% on held problems. These are [post-run work bounds](results/bound.json). The earlier [development checks](opportunity.json) led to reusing recorded failures and measuring twelve sweeps. The new transfer population was generated only after fitting.

A [separate finite calculation](THEOREM.md) derived the componentwise least complete limits **(2, 2, 3, 0)** on the full ten-bit catalogue. They cover all 2,936 failures that pass compact across four recorded catalogues. No individual fitted program reached full ten-bit coverage. The calculation used complete outcome labels after the study and earns no assessment credit.

**Accounting note.** The locked training estimate closed its direct-call counter after four additional history-weight operations per example. The [independent reconstruction](reference.py) subtracted those four units from each estimated saving and recomputed all 256 programs. Every group, limit and ordering stayed identical. Actual training work is charged once, and deployment savings are measured separately. The table above reconciles to the unit.

## Evidence and replay

The [source lock](results/lock.json) preceded the [fit seed](results/fit-seed.json). The [assessment seed](results/test-seed.json) binds the [fit receipt](results/fit.json). The [test receipt](results/test.json) includes the new [population](results/transfer.json) digest and both archive hashes. These are local records without an external timestamp. The [ledger](ledger.py) reproduces earlier visits from 8G. The earlier study's original execution and shared input decoding are excluded. The learner pays to scan the supplied history and to recheck examples, derive limits, compile tables, choose and verify.

The [fit stream](results/fit.jsonl.gz) stores splits, receipt indices, event counts, costs, proof flags, group limits, estimated gains and restoration hashes. The [assessment stream](results/test.jsonl.gz) stores task digests, per-candidate decisions, cumulative counter differences, per-sweep counters and verified hits. [Decoding](experiment.py) restores complete ordered logs. A value of −2 denotes an unvisited candidate, zero a verified witness, 12,000 plus event a path rejection, and 16,384 plus defect a direct failure. Other positive entries identify existing screens.

The [independent audit](results/audit.json) checked 27,827,772 candidate visits and 26,227,445 certified rejections without a false rejection. The [census](results/inventory.json) reconstructed the local identities and saved [witnesses](results/witnesses.json.gz). Replay regenerated the population, recovered both deterministic hashes and rescored the original [training](results/fit-times.jsonl.gz) and [search](results/test-times.jsonl.gz) clocks. Repeating timings on another system may change the result.

The run used Windows 11, clang++ 22.1.1, Python 3.12.14 and NumPy 2.3.5. Fit took 0.98 seconds and assessment 52.97 seconds excluding compilation, generator construction and subsequent checks. All 114 local tests for Studies 7 through 8H passed. The [Linux workflow](../../../.github/workflows/recursive-research.yml) has been updated and has not run here.

From the fork root, use Python 3.12, NumPy 2.3.5 and C++17 with g++ on Linux or clang++ with MSVC on Windows. Set each variable individually with `$env:` in PowerShell.

~~~sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
python -B -m unittest research.recursive.residual.test_residual research.recursive.selection.test_selection research.recursive.economy.test_economy research.recursive.constraints.test_constraints research.recursive.structural.test_structural research.recursive.ranking.test_ranking research.recursive.routing.test_routing research.recursive.library.test_library research.recursive.scaling.test_scaling
python -B -m research.recursive.residual.ledger
python -B -m research.recursive.residual.run replay research/recursive/residual/results
python -B -m research.recursive.residual.inventory
python -B -m research.recursive.residual.audit
python -B -m research.recursive.residual.bound
~~~

The pilots used the older ten-bit catalogue. The [fresh pilot](pilot.json), [reuse pilot](reuse.json) and [twelve-sweep pilot](long.json) list mean cold work, cold nanoseconds, total work, total nanoseconds and additional test work in that order. Their savings and standard deviations summarize per-run work and time ratios. Run the following commands to inspect them or create a separate study in a new directory.

~~~sh
python -B -m research.recursive.residual.opportunity
python -B -m research.recursive.residual.pilot
python -B -m research.recursive.residual.pilot --reuse
python -B -m research.recursive.residual.pilot --reuse --long
python -B -m research.recursive.residual.run lock fresh-study8h
python -B -m research.recursive.residual.run fit fresh-study8h
python -B -m research.recursive.residual.run test fresh-study8h
python -B -m research.recursive.residual.inventory fresh-study8h
python -B -m research.recursive.residual.audit fresh-study8h
python -B -m research.recursive.residual.bound fresh-study8h
~~~
