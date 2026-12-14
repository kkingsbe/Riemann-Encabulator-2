# Exactly when a short witness search suffices

The path argument applies at any supported width. The numerical limits below are finite results computed **after** assessment. No solver received credit for the combined rule.

## Why the path check is sound

Two verified binary sliding-block maps A and B have widths p and q. A candidate composition has width p+q−1. It already intertwines the two updates by composition, but its extreme inputs must matter and its output must realize every triple. The independent verifier checks the full identity as well.

For a triple t, start with all words w of length q+2 on which B produces t. For an endpoint, start with all words of length q where flipping the corresponding extreme symbol changes B. Intersect those requirements with the necessary conditions from the [compact rule](../constraints/THEOREM.md). Every actual output sequence of A passes these local window conditions. A word that remains is a possible witness. It need not have a single consistent preimage.

**Claim.** A surviving word has a preimage with the required sensitivity exactly when the following path exists.

1. Begin with every possible overlap of p−1 input bits.
2. Append a bit to each current overlap. Keep the resulting p-bit window when A gives the next symbol of w. At an endpoint, also require the affected boundary window to change output when its external bit flips.
3. Retain the last p−1 bits of each such window. Continue until no overlaps remain or the word ends.

After j steps the retained set consists of precisely the suffixes of strings realizing the first j symbols. At step zero this holds by initialization. Each retained edge extends a realizing string by one bit, and every valid extension occurs among these edges. This proves the induction in both directions. For endpoints only one boundary window sees the external input. Toggling it pairs two possible intermediate words and preserves sensitivity. It suffices to check one representative of each pair.

If every remaining word for an obligation lacks a path, that obligation fails and the composition is invalid. If the search skips an expensive obligation, the solver makes no inference about it. The [native engine](paths.cpp) uses a bit per overlap, so one frontier fits in 32 bits at p ≤ 6. The [independent checker](reference.py) uses explicit Python sets and compares reachability with the complete output words of A.

## Finite synthesis from individual failures

Write a program as a vector of four nonnegative limits. A limit permits a path check only when the residual word count for that event is at most that limit. A zero disables the group because a compact survivor has at least one remaining word for each event.

| Index | Obligations | Least ten-bit limit | One forcing join | Sole defect |
| ---: | --- | ---: | --- | --- |
| 0 | Both endpoints | 2 | (20, 4146) | Left input inactive |
| 1 | 000 and 111 | 2 | (546, 1215) | Missing 111 |
| 2 | 010 and 101 | 3 | (285, 5298) | Missing 101 |
| 3 | 001, 011, 100 and 110 | 0 | None needed | None required |

Indices refer to the [8G ten-bit premises](../selection/results/transfer.json), starting at zero. For every invalid join that passes compact, the [synthesis program](bound.py) forms a disjunction. At least one failed event must have a residual count within its group's limit. An isolated defect forces its own threshold. The three joins above prove that any complete vector must be at least **(2, 2, 3, 0)** component by component. Exhaustive substitution into all 2,182 disjunctions succeeds. This proves a unique least vector in this language. It makes no assertion about the cheapest order or total elapsed time.

The ten-bit vector was then applied unchanged to three other finite catalogues. Each row also shows the separate minimum computed from that catalogue's own isolated failures.

| Catalogue | Joins | Failures passing compact | Local minimum | Missed by ten-bit vector |
| --- | ---: | ---: | --- | ---: |
| Ten bits from 8G | 42,174 | 2,182 | (2, 2, 3, 0) | 0 |
| Eleven bits from 8H | 804 | 32 | (2, 0, 0, 0) | 0 |
| Eight bits from 8F | 4,278 | 110 | (2, 0, 2, 0) | 0 |
| Eleven bits from 8F | 14,704 | 612 | (2, 2, 1, 0) | 0 |

All 2,936 residual failures in these catalogues are covered. The fixed rule during assessment used (2, 4, 4, 4). No individual learned program covered all ten-bit failures. The best of the 256 missed 16. The new calculation uses complete labelled catalogues and must be treated as a follow-up result, separate from the 256 fits. See the [witness indices and miss distributions](results/bound.json).

## How much could perfect selection save?

An additional proof can avoid a failed verification. It cannot avoid verifying the first success, change the list order or skip compact. Failed direct calls never populate the cache of source updates. New tests read already constructed compact tables. Thus on these identical paths the following accounting is exact.

> Learned work = compact work + training + additional tests − avoided failed calls.

For an optimistic lower bound set the cost of all additional tests to zero and remove every failed direct call. Retain actual training and the required compact checks.

| Work across runs and sweeps | Held | Transfer |
| --- | ---: | ---: |
| Compact alone | 10,450,178,052 | 1,065,524,689 |
| Training | 38,996,112 | 38,996,112 |
| All avoidable failed calls | 586,345,208 | 70,993,640 |
| Ideal minimum with training | 9,902,828,956 | 1,033,527,161 |
| Fixed bounded rule | 9,924,270,586 | 997,815,447 |

The ideal extension could save at most 0.216% over bounded on held problems. On transfer it would still cost 3.58% more. The fixed rule spent only 3,284,398 units on its added checks there and caught every residual failure. The transfer set was much smaller than the held panel, so there were fewer problems over which to recover the same learning cost. This bound concerns the locked training bill and operation meter. It leaves open cheaper training, sharing a trained program across more work, replacing compact itself and performance on other generators.
