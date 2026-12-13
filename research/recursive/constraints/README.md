# Study 8E. Can the system learn when a composition must fail?

**13 December 2026 · 1,024 paired runs · [Locked protocol](PROTOCOL.md) · [Results](results/summary.json) · [Roadmap](../ROADMAP.md)**

**The system selected useful restrictions from a supplied language.** Removing them before tuning cut the pooled eight-bit solve rate from 98.58% to 73.01% on held families and from 95.09% to 53.08% on reserved pairs. Applying all 32 checks reached 99.07% and 95.11% respectively.

**Hold Study 9.** The learned method passed 22 of 28 comparisons. Across the 12 reserved pairs, all four learned programs rejected exactly the same compositions as the hand-written rule. A fresh rule pair can still exercise the same mathematical decision. We have strong evidence that screening helps these searches. The benefit of learning which checks to keep remains unresolved.

## What the program learned

The solver needs a local binary encoding from one cellular automaton to another. Two compatible shorter encodings can be composed. The update equation then follows by substitution, but the result might ignore its first or last input or fail to produce some output triple.

We supplied a [language](synthesis.py) for comparing the intermediate words the first map can emit with the ones the second map needs. Each instruction checks an output or endpoint condition using a pattern of up to five bits. The search saw no prescribed pattern such as 1010. It evaluated all 529 programs of zero, one or two instructions and maximized the number of training failures they could certify. The ranker, the language, and the proof logic were researcher-supplied. The program selection and identification of incompatible words were automatic.

The search chose two instructions in every run. All selected patterns kept consecutive bits, even though gapped patterns were available. In total it certified 299,420 of 309,410 failed training joins, counting repetitions.

| Output span | Endpoint span | Runs | Invalid joins detected out of 2,704 |
| ---: | ---: | ---: | ---: |
| 5 | 4 | 765 | 2,594 |
| 4 | 4 | 193 | 2,522 |
| 5 | 3 | 50 | 2,408 |
| 4 | 3 | 16 | 2,328 |

The last column uses the full eight-bit join space **after** the experiment. The [certificate](results/proof.json) checks every assertion against an independent reconstruction. The [mathematical note](THEOREM.md) gives a worked example and a separate finite result. A unique three-instruction subset matches all 32 tests, rejecting 2,700 invalid joins. Extending the output test to six symbols and testing both endpoints at the second map's width catches all 2,704 invalid joins with zero false rejections. The fitted solver received no credit for that extension.

## Experiment

We [enumerated](build.py) all 4,278 compatible joins of widths four and five in either order. The verified joins cover 131 pairs. Twelve pairs occur in neither the previous six- and seven-bit banks nor the shorter library. We reserved their **three entire source symmetry families** from training, tuning, validation and the pilot. Thirty familiar pairs in those families enter neither primary test. The remaining 89 pairs supply the held-family test. The [statements](bank.json) are separate from the [proof indices](certificates.json).

In each run, the learner fits on six- and seven-bit examples in 17 families. It chooses among eight list variants on five other families and validates on another five. It receives no eight-bit labels. Each assessment uses four of the 15 eligible eight-bit held families and all 12 reserved pairs. These populations deliberately favor composition and share shorter facts with the solver. We counted solvable pairs during benchmark construction. The test measures transfer within this finite domain.

The [search](policy.py) ranks 25 recipes by the 8D static features, defers those certified to fail and checks exactly three distinct recipes. The full verifier checks all 1,024 local words of any eight-bit encoding it scores. We measure the three tool calls alone at every width, since the previous expert has no eight-bit implementation. Earlier expert-plus-tool rates have a different denominator and search budget.

### Exact solves and useful runs

A useful run gains at least five percentage points over the retuned static branch on the same statements. Each of 1,024 runs contributes 12 reserved-pair trials. Pooled counts reflect repeated tasks under different fits and menus. The final row is a separately charged diagnostic.

