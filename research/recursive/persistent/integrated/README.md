# Study 9 · Integrated recursive discovery

**14 December 2026 · The bounded test passed in both families.** The engine twice used a verified change to its own research representation to discover a useful successor. It completed the full A → B → C chain in **313 of 320** paired histories. Each family independently passed all six predeclared comparisons. The benefit depended on repeated structure, and the third cycle was the cheapest stopping point for the tested workload.

[Protocol](PROTOCOL.md) · [Worked proof](THEOREM.md) · [Source lock](results/lock.json) · [Seal](results/seal.json) · [Decision](results/decision.json) · [Roadmap](../../ROADMAP.md)

## What actually improved

Suppose the investigator notices a recurring ordered product. It can name the product, prove what the name means and use it to read the **next** research problem in larger units. The new vocabulary changes which explanations fit into its next search. On [one run](THEOREM.md), a four-letter operation helped it propose an eleven-letter operation. That operation entered a forty-letter one. All three fit the same instruction format.

The [persistent investigator](engine.py) chooses between [variable-length induction](induction.py) and [equal-width segmentation](invent.py). It selects hypotheses, tests them and admits only verified reductions in practice work. The underlying operators, two search algorithms, limits and evaluation remain human designs. The machine changes how it represents the next investigation. It does not edit the search code or invent a new algebra.

Each independent run receives six unsegmented practice strings. The researcher generated schedules with four hidden levels of repeated structure. The linear family uses unequal-length substitutions. The route family uses rotations and reflections indexed by mixed-radix digits. Only after closing both sets of research histories did the runner draw new problems. It evaluated ordered matrix products modulo 101 and minimum costs of routes spelling specified labels. Each frozen C also ran in the other algebra with a differently sampled request and new operators. The shared schedule law and associativity are deliberate bridges. There was no human intervention within any history.

## Two causal links

The table gives counts of useful successors out of 160 per column. On a new 4,096-symbol problem a useful successor saves at least 5% of the products required by its own parent and fits a fixed product budget. A has 2,047 products, B has 511 and C has 204. Direct evaluation takes 4,095. Each learned operation pays for its construction on every problem. Actual nested usage was present at both links in all 320 histories.

| Search for the successor | Linear B | Linear C | Route B | Route C |
| --- | ---: | ---: | ---: | ---: |
| Recursive | **157** | **153** | **160** | **160** |
| Greedy optimizer given the same parent | 141 | 127 | 131 | 112 |
| Greedy optimizer from the start | 105 | 50 | 114 | 76 |
| Wide raw search given the same parent | 75 | 10 | 110 | 21 |
| Wide raw search from the start | 75 | 3 | 110 | 13 |
| Fixed scanner with accumulating library | 0 | 0 | 0 | 0 |
| Most common pair | 0 | 0 | 0 | 0 |
| Random segmentation | 0 | 0 | 1 | 0 |
| Withdraw the last publication and rebuild | 0 | 0 | 0 | 0 |
| Retain it for solving but hide it from research | 0 | 0 | 0 | 0 |

Removal allowed rediscovery. Restoration reproduced every descendant and bill. A zero means the result missed the declared product budget. **If only a 5% improvement is required, both greedy and recursive search succeed at every link**, as does the withdrawal search relative to its reduced starting point. The result concerns the **size of the improvement attainable in a round**. Hiding the previous publication from research while keeping it for solving also weakened the 5%-only outcome. In the linear family just 17 and seven muted runs met that weaker requirement. In the route family 37 and eight did.

## Locked comparisons

Figures in brackets are paired intervals with Bonferroni adjustment across twelve tests. Each uses 12,000 resamples of entire histories and reselects the best aggregate competitor. The first two rows measure percentage points of additional successes against greedy starting from the same parent. The last four measure savings in logical work. For the last three, greedy starting from scratch was the strongest primary control. See the complete [linear](results/linear/summary.json) and [route](results/routes/summary.json) summaries.

| Primary endpoint | Linear family | Route family |
| --- | ---: | ---: |
| Discover B using A | +10.00 pp [3.12, 18.13] | +18.13 pp [10.00, 27.50] |
| Discover C using B | +16.25 pp [6.88, 26.25] | +30.00 pp [20.00, 40.63] |
| Cold C versus B | 37.49% [36.58, 38.27] | 41.93% [40.53, 43.26] |
| Cold C versus best control | 27.05% [24.14, 29.77] | 25.68% [22.35, 29.10] |
| Same C in the other algebra | 26.29% [23.43, 29.08] | 25.42% [22.30, 28.58] |
| Research plus four deployments | **42.46%** [41.00, 43.87] | **43.47%** [42.03, 44.95] |

