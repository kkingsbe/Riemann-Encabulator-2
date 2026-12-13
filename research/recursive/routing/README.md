# Study 8B · Can the system learn when to compose?

**13 December 2026 · 1,024 paired runs · Removal test passed · Study 9 stays on hold**

When the system had to pick one construction, removing its learned choice reduced the six-bit solve rate from **80.46% to 73.00%**. A simpler rule did better than either. It tried composition whenever two shorter proofs matched and filled any spare attempts with gate substitutions. This solved **92.21% at six bits and 81.34% at seven bits**. We have evidence that the learned choice helped relative to a constant choice. We have no evidence that this learning procedure improved on the best fixed method.

[Protocol](PROTOCOL.md) · [All scores and intervals](results/summary.json) · [Audit](results/audit.json) · [Minimum cover of the old transfer panel](COVER.md) · [Roadmap](../ROADMAP.md)

## What changed since Study 8

The old construction could not produce a solution to any of 28 transfer problems. This time the system could try two ways to build a longer encoding. **Composition** chains two verified encodings through a matching intermediate rule. **Gate substitution** replaces one input of a verified five-bit function with a Boolean gate. Either way the resulting table must agree with the required rule on every local input, depend on both endpoints and reach all eight output triples.

The [preflight](reach.py) found 192 solvable six-bit pairs in 34 source families. Of these, 133 were reachable only by substitution, 32 only by composition and 27 by both. At seven bits the corresponding counts were 108, 56 and 60, for 224 pairs in 38 families. The [statement bank](bank.json) excludes witnesses. The separate [reachability record](reach.json) gives a proof recipe for each available route.

This test grants access to **1,415 shorter claims**, including lower-width facts about held rules. Training, tuning and validation use separate six-bit source families. The solver gets no prior six- or seven-bit answers. It receives 25 proposal slots inside its original 512-attempt budget. The seven-bit evaluator extends the six-bit expert to 127 mutable bits. The wider test uses the same learned tool without additional training. These rates are conditional on a known solvable population and a richer starting library. Comparing them directly to Study 8 would mix several changes.

## Outcomes

The two count columns give the number of runs out of 1,024 that improved on the expert by at least 60 or two percentage points at six bits. All percentages in the final four columns are pooled episode solve rates. The 28 old problems are a subset of the six-bit panel. The 34 new problems are seven-bit pairs absent from the six-bit bank. Only held sources count in each run.

| Method | ≥60 points | ≥2 points | Six bits | Seven bits | Old 28 | New 34 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Original expert | — | — | 18.41% | 0.79% | 8.47% | 0.50% |
| Learned choice | 625 | 1024 | 80.46% | 74.08% | 69.82% | 75.14% |
| Choice removed | 266 | 1024 | 73.00% | 38.90% | 21.13% | 0.36% |
| Frozen after eight families | 604 | 1024 | 79.97% | 69.29% | 70.23% | 66.17% |
| Random split | 130 | 1022 | 60.85% | 48.87% | 61.14% | 39.51% |
| Nearest example | 320 | 1024 | 73.93% | 47.94% | 46.97% | 20.77% |
| Direct search memory | 0 | 152 | 18.97% | 1.49% | 8.19% | 0.45% |
| Gate only | 266 | 1024 | 73.00% | 38.90% | 21.13% | 0.36% |
| Composition only | 0 | 1024 | 49.17% | 59.33% | 100.00% | 78.03% |
| Choose on any match | 760 | 1024 | 82.53% | 77.33% | 100.00% | 78.02% |
| Compositions first, then gates | 985 | 1024 | 92.21% | 81.34% | 100.00% | 78.02% |
| Flexible learner | 932 | 1024 | 89.81% | 76.24% | 89.47% | 67.52% |
| Best fixed allocation on training | 932 | 1024 | 89.81% | 76.24% | 89.47% | 67.52% |

