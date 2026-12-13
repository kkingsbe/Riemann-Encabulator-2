# Study 8D. Does ranking by mathematical properties transfer?

**13 December 2026 · 1,024 paired runs · [Protocol](PROTOCOL.md) · [Results](results/summary.json) · [Roadmap](../ROADMAP.md)**

The learned ranker beat the Study 8C tree and the fixed combined order on all three full panels. It made exactly the same three choices after all **162,696** list permutations. Most of the benefit came from ranking the recipes by their properties before seeing any failures.

**Keep Study 9 on hold.** The full method passed 25 of 32 statistical comparisons. On the new construction, hiding failures improved performance. On the 34 original seven-bit pairs absent at six bits the combined order won by 6,996 episodes. Four misses exposed a [general obstruction to composing maps](OBSTRUCTION.md). This gives us a specific rule to try to learn in Study 8E.

## What changed

Each task asks for a local binary encoding that takes one cellular automaton to another. It must preserve the update equation on every local input, depend on both endpoints and produce all eight three-bit output neighborhoods. The 512-call expert keeps its first 509 attempts. The tool spends the last three checking distinct recipes from a list of 25. A valid solution persists. All arms use the same expert tapes.

Study 8C picked positions according to past success and the size of the last errors. Here the [ranker](model.py) learns from [properties of the proposed construction](features.py), including influence of individual inputs, symmetries and the shorter laws it uses. A second model relates the proposed change to what failed on earlier attempts. Only the [checker](checker.py) evaluates a chosen map. The ranking code never sees an untried map's score.

Each run used 16 six-bit source symmetry families for fitting, five for choosing the menu, five for validation and eight for assessment. Width seven adds the families absent at width six. The first two panels use the [original 8B population](../routing/bank.json). The [new construction](build.py) replaces two inputs of a five-bit map with independent two-input gates. It produced 160 solvable rule pairs, of which 158 occur in the original seven-bit bank. This is a transfer test across constructions in a familiar domain. Only two of its pairs are new to that bank.

## Exact successes

Each entry shows solved episodes and the pooled rate. The new-pair column is part of the original seven-bit column. The last column counts runs where the six-bit solve rate improved on the original expert by at least 50 percentage points.

| Method | Six bits, 205,804 | Seven bits, 271,764 | Two gates, 173,216 | New pairs, 67,700 | Useful runs |
| --- | ---: | ---: | ---: | ---: | ---: |
| Full ranking | 172,356 (83.75%) | 166,810 (61.38%) | 35,368 (20.42%) | 35,459 (52.38%) | 990 |
| Static, retuned | 170,446 (82.82%) | 166,072 (61.11%) | 36,531 (21.09%) | 35,169 (51.95%) | 968 |
| Masked, same menu | 170,811 (83.00%) | 165,818 (61.02%) | 36,920 (21.31%) | 35,122 (51.88%) | 972 |
| Error magnitude | 171,944 (83.55%) | 167,177 (61.52%) | 35,290 (20.37%) | 35,794 (52.87%) | 981 |
| 8C positional tree | 150,471 (73.11%) | 137,133 (50.46%) | 10,349 (5.97%) | 37,060 (54.74%) | 744 |
| 8B combined order | 118,498 (57.58%) | 151,927 (55.90%) | 10,410 (6.01%) | 42,455 (62.71%) | 66 |
| Best fixed triple | 143,178 (69.57%) | 135,212 (49.75%) | 11,910 (6.88%) | 36,521 (53.95%) | 557 |
| Nearest example | 115,642 (56.19%) | 107,628 (39.60%) | 13,394 (7.73%) | 22,455 (33.17%) | 79 |
| Random | 94,371 (45.85%) | 99,881 (36.75%) | 13,926 (8.04%) | 19,311 (28.52%) | 1 |
| Unmodified expert | 37,986 (18.46%) | 2,165 (0.80%) | 1,521 (0.88%) | 363 (0.54%) | 0 |

Every method passed validation in all 1,024 runs. The full ranker never lowered the solve count relative to the unmodified expert on either original panel. It did so in one two-gate run. At the earlier two-point and the stricter 60-point six-bit thresholds it cleared 1,024 and 734 runs respectively.

