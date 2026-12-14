# Study 8H-A. Persistent executable proofs

Freeze the engine, theorem, inputs and scoring code before building the registry. Seal its manifest and binary projection before drawing an assessment seed. This study tests infrastructure. The composition theorem is supplied by the researchers. Its performance cannot establish a machine-discovered improvement.

## Claim and trust boundary

A claim fixes a binary sliding-block truth table, width, source and target automata. A verified claim must intertwine the updates, use both extreme inputs, emit all binary triples, map zero to zero, and connect distinct nontrivial symmetry classes. Composition of verified claims with exactly matching middle rules implies the composite update identity by substitution. This does not guarantee endpoint dependence or output coverage. Reconstruct the exact composite, check the remaining obligations, then accept the identity by the checked proof rule. Accept no unverified assertions, executable payloads or claimed scores.

Store content-addressed base proofs and derived nodes with ordered parent identifiers and an explicit inference version. Check each base law exhaustively, bind its statement and table and reconstruct each derived claim on import. Detect stale hashes, mismatched claims, missing parents and unsupported rules. Check the same results independently by the entire local update table. Save use counts, costs and dependency history. Demonstrate reloading, using a child as a new premise and removing and restoring an ancestor. Any failure of proof validation, equality, restoration or replay blocks acceptance.

## Population and controls

Use the [8G library](../selection/results/transfer.json) of 6,513 verified five- and six-bit premises. The ten-bit panel contains all 235 earlier statements in 25 source families. The eleven-bit panel composes six-bit maps in both positions, excluding tables present in the [8F transfer library](../economy/results/transfer.json) from either position. There are 192 statements in 20 families and 95,522 joins. These are new combinations of known premises. There is no training. The population sizes and a four-sweep engineering check on both panels were inspected before locking. Do not claim blind discovery or a new mathematical domain.

For each of 256 paired trials, make twelve fresh sweeps of every panel. Shuffle all statements once per sweep and sample up to 16 different joins for each statement as in 8H. Preserve every assigned statement including impossible cases. Each method receives the same input order. Stop at the first verified hit or exhaustion. Require every visited position, reason, winner and unsolved list to match. Each method uses [8H bounded screening](../residual/PROTOCOL.md) and starts a new engine per trial and panel. Caches persist across sweeps only. Randomize native arm order within each panel. Run serially.

* **Direct** uses the full 8H verifier. **Memo** adds a cache of final decisions, including failures, keyed by ordered premise indices with row equality checks.
* **Fresh** verifies both parents from scratch every time an identity proof is requested. **Reuse** validates each parent once on first use, then reuses it for later compositions. Neither caches final answers.
* **Combined** adds exactly the memo control's decision cache to reuse. A repeated answer is justified by the identical proposal already checked in the current deployment.
* **Removed** retains the same proof loading, admission and matching work as reuse, disables the identity inference and performs full verification. Restoration must reproduce the original decisions, proof counts and work exactly.

Direct, memo and removed must agree with the unmodified baseline. The checked proof engine reads a fixed-width projection of the immutable roots, pins its digest, matches both tables, widths and rules to the current proposal, checks the middle rule and independently checks each admitted root. A missing proof is an error. Do not accept a result on the strength of an index, digest or marker bit alone.

## Accounting

Use the [8F logical work meter](../economy/engine.cpp) plus operations in [verify.cpp](verify.cpp). Charge the measured cost of opening, reading and hashing the projection in each proof arm. Count two input passes in 64-bit words, validity slots, proof bindings, validation operations, cache probes, row comparisons and insertions. The work abstraction excludes arithmetic, container internals and hash round costs. The elapsed clock includes those costs. Measure from native entry through the last completed statement plus measured proof loading. Exclude shared candidate presentation, native compilation, experiment serialization, post-run witness export and independent audit. Report cold sweep one and incremental sweeps two through twelve separately.

The primary comparison is conditional on an available proof library. In addition, measure the initial library build from previously available raw premises with a cold base verifier, including graph creation and projection writing. Charge it once to each strategy in a separate elapsed-time analysis over all paired deployments on both panels. Report break-even at the recorded average cost per paired deployment. Do not infer a cold-job benefit from an amortized result. Graph reload, independent full audit and downstream export are separate validation and analysis steps. No faster archival process is claimed.

## Decision

The [16-run ten-bit pilot](pilot.json) matched the unmodified 8H decisions and work. Average paired savings against direct were about 49% in work and 23% in time. The time effect with memoization was noisier. With 256 runs, a paired spread of 0.057 corresponds to roughly one point of adjusted precision and 0.385 to about seven points. Use all runs, with no exclusions or optional stopping.

For each panel and both total work and elapsed time, compare reuse with direct, combined with memo and reuse with removed. Compute one minus the ratio of summed costs on identical complete searches. Resample entire paired runs jointly 20,000 times using NumPy seed 808151. Use Bonferroni percentile tails 0.025/12 and 1−0.025/12. Require all twelve lower bounds above 5% for a deployment performance pass. Require positive pooled elapsed savings after initial construction for each corresponding lifetime claim. Report fresh validation and cache-only effects as diagnostics. The full-table checker and archive must stay outside the editable search. Any decision about autonomous discovery remains separate.
