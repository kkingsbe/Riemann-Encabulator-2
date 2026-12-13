# A forbidden word can invalidate a composition

This is a post-run result from [Study 8D](README.md). It explains a failure on four rule pairs. The test below uses only shorter tables and can be computed before building the composite. The saved ranker never had access to it.

## Proposition

Let A and B be binary sliding-block maps of widths p and q. Let U be a set of four-bit words that cannot appear in the output of A. For a three-bit word t, consider every length q+2 word w on which three adjacent applications of B give t.

**If each such w contains a member of U, the composite B after A cannot produce t.** The composite therefore fails the required neighborhood coverage, even if it commutes with the dynamics.

**Proof.** If the composite produced t, then the intervening symbols read by the three copies of B would form a word w of length q+2 in the specified set. Every four-bit substring of w comes from applying A to a block of p+3 input symbols. No such substring can belong to U. This contradicts the premise. The same argument applies on a ring by reading cyclically. The word length four can be replaced by any positive length up to q+2.

The condition is sufficient to reject a proposal. Passing does not certify that adjacent substrings have a compatible joint preimage or that the composite depends on both endpoints. A successful candidate still needs the full checker. If A sends R to S and B sends S to T, the identity itself follows by substitution, since B A R = B S A = T B A. That part alone cannot guarantee coverage.

## A concrete failure at target rule 112

Four pairs leading to rule 112 occur at seven bits and have no six-bit statement in the bank. Every matching pair of shorter maps goes through rule 48. Numbers below are zero-based indices in the [public catalogue](../routing/catalogue.py).

| Source | Possible first maps | Matching compositions | Rejected by the word test | Valid pair of map indices |
| --- | --- | ---: | ---: | --- |
| 116 | 21, 543 | 6 | 5 | 21, 1041 |
| 208 | 19 | 5 | 4 | 19, 1041 |
| 209 | 20 | 5 | 4 | 20, 1041 |
| 244 | 22, 544 | 6 | 5 | 22, 1041 |

For each first map, enumeration of all p+3 bit inputs gives exactly 15 four-bit outputs. The missing word is **1010**. The second maps with indices 1209, 1216, 1217 and 1220 produce **010** only on the eight seven-bit words beginning with 1010. Map 50 requires the same prefix on its two five-bit preimages. This excludes 18 of the 22 compositions. Their only defect is the missing triple, worth 32 points at width seven.

By contrast, map 1041 can generate 010 from 1001000. In all four surviving compositions the scalar verifier checks every one of the 512 local inputs, both endpoints and all eight triples. The [certificate](results/obstruction.json) contains the resulting seven-bit tables in decimal. These four joins produce the same target rule from different sources.

The four statements occurred 1,356 times across held splits. The learned tool missed all 1,356 despite a valid composition in every selected list. The first three entries on those same lists found it 1,318 times. Including the common expert prefix and all tapes, this gives 1 versus 5,272 successful episodes out of 5,424. The resulting deficit of 5,271 explains 88.9% of the net 5,926-episode gap to the same-list prefix on the 34 new pairs.

## Scope of the calculation

The [enumerator](obstruction.py) computes the forbidden four-bit outputs once per first map. It groups the second map's inputs by their resulting triple. It then tests the condition above for every compatible join in the two original banks. Separately it reconstructs the full composite with [string-based checks](audit.py).

| Bank | Joins | Invalid for any reason | Missing a triple | Rejected by the condition | False rejections |
| --- | ---: | ---: | ---: | ---: | ---: |
| Six bits | 322 | 110 | 68 | 44 | 0 |
| Seven bits | 1,566 | 744 | 358 | 322 | 0 |

Run `python -B -m research.recursive.structural.obstruction` from the fork root. This verifies the saved counts and witnesses. The rule was developed by inspecting assessment failures. It is a mathematical diagnostic supplied by the researcher. Whether a program can infer and use such a rule under a shared cost limit is a separate experiment.
