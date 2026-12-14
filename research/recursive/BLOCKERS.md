# Blockers to recursive mathematical self-improvement

**14 December 2026 · Record of the six bounded tests through Study 9**

[Current roadmap](ROADMAP.md) · [Original plan](ROADMAP-STUDIES-1-9.md) · [Study index](README.md) · [Persistent engine](persistent/README.md)

The six tests below established particular capabilities in settings we designed. Three larger questions remain. Can the engine succeed on outside problems, improve the algorithms that invent methods, and produce independently replicated results and new mathematics? The [Studies 10–14 roadmap](ROADMAP.md) defines the next decisions.

The goal is a system that uses its own mathematical discoveries to improve **how it makes the next discovery**. The decisive measurement is the ability to discover more verified, reusable mathematics under the same total budget. Solving a familiar problem faster is valuable, but it answers a different question.

## Original sequence

Work on one blocker at a time in the order below. The numbers follow the original diagnosis. For each, define a test before drawing new cases, publish results including losses, and record what is still missing. Treat a working mechanism, a controlled advantage and an open-ended capability as three distinct claims. A narrow success can justify moving to the next experiment while a broader blocker stays open.

| Order | Blocker | Evidence entering Closed Loop 7 | Status |
| --- | --- | --- | --- |
| 1 | Researcher-defined mathematical language | [Loop 4](persistent/reductions/README.md) synthesized 16 operations inside a supplied formula template. | **Cleared under the stated bounded exit test.** [Loop 7D](persistent/observables/README.md) demonstrated repeated useful language extension. |
| 2 | Discoveries seldom improve discovery itself | [Loop 3](loop3/README.md) reused earlier strategies. Both tested withdrawals failed to hurt the final score. | **Cleared under the stated bounded exit test.** [Loop 7E](persistent/envelopes/README.md) measured two successive improvements to proposal generation. |
| 3 | Limited generalization | All 20 replacement uses per order in [Loop 6](persistent/guards/README.md) stayed within the source template. | **Cleared under the stated bounded exit test.** [Loop 7F](persistent/implications/README.md) transferred conditional proofs to directed routes and branching trees. |
| 4 | Discovery costs consume the gains | [Loop 6](persistent/guards/THEOREM.md) saved 22.34% by changing the supplied algorithm. Remembering the discovered replacements saved another 0.24%. | **Cleared under the stated bounded exit test.** [Loop 7G](persistent/frontier/README.md) saved 13.55% and 13.89% after all online learning costs. |
| 5 | Researchers still choose the next problem | Humans identified the bottlenecks and designed the successive studies. | **Cleared under the stated bounded exit test.** [Loop 7H](persistent/agenda/README.md) chose questions for ten cycles and improved held-out proof coverage. |
| 6 | Narrow mathematical environments | The main test beds have been cellular automata and polynomial first integrals. Both have reached ceilings on earlier tasks. | **Cleared under the stated bounded exit test.** [Loop 7I](persistent/exchange/README.md) transferred a proof strategy from graphs to finite-field equations across three rising difficulty levels. |

### 1. Researcher-defined mathematical language

**Build first.** Give the engine a small trusted mathematical core. Let it propose new representations, infer operations on them and publish checked definitions as ordinary inputs to the next search. Keep the checker separate from the proposer.

**First test.** [Closed Loop 7](persistent/language/PROTOCOL.md) tests the recursive abstraction proposal from the other experiment series. Mine recurring parts of successful search programs. Give each a checked definition and an identity. Allow those instructions as operands of future definitions and as executable parts of the algorithm that selects the next instructions. Reload a journal, withdraw an instruction used by the selector and restore it. Compare a fixed program format (A), variable programs (B), a growing library (C) and a growing library with an editable selector (D). The decisive test is D against C on independently checked problems withheld from both.

**Scope.** The other series reports a learner with eight choices in each of eight positions. Its source is absent from this checkout. Our fixed control uses this fork's [eight-byte solver](discovery/machine.cpp). These are separate experiments. The first test addresses the language of search algorithms. Inferring new mathematical representations and their laws remains a further goal.

