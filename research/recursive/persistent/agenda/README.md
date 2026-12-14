# Closed Loop 7H · The engine chooses the next question

**[Blocker 5](../../BLOCKERS.md) passes its bounded exit test.** Across 192 new mathematical theories the engine ran ten consecutive research cycles per theory. It diagnosed delays in its own proofs, invented replacement rules, compared them on practice data and chose where to investigate next. It proved **84,996** additional consequences on unseen problems in two parallel steps. The strongest control, which committed to its topics in advance but could still invent methods, proved **68,237**. The advantage was 28.76% and 16.78% in the two families.

[Protocol](PROTOCOL.md) · [Design lock](results/lock.json) · [Worked example](THEOREM.md) · [Assessment](results/assessment/summary.json) · [Proof and decision audit](results/audit.json) · [Stress tests](results/stress.json)

## What the system controlled

Each theory starts with five local growth laws on the integer lattice. A law says which occupied sites suffice to force another. For instance, two consecutive occupied sites might force the next site in their column. A proof program can translate any known law, including one published in an earlier cycle. The resulting implication can be used in the same way as an original axiom.

The [investigator](engine.py) receives the five laws and sixteen unlabelled practice squares of side 11. There are no supplied target lists, lesson sequences or solutions. Its [research procedure](research.py) records when sites become provable, identifies late premises, and asks whether a different set of facts could make a particular inference sooner. It constructs alternative proof programs from the derivations it observed. It tests its best prospects, publishes a checked law, then starts another investigation with that law available.

In [one trace](THEOREM.md) the first new law itself became the next target. Two of its premises arrived late together. Trying the favorite added 57 practice consequences, trying an alternative added 82. The engine took the alternative. In the next cycle it turned to a different axiom and used its new law in the solution.

Humans supplied the mathematical universe, initial laws' distribution, practice sampler, two-layer objective, inference operation, premise limits, ranking and stopping algorithms, controls and evaluation. The engine selected concrete questions, constructed their methods and allocated trials. The experiment leaves open autonomous selection of a mathematical field, invention of an evaluation criterion and unbounded research.

## What the examiner measured

The [runner](study.py) committed all journals and published proofs to a [seal](results/assessment/seal.json) before drawing the independent [examination key](results/assessment/examination-key.json). The [examiner](review.py) accepts data-only hypotheses and proof instructions. It reconstructs the proof backwards against the original axioms using no learner code. It generates twelve new periodic squares of side 17 per theory, computes every consequence of the original laws to saturation, and tests the published library for exactly two parallel layers.

Each distinct board and site newly proved within those two layers counts once. A ground implication says that the board's initial conditions eventually force that site. The 84,996 instances are consequences of **1,920 general rules**, of which 1,915 added at least one held-out consequence when introduced. The best fixed-topic control also introduced 1,915 useful rules. The difference lies in how much the rules proved. This is a synthetic parallel proof problem. All ground conclusions are obtainable by unrestricted iteration of the original laws.

The [source lock](results/lock.json) has canonical SHA-256 `467f616fcebf41ee7a5e9a0252b0b5bfa352ab8ad1c12501bb659b7d7b99424b`. Exploratory runs informed the design. The [controls-only screen](results/screen/summary.json) left ample optimistic room for improvement in each family. On [development](results/development/summary.json), 24 theories per family, gains were 32.82% and 11.90%. Only then did assessment begin. The original polynomial reserve was untouched.

## Assessment

Each family contains 96 fresh theories. Five binary rules define the first family. Three binary and two ternary rules define the second. Repeated theories up to square symmetries were excluded across all stages. The same theory, practice and examination boards were used by each competitor.

| New consequences beyond two primitive layers | Binary | Mixed |
| --- | ---: | ---: |
| **Autonomous research** | **57,026** | **27,970** |
| Fixed initial ranking | 32,915 | 19,575 |
| Fixed initial coverage portfolio | 33,923 | 19,632 |
| Precommitted topics, adaptive methods | 44,287 | 23,950 |
| Random question and method | 8,804 | 4,739 |
| Best of six random questions | 19,014 | 9,933 |
| Frozen observations, growing proof library | 41,821 | 22,020 |
| Best control picked separately on each theory in hindsight | 47,037 | 25,343 |
| Advantage over best aggregate control | **28.76%** | **16.78%** |
| Paired 97.5% interval | 20.60–36.87% | 8.06–25.11% |
| Wins / ties / losses against that control | 69 / 1 / 26 | 63 / 1 / 32 |

The [scorer](score.py) resampled whole theories 8,000 times, reselecting the best of the six controls within each draw. Both families exceeded 5% relative gain and had a positive lower endpoint. The intervened solver with frozen observations still had permission to invent and use multi-level methods. Fresh observations improved coverage over it by 36.36% and 27.02%. Freezing after cycle five instead cost much less. The intact solver led that version by 3.52% and 2.48%.

