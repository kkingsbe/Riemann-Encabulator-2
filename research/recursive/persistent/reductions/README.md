# Closed Loop 4 · Discovering algebraic operations

**13 December 2026.** The persistent engine synthesized 16 symbolic operations over six generations. Fifteen fired on fresh problems. Each computes a new equation from other equations, and that equation can participate in the next discovery. Eight operations used two learned parents. An [independent check](THEOREM.md) identified all 16 as instances of signed maximal minors, a known algebraic construction. The engine rediscovered these formulas under a supplied polynomial template.

**Decision.** Keep the new capability in the experimental library. The full library reduced more variables than the first generation alone. Direct numerical cancellation reduced still more and cost less. The original eight-generation strategy journal stays intact. The controlled self-improvement study remains on hold.

[Protocol](PROTOCOL.md) · [Formulas](results/operations.json) · [Results](results/summary.json) · [Proof and worked example](THEOREM.md) · [Roadmap](../../ROADMAP.md)

## Run a discovered operation

From the Encabulator checkout, use the Python 3.12 standard library. The first command takes three rows from a fresh validation case, obtains weights −7, −1 and 3 from a learned formula, and proves the last unknown is zero. The second loads the whole library into the solver.

```sh
python -m research.recursive.persistent.reductions.run derive research/recursive/persistent/reductions/results/operations.json research/recursive/persistent/reductions/example.json
python -m research.recursive.persistent.reductions.run solve research/recursive/persistent/reductions/results/operations.json research/recursive/persistent/reductions/results/case.json
```

The [example](example.json) supplies an operation key and an integer matrix. Each row represents a linear expression equal to zero. Put the n−1 designated columns first. A guard mismatch or degenerate specialization returns `applicable=false`. The [solver example](results/case.json) uses a polynomial field and degree. Its [recorded solution](results/solution.json) includes the full trace of newly derived equations, added pivots and cost.

## Operate a journal

The workspace contains a separate, resumable run at `../Encabulator-Reductions` through generation eight, with 22 formulas and maximum dependency depth four. Only the first six generations count toward the public study. Use a new folder for other runs. These commands create and extend a new one.

```sh
python -m research.recursive.persistent.reductions.run start ../my-algebra --steps 3
python -m research.recursive.persistent.reductions.run resume ../my-algebra --steps 3
python -m research.recursive.persistent.reductions.run verify ../my-algebra
python -m research.recursive.persistent.reductions.run export ../my-algebra ../formulas.json
```

To reproduce the working continuation from the frozen study, replay it to a new folder, then advance two generations. To withhold a recorded admission, use `fork` with `--remove GENERATION KEY`. The engine rebuilds later searches and permits rediscovery.

```sh
python -m research.recursive.persistent.reductions.run fork research/recursive/persistent/reductions/results/journal ../continued
python -m research.recursive.persistent.reductions.run resume ../continued --steps 2
```

[ReductionEngine](engine.py) extends the [persistent engine](../engine.py) with a versioned operation journal. It uses the original atomic commits, history checks, step and run loop. The [policy](policy.json) came from generation eight of the original strategy run. It chooses the final elimination method. The two library types have different semantics. Operations take rows as inputs and give rows to the same matcher. Strategies choose a solver. The engine checks the version and proof records on load. Resume and export also regenerate the development evidence. Journals are append-only and bound to their code. Preserve the head hash separately to detect truncation or total replacement.

## How discovery works

1. [Extract](miner.py) repeated cancellation patterns from historical and new residual equations. Remove row and column names so the same block can match unrelated polynomials. Only prior admissions can supply new inputs for a generation.
2. [Synthesize](synthesis.py) symbolic coefficients for two to five rows by matching monomials and solving sign constraints. The learner emits data, with no generated Python to execute.
3. [Check](checker.py) the universal cancellation identity and each concrete use. Require repeated new effects on at least two supports and at least one short implication. Retain up to three formulas per generation. This admission rule favors useful mathematical implications and makes no speed guarantee.
4. [Apply](solver.py) the verified library. Keep the premises, add the short conclusions and resume elimination. Verify the reconstructed polynomial or certify bounded absence independently.

## Public results

All 215 earlier residual systems were development inputs. Each generation also received one new panel of 40 fields. The final library faced six other panels totaling 240 fields. Of these, 192 had unique nonconstant solutions up to scale and constants within the degree bound, and 48 had none. The initial zero and ratio rule left equations on 112 fields. The four reserved assessment templates stayed sealed.

| Generation | Candidate patterns and parent choices | Eligible | Admitted | Library size |
| --- | ---: | ---: | ---: | ---: |
| 1 | 1 | 1 | 1 | 1 |
| 2 | 12 | 11 | 3 | 4 |
| 3 | 77 | 45 | 3 | 7 |
| 4 | 100 | 42 | 3 | 10 |
| 5 | 134 | 40 | 3 | 13 |
| 6 | 173 | 52 | 3 | 16 |

The library contains one two-row, three three-row, eleven four-row and one five-row formula. The deepest formula combined two instances of a four-row operation. It never fired on validation. Of 1,414 inferred equations, 737 came from two rows, 411 from three rows and 266 from four rows. The solver inserted 654 short equations. These enabled 786 additional eliminations, including consequences of earlier deductions.

| Solver | Cases reduced further | Extra variables eliminated | Residuals fully resolved | Total work |
| --- | ---: | ---: | ---: | ---: |
| Initial closure and existing policy | 0 | 0 | 0 | 4,995,358 |
| First generation | 57 | 177 | 1 | 5,317,562 |
| All six generations | 95 | 786 | 25 | 5,585,076 |
| Direct numerical cancellation | 96 | 830 | 27 | 5,494,356 |
| Withdraw first admission of generation 1 | 95 | 786 | 25 | 5,519,072 |
| Withdraw first admission of generation 2 | 95 | 786 | 25 | 5,532,377 |

All six arms solved 144 positives within 20N² and agreed on every classification when allowed to finish. The full library eliminated more variables on 49 cases than the first generation alone and fewer on zero. It surpassed direct cancellation on zero and lost on nine. It used 11.81% more execution work than skipping the new equations and 1.65% more than direct cancellation. Discovery added 14,541,797 logical units to the learned arm. These counts omit some overhead as detailed in the protocol. [Clocks](results/clock.json) measure the combined experiment.

Both withheld operations reappeared one generation later. The next proposal counts fell from 12 to 1 and from 77 to 43 respectively, but both rebuilt libraries recovered the same final number of reductions. Restoring the original configuration reproduced the journal hash. The evidence establishes that earlier formulas changed the search, without establishing a durable advantage.

## Reproduce and audit

```sh
python -m unittest research.recursive.persistent.reductions.test_reductions
python -m research.recursive.persistent.reductions.study replay
python -m research.recursive.persistent.reductions.audit
```

The [design](results/lock.json) preceded the [seed](results/seed.json). Replay checks the [public opportunity](results/preflight.json), [histories](results/histories.json.gz), [journal](results/journal/00000006.json), [evidence](results/proofs.json.gz), interventions and restoration. The [post-run audit](audit.py) checked [1,440 solver decisions](results/audit.json) and reconstructed the learned operations independently via determinants. A separate public draw uses the study module with `lock --out fresh`, then `pilot --out fresh`. The default audit command checks the archived study.
