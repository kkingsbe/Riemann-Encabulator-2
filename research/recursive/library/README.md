# Study 8 · Can verified discoveries build useful tools?

**13 December 2026 · 1,024 paired runs · Study 9 remains on hold**

The growing library raised the main solve rate from **22.77% to 24.91%** at the same 512 attempts. Search with memory alone did at least as well in this sample. Removing the highest-ranked new parent and rebuilding the library **increased** the fraction of useful runs by 2.54 percentage points. The separate transfer test lost 356 solves. The study supports a solver improvement on one problem bank. It fails the [roadmap’s](../ROADMAP.md) test of recursive improvement.

[Locked protocol](PROTOCOL.md) · [Full results](results/summary.json) · [Audit counts](results/audit.json) · [Proof for an infinite family of widths](THEOREM.md)

## What the system built

A binary cellular automaton updates each bit from its two neighbors and itself. A width-k encoding reads k consecutive bits to produce one new bit. An identity R → S means that applying the encoding after an R update agrees everywhere with updating the encoded sequence by S. Verification checks every local input, both endpoint dependencies and all eight encoded triples.

In each run, the system found four-bit functions **A** with such proofs. It substituted a two-input gate for one input of A, checked the resulting five-bit candidates and retained new verified functions **B**. A fresh solver could then use B to generate 25 six-bit proposals for its final 25 attempts. A separate validation set decided whether to deploy B or keep the unchanged expert. The system supplied the tables. Researchers supplied the gate choices, ranking and compiler. The learned entries did not change these rules.

In [run 0](THEOREM.md), two OR substitutions produced a verified solution for 214 → 250. The same formula works at every width from five onward for ten nontrivial source-to-target pairs. The general proof came from follow-up analysis after the experiment. It is separate from the measured machine discovery.

## Did growth help?

A run counted as useful when its deployed method solved at least four additional main episodes out of 192, the smallest integer gain meeting the two-point threshold. The five comparisons use the same 20,000 whole-run bootstrap samples. Intervals are two-sided 99% each for a Bonferroni family level of 95%. Differences are growth minus control in **percentage points of useful runs**, a different quantity from the fraction of episodes solved.

| Method | Useful runs | Rate | Growth minus method | Adjusted interval | Growth wins / losses |
| --- | ---: | ---: | ---: | ---: | ---: |
| Growing | 350 | 34.18% | — | — | — |
| Frozen starting eight | 326 | 31.84% | +2.34 | −2.05 to +6.84 | 170 / 146 |
| Random valid eight | 316 | 30.86% | +3.32 | −1.07 to +7.91 | 176 / 142 |
| Direct search with memory | 376 | 36.72% | −2.54 | −6.54 to +1.46 | 118 / 144 |
| Hand-written composition | 155 | 15.14% | +19.04 | +14.55 to +23.54 | 275 / 80 |
| Selected parent blocked | 376 | 36.72% | −2.54 | −4.79 to −0.29 | 27 / 53 |

**Only composition lost clearly to growth.** Frozen, random and memory remained unresolved. The removal comparison went significantly in the opposite direction from the prediction. Of the 350 useful growth runs, 298 traced to a parent outside the starting eight. A lineage establishes how the system built the tool. It cannot establish that this parent was necessary.

The intervention removed the highest-ranked new A before its first expansion, filled the vacancy and regenerated the downstream candidates and deployment decision. This changed the ordered shortlist in 960 runs and the winning B in 345. The blocked branch alone succeeded in 53 runs, the original alone in 27 and their usefulness indicators tied in 944. Restoring A reproduced the original growth record in all 1,024. This tests the specified ranking and replacement procedure. It does not imply that every removed function was harmful.

## What the fresh solver gained and lost

| Method | Deployed runs | Main solves | Main if always used | Runs harmed on main | Transfer solves |
| --- | ---: | ---: | ---: | ---: | ---: |
| Unchanged expert | — | 44,766 | — | — | 9,692 |
| Growing | 603 | 48,980 | 51,726 | 108 | 9,336 |
| Frozen | 573 | 48,804 | 51,525 | 136 | 9,355 |
| Random | 582 | 48,476 | 51,127 | 134 | 9,334 |
| Memory | 639 | 49,190 | 52,186 | 117 | 9,311 |
| Composition | 248 | 46,692 | 46,659 | 48 | 9,542 |
| Blocked | 620 | 49,343 | 52,026 | 107 | 9,330 |

Main uses 196,608 episodes. Growth gained 5,322 exact solves and lost 1,108, a net **+4,214**. Validation protected some trials but left 2,746 main solves on the table relative to always deploying the selected B. The always-deploy comparison is descriptive. The locked decision used validation throughout.

