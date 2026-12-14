# Recursive mathematical self-improvement

**Riemann Encabulator 2 research roadmap**

14 December 2026, updated after Study 9

Our goal is a system that uses its own mathematical discoveries to improve how it makes future discoveries. The system must be able to repeat this cycle without a researcher designing the next method for it.

## What would count as success?

Start with a mathematical result A that the system discovers. Show that using A helps it discover a reusable method B. Then show that using B helps it discover a further method C. Give C to a fresh solver and measure its advantage on unseen problems. Save enough evidence to replay the chain with either A or B removed.

A proof establishes that a result is correct. A controlled comparison establishes whether it helped the next discovery. We need both at each step. Two successive improvements would demonstrate bounded recursion in the tested domain. Sustained improvement, acceleration and transfer to other fields each need further evidence.

## Current decision

[Study 9](persistent/integrated/README.md) integrated the [six bounded capabilities](BLOCKERS.md) in one repeated-product experiment. In 313 of 320 paired histories, two changes to the research representation led to successors meeting strict operation budgets. The method transferred in both directions between linear operators and graph paths. The [worked proof](persistent/integrated/THEOREM.md) shows how a new instruction changes the next hypothesis. These tasks contain deliberately repeated structure.

**Next priority is learning when to continue.** On the tested workload, stopping after three cycles was cheaper than continuing to six. Try one online investigator with the option to stop, retire instructions, switch research directions and adapt to changing structure. Compare with each single recursive proposer, fixed stopping times, direct evaluation and greedy optimization. Give them the same opportunities. Charge every exploratory step and withhold future demand. Preserve the polynomial reserve. The open question is whether the system can sustain net improvement without a supplied recurring hierarchy.

[Study 7](scaling/README.md) established the benchmark without meeting its scaling criterion. [Study 8](library/README.md) completed the library and intervention. Growth helped the original bank, but removing the selected tool improved the useful-run rate. Two gate substitutions could reach none of the 28 transfer pairs even after relaxing intermediate verification. The [general proof from run 0](library/THEOREM.md) is a separate mathematical result.

[Study 8B](routing/README.md) added composition and tested whether the system learned when to use it. The learned choice helped relative to removing it, but a hand-written choice did better. At 25 slots, trying matching compositions first and filling with gates solved 92.21% of six-bit episodes and 81.34% of seven-bit episodes. The [allocation check](routing/ceiling.json) showed that conditional allocation had no opportunity to beat this fixed rule at the default training order.

[Study 8C](ranking/README.md) limited the solver to three tool proposals. Feedback beat every matched control on the six-bit bank. It lost to the combined order on the original seven-bit transfer test. A separate [finite calculation](ranking/BOUND.md) found that a policy fitted on the full seven-bit bank could solve 167 of 224 pairs, against 140 for the best fixed triple. The remaining challenge is to transfer that capability without fitting on the test problems.

[Study 8D](structural/README.md) ranked each proposal by its mathematical properties and used feedback from failed checks. Across 1,024 paired runs, this beat the older positional tree and combined order on the three full panels. All 162,696 reordered lists produced the same decisions. But masking feedback improved two-gate solves from 20.42% to 21.31%. On the 34 pairs absent at six bits the combined order won 62.71% to 52.38%. The learned method cleared 25 of 32 required comparisons.

[Study 8E](constraints/README.md) learned which two tests to combine from 32 supplied mathematical checks. On the 12 reserved eight-bit pairs the learned tool solved 95.09% of attempts, versus 53.08% after removal. It cleared 22 of 28 comparisons. Every learned program, the [8D rule](structural/OBSTRUCTION.md) and the complete set of checks rejected the same 76 transfer compositions. A [separate calculation](constraints/THEOREM.md) found a unique three-test minimum for matching the full set on the entire eight-bit catalogue. The measured benefit established the value of screening compositions. The extra benefit of learning which checks to retain remains unresolved.

[Study 8F](economy/README.md) derived rejection tests by identifying intermediate bits that separate incompatible words. It counted discovery, tuning and application separately. The learner improved coverage at three verification calls, but passed only two of 28 compute comparisons. On the eleven-bit transfer panel, the learned program solved 19.42% within the work budget, versus 45.18% for the compact 8E rule. Even without the cost of learning, it reached only 20.48%. A [finite calculation](economy/THEOREM.md) found 50 invalid compositions that needed a longer output window than the 8E bound.