| Test population | Episodes | Expert solves | Learned solves | Choice removed | Compositions first |
| --- | ---: | ---: | ---: | ---: | ---: |
| Six bits | 207,128 | 38,124 | 166,647 | 151,203 | 190,983 |
| Seven bits | 273,344 | 2,165 | 202,504 | 106,335 | 222,327 |
| Old 28 | 38,568 | 3,268 | 26,927 | 8,148 | 38,568 |
| New 34 | 67,984 | 342 | 51,081 | 245 | 53,042 |

Choosing on any match dedicates all tool slots to composition when a join exists and otherwise uses gates. The combined rule spends only the slots needed for the available matches, up to 25, then uses gates. All approaches tune their proposal order with equal budgets. Direct search memory uses its own five-bit winners. Nearest example uses the full shorter library and copies the action of the closest decisive training example.

## What the intervention established

The learner chose a threshold and two actions using verified development results. It learned a conditional rule in 1,016 runs. In 389 it composed only when it found at least two matching joins. In 289 it composed when no exact five-bit claim existed and used substitution otherwise. The remaining eight constant decisions stayed in the denominator.

Blocking the threshold before building the downstream tool left the best dedicated action from training. This was gate substitution in every run. We retuned all eight orderings, which changed the winner 348 times. Restoration reproduced all 1,024 learned records. On the 60-point criterion, 388 runs succeeded only with the learned decision, 29 only with it blocked and 607 tied. The learned rule helped under this restriction. Even within that restriction, the hand-written rule that composed on any match beat learning.

### Paired differences

These are learned minus comparator, in percentage points with adjusted intervals. The first column weights each run equally. Pooled rates above weight runs by their episode count. The last column uses the fraction of runs meeting the 60-point threshold. The protocol uses 20,000 paired whole-run resamples and Bonferroni bounds across 26 contrasts, giving approximately 99.81% intervals individually.

| Comparator | Mean solve difference | Useful-run difference |
| --- | ---: | ---: |
| Choice removed | +8.01 [+7.17, +8.88] | +35.06 [+29.98, +40.41] |
| Frozen after eight families | +0.50 [−0.26, +1.28] | +2.05 [−2.05, +6.23] |
| Random split | +19.55 [+18.13, +21.01] | +48.34 [+42.99, +53.61] |
| Nearest example | +6.73 [+5.89, +7.60] | +29.79 [+24.71, +35.16] |
| Direct search memory | +61.27 [+60.51, +62.02] | +61.04 [+56.25, +65.90] |
| Gate only | +8.01 [+7.17, +8.88] | +35.06 [+29.98, +40.41] |
| Composition only | +30.72 [+29.85, +31.54] | +61.04 [+56.25, +65.90] |
| Choose on any match | −2.74 [−3.48, −2.01] | −13.18 [−17.97, −8.62] |
| Compositions first, then gates | −11.65 [−12.24, −11.08] | −35.16 [−39.84, −30.57] |
| Flexible learner | −9.35 [−10.01, −8.70] | −29.98 [−34.74, −25.29] |
| Best fixed allocation on training | −9.35 [−10.01, −8.70] | −29.98 [−34.74, −25.29] |

The learner passed both outcomes against six of eleven comparators. The comparison with freezing after eight training families was unresolved. Four alternatives were clearly ahead. Learning would have needed to beat every comparator and preserve its advantage at seven bits to advance.

### Why allowing a mixture did not rescue learning

The flexible learner could allocate up to 0, 1, 5 or 25 composition attempts and use gates in the remaining slots. It chose a constant in every run. The best training allocation was one in 201 runs, five in 497 and 25 in 326. The flexible and constant methods tied exactly. Relative to the fixed combined rule, flexible learning lost 2.30 points in mean solve rate [−2.70, −1.95] and 5.18 points in useful-run rate [−7.62, −3.13].