## Did the failures help?

The [intervention](policy.py) removed the conditional model before constructing descendants. The static branch chose a different menu in 156 runs. Restoring the full model reproduced all 1,024 original constructions. The masked branch kept the full method's selected menu and first choice. It used the static ranking for later choices. The magnitude-only control retained recipe relations and learned how to use the size of an error, without its direction or type.

| After the first check | Six bits | Seven bits | Two gates |
| --- | ---: | ---: | ---: |
| Failed first attempts | 21,967 | 39,799 | 38,621 |
| Second choice changed by feedback | 3,380 | 9,412 | 10,573 |
| Tool found a solution only with feedback | 767 | 1,243 | 300 |
| Tool found a solution only when masked | 271 | 989 | 688 |

These are statement occurrences before the expert prefix and four tape repetitions. On two-gate tasks feedback lost more than twice as many solutions as it rescued. Error type and direction supplied no conclusive advantage over magnitude alone on any primary outcome.

### Paired estimates

Full minus control in percentage points with simultaneous 95% Bonferroni-adjusted percentile intervals. The [analysis](experiment.py) resampled whole paired runs 20,000 times. Each run receives equal weight, so these contrasts can differ from differences in the pooled rates. **Bold** marks a comparison whose lower bound did not clear zero.

| Control | Six-bit rate | Useful runs | Seven-bit rate | Two-gate rate |
| --- | ---: | ---: | ---: | ---: |
| Static, retuned | 0.95 [0.67, 1.24] | 2.15 [0.49, 4.00] | **0.28 [−0.18, 0.71]** | **−0.64 [−1.13, −0.13]** |
| Masked, same menu | 0.77 [0.59, 0.95] | 1.76 [0.29, 3.42] | 0.36 [0.11, 0.61] | **−0.92 [−1.19, −0.66]** |
| Error magnitude | **0.20 [−0.02, 0.43]** | **0.88 [−0.39, 2.25]** | **−0.13 [−0.42, 0.17]** | **0.09 [−0.30, 0.48]** |
| 8C positional tree | 10.37 [9.70, 11.05] | 24.02 [19.63, 28.36] | 11.02 [10.12, 11.91] | 14.62 [13.70, 15.53] |
| 8B combined order | 25.99 [25.24, 26.78] | 90.23 [87.17, 93.07] | 5.66 [4.87, 6.44] | 14.52 [13.55, 15.45] |
| Best fixed triple | 13.94 [13.06, 14.80] | 42.29 [37.30, 47.07] | 11.82 [10.72, 12.94] | 13.56 [12.66, 14.44] |
| Nearest example | 27.29 [26.36, 28.23] | 88.96 [85.80, 91.99] | 22.15 [21.20, 23.09] | 12.76 [11.89, 13.68] |
| Random | 37.84 [36.99, 38.70] | 96.58 [94.73, 98.14] | 24.82 [23.91, 25.67] | 12.59 [11.67, 13.50] |

The protocol also required the full rule to beat the best fixed triple, combined order and positional tree on the new pairs. All three outscored it there.

## What the permutation establishes

We permuted each frozen list, applied the same fitted decision procedure again and mapped each choice back to its original recipe. Content scores and tie breaking are independent of the incoming order by construction. Every full trace, including losses and first witness, matched. This checks implementation consistency. It cannot establish transfer by itself.

| Pooled solve rate after permutation | Six bits | Seven bits | Two gates |
| --- | ---: | ---: | ---: |
| Full ranking | 83.75% | 61.38% | 20.42% |
| 8C positional tree | 47.26% | 37.56% | 8.83% |
| 8B combined order | 45.00% | 35.06% | 8.49% |

## Where the transfer gap came from

After sealing assessment, a [separate calculation](diagnose.py) checked every entry on the full ranker's selected lists. The [counts](results/diagnosis.json) separate failures to offer any valid recipe from failures to choose one. The ceiling assumes an oracle can choose any reachable solution and retains successes in the expert prefix. It was never available during search.

