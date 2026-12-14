# Closed Loop 5 · Learning when to reuse an elimination plan

**14 December 2026.** The solver now extracts an ordered list of pivots from a solved system. On a new field it can verify the plan, repair a failed step and save the modified plan in the same format. A saved repair supplied the input to another repair. A fourth field then used the result unchanged. The [proof and worked example](THEOREM.md) explain why this works even on fields without an integral.

**Decision.** Keep this solver available as an experiment. Reusing plans saved 27.82% of execution work against solving from scratch on the primary stream. The adaptive rule saved just 1.29% against the best fixed rule and lost in grouped order. Using repairs immediately without storing them was cheaper overall. Direct elimination with the same scheduler exactly reproduced every result and execution bill. There is no demonstrated gain attributable to discovering the symbolic formula. Study 9 remains on hold.

[Protocol](PROTOCOL.md) · [Results](results/summary.json) · [Plan library](results/catalog.json) · [Interventions](results/cascade.json) · [Roadmap](../../ROADMAP.md)

## Use a saved plan

Run from the Encabulator checkout with Python 3.12 and its standard library. This example uses the catalog exported after 120 fields, with an empty compilation cache, on a later positive field. It produces a [17-term integral](results/solution.json) after 33 verified pivots. Loading the catalog once costs 41,662 units and solving costs another 5,779. A service can keep the catalog in memory across calls.

```sh
python -m research.recursive.persistent.scheduling.run solve research/recursive/persistent/scheduling/results/example_catalog.json research/recursive/persistent/scheduling/results/case.json
```

The [input](results/case.json) contains a degree of four or five, three polynomials and an empty list of known integrals. Each term gives three exponents and a nonzero integer coefficient in the canonical order. Each exponent must fit the feature grid from zero through five. Programs store derivative row names and pivot columns. All coefficients are recomputed. The portable catalog carries feedback, original cost estimates and parent hashes. Only a journal contains complete evidence, evicted ancestors and enough information to reconstruct the warm cache.

## Operate a journal

The [extension](engine.py) uses the original engine's atomic commits, hash chain and bounded run loop. Reopening a journal regenerates the public fields, decisions, proofs and charges. New runs begin with an empty plan library. Keep working runs outside the archived results folder.

```sh
python -m research.recursive.persistent.scheduling.run start ../my-plans --steps 2
python -m research.recursive.persistent.scheduling.run resume ../my-plans --steps 2
python -m research.recursive.persistent.scheduling.run verify ../my-plans
python -m research.recursive.persistent.scheduling.run export ../my-plans ../plans.json
```

The separate workspace continuation at `../Encabulator-Scheduling` reached eight windows and 320 fields. Only its first six windows belong to the trial. To recreate it or withhold the first intervention, use new paths. The withdrawal number here is the **one-based field event**. A fork rebuilds all future decisions and permits rediscovery. Keep the head hash separately to detect truncation.

```sh
python -m research.recursive.persistent.scheduling.run fork research/recursive/persistent/scheduling/results/journal ../continued
python -m research.recursive.persistent.scheduling.run resume ../continued --steps 2
python -m research.recursive.persistent.scheduling.run fork research/recursive/persistent/scheduling/results/journal ../without-15 --remove 15 d38569b5ec883c353a49f568e33972afdd6593a6a3179719a3f2a213a6886e8c
```

## Why the operation changed

The [preflight](results/preflight.json) replayed all 240 public Loop 4 cases. An inverted index cut overlap inspections from 311,817 to 122,694. Sharing partial products avoided 11,174 of 15,982 possible multiplications. Thirteen short deductions came after the residual could already close. The indexed beams preserved the original ordered conclusions.

| Loop 4 execution on the old bank | Work |
| --- | ---: |
| Skip extra equations | 4,995,358 |
| Original learned matcher | 5,585,076 |
| Indexed learned matcher | 5,477,517 |
| Original direct cancellation | 5,494,356 |
| Indexed direct cancellation | 5,395,895 |
| Perfect free choice among the recorded prefixes | 4,880,174 |

Even granting free choice, matching and checks for the added equations, the 654 nonempty short prefixes plus skipping could save only 115,184 units per sweep. Fifty sweeps recover at most 5,759,200 of the 14,541,797 previously spent on discovery. We stopped before fitting a selector for these extra equations.

