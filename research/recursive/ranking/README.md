# Study 8C · Can a failed check improve the next proposal?

**13 December 2026 · 1,024 paired runs · Six-bit comparisons passed · Transfer failed**

With only three tool calls, the learned rule solved **72.93%** of held six-bit episodes. The best fixed triple solved **69.72%**. Removing the response to errors and rebuilding the tool cost 6,650 solves. At seven bits the learned rule solved **49.94%**, behind the original combined order at **55.27%**. Study 9 remains on hold.

[Locked protocol](PROTOCOL.md) · [All scores](results/summary.json) · [Independent audit](results/audit.json) · [Exact three-attempt limits](BOUND.md) · [Roadmap](../ROADMAP.md)

## What the system learned

Each task asks for a Boolean encoding that maps one cellular automaton rule to another. The verifier tests every local input, both endpoints and all eight output neighborhoods. A failed candidate returns a numerical error count with penalties for missing conditions. An exact hit has zero error.

We kept [Study 8B’s](../routing/README.md) public library of shorter proofs, 25 proposed constructions per menu and original 512-attempt solver. This time a tool could spend only the final **three** attempts. It had to select a recipe before seeing its score. Each run trained on 16 source families, chose among eight menus on five other families and validated on another five. Only six-bit statements entered those stages. Test workers received the frozen choices and started each problem with no prior attempts.

The system enumerated all 2,300 triples on training problems to find the strongest fixed positions for each menu. It used the same opening position for the adaptive rule. After a failure, it chose the two remaining positions that best covered similar training failures. A second failure updated the last choice. Five bands summarized error size. No new test-time candidate could be checked for free.

### A failure that mattered

In run 0, both methods started rule 10 → 2 at position 4 of menu 1, using zero-based indices. That gate proposal failed on 68 inputs. On **00100000**, updating then encoding produced 1 while encoding then updating produced 0. The learner saw only the error score. It next tried position 0, chaining the verified maps 10 → 34 and 34 → 2. The resulting six-bit table passed every check. It is one of [Study 8B’s 22 cover tables](../routing/COVER.md).

| Approach on the same menu | Attempt 1 | Attempt 2 | Attempt 3 |
| --- | --- | --- | --- |
| Learned feedback | Slot 4, error 68 | Slot 0, exact | Charged padding |
| Feedback masked | Slot 4, error 68 | Slot 24, error 40 | Slot 3, error 64 |

The unmodified expert missed all four tapes for this statement. Run [the example](example.py) to reconstruct both paths and the counterexample. Feedback also made mistakes. In the same run on rule 127 → 55, the masked order succeeded on its second attempt while the adaptive rule missed.

## Main and transfer results

All percentages below are pooled episode solve rates. The first three columns of numbers count runs gaining at least 50, two or 60 percentage points over the original expert at six bits. The [48-run pilot](pilot.json) showed that two points was too easy to distinguish methods. The protocol fixed 50 points before confirmation, near the middle of the six-bit pilot results. The other two thresholds preserve context from earlier studies.

| Method | ≥50 | ≥2 | ≥60 | Six bits | Seven bits | New 34 | Aligned |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Original expert | — | — | — | 18.24% | 0.77% | 0.50% | 0.77% |
| Learned feedback | 746 | 1024 | 274 | 72.93% | 49.94% | 54.90% | 64.41% |
| Best fixed triple | 591 | 1024 | 217 | 69.72% | 49.60% | 54.46% | 62.56% |
| Feedback masked, same menu | 532 | 1024 | 170 | 68.42% | 47.07% | 51.90% | 61.38% |
| Shuffled failure counts | 511 | 1024 | 148 | 68.15% | 47.71% | 51.38% | 60.74% |
| Individual hit frequency | 419 | 1024 | 95 | 66.07% | 49.86% | 56.70% | 62.28% |
| 8B combined, first three | 67 | 1024 | 0 | 57.53% | 55.27% | 62.72% | 56.67% |
| Nearest example | 78 | 1024 | 6 | 56.52% | 39.77% | 34.08% | 47.42% |
| Random positions | 0 | 1024 | 0 | 45.88% | 36.01% | 28.71% | 41.02% |

