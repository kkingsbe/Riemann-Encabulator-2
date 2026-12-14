# Closed loop 1 · Polynomial first-integral feasibility

**Stop before training the three-round loop.** The domain supplied 170 solvable problems out of 200. A fixed rule solved all 170 within budget. Across 446 possible chains of reusable methods, none cleared even the first required improvement. A [separate proof](THEOREM.md) shows that making these programs arbitrarily long cannot fix either link on the public pilot.

[Protocol](PROTOCOL.md) · [Design lock](results/lock.json) · [Pilot results](results/summary.json) · [Independent checks](results/audit.json) · [Unrestricted depth](results/bound.json) · [Roadmap](../ROADMAP.md)

## What the experiment tested

The [earlier draft](../loop/PROTOCOL.md) proposed admitting discoveries as operations in a common language. The [first feasibility review](../loop_review/README.md) found too few eligible families for the all-four-bit cellular automaton split. This pilot moves to polynomial differential equations in three variables.

An integral is a polynomial that stays constant along every trajectory of a field. Solve for its coefficients exactly by requiring its derivative along the field to vanish. Where a linear integral is supplied, exclude constants and all combinations of its powers within the degree cap. These exclusions apply to 50 fields.

The [registry](language.py) has six primitive rules for selecting polynomial terms. For example, `axis` allows a single variable per monomial and `face` allows at most two. Each union or intersection returns another callable selector with its operands and proof of construction. A saved operation can be called again without changing the interpreter. The selected terms define an exact restricted solve. A miss triggers a complete solve. Every answer receives a separate coefficient check.

The method language and field generator were researcher-designed. We enumerated possible successors before fitting. We did not run a trained three-round lineage, estimate a causal removal effect or generate the four reserved assessment templates' coefficients. Registry removal and restoration were checked in unit tests only.

## Public bank

The [generator](fields.py) supplied five groups of 40 fields. Each group has four distinct support templates. It generated eight systems per template with a planted integral and two perturbations with unknown outcomes. The templates share a generator. They provide limited evidence about other mathematical domains.

* All 160 constructed cases passed. Ten of 40 perturbed cases also had a solution. The [independent checker](audit.py) found no renamed or diagonally rescaled copies and certified the 30 remaining absences within the degree caps.
* One generator component implied an extra conserved quadratic for 50 fields. This includes all ten solvable perturbations. Removing that component's entire cohort left both links below threshold.
* The strongest fixed rule tried `face` first. It solved 162 fields directly. Full fallback supplied the other eight. The three unrestricted linear baselines alone had room to improve. The fixed term selector already saturated the solve count.

## Work and opportunity

The main budget is twice the square of the free coefficient count N per field. The work model counts coefficient visits and charges expansion of every saved operation. Costs include unsuccessful fields. The totals below use one sweep of the full public bank. Timing is a separate diagnostic.

| Control | Work | Solves at N² | Solves at 2N² | Solves at 4N² |
| --- | ---: | ---: | ---: | ---: |
| Dense elimination | 26,389,050 | 0 | 0 | 0 |
| Sparse elimination | 5,394,339 | 40 | 58 | 82 |
| Remove forced zeros, then sparse | 2,277,364 | 68 | 130 | 146 |
| Try terms with at most two variables first | 1,053,072 | 108 | 170 | 170 |

Unlimited work gives identical solvability for the full methods. The dense control exceeds even the largest displayed execution budget. Unit-cost integer operations are an approximation. No speedup in elapsed time is claimed.

Search depth is the number of primitive occurrences allowed at a stage. For a link to qualify, a new operation must save at least 5% of the stronger fixed or conventional greedy cost with no fewer budgeted solves on both its development and calibration groups. The greedy optimizer stopped at `face` in every group. All baselines received free selection on each panel, a demanding comparison for an internal feasibility test.

| Group | Fields solved by fixed rule | Fixed work | Best allowed work | Best saving | Qualifying behaviors |
| --- | ---: | ---: | ---: | ---: | ---: |
| Development 1 | 34 / 40 | 70,033 | 68,736 | 1.85% | 0 |
| Development 2 | 34 / 40 | 179,085 | 179,085 | 0.00% | 0 |
| Calibration 2 | 34 / 40 | 168,863 | 152,536 | 9.67% | 4 |
| Development 3 | 34 / 40 | 238,697 | 229,798 | 3.73% | 0 |
| Calibration 3 | 34 / 40 | 396,394 | 354,606 | 10.54% | 3 |

The lowest-work first-stage rule loses eight budgeted solves. The other four minima retain all available solves. The counts here distinguish behaviors across the three degrees. The later proof collapses equivalent sets within each degree. The apparently promising calibration improvements are hindsight minima. Neither can form a qualifying link because the corresponding development stage already fails.

## Can reuse pay?

The [calculation](gate.py) covered 5,586 expressions with up to four primitive occurrences, representing 380 distinct behaviors. It found 146 possible extensions from A to a genuinely new B and 446 chains from A through B to a genuinely new C. No behavior qualified across both groups at either link. Even a perfect proposer therefore has zero chance of finding a qualifying successor under these conditions.

The smallest modeled synthesis bill was 3,539,733 units, well below 39,639,400 for 100 fixed sweeps of the final calibration bank. Free execution would leave room. Actual execution changes the decision. Even the cheapest chain at 100 sweeps costs 4,476,868 for development, 556 for loading and 367,771 per sweep. That totals 41,254,524, **4.07% above fixed**. Its first whole sweep at break-even is 157. No chain meets the required twofold payback margin. These calculations give every possible lineage hindsight and share equal probes during development.

## Verification and replay

The [pilot evidence](results/pilot.json.gz) stores the fields, planted examples, witnesses, failed trials and cost components. A second implementation checked 600 full and 35,880 restricted decisions. It used direct polynomial identities for successes and modular rank for rejections. Extending the search to unlimited depth brought the total audited decisions to 84,200. [Replay](run.py) reproduced the evidence and decisions. The [clock record](results/clock.json) covers the local public pilot. The 233 local tests include 23 new tests, 17 earlier gate tests and 193 prior regression tests. Remote Linux CI remains untested.

Run from the fork root. The polynomial pilot uses Python 3.12 and the standard library.

```sh
python -B -m unittest research.recursive.integrals.test_integrals
python -B -m research.recursive.integrals.run replay
python -B -m research.recursive.integrals.audit
python -B -m research.recursive.integrals.bound
```

To repeat on fresh public coefficients, choose a new empty directory. The assessment bank remains unopened.

```sh
python -B -m research.recursive.integrals.run lock --out fresh-dir
python -B -m research.recursive.integrals.run pilot --out fresh-dir
python -B -m research.recursive.integrals.audit --out fresh-dir
python -B -m research.recursive.integrals.bound --out fresh-dir
```

## Next decision

Keep Study 9 on hold. Test a constructor that reads the field's coefficient equations. A two-term equation can prove a ratio between two unknowns, and a cycle of inconsistent ratios can force them all to zero. Give conventional sparse elimination and a fixed implementation of that same deduction the same evidence. Check the available savings and the cost of finding a successor on a new public bank before training. Preserve the final template reserve.
