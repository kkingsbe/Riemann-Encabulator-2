# Study 8H-B. Which intermediate checks can wait?

**The solver learned a safe filter that retained all 1,754 successful paths on three held-out panels.** Strict intermediate admission lost 390 of them. The learned filter reduced logical work by 50.50% to 82.26% against direct construction. Under equal work budgets, the empirical selector tied it and the fixed order solved 47 more assignments overall. An independent performance advantage from proof guidance remains unestablished.

**Proofs did matter for generalization of the complete set of word conjectures.** Enforcing all the regularities learned from development would have rejected 1,143 valid assessment paths. The independently certified set rejected zero. The cheaper selected program used only the endpoint and coverage rules. Keeping these two comparisons separate is essential.

[Locked protocol](PROTOCOL.md) · [Proofs and example](THEOREM.md) · [Fitted hypotheses](results/fit.json) · [Results](results/summary.json) · [Audit](results/audit.json) · [Roadmap](../ROADMAP.md)

## What was learned

Let A, B and C be compatible encodings between binary cellular automata, applied in that order. The prefix applies A then B. The suffix applies B then C. The [evidence store](evidence.py) records each intermediate separately with its parent indices, output words, endpoint dependence, class relationship and pending obligations. Its update identity follows from the [earlier theorem](../certificates/THEOREM.md). Pending obligations disqualify a map as a finished answer. They need not disqualify its use inside a longer construction.

The [learner](induce.py) proposed necessity of both endpoints, coverage of all eight triples and different source and target symmetry classes for each role. Three conjectures failed on actual successes. The [237 → 4 case](../depth/results/counterexample.json) alone disproved mandatory prefix coverage and mandatory suffix class difference. The program also generated disjunctions of emitted four-bit words. A failed conjecture is weakened by extending it with observed words before the search removes redundant clauses.

| Role | Empirical minimal clauses | Concrete refinements | Abstract refinements | Certified minimal clauses |
| --- | ---: | ---: | ---: | ---: |
| Prefix | 65 | 15 | 125 | 13 |
| Suffix | 36 | 13 | 262 | 17 |

Refinements count updates to a set of hypotheses. A single update can rule out many clauses. The [independent checker](proof.py) validated soundness and minimality and verified completeness within the graph abstraction. A necessary condition can hold at every width without being sufficient for a solution. The [theorem note](THEOREM.md) distinguishes a finite observation, an abstract countermodel and a certified implication.

The [program search](policy.py) scored 105 ordered filters on the same 17,188 development paths per method. The proof-guided run required certificates. The empirical search received the same path labels and candidate budget, without proof rules or abstract countermodels. Both selected these steps.

1. Check both endpoints of the suffix.
2. Check both endpoints of the prefix.
3. Require every output triple in the suffix.
4. For survivors, check the complete map against all original requirements.

The first three tests are necessary. All approvals still require the final verifier. The fixed comparison reverses steps one and two. Its acceptance set is identical. The strict control demands that either the prefix or the suffix qualify as a complete map before trying the final composition. The direct control constructs the complete map without filtering. The one-test comparison checks just the prefix endpoints. The two word-basis diagnostics check both roles' endpoints and all word clauses, with no separate coverage test.

Removing the 237 → 4 example and the 40 extensions of the 14 [8H-A failures](../certificates/results/counterexamples.json) left 17,147 paths. Refitting yielded the same word bases, surviving obligations and ordered program. The famous example is useful for explaining the result. The remaining data suffice to reproduce it.

## Assessment on reserved source families

Before fitting, the [generator](domain.py) confined every development rule position to eight symmetry families. A total of 17,188 paths yielded 2,196 verified completions. Each assessment path starts in a family absent from all development positions. Some internal and target families can recur. The 512 smaller maps and 6,513 larger ones were available in earlier studies. This tests family transfer for new three-map constructions in a known domain.

| Width | Source families | Paths checked | Valid | Lost under strict | Pairs strict / learned | Family pairs strict / learned |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 11 | 18 | 13,656 | 924 | 148 | 39 / 47 | 16 / 19 |
| 13 | 19 | 27,544 | 436 | 158 | 27 / 32 | 10 / 13 |
| 16 | 18 | 14,100 | 394 | 84 | 42 / 48 | 15 / 18 |

Width 11 uses every eligible permutation of 4,4,5 and width 13 uses every eligible 5,5,5 path. Width 16 uses 6,6,6 with at most 128 sampled paths per directed pair from 6,181,974 possibilities. Absence on the last list cannot establish impossibility over all sixteen-bit paths. The [input seal](results/lock.json) includes the family inventory. The [fit](results/fit.json) binds development data. The [assessment seed](results/seed.json) binds the fit and was drawn after fitting. This is a local record. The protocol discloses the earlier design checks, including the identical selected programs.

### What the four extra families mean

Across the union of panels the certified method solved 31 directed family pairs against 27 under strict grouping. The difference was 36 → 4, 46 → 34, 128 → 160 and 160 → 128. The last was absent from 8H-A2's 72 family pairs, which used only smaller leaves. All four were already represented among the enlarged inputs, as were all 14 distinct literal pairs added relative to strict across the separate panels.

A [post-assessment proof](THEOREM.md) explains the limit. Every valid three-map result blocked by both strict groupings has the same family relation as its first map. In 354 of the 390 cases even the target rule itself was identical. The other 36 had a symmetry-equivalent target. Thus these gains solve requirements at specific widths. They do not establish expansion into an entirely new family relation.

## Equal budgets