[Study 8G](selection/README.md) let the solver choose between immediate verification, fixed checks and newly derived proofs for groups that share a map. It passed 9 of 64 comparisons. Under the ten-bit work budget, the new tests added 1.64 percentage points on the first sweep and lost 0.01 points over both sweeps. The [post-run proof](selection/BOUND.md) found nine comparisons that even a perfect selector could not pass. It also identified 423 visits where the solver had learned a check capable of ruling out a ten-bit candidate that passed compact. The chooser used that extra capability zero times.

[Study 8H](residual/README.md) learned which intermediate words to check after compact screening. Across 256 runs with twelve sweeps each, it passed 10 of 24 comparisons. The new checks saved 3.96% of compact's work on held problems and 1.97% on a narrow eleven-bit transfer panel. The strongest fixed rule cost less. A [post-run calculation](residual/THEOREM.md) derived the least complete ten-bit limits and showed why the transfer panel could never repay training against that rule.

[Study 8H-A](certificates/README.md) gave the solver a persistent proof library. Reusing the update identity saved 23.93% of search time at ten bits and 30.57% at eleven bits. All twelve comparisons passed with identical decisions. Including library construction once left a 13.50% saving against direct verification across the workload. A [second composition](certificates/THEOREM.md) used a reloaded ten-bit result to prove a twelve-bit result. The researchers supplied the rule used in both steps.

[Study 8H-A2](depth/README.md) reached six composition steps under the main budget. A separate search reached ten steps and width 34. With the 512 starting maps and the current rule, all 220 attainable directed pairs had appeared by generation two. Only six of those exceeded the single-composition baseline. A [proof of saturation](depth/THEOREM.md) shows why more depth cannot reach 237 → 4. Trying the whole three-map construction directly reached it and all six extra pairs.

[Study 8H-B](conjectures/README.md) used development counterexamples and abstract graph countermodels to generate 30 minimal word conditions. The certified program retained all 1,754 valid assessment paths. It recovered 390 blocked by strict composition. With equal work budgets it solved 13,498 assignments against 6,169 for direct construction. The empirical selector tied it and a fixed ordering solved 13,545. The full unproved set of word claims would have discarded 1,143 valid paths. The complete certified set discarded none. A [separate proof](conjectures/THEOREM.md) shows that any three-map gain over strict admission has the same source and target symmetry families as its first leaf.

[Study 8H-C](operations/README.md) compiled earlier proof obligations into checks on four-map chains. Partial composition reaches 36 → 200 and 72 → 200, two family relations beyond strict composition at every depth on the 7,025-map bank. Direct construction also reaches both. The empirical search selected the same program. Withdrawing its proof activated a fixed order that solved 384 transfer assignments against 338 for the learned program. Restoration reproduced the original trace. Only three of 217 transfer tasks had solutions. A [separate census and proof](operations/THEOREM.md) found 398 distinct target statements and a minimum library of 30 saved three-map results for reconstructing them with one ordinary join.

The [three-round draft](loop/PROTOCOL.md) proposed one language that can admit its own results as inputs to the next search. An [independent review](loop_review/README.md) found that only 14 source families could supply the 16 disjoint slots required by the two later development and calibration stages at the pilot widths. The best fixed order saves just 0.27% over greedy at five leaves.

[Closed loop 1](integrals/README.md) moved the feasibility test to polynomial first integrals. A registry can now combine earlier term selectors in the same language. On 200 public systems, 170 had verified solutions. A fixed rule solved all 170 within budget. None of 446 possible chains cleared both links. A [finite proof](integrals/THEOREM.md) shows that even unrestricted expression depth gives at most 0.00% savings on development group two and 3.73% on group three, below the required 5%. The experiment stopped before fitting. Four assessment templates remain reserved.

