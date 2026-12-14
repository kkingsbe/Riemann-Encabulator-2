# What can a composition inherit?

## A checked inference

Let Uᵣ, Uₛ and Uₜ update a binary ring by the elementary rules r, s and t. A verified sliding map A from r to s has width p. A verified sliding map B from s to t has width q. The premises are the identities A ∘ Uᵣ = Uₛ ∘ A and B ∘ Uₛ = Uₜ ∘ B on every ring. The exhaustive leaf checker establishes each identity on every input word of length width + 2. Applying that local equality at each position proves the ring statement, including rings where some positions repeat.

For H = B ∘ A, the following calculation proves the required update identity.

    H ∘ Uᵣ = B ∘ (A ∘ Uᵣ)
           = B ∘ (Uₛ ∘ A)
           = (B ∘ Uₛ) ∘ A
           = (Uₜ ∘ B) ∘ A
           = Uₜ ∘ H

The q adjacent applications of A use p+q−1 input positions in all. This gives the declared width of H. A valid identity may still ignore an extreme position or miss an output triple. The checker must establish both dependencies and all eight output triples separately. It also checks normalization and distinct eligible rule classes. Only then may H serve as a premise.

The middle rule must match exactly. Symmetry-equivalent rules would need a separate proof of the change of coordinates. Substitution of a gate into an input has no such inference here.

## How a proof is bound to its claim

Each [record](graph.py) includes the schema, inference version, width, source, target, little-endian packed table and ordered parent identifiers. Its identifier is SHA-256 of canonical JSON including the final newline. Different derivations of the same table may have different identifiers. The library is a topologically ordered sequence of these records with a count and stream digest. The expected external digest pins a specific snapshot. A digest detects changes to bytes. Mathematical acceptance comes from validation.

The loader checks base maps directly, then recomputes every composition from accepted parents. Any missing premise, unsupported rule, changed table, duplicate identifier or manifest mismatch prevents import. Removing an ancestor makes all its dependent proofs unavailable. Other derivations remain valid. The Python kernel supports exhaustive leaves of widths 2 through 6 and derived tables through width 16. That is an implementation bound.

The [timed kernel](verify.cpp) uses a compact projection of the leaf graph. A 32-byte row stores width, table, source and target as four little-endian unsigned 64-bit values. Each deployment pins the projection, binds the two rows to the literal candidate and verifies both premises before use. The observed runs use widths five and six. A successful child is identified by the ordered pair in that pinned file. The [exporter](publish.py) expands these identifiers after assessment, reconstructs the tables and compares them byte for byte to the independent census. The timings measure proof use during search. They exclude exporting and rechecking the entire resulting graph.

## A stored proof becomes a premise

The [five-record example](results/chain.jsonl.gz) contains the following ancestry. The shortened identifiers below are for reading. The [manifest](results/library.json) contains the full values.

| ID prefix | Rule map | Width | Justification |
| --- | --- | ---: | --- |
| 35803fb5 | 4 → 200 | 5 | Exhaustive leaf |
| 2ed2e556 | 200 → 68 | 6 | Exhaustive leaf |
| 6265074b | 4 → 68 | 10 | First two rows |
| 72366c1e | 76 → 4 | 3 | Exhaustive leaf |
| 24edaf61 | 76 → 68 | 12 | Fourth row followed by third row |

The ten-bit proof came from catalogue indices 93 and 1229 and was used on 3,072 successful assignments. The demonstration selected the most frequently used successful recipe, reopened the graph from disk and tried compatible small laws in a fixed order. The first eligible composition worked. It uses a width-three parent from the older library. This later step was outside the scored run.

Removing 35803fb5 also removes 6265074b and 24edaf61. The other two leaves survive. Rebuilding the final composition from the intact parents reproduces the same identifier and snapshot digest. Exhaustive verification of all five tables succeeds. This shows two applications of the supplied theorem. It leaves the discovery of a new inference rule to a later study.

## A counterexample for the next study

The [8H result](../residual/THEOREM.md) proved finite completeness of a small path search on four specific catalogues. The new eleven-bit population contains 7,314 invalid compositions that pass compact. The fixed limits (2, 4, 4, 4) miss 14 of these, and the smaller ten-bit limits (2, 2, 3, 0) miss 58.

For example, pair (4767, 4582) composes 2 → 42 → 34. Its right endpoint has three surviving representative words, 001100, 101100 and 110100. No one of these has the necessary boundary-sensitive preimage. A limit of two skips the check. Another pair, (1683, 6190), composes 42 → 2 → 34 and fails to emit 101 despite six remaining possible preimages. Both candidates obey the update identity. Every method correctly refused both as solutions.

The [follow-up calculation](counterexample.py) groups obligations as both endpoints, 000 or 111, 010 or 101, and the remaining triples. The isolated failures (4767, 4582), (4571, 1267) and (1683, 6190) respectively force thresholds of at least three, two and six. The vector **(3, 2, 6, 0)** covers all 7,314 residual failures, establishing the componentwise least complete vector in this language on this population. The [saved examples](results/counterexamples.json) record the cases that pass the fixed rule. The calculation used labels after assessment and is not a learned rule or a universal bound.
