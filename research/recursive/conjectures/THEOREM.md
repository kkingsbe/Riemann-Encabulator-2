# Which obligations survive composition?

## Arbitrary widths

Take three normalized binary sliding maps A, B, C of finite widths p, q, r with matching update rules X → Y → Z → T. Each leaf meets all original requirements. Write P = B ∘ A for the prefix, S = C ∘ B for the suffix and F = C ∘ B ∘ A. Suppose F is a valid map of the declared width p + q + r − 2. Call two rules equivalent if their [representatives](../codes/truth.py) under reflection and color exchange agree.

**Claim 1.** Both P and S must depend on both extreme input bits. S must emit every output triple. P may lack a triple. Either intermediate may connect equivalent rules.

To prove the first assertion, write F = C ∘ P. Flipping the extreme left input can affect only the first P window. If P ignores its extreme left bit, F must also ignore that bit. Now write F = S ∘ A. Only the first A output could change, so S must respond to its extreme left input. Reflect the argument for the other endpoint. Every output triple of F is a triple of S evaluated on an input produced by A. Restriction of S's input set cannot add an output triple. These arguments are independent of truth-table size.

The [8H-A identity](../certificates/THEOREM.md) passes to P, S and F by substitution. Normalization passes by evaluating at zero. Coverage and pair eligibility are separate checks. The [8H-A2 example](../depth/results/counterexample.json) 237 → 223 → 200 → 4 has a prefix missing 111 and a suffix whose outer classes coincide. The complete map satisfies all requirements. The path with catalogue indices (67, 78, 69) shows the prefix class restriction can fail too. All examples have fully verified leaves.

The [learner](induce.py) proposed each intermediate check as a necessary condition. Development successes refuted three of eight. The [checker](proof.py) requires the two endpoint arguments and the restriction argument for the five survivors. These proof rules were supplied by the investigators.

## Four-bit word theorems

A word clause names a nonempty set of four-bit output words. It asserts that a particular intermediate must emit **at least one** of those words if the final composition succeeds. For example, every viable prefix must emit 0010 or 0011. An isolated occurrence of 1 after a long zero run has one of those continuations. If the suffix must emit 111, some occurrence of 111 on a zero-padded input must be preceded by 0 and some occurrence must be followed by 0. Thus both 0111 and 1110 occur, possibly at different positions.

**Claim 2.** Every certified clause holds at any finite width. The list is minimal under literal deletion and complete within the specified graph abstraction.

Construct a directed graph with the eight binary triples as vertices. Each emitted four-bit word gives an edge from its leading triple to its trailing triple. Any witness to an edge can be embedded in a sufficiently long zero-padded input. Locality preserves the witness. Normalization makes the output zero outside a finite interval, so the edge lies on a walk from 000 back to 000. The edge 0000 is present. All used vertices are therefore connected in both directions to 000. A viable prefix uses a nonzero vertex by endpoint dependence. A viable suffix uses all eight vertices by Claim 1.

To disprove a clause within this abstraction, forbid every named edge and keep the component reachable from 000 in both directions. If 0000 remains and the component has the required vertices, its internal edges form a countermodel. Otherwise every abstract support must hit the clause. The converse follows because any permitted support is contained in this maximal component. An abstract countermodel need not be realizable by a sliding map. A graph argument can establish necessity for all finite widths, but the failure of that argument cannot by itself refute a conjecture on real maps.

The [search](induce.py) starts with singleton clauses. Each counterexample removes every disjoint clause. It adds one emitted word in every possible way to each such clause, then removes supersets. This preserves all minimal hitting sets by induction. Any set hitting the old models contains a previous minimal set. When that set misses the new model, at least one element of the new model must be added. Concrete examples precede graph countermodels.

A [separate algorithm](proof.py) enumerates all 65,536 edge subsets per role with Boolean transitive closure. It finds 384 admissible prefix supports and 280 suffix supports. It checks every learned clause against every admissible support. For each literal it records a support hitting only that literal in the clause, so no literal can be deleted. It then verifies that the supersets of the learned clauses and the subsets of complements of admissible models partition the entire mask space. Of 65,535 nonempty clauses per role, 62,368 are sound for the prefix and 65,256 for the suffix. The respective bases have 13 and 17 members. This is a completeness statement for that abstraction and language only.

Each row below is one disjunction. Rows are required jointly. The [fitted record](results/fit.json) includes the exact masks, proposed clauses, counterexamples and minimality witnesses.

### Prefix basis

```text
0000
0001
1000
0010 or 0011
0100 or 1100
0011 or 0100 or 0101
0010 or 0110 or 0111
0100 or 0110 or 0111
0011 or 0100 or 1011
0010 or 1010 or 1100
0010 or 1100 or 1101
0010 or 0110 or 1110
0100 or 0110 or 1110
```

### Suffix basis

```text
0000
0001
0111
1000
1110
0010 or 0011
0011 or 0101
0100 or 0101
0010 or 1010
0011 or 1011
0100 or 1011
1010 or 1011
0100 or 1100
1010 or 1100
0010 or 1101
0101 or 1101
1100 or 1101
```

### A developmental regularity that fails

All successful development prefixes emitted 0101 or 1001. A valid held-out eleven-bit construction at indices (101, 230, 671) emits neither in its prefix. Its rules are 23 → 132 → 128 → 160. Its suffix also contradicts the empirical requirement to emit 0011. These are actual counterexamples to generalization. The [record](results/limit.json) contains both four-bit supports. The certified basis retains the solution.

## Why three maps cannot add a new family relation by delaying checks

**Claim 3, derived after assessment.** If a valid three-map construction fails strict admission under both binary groupings, the first original map already connects the same pair of symmetry families as F. This conclusion holds at arbitrary finite widths.

The suffix S already satisfies the update law, normalization, both endpoint requirements and triple coverage. If Y and T were in different families, S would meet all checks and the grouping S ∘ A would be admitted. Thus failure of that grouping forces Y and T to be equivalent. The first map A connects X to Y, which is the family relation of X to T. The literal target rules can still differ. The declared width can grow.

The [post-run calculation](limit.py) enumerates every equality pattern represented by four class labels and all Boolean assignments to the six shape obligations compatible with the independently checked rules. It retains 48 labeled states in which both groupings fail. The first edge is the only edge that matches the final family relation in every such state. All 390 blocked assessment successes obeyed the claim. In 354 the first edge had exactly the requested target rule. In 36 its target was equivalent. Removing the suffix coverage assumption from the abstract derivation removes the guarantee.

The claim covers a three-map chain compared with strict admission under **either** grouping, with the same available leaves. It does not impose a universal limit on longer constructions, other operations or the discovery of a method. The 8H-A2 ceiling of 220 concerned a smaller starting set. Changing the starting set changes that comparison.
