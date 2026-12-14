# Three rounds of discovery · protocol review and proposed next experiment

**Draft, 13 December 2026.** Prioritize a closed loop over 8I, 8J and 8K. Keep the [existing draft](../loop/PROTOCOL.md) as the starting point. Its [pilot](../loop/results/pilot.json) justifies stopping the proposed fixed-order experiment. The next expenditure should be a feasibility check for polynomial first integrals, the second domain in the [roadmap](../ROADMAP.md). This note leaves the draft, previous studies and formal roadmap unchanged.

## What 8H-C establishes

The [completed proof](../operations/THEOREM.md) confirms both 36 → 200 and 72 → 200. No fully admitted tree can reach them from the same 7,025 leaves. Direct four-map construction also reaches them. The 398 distinct outputs and the minimum library of 30 concern those two selected relations. They demonstrate reuse of mathematical results. They do not establish that the solver has learned how to discover better methods.

The distinction matters because the [compiler](../operations/compiler.py) hands a sequence of checks to an [interpreter](../operations/engine.py). Turning it into a token can shorten later descriptions. Under the current cost model, expansion still yields a fixed sequence of primitive checks. No amount of repeated admission can beat the optimal unrestricted sequence on a given panel. A shorter description may help *find* that sequence under a budget. The relevant comparison is a conventional optimizer with the same budget and access to equally long expanded programs.

## Independent feasibility checks

The [review calculation](check.py) uses the existing pilot rows. It recomputes greedy insertion, prices the fixed order and minimizes work by dynamic programming over subsets of tested conditions. A subset determines the surviving paths and the tables already built on them. At each subset, either finish or pay for one more test and continue on survivors. A test rejecting no survivor can be skipped because a table it builds can be built later at the same cost on no more paths. This reproduces the earlier branch-and-bound result without using that implementation.

| Four-bit leaves | Fixed nested | Greedy | Best possible static order | Largest saving over greedy |
| ---: | ---: | ---: | ---: | ---: |
| 3 | 33,080,832 | 32,901,888 | 32,901,888 | 0.00% |
| 4 | 53,145,600 | 52,219,904 | 51,408,896 | 1.55% |
| 5 | 109,171,200 | 103,879,424 | 103,594,752 | 0.27% |

**There are too few eligible sources for the proposed split.** Across the full bank, follow literal rule edges of width four and retain endpoints in different symmetry families. Four-leaf chains can start in 12 families, five-leaf chains in 12, and 10 occur in both sets. The union has only 14. Development and calibration for rounds two and three require four mutually disjoint groups of at least four qualifying sources each. That needs 16 before reserving even one final assessment family. This bound uses no solution labels. It applies to the all-four-bit shapes. Other widths can change it.

**The evidence cost alone exceeds the deployment budget.** Measuring the three pilot panels costs 34,988,954,360 row units. Running the fixed method 100 times on the five-leaf pilot costs 10,917,120,000. Even zero execution cost would require 321 whole sweeps to recover that evidence bill. At the best attainable static order the first whole sweep to break even is 6,275. These are pilot-scale estimates. Recompute them for the actual sampling fraction and deployment volume before locking any future run.

The broader conclusion is limited. A different constructor, mixed widths or cheaper evidence could change feasibility. The pilot used already-seen families and one panel doubled as calibration. The exact order bound concerns execution work on those rows. It does not bound the likelihood of discovering a useful program under every search budget.

## Proposed protocol for a three-round test

### 1. Freeze one language and one admission rule

A primitive and an admitted operation have the same interface. Given a mathematical goal and typed premises, each emits candidate constructions with proof obligations and a derivation. A program can invoke earlier programs by content hash. Each record stores its input types, applicability conditions, body, direct parents, proof, checker version and expanded cost. Admit only acyclic programs whose derivations the independent checker can replay. Keep provisional results outside the verified registry.

The same enumeration procedure must use those operations **while proposing or testing successor methods**. Record how they changed the proposals, checks or costs. Loading a table of old answers cannot qualify as an improvement in discovery. A program that expands to a familiar sequence can earn credit only through a measured discovery advantage over the matched flat search. Supplying a new interpreter between rounds voids the chain.

### 2. Pilot the second domain before committing to a run