The six-bit panel contained 206,660 episodes. Seven bits used 272,376 episodes with the original menu generation. The new 34 are seven-bit statements absent from the six-bit bank, with 67,508 episodes when their families were held. Aligned is a diagnostic on the same seven-bit tapes. It changes how gates are constructed and ordered. Neither subset nor diagnostic is an independent replication.

| Episodes solved | Six bits | Seven bits | New 34 |
| --- | ---: | ---: | ---: |
| Unmodified expert | 37,702 | 2,108 | 338 |
| Learned feedback | 150,724 | 136,016 | 37,065 |
| Best fixed triple | 144,074 | 135,112 | 36,766 |
| Combined order, first three | 118,891 | 150,530 | 42,341 |
| Combined order, all 25 | 190,719 | 221,946 | 52,576 |

The [25-call reference](results/reference25.json) was run separately after sealing assessment, on exactly the same tasks and tapes. It used 25 of the 512 attempts for constructed proposals and achieved 92.29% and 81.49%. The equal-budget ranking comparisons all use three tool calls.

### What removing the rule changed

**Full removal.** We substituted each menu’s best fixed triple before selecting the downstream tool. Retuning changed the chosen menu in 637 runs. Restoring the adaptive rule reproduced the original records in all 1,024. In the 50-point comparison, 229 runs passed only with feedback, 74 only after removal and 721 tied.

**Same first proposal.** A second control kept the adaptive winner’s menu and opening position while replacing its later choices with the fixed ones. Across 51,665 six-bit statement appearances, 35,876 opening proposals failed. The adaptive rule changed the second position 22,228 times. It recovered 5,518 statements missed by the masked order and lost 2,755 that the masked order solved. These are raw tool decisions before combining with the expert. Shuffling the positive error groups in training also reduced performance, even though it preserved every success label.

### Adjusted comparisons

Differences are adaptive minus comparator in percentage points. The mean solve differences give each paired run equal weight. The table above instead counts each episode equally. Brackets give Bonferroni-adjusted percentile intervals across all 21 contrasts, using 20,000 whole-run resamples and a 95% family confidence level.

| Comparator | Six-bit mean | Runs gaining ≥50 points | Seven-bit mean |
| --- | ---: | ---: | ---: |
| Best fixed triple | +3.17 [+2.38, +3.96] | +15.14 [+10.06, +20.02] | +0.43 [−0.46, +1.33] |
| Feedback masked, same menu | +4.56 [+3.94, +5.16] | +20.90 [+16.31, +25.29] | +3.04 [+2.25, +3.84] |
| Shuffled failure counts | +4.85 [+4.07, +5.60] | +22.95 [+18.07, +28.03] | +2.25 [+1.43, +3.03] |
| Individual hit frequency | +6.84 [+6.12, +7.59] | +31.93 [+26.86, +37.03] | +0.32 [−0.71, +1.38] |
| 8B combined, first three | +15.34 [+14.60, +16.07] | +66.31 [+61.62, +70.90] | −5.20 [−5.91, −4.50] |
| Nearest example | +16.42 [+15.56, +17.25] | +65.23 [+60.64, +69.63] | +10.49 [+9.67, +11.36] |
| Random positions | +27.16 [+26.34, +27.94] | +72.85 [+68.65, +77.15] | +14.08 [+13.28, +14.89] |

The learned rule cleared all 14 six-bit checks and four of seven transfer checks. The transfer comparisons with the best fixed triple and individual hit frequency were unresolved. The three-call combined order clearly beat feedback. It also won on the new-pair subset. The protocol required every adjusted lower bound to exceed zero and a gain on that subset.

## Why transfer was difficult

The ranker learned **positions**. At seven bits the meaning of a position changed. Study 8B used different compositions and a shuffled selection of three-input gates. In the prespecified alignment diagnostic, we kept those seven-bit compositions but lifted a six-bit binary gate g to g(g(a,b),c) at its corresponding slot. The learned tool reached 64.41%. The candidate set changed as well as its order.