For each width, every method received the same 128 permutations per directed pair and a fresh budget of 24 times 2^width logical units per assignment. The panels have 128, 130 and 116 directed pairs respectively. The total was 47,872 assignments including unsolvable tasks. Each search stopped at the first fully paid solution or budget exhaustion. Totals over shuffled searches measure repeated use on these lists. No independent population or significance claim follows from the 128 orders.

| Method | Solves at 11 | At 13 | At 16 | All solves | Valid paths lost in census | Census work |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Direct | 3,145 | 933 | 2,091 | 6,169 | 0 | 2,745,711,104 |
| Strict | 2,994 | 1,294 | 3,054 | 7,342 | 390 | 962,405,352 |
| Prefix endpoints | 3,796 | 2,117 | 3,556 | 9,469 | 0 | 1,189,750,784 |
| Fixed order | 4,630 | 3,406 | 5,509 | 13,545 | 0 | 559,069,696 |
| Selected with proofs | 4,634 | 3,405 | 5,459 | 13,498 | 0 | 562,782,208 |
| Selected without proofs | 4,634 | 3,405 | 5,459 | 13,498 | 0 | 562,782,208 |
| Certified word basis | 4,021 | 3,019 | 5,262 | 12,302 | 0 | 617,081,702 |
| Empirical word basis | 1,737 | 223 | 4,034 | 5,994 | 1,143 | 349,967,001 |

The certified selection beat direct and strict at all three widths. It tied the empirical selector. Against the fixed order it gained four assignments at eleven bits and lost one and fifty at thirteen and sixteen bits. The predeclared superiority criterion failed. The empirical word basis achieved its low cost by missing solutions, so it fails the retention requirement.

| Width | Direct work | Selected work | Saved | Fixed work | Per-task budget |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 11 | 76,442,112 | 37,838,848 | 50.50% | 37,714,432 | 49,152 |
| 13 | 504,180,736 | 89,460,736 | 82.26% | 84,918,272 | 196,608 |
| 16 | 2,165,088,256 | 435,482,624 | 79.89% | 436,436,992 | 1,572,864 |

Census work charges processing each path once irrespective of budget. It is independent of shuffled early stopping. A width-k table costs 2^k rows to construct, 2^k for both endpoint comparisons, 4 times 2^k for triple coverage and the same for the update identity. Word support costs 8 times 2^k plus clause checks. A grouping can reuse tables within one path. See the [accounting rules](PROTOCOL.md). These are simulated work savings. We have no measured deployment speedup.

## Verification and provenance

The [runner](run.py) built shared evidence using the exhaustive enumerator from 8H-A2. The [independent audit](audit.py) recomputed all partial signatures and reconstructed each final table using [the other grouping](review.cpp) in natural input order. It checked the update identity on all 4,710,662,144 assessment words including rejected candidates, matched table hashes and recomputed bills and budgeted solves with a scalar interpreter. Replay reproduced the fitted programs, candidate histories, evidence and scores. The [family analysis](limit.py) was added after assessment and has its own [record](results/limit.json).

[Development records](results/development.json.gz) · [Width 11](results/11.json.gz) · [Width 13](results/13.json.gz) · [Width 16](results/16.json.gz)

The [training clock](results/training_clock.json) measured 1.26 s for evidence, 0.18 s for empirical fitting and 0.76 s for certified fitting including proof checking. Each scored 1,804,740 program-path combinations. The [assessment clock](results/timing.json) records evidence construction separately from simulating all methods. The independent audit took about 25 seconds on the original machine. The locked source list excludes the independent audit, later analysis and tests.

## Reproduce

Run from the fork root with Python 3.12, NumPy and a C++17 compiler. The recorded run used Windows 11, Python 3.12.14, NumPy 2.3.5 and Clang 22.1.1. Linux builds use CXX or g++. Set OPENBLAS_NUM_THREADS, MKL_NUM_THREADS and OMP_NUM_THREADS to 1. Preserve LF line endings for locked files.

```sh
python -B -m unittest research.recursive.conjectures.test_conjectures
python -B -m research.recursive.conjectures.run replay
python -B -m research.recursive.conjectures.audit
python -B -m research.recursive.conjectures.limit
```

Use a new empty destination for a fresh seed. Assessment changes the width-16 sample and all paired orders. The local archive remains intact.

```sh
python -B -m research.recursive.conjectures.run lock fresh-dir
python -B -m research.recursive.conjectures.run fit fresh-dir
python -B -m research.recursive.conjectures.run test fresh-dir
python -B -m research.recursive.conjectures.audit fresh-dir
python -B -m research.recursive.conjectures.limit fresh-dir
```

The [workflow](../../../.github/workflows/recursive-research.yml) includes these checks. All 172 local regression tests passed, including 20 new tests. Remote Linux CI was not run.

```sh
python -B -m unittest research.recursive.conjectures.test_conjectures research.recursive.depth.test_depth research.recursive.certificates.test_certificates research.recursive.residual.test_residual research.recursive.selection.test_selection research.recursive.economy.test_economy research.recursive.constraints.test_constraints research.recursive.structural.test_structural research.recursive.ranking.test_ranking research.recursive.routing.test_routing research.recursive.library.test_library research.recursive.scaling.test_scaling
```

## Decision

Advance to the design of 8H-C. Test whether a fresh solver can compile a verified result into a useful new operation that changes what it discovers next. Retain direct construction, the fitted empirical method and the strongest fixed rule as controls. The language, abstraction and proof principles here were supplied by researchers. Autonomous invention of a better discovery method remains open.
