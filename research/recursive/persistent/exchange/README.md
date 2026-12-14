# Closed Loop 7I · A proof strategy crosses fields

**14 December 2026 · [Blocker 6](../../BLOCKERS.md) passed its bounded exit test.** A strategy trained entirely on graph coloring reduced typical proof size by **9.30% on fresh graphs** and **7.82% on finite-field point counts**. Every one of the 6,144 assessment answers agreed with all 15 controls and passed independent verification. The advantage survived an increase in difficulty in each field. One level cost more in total. Fitting the strategy cost much more than the assessment saved.

[Protocol](PROTOCOL.md) · [Worked proof](THEOREM.md) · [Failed pilots](pilots/README.md) · [Method](results/training/method.json) · [Decision](results/decision.json)

## What transferred

To prove an exact count, the solver partitions a problem into cases. It must cover every possibility. A good choice of the next variable can force many more values or expose a contradiction early. The [learner](learn.py) evolved a 21-coefficient rule for making that choice over twelve generations on 512 six-color graphs. Each candidate was judged by the size of independently checked proofs. The [lineage](results/training/lineage.jsonl.gz) retains all mutations, scores, selected parents and winning programs.

Before development the runner froze method `07e326bb`. A new solver used that identical rule on five-color graphs and on systems of equations to avoid over the seven-element field. The search sees finite lists and incompatible pairs. The [adapters](domains.py) and every domain-specific service are human-supplied and listed in the [protocol](PROTOCOL.md). The [checker](review.cpp) starts from the original questions and reconstructs every case. All target questions resist simple relabeling as graph colors. See the [three-site argument](THEOREM.md).

## Evidence

The [source lock](results/lock.json) precedes a [control-only screen](results/screen/summary.json). At each of six levels a hindsight switcher saved 5.99–10.24% over the best fixed rule on that level. The [development gate](results/development/summary.json) passed on 1,920 new problems with 9.16% savings on graphs and 8.72% on the field. The [assessment](results/assessment/summary.json) then used 1,024 fresh questions per row. The same measured difficulty and headroom checks passed again. All keys, proofs and case-level charges are archived.

| Domain and size | Best fixed | Fixed nodes | Learned nodes | Saving | Adjusted interval | Room | Win / tie / loss |
| --- | --- | ---: | ---: | ---: | ---: | ---: | --- |
| Graph 20 | force | 17.02 | 15.64 | 8.09% | 6.85–9.24% | 6.04% | 558 / 305 / 161 |
| Graph 24 | tight_ratio | 24.66 | 22.29 | 9.63% | 8.35–10.97% | 7.95% | 668 / 152 / 204 |
| Graph 29 | tight_ratio | 34.97 | 31.41 | 10.17% | 8.76–11.56% | 8.33% | 671 / 111 / 242 |
| Field 23 | force | 18.13 | 17.02 | 6.15% | 5.07–7.22% | 7.25% | 555 / 249 / 220 |
| Field 27 | tight_ratio | 26.33 | 24.18 | 8.19% | 6.97–9.34% | 7.62% | 664 / 136 / 224 |
| Field 31 | tight_ratio | 34.59 | 31.45 | 9.09% | 7.90–10.27% | 7.51% | 726 / 88 / 210 |

Nodes are geometric means. The combined saving was **8.56%**. The intervals resample whole paired questions 12,000 times, reselecting the best aggregate fixed rule each time and adjusting for six comparisons. Room measures the opportunity to switch among fixed controls on each individual question. A new rule can exceed that benchmark. In 1,576 assessment problems the count was positive and in 4,568 it was zero. Typical gains remained positive on each subset at all six levels. These intervals describe fresh problems for one frozen method. They do not estimate variation across independent training runs.

**Total cost.** Against the lowest arithmetic total selected separately at each level, graph savings were 7.35%, 2.21% and **−1.57%**. Field savings were 6.91%, 8.08% and 7.99%. Learned proofs consumed 381,286 nodes against 389,386. The [largest reversal](THEOREM.md) alone cost 4,169 extra nodes. The [training ledger](results/training/summary.json) records 12,151,109 nodes in 298,496 checked practice proofs for a saving of only 8,100 assessment nodes. The study provides no evidence of net cost recovery here.

**Reproduction.** Across screening, training, development and assessment, 450,560 verified proofs covered 10,112 questions. The [timing record](results/timing.json) reports 36.48 seconds elapsed with five workers including compilation and 101.98 CPU seconds for Python and the two native programs, excluding compiler CPU. Nodes are proof steps, with propagation and scoring inside each node. No wall-speed claim follows.

**Removal and restoration.** The [audit](results/audit.json) separately reran all 6,144 cases with the level control and again with the reloaded rule. Both reproduced the original certificates exactly. In an exploratory ablation, removing the last feature made typical proofs 2.72–5.93% larger than the best fixed rule. Using it alone also lost. A simple two-feature rule designed after inspecting the result saved 3.68–6.49%. That is a useful challenge to how much learning was necessary.

## Replay or use the method

From the repository root use Python 3.12, NumPy 2.3.5 and a C++17 compiler. Use a Visual Studio x64 developer shell on Windows or g++ on Linux. The runner builds temporary binaries. Replay compares all non-timing evidence including the full training history. The audit checks the [interventions](audit.py).

```sh
python -m unittest research.recursive.persistent.exchange.test_exchange
python -m research.recursive.persistent.exchange.study replay --workers 4
python -m research.recursive.persistent.exchange.audit
python -m research.recursive.persistent.exchange.run verify research/recursive/persistent/exchange/example.json
```

To use the [frozen method](run.py) on a new draw or on a question with your own definition and hypotheses, choose unused outputs. See the `question` field in [example.json](example.json) for the input to `prove`. The verifier checks both mathematical validity and exact reproduction by the frozen program.

```sh
python -m research.recursive.persistent.exchange.run sample product-avoidance 2 trial-01 ../field.json
python -m research.recursive.persistent.exchange.run verify ../field.json
python -m research.recursive.persistent.exchange.run prove ../question.json ../answer.json
python -m research.recursive.persistent.exchange.study run --out ../new-transfer --workers 4
```

## What remains open

The six bounded tests ran in separate experiments. This one transfers a strategy inside a shared representation. It does not show that a system can invent the interface, choose its next domain, pay for repeated learning or sustain improvement. The next [roadmap](../../ROADMAP.md) test should combine these abilities in a single persistent run and measure the first link that fails.
