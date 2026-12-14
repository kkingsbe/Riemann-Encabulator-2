# Closed Loop 7F · Transferring proof rules to new structures

[Blocker register](../../BLOCKERS.md) · [Protocol](PROTOCOL.md) · [Worked theorem](THEOREM.md) · [Frozen source](results/seal.json) · [Assessment](results/assessment/summary.json) · [Audit](results/audit.json)

**Blocker 3 passes its bounded test for a fresh solver.** One program learned from integer sets transferred to 32 new directed graphs and 32 new branching trees. Compared with the cheapest of four direct alternatives on each question, the frozen program saved **16.24%** of logical search work on routes and **22.48%** on trees. Every primary answer was independently verified. Applying the original rules unconditionally would have returned the wrong optimum in 57 of 64 cases.

The advantage depends on the work a comparison solver has already done. After filling its cache, a direct solver tied the learned method on every repeated question. In a further experiment with changing schedules, shorter methods usually won.

## What transferred

[Loop 7E](../envelopes/README.md) learned rules for ruling out expensive moves. Its test questions preserved every old restriction. Here the solver can encounter configurations that were provably impossible under the old restrictions.

The [learner](learn.py) replayed the previously archived first journal, then took 216 bounds covering three through eight gaps. It considered 664,529 cheaper counterexamples after removing the source restrictions. It retained 43,463 clauses explaining which midpoint equalities the target must forbid to justify a bound. In 71 clauses there was no such equality. The price must then come down. The resulting program was checked and sealed before the fresh draws. No graph or tree was available to the learner.

The supplied vocabulary describes positions whose cumulative costs may not form a midpoint. The learned program decides how much a proof is worth under each set of those hypotheses. For example, the [same four-step theorem](THEOREM.md) justifies a lower bound of seven on the first route and eight at the start of the first tree. The target adapters, maximum window size, gap alphabet, search order and exact checkers are human choices.

## Two independent transfers

* **Directed routes.** Find a minimum-toll Hamiltonian path from vertex zero while avoiding consecutive blocks with equal numbers of arcs and equal tolls. The program may forbid a midpoint only if the two blocks have the same number of arcs. Changing just the tolls or vertex names cannot qualify a graph as a new structure. Even repeated unweighted degree signatures are excluded.
* **Marked trees.** Choose positive edge lengths up to six to minimize their sum. Each observer must see a different distance to every vertex. Only a marked center on the spine guarantees exclusion of the corresponding midpoint. Branches introduce distances outside the original line. The split excludes repeated marked shapes and reflections. An independent audit also compares canonical encodings rooted at every vertex.

The source, routes and trees have different feasible objects. The targets share a useful path representation. This is evidence for cross-structure generalization through that representation. It leaves open whether the system can invent the mappings itself or move to an unrelated field.

## Primary results

The [public pilot](results/pilot/summary.json) and [development](results/development/summary.json) gates passed independently for each family. The two assessment decisions also stand separately. Each row uses paired 97.5% bootstrap intervals on complete structures.

| Family | Mean saving | Interval | Wins | Wrong optima with blind reuse |
| --- | ---: | --- | ---: | ---: |
| Directed routes | 16.24% | 13.19–19.50% | 32/32 | 29/32 |
| Marked trees | 22.48% | 17.29–27.84% | 32/32 | 28/32 |

Each control derives the necessary bounds from the current target by direct search through windows of up to two, four, six or eight edges. The two-edge policy is the fallback when the original rules cannot be justified. Mean logical work per problem follows. The primary percentage is the average of individual fractional savings against the cheapest alternative per problem. Using total work across each batch instead gives savings of 10.95% and 17.95%.

| Maximum direct window | Routes | Trees |
| --- | ---: | ---: |
| Two edges | 553,583 | 1,710,710 |
| Four edges | 263,346 | 1,321,122 |
| Six edges | 272,816 | 1,245,017 |
| Eight edges | 194,191 | 1,809,442 |
| **Frozen implications** | **171,685** | **1,008,848** |

The direct eight-edge procedure and the transferred program always derive identical move bounds and expand identical search nodes. The transfer saves work constructing those bounds. Relative to the two-edge fallback it also reduced mean nodes from 8,865 to 2,255 on routes and from 19,229 to 8,701 on trees. The [timing record](results/assessment/time.json) reports solver CPU separately from verification.

The [audit](results/audit.json) verified 96,768 individual transferred bounds in assessment. It found 52,057 weakenings. All 320 certified solver answers agreed with the independent optimality checks. The unsafe negative controls were excluded from certification. All 96 shapes across the three stages were distinct. Another 36,864 comparisons cover every possible hypothesis subset on four edges.

## Where the advantage disappears

In the [retained-cache test](results/stress.json), let every procedure keep all previously computed tables. All routes shared seven window profiles. The mean advantage fell to 0.36%, with one win and 31 ties. Across 151 tree profiles the mean saving was 11.29%, with 22 wins and ten ties. Repeating either batch with complete caches produced 32 ties.

We locked a [supplementary schedule test](CALENDAR.md) after observing those ties. It changed the elapsed time of each travel step, so equal-duration blocks could have different numbers of edges. It used a new adapter with the original sealed clauses. On 32 structurally disjoint routes, [all methods agreed](results/calendar.json). The learned procedure saved 8.46% versus rebuilding the same eight-edge bounds but **used 30.33% more work** on average than the cheapest cached control per case. Four- or six-edge procedures led on 27 cases. This is a failure of economy despite valid transfer.

The fresh-solver comparison assumes a resident, certified program. Its serialized index is 924,280 bytes. Construction and proof coverage took [15.23 seconds](results/source-time.json) on this machine, more than the primary assessment itself. The experiment did not recover its learning cost. [Blocker 4](../../BLOCKERS.md) must include that bill, warm alternatives and the option of using a shorter proof.

## Replay

Use Python 3.12 with the standard library from the Encabulator checkout.

```text
python -m unittest research.recursive.persistent.implications.test_implications
python -m research.recursive.persistent.implications.study replay
python -m research.recursive.persistent.implications.audit
python -m research.recursive.persistent.implications.stress
python -m research.recursive.persistent.implications.calendar
```

The [main lock](results/lock.json) binds the protocol, learner, earlier journal, solvers and verifier. Replay rederives the source theorem, validates proof coverage and regenerates every paired result. The separate [calendar lock](results/calendar-lock.json) binds the new adapter. For an independent primary run use `python -m research.recursive.persistent.implications.study run --out ../transfer-replication` with a new directory. The optional `--workers 1` runs the main comparison serially.
