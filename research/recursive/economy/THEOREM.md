# How much intermediate information is enough?

[Study 8F](README.md) asks when the solver can reject a composition without constructing the longer encoding. The first argument explains why the learned tests are sound. The second is a finite result obtained after sealing assessment. No solver received credit for it.

## A separation certificate

Let A and B be compatible binary sliding-block maps of widths p and q. Their composition C has declared width p+q−1. The two verified update identities imply the identity for C. The remaining requirements include producing every three-bit output and using both extreme inputs.

For a desired triple t, let Y consist of all length q+2 words A can emit, and Z of all length q+2 inputs on which B emits t. A witness for t exists exactly when Y and Z intersect.

For an endpoint, let Y consist of the q-symbol words emitted by A when flipping the extreme source bit changes the boundary output. Let Z consist of the q-symbol inputs to B on which flipping the corresponding boundary symbol changes its output. Only the boundary window of A can see the flipped bit. Hence a witness for dependence exists exactly when these two sets intersect. This is the [full-width endpoint argument](../constraints/THEOREM.md).

**Claim.** For either requirement, choose any subset of positions P. If the projections of Y and Z onto P are disjoint, the composition fails the requirement.

**Proof.** Any full word common to the two sets has an identical projection on both sides. Disjoint projections exclude such a word. The criterion remains sound if the sets are enlarged before projection.

The [learner](engine.cpp) starts with no positions. Whenever a word on either side still agrees with one on the other side at all retained positions, it adds a coordinate where they differ. A verified failure guarantees the full words differ. Every refinement retains a new position, so the number of refinements cannot exceed the word length. Deleting redundant positions yields an inclusion-minimal separator, which need not have minimum cost or cardinality.

On a new candidate, the chosen positions supply a hypothesis. The evaluator must prove disjointness anew. For example, instruction 8194 asks only about the second intermediate bit from the right when testing the right endpoint. If the values allowed by A and required by B differ, even that one bit excludes dependence. The [independent audit](audit.py) reconstructs both complete sets from the maps before applying the projection. It also checks the predicted defect on the actual composite.

## What happened to the earlier six-symbol result?

The [8D obstruction](../structural/OBSTRUCTION.md) rejects a triple if every preimage under B contains a length-d word that A cannot emit. With the full endpoint check, the [8E calculation](../constraints/THEOREM.md) found d = 6 sufficient for every invalid join in its eight-bit catalogue. We repeated that calculation on every compatible pair of width-six maps from the new generator.

| Disjoint categories | Eight-bit catalogue | Eleven-bit catalogue |
| --- | ---: | ---: |
| Valid | 1,574 | 2,522 |
| Inactive endpoint, including any other defect | 2,336 | 11,430 |
| First rejected at output span 4 | 320 | 520 |
| First rejected at output span 5 | 44 | 112 |
| First rejected at output span 6 | 4 | 70 |
| First rejected at output span 7 | 0 | 50 |
| **Total** | **4,278** | **14,704** |

Every shorter premise realizes all triples. A span below four therefore cannot exclude any intermediate substring. If a forbidden d-symbol substring occurs, it can be extended within the preimage to a forbidden substring of any longer length up to q+2. Thus rejection by this consecutive-window test is monotone in d.

**Finite conclusion.** With the complete endpoint test, the least uniform output span for these catalogues is six and seven respectively. This concerns consecutive windows within the specified populations. It does not give a universal bound for other widths or show that the longest check is cheapest.

## A counterexample to reusing span six

Use zero-based entries 364 and 454 of the [transfer premises](results/transfer.json). The width-six table 12152963594459283456 sends rule 162 to 160. The table 17149707381026848768 sends rule 160 to 128. Both endpoints of the composite matter. The triple **101** has exactly one preimage under the second map, namely **11111001**.

Each six-symbol window of that preimage can occur separately in the first map's output.

| Required window | One source word producing it |
| --- | --- |
| 111110 | 11111111110 |
| 111100 | 11111111100 |
| 111001 | 11110111011 |

But none of the 4,096 twelve-symbol inputs to the first map produces **1111001**, the final seven symbols. Separate local preimages cannot be joined to realize the required eight symbols. The six-symbol rule passes this candidate. The seven-symbol rule proves its failure.

The [exhaustive census](inventory.py) reconstructs the entire population, checks the complete identity and counts each invalid join once. The [record](results/inventory.json) contains the counts and example indices. The [counterexample test](test_economy.py) independently enumerates the short preimages above. Run both from the fork root.

~~~sh
python -B -m research.recursive.economy.inventory
python -B -m unittest research.recursive.economy.test_economy.Proofs
~~~
