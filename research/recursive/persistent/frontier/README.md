# Closed Loop 7G · Can a learned proof pay for itself?

**Yes, for the recurring route workload in the [protocol](PROTOCOL.md).** The solver saved 13.55% and 13.89% of total work against the lowest-cost alternative across 24 new networks. It delivered every exact answer. The initial elapsed-time differences were small and uncertain. [Blocker 4](../../BLOCKERS.md) passes its bounded economic test. The research agenda is still human directed.

[Proof and example](THEOREM.md) · [Primary lock](results/lock.json) · [Assessment](results/assessment/summary.json) · [Independent audit](results/audit.json) · [Timing report](results/timing.json) · [Uniform stress](results/uniform/summary.json)

## What changed since 7F

A full cache erased the earlier advantage of [7F](../implications/README.md). In this experiment the questions keep changing. A directed graph has 11 vertices, fixed positive tolls and a changing set of unavailable arcs. Find the cheapest path from vertex zero through all other vertices exactly once, avoiding adjacent blocks of equal length and equal total toll. Prove impossibility when necessary. Each stream supplies **192 distinct closure sets**, one at a time. The two orders start from empty memory on the same questions.

The solver learns statements of the form “a path starting this way costs at least this much, and becomes impossible if any of these arcs closes.” It replaces one statement with more precise statements about all possible next steps. The [same solver](solver.py) interprets those statements on the next question. A blocked prefix can return when an arc reopens. Ordinary route caching only preserves complete answers. The new memory also preserves the work done to rule out cheaper ones.

We supplied this representation, the refinement procedure and the task. The learned objects are graph-specific mathematical bounds produced during search. This is a form of incremental exact search. Each solver pays for its own learning from scratch. No training run, proof table or solution from 7E or 7F is loaded. This result does **not** recover past research expenses or show that the earlier 7E discovery chain can already pay for itself.

## How the comparison was fixed

The [design](study.py) fingerprints 14 files and fixes separate stages. Its canonical SHA-256 is `3b514fb4acc81f96ca82de3831087720194e29134452957145d1aa61f5a0bd91`. The controls alone ran on three [preflight networks](results/preflight/summary.json). Keeping common setup and verification while granting free answers left at least 34.02% and 35.14% optimistic room. The threshold was 10%. This screen is an upper estimate of possible savings. On eight [development networks](results/development/summary.json), measured savings were 13.54% and 14.27%. Both gates passed before the assessment draw.

Software trials informed the stream length and choice of recurrent closures. Roughly one fifth of arcs have a hidden 90% closure probability, the others 10%. Each query redraws closures. The grouped order sorts the same masks by number of closures. Distinct unweighted degree signatures separate networks across stages. Development and assessment use new random keys. There is no fitting to earlier networks in the online optimizer.

All [14 methods](trial.py) get the same relaxation, full checking, permission to remember and a cap of 500 million logical units per stream. The 13 controls cover cached depth-first search with no additional cost window or windows of 2, 4, 6 and 8 steps, best-first restart with old witnesses, an uncapped global route catalogue, five capped catalogues and an adaptive cutoff. The caps range from 6 to 10 above the all-open relaxed minimum. A capped catalogue falls back to exact direct search. The adaptive variant starts from its first feasible direct price plus two if the first query is feasible. **limit9** was cheapest on aggregate in assessment for work, wall and CPU in both orders. The [scorer](score.py) chooses the cheapest alternative separately for each measure and order.

## Results on 4,608 distinct questions

| Primary assessment | Mixed | Grouped |
| --- | ---: | ---: |
| Conditional proof work | 45,814,295 | 45,725,683 |
| Best alternative work | 52,997,340 | 53,104,197 |
| Work saved | **13.55%** | **13.89%** |
| Paired 97.5% interval | 9.93–15.36% | 10.58–15.71% |
| Networks beating that alternative | 24/24 | 24/24 |
| Savings with free checkpoints for controls | 10.61% | 10.91% |
| Savings against free per-network selection in hindsight | 8.35% | 8.74% |
| First query after which aggregate work stayed ahead | 5 | 4 |
| Original elapsed time, learner vs fastest control | 1.967 vs 2.009 s | 1.891 vs 1.988 s |
| Original elapsed time saved | 2.07% | 4.85% |
| Original CPU time saved | 2.44% | 8.46% |

The two orders are paired views of 24 networks. A 4,000-draw bootstrap resampled whole networks and reselected the competitor every time. Both orders exceeded the 5% work threshold and had positive work interval lower endpoints, faster aggregate clocks and positive checkpoint-waiver savings. The strongest hindsight selector won on two individual networks in each order. Against a different hindsight selector minimizing elapsed time, the solver was 7.19% and 3.75% slower. The break-even query is retrospective and aggregate. On the first mixed query the solver spent 9,325,627 units across the networks versus 9,121,260 for the adaptive control.

