# Four leaves suffice where strict composition fails at every depth

## Setting

A leaf is one of the 7,025 verified sliding maps in the [starting bank](../conjectures/domain.py). Write ABCD in application order, with literal rules X → Y → Z → W → T. Joining widths p and q gives declared width p + q − 1. A solution sends zero to zero, depends on both outer input bits, emits all eight binary triples and commutes with the local updates. Both outer rules must be nontrivial and in different [symmetry families](../codes/truth.py). Brackets below denote those families. Adjacent maps must match on the literal middle rule.

A **strict tree** requires every node to pass all checks. Either child may itself be derived. A **partial composition** can use a table with open obligations internally. It requires every leaf and the final table to pass all checks. Results refer to this particular bank, without additional transformations or new leaves.

## 1. Two family relations have minimum chain length four

**Claim.** No finite strict tree reaches [36] → [200] or [72] → [200]. Partial composition reaches each with four leaves. Three or fewer cannot suffice.

Flattening a tree gives a walk in the directed graph of the original literal rule pairs. Each vertex is reachable from a target source family and can reach the target destination family. Intersecting these two reachability sets gives exactly 4, 12, 36, 68, 72, 200, 219, 223 and 237. The [calculation](reach.py) retains all 176 leaves with both ends inside this set. Every subtree of any proposed proof of a target uses only those leaves.

Run breadth-first closure on that restriction. Test each compatible ordered pair when the newer of its parents first enters the bank. Admit both arguments from the frozen pre-wave bank. Merge equal statements only when the declared width, literal rules and full truth function agree. Such statements have identical continuations. Induction gives all statements up to the current proof height after every wave.

| Wave | Eligible joins | New maps | Cumulative maps |
| ---: | ---: | ---: | ---: |
| 0 | 0 | 176 | 176 |
| 1 | 1,720 | 162 | 338 |
| 2 | 4,330 | 294 | 632 |
| 3 | 8,554 | 0 | 632 |

The [graph](results/closure.json.gz) has 12,676 endpoint failures, 1,434 coverage failures, 38 duplicates and 456 insertions. Neither target occurs. The empty last frontier makes this set closed. The run stopped by saturation before any budget or width limit. Width 13 is the largest admitted width on the restriction.

**Independent check.** The first implementation uses reduced decision diagrams. The second rebuilds the candidate sets, truth tables, rejections and exact statement bindings. To check large endpoint failures it uses the [8H path argument](../residual/THEOREM.md). For an inner table of width p, start from each overlap of p − 1 bits for which varying the first bit changes its output. For each next input bit, read the inner output and advance the overlap. The recurrence in `sensitive` packs all attainable continuations of length q − 1 as bits of an integer. At length zero the empty continuation is possible. At each step the two shifts prepend the outputs for the two possible extensions. Union gives every attainable continuation by induction. The outer table must respond to the first bit in one of those contexts. Reverse the two tables to check the other end. A missing endpoint rejects the join even if the update and coverage would pass. This check avoids materializing failed tables up to width 25. The two endpoint procedures also agree on every join materialized by the second implementation.

**Witnesses.** The [preflight record](results/reach.json) stores two paths by zero-based leaf index.

| Indices | Literal walk | Final width |
| --- | --- | ---: |
| 321, 105, 78, 69 | 72 → 4 → 200 → 4 → 200 | 13 |
| 539, 105, 78, 69 | 36 → 4 → 200 → 4 → 200 | 14 |

In both cases AB emits every triple except 111. CD connects equivalent rules. The full map passes by symbolic substitution from the left and by exhaustive checking of the balanced grouping. The strict closure rules out one or two leaves. For three leaves the [8H-B theorem](../conjectures/THEOREM.md) says either some strict grouping works or the first leaf has the same family relation. Both alternatives contradict the closure.

## 2. A three-leaf result can unlock a new family

**General claim.** Given a valid ABCD whose family relation is absent from the strict closure on the same bank, BCD is a valid solution in its own right, [Z] = [T], and AB lacks a triple. This implication holds for arbitrary finite widths.

An endpoint of any contiguous subchain must matter. Flipping an extreme bit can change only the boundary window in the next layer. If that layer ignores the corresponding input, the change disappears. Repeating the argument proves the obligation on every interval. Every triple of ABCD is emitted by BCD on a restricted set of inputs, so BCD must emit all triples. It inherits zero and the update law by substitution. If [Y] = [T], A would already exhibit the requested family relation. This is impossible, so BCD has different outer families and meets every test.

A strict derivation of BCD would give a strict final join with A. Thus BCD has neither strict grouping. Apply the three-leaf theorem to BCD. Its first edge B has the same family relation, so [Z] = [T]. AB therefore connects the requested families. It has the identity, zero and essential endpoints, but cannot be a strict solution. Only its triple coverage can fail.

This also justifies the compiler's use of [8H-B word proofs](../conjectures/THEOREM.md). Each normalized, nonconstant interval satisfies the prefix graph hypotheses. Each terminal interval has the additional coverage hypothesis of the suffix graph. Passing a necessary test gives no license to accept a final result without verification.

## 3. The exact target census and a minimum library

**Post-assessment calculation.** Apply the previous claim to every four-leaf path ending at either target relation. The [enumerator](cascade.py) follows all literal edges with all available widths. It tests the 6,380 distinct BCD paths separately in natural word order. Exactly 874 pass. A new process reloads them and checks their byte tables through the other grouping, then tests every compatible A against each valid suffix. This requires 37,448 distinct extensions. Missing suffixes cannot participate by Claim 2. Every one of the 273,760 complete paths is also run through the fitted program. The methods agree on success and on the complete output hash. Independent natural-order evaluation checks all 1,194 successes.

| Source family | Width | Paths | Successful paths | Distinct statements |
| --- | ---: | ---: | ---: | ---: |
| 36 | 14 | 12,800 | 120 | 40 |
| 36 | 15 | 19,520 | 180 | 60 |
| 36 | 16–19 | 23,360 | 0 | 0 |
| 72 | 13 | 6,400 | 60 | 20 |
| 72 | 14 | 25,120 | 132 | 44 |
| 72 | 15 | 92,608 | 702 | 234 |
| 72 | 16–19 | 93,952 | 0 | 0 |

Statements distinguish literal rules, width and truth table. Only shapes 4444, 5444 and 6444 succeed. Widths above 15 are excluded here for four leaves on these two relations. The claim imposes no ceiling on longer chains.

**Minimum under one strict extension.** Keep the allowed suffix library fixed to those 874 saved statements. The task is to reconstruct every one of the 398 target statements by choosing a saved BCD and prepending one original A. For each target statement collect all saved suffixes that can produce it. The complete [recipe list](results/recipes.json.gz) gives exactly three choices for each. Across the 398 lists there are 30 different triples of choices, pairwise disjoint. Only 90 suffixes participate. Of those, 45 can serve both families.

At least one member of each disjoint triple is necessary. Choosing one member from each suffices, since all requests with that triple can use the chosen member. The [checker](cover.py) verifies disjointness, records one forcing statement per triple and reconstructs all 398 statements in 1,260 eligible joins using those 30 choices. The [certificate](results/cover.json) gives the choices and how many statements disappear when each chosen member is removed from that library. The minimum is specific to this recipe type and these targets. It uses hindsight and receives no search credit.