Transfer uses 114,688 episodes on 28 pairs absent from Study 7. Growth fell from 8.45% to 8.14%, adding zero solves and losing 356. No method cleared the useful-run threshold once on this panel. Without validation each assisted method solved exactly 9,076, the common count before the final 25 attempts. No selected tool added a transfer hit.

## Why transfer failed

A [post-study exhaustive check](reachability.py) used a separate Python implementation. It packed one bit per candidate, inferred all admissible four-bit source laws and applied both substitutions using strings. It allowed **all** 324 verified four-bit tables, even those from reserved families, and dropped the requirement that the five-bit intermediate have a proof. That larger space contains 6,263 five-bit tables and **96,774 distinct six-bit outputs**.

The larger space can solve all 90 nonreserved bank pairs and **zero of 28** outside pairs. A direct composition witness passed for every outside pair. The [counts by pair](results/reachability.json) establish a limit of this two-step gate grammar even with perfect selection. Direct memory and the composition control can supply other five-bit functions, so the impossibility statement concerns only the two gate substitutions from certified A. The composition control builds five-bit tools and uses the same final compiler as everyone else. Direct six-bit composition was used to construct the outside benchmark.

Study 7 used related gate constructions to generate its satisfiable bank. This favors methods with matching structure. Across runs the same finite families recur. The transfer statements were visible during design and pilots, with all seven source families excluded from learning. These are fresh solver trials on a known finite panel. There was no external replication or blinded challenge.

**Next experiment.** Keep the expert and memory controls. Allow a learned tool to combine two independently verified inputs on matching intermediate rules as well as substituting a gate. Measure which families each construction can reach before freezing a new challenge. Test whether the system can learn which construction to invoke and whether removing that learned choice hurts. Repeat the Study 8 comparison before considering Study 9.

## Evidence and reproduction

The [source lock](results/lock.json) precedes the [training seed](results/fit-seed.json). The [training digest](results/fit.json) is bound to the later [test seed](results/test-seed.json) and [test metadata](results/test.json). These are local records without an external timestamp. Each line of the [training archive](results/fit.jsonl.gz) retains the discovery checkpoint, failed and successful proposals, lineage, tuning and deployment records. The [test archive](results/test.jsonl.gz) retains decisions, all exact successes and hashes that include misses. Read integers exactly.

For each run, checkpoint.A pairs each parent table with its laws. A positive proposal in methods[arm].B has one or more five-bit certificates. The proposals array records every attempted table, including misses. For a gate branch, slot j belongs to active parent floor(j/20). The remainder specifies the input and gate in [compiler order](tools.py). The first matching slot records the derivation. A null slot indicates a memory fallback. The memory branch uses direct expert winners and the composition branch cycles through its logged pairs. The archived source hashes identify the scalar checker. Inactive entries remain available for replay.

The [budget](PROTOCOL.md) charges each arm 767,049,240 four-bit, 49,490,880 five-bit and 544,210,944 six-bit candidate-rule evaluations over all runs, plus a cap of 52,428,800 construction lookups. Repeated slots cannot be reused. All shortlists filled. Growth proposed 163,840 five-bit tables counting repetitions. Of these, 135,943 slots produced no accepted identity.

Training took 28.63 seconds elapsed and 211.13 measured CPU seconds. Testing and reporting took 10.85 seconds and 67.58 CPU seconds with eight workers on Windows 11, Python 3.12.14 and NumPy 2.3.5. CPU time sums worker job and parent process time and excludes separate compiler processes. Replay reproduced both decompressed archive hashes and the summary. The [audit](audit.py) rechecked 313,698 six-bit successes over 1,669,872 distinct solver and episode combinations within runs and compared 1,024 searches to a separate Python interpreter.

Run from the fork root with Python 3.12, NumPy 2.3.5 and a C++17 compiler. The recorded Windows run uses clang++ with MSVC. Linux uses g++. The [Linux workflow](../../../.github/workflows/recursive-research.yml) has been extended but was not executed here.

~~~sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
python -B -m unittest -v research.recursive.library.test_library research.recursive.scaling.test_scaling
python -B -m research.recursive.library.audit research/recursive/library/results --jobs 8
python -B -m research.recursive.library.run replay research/recursive/library/results --jobs 8
python -B -m research.recursive.library.reachability
python -B -m research.recursive.library.family
~~~

In PowerShell set each thread variable to '1' with `$env:` in place of the export line. To rerun the two pilots use `python -B -m research.recursive.library.pilot --early` and repeat without the flag. For a new confirmatory sample use a new directory.

~~~sh
python -B -m research.recursive.library.run lock fresh-study8
python -B -m research.recursive.library.run fit fresh-study8 --jobs 8
python -B -m research.recursive.library.run test fresh-study8 --jobs 8
python -B -m research.recursive.library.audit fresh-study8 --jobs 8
~~~