**Result, 14 December.** [Loop 7](persistent/language/README.md) passed the mechanism test. D admitted 3,099 instructions across 256 independent libraries. It used earlier instructions in 1,667 definitions and rewrote the selector 812 times. The performance test failed. On 2,560 held-out statements, D solved 754, C solved 766 and variable-length search without a library solved 852. D's mean efficiency trailed C by 1.57%. [Removing one instruction](persistent/language/results/example/intervention.json) improved the example from two solves to three. Restoration reproduced two. The engine can rewrite part of its discovery process. We have no evidence yet that doing so helps.

**Second test, 14 December.** [Loop 7B](persistent/credit/README.md) tested downstream value after the [Loop 7 practice replay](persistent/language/results/opportunity.json) recovered only 5 of 391 attainable extra hits by maximizing immediate probe performance. The new system compared a named block and a copied span under an identical subsequent edit. Across 827 deployments, the named descendant gained 195 hits on fresh validation families relative to the copy. The advantage over the first recurrent option was inconclusive. The complete solver reached 364 of 1,152 statements, against 367 for ordinary search and 367 for a fixed selector that reinvested the comparison budget. The editable selector reached 344. The [development gate](persistent/credit/results/decision.json) failed. No assessment seed was drawn.

**What blocked the gain.** [Withdrawing each admission separately](persistent/credit/results/withdrawals.json) showed that the ordinary mutations displaced by the learned blocks earned 296 more hits. The [follow-up check](persistent/credit/results/edits.json) found that omitting the extra outside edit recovered 386 hits. That left a 90-hit lead over ordinary mutations, with an interval including zero. This local comparison leaves the full effect of changing the search policy unresolved.

**Third test.** [Loop 7C](persistent/insertion/README.md) compared one learned insertion with the exact ordinary edit in each slot. Among 1,024 paths on 64 fresh roots, perfect foresight for the penultimate choice reached 127 of 384 statements against 124 for ordinary search. The 2.32% efficiency headroom missed the 5% threshold. The experiment stopped before development. This bounds a local decision only.

**Broader exit test.** Repeatedly extend the working language beyond one supplied family of transformations. Demonstrate that the extension changes what the next search can discover within budget. Report the primitives, search restrictions and proof rules that remain human choices.

**Exit audit, 14 December 2026.** [Loop 7D](persistent/observables/README.md) passed the [frozen protocol](persistent/observables/PROTOCOL.md) in development and on fresh assessment. The scope is structured polynomial systems. The following tests address the original blocker.

| Requirement | Verified evidence |
| --- | --- |
| Propose representations and infer their operations | From expanded equations, the [learner](persistent/observables/discover.py) generated coordinates and inferred new actions by exact elimination. The [checker](persistent/observables/checker.py) independently verified coefficient identities and coordinate independence. |
| Publish the same type as the next input | One [worked example](persistent/observables/THEOREM.md) went from 24 variables to 12, then six, then one. Reloading the final publication on [changed equations](persistent/observables/results/example/followup.json) derived two scaling laws and a growth law. |
| Extend beyond one supplied transformation family | The [assessment](persistent/observables/results/assessment/summary.json) covered discrete matrix updates, differential flows and mixed systems. Calibration libraries were sealed before new actions were drawn. |
| Change what later search can prove under equal budgets | Full proved 72 of 72. Three direct searches together proved one. The same features without inferred target operations proved 38. On 24 mixed systems neither removal with rediscovery recovered a solve. Restoration reproduced the proofs. |
| State remaining human choices and strongest counterexample | The [method and limits](persistent/observables/README.md) specify the polynomial core, candidate heuristics, synthetic structure and caps. The [specialist control](persistent/observables/results/stress.json) supplied with hidden groups solved all 72 more cheaply. Some simple systems favor direct search. |

This clears the ability to invent and use useful mathematical language within the checked core. It leaves open whether the engine can improve its own invention procedure, generalize outside these workloads or sustain progress. Keep the earlier losses and the reserved templates intact.

### 2. Discoveries seldom improve discovery itself

**Build.** Make proposal generation, search order or proof construction something the engine can describe and improve. Evaluate the cost and quality of the new discoveries produced by each version.