Instead the solver uses the two-row identity during the original elimination. It shares exact pivot ratios across affected rows and saves a plan for constructing only enough equations to leave one free coordinate. On shuffled development fields, choosing between the fixed reuse bill and solving from scratch allowed 13.58% savings with their histories fixed. This was sufficient for a public engineering pilot.

## Fresh public trial

The [design](results/lock.json) and preflight preceded the [random draw](results/seed.json). The new fields used 24 templates outside the earlier public panels and reserved supports. The mixed stream interleaved all 240 cases. The second stream grouped the same cases by template. Each method started empty and observed each field once per order. The [scheduler](scheduler.py) sees the field and degree only. It uses the similarity of nonzero monomial positions, past costs and observed success. A failed attempt always pays for its work before fallback.

| Method | Mixed work | Grouped work | Mixed positives within budget | Mixed median seconds |
| --- | ---: | ---: | ---: | ---: |
| Generation-eight strategy | 5,552,285 | 5,552,285 | 139 | 0.680 |
| Sparse solve from scratch | 2,100,223 | 2,100,223 | 192 | 0.779 |
| Always try the nearest plan | 1,891,223 | 2,201,776 | 192 | — |
| Fixed 90% similarity | 1,535,628 | 1,430,415 | 192 | 0.512 |
| Fixed 90% with spending limit | 1,544,114 | 1,439,188 | 192 | — |
| Adaptive reuse | 1,515,853 | 1,469,208 | 192 | 0.504 |
| Adaptive with direct substitution | 1,515,853 | 1,469,208 | 192 | 0.503 |
| Disable repair | 1,820,505 | 1,589,360 | 192 | — |
| Repair for current field only | 1,501,281 | 1,435,555 | 192 | — |
| Withhold the admission at case 15 | 1,525,107 | — | 192 | — |

All methods agreed on all 192 positives and 48 negatives when run to completion. The budget was 20N² units per field. [Timings](results/clock.json) are medians from five rotating runs on this machine. They exclude problem generation and independent auditing. Counted work ignores integer sizes and some container costs. The cold solver's lower count than the legacy strategy did not translate into lower elapsed time. Adaptive reuse ran about 35% faster than cold on this machine. The difference from fixed reuse was small.

In mixed order 20 fields skipped reuse. Of 220 attempts, 191 succeeded, including 39 negative certificates. The other 29 fell back after 156,472 units. The program admitted 63 plans, including 14 repaired ones, and retained the last 48 distinct admissions. Repaired plans provided 43 successful uses. Lookup cost 79,212, registration 42,654 and compilation 169,977 units. All three are included.

The 1.29% gain over the fixed rule missed the 5% requirement. Grouping reversed it to a 2.71% loss. Lowering the learned formula and direct substitution produced identical receipts. The former also pays 7,108 units to load, verify and lower the library per stream. With the original discovery bill included, fifty projected mixed streams cost 90,689,847 against 75,792,650 for the direct route. The fifty-stream figure is a projection.

## What changed after removal?

Withholding case 15 increased total work by 9,254 units. The plan never returned. Restoring it recovered the original journal hash. The independent audit found a chain from case 61 to 66 to 131 to 217. In a separate [post-run analysis](cascade.py), withdrawing each of the three ancestors made case 217 more expensive but reduced total work. Across all 14 repaired admissions, six helped and eight hurt. Effects include competition for space and different future routing. They cannot be summed.

The [post-run bound](THEOREM.md) shows why simply switching between always storing repairs and using each repair once has little room. Failed attempts account for much more avoidable work. Next, test cheap evidence that a plan must fail before assembling all its rows. Compare it with both fixed reuse and one-use repairs. Keep all four reserved templates sealed.

## Reproduce

```sh
python -m unittest research.recursive.persistent.scheduling.test_scheduling
python -m research.recursive.persistent.scheduling.study replay
python -m research.recursive.persistent.scheduling.audit
python -m research.recursive.persistent.scheduling.cascade
python -m research.recursive.persistent.scheduling.bounds
```

Replay reconstructs the [journal](results/journal/00000006.json), cold-start transfer, [receipts](results/proofs.json.gz), and original withdrawal and restoration. The [independent audit](results/audit.json) checked 4,560 decisions with 139,505 selected pivots and 59,344 full-solve pivots. The cascade and bounds scripts are retrospective. For another public draw use `study lock --out fresh` then `study pilot --out fresh` in the same module. The frozen results directory is never required as a write target for a new run.
