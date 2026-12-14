# How a theorem survives fewer assumptions

[Study](README.md) · [Source journal](../envelopes/results/example/00000000.json) · [Frozen publication](results/seal.json) · [Audit](results/audit.json)

## What the engine learned

Consider k positive integer increments, each at most six. Their prefix sums are x₀ = 0, x₁, …, xₖ. Fix the first two increments a,b. The [source](../envelopes/THEOREM.md) proved a minimum span T, or impossibility, for an integer set avoiding every arithmetic progression and three extra patterns. Treat the sentinel 127 as infinity. Even eight maximal increments sum to only 48.

For a word w of increments let E(w) be every index triple i < j < h where xᵢ + xₕ = 2xⱼ. The [learner](learn.py) enumerates **all** words with the given initial pair and span below T, after dropping the original exclusions. Every such counterexample gives a condition for keeping a proposed lower bound m ≤ T.

* If the word costs at least m it cannot refute m.
* Otherwise at least one equality in E(w) must be forbidden by the new problem to refute this word using this vocabulary.
* An empty E(w) forces the program to retreat to the cost of this word or below. The original restrictions can exclude a word even when it contains no midpoint.

Let H be a set of index triples whose equalities have been proved impossible in a target window. The resulting lower bound is

    L(H) = min({T} ∪ {cost(w) | cost(w) < T and H ∩ E(w) is empty}).

**Proof.** If a target window had cost below L(H), its increment word would appear in the enumeration because its cost is below T. All its prohibited equalities are absent, so its cost participates in the minimum. That contradicts being strictly below the minimum. Additional target restrictions may make the bound loose. If H shrinks, L cannot increase.

The program drops a word whenever a retained word of no greater cost has a subset of its equalities. Whenever the former is allowed by H, so is the latter. The minimum is unchanged. The [source verifier](verify.py) checks every retained witness, the transposed bit arrays, their precomputed unions and coverage of every cheaper word, independently of the pruning algorithm. The compressed rule can be used without generating a single new word. It reads the first uncovered cost in increasing order, or retains T.

In fact this computes the exact minimum for the relaxed window with just H. If the minimum is below T the corresponding word attains it. If the result is finite T, an old optimal witness avoids all midpoint equalities and hence satisfies H. If T is infinite and all words are covered there is no feasible window. This explains why direct eight-edge reconstruction gives identical bounds and can eventually tie the frozen program.

## One learned statement, two different prices

For four gaps beginning with 1,2 the old bound is 8. The following five rows survive compression. A triple such as (1,2,4) refers to positions in the prefix sums, not to the sums themselves.

| Prefix sums | Cost | Equalities, any one of which rules out this word |
| --- | ---: | --- |
| 0 1 3 4 5 | 5 | (1,2,4) or (2,3,4) |
| 0 1 3 4 6 | 6 | (0,2,4) |
| 0 1 3 6 7 | 7 | (0,2,3) |
| 0 1 3 4 7 | 7 | (1,3,4) |
| 0 1 3 5 7 | 7 | (1,2,3) or (2,3,4) |

**Route.** A prohibited repetition consists of two adjacent blocks with equal toll and equal numbers of arcs. Only triples with j−i = h−j are certified. This rules out the first two rows. The third survives because two arcs can cost the same as one. The answer is **7**. The first assessment optimum starts with tolls 1,2,3,1, attaining seven. Its full toll is 24, while blind reuse reports 30.

**Tree.** In the first four edges of the first assessment spine, vertices 1,2,3 are marked observers. If xᵢ + xₕ = 2xⱼ, the unique paths from j to i and h have equal length. A marked j forbids that equality, regardless of arc counts. Every row is ruled out and **8** survives. Later in the same tree vertex 5 is unmarked and two successive edges have length one. The source would declare their initial pair impossible. The optimal tree costs 28, while blind reuse reports 30.

## Why it is safe to prune

For a candidate step b after step a, subtract the already paid a from the applicable L. The remaining suffix needs at least its own unconditional lower bound. Their edge ranges are disjoint. Maximize over applicable windows and the immediate step plus the cheapest continuation. Backward induction on the number of remaining edges proves each computed price necessary. The first step minimizes over unknown second steps. The tree also reserves one unit for each pending side edge. Graph search can independently bound the cost of entering unvisited vertices. Only branches unable to improve the incumbent are skipped.

Each target has a different final verifier. A route must start at zero, visit every vertex once, use existing directed arcs and pass a direct block-sum check. A tree is reconstructed and traversed from every observer. The separate optimality tests search for any cheaper answer without the transferred rules. The [audit](audit.py) also reconstructs every projected table directly and checks all 1,024 possible hypothesis sets at four edges.
