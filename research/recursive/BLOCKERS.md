# Blockers to recursive mathematical self-improvement

**14 December 2026 · Living research plan**
[Roadmap](ROADMAP.md) · [Study index](README.md) · [Persistent engine](persistent/README.md)

The goal is a system that uses its own mathematical discoveries to improve **how it makes the next discovery**. The decisive measurement is the ability to discover more verified, reusable mathematics under the same total budget. Solving a familiar problem faster is valuable, but it answers a different question.

## How we will work

Work on one blocker at a time in the order below. The numbers follow the original diagnosis. For each, define a test before drawing new cases, publish results including losses, and record what is still missing. Treat a working mechanism, a controlled advantage and an open-ended capability as three distinct claims. A narrow success can justify moving to the next experiment while a broader blocker stays open.

| Order | Blocker | Evidence entering Closed Loop 7 | Status |
| --- | --- | --- | --- |
| 1 | Researcher-defined mathematical language | [Loop 4](persistent/reductions/README.md) synthesized 16 operations inside a supplied formula template. | Active. Executable abstraction works. Utility remains open. |
| 2 | Discoveries seldom improve discovery itself | [Loop 3](loop3/README.md) reused earlier strategies. Both tested withdrawals failed to hurt the final score. | Open |
| 3 | Limited generalization | All 20 replacement uses per order in [Loop 6](persistent/guards/README.md) stayed within the source template. | Open |
| 4 | Discovery costs consume the gains | [Loop 6](persistent/guards/THEOREM.md) saved 22.34% by changing the supplied algorithm. Remembering the discovered replacements saved another 0.24%. | Open |
| 5 | Researchers still choose the next problem | Humans identified the bottlenecks and designed the successive studies. | Open |
| 6 | Narrow mathematical environments | The main test beds have been cellular automata and polynomial first integrals. Both have reached ceilings on earlier tasks. | Open |

### 1. Researcher-defined mathematical language

**Build first.** Give the engine a small trusted mathematical core. Let it propose new representations, infer operations on them and publish checked definitions as ordinary inputs to the next search. Keep the checker separate from the proposer.

**First test.** [Closed Loop 7](persistent/language/PROTOCOL.md) tests the recursive abstraction proposal from the other experiment series. Mine recurring parts of successful search programs. Give each a checked definition and an identity. Allow those instructions as operands of future definitions and as executable parts of the algorithm that selects the next instructions. Reload a journal, withdraw an instruction used by the selector and restore it. Compare a fixed program format (A), variable programs (B), a growing library (C) and a growing library with an editable selector (D). The decisive test is D against C on independently checked problems withheld from both.

**Scope.** The other series reports a learner with eight choices in each of eight positions. Its source is absent from this checkout. Our fixed control uses this fork's [eight-byte solver](discovery/machine.cpp). These are separate experiments. The first test addresses the language of search algorithms. Inferring new mathematical representations and their laws remains a further goal.

**Result, 14 December.** [Loop 7](persistent/language/README.md) passed the mechanism test. D admitted 3,099 instructions across 256 independent libraries. It used earlier instructions in 1,667 definitions and rewrote the selector 812 times. The performance test failed. On 2,560 held-out statements, D solved 754, C solved 766 and variable-length search without a library solved 852. D's mean efficiency trailed C by 1.57%. [Removing one instruction](persistent/language/results/example/intervention.json) improved the example from two solves to three. Restoration reproduced two. The engine can rewrite part of its discovery process. We have no evidence yet that doing so helps.

**Next action within blocker 1.** Test useful abstraction before increasing depth. The [practice replay](persistent/language/results/opportunity.json) shows why. Picking the best immediate probes raised next-generation hits by only 5, while perfect knowledge of the next generation could add 391. Preserve the ordinary span mutations that made B competitive. Compare each named instruction with an equal-length copied span on the same parent, using the same mutation position and random tape. Give it credit only for additional verified descendants on fresh practice families. Check whether such credit predicts later gains on separate development families, after paying for the comparison. Estimate attainable advantage over B and a fixed selector first. Freeze a new assessment only if that margin justifies training. Keep the current evaluation for replication.

**Broader exit test.** Repeatedly extend the working language beyond one supplied family of transformations. Demonstrate that the extension changes what the next search can discover within budget. Report the primitives, search restrictions and proof rules that remain human choices.

### 2. Discoveries seldom improve discovery itself

**Build next.** Make proposal generation, search order or proof construction something the engine can describe and improve. Evaluate the cost and quality of the new discoveries produced by each version.

**Exit test.** With the interpreter and budget fixed, establish A → B → C. Removing A must materially impair discovery of B. Removing B must impair discovery of C. Regenerate descendants from the same seeds after each withdrawal, allow rediscovery and verify restoration. Compare against the strongest fixed search, a flat search and a direct implementation. A long dependency chain alone is insufficient.

### 3. Limited generalization

**Build.** Derive reusable statements with explicit hypotheses from specific successes and counterexamples. Separate problems by mathematical structure before learning.

**Exit test.** A frozen method must benefit unseen structures outside its source template and its symmetries. Test a second family independently. Count coefficient changes and renamings as within-template reuse. Verify the side conditions and every final claim.

### 4. Discovery costs consume the gains

**Build.** Track what each method costs to propose, prove, serialize, load, select and apply. Include failed attempts, discarded candidates and downstream effects of memory. Estimate available savings before fitting.

**Exit test.** At a workload fixed in advance, recover all learning costs and beat the strongest equal-budget alternative without losing verified outcomes. For comparable work studies keep the existing 5% screening threshold and report elapsed time separately. For new-discovery coverage, specify the comparable quality and cost criterion before the run.

### 5. Researchers still choose the next problem

**Build.** Let the engine identify limitations in its own receipts, propose research questions, estimate their value, allocate a bounded budget and decide when to change direction.

**Exit test.** Run successive research cycles without a person supplying the next target, method or curriculum. Compare discoveries on independently defined evaluations against fixed and randomized research agendas. Preserve reasons for rejected directions. The engine cannot rewrite its evaluator or declare its own success.

### 6. Narrow mathematical environments

**Build.** Add problems with increasing complexity and independent verification. Expose a common interface for definitions, hypotheses, proofs and costs. Keep a record of every domain-specific service supplied by the researcher.

**Exit test.** Demonstrate improvement on fresh, increasingly difficult families and transfer a learned research method into another mathematical environment. Recheck headroom as difficulty rises. Expanding a finite catalogue alone cannot establish sustained progress.

## What would change the overall verdict?

A credible bounded result needs two causal improvements in succession, independent verification, matched compute, fresh transfer and reproducible removal and restoration. Then run longer without human edits and measure whether improvement continues, plateaus or reverses. No finite run establishes indefinite progress.

Keep Study 9 and the reserved assessment templates on hold until the discovery test has credible room to succeed. The earlier solver studies remain controls. Updates to this document should link to the protocol, proof or audit, strongest counterexample and remaining limitation for each attempted milestone.
