# Study 7. Does adaptive editing help more as the search space grows?

Fixed design, 13 December 2026. This is an internal prospective experiment on a known finite universe. The original fork revision is 2198ced. The prespecified outcome is bounded mathematical search. A positive finding would still leave the mechanism of recursive improvement open.

## Design decisions from development

The exploratory Study 6C crossover in the roadmap used archived solvers. Study 7 fits fresh solvers and includes width six. We first screened a handful of fixed programs for a floor effect. We then ran 32 development splits (pilot.py and pilot.json) to measure the pooled solve rates of the two primary editors and the variability of paired differences. We exclude these splits and seeds from inference. At 96 attempts the pooled six-bit success rate was 0.28%, versus 7.26% at 256 and 21.96% at 512. Keep 96 and 256 and include 512 for every width.

Set the smallest practically interesting improvement at 0.25 percentage points, equivalent to 2.5 additional successes per 1,000 equally weighted searches. The largest pilot standard deviation of the six-minus-four contrast was 2.224 points. For planning, 1,024 independent runs give about 0.070 points standard error. At a two-sided 5% error allowance divided six ways, the normal approximation gives roughly 80% power per comparison at 0.25 points. Joint power can be lower. Stop at exactly 1,024 runs. No sample extension, pooling with older data or interim outcome review.

## Bank and splits

Keep the Study 4 validity rules, including a zero entry at the all-zero input, essential endpoints, all eight neighborhoods reached, nontrivial rules and distinct source and target symmetry orbits. Use the complete qualifying four-bit catalogue. Substitute a two-input gate, or a three-input formula from either bracketing of the same five gates, in one slot of a qualifying four-bit coordinate that uses all four inputs. Keep width-five and width-six statements with a verified witness. This construction establishes satisfiability and need not exhaust either width. No witness passes to the editor.

The banks contain 158, 142 and 161 ordered pairs. Their intersection contains 86 pairs in 19 source orbits. Per run, sample six common orbits uniformly without replacement for testing. Shuffle the 28 remaining four-bit orbits into 16 training, eight calibration and four unused for the primary test. Separate source orbits within each run, allowing repeated targets. Repeated random splits measure variation on these banks.

## Training and deployment

Use Study 6C's fixed feature map, within-group centered ridge fit, selection and retention rules. Train only on four-bit tasks at 96 attempts. Each of eight generations uses 12 fresh pools of four random solvers, two episodes per training family, and a slate of 64 distinct one-byte changes to the best parent. Every policy scores eight changes per pool, totaling 768 per run. Rank parents and edits by misses then total residual. Prefer incumbents on ties. The first generation takes eight common random changes. Thereafter keep two random anchors.

- **Focused** chooses six diverse edits among the 31 highest predicted remaining offers.
- **Coverage** chooses six diverse edits from all 62 remaining offers, ignoring past rewards for acquisition.
- **Frozen** uses generation-one predictions for the 31-edit shortlist and updates coverage.
- **Passive** takes the next six random edits.

Diversity uses the centered information gain from Study 6B. Every policy continues fitting the deployed predictor from all its own outcomes. Freeze all histories and final coefficients before generating an independent evaluation seed.

At assessment, use 12 new random solver pools and 12 pools of four hand-tuned crossover programs. The latter pair a mandatory flip with a second flip of probability 0, 1/8, 1/4 or 1/2. The best parent is selected on 64 calibration episodes. Share calibration tapes and edit draws across conditions. Each frozen editor tests its eight highest predictions and retains the parent or its best improving edit. Include the unedited parent and the hand-written Study 5 crossover solver as separate references.

## Outcomes and decisions

Start all selected solvers from scratch. Uniformly sample eight ordered pairs with replacement in each held-out orbit, with fresh random tapes. Use exactly the same pairs and seeds in every width, budget, starting population and policy. Rerun from the beginning for each horizon because some instructions depend on the horizon. No early stopping. Count exact successes, verify all test witnesses independently, and archive every location, first hit, code and full block hash. Repeated computations for identical solver and episode combinations may be shared. Match mathematical evaluations. Record elapsed and CPU time separately.

Average over 48 episodes and 12 pupils in each starting population, then equally over both populations and over whole runs. Let D(w,b) be focused minus coverage in percentage points at width w and budget b. For each of 96, 256 and 512 attempts, test both D(6,b) and D(6,b) minus D(4,b). Compute two-sided 99.1667% percentile intervals with 20,000 paired bootstrap samples of whole runs, using the same draws for all six contrasts (NumPy seed 7001).

Call scaling at a budget only if both lower endpoints exceed zero. Call it practically useful only if both estimates also reach 0.25 points. Require all three budgets to pass for a general scaling claim across the tested budgets. Report five-bit results, population strata, all remaining controls and failures descriptively.

Separately test pairs outside the intersection at 256 attempts, taking two draws per eligible source orbit outside training and calibration for each width. Skip empty secondary cells and report their denominators. For transfer generate 16 new weighted 16-vertex graph cuts per run by the Study 5 generator and score exact optima at 96 attempts. Graphs never enter training or calibration. All secondary analyses are descriptive.

## Provenance

The local source lock precedes the training seed. The archived training digest precedes the test seed. This sequencing provides reproducibility without external blinding. Keep protocol, bank, sources and seeds fixed on replay. The native evaluator reuses the original four- and five-bit machine and extends the loss to all 256 local inputs and 63 free truth-table bits. The independent scalar implementation checks the interpretation. Use Python 3.12 and NumPy 2.3.5 with one BLAS thread per worker.
