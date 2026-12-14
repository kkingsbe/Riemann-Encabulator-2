# Closed Loop 6 · Learning from a failed plan

**14 December 2026.** The engine can now prove a planned equation is redundant, keep independent pivots and use a failed identity to find a new equation. It can remember that replacement and verify it on later fields. On the main run it recovered all 44 breakdowns in each arrival order, discovered 24 conditional replacements and used them 20 times.

**Decision.** Continuing after failure passed the 5% work threshold. Against restarting, the supplied recovery algorithm saved 22.34% of mixed work and 22.36% of grouped work. Memory saved another 0.24%. Learned early checks cost more than deferred checks. Keep recovery as the new comparison for experiments. No change to the earlier journals or to the Study 9 decision.

[Protocol](PROTOCOL.md) · [Results](results/summary.json) · [Proof and example](THEOREM.md) · [Catalog](results/catalog.json) · [Roadmap](../../ROADMAP.md)

## Run the example

Use Python 3.12 and the standard library from the Encabulator checkout. The [input field](results/case.json) is case 121 in mixed order. The [midpoint library](results/example_catalog.json) has seen only cases 1 through 120. It suggests the equation for z⁸, discovered at case 38. The solver checks its independence using the new field's coefficients, pivots and verifies the resulting integral.

```sh
python -m research.recursive.persistent.guards.run solve research/recursive/persistent/guards/results/example_catalog.json research/recursive/persistent/guards/results/case.json
```

The [portable receipt](results/solution.json) charges 21,978 units for loading the catalog and 10,046 for the solve from an empty geometry cache. The uninterrupted run needed 5,348 for this field. The case format and exponent limits are the same as in [Loop 5](../scheduling/README.md). A catalog carries plans, routing state and learned checks. For complete provenance and a warm restart, retain the journal.

## Operate the engine

The [journal](engine.py) extends the existing atomic commit and deterministic restart loop. Each step processes 40 new fields. The first six steps constitute the study. A separate continuation in `../Encabulator-Guards` reached 320 cases with 42 active plans and 29 learned replacements. Its verified head is `9a8c231493b5323227426eb2c45a40933a3ddfc5a2f1c6495bbba8217f846c7f`. Keep working folders outside the frozen archive.

```sh
python -m research.recursive.persistent.guards.run verify ../Encabulator-Guards
python -m research.recursive.persistent.guards.run start ../my-run --steps 2
python -m research.recursive.persistent.guards.run resume ../my-run --steps 2
python -m research.recursive.persistent.guards.run export ../my-run ../my-library.json
```

The default `patched_fixed` method uses the fixed 90% match and remembers replacements. Use `--method fixed_once` to recompute them, `--method patched_fixed_early` to add learned early checks, or `--method combined` for adaptive routing with learned early checks and revised plans. The [method table](scheduler.py) lists all variants. The following commands recreate the continuation and the primary withdrawal in separate new folders.

```sh
python -m research.recursive.persistent.guards.run fork research/recursive/persistent/guards/results/journal ../continued
python -m research.recursive.persistent.guards.run resume ../continued --steps 2
python -m research.recursive.persistent.guards.run fork research/recursive/persistent/guards/results/journal ../without-38 --remove remedy 38 41
```

Use `--remove watch EVENT POSITION`, `--remove remedy EVENT POSITION` or `--remove plan EVENT KEY`. Event numbers start at one, row positions at zero. A fork charges the original admission and permits rediscovery. Reopening checks the source hashes, regenerates public fields and recomputes each event. Keep the head separately to detect truncation.

## What the old cases allowed

The [development calculation](results/preflight.json) priced the full bills for failures detectable by perfect small proofs. Even free detection of any dependency involving at most twelve selected equations could recover at most 3.70% in mixed order and 4.43% in grouped order. Testing the nonzero pattern alone offered less. We skipped fitting a classifier. Restarting after failed attempts consumed 370,969 and 359,823 additional units, so we changed the operation to recover that work.