**Exit test.** With the interpreter and budget fixed, establish A → B → C. Removing A must materially impair discovery of B. Removing B must impair discovery of C. Regenerate descendants from the same seeds after each withdrawal, allow rediscovery and verify restoration. Compare against the strongest fixed search, a flat search and a direct implementation. A long dependency chain alone is insufficient.

**Exit audit, 14 December 2026.** [Loop 7E](persistent/envelopes/README.md) passed its [frozen test](persistent/envelopes/PROTOCOL.md) on two families of integer sets avoiding patterns. Every table of verified conditional bounds is executable as a new move generator for discovering more such tables. The same interpreter ran throughout. The [example](persistent/envelopes/THEOREM.md) shows how one proposed move changed.

| Requirement | Assessment evidence |
| --- | --- |
| A improves discovery of B | With a 230,000-unit budget, 56 of 64 runs completed B. The cheapest route after withdrawing A completed three. Mean paired saving was 30.88%. |
| B improves discovery of C | With 560,000 units, 58 completed C. Removing B left 35. Mean paired saving was 21.30%. |
| Rebuild, permit rediscovery and restore | [All 128 interventions](persistent/envelopes/results/audit.json) reproduced the original descendants after restoration and again after full rediscovery. Partial recovery and immediate continuation competed on every theory. |
| Isolate the change to search | [Disabling only proposal changes](persistent/envelopes/results/stress.json) while retaining proofs for checking cost more in every assessment run at both links. |
| Compare fixed, flat and direct | [All arms](persistent/envelopes/results/assessment/summary.json) proved the same answers. Full saved 10.92% and 17.07% at B and C against the best fixed or reduced policy, including a free progression program. Across training and use it saved 40.49% against flat and 4.36% against a direct implementation that also uses the discoveries. |
| Give C to a fresh solver | C saved 7.62% relative to B on new restricted questions. One theory favored B. At longer horizons the saving fell to 5.39%, with nine non-wins. |

This establishes bounded causal improvement of a supplied kind of proof search. The horizons, rule format and decomposition are human choices. Both workloads preserve the old restrictions. Learning C also costs more than a single fresh batch saves. The next two blockers remain consequential.

### 3. Limited generalization

**Build.** Derive reusable statements with explicit hypotheses from specific successes and counterexamples. Separate problems by mathematical structure before learning.

**Exit test.** A frozen method must benefit unseen structures outside its source template and its symmetries. Test a second family independently. Count coefficient changes and renamings as within-template reuse. Verify the side conditions and every final claim.

**Exit audit, 14 December 2026.** [Loop 7F](persistent/implications/README.md) passed the [locked test](persistent/implications/PROTOCOL.md) separately on two families. The frozen method inferred which span bounds survived when earlier restrictions were removed. A human supplied the midpoint vocabulary and the projection of each target into it.

| Requirement | Evidence |
| --- | --- |
| Statements from successes and counterexamples | From 216 earlier bounds, the [program](persistent/implications/learn.py) compressed 664,529 cheaper counterexamples into 43,463 conditional clauses. The [proof](persistent/implications/THEOREM.md) shows one theorem yielding different bounds in different contexts. |
| Separate structures and exclude symmetries | The [source seal](persistent/implications/results/seal.json) precedes target draws. The [audit](persistent/implications/results/audit.json) verified 96 distinct structures across stages, ignoring tolls and names and excluding reflected or isomorphic marked trees. |
| Benefit on two unseen families | On [fresh assessment](persistent/implications/results/assessment/summary.json), the same program saved 16.24% on 32 directed Hamiltonian routes and 22.48% on 32 marked trees versus the cheapest tested direct alternative on each input. Both passed independently. |
| Verify applicability and final claims | Every certified result passed a separate optimality search. Of 96,768 projected bounds, 52,057 weakened. Blindly reusing the original prices gave 57 wrong optima among 64 negative controls. |
| Limits and counterexamples | [Retaining tables](persistent/implications/results/stress.json) reduced the savings to 0.36% and 11.29% on the first traversal. All later queries tied once fully cached. On [new schedules](persistent/implications/CALENDAR.md), the learned procedure used 30.33% more work than the cheapest cached alternative per question. |

