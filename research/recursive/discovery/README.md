# Study 5 · Can a search program improve its own algorithm?

13 December 2026 · [Initial protocol](protocol.json) · [Whole instructions](FOLLOWUP.md) · [Matched supply](SUPPLY.md) · [Run the demo](demo.py)

**The program rewrote its own executable search procedure and improved against its starting point. Training with a fixed editor achieved essentially the same result.** The clearest intervention was changing the source of replacement instructions. Supplying fresh instructions beat recycling by 0.328 percentage points in the last experiment. The same supply also worked with a frozen targeting policy.

Each of the three experiments used 192 fresh randomized runs and eight generations. They revisit the same finite task universe. The first experiment motivated the next two. Compare methods within each experiment. Neither the repeated splits nor the follow-ups constitute external evaluation.

## Run a case with only Python

From this directory run the following using Python 3.12.

~~~sh
python3 -B demo.py
python3 -B demo.py --run 7 --width 4 --episode 1
python3 -B demo.py --run 0 --width 5 --rules 4 200 --seed 51237220920246674
~~~

The default is a selected illustration from run zero. It recovers the actual programs and the random tape for a held-out problem. All four solvers start with the same four random guesses. The initial algorithm missed within 256 evaluations. Its self-edited descendant found the five-bit recoding 0x10788428 at evaluation 51. The frozen-editor descendant succeeded at 191 and a hand-written crossover strategy at 228. Those times illustrate one selected case. The hand-written strategy had the highest mean solve rate in the direct test.

The final program in that run reduced the probability of uniform crossover from one quarter to one eighth. It disabled a random restart and added an occasional extra bit flip. [independent.py](independent.py) executes these instructions without a C++ compiler. An unsuccessful search is not a proof of impossibility.

## Tasks and verification

The [preceding study](../codes/README.md) supplied satisfiable problem statements. Given two binary cellular automata r and s, find an encoding f on k adjacent bits for which updating by r then encoding always agrees with encoding then updating by s. Demand both endpoints matter, f(0)=0, and every three-bit encoded neighborhood occurs. The solution space has 15 free bits at width four and 31 at width five. All local words of length k+2 are checked. They suffice on every finite ring by locality. The loss counts local disagreements and adds 2^k / 4 for each missing neighborhood or inessential endpoint. A score of zero is an exact solution. Historical novelty of these equations is not claimed.

The width-four statement bank contains 158 ordered rule pairs in 34 source families. It uses the complete qualifying catalogue. Width five contains 142 pairs in 29 families found by expanding qualifying four-bit operators with binary gates. The program never sees the known solutions, the rule number or even the numeric loss. It observes ranked candidates and progress signals. Families include reflected and color-conjugate rules. Each split uses disjoint source families for training (16), adaptation (8) and four-bit tests (10). Width-five testing includes every eligible family outside training and adaptation. Target rules can recur. Within each width, eight episodes per family sample statements with replacement and new search tapes.

Each episode begins from four new random guesses and four candidate slots. Keep up to four distinct best answers, preferring incumbents on ties. Four-bit tasks allow 96 evaluations and five-bit tasks allow 256. The primary score is an equal average of the two width-specific solve percentages. A secondary transfer test uses 16 fresh connected weighted graphs per run with 16 vertices, 36 edges and weights 1–7. One vertex fixes the cut symmetry. Success requires the exact maximum over 32,768 partitions. There are no graph tasks during solver development or adaptation.

## 5A · Executable self-editing

The [machine](machine.cpp) executes eight one-byte instructions on an accumulator initialized to the current best candidate. Each instruction specifies a guard, an operand and a transformation. Available guards include probabilities, stagnation and search phase. The operations include bit changes, crossover, logical combinations and splicing. The same interpreter acts on mathematical encodings, cuts and its own 64-bit programs. An external controller supplies the population, verification, retention, time budget and random tape. These components stay fixed.

The recursive method executes the current leading program to edit its population, including itself. The frozen control always uses generation zero as the editor of a population that continues learning. A third method flips a single random bit and a fourth generates a completely random program. All four start with the same program. Each generation evaluates four incumbents and twelve proposals. An edited candidate must earn its place on training problems. Duplicates count against the proposal budget. Identical results may share computations. Costs match by evaluation opportunities rather than wall time.

* **Solver objective.** Programs compete directly on 96 training episodes each generation. Discard previous answers, copy out the final winning code and measure it on new episodes.
* **Editor objective.** Programs compete by modifying three populations of four unfamiliar solvers per generation. Eight edits compete with the incumbents, with 48 training episodes per population. At deployment, give the editor eight new populations. Choose each successor on 64 calibration episodes drawn from the adaptation families. Copy out the successor code, erase state and test. The editor cannot submit itself as an extra candidate. Pupils are randomized programs with a mandatory flip and one to five other live instructions.

