# Closed Loop 7D · Can a solver invent the coordinates it needs?

[Blocker 1](../../BLOCKERS.md) calls for a trusted core, proposed representations, inferred operations and repeated reuse beyond a single family of transformations. We will test whether new definitions let a subsequent search prove more mathematics within a fixed budget. This is a bounded claim about the working language. General research autonomy and sustained self-improvement have separate exit tests.

## Question

Find a nonconstant integer polynomial of total degree at most four in the original variables. It must be fixed by every supplied polynomial map and have zero directional derivative along every supplied polynomial vector field. No candidate invariant, hidden coordinates or grouping is passed to search. All coefficients, including the proof, must be exact.

The engine first receives expanded calibration equations. It can propose observables by stripping common monomial factors from homogeneous parts, try repeated patterns as seeds, and adjoin missing components from the action on earlier coordinates. Exact linear elimination over products of observables infers operator formulas. Each verified reduction is itself a system of the original type. Apply the same search again until no further reduction is found. The last scalar invariant can itself be published as a checked reduction. Operators and the compiler are frozen before draws.

## Three workloads

* **Matrices.** Learn from column mixing and a nonlinear kick. On new pairs of maps combine signed row permutations with two shears on hidden mixtures of the three columns and scaling of the remaining direction.
* **Flows.** Learn from a pair of interacting populations across cells. On fresh vector fields vary conservative transport and nonlinear coupling coefficients.
* **Tandem.** Two exchanging layers interact through their combined state. A single task contains maps and a flow. Require repeated reductions and test removal of each learned level.

These are intentionally structured synthetic problems. The generator supplies latent structure and actions, including nonlinear terms in calibration from which it may be possible to infer good coordinates. The evaluation changes the actions and keeps the same underlying variables within a run. Trial sizes and the budget were selected using software examples. No claim about arbitrary systems or novelty to mathematics follows.

## Freeze, cost and controls

Lock the source hashes, protocol and seeds procedure. Use six development runs per workload. Matrix and flow sizes alternate between five and six, with four rows for tandem. If development passes, evaluate 24 fresh runs per workload with six, seven and eight rows or cells for matrices and flows, four and five rows for tandem. Randomize variable order afresh. Seal all full calibration libraries in each stage before drawing challenge randomness. Require byte identity between sealed and rebuilt definitions. Test every draw including losses. Do not inspect the earlier reserved bank.

The primary budget is 1,300,000 logical units per method per task. Pay for learning on every case, including failed proposals, serialization, reloading, checks, new action synthesis, search, publication, lifts and exact verification in the original variables. The sparse arithmetic ledger counts coefficient products, term visits, elimination, selected structural work and bytes. It approximates compute. It does not capture every Python operation, coefficient bit cost or machine effect. Save CPU time separately. A cutoff or unverified answer earns zero. The same independent expansion check is mandatory for every success.

* **raw**, **ordered**, **peel** search directly in the input variables by coefficient elimination, low expansion cost ordering with linear degree separation, and sparse singleton elimination. Count the union of their successes as a conservative reference, even though that gives three budgets.
* **seeds** tries all recurring seed expressions together without adjoining missing observations. **one** stops after the first learned reduction. **flat** receives the same learned features as full but expands every candidate in the original variables before solving. It never infers the new actions.
* **cold** withholds all prior discoveries, allowing fresh representation search on the challenge. On tandem, **recover** retains only the first learned level, transfers it and allows re-learning from the new equations. **full** uses every checked level after a fresh reload. Restore the complete library and repeat the search in a separate replay.

## Decision

Require all of the following on development before assessment, and again on assessment.

1. On each workload, full must solve at least 75% with a verified learned reduction, and cover at least 20 percentage points more than the union of the direct solvers. Every claimed success needs an independently valid raw invariant.
2. On tandem, at least 75% of cases must exhibit two or more successive learned reductions before solving. Full must beat the union of one, cold, recover and flat by at least 20 percentage points on that workload.
3. The learned systems must be executable by the same interpreter after a restart. Reconstruct a nested example, remove each layer, restore and replay. Verify the exact formulas and the final publication. The independent checker must reject corrupted actions, derivatives, lifts and trivial solutions.

Record the coverage and work for every control. A simpler method matching one family remains a meaningful outcome. A pass establishes a useful language extension on these tests only. The experiment does not require a win over every conceivable specialist algorithm, a second causal improvement of the discovery rule, or indefinite growth.
