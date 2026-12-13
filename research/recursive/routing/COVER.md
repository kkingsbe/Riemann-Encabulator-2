# A minimum of 22 fixed composites covers the old 28 problems

**Scope.** This is a separate finite calculation after Study 8B. It uses the identities of the [Study 8 outside pairs](../library/tools.py) when choosing a fixed set. It was never given to the learner and does not count as held-out performance.

Take the public width-two through width-five lemmas in [the catalogue](catalogue.py). Form each ordered pair of encodings whose intermediate rules agree, whose widths sum to seven and whose source and target belong to different symmetry families. Retain only six-bit composites passing the full scalar identity, endpoint and neighborhood checks. A fixed set of such truth tables covers a problem when at least one table verifies for that problem, regardless of which proof supplied the table.

**Claim.** The smallest set covering all 28 outside problems has size 22.

**Finite proof.** The [checker](cover.py) enumerates all 384 matching, cross-family derivations and checks a second string-based reconstruction of each. After verification and deduplication there are 148 tables. For every table, check all 28 pairs independently. Exactly 38 tables cover at least one pair. Group tables by the set of pairs they cover and discard the empty set.

The resulting 22 distinct nonempty sets partition the 28 problems. Six groups each cover a pair of statements. The remaining sixteen cover just one each. The two-statement groups are shown below.

| First statement | Second statement |
| --- | --- |
| 24 → 48 | 231 → 48 |
| 46 → 2 | 174 → 2 |
| 66 → 34 | 189 → 34 |
| 116 → 16 | 244 → 16 |
| 138 → 2 | 139 → 2 |
| 208 → 16 | 209 → 16 |

Each candidate with nonempty coverage belongs to exactly one group. Picking one requirement in each group gives 22 requirements that no single candidate can meet in pairs. This proves the lower bound. A representative from each group achieves it. In fact every selected representative can be built from width-three and width-four premises alone.

The [certificate](results/cover.json) lists each representative, both parent identities and the covered requirements. For example, width-three table 228 maps rule 10 to 34. Width-four table 37072 maps 34 to 2. Their six-bit composite 16654319122877779712 maps 10 to 2.

The minimum is relative to this candidate pool. No lower bound is claimed for arbitrary Boolean maps or a solver allowed to choose different tables for each query. This calculation shows why a fixed repertoire can be competitive even with a 25-attempt tool budget.

Run `python -B -m research.recursive.routing.cover` from the fork root to rederive the certificate and compare its digest.
