# Closed Loop 2 · Reusable algebraic deductions

**Decision on 13 December 2026 — stop before fitting.** The search could compose verified reductions into new callable methods. Of 1,708 candidate three-stage chains, zero delivered both required improvements, and zero repaid discovery within 50 sweeps. The pilot used public examples only. No methods were promoted to a learned library, no causal withdrawal experiment ran and the four [assessment templates](../integrals/fields.py) remain ungenerated.

[Protocol](PROTOCOL.md) · [Decision and scores](results/summary.json) · [Mathematical analysis](THEOREM.md) · [Roadmap](../ROADMAP.md)

## What changed

[Loop 1](../integrals/README.md) selected sets of polynomial terms. Here the solver reads the equations that their unknown coefficients must satisfy. For a vector field f it seeks a nonconstant polynomial H with f · grad(H) = 0 up to a fixed degree. Each of six operations takes a system of equations and returns another with a record of its deductions. Each candidate can be called as the parent of the next one. The verifier reconstructs and checks answers in the original variables.

The [generator](bank.py) used 20 new supports in five groups of 40 fields. All 160 positives have a unique solution up to scaling and adding a constant within the degree limit. Each requires a term involving all three variables. The 40 perturbed fields have no nonconstant solution within that limit. An explicit witness and a modular rank bound certify the classification. No draws needed replacement. The previous shortcut of searching just the coordinate faces solved **zero** fields before fallback.

## What the search found

The [enumerator](language.py) produced 6 primitives and 90, 1,350 and 20,250 methods of lengths two, three and four. Each stage could use one more primitive call than the previous one. The comparison below gives each panel its cheapest eligible-length program, even if that program could never form part of a successful chain. Positive savings mean less work. Each work total includes all 40 cases, including the eight negatives.

| Group | Degree | Best control | Control work | Best program | Program work | Saving | Solves by each / 32 |
| --- | ---: | --- | ---: | --- | ---: | ---: | ---: |
| Development 1 | 4 | peel | 123,895 | `Z*S` | 123,827 | 0.05% | 8 |
| Development 2 | 5 | S | 214,794 | `Z*D*S` | 197,479 | 8.06% | 24 |
| Calibration 2 | 5 | peel | 198,510 | `Z<D*S` | 199,275 | −0.39% | 24 |
| Development 3 | 6 | S | 319,044 | `Z*D*S` | 310,697 | 2.62% | 32 |
| Calibration 3 | 6 | S | 305,345 | `Z<D*S` | 298,459 | 2.26% | 32 |

`Z` removes forced zeros. `D` cancels rows with the same support. `S` combines forced zeros and ratios. `*` runs the next operation if any unknown remains. `<` additionally requires at most half of the original unknowns to remain. The older `peel` removes forced zeros before sparse elimination. The benchmark takes the better of fixed and greedy on each group. The main allowance is 2N² coefficient visits per system, with N equal to 34, 55 or 83. The [scores](results/summary.json) include N² and 4N² as well.

Six methods cleared 5% on development 2. Its best method cost 203,693 on calibration 2, **2.61% more** than the control. No method cleared 5% on either third panel. The fixed ratio rule S solved all 32 available positives within budget on each third panel. Across the five panels S solved 120 within budget, peeling solved 112, the old face-first strategy with fallback solved 56 and direct sparse elimination solved eight. With the budget removed each solved all 160 positives.

An extension had to produce a trace unavailable to shorter programs. This left 36 possible first methods, 267 two-stage paths and 1,708 three-stage paths with literal parent links. Multiple paths can behave alike. There were 23, 154 and 754 distinct new behaviors at the three stages. No behavior passed both panels at either later stage, so the maximum gain over 15 random proposals was zero for both links.

## Why the pilot stopped

The cheapest complete chain over 100 final calibration sweeps was `Z>S` → `Z>S*D` → `Z>S*D*T`. Training would cost 4,919,367 units, loading 552 and each sweep 300,539. That totals **34,973,819**, or **14.54% more** than the fixed rule's 30,534,500. It would first break even at sweep 1,024 if the workload stayed identical. These are hypothetical costs under the locked search, separate from the wall time of the public enumeration.

Two [post-pilot checks](THEOREM.md) explain the result. The simple zero and ratio rules fully resolved all 200 systems. Changing their order cannot change the resulting subspace. On calibration 3, free per-field choice with unlimited depth could save at most 2,186,900 over 100 sweeps. The first search alone requires 4,300,369. Both the problem family and discovery cost need attention before a new three-round attempt.

## Evidence and replay

The [design lock](results/lock.json) preceded the [public seed](results/seed.json). The [archive](results/pilot.json.gz) contains the cases, witnesses, costs and derivation tapes. [Pilot timing](results/clock.json) covers screening, measurement and scoring on Windows with Python 3.12.14. Logical work omits bit complexity and Python overhead. Do not read these savings as elapsed-time measurements.

The [independent audit](audit.py) checked 23,763 decisions across 22,963 recorded states and 800 controls. It rebuilt the equations, checked the rank and polynomial identities and replayed 374,412 row operations across the recorded reductions and complete-elimination controls. The [audit record](results/audit.json) binds the counts to the summary. Exact replay also checks program pricing and the gates. The [depth calculation](bound.py) uses the same priced interpreter, plus a separate simultaneous implementation of the short deductions. Its [record](results/bound.json) includes each final minimum.

Run from the fork root with Python 3.12 and the standard library. Preserve the original file bytes when checking out the design lock.

```sh
python -m unittest -v research.recursive.deductions.test_deductions
python -m research.recursive.deductions.run replay
python -m research.recursive.deductions.audit
python -m research.recursive.deductions.bound
```

For a separate public draw, use a new directory. The last command tests an observation specific to this bank and will stop if a short-rule residual remains.

```sh
python -m research.recursive.deductions.run lock --out new-public
python -m research.recursive.deductions.run pilot --out new-public
python -m research.recursive.deductions.audit --out new-public
python -m research.recursive.deductions.bound --out new-public
```

The tests include removing and restoring each parent of an example chain and executing the reloaded method. This verifies the mechanism. Evidence of recursive improvement would require rerunning discovery after each removal, restoring the advantage and demonstrating transfer to unseen systems.