[Closed Loop 2](deductions/README.md) composed algebraic deductions on 200 fresh public fields. Every positive case required a three-variable term and had a unique bounded answer up to scale and constants. The fixed zero and ratio rule resolved all 200 systems and reached the budget ceiling on both third panels. None of 1,708 chains delivered two improvements. A [post-pilot bound](deductions/THEOREM.md) put the most recoverable work over 100 final calibration sweeps at 2,186,900 even with free selection and arbitrary depth. Scoring the first generation alone cost 4,300,369. The pilot stopped before training and the assessment reserve remains sealed.

[Closed Loop 3](loop3/README.md) exercised the [persistent engine](persistent/README.md) through six public generations. It learned 29 methods. Seven combined two prior discoveries. Removing either tested ancestor and rebuilding did not hurt performance. Allowing reuse cost 0.10% more on calibration than restricting proposals to primitive parents. Sampling saved 79.91% of discovery work relative to using all development fields. A [depth calculation](loop3/THEOREM.md) found three methods that needed three tests to reproduce their decisions. The third calibration panel offered only 1.13% additional savings over a single decision even at unlimited depth.

[Closed Loop 4](persistent/reductions/README.md) mined actual elimination traces and synthesized 16 operations with symbolic proofs. The engine rediscovered [signed maximal minors](persistent/reductions/THEOREM.md) for small sparse blocks. Eight operations combined two learned parents. On 240 fresh fields the full library enabled 786 additional eliminations, against 177 with its first formula. Direct cancellation enabled 830. The learned library used 1.65% more execution work than direct cancellation. Withdrawing either tested parent changed the next search. Both parents were rediscovered and both rebuilt libraries recovered 786 eliminations.

[Closed Loop 5](persistent/scheduling/README.md) found that even perfect free choice among the recorded Loop 4 prefixes could repay less than half of discovery over fifty sweeps. We moved the two-row identity into sparse elimination and let the engine store, verify and repair pivot plans. On 240 fresh fields it solved all 192 positives within budget. Reuse saved 27.82% of work against starting from scratch. Feedback saved 1.29% against the best fixed rule and lost in grouped order. Direct elimination with the same scheduler matched every receipt. In the [longest audited chain](persistent/scheduling/THEOREM.md), each of three ancestors reduced the cost of the last case but raised total cost. Six of fourteen repaired admissions helped overall.

[Closed Loop 6](persistent/guards/README.md) established a bound below 5% on free detection using dependencies involving at most twelve equations on the old streams. The new solver keeps independent pivots and finds replacement equations from failed polynomial identities. On 240 fresh fields, this saved 22.34% of mixed work and 22.36% of grouped work against restarting. Remembering the replacements saved another 0.24%. All 20 uses per order stayed within the source template. The learned early guards cost more than checking on demand. An [eight-case chain](persistent/guards/THEOREM.md) also appeared with the prior solver. Removing its first ancestor reduced total work.

[Closed Loop 7](persistent/language/README.md) tested a growing instruction vocabulary and an editable selector on this fork's cellular-automaton solver. In 256 paired runs the selector changed 812 times. It scored 754 of 2,560 held-out statements against 766 with a fixed selector. Variable-length search without a library led with 852. A [practice-only diagnostic](persistent/language/results/opportunity.json) found that maximizing immediate hits recovered only five of the 391 extra hits attainable with perfect knowledge of the next generation.

[Closed Loop 7B](persistent/credit/README.md) taught the selector to value verified descendants relative to a copied span. In 192 paired development runs, the full solver scored 364 of 1,152 against 367 for both ordinary search and the fixed rule with reinvestment. The editable selector scored 344. Across 827 deployments, the named blocks beat matched copies by 195 hits. A [withdrawal analysis](persistent/credit/results/withdrawals.json) found that ordinary mutations still earned 296 more hits. The [additional outside substitution](persistent/credit/results/edits.json) accounted for 386 lost hits on these exact inputs. Assessment stayed sealed.

[Closed Loop 7C](persistent/insertion/README.md) compared each learned insertion with the exact ordinary mutation it would displace. Even a perfect chooser for the penultimate generation on the fixed histories offered only 2.32% more efficiency. The screen stopped before training.

[Closed Loop 7D](persistent/observables/README.md) gave the engine polynomial maps and differential equations. It inferred new coordinates from the equations, derived action laws in those coordinates and repeated the process. On fresh assessment it proved 72 of 72 invariants against one for three direct searches combined. Removing either learned level stopped all 24 coupled solves under the original cap. A specialist supplied with the latent structure matched the full coverage more cheaply. [The proof](persistent/observables/THEOREM.md) gives an example of reuse in the same interpreter.

