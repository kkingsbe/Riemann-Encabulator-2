# Study 7. Does adaptive editing help more on wider problems?

**The scaling test failed at all three search budgets.** Across 1,024 fresh paired runs, the editor that updated its shortlist beat diversity sampling on six-bit problems at 512 attempts by 0.273 percentage points. Its advantage increased by only 0.108 points relative to four bits, with an adjusted interval from −0.067 to +0.280. The evidence leaves that increase unresolved.

At 96 and 256 attempts the estimated increase was negative. One of the six planned intervals was entirely positive. This study establishes a benefit for one comparison under one budget. It leaves recursive mathematical self-improvement open.

[Locked protocol](PROTOCOL.md) · [Full results](results/summary.json) · [Source hashes](results/lock.json) · [Roadmap](../ROADMAP.md)

## The comparison

A solver has eight one-byte instructions. It searches for an encoding between two cellular automata. For an exact solution, encoding after one update must agree with updating after encoding on every local input. All eight output neighborhoods must occur and both endpoints must matter. Widths four, five and six have 15, 31 and 63 free truth-table bits. The [six-bit evaluator](wide.cpp) checks 256 local inputs. Every recorded test solution passes the [separate scalar verifier](../codes/truth.py).

The [earlier experiment](../memory/README.md) paired width four with 96 attempts and width five with 256 attempts. The problem sets also differed. We held both factors under experimental control by rerunning each solver at every width and budget on exactly the same ordered rule pairs and random seeds within a run. Instructions that depend on the horizon execute from scratch. In a [32-run pilot](pilot.json) the pooled six-bit solve rate of the two primary methods was only 0.28% at 96 attempts. We added 512 at all widths before training the main sample.

Of 158, 142 and 161 verified statements, 86 ordered pairs across 19 source families qualified at all three widths. Each run held out six such families, drew eight episodes per family and used disjoint training and calibration families. Results average 12 random and 12 hand-tuned starting groups equally. Each matched cell contains 1,179,648 solver-episode opportunities per policy. The statistical unit is the paired run. Repeated episodes and programs share information and identical executions may share computation.

## Prespecified decisions

The first measure is the focused editor’s solve rate minus the coverage editor’s rate at six bits. The second subtracts that same difference at four bits from the first measure. Both adjusted intervals must lie above zero for a budget to pass. The practical criterion also requires both estimates to reach 0.25 points.

| Attempts | Six-bit advantage [interval] | Increase over four bits [interval] | Pass |
| ---: | ---: | ---: | :--- |
| 96 | +0.0096 [−0.0063, +0.0253] | −0.0853 [−0.1693, −0.0005] | No |
| 256 | −0.0052 [−0.0713, +0.0624] | −0.1901 [−0.3449, −0.0356] | No |
| 512 | +0.2728 [+0.1782, +0.3699] | +0.1083 [−0.0670, +0.2796] | No |

Differences are in percentage points. Intervals use 20,000 resamples of whole paired runs with a two-sided 5% error allowance divided across six comparisons, giving 99.1667% per interval. The 96-attempt result is close to zero at the upper end of the second interval. No general scaling claim passed. Five bits is a descriptive intermediate check.

## Matched solve rates

All entries below are percentages. Focused uses updated predictions to shortlist edits, then chooses diverse examples. Coverage uses diversity across the whole training history without shortlisting. Frozen holds generation-one shortlist scores constant. Passive samples at random. All four fit their final predictors from their own full histories and each gets 768 training edits. Parent leaves the best calibrated starter alone. Expert runs the hand-written Study 5 solver directly outside the edit competition.

| Bits | Attempts | Focused | Coverage | Frozen | Passive | Parent | Expert |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 4 | 96 | 30.829 | 30.734 | 30.743 | 30.605 | 30.108 | 34.420 |
| 4 | 256 | 48.895 | 48.710 | 48.694 | 48.283 | 47.885 | 57.432 |
| 4 | 512 | 55.540 | 55.376 | 55.369 | 54.953 | 54.059 | 64.250 |
| 5 | 96 | 7.761 | 7.814 | 7.786 | 7.873 | 7.613 | 7.729 |
| 5 | 256 | 32.461 | 32.170 | 32.246 | 32.171 | 31.713 | 38.892 |
| 5 | 512 | 42.334 | 42.003 | 42.071 | 41.734 | 41.266 | 50.741 |
| 6 | 96 | 0.233 | 0.224 | 0.239 | 0.252 | 0.286 | 0.008 |
| 6 | 256 | 6.652 | 6.657 | 6.656 | 6.722 | 6.703 | 7.255 |
| 6 | 512 | 21.647 | 21.375 | 21.428 | 21.492 | 21.254 | 26.931 |

## When should the editor keep the parent?

On six-bit problems with 512 attempts, the focused editor raised the mean solve rate of random starters from 15.678% to 17.580%. On hand-tuned starters it reduced the mean from 26.831% to 25.714%. Coverage scored 25.555% on the same strong starters. Beating another editor can therefore coincide with harming the solver.

The following comparison with the unedited parent is exploratory. These are paired differences in percentage points with unadjusted 95% intervals from 10,000 whole-run resamples. [Calculation](diagnostics.py) and [results](results/diagnostics.json).