Cold C used 16,433, 20,680 and 24,804 products across the linear problems as lengths grew from 2,048 to 3,072 and 4,096. The corresponding route totals were 17,329, 21,461 and 25,491. There was room to improve on the controls throughout. A diagnostic given the true hidden generators and all four levels for free needed just 15,375 and 16,987 products on the longest structured tasks. On uniform independent letters C **cost 1.54% and 1.63% more** than literal evaluation. Three linear runs and one route run lost the largest cold comparison to greedy. See the [largest reversal](THEOREM.md).

## How far did it recurse?

The first three cycles were the confirmatory test. Each run continued to six without an edit. The second column below counts a further 5% product reduction on the largest held-out problem. The third and fourth show the [post-study cost](stress.py) of ending research at that cycle and executing the same four requests per run, including every earlier investigation. Costs are in millions of logical units.

| Stop after cycle | Further ≥5% reduction / 320 | Linear total | Route total |
| --- | ---: | ---: | ---: |
| 1 | 320 | 343.98 | 347.41 |
| 2 | 320 | 146.45 | 146.58 |
| 3 | 320 | **117.34** | **109.80** |
| 4 | 306 | 158.44 | 142.44 |
| 5 | 203 | 217.37 | 192.53 |
| 6 | 88 | 296.73 | 264.47 |

Product counts kept falling in aggregate, but library and search overhead overtook the savings. In cycle six, 88 histories actually used **more** products than in cycle five. Another 88 met the improvement threshold. The best stopping point depends on workload. On one long request including research, B already cost less than C in the linear family.

**Simpler recursive alternatives.** Running only variable-length induction reproduced the primary linear success counts. Running only equal-width segmentation reproduced the route counts. Those single-method variants already feed learned instructions into discovery. The [additional cost check](results/stress.json) found induction alone **12.42% cheaper** on linear and **7.26% cheaper** on routes than the combined investigator. Equal-width search alone was cheaper still on routes and much worse on linear. The evidence supports recursive representation reuse. It gives no basis for claiming that always trying both research directions is efficient.

## Integrity and cost scope

The [timings](results/timing.json) cover the locked run with nine workers, 60.56 seconds elapsed and 499.55 CPU seconds. Prices include attempted proposals, verification, library handling, evaluation and recomputation. Experimental orchestration, file I/O and independent audits are outside the logical meter. The savings percentages are modeled work, not measured speedup.

The [audit](results/audit.json) checked 16,625 distinct certificates for 21,760 uses against 1,600 direct evaluations grouped as balanced trees. It also checked the journal after interrupted runs, full program expansion, fork identities and milestone sensitivity. An [alternate runner](replicate.py) regenerated research and recomputed all twelve primary totals in the opposite family order. The [main replay](study.py) checks every canonical record. The original reserved polynomial templates were untouched. Assessment intervals describe these two generators. All results were produced locally.

## Reproduce or start a new investigator

Run from the repository root with Python 3.12 and NumPy 2.3.5. Each new run needs an unused destination. A fresh run has new draws and can fail.

```sh
python -m unittest research.recursive.persistent.integrated.test_integrated
python -m research.recursive.persistent.integrated.study replay --workers 4
python -m research.recursive.persistent.integrated.audit --workers 4
python -m research.recursive.persistent.integrated.replicate --workers 4
python -m research.recursive.persistent.integrated.stress --workers 4
python -m research.recursive.persistent.integrated.run verify research/recursive/persistent/integrated/example.json
python -m research.recursive.persistent.integrated.study run --out ../new-study-9 --workers 4
```

To create a single journal, reopen it after one publication, and transfer the result into a new algebra, use the [session command](run.py).

```sh
python -m research.recursive.persistent.integrated.run start ../my-journal linear my-seed --steps 1
python -m research.recursive.persistent.integrated.run resume ../my-journal --steps 2
python -m research.recursive.persistent.integrated.run deploy ../my-journal fresh-key ../proof.json
python -m research.recursive.persistent.integrated.run verify ../proof.json
```

The next experiment should ask the investigator to decide when another search or a larger library will repay its cost, with changing structure and no access to future scores. This study supports bounded feedback in symbolic product discovery. Open-ended mathematical self-improvement is still unestablished.
