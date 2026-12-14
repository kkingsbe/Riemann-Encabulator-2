# Closed Loop 3 · A persistent library of mathematical strategies

**13 December 2026.** The [engine](../persistent/README.md) completed six public generations with a restart between each. It admitted 29 methods, including seven assembled from two discovered parents. The growing library used **0.10% more work** on calibration than the search limited to primitive parents. We have working recursion in the software. The experiment provides no evidence that recursion improved discovery.

[Protocol](PROTOCOL.md) · [Public opportunity](results/pilot.json) · [Run comparisons](results/summary.json) · [Proof and depth audit](THEOREM.md) · [Usage and continuation](../persistent/README.md) · [Roadmap](../ROADMAP.md)

## What ran

The frozen [engine](../persistent/engine.py) draws both parents from the current library, checks a proposed method against those parents and gives admitted methods to the next search. Each method chooses between verified polynomial solvers by testing features of a field. The engine has six starting algorithms and twelve observable conditions. It cannot modify the trusted arithmetic, invent a seventh solver or change its own proposal rule.

Each generation received eight sampled development cases from four supports, then faced 40 separate calibration fields. The program had to use less work than both parents without losing a budgeted solution on development. It also had to give a new pattern of solver choices on those examples. Up to six methods could enter per generation. A local improvement over two parents need not beat the best existing method. The cheapest development strategy in the whole library faced calibration. All 192 positives on calibration were solved within budget by this arm. The 48 negatives also incurred work.

| Generation | Scored proposals | Admitted | Two learned parents | Winner depth | Calibration work |
| --- | ---: | ---: | ---: | ---: | ---: |
| 1 | 300 | 6 | 0 | 1 | 868,506 |
| 2 | 298 | 6 | 2 | 0 | 1,099,772 |
| 3 | 299 | 6 | 0 | 2 | 964,720 |
| 4 | 299 | 6 | 2 | 2 | 1,004,783 |
| 5 | 300 | 4 | 2 | 2 | 798,291 |
| 6 | 298 | 1 | 1 | 2 | 670,618 |

The panels change each generation, so declining raw costs across rows would not establish progress. The [final winner](results/winner.json) first entered at generation two. It chose peeling when the field had a linear term. Otherwise it chose reversed-column peeling at 70 or more input terms and the zero-and-ratio rule below that threshold. Its 692-byte archive contains two learned nodes. A fresh interpreter used all three leaves across the 40 [final calibration cases](results/deployment.json).

## How much did reuse help?

| Search | Discovery work | Calibration work | Solves / 192 |
| --- | ---: | ---: | ---: |
| Growing library | 9,041,793 | 5,406,690 | 192 |
| Primitive parents only | 9,041,008 | 5,401,042 | 192 |
| Random retention among improvements | 9,043,369 | 5,598,004 | 192 |
| Growing library, all development fields | 45,000,151 | 5,234,404 | 192 |
| Withdraw first ancestor and rebuild | 9,041,737 | 5,406,483 | 192 |
| Withdraw second ancestor and rebuild | 9,041,429 | 5,406,483 | 192 |
| Best single decision fitted to each sample | Uncharged control | 5,569,092 | 184 |

The sampled run cut discovery work by 79.91% compared with the full-development run. Its calibration work was 3.29% higher. These totals sum six evaluations of successive champions, one per fresh panel. Logical work counts coefficient visits and search overhead. The [clocks](results/clock.json) describe the shared pilot run. They do not measure separate elapsed times for the arms.

The final winner had only one learned ancestor. As specified in advance, withdrawal therefore targeted a deepest admitted strategy, first recorded in generation four. Both interventions saved 207 calibration units relative to the growing library. Neither showed a benefit from the removed method. The unmodified rerun restored every admission and the final journal hash. The intervention was on a different lineage from the final winner.

## Why the controlled study remains on hold

The [generator](bank.py) produced 480 fields across 48 distinct supports. One candidate required replacement during certification. Exactly 384 fields had a unique bounded nonconstant answer up to scale and constants, while 96 had none. Zero and ratio deductions left equations on 215 fields, up from zero in the previous pilot. A separate audit checked 2,880 primitive decisions. The reduction checker replayed 59,645 recorded row operations.

On the development and calibration panels of stages two and three, the most an arbitrary-depth tree could save over the best primitive or single decision was **0.00%, 2.66%, 1.39% and 1.13%** respectively. All four missed 5%. The solve allowance here is 20N² to accommodate denser systems, up from 2N² in Loop 2. Existing controls reached every available solve on those four panels. The first three generations' sampled solver bills alone required 4,579,707 work units. Even a perfect tree could repay at most 490,350 in the required 50 sweeps on calibration three.

Only the previously specified public engineering exercise ran after the gate failed. No reserved field was drawn. This is a single trajectory with a shared generator, so it supports no inference about reliable transfer or sustained improvement.

## Reproduce it

Run from the checkout root with the Python 3.12 standard library. The [source lock](results/lock.json) preceded the [public draw](results/seed.json). Replay regenerates the [full evidence](results/proofs.json.gz), all [search histories](results/histories.json.gz), the [six-generation journal](results/journal/00000006.json), withdrawals and fresh-solver answers.

```sh
python -m unittest research.recursive.persistent.test_engine research.recursive.loop3.test_loop3
python -m research.recursive.loop3.study replay
python -m research.recursive.loop3.audit
python -m research.recursive.loop3.run verify research/recursive/loop3/results/journal
python -m research.recursive.loop3.run solve research/recursive/loop3/results/winner.json research/recursive/loop3/results/case.json
```

To draw a new public bank, run `study lock --out new-directory`, then `study pilot --out new-directory` with the same module prefix. Use a separate directory for continuations so the archived head remains reproducible.
