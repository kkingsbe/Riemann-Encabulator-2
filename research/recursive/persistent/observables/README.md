# Closed Loop 7D · Discovering a mathematical representation

[Blocker register](../../BLOCKERS.md) · [Locked protocol](PROTOCOL.md) · [Proof and example](THEOREM.md) · [Assessment](results/assessment/summary.json) · [Audit](results/audit.json) · [Stress checks](results/stress.json)

**Blocker 1 passes its stated exit test in these bounded environments.** Starting from expanded equations alone, the engine invented coordinates, synthesized exact operations on them and saved the resulting systems as ordinary inputs to the next search. It proved degree-four invariants in 72 of 72 fresh cases. Three direct solvers together proved one within the same per-method limit. The most informative result came on 24 coupled problems. A single learned layer solved none. Continuing the same search on the first learned system solved all 24.

The result concerns language extension. The algorithm deciding how to invent coordinates remains human-written. We have no evidence yet of two successive improvements in that invention algorithm or of open-ended self-improvement.

## What the solver learned

The [trusted language](core.py) represents polynomials by integer coefficients and products of variable indices. An action is a tuple of polynomial updates or a vector field. The [search](discover.py) strips common monomial factors from homogeneous equation components, finds recurring patterns and tests them as new coordinates. When an action has an unexplained part, it proposes a new coordinate from that residual and tries again. It infers the new equations by solving for the action images as polynomials of the current coordinates. Exact verification precedes admission.

The [engine](engine.py) accepts a newly admitted system wherever it accepts an original system. The same operators for substitution, directional differentiation and exact coefficient elimination work at every level. New action formulas are executable data. Every admission records the earlier system's hash. Loading verifies all links, including full-rank witnesses for the coordinate changes. A fresh question receives the learned coordinates and **must derive its own operations**. The [independent checker](checker.py) uses packed exponent vectors instead of the proposer's tuple arithmetic. A final raw expansion must pass even if every intermediate law has already passed.

In the [worked case](THEOREM.md), two searches reduced 24 variables to 12 and then six. A third search proved a nonconstant invariant and published it as a one-coordinate system. A [follow-up](results/example/followup.json) reused that publication to derive two scaling laws and a growth rate on changed equations.

## Design and results

The earlier [7C feasibility screen](../insertion/README.md) found too little headroom in one more selection change. We moved from search-program fragments to the mathematical representation a solver works in. The [generator](tasks.py) constructs structured synthetic systems with hidden groups. It shuffles variable names on each run. The learner receives no domain labels, reference invariant, pairing or grouping. The calibration and question on a given run share the same ambient variables and latent grouping. The operators change. The source hashes and [criteria](results/lock.json) were frozen before fresh draws.

The [development stage](results/development/summary.json) passed with 18 verified results in 18 runs. The engine serialized and sealed [all 72 assessment libraries](results/assessment/libraries.jsonl.gz) before drawing the [assessment challenges](results/assessment/challenge.json). It paid for learning and reloading in every comparison. No earlier reserved templates or assessment cases were opened.

| Method at 1,300,000 work units per case | Matrix maps | Flows | Coupled | Total |
| --- | ---: | ---: | ---: | ---: |
| Direct solvers combined | 1 | 0 | 0 | 1 |
| Recurring seeds without adjoining residuals | 0 | 24 | 0 | 24 |
| One learned reduction | 24 | 24 | 0 | 48 |
| Same features, expand candidates in raw equations | 22 | 16 | 0 | 38 |
| Relearn from the question with no library | 0 | 0 | 0 | 0 |
| Keep one layer and attempt to relearn the next | — | — | 0 | 0 of 24 |
| **Full learned language** | **24** | **24** | **24** | **72** |

The direct comparator gives the union of plain coefficient elimination, ordering by expansion cost with linear degree separation, and elimination of coefficients forced to zero by singleton equations. All three had a full budget independently. The singleton method earned the single direct success. Giving the solver only the recurring seeds already sufficed on every flow. The second learned reduction mattered specifically on the coupled systems. Removing the library or retaining only its first layer allowed rediscovery from the new problem. Neither recovered a coupled solve. Restoration regenerated the complete example and the pilot replays every result.

