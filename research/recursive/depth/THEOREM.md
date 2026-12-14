# How depth can grow after rule pairs run out

## Statement and scope

Start with the 512 [catalogue](../codes/results/fit.json.gz) entries of widths two through four. Use exactly the [8H-A composition rule](../certificates/THEOREM.md). Two maps can join if their middle automaton agrees exactly. Admit a result only if its outer rules are nontrivial and in distinct symmetry classes, both endpoints matter, zero maps to zero, every binary triple occurs, and the update identity holds. Any admitted result may be used on either side.

**The set of directed rule pairs reachable by this procedure, at any finite depth and width, has exactly 220 members.** It contains 72 directed pairs of symmetry classes. Removing all starting maps for a single ordered pair and asking whether that pair can be recovered at any width succeeds in exactly 65 of 172 cases. These are properties of this catalogue and inference system. Other starting sets and other constructions need separate analysis.

## Why four waves are sufficient for the upper bound

Call a map's first depth the least height of a binary composition tree for its complete statement, including width and truth function. Leaves have height zero. A node with child heights i and j has height 1 + max(i, j). At each wave the search joins every ordered pair with the preceding wave's frontier on at least one side, using only maps available before this wave. Each pair is tested once. A duplicate statement has the same possible continuations wherever it appears. Induction therefore gives all maps of first depth at most g after each complete wave g.

The [independent enumeration](results/audit.json) checked all 70,260 eligible ordered joins in waves one through four, including failures and duplicates. It reconstructed the candidate set in each wave and found zero omitted joins. It recomputed the truth functions from their parents. The [archived graph](results/graph.json.gz) contains 9,632 distinct maps by the end of wave four. There are already 220 different rule pairs in wave two's cumulative set.

Let S = {29, 71, 76, 205} and T = {4, 200}. Every new map of wave four has a pair in S × T. Among all maps known through wave four the following two facts hold.

1. No map ends in S.
2. Every map starting in T ends in T. The only such pairs are 4 → 200 and 200 → 4.

Take any first appearance after wave four. At least one parent first appeared at or after wave four, or the proposed map would already have been tested. Inductively that parent has its pair in S × T. It cannot be the second parent, because no possible first parent ends in S. As the first parent, its target lies in T, so the second parent ends in T as well. The child therefore also lies in S × T and preserves both facts. This proves the invariant for every later wave. All eight pairs in this rectangle are already present. The [calculation](bounds.py) computes the smallest set closed under these possible extensions, using the observed frontier and even allowing extensions that might fail the map checks.

This argument does not require exhausting the sixth wave. It does not bound the number of distinct maps, widths or derivations within the rectangle. First appearances are the relevant quantity. A later alternative proof of a familiar map can never add a continuation that required that particular proof.

## The removal experiment

For each initial pair, suppress all its original maps. A derived map survives if **any** recorded derivation has **both** parents available. Every edge increases width, so scanning successful derivations in increasing child width computes this exactly on the graph. Two implementations agree, one using a bit per removal case and one rebuilding the set for each removal.

Why are the 65 recoveries final? Any proof needing a join still untried after wave four contains a node in S × T and can only continue within S × T. This remains true for alternative proofs of an already familiar node. Suppressing a leaf cannot add new recipes. Only three original pairs are in the rectangle, 76 → 4, 76 → 200 and 205 → 200. The recorded graph already recovers each after its removal. Further joins cannot change any of the other 169 answers.

## An unreachable pair with a valid direct construction

[Three original encodings](results/counterexample.json) give the following path. The integers encode Boolean truth tables with the output at input x stored in bit x. Indices refer to the zero-based catalogue sorted by width, table, source and target.

| Index | Width | Table | Directed pair |
| ---: | ---: | ---: | --- |
| 396 | 4 | 61,164 | 237 → 223 |
| 168 | 4 | 15,400 | 223 → 200 |
| 78 | 4 | 1,652 | 200 → 4 |

Both binary groupings fail an intermediate admission test. The first two maps together satisfy their update law, but never emit 111. The last two satisfy the law and emit all triples, but 223 and 4 are equivalent under the chosen symmetries. The full map of width 4 + 4 + 4 − 2 = 10 passes every final condition. The [scalar checker](counterexample.py) directly evaluates all 4,096 local words for the full update law, and all 512 words for each intermediate. The full pair 237 → 4 is absent from the 220 and outside S × T. The upper bound rules out any alternative strict derivation from this seed set.

The [direct control](results/bounds.json) tested all 31,052 three-map paths with matching middle rules and distinct outer classes. Combined with the initial and one-step results it reached 221 pairs. Its extra pair belongs to a symmetry-class pair that was already represented. This comparison changes the admission rule for intermediates. It leaves the final standard of proof intact.

## What the long chain proves

The [depth-first probe](descent.py) saved the full sequence in [descent.json](results/descent.json). Each leaf passed exhaustive verification. For every prefix, substituting one update identity into the next establishes the composite update identity. The symbolic checker also compared both sides directly. The recorded pair of endpoint witnesses and eight triple witnesses at each step can be checked with scalar arithmetic alone. The function `check_chain` replays them without using decision diagrams. Equality on all local words implies the ring identity by applying it at each position.

Ten compositions give eleven width-four leaves and final width 4 + 10 × 3 = 34. The last two targets keep recurring while the functions change. The last result loses an endpoint under every one of its ten possible continuations. No maximum depth claim follows for the remaining branches.