A separate [exact permutation analysis](results/permutation.json) held each candidate set fixed, kept the composition prefix intact and averaged over all permutations of the gate positions. The original recipes then gave **50.43%** and the aligned recipes **54.52%**. The aligned order added another 9.89 percentage points over its own shuffled expectation. This suggests both the available gates and their placement mattered. The original transfer result stands.

The [finite calculation](BOUND.md) establishes that, with the default menu and the full finite population available for optimization, adapting to error bands can solve 168 six-bit statements versus 141 for any fixed triple. At seven bits the corresponding limits are 167 and 140. An opportunity for better decisions exists at both widths. The trained six-bit policy did not reliably exploit it at seven bits.

**Next experiment.** Represent proposals by their mathematical properties, such as the parent identity, gate and input slot. Learn from the structure of failed checks. Keep the candidate set unchanged while permuting positions, and compare with both this tree and the combined order. Preserve the original transfer requirement before considering Study 9.

## Verification and reproduction

The [source lock](results/lock.json) preceded the [training seed](results/fit-seed.json). The [assessment seed](results/test-seed.json) contains the sealed [training digest](results/fit.json). The [test metadata](results/test.json) binds both stages. These are local records without external timestamps. The finite bank was visible in earlier work, and shorter facts about test sources are shared. The study measures generalization over splits and search tapes within that setting. It provides no external replication or second self-improvement step.

The [training archive](results/fit.jsonl.gz) stores family assignments, digests of ordered training outcomes, all eight fitted models, tuning and validation evidence, and the restored branch digest. The [test archive](results/test.jsonl.gz) stores the expert’s loss, table and first hit for each tape, each queried position with its score, and the first winning table in [method order](policy.py). Keep integers exact up to 128 bits.

Full replay matched both decompressed archives and the complete statistical report. The audit independently reconstructed and rescored **4,508,472** tool queries, including the diagnostic panel and failed attempts. It checked 1,206,039 exact tool hits, 39,810 expert successes and 512 scalar expert trajectories. These counts include repeated statements. All 46 tests for Studies 7 through 8C passed locally. The [Linux workflow](../../../.github/workflows/recursive-research.yml) was updated and has not run here.

Training took 15.49 elapsed seconds and 106.59 measured CPU seconds. Assessment took 26.33 elapsed seconds and 176.59 CPU seconds on Windows 11, with eight workers, Python 3.12.14, NumPy 2.3.5 and clang++. Measured CPU sums worker jobs and the parent process and excludes compiler processes. The [audit](results/audit.json) charges each arm 184,798,888 six-bit and 139,456,512 seven-bit evaluations for the main experiment, plus the common references and separate diagnostics. Deterministic work can be shared without reallocating slots.

Run from the fork root with Python 3.12, NumPy 2.3.5 and C++17 with 128-bit integer support. Use g++ on Linux or clang++ with MSVC on Windows. In PowerShell set each thread variable with `$env:` instead of export.

~~~sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
python -B -m research.recursive.ranking.preflight
python -B -m unittest research.recursive.ranking.test_ranking research.recursive.routing.test_routing research.recursive.library.test_library research.recursive.scaling.test_scaling
python -B -m research.recursive.ranking.audit research/recursive/ranking/results --jobs 8
python -B -m research.recursive.ranking.run replay research/recursive/ranking/results --jobs 8
python -B -m research.recursive.ranking.example
python -B -m research.recursive.ranking.benchmark research/recursive/ranking/results
python -B -m research.recursive.ranking.bound
python -B -m research.recursive.ranking.permutation
~~~

For a new sample use a new empty directory. The separate pilot command is `python -B -m research.recursive.ranking.pilot`.

~~~sh
python -B -m research.recursive.ranking.run lock fresh-study8c
python -B -m research.recursive.ranking.run fit fresh-study8c --jobs 8
python -B -m research.recursive.ranking.run test fresh-study8c --jobs 8
python -B -m research.recursive.ranking.audit fresh-study8c --jobs 8
~~~