| Full method | Matrix maps | Flows | Coupled |
| --- | ---: | ---: | ---: |
| Input dimensions | 18, 21, 24 | 12, 14, 16 | 24, 30 |
| Dimensions before solving | 6 | 2 | 12 or 15, then 6 |
| Mean work including unsuccessful proposals | 171,739 | 218,155 | 768,927 |
| Highest work | 234,985 | 346,757 | 1,001,658 |
| Cumulative process CPU seconds | 1.38 | 2.05 | 6.73 |

The work ledger counts sparse coefficient operations, selected structural costs, archive bytes, proofs, and direct expansion of the final answer. It is a deterministic proxy. It omits some Python bookkeeping and the varying cost of integer arithmetic. [Process CPU time](results/assessment/cpu_ns.json) is separate and hardware-dependent. For example, the coupled one-layer method used 5.63 seconds to exhaust all its budgets, less CPU than the full method spent proving all 24 results.

### What the controls rule out

* **A larger search budget.** In the [post-run check](stress.py) at double budget, direct search solved 8 of 72 and the expanded-feature control solved 52. One layer solved 3 of 24 coupled tasks. These counts depend on the implementation and budget.
* **Knowing the hidden structure.** A specialist given the true variable groups and the appropriate families of sums and dot products solved all 72 for about 22.41 million units in aggregate. Learning them took about 27.81 million including the subsequent solves. The advantage established here is over the tested searches without those answers supplied.
* **Changing the operators.** Swapping two output entries of one action preserved closure for 10 flows and for no matrix or coupled test. Failed transfer does not admit a law. Two further six-dimensional oscillator examples inferred new coordinates without separate calibration. Direct search found a simpler invariant more cheaply in both. The method is not a universal speedup.

### Human choices and remaining limits

Humans chose exact integer polynomials, map and flow semantics, repeated factor patterns as candidates, degree-ordered residuals, products, fraction-free elimination, and a degree-four target. Each learned level must strictly lower dimension. A search may propose up to 24 coordinates. The checker handles at most 96 variables, 32 operators, degree-12 input actions and degree-four features. It rejects unsafe packed exponents, large coefficients or a missing rank witness. The budget and synthetic families were chosen during development. These systems deliberately contain recoverable structure. Success establishes neither novel mathematics nor general performance on arbitrary equations. [Blocker 2](../../BLOCKERS.md) demands a different causal test.

## Run or inspect it

From the Encabulator checkout use Python 3.12. The implementation uses the standard library. Replay checks exact byte equality. The stress test repeats the larger-budget controls and may take longer. Set `--workers 1` on the study or stress command for a single worker.

```text
python -m unittest research.recursive.persistent.observables.test_observables
python -m research.recursive.persistent.observables.study replay
python -m research.recursive.persistent.observables.audit
python -m research.recursive.persistent.observables.reenter
python -m research.recursive.persistent.observables.stress
```

The [proof stream](results/assessment/proofs.jsonl.gz) and the [development stream](results/development/proofs.jsonl.gz) retain costs, cutoffs and every solution. The audit checked 750 method runs on 90 distinct questions, 232 successful certificates, 121 distinct raw witnesses and 2,148 coordinate laws on newly inferred systems. To draw an independent replica, use `study lock --out ../fresh` followed by `study pilot --out ../fresh` with the same module prefix. Use a new output directory.

### Learn, restart and solve in separate processes

```text
python -m research.recursive.persistent.observables.run example ../demo
python -m research.recursive.persistent.observables.run start ../journal ../demo/calibration.json
python -m research.recursive.persistent.observables.run resume ../journal --steps 2
python -m research.recursive.persistent.observables.run verify ../journal
python -m research.recursive.persistent.observables.run export ../journal ../learned.json
python -m research.recursive.persistent.observables.run solve ../learned.json ../demo/question.json ../answer.json
python -m research.recursive.persistent.observables.run check ../answer.json ../demo/question.json
```

The output format is documented by [calibration](results/example/calibration.json), [library](results/example/library.json), [question](results/example/question.json) and [proof](results/example/solution.json). Each polynomial is a sorted list of pairs. For example, `[[[], 2], [[0, 0, 1], -3]]` denotes $2-3x_0^2x_1$. A system has an `arity` and ordered `actions`. Each action contains the tag `map` or `flow` and one polynomial per variable. The journal stores discoveries and their work. The exported library contains everything needed to check and execute the mathematical operations.