| Method | Held, 20,348 | Useful runs | Reserved, 12,288 | Useful runs |
| --- | ---: | ---: | ---: | ---: |
| Learned program | 20,060 (98.58%) | 930 | 11,685 (95.09%) | 1,004 |
| Static, retuned | 14,856 (73.01%) | 0 | 6,523 (53.08%) | 0 |
| Masked, same list | 14,864 (73.05%) | 31 | 6,530 (53.14%) | 8 |
| 8D hand rule | 18,437 (90.61%) | 838 | 11,623 (94.59%) | 994 |
| Combined order | 14,591 (71.71%) | 364 | 7,252 (59.02%) | 638 |
| Best fixed triple | 14,766 (72.57%) | 413 | 6,669 (54.27%) | 398 |
| Random program | 16,614 (81.65%) | 441 | 7,193 (58.54%) | 158 |
| All 32 tests | 20,159 (99.07%) | 932 | 11,687 (95.11%) | 1,003 |
| Static, fourth call | 15,728 (77.30%) | 371 | 7,310 (59.49%) | 449 |

The static intervention removes the learned rule before constructing all eight variants. It changed the winning variant in 162 runs. Restoration reproduced all 1,024 constructions. Validation fell back to the static branch in 19 learned, 29 hand-rule and 20 all-test runs. The learned branch lost to static in one held run and zero transfer runs. The masked comparison keeps the final list fixed. Removing the rule on that list lost 5,196 held and 5,155 transfer solves. Sound deferral cannot remove a valid candidate from the first three on the same list.

### Paired estimates

Differences below are learned minus control, in percentage points, with 95% familywise Bonferroni-adjusted percentile intervals. We resampled whole paired runs 20,000 times. Each run receives equal weight, so mean differences may differ from contrasts of pooled totals. Bold entries missed their required margin. Static mean comparisons required a lower bound above five points. The other comparisons required a positive lower bound.

| Control | Held rate | Reserved rate | Held useful | Reserved useful |
| --- | ---: | ---: | ---: | ---: |
| Static, retuned | 24.69 [23.34, 26.05] | 42.01 [40.68, 43.30] | 90.82 [87.89, 93.55] | 98.05 [96.48, 99.32] |
| Masked, same list | 24.60 [23.25, 25.99] | 41.95 [40.62, 43.26] | 87.79 [84.57, 90.92] | 97.27 [95.51, 98.73] |
| 8D hand rule | 7.55 [6.73, 8.38] | **0.50 [−0.11, 1.21]** | 8.98 [6.15, 12.01] | **0.98 [−0.29, 2.44]** |
| Combined order | 27.41 [26.17, 28.61] | 36.08 [34.88, 37.19] | 55.27 [50.28, 60.16] | 35.74 [30.76, 40.64] |
| Best fixed triple | 25.66 [24.37, 26.98] | 40.82 [38.87, 42.69] | 50.49 [45.12, 55.47] | 59.18 [54.20, 63.96] |
| Random program | 16.57 [15.22, 17.88] | 36.56 [34.66, 38.33] | 47.75 [42.56, 52.75] | 82.62 [78.91, 86.05] |
| All 32 tests | **−0.50 [−0.80, −0.18]** | **−0.02 [−0.39, 0.37]** | **−0.20 [−1.17, 0.78]** | **0.10 [−0.68, 0.98]** |

The hand comparison missed both transfer criteria. The union comparison missed all four. On held families, applying all checks outscored learning which two to keep. On transfer there was no clear difference. The intervals reflect resampled splits and menus. They do not represent uncertainty over a larger population of independent rule families.

## Why the transfer test could not distinguish the rules

The [post-run comparison](results/limits.json) examined every compatible composition for the 12 new pairs. Of 104 joins, the learned programs, hand rule and full union rejected the **same 76**. In 11,448 trials where learned and hand were both active on the same list, the selected positions, scores and first witness always matched. The learned method gained 93 solves and lost 31 against the hand method overall. Of the net 62, 61 came from trials with a validation fallback and the other one from different list choices. The [audit](results/audit.json) reports each pair separately.

### Previous banks as diagnostics

These counts use the three tool calls on earlier held and reserved statements. Both the training data and scoring differ from Study 8D. The two-gate construction contains no composition, making it a negative control. The learned and masked methods matched on every one of its 54,858 lists. Differences from retuned static there come from menu selection.