[Closed Loop 7E](persistent/envelopes/README.md) learned conditional move rules that improve discovery of the next such rules. In 64 paired assessment runs, removing A reduced on-budget discoveries of B from 56 to three. Removing B reduced discoveries of C from 58 to 35. C saved 7.62% over B on fresh questions. The effect weakened at longer horizons. Study 9 subsequently added a conventional optimizer and a separate replication in a new product language.

[Closed Loop 7F](persistent/implications/README.md) learned explicit conditions for using earlier proofs. On fresh graphs and trees it saved 16.24% and 22.48% of work respectively. Blind reuse gave 57 wrong answers. A direct solver with a complete cache tied every time. When travel schedules changed, cheaper short-window procedures often won. This study tested the resulting rules across structures. Replicating the whole recursive chain across structures remains open.

[Closed Loop 7G](persistent/frontier/README.md) learned conditional lower bounds during exact route search. With learning, verification and reloading billed, total work fell 13.55% and 13.89% against the cheapest of 13 alternatives on two orders of 4,608 questions. Removing the pending proofs at the midpoint hurt every network. The original time differences were uncertain. Grouped uniform restrictions lost on elapsed time. The workload and refinement procedure came from a researcher.

[Closed Loop 7H](persistent/agenda/README.md) ran ten autonomous research cycles on each of 192 new theories of lattice growth. It diagnosed delayed proofs, proposed replacements, allocated experiments and published checked rules. With two inference layers on larger boards it proved 28.76% and 16.78% more new implications than the strongest fixed or randomized control. A simpler autonomous agenda nearly tied. Four layers of the original laws proved more. The mathematical field and the research operators remained human choices.

[Closed Loop 7I](persistent/exchange/README.md) trained one branching method on 512 graphs, froze it and transferred it to exact finite-field point counts. Against 15 fixed rules it reduced typical proof size by 9.30% on fresh graphs and 7.82% on fresh field problems. Difficulty increased and headroom remained at all six levels. Both adapters were supplied. The largest graph level cost 1.57% more in total. Practice work exceeded the 8,100 nodes saved in assessment.

The [Study 9 decision](persistent/integrated/results/decision.json) records both independent families. The [stress test](persistent/integrated/results/stress.json) shows where the gains stop paying for themselves.

**Later, test transfer across different polynomial templates.** Measure the cost of repeated algebra in derivative verification and substitution on the Loop 6 receipts. Full derivative checks in the primary mixed run cost 301,297 units. Test whether two fields with different supports share smaller computations whose outputs can feed the same interpreter. Count each reusable product or sum once and bound what could be saved after matching, checking and storage. Keep the original exact identity and negative rank checks as the independent reference.

Use fixed recovery without memory and an equally optimized direct implementation with shared arithmetic as controls. For the main transfer test, prevent a method from drawing credit for use on another coefficient variant of its source template. Withhold each ancestor, rebuild later admissions and restore the original run. If the best attainable margin on either order is below 5%, change the mathematical workload before training.

Before fitting, require room for a useful successor on both development and calibration at each link. Include synthesis, verification and all expanded calls. Only then run three rounds from one frozen interpreter, rebuild downstream searches after withdrawing each parent, restore them and check the final method in a fresh solver. Keep the original assessment reserve sealed until that decision.

### Deferred studies

**Study 8I should test whether a solver can use earlier proofs to replace expensive steps in compact screening.** Let it synthesize a cheaper order of checks from development traces, reuse intermediate word sets and stop building tables once a failure is proved. Compare with compact, the fixed bounded path rule, the smaller 8H rule and the strongest fixed ordering on development data. Remove and restore the earlier proof information to isolate its contribution.

Before fitting, measure the available savings against every fixed control. Check that the transfer generator supplies several independent source families and enough tasks to amortize learning without inspecting assessment outcomes. Freeze the generator and the cost decision. Require identical verified answers, audit all rejections and charge training, first use and repeated use. Only repeatable work and time savings over the strongest fixed method would justify attempting the next discovery cycle.