| Bits | Attempts | Random start [interval] | Strong start [interval] |
| ---: | ---: | ---: | ---: |
| 4 | 96 | +2.250 [+2.117, +2.385] | −0.809 [−0.925, −0.693] |
| 4 | 256 | +3.650 [+3.465, +3.836] | −1.628 [−1.777, −1.489] |
| 4 | 512 | +4.395 [+4.171, +4.614] | −1.432 [−1.579, −1.290] |
| 5 | 96 | +0.314 [+0.214, +0.412] | −0.018 [−0.093, +0.056] |
| 5 | 256 | +2.867 [+2.710, +3.021] | −1.371 [−1.493, −1.249] |
| 5 | 512 | +3.732 [+3.551, +3.912] | −1.597 [−1.736, −1.459] |
| 6 | 96 | −0.140 [−0.173, −0.107] | +0.035 [+0.026, +0.044] |
| 6 | 256 | +0.188 [+0.094, +0.287] | −0.289 [−0.363, −0.217] |
| 6 | 512 | +1.902 [+1.760, +2.045] | −1.116 [−1.223, −1.016] |

The four-bit calibration step kept 2,313 of 12,288 random parents and 8,233 of 12,288 strong parents unchanged. An edit can win on calibration and fail on new problems. The strong population is four related crossover programs, so this result cannot establish that all strong solvers respond this way.

**Implication for Study 8.** Give every proposed mathematical tool a chance to compete with doing nothing. Select it on development examples, then use a separate validation batch to decide whether to retain it. Preserve an unmodified strong parent throughout. Charge validation against the same budget in a matched control. Measure whether the new tool helps to construct a verified descendant on fresh tasks.

## Secondary tests

For each width, the extra rows sample verified pairs outside the three-way intersection at 256 attempts, excluding training and calibration source families. The independent transfer set uses 16 new weighted maximum-cut problems per run at 96 attempts, each checked against an exhaustive optimum. Every cell below covers 1,024 runs. Solve rates are percentages.

| Problem | Focused | Coverage | Frozen | Passive | Parent | Expert |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Four bits | 26.299 | 26.262 | 26.310 | 26.017 | 25.786 | 31.426 |
| Five bits | 22.218 | 22.017 | 22.028 | 22.012 | 21.538 | 26.120 |
| Six bits | 3.255 | 3.234 | 3.217 | 3.316 | 3.277 | 2.824 |
| Graph cuts | 17.964 | 17.999 | 17.971 | 17.938 | 17.206 | 18.219 |

The graph result shows no clear edge over diversity. The extra six-bit pairs were harder than the common pairs at 256 attempts. Neither secondary comparison supports general transfer. The witness bank is finite and selected for satisfiability, and the runs reuse source families. No external blinding or independent replication is claimed.

## Reproduction

**Verification completed locally.** All 28 historical tests and ten new tests passed. The original 6C audit passed using temporary Windows compatibility adapters. Study 7 ran directly. Its audit checked 5,298,673 successes across 22,467,304 program-episode evaluations, including 580,413 six-bit successes, and 4,096 sampled Python trajectories. A second execution from the saved seeds reproduced both decompressed archive digests and the statistical summary exactly. The Linux workflow has not been executed here.

The recorded run used Windows 11, Python 3.12.14, NumPy 2.3.5, Clang 22.1.1 and nine worker processes. Training took 67.4 seconds of elapsed time and 563.4 measured CPU seconds. Assessment and reporting took 141.4 seconds and 1,120.5 measured CPU seconds. CPU accounting sums timed worker jobs and parent process time, excluding separate compiler processes. Budgets match search opportunities. Wall times include sharing and are machine-specific.

Use the following commands from the Encabulator root with Python 3.12, NumPy 2.3.5 and a C++17 compiler with 128-bit integers. Linux uses g++ and Windows uses clang++ with the MSVC toolchain. Use a single BLAS thread per process. The original studies assume Linux. The [Linux workflow](../../../.github/workflows/recursive-research.yml) pins Ubuntu 24.04, Python 3.12.14, NumPy 2.3.5 and g++-13 for Study 7.

~~~sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
python -B -m unittest -v research.recursive.scaling.test_scaling
python -B -m research.recursive.scaling.bank
python -B -m research.recursive.scaling.audit research/recursive/scaling/results --jobs 6
python -B -m research.recursive.scaling.run replay research/recursive/scaling/results --jobs 6
python -B -m research.recursive.scaling.diagnostics
~~~

In PowerShell, set `$env:OPENBLAS_NUM_THREADS = '1'`, `$env:OMP_NUM_THREADS = '1'` and `$env:MKL_NUM_THREADS = '1'` in place of the export line. The audit rebuilds the splits, calibration choices, test rows, graph optima, witness counts and statistical report. It reruns one solver per width plus one graph search per run in pure Python. Full replay regenerates the training and test records and checks their decompressed SHA-256 values. Linear algebra backends can affect quantized predictions. Keep all integers exact when parsing the archives.

For a new trial, use a new empty directory. The commands generate a source lock, draw a random training seed and finish training before the test command can generate an independent seed. All records are local. The seed sequence is recorded by the runner without an external timestamp.

~~~sh
python -B -m research.recursive.scaling.run lock fresh-study7
python -B -m research.recursive.scaling.run fit fresh-study7 --jobs 6
python -B -m research.recursive.scaling.run test fresh-study7 --jobs 6
python -B -m research.recursive.scaling.audit fresh-study7 --jobs 6
~~~

[Training metadata](results/fit.json) and [test metadata](results/test.json) bind the [training archive](results/fit.jsonl.gz) and [test archive](results/test.jsonl.gz) to the design. Each JSON line describes one run. Training stores generation hashes and deployed weights. Test records include calibration hashes, selected code, tasks, graph data, every success and full trajectory output digests. The [baseline manifest](baseline.sha256) covers 105 original files checked against revision 2198ced.