This establishes useful cross-structure generalization for a fresh solver through a shared path representation. Learning costs remain unrecovered. The mechanism does not choose its own target representation or show that the two causal discovery improvements recur in a new domain.

### 4. Discovery costs consume the gains

**Build.** Track what each method costs to propose, prove, serialize, load, select and apply. Include failed attempts, discarded candidates and downstream effects of memory. Estimate available savings before fitting.

**Exit test.** At a workload fixed in advance, recover all learning costs and beat the strongest equal-budget alternative without losing verified outcomes. For comparable work studies keep the existing 5% screening threshold and report elapsed time separately. For new-discovery coverage, specify the comparable quality and cost criterion before the run.

**Closed Loop 7G decision.** The [locked workload](persistent/frontier/PROTOCOL.md) specified 192 successive edge restrictions on each graph. The solver learns a [conditional minimum over route prefixes](persistent/frontier/THEOREM.md). This test begins from empty memory on each graph. It covers the cost of learning these new bounds during search. It does not establish repayment for the separate 7E or 7F programs.

| Check | Result |
| --- | --- |
| Before fitting | [Controls only](persistent/frontier/results/preflight/summary.json) left at least 34.02% and 35.14% optimistic room. Eight [development networks](persistent/frontier/results/development/summary.json) passed before assessment. |
| Economic exit | On [24 new networks](persistent/frontier/results/assessment/summary.json), total work fell 13.55% mixed and 13.89% grouped against the best of 13 alternatives. Paired 97.5% intervals were 9.93–15.36% and 10.58–15.71%. Every method delivered all 4,608 verified answers per order. |
| Causal check | [Withdrawing unfinished proofs](persistent/frontier/results/audit.json) halfway through while keeping solved routes hurt all 24 networks on each order. Restoring them saved 2.77% and 2.53% over withdrawal, including checkpoint costs. |
| Limits | Original elapsed savings of 2.07% and 4.85% had intervals crossing zero. A [repeat](persistent/frontier/results/timing.json) on the same tasks saved 6.11% and 7.69% against the best catalogue. [Uniform closures](persistent/frontier/results/uniform/summary.json) cost 0.30% more elapsed time on grouped questions. |

The four results so far come from separate studies. Reproducing language growth, causal discovery gains, transfer and full cost recovery together in one autonomous run remains open.

### 5. Researchers still choose the next problem

**Build.** Let the engine identify limitations in its own receipts, propose research questions, estimate their value, allocate a bounded budget and decide when to change direction.

**Exit test.** Run successive research cycles without a person supplying the next target, method or curriculum. Compare discoveries on independently defined evaluations against fixed and randomized research agendas. Preserve reasons for rejected directions. The engine cannot rewrite its evaluator or declare its own success.

**Closed Loop 7H decision.** The [protocol](persistent/agenda/PROTOCOL.md) fixed a parallel proof problem and an independent grading procedure. The engine chose its own research questions, proof programs and experiment allocations from observations of delayed inferences. It completed ten cycles on each of 192 new theories.

| Check | Evidence |
| --- | --- |
| Identify limitations and propose hypotheses | The [research procedure](persistent/agenda/research.py) locates late premises. In 131 runs a chosen question was absent at the outset. In the [worked example](persistent/agenda/THEOREM.md), the first new law became the next objective. |
| Estimate value, budget trials and change direction | The [investigator](persistent/agenda/engine.py) ran 6,356 of 11,520 available probes and changed its forecast choice 990 times. The [journals](persistent/agenda/results/assessment/journal.jsonl.gz) preserve reasons for all 75,743 unselected question occurrences. |
| Independent testing against fixed and randomized agendas | The [examiner](persistent/agenda/review.py) checked inert proofs and graded new boards drawn after the [seal](persistent/agenda/results/assessment/seal.json). On [assessment](persistent/agenda/results/assessment/summary.json) the gain over the strongest control was 28.76% on binary laws and 16.78% on mixed laws. That control committed to topics while continuing to invent methods. |
| Reproduction and limits | The [audit](persistent/agenda/results/audit.json) checked the chosen bottlenecks, every final ground implication and interrupted journals. A simpler autonomous agenda nearly tied. [Four sequential primitive steps](persistent/agenda/results/stress.json) proved more than two with the learned library. |

