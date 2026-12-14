# Why deeper deductions could not repay the search

These are post-pilot analyses. The [protocol](PROTOCOL.md) and [decision](results/summary.json) were already frozen. The first argument concerns arbitrary homogeneous linear systems over the rationals. The second is a finite cost bound for the public final calibration panel and the specified interpreter.

## 1. The zero and ratio rules have an order-independent result

Use a row with one nonzero coefficient to set its variable to zero. Use a row with two nonzero coefficients to substitute one variable by a nonzero rational multiple of the other. Rewrite every row after substitution and discard zeros. Continue until neither rule applies.

**Claim.** Every complete sequence imposes the same subspace of relations on the original variables, up to the names and scales of the surviving representatives. If one sequence empties every row, every sequence does, and the resulting subspace is the full kernel.

**Proof.** Each step removes one representative, so all sequences terminate. At any point the substitutions define a subspace V in the original coordinate space. Its parameters are the surviving representatives. Each original coordinate is either zero or a nonzero multiple of one parameter. Every current equation is an original row restricted to V, possibly multiplied by a nonzero scalar. Discarded equations vanish on V.

Fix the terminal subspace U of any complete sequence. Follow another sequence from the start. Initially U is contained in V. Suppose this containment holds before a step. A row chosen for that step has at most two terms on V. Representatives on V are themselves original coordinates. On restriction to U each is zero or proportional to one parameter of U. Consequently the same original row on U can have at most two terms. Since U is terminal it must vanish there. Imposing that row therefore preserves the containment of U in the next V.

At the end, U is contained in the other terminal subspace. Exchanging the sequences proves equality. Every step is necessary for the full kernel. If all remaining rows vanish, every point of the terminal subspace is also a solution. This proves the claim.

The result covers the relations imposed by those two rules. It gives no general guarantee that they suffice. For example, the single equation x + y + z = 0 admits neither rule. It also gives no equality of work between pivot orders.

### A second way to compute the subspace

[The batch check](bound.py) rebuilds the original rows by differentiating monomial words. It projects them onto the surviving representatives after each pass. Each equation aX + bY = 0 gives an edge with multiplier −a/b from X to Y. Traverse each connected component, assigning weights from a root. A singleton fixes the entire component to zero. Two inconsistent paths to the same vertex also force the root and all its neighbors to zero. Otherwise one free root parameter suffices. These deductions can be realized by eliminating along a spanning tree and using a remaining conflicting edge or singleton. Repeat because projecting a longer row can create a new short one.

On the public bank all 200 systems reached an empty residual. Of those, 80 took three passes, 41 took four, 37 took five and 42 took six. In 55 systems at least one component had incompatible weights without a simultaneous singleton in that component. This happened for positive as well as negative fields. A contradiction kills a component, which can leave other components free. Singleton removal by itself reached the final dimension in 30 systems.

### A worked example from the archive

In `dev1-0-0` singleton removal reduces 34 unknown coefficients to four. Write a, b, c and d for the coefficients of z², y³, xyz and x⁴, respectively. Among the 17 residual equations are these three, using the [archive](results/pilot.json.gz) row indices.

| Row | Equation | Consequence |
| --- | --- | --- |
| 6 | −2a + 8c = 0 | a = 4c |
| 11 | 36a − 72b = 0 | b = 2c |
| 59 | 8a + 32d = 0 | d = −c |

Setting c = 1 gives **4z² + 2y³ + xyz − x⁴**. All remaining rows vanish and independent differentiation verifies that this polynomial is conserved. There is exactly one free coefficient after omitting the constant term.

## 2. Arbitrary tactical depth cannot cover the first search bill

Allow a perfect chooser to inspect each field for free. It may select any complete control or any finite sequence of the six deterministic, saturating sweeps, with the usual matrix setup, residual solve, lift and verification. Ignore every branch charge. Stop after any prefix, even the empty one. This includes the executed paths of guarded methods of any depth. It does not include a new primitive, different pivot choices inside a sweep, partial sweeps or sharing work across fields.

**Claim.** The minimum total work in this relaxed problem on calibration 3 is 283,476. The strongest fixed rule costs 305,345. Even over 100 sweeps, this difference cannot repay the locked first stage alone.

**Proof.** Delete calls that change nothing. They have positive cost and do not affect the suffix. Every other call strictly decreases the lexicographic pair (number of live variables, number of nonzero row entries). A pivot removes a variable. Equal-support cancellation shortens at least one row without introducing a variable. Therefore the remaining tree has finite depth and branching. A repeated adjacent call is inert since each sweep is exhaustive.

For each field, initialize the incumbent with the cheapest complete control. At every prefix compare the cost of stopping there, then try every nonempty next sweep. If the accumulated work before finishing already reaches the incumbent, no extension can improve it. At an empty matrix all sweeps are inert. These are the only cuts used by [best_unbounded](bound.py). The computation evaluated 178 prefixes across the 40 fields. It retained per-field paths and costs in [bound.json](results/bound.json).

| Public template | Fixed S | Peeling then sparse | Unrestricted minimum |
| --- | ---: | ---: | ---: |
| check3-0 | 62,325 | 55,289 | 55,289 |
| check3-1 | 89,429 | 509,365 | 89,429 |
| check3-2 | 77,099 | 70,008 | 70,008 |
| check3-3 | 76,492 | 68,750 | 68,750 |
| Total | 305,345 | 703,412 | 283,476 |

On each field one of these two existing rules already attains the unrestricted minimum. The grouping is descriptive and uses hindsight. It supplies no evidence of a selector that generalizes.

Even giving away later discovery, selection and loading, the most execution work recoverable is **100 × (305,345 − 283,476) = 2,186,900**. Scoring the first 90 candidates with shared prefixes costs **4,300,369**. Thus even ordinary break-even fails at 100 sweeps. The locked test required repayment within 50. This conclusion depends on the task mix, work model, first-stage search and horizon. It does not rule out cheaper proposal strategies or different mathematical operations.