Use small polynomial vector fields f with rational coefficients. Seek nonconstant polynomials I of bounded degree satisfying the exact identity ∇I · f = 0. Verify by comparing every coefficient to zero. Use a direct baseline that assigns unknown coefficients to every allowed monomial and solves the resulting linear equations. Include a sparse version and a conventional search over candidate term sets.

Allow programs to generate term sets, combine certified identities and reduce coefficient constraints. For example, multiplying two polynomials with opposite proportional derivatives yields a conserved product by the product rule. Label any supplied rule as a starting primitive. Reusing the same integral, adding a constant or taking powers of a known integral earns no discovery credit. For a finite novelty test, freeze a degree limit and exclude candidates in the rational span of the enumerated products of existing integrals up to that limit, including 1. Report the scope of that exclusion.

Keep systems from the same generating template, including renamed and rescaled copies, in the same split. Test on genuinely different templates. Start with a small public feasibility bank and keep final families sealed. If the direct linear solver already saturates the chosen budget, stop before fitting.

### 3. Require all gates before fitting

1. **Reach** — Check the joint assignment of disjoint families to all groups. Count independent solvable systems per family. Report tasks and families separately from expression counts and repeated orders.
2. **Opportunity** — On separate development and calibration pilots for both links, compare the strongest actual control with the best attainable method under the same primitives, budgets and deployment rules. Start with the draft's proposed 5% execution margin. Measure room for improvement in successor discovery as well. A perfect per-instance chooser is an optimistic bound. An unattainable bound can rule out a run, but cannot authorize one. An unfinished exact search needs a feasible witness clearing the margin or an inconclusive verdict.
3. **Payback** — Check the zero-execution bound first. Then price evidence, rejected proposals, compilation, proof verification, storage, loading and expanded execution. Compare total costs at a deployment horizon chosen before fitting. Use the draft's 100-sweep cap provisionally. Use the same units for each control and charge shared costs consistently.

### 4. Run all rounds from the same frozen code

| Round | Search inputs | Output and intervention |
| --- | --- | --- |
| 1 | Starting primitives and development group 1 | Choose and verify A. Freeze the checkpoint before first reuse. |
| 2 | Starting primitives plus A and development group 2 | Search for B. Repeat from the checkpoint without A and refill the search budget. Restore A and reproduce the original trace. |
| 3 | Starting primitives plus A and B and development group 3 | Search for C. Remove B while keeping A. Separately propagate the no-A branch through both later rounds. Restore and replay. |
| Transfer | New process with C and only its checked dependencies | Clear answer caches and test on sealed families. No further selection or tuning. |

A removal deletes the selected registration and its dependents from the checkpoint. Rerun downstream search, permitting independent rediscovery at full cost. Give each branch the same compute allowance and paired random streams. Include retained-results search with no callable macros, a size-matched random certified library, greedy or another conventional optimizer, and an inlined control with the same expanded program capacity. Log a trace showing actual parent use. Mere presence of a parent identifier is insufficient.

### 5. Decide what was learned

Select winners using development data only. On separate calibration groups, define a useful successor as verified, transferable, at least 5% cheaper than the strongest fixed method with no decrease in budgeted solves. The primary link statistic is the paired change in the probability of discovering such a successor. Include every run, even when no program is admitted. Report both links on the **same lineages** and the fraction completing the entire chain.

Before locking, specify the compute cap, number of paired runs, meaningful discovery-rate margin, exact list of statistical contrasts and simultaneous confidence procedure. Estimate power on the public pilot. Resample whole paired lineages. Require both links to beat matched controls, both removal effects to support causation, exact restoration and a final net gain in a fresh solver after all costs. Report the first failed link otherwise. A successful three-round run would establish bounded recursion within the tested domain.

## Reproduce this review

Run from the fork root. The commands read the pilot in place and do not draw assessment seeds or overwrite evidence.

```sh
python -B -m unittest research.recursive.loop.test_gate
python -B -m research.recursive.loop_review.check
```

The check reuses archived labels and certified word masks. It independently recomputes the static optimum, work charges and eligible source sets. It does not independently reverify the pilot's individual truth tables. No three-round search or polynomial experiment has been run as part of this review.