| Method | Six bits, 76,541 | Seven bits, 89,542 | Two gates, 54,858 |
| --- | ---: | ---: | ---: |
| Learned program | 66,195 (86.48%) | 70,084 (78.27%) | 12,322 (22.46%) |
| Static, retuned | 62,971 (82.27%) | 60,719 (67.81%) | 12,228 (22.29%) |
| Masked, same list | 63,440 (82.88%) | 60,826 (67.93%) | 12,322 (22.46%) |
| 8D hand rule | 65,730 (85.88%) | 68,600 (76.61%) | 12,373 (22.55%) |
| Combined order | 38,991 (50.94%) | 51,014 (56.97%) | 5,780 (10.54%) |
| Best fixed triple | 46,219 (60.38%) | 52,598 (58.74%) | 4,656 (8.49%) |
| Random program | 63,767 (83.31%) | 63,456 (70.87%) | 12,256 (22.34%) |
| All 32 tests | 67,362 (88.01%) | 71,535 (79.89%) | 12,296 (22.41%) |
| Static, fourth call | 66,222 (86.52%) | 66,625 (74.41%) | 14,363 (26.18%) |

## Cost, verification and next step

The [budget ledger](results/audit.json) charges 34,379,340 evaluations per primary method over all runs. This includes 32,899,638 fit checks, 638,976 tuning checks, 79,995 validation checks and 760,731 assessment checks. The extra static call costs another 253,577. The common compilation allowance for 863 shorter maps is 3,727,524 shorter-table reads, 21,803,804 projected-word operations and 2,364,868 packed data bytes. The application cap is 160 bit-set intersections per join or 7,236,878,080 per arm across the study. Each split considers 529 programs and all 2,300 fixed triples per variant. The implementation shares work and computes the full set of signatures even for the compact branch. These logical charges do not establish a runtime saving from compact selection.

Training took 12.78 elapsed and 93.67 CPU seconds. Assessment took 24.29 elapsed and 170.13 CPU seconds on Windows 11 with eight workers, Python 3.12.14 and NumPy 2.3.5. The two CPU totals sum worker jobs and parent time. Population construction, pilot, proof, audit and replay are separate.

The [source lock](results/lock.json) preceded the [training seed](results/fit-seed.json). The [test seed](results/test-seed.json) binds the [sealed fit](results/fit.json). The [test receipt](results/test.json) records both stages. The [fit archive](results/fit.jsonl.gz) holds splits, digests, fitted weights, program scores and interventions. The [assessment archive](results/test.jsonl.gz) contains every attempted position and loss, the first proof and the separate extra check. Keep integers exact through 256 bits. Replay matched both uncompressed hashes and the statistical report. The [audit](audit.py) independently rescored 6,085,848 three-call arm queries including 2,356,969 hits, plus 253,577 extra checks including 74,861 hits. All 72 local tests for Studies 7 through 8E passed. The [Linux workflow](../../../.github/workflows/recursive-research.yml) was updated and has not run here. This is a local study without external replication.

**Study 8F** should test whether the system can derive a less expensive sufficient check. Charge only the work each method actually performs, including deriving the restriction. Compare verified solves at equal compute against the full set, the finite bound and direct verification. Establish on development cases that stronger checks have opportunities to matter before freezing a separate transfer generator.

## Reproduce

Run from the fork root. Use Python 3.12 with NumPy 2.3.5. The cross-study tests also need a C++17 compiler with 128-bit integer support. In PowerShell set the thread variables individually with `$env:`.

~~~sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
python -B -m unittest research.recursive.constraints.test_constraints research.recursive.structural.test_structural research.recursive.ranking.test_ranking research.recursive.routing.test_routing research.recursive.library.test_library research.recursive.scaling.test_scaling
python -B -m research.recursive.constraints.build
python -B -m research.recursive.constraints.audit research/recursive/constraints/results --jobs 8
python -B -m research.recursive.constraints.run replay research/recursive/constraints/results --jobs 8
python -B -m research.recursive.constraints.proof
python -B -m research.recursive.constraints.limits
~~~

The [pilot](pilot.json) uses separate deterministic seeds. To repeat it, run `python -B -m research.recursive.constraints.pilot`. To draw new samples, use a new empty destination.

~~~sh
python -B -m research.recursive.constraints.run lock fresh-study8e
python -B -m research.recursive.constraints.run fit fresh-study8e --jobs 8
python -B -m research.recursive.constraints.run test fresh-study8e --jobs 8
python -B -m research.recursive.constraints.audit fresh-study8e --jobs 8
~~~
