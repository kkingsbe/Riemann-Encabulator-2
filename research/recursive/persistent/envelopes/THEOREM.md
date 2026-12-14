# Why an earlier discovery can safely change the next search

[Experiment](README.md) · [Source example](results/example/00000000.json) · [A](results/example/00000001.json) · [B](results/example/00000002.json) · [C](results/example/00000003.json)

## A rule about every continuation

Let F consist of forbidden triples (0,u,v). An increasing sequence of integers is admissible if all gaps are between 1 and 6 and no three entries are a translate of a triple in F. Write T(k,a,b) for the least possible span of an admissible sequence with k gaps beginning with gaps a and b. Write infinity if none exists.

Any consecutive window of an admissible sequence remains admissible after subtracting its first point. Consequently, if the current point is x, the last gap is a, and the next gap proposed is b, the window of k gaps beginning at x−a must end at or beyond

    x − a + T(k,a,b).

Thus when k−1 gaps remain, proposing b requires at least T(k,a,b)−a remaining width. Infinity forbids the move. If more gaps remain, add any valid lower bound on their span. The two windows share a point and their lengths add. Taking the maximum over all such necessary conditions is sound. A gap larger than the available width can be skipped. For a strict improvement of incumbent M the predicted end must be strictly below M.

## Induction and proof checking

Every sequence with adjacent equal gaps contains an arithmetic progression. Pairing successive gaps gives a lower bound r + floor(r/2) on the span of any r gaps. This starts the induction. Minimize a verified table across both initial gaps to obtain an unconditional bound, or across one to obtain a first-gap bound. Compose shorter bounds by splitting a window. These are all the inferences made by the [compiler](search.py).

Suppose all earlier tables are valid. The resulting proposal program can omit no feasible improvement. Forward propagation excludes only points which complete a forbidden triple or are blocked by the question. Every other branch has finite depth and branching factor at most six. Returning the least attained span, or infinity after exhausting the branches, is therefore correct. Only shorter, checked windows can enter a later proof. The infinite sentinel 127 exceeds the maximum possible span of 96. A guard demanding more than six times the number of remaining gaps is unsatisfiable.

The [checker](checker.py) checks every witness explicitly, then searches independently for a cheaper completion under a fixed bound. It uses relative offsets and at most the longest applicable earlier window plus one per uncovered gap. The separate [audit](audit.py) attempts to refute all reported optima from the raw triples and holes. It uses only the elementary one-unit minimum gap and the counterexample targets, with no learned pruning. The [audit results](results/audit.json) count distinct queries separately from redundant checks across arms.

## The first assessment chain

This theory forbids progressions and translates of (0,2,8), (0,7,17) and (0,12,16). Consider a move of size two after a gap of one. Each row below shows one of 36 conditional decisions for its window.

| Window | Verified minimum | Witness beginning at zero | Required remaining width |
| --- | ---: | --- | ---: |
| A, 7 gaps | 14 | 0 1 3 4 10 11 13 14 | 13 |
| B, 9 gaps | 25 | 0 1 3 4 10 15 18 22 23 25 | 24 |
| C, 11 gaps | 31 | 0 1 3 4 10 13 18 21 27 28 30 31 | 30 |

During the eight-gap search, with six gaps still to place and the previous gap equal to one, the initial program needed nine units for the move. A raised the requirement to 13. With eight remaining during the ten-gap search, A required 17 units and B required 24. With ten remaining on the fresh twelve-gap question, B required 27 and C required 30. The same [interpreter](engine.py) compiled all of those choices from the saved results.

On this run B cost 149,792 units with A. Skipping A cost 247,803. Rebuilding just the last window and then B cost 252,706. Rebuilding all of A and then B cost 241,321. C cost 269,949 with B and 348,474 without it on the cheapest route. Restoration reproduced both costs and all witnesses.

## Exact scope of transfer

The fresh task adds (0,8,18) and blocks locations 13, 19 and 43. A valid new sequence still obeys every old restriction. Every translated window therefore satisfies the old theory, so each prior guard remains necessary. A restricted optimum need not equal the old optimum. For twelve gaps starting with one and two the independently verified new minimum is 37, attained by

    0 1 3 4 10 15 21 22 24 28 31 36 37.

Absolute holes break translation invariance. The engine forbids publication of this last answer as a global rule. Opening a restriction also invalidates the argument unless one proves an appropriate implication. Generalizing across those changes remains open.