| Episodes | Full ranking | First three on the same list | Oracle on the same list |
| --- | ---: | ---: | ---: |
| Six bits | 172,356 | 120,319 | 189,583 |
| Seven bits | 166,810 | 162,910 | 221,512 |
| Of which new pairs | 35,459 | 41,385 | 52,580 |
| Two gates | 35,368 | 17,406 | 78,751 |

On the new pairs, 13,141 of 16,925 selected lists contained a solution. Every one of these had a valid composition. The learned tool missed 4,303 of them. On the four new pairs leading to rule 112, the learned tool missed every valid composition across 1,356 lists. These four pairs account for 5,271 of the 5,926 net episode deficit to the first three on the same lists. On the two-gate construction, just 19,500 of 43,304 lists contained a valid recipe at all.

**Next experiment.** Teach a program to infer constraints on the intermediate words of a composition using shorter proofs and training failures. The [post-run proof](OBSTRUCTION.md) shows why the word 1010 matters here and supplies a hand-written control. Compare machine-derived restrictions with that control and the static ranker, charge their construction and lookup costs and test on fresh problems. Leave the present outcomes fixed.

## Verification and reproduction

The [source lock](results/lock.json) preceded the [training seed](results/fit-seed.json). The [assessment seed](results/test-seed.json) binds the [sealed training digest](results/fit.json). [Assessment metadata](results/test.json) links the stages. These are local records without an external timestamp. The benchmark and shorter proofs were available during design. The [pilot](pilot.json) used separate seeds. This study establishes neither external replication nor a second self-improvement step.

The [fit archive](results/fit.jsonl.gz) stores splits, training report digests, weights, control models, tuning, validation and restoration records. The [assessment archive](results/test.jsonl.gz) records the expert loss, table and first hit, then three position and score pairs plus the first successful table for each method and each permutation control. The [method order](policy.py) is fixed. Indices refer to the original list. Preserve integers up to 128 bits when reading witnesses.

The [audit](results/audit.json) reconstructed and rescored 5,857,056 queries including permutations, with 1,258,092 exact tool hits. It checked all 160 two-gate certificates, 41,672 expert successes and 768 complete sampled expert trajectories. The [independent scorer](audit.py) regenerates each five-field failure report from local words. Replay reproduced both uncompressed archive hashes and the complete statistical report. All 58 local tests for Studies 7 through 8D passed. The [Linux workflow](../../../.github/workflows/recursive-research.yml) includes the checks but has not run here.

Training took 26.51 elapsed seconds and 195.14 measured CPU seconds. Assessment took 45.28 elapsed seconds and 281.80 CPU seconds. The run used eight workers on Windows 11 with Python 3.12.14, NumPy 2.3.5 and clang++. CPU totals include worker jobs and the parent process, excluding compiler processes. Each arm accounts for 184,045,520 six-bit and 227,829,760 seven-bit evaluations, plus the common library and references. Permutation checks cost a separate 333,201,408 logical calls per tested arm. Sharing identical computations never releases a query slot.

Run from the fork root with Python 3.12, NumPy 2.3.5 and C++17 with 128-bit integer support. Use g++ on Linux or clang++ with MSVC on Windows. In PowerShell set the thread variables individually with `$env:`.

~~~sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
python -B -m unittest research.recursive.structural.test_structural research.recursive.ranking.test_ranking research.recursive.routing.test_routing research.recursive.library.test_library research.recursive.scaling.test_scaling
python -B -m research.recursive.structural.build
python -B -m research.recursive.structural.audit research/recursive/structural/results --jobs 8
python -B -m research.recursive.structural.run replay research/recursive/structural/results --jobs 8
python -B -m research.recursive.structural.diagnose
python -B -m research.recursive.structural.obstruction
~~~

To sample new splits and tapes use an empty destination. The separate pilot command is `python -B -m research.recursive.structural.pilot`.

~~~sh
python -B -m research.recursive.structural.run lock fresh-study8d
python -B -m research.recursive.structural.run fit fresh-study8d --jobs 8
python -B -m research.recursive.structural.run test fresh-study8d --jobs 8
python -B -m research.recursive.structural.audit fresh-study8d --jobs 8
~~~