The engine chose what to investigate inside a supplied mathematical field. The result covers consequences within a depth limit. Combining the five bounded results in one autonomous system and sustaining gains across fields remain open.

### 6. Narrow mathematical environments

**Build.** Add problems with increasing complexity and independent verification. Expose a common interface for definitions, hypotheses, proofs and costs. Keep a record of every domain-specific service supplied by the researcher.

**Exit test.** Demonstrate improvement on fresh, increasingly difficult families and transfer a learned research method into another mathematical environment. Recheck headroom as difficulty rises. Expanding a finite catalogue alone cannot establish sustained progress.

**Exit audit, 14 December 2026.** [Closed Loop 7I](persistent/exchange/README.md) passed the [frozen protocol](persistent/exchange/PROTOCOL.md) after [unsuccessful pilots](persistent/exchange/pilots/README.md) in local repair, scheduling and cost forecasting.

| Requirement | Evidence |
| --- | --- |
| Shared definitions, hypotheses, proofs and costs | [Two adapters](persistent/exchange/domains.py) translate original problems to lists and excluded pairs. The [protocol](persistent/exchange/PROTOCOL.md) identifies the supplied mathematical services. A [separate verifier](persistent/exchange/review.cpp) replays each split using the original equations. |
| Fresh problems and rising difficulty | The [screen](persistent/exchange/results/screen/summary.json) found room at every level. On [assessment](persistent/exchange/results/assessment/summary.json) the best fixed typical cost rose from 17.02 to 34.97 nodes for graphs and from 18.13 to 34.59 for the field. All six adjusted intervals favored the learned rule. |
| Transfer a learned research decision | One [method](persistent/exchange/results/training/method.json) trained on 512 graphs reduced typical proof size by 9.30% on new graphs and 7.82% on point counts over the field of seven elements. [Removal and restoration](persistent/exchange/results/audit.json) reproduced all 6,144 paired proofs. Every target instance rules out simple color renaming. |
| Limits and strongest counterexample | The [largest reversal](persistent/exchange/THEOREM.md) cost 4,169 extra nodes. Total work rose 1.57% at the last graph level. Training charged 12,151,109 nodes for an assessment saving of 8,100. Both fields use a human-supplied binary constraint interface. |

## Integrated test and remaining limits

**14 December 2026.** [Study 9](persistent/integrated/README.md) passed the [bounded test](persistent/integrated/PROTOCOL.md) for two successive discovery gains, matched opportunity, independent checking, transfer and total cost. It brings the six capabilities into one product language. Each run starts with six primitive symbols and automatically learns how to group them. Earlier demonstrations used separate engines.

| Capability | Integrated evidence and limit |
| --- | --- |
| Extend the language | [New instructions](persistent/integrated/THEOREM.md) consume primitives or earlier verified operations. The researcher chose the associative law, grammar and arity. |
| Improve the next discovery twice | The full chain met all budgets in 313 of 320 runs. Both withdrawals and both observation-only interventions missed every strict successor target. Greedy reached the weaker 5%-only goal as often as the learner. |
| Generalize and transfer | The same frozen methods improved new graph and matrix deployments in both directions. The two algebras shared an ordering law. Unstructured letters lost. |
| Repay discovery | Research plus four deployments saved 42.46% and 43.47% against greedy. [Induction alone](persistent/integrated/results/stress.json) was cheaper than trying both recursive proposals. |
| Choose research questions | The [investigator](persistent/integrated/engine.py) selected and tested its own hypotheses in six cycles without edits. Humans supplied practice distributions, allowed actions and horizons. |
| Work across environments | The [audit](persistent/integrated/results/audit.json) checked 16,625 distinct certificates against raw products. The study independently repeated the comparison on a different generator. Both contain planted hierarchies. |

**Still open.** Total cost rose after cycle three. The system needs to recognize when to stop, discard a tool, change its proposal strategy or leave an exhausted family. Compare against simpler recursive methods, allow changing structure, and charge all exploratory work. Keep the reserved assessment templates sealed. No finite run establishes indefinite progress.
