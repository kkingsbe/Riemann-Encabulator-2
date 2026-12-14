# A counting proof that crosses fields

The [example](example.json) is the first nonempty target in assessment order where the learned proof beats the level leader and has a three-site obstruction. It has 23 coordinates over the nonzero residues modulo seven. Count assignments from the listed sets for which every listed product avoids its constant. The answer is **four**.

## Why renaming colors fails

The first three sites allow values 5, 5 and 4 respectively. The three forbidden products on pairs (0,1), (1,2) and (0,2) are 4, 6 and 3. Substitute these values.

| Pair | Product modulo 7 | Local conclusion |
| --- | --- | --- |
| 0, 1 | 25 ≡ 4 | Forbidden |
| 1, 2 | 20 ≡ 6 | Forbidden |
| 0, 2 | 20 ≡ 6 | Allowed |

A separate renaming at each site that turned each pair relation into a coloring edge would have to give the first and second values the same color and the second and third the same color. Equality is transitive, so it would also forbid the third pair. This contradicts the third law. These are tests of local relations, not a proposed solution. [The audit](audit.py) found such a triple in every one of the 3,072 assessment field problems.

The argument rules out a direct relabeling that preserves the listed incidences. More general reductions can introduce extra vertices or variables. Both domains already share the more general language of forbidden pairs, supplied by the researcher.

## Why a short string can certify a count

A node represents the assignments extending all current restrictions. Removing a value incompatible with a forced singleton preserves this set. Sound deletions commute up to the first contradiction. More explicitly, any stable sublists obtained after propagation must exclude each value deleted in any other order. Induct on the deletion sequence. The forcing site has either already emptied, proving inconsistency, or has the same unique value in the stable sublists. Applying this argument in both directions gives the same surviving lists whenever closure succeeds.

An empty list contributes zero, and a fully assigned consistent box contributes one. Otherwise choose a coordinate with k possible values. Its k children partition the remaining assignments into disjoint, exhaustive cases. Every path fixes at least one new coordinate per split. Induction on the number of open coordinates proves the count at the root. The node bill is one plus the sum of child bills. The coefficient vector affects the size of this proof but cannot change its verified conclusion.

The proof starts with a dot. The remaining letters encode zero-based split sites in preorder, A through Z then lowercase letters. The verifier regenerates the children in ascending value order. It infers all terminal cases and rejects extra or missing letters. Both proofs first split at M, site 12 with values 1, 3 and 5. On the first child the learned strategy next chooses K and the fixed rule chooses J.

| Strategy | Split sequence | Nodes | Count |
| --- | --- | ---: | ---: |
| Fixed force rule | `.MJLOIPLRWRCPQVSIKH` | 38 | 4 |
| Frozen graph method | `.MKSIHHLHUCSIKP` | 34 | 4 |

The [deployment command](run.py) can regenerate this question using `sample product-avoidance 1 6830092e4c03923e9ddea0f33695ba026ca82f011cec8213242198637a4f22e8` followed by an unused output path. The [original record](results/assessment/product-avoidance-1.jsonl.gz) has question ID beginning `846ad5b3`. The [checker](review.cpp) multiplies residues directly and closes singletons in reverse priority. It has no copy of the scoring function.

## A counterexample to uniform improvement

Question `50ecaf24` in the [largest graph batch](results/assessment/list-coloring-3.jsonl.gz) has 19,819 colorings. The pressure control needed 34,508 nodes and the learned rule used 38,677. That one excess of 4,169 nodes exceeds the total deficit of 2,969 against pressure on the entire level. We retain every case. That is why the [results](README.md) distinguish typical proof size from total work.