An independent [judge](verifier.py) checked all 129,024 assessment outputs across methods and orders, covering 4,604 feasible questions and four impossible ones. A third [refutation](audit.py) used no relaxation table. It confirmed all optima and impossibilities, including another 1,536 questions from the stress test. No assessment stream exceeded 9,413,887 units.

## What was paid for

The [receipts](results/assessment/receipts.jsonl.gz) retain costs, cumulative curves, search counts, checkpoint size and hash, witnesses, proof node counts and delivery hashes. This is the aggregate mixed-order account.

| Phase and ledger fields | Conditional proof | limit9 |
| --- | ---: | ---: |
| Construct graph and propose suffix bounds (`setup`, `proposal`) | 3,961,161 | 3,961,161 |
| Independent verification (`proof_setup`, `proof`) | 30,948,730 | 30,948,730 |
| Expand, scan arcs and test blocks (`expand`, `edge`, `test`) | 3,641,796 | 10,847,062 |
| Select and apply bounds (`select`, `conditional`, `degrees`, `restrict`, `incumbent`) | 3,493,372 | 3,664,668 |
| Keep terms and publish routes (`retain`, `publish`) | 904,780 | 1,738,064 |
| Serialize, digest and load | 2,774,616 | 1,747,815 |
| Deliver answers and export hashes | 89,840 | 89,840 |

Every scanned arc costs four units, every block test three, every expansion four, every bound lookup four and every accepted child six. The solver discarded 312,376 and 316,452 scanned branches respectively. The charge includes failed probes and the later cost of searching retained memory. Each arm serializes, hashes and reloads its own private data after question 96 at one unit per eight-byte word per operation. Immutable graph and judge stay resident. The checkpoint is in memory, with no disk or network cost. The ledger is a fixed logical model, not a count of processor instructions. Serial, randomized clock measurements include construction, verification, checkpoint and disposal. Workload generation, research design, archiving, bootstrap and post-run audits are external.

## What the controls rule out

* **Remove and restore.** The [audit](results/audit.json) checked 72,222 pending terms and 606 complete routes in mixed order, and 57,659 terms and 478 routes in grouped order. Withdraw just the pending terms after 96 questions. Keep the relaxation and all completed answers, allow learning again and bill the smaller checkpoint. Full cost rose to 47,118,923 and 46,914,719. Restoration saved **2.77% and 2.53%** against withdrawal, helping 24/24 networks in each order. It reproduced the original checkpoint, witnesses and bill. This measures only the value carried across the midpoint.
* **Extra subsidy.** As a post hoc sensitivity check, subtract `setup`, `proposal`, `serialize`, `digest` and `load` from every control, leaving the learner fully charged. The cheapest totals fall to 47,288,364 and 47,366,565. The learner still saves 3.12% and 3.46%, below the 5% threshold. Allowing that subsidized selector to switch per network in hindsight beats the learner by 2.54% and 2.20% relative to the selector.
* **Clock uncertainty.** Original 97.5% elapsed-time intervals included zero, spanning −12.29% to 8.87% and −8.27% to 10.47%. A [separately locked repeat](TIMING.md) ran three times on the same networks against four catalogues. It saved 6.11% [1.13%, 9.54%] and 7.69% [1.54%, 10.58%] against limit9. Another index for the same conditional proof was better still. The original scan took 1.15% and 3.92% longer and used 2.64% and 2.94% more work than this index. The repeats provide timing information on existing questions only.
* **Different closures.** On eight [uniform networks](results/uniform/summary.json) with rates cycling through 20%, 25% and 30%, the work advantage fell to 7.00% and 9.08%. Time improved 1.20% in mixed order and regressed 0.30% grouped. This stress failed the full decision. No universal wall-time claim follows.

## Replay

Run from the repository root with CPython 3.12, standard library only, and the original LF source bytes. For a Windows clone use `git -c core.autocrlf=false clone`. All keys, compressed journals, clocks and decisions are included.

```sh
python -m unittest research.recursive.persistent.frontier.test_frontier
python -m research.recursive.persistent.frontier.study replay --workers 3
python -m research.recursive.persistent.frontier.audit
python -m research.recursive.persistent.frontier.timing
```

Replay reconstructs workloads, reruns all methods, checks deterministic receipts and uses the original [clock records](results/assessment/time.json) for the decision. Timing replay recomputes the follow-up from its [raw records](results/timing-raw.json). To draw independent cases with new serial timings, use `python -m research.recursive.persistent.frontier.study run --out ../frontier-new` with a fresh directory. The runner stops on any failed primary gate.

The next [blocker](../../BLOCKERS.md) asks whether the engine can use evidence like this to choose which mathematical problem to investigate next.