| Training method | Direct solver | Fresh solvers after editing |
|---|---:|---:|
| Starting program | 23.728% | 20.064% |
| Recursive editor | 24.653% | 20.084% |
| Frozen editor | 24.655% | 19.781% |
| One-bit mutation | 24.425% | 20.070% |
| Random whole programs | 22.357% | 19.394% |
| Hand-written crossover, no training | 27.867% | 19.910% |

For the solver objective the recursive advantage over the start was +0.925 pp (98.75% interval +0.087 to +1.748). Against frozen editing it was −0.002 pp (−0.935 to +0.918). In the editor objective, the improvement over the start was +0.021 pp (−0.283 to +0.327). Against the trained frozen control it was +0.304 pp (−0.00037 to +0.627). Neither objective passed both comparisons. On the graph transfer the direct recursive solver obtained 18.164% versus 18.978% initially. [Full results](results/report.json).

## 5B · Does an editor benefit from replacing whole instructions?

This was designed after 5A. An editor contains eight match–replacement pairs. For each pair take the best calibrated student, find the nearest instruction by bit difference, and replace that one byte. The eight candidates compete with the incumbent. The same mechanism acts on an editor's own bytes during training. See the [locked design](FOLLOWUP.md).

| How the editor was trained or applied | Mean score |
|---|---:|
| Unedited pupils | 18.909% |
| Initial rewrite rules | 20.222% |
| Recursively trained rules | 20.537% |
| Frozen training proposals | 20.562% |
| Random single-byte mutation and selection | 20.893% |
| Learned replacements at random positions | 20.088% |

The recursive version beat its starting point by 0.315 pp and beat random placement by 0.450 pp. It trailed random byte mutation with retention by 0.355 pp (98.75% interval −0.671 to −0.052). In a retrospective [swap](swap.py), preserving the learned replacement values and restoring the original match rules retained 20.508%. Preserving just the learned match rules gave 20.262%. Thus most improvement persisted with the original matching behavior. Rotating learned values among learned matches also produced 20.610%. The placement comparison alone cannot establish that the matching rules learned to specialize. [Full results](rewrite_run/summary.json).

## 5C · Does a shortage of fresh instructions explain the difference?

The original rewrite design allowed four fully random byte changes, while the mutation control received twelve. To test that difference, [the final protocol](SUPPLY.md) supplied the same fresh byte draws to all three placement policies. A fourth arm retained the old copying operation. All arms used common draws for initial programs, training, adaptation and evaluation within each run.

| Placement policy | Distinct new bytes per batch | Mean score |
|---|---:|---:|
| Learned placement with copies | 3.72 | 20.968% |
| Learned placement with fresh bytes | 10.87 | 21.295% |
| Frozen placement with fresh bytes | 10.87 | 21.350% |
| Random placement with fresh bytes | 10.89 | 21.093% |

Supplying fresh bytes to the learned targeting policy improved it by 0.328 pp (98.33% interval +0.045 to +0.619). Its advantage over frozen placement was −0.055 pp (−0.253 to +0.130) and over random placement +0.203 pp (−0.122 to +0.533). The gain is attributable to the change from copying to drawing replacements in this setup. Novelty counts are descriptive. [Full results](supply_run/summary.json).

## Reproduction and limitations

The main evaluator requires Linux, Python 3.12, NumPy 2.3.5 and a C++17 compiler named g++ supporting 128-bit integers. It builds the local evaluator in a temporary directory. No credentials, network, model endpoints or GPU are required. A smaller worker count lowers peak concurrency. Use the following commands from this directory.

~~~sh
export OPENBLAS_NUM_THREADS=1
python3 -B -m unittest -v test_machine
python3 -B audit.py
python3 -B check_rewrite.py
python3 -B check_supply.py
python3 -B study.py replay results --jobs 7
python3 -B rewrite.py replay rewrite_run --jobs 7
python3 -B swap.py --jobs 6
python3 -B supply.py replay supply_run --jobs 7
~~~

The test archives are gzip-compressed JSON with exact integers. Use a parser preserving integers longer than 53 bits. [audit.py](audit.py) uses a separate pure Python implementation to verify every outer solver/program proposal in 5A, every test-time edit, mathematical witnesses and the reported scores. The two instruction audits check the candidate bytes, selected program membership and witnesses. Complete replays regenerate the logged decisions, including trial hashes and statistics.

Each study fixed its implementation, then committed training before drawing a separate test seed. The design and training commits were 89a197b and d06a7dd (5A), 89cbbab and 6f2dc34 (5B), b6a8b8c and b3f24a3 (5C). The local history records sequence without third-party blinding. Paired percentile bootstrap intervals use 20,000 whole-run resamples. Each protocol splits a 5% error budget among its planned contrasts. No joint correction across follow-ups is claimed. The intervals describe randomization over this finite benchmark. Results do not demonstrate general mathematical ability, self-modification of the verifier, accelerating improvement or language model weight changes.
