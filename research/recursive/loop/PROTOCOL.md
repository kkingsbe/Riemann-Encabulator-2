# Draft protocol. A closed loop over three rounds

**Status: unlocked draft, 13 December 2026.** Written by Claude at Kyle's request after reading the 8H-C run, before its audit and write-up. It belongs to no lock, hash list or workflow. Values marked *proposed* need pilots. Only the gate has been run, as a [pilot on already-seen families](README.md). It says stop.

## Why this design

Every study since 8B gave the learner a language written for that study. A winner in one language could not become a building block in the next without a researcher writing a new interpreter. One clean win would therefore give one link and stop.

[Study 8H-C](../operations/PROTOCOL.md) shows the cost. Its compiler searched sequences of at most four checks and chose four endpoint tests. The empirical selector chose the same four. The hand-written `nested` control has seven checks, which the learner could not express. On matched transfer the [summary](../operations/results/summary.json) records 338 budgeted solves and 116,311,040 execution units for the compiled plan, against 384 and 88,246,272 for `nested`. Removing the proof fell back to `nested` and did better.

This protocol freezes one language for all rounds and lets a certified program from one round appear as a single token in the next. A short search can then reach long programs, but only through what the system admitted earlier.

## Question and claim

Does an operation admitted in round one make a useful operation more likely to be found in round two, and does that one do the same for round three? Follow the [roadmap](../ROADMAP.md) rule. Claim bounded recursion in this domain only if both links beat every matched control, both removal tests reduce the next round's success, and the round-three operation helps a fresh solver on reserved families. A tie fails. Report the first failed comparison.

## One language, frozen once

Reuse the [8H-C interpreter](../operations/engine.py) and its `Pending` and `Verified` types, generalized from four leaves to any chain length n. Only the unchanged 8H-A2 enumerator can admit a final table.

* **Primitive tokens.** A check E, T or W on a proper contiguous interval of the chain. The certified arm may emit a token only where the supplied calculus justifies it. Endpoints transfer under either truncation. Coverage transfers only when leaves are dropped from the left. Word clauses use the [8H-B certified basis](../conjectures/results/fit.json).
* **Operations.** An ordered list of tokens on a window of k leaves, stored with its derivation, parents and checker version. An operation may be placed at any window of a longer chain where every step is justified. Other placements do not exist as tokens.
* **Programs.** At most four tokens (*proposed*), each a primitive or a placed operation. An operation inside a program costs the sum of its expanded steps.
* **Admission.** The independent checker validates the derivation of every step at the new position. A missing parent disables every descendant. A corrupt one aborts.

Researchers supply the calculus, grammar, cost function and controls once. Lock them before round one. No file changes between rounds. One invocation runs every round and arm. Record any intervention and void the run.

## Gate before any fitting

Compute the following on development and calibration inputs only. If any condition fails, archive the calculation as the result and stop.

1. **Reach.** Each development and calibration group has at least 30 verified completions from at least four source families (*proposed*). Fewer cannot support a comparison.
2. **Headroom.** For four and five leaves, compute the least work among the frozen fixed controls, the work of the conventional optimizer below, and the exact least work over justified programs of any length by branch and bound. Require the better of the first two to exceed that optimum by at least the minimum effect. If the search cannot finish, fall back to a per-path lower bound and say so. The bound charges each failing path its cheapest justified refuting check and each valid path its unavoidable final bill. No fixed order need attain it. Also report the best program of at most six checks.
3. **Amortization.** Divide the synthesis bill by the optimum's saving per sweep against the best fixed control. Set the assessment horizon to twice that break-even. Stop if it exceeds 100 sweeps (*proposed*).

A failed gate means this domain cannot show the effect. Port the protocol to the second domain named in the roadmap and freeze its language once in the same way.

## Rounds, groups and arms

Round r uses chains of r + 2 leaves from the 7,025 [8H-B leaves](../conjectures/domain.py). Use six groups disjoint in the source family of the first leaf, drawn by a sealed seed: development for each round, calibration for rounds two and three, and final assessment. No assessment family may occur at any rule position of a development path. Forty-three of the 88 symmetry families occur as sources in the bank. Preflight decides whether six groups are feasible.

Each of 256 runs (*proposed*) draws half of each development group per directed family pair. All arms in a run share samples and orders. Each round's search minimizes lost valid paths, then work, length and lexical order.

| Arm | Alphabet in round r | Purpose |
| --- | --- | --- |
| Recursive | Primitives and every operation this arm admitted earlier | The treatment |
| Retained | Primitives only. Length cap raised until it scores at least as many programs as Recursive | Equal search without reuse |
| Conventional | Greedy selection over primitives with no length cap, inserting the best check at any position | The standard optimizer |
| Random library | Each admitted operation replaced by a random certified sequence of equal expanded length that loses no valid development path | Is any library enough? |
| Empirical | Recursive without certificates | Do proofs matter? Diagnostic, may lose paths |
| Remove A | Round-one operation withdrawn. Rounds two and three rebuilt | First link |
| Remove B | Round-two operation withdrawn. Round three rebuilt | Second link |

Restoring a withdrawn operation must reproduce the Recursive trace exactly. Freeze two fixed controls now for every n. *Generic nested* tests endpoints on each interval by increasing length from left to right, then coverage on the suffix of that length. *Outer only* tests the two longest proper intervals and coverage on the longer suffix. Direct construction is the reference for verified answers.

## Measuring a link

A round winner is **useful** if, on that round's calibration group, it loses no valid path, returns direct construction's verified answers, uses at least 5% less execution work than the better fixed control and solves no fewer budgeted assignments. The link statistic is the fraction of runs with a useful winner.

* **Link one.** Recursive minus each of Retained, Conventional, Random library and Remove A in round two.
* **Link two.** The same in round three, with Remove B.

Count a Recursive success toward a link only when the winner's expansion contains the parent operation. Report the remainder separately. Resample whole runs 20,000 times with Bonferroni adjustment over the 12 primary comparisons. Each lower bound must exceed zero.

## Fresh solver

Seal every arm's libraries, then draw the assessment seed. Load each round-three winner into a fresh interpreter. Use five-leaf chains on the reserved families and, as exploration, six narrow leaves. Give 24 × 2^k units per assignment over 128 paired shuffles. Compare the Recursive winner with direct, both fixed controls and the Conventional winner. Require zero lost valid paths, identical verified answers, at least 5% less execution work, no fewer solves, and lower total charged work at the gated horizon. Audit every rejection independently.

## Costs

Use the 8H-C row charges. Charge every learned arm its development evidence and one unit per feature row and program scored, summed over rounds. Fixed controls select for free. Report clocks separately and claim no timing result.

## Disclosures

Three- and four-leaf development outcomes are known from 8H-B and 8H-C, including that endpoint-only programs won and that `nested` beat the compiled plan. Both fixed controls reflect that knowledge. The Conventional arm is the likeliest point of failure. Greedy selection can express long programs directly, and conventional baselines have won in this repository before. The gate exists to find that out before an assessment seed is spent. Confirm before lock that no earlier study applied partial composition to five leaves. This is a local record without external preregistration.

## Open before lock

Token cap, run count, sampling fraction, minimum effect, reach thresholds, horizon cap, leaf-width shapes per round, the group draw, and whether usefulness should require strictly more solves where the gate shows that solves are not saturated.