The [guard language](rules.py) extends a prior watch set with a position observed to become zero. A current exact zero after independent substitutions proves a redundant equation. A missing requested pivot may still allow a swap. The [recovery algorithm](kernel.py) keeps independent rows and checks a free coordinate against the full polynomial field. A nonzero derivative exposes a new equation. The solver may propose an earlier replacement for the same plan and failed position. It verifies the new pivot each time. A redundant suggestion gives way to ordinary recovery. Only a full identity or a complete bounded rank argument can decide the field.

## Fresh public results

The [design](results/lock.json) and development calculation preceded the [draw](results/seed.json). The 240 new fields used 24 templates, disjoint from earlier supports and the reserve. Mixed order interleaves fields. Grouped order places the same template together. Each method started empty and saw each field once per order. Every method agreed on all 192 positives and 48 negatives and finished every field within 20N². Only the 192 positives count as solves.

| Method | Mixed work | Grouped work | Mixed median seconds |
| --- | ---: | ---: | ---: |
| Previous fixed reuse | 1,522,620 | 1,482,251 | — |
| Previous adaptive reuse | 1,632,721 | 1,519,516 | — |
| Previous adaptive, use revisions once | 1,608,675 | 1,503,779 | 0.521 |
| Check every affected row, then restart | 1,527,593 | 1,509,618 | — |
| Learn which rows to watch, then restart | 1,688,721 | 1,578,486 | — |
| Fixed 90%, restart without storing revisions | 1,487,614 | 1,461,268 | 0.483 |
| Fixed 90%, recover without memory | 1,155,215 | 1,134,521 | 0.352 |
| **Fixed 90%, remember replacements** | **1,152,454** | **1,131,760** | **0.355** |
| Also learn early checks | 1,224,037 | 1,203,134 | 0.363 |
| Fixed 90%, retain whole revised plans | 1,336,675 | 1,294,790 | — |
| Adaptive, learn checks and retain revisions | 1,572,869 | 1,471,570 | — |

[Timings](results/clock.json) are medians of five rotations on this machine. They exclude generation, journal I/O and independent auditing. Recovery without memory took about 27% less elapsed time than the matched restart control. Remembering replacements reduced counted work slightly and did not improve the median time. Logical work omits bit lengths and some container costs. Each method changes the future library, so the number of breakdowns can differ.

The main method used 22 full solves to seed plans and attempted reuse 218 times. It repaired 44 dependent blocks without restarting. Each of the 20 successful uses of a stored equation was on another coefficient variant of its source template. The [cost reconstruction](results/bounds.json) attributes 6,597 avoided units to those hits and 3,836 to learning, lookup and selecting the new pivot. Fixed recovery without memory accounted for nearly all of the gain.

## Causality and limits

The planned interventions suppressed one admission per method. Removing the replacement from case 38 cost 2,025 extra units. The engine rediscovered it on case 121. Removing a watch from case 9 cost 990 units. Removing a revised plan from case 9 in the combined method saved 20,360. Restoring the primary method reproduced its [journal head](results/journal/00000006.json).

A separate [eight-case chain](THEOREM.md) illustrates why depth is insufficient. Six of its seven admissions helped the total when tested individually. Removing its root saved 20,254 units. The earlier strategy made the same revisions. This is an engineering improvement in solving, with no evidence here for two successive improvements in mathematical discovery. The next test should require transfer across distinct templates and measure the available savings against the strengthened baseline first.

## Reproduce and audit

```sh
python -m unittest research.recursive.persistent.guards.test_guards
python -m research.recursive.persistent.guards.study replay
python -m research.recursive.persistent.guards.audit
python -m research.recursive.persistent.guards.bounds
```

Replay checks 20 methods in two orders and three primary interventions against the [receipts](results/proofs.json.gz). The [independent audit](results/audit.json) checked 10,320 decisions, 1,653 zero-row proofs and 1,223 replacement pivots. The separate [post-run analysis](bounds.py) replayed another 1,680 decisions across seven withdrawals. For a new public draw run the study module with `lock --out fresh`, then `pilot --out fresh`. Preserve the original archive. The four assessment templates remain sealed.