Use a separate feasibility bank to check how many source families actually have solutions and whether a fixed rule already reaches every available solution within budget. In 8H-C the fixed fallback reached the ceiling. Keep its nested checks as a control wherever the construction applies. For a later library-selection test, predict which intermediates to save before observing their descendants. Keep the [30-result minimum](operations/results/cover.json) as a hindsight comparison on the known bank and reserve unseen targets for evaluation.

**Studies 8J and 8K should test how the system chooses what to learn.** First compare a curriculum of problems the solver generates from its own failures with a fixed curriculum. Then compare competing lines of discovery under equal total budgets. Save ancestry and evaluate their descendants on the same untouched tasks. Advance to Study 9 only when a discovered method has made a further discovery measurably easier.

The original milestone plans follow.

## Studies 7–9

| Study | Question | What we will deliver |
| --- | --- | --- |
| 7. Search difficulty | When does memory help the editor choose better experiments? | A benchmark that separates problem width, search budget and starting solver quality. |
| 8. Mathematical tools | Can a verified discovery change which tools the system can build next? | An executable library with derivations and a test that removes and restores a learned tool. |
| 9. Recursive improvement | Can the system improve the way it discovers its next method? | A replayable chain of successive improvements, or evidence identifying where the chain breaks. |

## What the fork has established

[Studies 1–3](README.md) found no clear recursive advantage. [Study 4](codes/README.md) found that learned operators raised expected coverage by 0.708 percentage points over frozen editors. Direct self-application remained uncertain. In [Study 5](discovery/README.md), an equally trained fixed editor matched the self-editing solver.

In [Study 6C](memory/README.md), updating the training shortlist raised the solve rate from 21.038% to 21.185% versus freezing its scores over 1,024 runs. The editor missed one of seven required comparisons. The [eight-ring certificate](THEOREM.md) and [shared recoding theorem](codes/THEOREM.md) stand on their own. We have yet to demonstrate the full cycle.

## Study 7. When does adaptive search help?

**First milestone.** Build a small, reproducible test that varies problem width and search budget independently. A solver searches for a Boolean encoding that makes two cellular automata agree after each update. The editor chooses which changes to that solver are worth testing.

### Why start here?

Study 6C gave four-bit problems 96 attempts and five-bit problems 256. The two sets also contained different rule pairs. An exploratory rerun kept the [archived solver selections](memory/replication/holdout.json.gz) fixed and tested the 89 rule pairs shared by both sets. Each run used only eligible held-out families, with four fresh random seeds per pair shared across conditions.

| Encoding width | 96 attempts | 256 attempts |
| --- | ---: | ---: |
| Four bits | +0.061 | −0.053 |
| Five bits | +0.077 | +0.281 |

*Values are solve-rate differences in percentage points for the updated shortlist versus selection for diversity across the full training history. Both four-bit intervals included zero. This exploratory comparison reused the 1,024 runs and used unadjusted 95% paired intervals.*

### Build and test

1. **Reproduce the baseline.** Pin the Linux environment. Run the fork tests and the 6C archive audit in continuous integration against the original revision. Keep the hashed sources intact. Use explicit package imports in the new study.
2. **Extend the evaluator.** Add six-bit support to the [native solver](discovery/machine.cpp). It must handle 63 free bits and 256 local inputs. Compare its scores with the [independent interpreter](discovery/independent.py) and check every winning encoding with the [scalar verifier](codes/truth.py).
3. **Separate the variables.** Cross widths four, five and six with both budgets. Use shared rule pairs where available and report unmatched families separately. Compare random starting programs with strong, hand-tuned starting programs. Keep training, calibration and final test families disjoint.
4. **Run a fresh test.** Compare updated, frozen-score, diversity-only and random collection with the same training allowance. Keep the hand-written whole solver as a separate reference. Reserve an independently generated problem set for transfer.

### Decision

At each budget, compare the editor’s advantage over diversity at six bits with its advantage at four. Require adjusted intervals above zero for both the six-bit advantage and the increase from four bits. Report five bits as an intermediate check. If six-bit pilots rarely succeed, add a longer budget at every width before locking the test. A null result still gives Study 8 a usable benchmark.

## Study 8. Turn discoveries into mathematical tools

