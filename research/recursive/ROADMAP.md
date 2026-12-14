# Recursive mathematical self-improvement

**Research roadmap · 14 December 2026 · Studies 10–14 · Proposed, no assessment underway**

[Study index](README.md) · [Study 9 evidence](persistent/integrated/README.md) · [Original six blockers](BLOCKERS.md) · [Roadmap through Study 9](ROADMAP-STUDIES-1-9.md)

**Our goal is a system that can repeatedly improve the way it discovers mathematics.** It should pose questions, prove useful results, change the algorithms that generated them and use those changes to invent still better algorithms. Eventually it should do this across unfamiliar fields without us designing each next step.

**The next decision is whether learned methods save enough work to solve more problems chosen by someone else.** Start with a public feasibility study. Hold the discovery procedure fixed across generations. If we cannot measure a useful advantage over ordinary proof search on outside problems, building a more elaborate self-editor would leave us guessing what it improved.

| Study | Question | Evidence required to advance |
| --- | --- | --- |
| [10](#10-external-mathematics) | Does reuse pay on outside problems? | More verified proofs at equal total cost than strong fixed and memory controls. |
| [11](#11-inventing-search-algorithms) | Can it invent a better way to search? | An executable algorithm change beats the same growing library with a fixed inventor. |
| [12](#12-improving-the-inventor-twice) | Does the better inventor produce a better successor? | Two causal links survive code removal, restoration, knowledge swaps and an outside rerun. |
| [13](#13-a-new-mathematical-result) | Can it contribute something new? | A machine-originated, useful result survives formal checking and independent novelty review. |
| [14](#14-sustained-autonomous-research) | Can the process keep working after conditions change? | Sustained gains across fresh waves and fields, with a measured horizon and independent replication. |

These are decisions in order of dependency. Each row can end in a negative result. Protocols, budgets and effect sizes still need to be fixed before their respective assessments.

## What we can defend today

At [commit a72a728](https://github.com/kkingsbe/Riemann-Encabulator-2/commit/a72a728d60684a6b6a736e1070276b7aa9b0cbd3), the engine can save a verified operation, use it in further investigation, and replay history with that operation removed. A [worked example](persistent/integrated/THEOREM.md) grows from four to eleven to forty letters. All three operations have the same format. [Study 9](persistent/integrated/README.md) completed two successor steps under strict budgets in **313 of 320** histories. This is bounded recursive reuse of representations.

| What qualified the result | What changes in the next phase |
| --- | --- |
| We supplied both generators, four levels of repetition and a shared algebraic law. Greedy search also passed every link at a simple 5% improvement threshold. | Use outside problem collections, report the full eligible population and lock one primary comparison before opening assessment. |
| Research plus four deployments cost 42.46% and 43.47% less modeled work than greedy. [Induction alone](persistent/integrated/results/stress.json) cost 12.42% and 7.26% less than the combined investigator. Total cost rose after cycle three. | Include the strongest simple alternative and charge every failed search. Test the value of continuing from each checkpoint. |
| The system could change its vocabulary. We wrote both search algorithms. An [earlier editable selector](persistent/language/README.md) solved 754 held-out statements against 766 with a fixed selector. | Separate the algorithm from the knowledge it can use. Test both in isolation and together. |
| Our [audit](persistent/integrated/results/audit.json) and [alternate runner](persistent/integrated/replicate.py) checked our own results. All work was local. | Distinguish outside problems, independent checking, independent replication and novelty review. Each answers a different question. |

Keep the persistent journal, proof receipts, forks and replay. Keep the product examples as regression tests. Leave the reserved polynomial assessment families sealed. A cheaper screening rule or a new curriculum can enter the comparison as a control if it addresses a measured bottleneck.

## 10. External mathematics

**First deliverable — a feasibility report, including a decision to stop if necessary.** Use the [miniF2F benchmark](https://arxiv.org/abs/2109.00110) as the first candidate. Start with [the validation partition](https://github.com/yangky11/miniF2F-lean4/tree/main/MiniF2F) of the [Lean 4 port](https://github.com/yangky11/miniF2F-lean4). Its maintainer flags irregular maintenance. Pin a working revision, toolchain and dependencies. The public test partition stays out of development. Public availability means prior exposure is possible, so an outside custodian will also need to supply or hold fresh tasks for a blind check.

1. **Define the population before running search.** Record sources, allowed imports, missing declarations, duplicate families, prior exposure and exclusions. Include hard and unsolved problems. Group close variants together. Separate development, assessment and future replication. Record everything a human supplied to translate a task.
2. **Build the smallest bridge.** Give each arm the same goal and allowed premises. Record attempted proof steps and their costs. Extend the journal to store checked lemmas and replayable combinations of proof steps. The human-written bridge may expose proof actions. It may never encode individual solutions. The current product solver has no demonstrated ability to solve these goals.
3. **Make false successes fail.** In a clean environment check the original statement, allowed dependencies and proof of each claimed result. Reject placeholders, extra assumptions, access to reference proofs and changes to the target. Test the checker with deliberately invalid submissions before accepting any scores.
4. **Measure opportunity on validation only.** Run fixed tactic search, a tuned fixed portfolio, ordinary search with equivalent extra time, and a memory-only cache. Record overlap, cost curves and recurring proof steps. Compare the best single strategy to an oracle that picks a successful portfolio member per goal. This estimates opportunity within that portfolio only. Test whether reusable steps can actually recover enough search cost to matter.
5. **Make the go/no-go decision.** Before the pilot, cap development effort and specify the minimum worthwhile gain. If every arm solves almost nothing, the fixed portfolio saturates the set, or too few independent families remain to resolve that gain, publish the limitation and stop. Keep assessment closed. A new adapter or task source gets a new entry in the research record.

**Assessment only after feasibility.** Freeze the bridge, controls, thresholds, sample plan and evaluator. Compare a fixed inventor that learns reusable procedures with the best prespecified alternatives on unseen families. Run a second check on tasks hidden by an outside custodian. A public result alone earns a public benchmark claim. Advance on a material, uncertainty-qualified gain in both checks, with every credited proof verified. If caching explains the gain, report a memory result and stop here.

## 11. Inventing search algorithms

**Separate what the engine knows from what it does.** Save two independently loadable objects at every generation. Knowledge **K** contains definitions, proof certificates and reusable procedures. Method **M** is an executable program that decides what to try, how to combine observations into new rules, how to evaluate candidates internally and which edits to propose to M itself. A method can take an earlier method as input and emit a successor in exactly the same format. Reload the successor in a fresh process with no change to the interpreter.

| The engine may change | The experiment keeps fixed |
| --- | --- |
| Proposal generation, search control flow, decomposition, feature construction, internal ranking, invention of rule formats, abstraction and selection of future edits | Input statements, permitted axioms, proof checker, access to hidden tasks, external score, resource limits and the append-only evidence log |

Start with typed programs that can compose functions, branch, traverse a proof trace and define new data structures under a resource limit. Execute proposals in isolation. Reject invalid programs, meter failed attempts and allow rollback. A new score weight or a selection from a menu of existing strategies earns a tuning result. An algorithm claim requires a new executable procedure, a behavioral example and a replayable comparison with its predecessor.

**Example of what would qualify.** The engine observes that a recurring proof fails when two intermediate goals share a variable. It writes a procedure that detects the shared dependency and changes the order in which subgoals are considered. The procedure also changes how the engine mines later traces for abstractions. Giving it this procedure by hand would make it a baseline.

| Arm | What can improve during research |
| --- | --- |
| A · Fixed search | A strong tuned portfolio with a fixed vocabulary. |
| B · Program search | Variable-length programs without a persistent learned library. |
| C · Cumulative | The library grows. A fixed algorithm discovers and selects additions. |
| D · Recursive | The same library can grow. The engine can also rewrite the algorithm that discovers and selects additions. |

**Decisive test.** Start C and D with identical knowledge, code and budget. Let C spend D's editing allowance on ordinary search. Require D to beat C and the strongest other control, including ordinary mutation with selection and the simplest effective single strategy. Compare with tuning alone. Reinstall the discovered code with a common frozen library to check that an advantage travels with the procedure. If only the library helps, retain the library and record the algorithm claim as failed.

## 12. Improving the inventor twice

**A better solver can still be a poor inventor.** Test whether a method improves the production of its own successors. Start from M0 and let the engine generate M1, M2 and M3 without our editing its language, objective or training stream. Keep all trajectories, including those that never produce a valid successor.

**Trace the mathematics into the code.** At each link, record which machine-proved result or counterexample led to the edit, what changed in the algorithm, and which fresh proofs the successor enabled. In a separate fork, hide that mathematical finding from the editor while leaving it available to the solver. Test whether the edit or an equally useful alternative still emerges. If the code improves just as often, the evidence supports algorithm evolution alone. The claim that mathematics drove the improvement stays open.

1. **First link.** From a common knowledge checkpoint, give M1 and M0 equal budgets to invent a successor. Evaluate their selected children from scratch on fresh problems. Count a useful child only if it clears the locked gain over its own parent and a common reference. Compare the probability of producing such a child and the resulting proof yield.
2. **Second link.** Repeat with M2 versus M1 on a new wave for the production of M3. Use a separate sealed panel to evaluate the final descendant against a continuously trained C, ordinary evolution, the initial method and each frozen generation.
3. **Causal test at both links.** Fork immediately before the edit. Keep the library and replace only the changed procedure with its predecessor. Allow rediscovery for the same budget. Separately keep the procedure for solving but disable it during invention. Swap methods between old and new libraries, then restore the original method and replay the trace. Charge all search performed by each branch.
4. **Outside replication.** Give another team frozen code, a build recipe and the decision rule. They select fresh eligible tasks and random draws under the registered procedure, run the comparison themselves and report every outcome. Arrange this before opening the original assessment. An in-house reimplementation remains a reproducibility check.

**Advance** when both links materially improve successor production, removing the research change weakens each link, restoration reproduces the original behavior, final proof yield improves after all costs and the outside replication supports the conclusion. A single successful edit earns a one-generation result. An effect that requires carrying over the original answers earns a knowledge-dependent result.

## 13. A new mathematical result

Move from reproducing known answers to a question whose answer is unknown to the investigator. Have outside mathematicians identify an area and criteria for significance before the run. Let the engine generate the specific conjecture, search for counterexamples, revise it and prove or refute it. Preserve the origin of every definition, claim, hint and human intervention.

**Require three separate findings.**

- **Correctness.** An independent checker accepts the result from the advertised assumptions. A reviewer compares the formal and intended statements and rules out vacuous hypotheses.
- **Novelty.** Supply a dated prior-art search, close results and equivalent reformulations to independent specialists. Classify rediscovery, a new proof of a known result and evidence for a new mathematical result separately. An unresolved review leaves novelty open.
- **Usefulness.** Deploy the result in a second argument or use a counterexample to settle a substantive conjecture. Remove it and rerun discovery with matched resources to measure what depended on it.

A new theorem is a mathematical contribution. Linking it to recursive improvement also requires the Study 12 comparison against the frozen inventor. Report either finding independently if the other fails.

## 14. Sustained autonomous research

Run one persistent investigator through successive, independently supplied waves of problems. Precommit the number of waves, minimum duration, number of distinct fields, cost per wave and decision rule using earlier variance estimates. Include shifts in structure and a field withheld from all development. Give every arm identical tools for that field. Document the cost and content of any human-written adapter.

The investigator chooses questions, decides when to stop, retires costly methods, revisits failures and allocates its next budget. No mid-run coaching, rule patches or resets. At fixed checkpoints fork frozen copies. Compare continuing research with stopping there, spending the same budget directly on proofs, and continuing with a growing library under a fixed inventor. Use shared, hidden calibration tasks to distinguish a stronger investigator from an easier next wave. Never return their scores to the investigator.

**Report the observed horizon.** Show gains and losses by wave, the longest supported chain, cumulative cost, performance on old fields, and the first plateau or reversal. Require replicated late-wave gains over the strongest matched control and transfer to the withheld field. A plateau is a measured limit. Acceleration would require a separate replicated increase in the rate of improvement. No finite run establishes indefinite progress.

## How we will decide

**Primary outcome.** For each equal-budget run, count distinct eligible unseen statements with a checked proof or refutation, once per statement. Divide by the entire allocated research and deployment budget. A timeout, crash, rejected proof or abstention earns zero for that statement. This measures verified problem solving. Record new reusable methods, downstream uses and independently reviewed mathematical discoveries separately.

- **Cost.** Specify hardware, resource limits and conversion rates before assessment. Charge search, training, compilation, unsuccessful edits, checking, storage operations and deployment. Report actual CPU and accelerator time, wall time, peak memory, external services and human hours alongside the primary score. Disclose pretrained components and possible exposure. Report campaign-wide pilot and replication costs separately.
- **Evidence.** Pair arms on the same draws and budgets. Use independent research histories and problem families as the units of uncertainty. Account for shared problems across runs. Specify a minimum useful effect, sample size, adjusted confidence intervals, handling of multiple controls and a fixed stopping rule. Require the adjusted lower bound to clear the declared margin for each primary gain. A tie, an inconclusive interval and a clear loss get distinct labels.
- **Before evaluation.** Register every pilot and abandoned design. Timestamp the protocol, source, evaluator, inputs, exclusions and baseline choices by hash before assessment. Separate training data from selection data. Let the custodian hold hidden tasks, reference proofs and random draws. Log manual interventions and any changes to the environment.
- **After evaluation starts.** Keep the first outcome. Never replace a failed assessment with a redesigned run. Publish the decision, failed comparisons, full denominator, costs, artifacts and replay instructions, respecting benchmark restrictions. Investigate failures on development data. A redesigned experiment gets a new identifier, protocol and untouched assessment families.

## First work package

**Study 10A · public feasibility only.** The next work ends with a decision about whether to conduct an assessment. It produces four artifacts.

- [ ] An attempt register with the candidate source revision, allowed data, pilot cost ceiling, minimum worthwhile effect and stop conditions recorded before search.
- [ ] An adapter and proof-checking tests that accept a valid proof and reject a modified goal, an unapproved axiom and an incomplete proof.
- [ ] A validation report with every eligible task accounted for, matched baseline costs, overlap, potential savings from reuse and a power estimate.
- [ ] A signed-off stop report or a frozen Study 10B protocol with an outside evaluation plan. Leave assessment unopened until the protocol and custody arrangements are in place.

The first question to answer is simple. **On mathematics we did not design, what verified work can the engine do with a learned method that the strongest simpler system cannot do for the same cost?**
