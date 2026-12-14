# Closed Loop 7G · Does a learned proof repay its cost?

[Blocker 4](../../BLOCKERS.md) requires an end-to-end gain at identical verified quality against strong alternatives that can retain earlier work. This is a fresh start. No 7E or 7F learned table, timing, solution, network or certificate enters a trial. Reuse the 7F problem generator and the direct window controls. All network-specific work begins inside the bill.

## Mathematical workload

For a directed network with positive integer tolls from 1 to 6, start at vertex zero and visit every other vertex exactly once. Consecutive blocks of equally many arcs must have different total tolls. Find the exact minimum or prove infeasibility after each announcement of unavailable arcs. Return a route for every finite optimum. A solver receives one announcement at a time. It must finish before seeing the next one. No batch lookahead.

Each workload has 11 vertices and **192 distinct announcements**. Retain the cycle of the 7F generator and sample other arcs at 0.83. The base cycle does not guarantee feasibility after exclusions. Arcs into zero are irrelevant. The primary distribution models recurring restrictions. Independently for each arc choose probability 0.90 of unavailability with chance one fifth, otherwise 0.10. Keep these probabilities hidden and redraw statuses independently on every announcement. Reject only empty or duplicate masks. Reject duplicates of the base network's unweighted degree signature, including across stages. Include all hard and infeasible draws.

Run every stream from empty state twice. Use the original mixed order and the same masks grouped from fewest closures to most. No shared results between orders. These are two orders on the same networks. Never treat them as independent replicates. As a separate stress after assessment, use eight new networks with uniform unavailability alternating between 20%, 25% and 30% across announcements. Software trials suggested that persistent heterogeneity offered more opportunity than uniform outages. Both the regime choice and the stream length reflect those trials. A pass concerns the declared recurring workload only.

## What can be learned

All arms generate a subset dynamic program for a relaxation that ignores closures and long equal-sum blocks. Each suffix state needs only its cheapest first toll and the cheapest continuation starting with a different toll. Charge generation in every run. The new engine learns a stronger conditional lower bound as queries arrive. Each prefix represents a guarded term. Extending it replaces the term by a disjunction of proved continuations. Retain the revised expression and old witnesses for the next set of restrictions. If an arc used by a term is closed, its alternatives can be skipped and retained until a later announcement. The engine can stop when a legal witness meets the current lower bound. The same mathematical rule applies on every step.

The competitors use identical toll arithmetic, the same relaxed bounds and unlimited reuse within the same work cap.

* Direct branch and bound with prior witnesses, with no extra lookahead or with cached two-, four-, six- and eight-edge windows. These include abstention from new conditional proofs.
* Restarting best-first search with earlier feasible routes available. Discard the unfinished proof after each question.
* A global best-first catalogue retaining the search and earlier routes unconditionally. Generate routes in increasing price until one qualifies. Also use five hybrids ending the catalogue at the all-open relaxed bound plus 6, 7, 8, 9 or 10, with exact direct search beyond it. The adaptive competitor takes its first actual direct optimum plus two as the cutoff, unless that task was impossible.

The comparison concerns the decision to retain and apply conditional proof terms. Agenda indexing variants of this same learned proof are implementation checks. Record adverse results and diagnostic variants separately. There is no free learned policy or precomputed problem-specific advice.

## Cost and correctness

Require exact agreement on every price, a legal witness whenever possible and independent verification of all positive and negative results. The judge rebuilds a relaxation independently and exhaustively rules out every cheaper route. It has no access to the optimizer's tables or history. **Pay the judge in full in each arm.** Reject a stream if any method exceeds 500 million work units. No credit for unfinished questions.

The ledger includes graph setup, every proposed suffix and branch, proof construction, conditional lookup, failed probes, discarded candidates, result collection, verification, serialization, digest and restore of the retained state halfway through, and final answer export. Measure in-process binary serialization and reload of private primitive data. The common immutable graph and judge stay resident. No external checkpoint is deserialized. Count elementary operations and eight-byte storage words as detailed in the source. This is a logical proxy. Measure actual elapsed and CPU time independently, including cold construction, checkpoint, checking and disposal. Input generation and experiment-level auditing, archiving and bootstrap computations are outside the solvers. Randomize solver order and run timed arms serially.

## Decision and stopping

Lock the design, then screen three independent public networks with the controls only, before fitting the new procedure on any of the experimental streams. Subtract unavoidable setup, relaxed proof generation, independent verification and delivery from each control's cost. Require over 10% plausible room even against the tightest optimistic bound on both orders. This is necessary, never sufficient.

If the screen passes, test eight fresh development networks. If development passes, draw 24 new assessment networks. Require the same decision at development and assessment. Draw keys independently after the preceding decision. Preserve losses. Stop before opening the next stage on any failed primary gate. The uniform stress is descriptive regardless of outcome.

1. On each order separately require at least 5% total work saved over the **cheapest complete alternative**. Select the competitor with the smallest total over all networks on that order. In 4,000 paired bootstrap samples resample whole networks and reselect the leader on each draw. Require the lower endpoint of a two-sided 97.5% interval above zero on both orders. This adjusts the two primary comparisons for 5% nominal familywise error.
2. Require less aggregate elapsed time and less aggregate CPU time than the best alternative on each metric, on each order, with all costs included. Report time intervals descriptively. Replay the deterministic receipts against the original clocks. Do not require new timings to be byte-identical.
3. Even if the controls get all serialization, digest and reload work for free, require a positive aggregate work advantage on each order. Also report a hindsight chooser that can switch competitors for free per network, and the last prefix at which the investment is still unpaid. Neither is a deployable fixed control.

Use an independent rerun and withdrawal to check that the retained proof actually helps after the midpoint. No finite economic test establishes sustained improvement or autonomous agenda selection.
