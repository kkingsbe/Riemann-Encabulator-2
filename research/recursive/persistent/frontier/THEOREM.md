# Why a route proof can survive a change of closures

[Study and results](README.md) · [Solver](solver.py) · [Independent judge](verifier.py) · [Audit](audit.py)

Fix the directed graph and its tolls. Let $C$ be the set of closed arcs. Among paths from zero visiting every vertex once, minimize the sum of tolls subject to avoiding $C$ and all adjacent equal-length blocks with equal sums. Write $V(C)=+\infty$ if no path qualifies. There are ten steps, each with toll 1 through 6. In the implementation 127 denotes infinity, safely above 60.

**Claim.** Each refinement made by the primary solver preserves a lower bound on $V(C)$ for *every* closure set on the graph. After solving one instance, the strongest conclusions reached on its explored prefixes remain available when new arcs close or previously closed arcs reopen.

## A relaxation computed once per solver

Drop closures and forbid only equal neighboring tolls. At endpoint $u$ with remaining vertex set $S$, let $D(u,S,a)$ be the cheapest relaxed suffix with preceding toll $a$. The empty suffix costs zero. Otherwise

$$
D(u,S,a)=\min_{(u,v)\in E,\ v\in S,\ w(u,v)\ne a}
   \big[w(u,v)+D(v,S\setminus\{v\},w(u,v))\big].
$$

Take the minimum over an empty set as infinity. Group candidates by first toll. Only one group can be forbidden by $a$. Thus it suffices to save the cheapest group, its label and the price of the cheapest **different** group. Two paths starting with the same toll would be insufficient. Induction on $|S|$ proves the recurrence. Any legal suffix is a relaxed suffix, so this price is a lower bound even if the next closure set is unknown. The optimizer fills reachable states by recursion. The judge independently fills masks of increasing size using incoming edges.

## A conditional minimum

A term records a simple prefix $p$ starting at zero, its required arcs $A_p$, the remaining vertices, the cumulative prices, and a lower bound $b_p$ on any legal completion. Its value is infinity if $A_p\cap C$ is nonempty and $b_p$ otherwise. A completed path has its exact price. The solver takes the minimum over pending terms and completed paths. Call it $L(C)$.

Initially the empty prefix covers every route at price zero. To refine a prefix, consider **all** base arcs from its endpoint to unused vertices, including ones closed now. A new toll can introduce a forbidden pair of blocks only if the second ends at the new last position $k$. For cumulative prices $s_i$, reject exactly when $s_k+s_{k-2d}=2s_{k-d}$ for some $1\le d\le k/2$. Every surviving child gets the larger of its parent's lower bound and its own paid price plus $D$ for the remaining suffix. A bound above 60 proves impossibility. Distinct children cover disjoint sets of routes.

Every legal completion is still represented. For each $C$, an enabled child requires an enabled parent, and its bound is at least the parent's. Hence $L_{old}(C)\le L_{new}(C)\le V(C)$. If a prefix is disabled, the solver postpones its refinement and restores it before answering another question. A completed path moves into the catalogue with its own required arcs. Neither operation loses a valid completion.

When a legal path of cost $b$ is available and no enabled pending term costs less, $b\le L(C)\le V(C)\le b$. Exhausting enabled terms with no witness proves infeasibility. An elementary degree test can also prove impossibility before scanning. Refinement terminates because prefix length increases and each prefix is expanded at most once on a finite graph. The proof concerns the primary conditional solver. A capped global catalogue instead invokes an exact fallback beyond its cutoff.

## A recorded example

Take the first [assessment network](results/assessment/networks.json), whose identifier begins with `fe31ccff`. Its all-open relaxed optimum is 20. On the first mixed query, the arc from 0 to 2 is closed. The solver retains prefix $(0,2)$, paid toll 1, at lower bound 21. This term contributes infinity to the current query. The cheapest verified path costs 32 and visits the vertices in order

`0 → 4 → 6 → 7 → 5 → 9 → 10 → 8 → 1 → 2 → 3`.

The first search leaves 976 pending terms and one complete witness. The next query reopens the arc. The solver can now expand $(0,2)$ and keeps, among others, $(0,2,8,9)$ with cumulative prices $(0,1,4,5)$ at bound 21. That longer prefix uses a closed arc on the second query. The second optimum is 28. Reusing the first optimum as a universal lower bound would already be incorrect.

## What was independently checked

At the midpoint of every assessment stream, the audit traverses the all-open prefix tree down to the saved terms. It checks coverage, disjointness, guards, cumulative prices, masks and upper limits on the claimed lower bounds against a separately built table. It then withdraws the pending terms alone, preserves completed routes, charges for a smaller checkpoint and permits rediscovery. The intact branch must regenerate the original checkpoint hash, suffix witnesses and total solver bill.

A further refutation runs after all answers have been sealed. It enumerates simple prefixes with sets of compatible queries represented as bit vectors, cutting a branch only by arc availability, the full block constraint or a bound of one per remaining step. A complete path strictly cheaper than any compatible claim fails the audit. This check uses no subset prices. Its access to all queries at once makes it suitable for auditing only.