### Did it really change direction?

| Recorded behavior | Binary | Mixed |
| --- | ---: | ---: |
| Cycles completed | 960 | 960 |
| Questions considered, counting returns | 34,471 | 43,192 |
| Questions left unselected with reasons | 33,511 | 42,232 |
| Changes of question between cycles | 833 | 818 |
| Chose a different method after testing the forecast leader | 505 | 485 |
| Theories selecting a question absent at the outset | 70 | 61 |
| Theories using an earlier publication in a new proof | 87 | 89 |
| Theories varying the number of probes | 94 | 93 |

All 192 runs passed the successive-cycle check. Of these, 131 chose a target absent at the outset. The remaining 61 could still change priorities among initially visible questions. Three runs reached dependency depth ten. The [audit](audit.py) independently checked that each selected bottleneck occurred, that each measured gain materialized, and that a separate representation reproduced every final implication and every prefix count. It also stopped and resumed a journal in each family. The largest losses to fixed topics were 42 and 45 implications, respectively.

### Budgets and limits

Each method could spend ten cycles, ten publications, 60 probes, 1,800 checks of which premises were missing, 400,000 combinations of possible explanations and 40,000 proposed programs per theory. Both solvers could deploy up to 15 rules in each of two layers. These are equal caps. Actual work varied. The autonomous solver generated 1,080,192 plans and ran 6,356 probes in assessment. The fixed-topic solver generated 1,073,726 and ran 11,519 probes. A probe checks a proof and tests it on the entire practice pool. There is no claim of equal elapsed time or a net cost saving. The [original timings](results/assessment/timing.json) for all arms together were 21.97 seconds for research and 1.20 seconds for review with four workers, excluding later audits.

The engine scores a plan by twice its late-site count plus its earlier-site count. It calibrates these estimates using measured gains per unit of this signal, grouped by proof length and premise count. A group starts with a prior of 20 gained sites for 40 units of signal. It can spend up to twelve probes in a cycle, reserving one for each later decision. After two probes it stops when the next forecast falls below 80% of the best observed gain. It can abstain if no experiment helps.

**Three limitations matter.**

* The adaptive alternatives also did well. Following current demand alone gave 54,223 and 26,868 new implications. Testing six high-demand methods every cycle gave 56,785 and 27,764. The full controller led the latter by only 0.42% and 0.74%, with both descriptive intervals crossing zero. That simpler policy led in development. The evidence favors renewing the agenda. It leaves the benefit of calibration and variable spending uncertain.
* In a [post-assessment check](stress.py), four primitive layers proved 79,570 and 43,780 beyond the two-layer baseline, beating the two-layer portfolios. Six primitive layers scanned 30 templates, like two layers of 15 rules, and proved 142,866 and 90,193. Sequential depth matters. The learned library cannot establish new conclusions beyond primitive closure.
* On separate 23 by 23 boards with 5% starting occupancy the gains over the strongest control were 50.62% and 54.70%. At 25% occupancy they fell to 7.70% and 4.80%. The second dense result fell below the primary 5% threshold. Both [stress checks](results/stress.json) used the original frozen libraries.

## Inspect or reproduce

Use CPython 3.12 with standard library only, from the repository root. Retain LF source bytes. The [journals](results/assessment/journal.jsonl.gz) and [exams](results/assessment/exam.jsonl.gz) are gzip-compressed JSON lines. The smaller [publication file](results/assessment/publications.json) contains every submitted program.

```sh
python -m unittest research.recursive.persistent.agenda.test_agenda
python -m research.recursive.persistent.agenda.study replay --workers 4
python -m research.recursive.persistent.agenda.audit
python -m research.recursive.persistent.agenda.stress
```

Replay rebuilds the archived decisions from scratch using the saved keys. For fresh stages use `python -m research.recursive.persistent.agenda.study run --out ../agenda-new` with a new directory. To run just one autonomous journal, use the following commands. The default seed and ten-cycle cap are independent of the reported study.

```sh
python -m research.recursive.persistent.agenda.run start ../my-agenda --steps 4
python -m research.recursive.persistent.agenda.run resume ../my-agenda --steps 6
python -m research.recursive.persistent.agenda.run status ../my-agenda
python -m research.recursive.persistent.agenda.run verify ../my-agenda
python -m research.recursive.persistent.agenda.run export ../my-agenda --out ../my-papers.json
```

Each row's `questions` lists the outer law, missing offsets, observed delays and proof plans. A plan gives rule indices for the missing premises in order, followed by a forecast index or the structural rejection reason. For each numerical index, `forecasts` records the two site counts and calibrated estimate in hundredths. The ordered `tests` give the measured gains. The `chosen` index, per-question `reasons` and `stop` retain both preferences and rejection decisions. The [local runner](run.py) uses the persistent engine's hash-linked, append-only journal. A restart replays decisions before appending another.