**Second milestone.** Give the editor a library it can extend. A useful entry must describe a mathematical operation, when it applies, how to execute it and how to check its output. The system must be able to use that entry to construct another tool.

### A concrete first case

Suppose one discovered encoding maps rule R to rule S and another maps S to T. Applying the two encodings in sequence gives a candidate map from R to T. The intermediate rule tells the search which pieces fit together. The checker must still verify the composite, including its endpoint dependence and coverage of all eight output neighborhoods.

Start with this hand-written composition rule as a control. Let the system propose its own reusable constructions from verified examples, such as a restriction on admissible prefixes that generates fewer invalid candidates. Record who supplied each rule. Only machine-derived additions count toward the recursive result.

### What the library must retain

| Record | Purpose |
| --- | --- |
| Statement and conditions | Specify the transformation, allowed inputs and exact claim. A claim outside its checked scope stays provisional. |
| Construction and proof | Store executable steps, parent identifiers, a witness or proof, and the independent checker version. |
| Cost and later use | Log construction cost, failed proposals and which later discoveries used the entry. Retire unhelpful entries from search while preserving their history. |

### Test whether reuse matters

Compare a growing library with a frozen starting library, a size-matched library of random valid tools and search with memory alone. Give each the same evaluation budget. Count the primitive operations inside stored routines and charge the cost of constructing the library.

Choose the tool to investigate using development data. Replay from the checkpoint before its first use, block that tool, refill its search opportunities and rerun downstream discovery. Restore it and replay again. Score fresh problems with saved answers cleared.

### Decision

Score the fraction of runs that discover a verified new tool which improves a fresh solver by the agreed minimum on unseen tasks. Advance to Study 9 if the growing library beats the controls on this measure and removing the selected tool reduces it. If only the original tasks improve, retain the tool as a solver optimization and investigate why it failed to transfer.

## Study 9. Improve the discovery process itself

**Completed under the [frozen protocol](persistent/integrated/PROTOCOL.md).** All twelve primary comparisons passed. The strongest same-parent competitor was greedy optimization. The advantage concerns large reductions in the cost of verified ordered products. With only a 5% improvement requirement greedy also succeeded every time. See the [results and limitations](persistent/integrated/README.md).

**Third milestone.** Let the system use a verified mathematical result to change how it chooses the next experiment. For example, a discovered constraint on valid encodings could guide which conjectures to test. The revised procedure must then help the system discover a further improvement to that procedure.

### The decisive experiment

1. **Start three branches from one checkpoint.** All can propose and score the same kinds of revisions at equal cost. The first uses its best revision to search for the next one. The second keeps searching with the original procedure while retaining its results. The third uses a conventional optimizer.
2. **Require a second improvement.** Give each branch a fresh development set. Let its current procedure search for a better successor. Repeat on another disjoint set. Transfer only the learned methods and their verified dependencies. Record every human intervention.
3. **Measure each link.** At each round, compare the fraction of runs that discover a useful successor, using Study 8’s fresh-solver test. Repeat with each inherited improvement removed in turn. Rebuild descendants after each removal.
4. **Replicate independently.** Freeze the resulting methods, draw a new evaluation seed and test on a separately constructed family. Have a second implementation check the witnesses and a separate runner reproduce the result.

### How we will judge the result

Claim bounded recursive mathematical self-improvement only if two successive machine-generated changes each improve the next discovery step over the matched controls, the resulting method helps fresh solvers, and the removal tests support both links. If a link fails, report the strongest supported result and the first failed comparison.

### Rules for every study

**Before evaluation**, use pilots to set a minimum useful effect, sample size and compute budget. Publish the primary comparisons, treatment of multiple tests and stopping rule in the study protocol. Freeze training before drawing test seeds. These design choices remain open until each protocol is locked.

**During evaluation**, keep the verifier, scoring rule, budget enforcement and hidden tests outside the editable system. Resample whole paired runs. Report exact successes, elapsed time, CPU cost and failed comparisons. Preserve seeds, source hashes, checkpoints and witnesses in a replayable archive.

**Beyond Study 9**, test longer chains and transfer between mathematical domains. Measure whether each additional cycle produces more verified capability per unit of compute. Reserve claims of acceleration for a replicated increase in that rate.