The [pre-lock enumeration](ceiling.json) explains the tie. At the default order used for training, every six-bit statement solved by a smaller allocation was also solved by trying all available joins first. The four allocations solved 143, 170, 175 and 177 of the 192 statements. A threshold cannot improve on that last count on any training subset. Ties favor the smaller constant, which can discard a rare but decisive join in a held family. Across the other seven orders there was just one six-bit statement in one order where a smaller allocation could add a solve.

**Next experiment.** Keep the combined rule as the baseline. Give the system a smaller construction budget or a larger set of competing proofs. Check beforehand that different choices win on different families under the same budget. Then measure whether verified failures help it learn which individual proposal to test next. The system still relies on human-specified constructors, features and fitting rules.

## Verification and limitations

The [design lock](results/lock.json) preceded the [training seed](results/fit-seed.json). The [test seed](results/test-seed.json) includes the completed [training digest](results/fit.json). The [assessment metadata](results/test.json) binds the test to the same design. These are local records without external timestamps. The protocol details three 48-run pilots. The older two-point endpoint saturated, so the final protocol also required a 60-point gain selected from pilot results. The earlier pilots are preserved as summaries. The final pilot can be rerun in this snapshot.

Full replay reproduced both decompressed archives and the statistical report exactly. The audit checked 320,096 development proof records, 885,032 tool hits at test time and 40,289 expert successes. These are records with repetitions, not counts of distinct identities. A separate Python interpreter replayed 256 trajectories per width. The preflight, allocation counts and cover certificate were regenerated. All 34 tests for Studies 7, 8 and 8B passed locally. The [Linux workflow](../../../.github/workflows/recursive-research.yml) has not run here.

Training took 23.15 elapsed seconds and 119.03 measured CPU seconds. Assessment took 28.28 seconds and 168.98 CPU seconds, using eight workers on Windows 11 with Python 3.12.14 and NumPy 2.3.5. CPU totals include worker jobs and parent process time, excluding separate compiler processes. Each arm was charged 41,943,040 direct five-bit evaluations, 184,277,232 six-bit evaluations and 139,952,128 seven-bit evaluations plus the common library, parent references and construction costs. See [audit counts](results/audit.json) for the lookup cap. Physical execution shares identical work.

All panels reuse a finite rule space. Four tapes per pair vary the search, while the constructed proposals are deterministic given the frozen tool and statement. Uncertainty describes variation over splits and tapes here. The design cannot establish learning in another mathematical domain, sustained recursive improvement or external replication.

## Reproduction

Run from the fork root with Python 3.12, NumPy 2.3.5 and C++17 with 128-bit integers. Use clang++ with MSVC on Windows or g++ on Linux. Keep all JSON integers exact, including 128-bit tables. Set one BLAS thread per worker. In PowerShell set the three environment variables with `$env:` in place of export.

~~~sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
python -B -m research.recursive.routing.reach
python -B -m research.recursive.routing.ceiling
python -B -m research.recursive.routing.cover
python -B -m unittest -v research.recursive.routing.test_routing research.recursive.library.test_library research.recursive.scaling.test_scaling
python -B -m research.recursive.routing.audit research/recursive/routing/results --jobs 8
python -B -m research.recursive.routing.run replay research/recursive/routing/results --jobs 8
~~~

Each [training line](results/fit.jsonl.gz) retains the family split, action observations, direct search outcomes, model, tuning scores and hashes, validation outcomes and restoration hashes. Each [test line](results/test.jsonl.gz) holds deployment flags, parent trajectories summarized by loss, table and first hit, and each tool's decision, first successful slot, witness and residual. Method order follows ARMS in [policy.py](policy.py). Rebuild the full proposal list with plan and the frozen model. Scripts refuse to overwrite existing stage records.

For a new sample run these commands with a new empty directory.

~~~sh
python -B -m research.recursive.routing.run lock fresh-study8b
python -B -m research.recursive.routing.run fit fresh-study8b --jobs 8
python -B -m research.recursive.routing.run test fresh-study8b --jobs 8
python -B -m research.recursive.routing.audit fresh-study8b --jobs 8
~~~
