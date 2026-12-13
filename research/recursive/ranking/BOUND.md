# The value of seeing how a proposal failed

**Finite result after Study 8C.** On Study 8B’s default menu, three feedback-guided attempts can solve exactly **168 of 192** six-bit statements when optimized over the whole bank. The best three fixed positions solve **141**. The corresponding limits at seven bits are **167 of 224** and **140**. This is a separation of 27 statements at each width.

The scopes matter. This calculation uses all answers to characterize capacity. It supplied no answers to the [experiment](README.md). It concerns tool proposals alone, without the 509 preceding expert attempts. The fixed and adaptive policies both use a single menu variant across the population. Its 25 recipes are specified by the task. The policy selects positions and cannot read the task identity. The result gives no upper bound on policies using additional mathematical features.

## Finite proof

Index the statements at a given width. For a menu position j, let W(j) be the statements solved there. Partition the others into F(j,b) for each of the five possible positive-error bands b. The score and bands are defined in the [protocol](PROTOCOL.md). Each statement has one outcome for each position. The [checker](bound.py) reconstructs every recipe with string operations, computes the scalar losses and requires exact agreement with the native evaluator.

**Fixed order.** Score all 2,300 three-element subsets of the 25 positions. The score of {a,b,c} is the size of the union of their three winning sets. The highest value is attainable and bounds all fixed orders because reordering the same three positions cannot change their union.

**Feedback.** Let V(S,J,h) be the largest attainable number of solves among the remaining statements S using h attempts, with the positions in J already tried on this path. With zero attempts the value is zero. Otherwise use

    V(S,J,h) = max over j outside J of
        |S ∩ W(j)| + sum over b of V(S ∩ F(j,b), J ∪ {j}, h−1).

Every allowed policy starts with some j and gets the first term immediately. Each unsuccessful case follows exactly one error branch. The branches are disjoint, so their best attainable counts add. Conversely one may select the maximizing position and follow the corresponding optimal child on each branch. Induction on h proves the equality. Randomizing the choice cannot beat the maximum expected count. At h = 3 the program enumerates each first and second position and maximizes the final hit count in every surviving branch. It traverses the resulting tree separately on every row to verify attainment.

| Menu | Six-bit fixed | Six-bit adaptive | Seven-bit fixed | Seven-bit adaptive |
| ---: | ---: | ---: | ---: | ---: |
| 0 | 141 | 168 | 140 | 167 |
| 1 | 134 | 165 | 131 | 155 |
| 2 | 126 | 161 | 131 | 167 |
| 3 | 134 | 163 | 130 | 155 |
| 4 | 120 | 144 | 113 | 132 |
| 5 | 112 | 137 | 112 | 130 |
| 6 | 116 | 141 | 123 | 146 |
| 7 | 116 | 139 | 132 | 154 |

Even allowing the best fixed menu variant leaves the same gap. For the default menu the best fixed triples, indexed from zero, are {0, 3, 24} at six bits and {0, 2, 3} at seven. The [certificate](results/bound.json) supplies the optimal triples, complete feedback trees, matrix digests and all-position coverage for each menu. A tree stores one first index followed by five second-index records, each with five possible final indices.

## What changes when gate positions are shuffled?

A separate [post-study calculation](permutation.py) keeps the learned tree, held statements, selected menus, composition prefix and expert tapes fixed. Within each menu it permutes only the gates. On each query to a previously unseen gate position, the remaining scores form a uniform draw without replacement. To evaluate that draw exactly, group equal scores, weight each possible outcome by its remaining multiplicity, decrement that count on the branch and continue. Queries inside the composition prefix have deterministic outcomes.

For g gate positions, the number of ordered draws without replacement is g!/(g−min(g,3))!. Pad paths that stop early with unobserved draws. The least common multiple of these counts over g from 0 through 25 is 53,542,288,800. All weights in the [stored calculation](results/permutation.json) are exact integers in that denominator. Tests compare the recurrence with explicit permutations of small menus.

| Seven-bit candidate set | Average over gate orders | Order used in the trial | Difference |
| --- | ---: | ---: | ---: |
| Original | 50.43% | 49.94% | −0.50 points |
| Aligned gates | 54.52% | 64.41% | +9.89 points |

Differences use unrounded values. Candidate availability changes between rows. Comparing the two columns within a row changes only the gate order. The aligned set helped even after shuffling, and its chosen order accounted for a further gain. This is a diagnostic of this fitted policy on this population, separate from the prespecified transfer comparison.

Run `python -B -m research.recursive.ranking.bound` and `python -B -m research.recursive.ranking.permutation` at the fork root to regenerate and check both calculations.
