# What could a perfect selector have changed?

These calculations followed the [locked experiment](PROTOCOL.md). They preserve its decision. Could any solver confined to these lists pass? Did the new proofs exclude anything the strongest existing screen would have sent to verification?

## An upper bound on the decision

For run i, let Aᵢ count assigned lists containing a valid candidate, nᵢ all assigned lists and Cᵢ the successes of a control under budget. A selector can solve at most Aᵢ lists. Its advantage over the control is at most (Aᵢ − Cᵢ)/nᵢ. Unbounded direct search attains Aᵢ. The [audit](audit.py) independently checks availability against every proposed join, after sampling up to 16 per problem.

Replace the learned successes by Aᵢ at zero cost. Rounding is monotone. Each bootstrap mean can only increase or stay fixed because all resampling weights are nonnegative. The sorted order statistics and interpolated lower percentile therefore cannot decrease. If even this substituted lower bound fails the strict two-point criterion, no possible choice of screens on these lists could pass that comparison under the recorded decision procedure.

The [calculation](ceiling.py) uses the original 20,000 draws. The table selects the control with the smallest mean gap in each row. Counts pool occurrences. The last three columns give the maximum mean advantage in percentage points, its adjusted lower limit and the number of controls out of eight that even perfect availability fails to beat by the required margin.

| Bits | Budget | Control | Solved | Available | Gap | Lower | Failed |
| ---: | --- | --- | ---: | ---: | ---: | ---: | ---: |
| 8 | cold work | 8D | 61,131 | 66,714 | 5.55 | 4.98 | 0 |
| 8 | cold time | Direct | 49,498 | 66,714 | 15.23 | 14.54 | 0 |
| 8 | joint work | 8D | 132,904 | 133,438 | 0.42 | 0.21 | 5 |
| 8 | joint time | 8D | 122,873 | 133,438 | 5.33 | 4.62 | 0 |
| 10 | cold work | Grouped compact | 107,252 | 109,388 | 0.89 | 0.80 | 2 |
| 10 | cold time | Grouped compact | 71,817 | 109,388 | 15.61 | 15.37 | 0 |
| 10 | joint work | 8E compact | 218,764 | 218,764 | 0.00 | 0.00 | 2 |
| 10 | joint time | Grouped compact | 203,605 | 218,764 | 3.15 | 2.87 | 0 |

**Nine comparisons were impossible.** The learner still failed 46 of the 55 comparisons where the optimistic bound passes. All elapsed-time comparisons had room for improvement on this machine. [Complete upper limits](results/ceiling.json).

## When does compact cover a new proof?

The [8F separation argument](../economy/THEOREM.md) rejects a candidate when the possible and required intermediate words are disjoint after projection. A larger set of observed positions preserves disjointness. Otherwise a common word on the larger set would restrict to a common word on the smaller one.

* **Endpoints.** Any rejection using a subset of the four symbols nearest one end is implied by the compact rule's check of all four symbols at that end. Sensitivity is preserved because only the boundary output of the first map can depend on the extreme source input.
* **Output triples.** If a preimage of the required triple passes every five-symbol window test, every shorter projected window inside one of those windows also passes. Each intermediate word here has length q+2 of at least six. Each window of span at most five lies inside a five-symbol window. A forbidden projection of span at most five therefore forces compact to reject. This includes gapped masks and does not assume consistent preimages across windows.

In **981 of 1,024** menus every derived mask satisfied these span conditions, counting absent options. A weaker certificate can still be useful if it costs less. The implication only compares rejection power.

## From available proofs to used proofs

The [census](coverage.py) evaluates all 42 fitted mask pairs on both catalogues. It reconstructs each run's offers and the portion reached in grouped order through first success or exhaustion. Finally it compares actual learned and grouped compact decisions at identical positions. These observations include work after budget exhaustion.

| Measurement | Eight bits | Ten bits |
| --- | ---: | ---: |
| Distinct additional invalid joins across the union of menus | 110 | 1,612 |
| Rule pairs containing them | 22 | 55 |
| Fits with any additional rejection in the whole catalogue | 40 | 43 |
| Offers where that run's menu could add a rejection | 644 | 1,482 |
| Such occurrences reached before search stopped | 171 | 423 |
| Runs that reached at least one | 25 | 43 |
| Extra rejections actually made | 3 | 0 |
| Rejections made by grouped compact alone | 352,291 | 982,348 |

For example, 12 fits with masks 30 and 31 supplied a test observing positions two through five from each end and a five-symbol output test. Together they excluded 28,838 ten-bit joins, including all 27,474 excluded by compact and 1,364 more. This statement is finite. The [full table](results/coverage.json) records endpoint mask, output mask, number of fits, rejection count, additions and omissions. The [opportunity counts](results/opportunities.json) and [deployed counts](results/deployed.json) use repeated occurrences.

These 423 occurrences were chances to avoid a direct call. They need not have been worth the cost of a wider test. The selector estimates average savings within two classes of first maps. It has no explicit estimate of a new test's incremental value after a compact check. A future study could test whether that information is learnable and cheap enough to use.
