# Closed Loop 7B · Learning the downstream value of discoveries

[Blocker 1](../../BLOCKERS.md) · [Protocol](PROTOCOL.md) · [Development results](results/development/summary.json) · [Audit](results/audit.json) · [Decision](results/decision.json)

**The engine learned to choose blocks whose descendants beat copied spans. Ordinary search still matched or beat the complete solver.** The development criteria failed, so the study stopped before drawing a reserved assessment. The strongest clue for the next test came from removing an extra mutation.

## What changed

[Loop 7](../language/README.md) rewarded immediate hits. Its [practice replay](../language/results/opportunity.json) found that selecting the best immediate probes recovered only five of the 391 extra hits attainable one generation later. Loop 7B keeps the same [verified instructions](../language/algebra.py) and asks what a candidate adds to a descendant.

For each recurring block the engine inserts its learned operand binding into the best current solver. Beside it, the engine inserts an ordinary copied span of the same length at the same position. The two programs retain the same surrounding code. The engine makes an identical additional substitution outside the inserted region. It repeats the comparison with a second substitution on three other practice families. The trials share random tapes and problem statements within each pair.

Only an additional verified success earns a point. Only a success lost to the copy costs a point. D admits the best positive net result or abstains. An admission supplies four deployments in the next generation. Two use the original parent and site, and two resample a parent and site from the new elite pool. All four make new outside substitutions. Older definitions can participate in new instructions. R also lets learned instructions rewrite the selector. It scores each half's choices on the other half's outcomes and requires a strict improvement before installing a change.

The solver searches for width-four maps that intertwine two binary cellular automata. The independent [truth check](../../codes/truth.py) verifies every successful map on all 64 local six-bit inputs, including essential endpoints and full target neighbourhood coverage. The bank contains known solvable statements. Success means rediscovering a witness for a problem withheld within a run. The same families can occur again in another run.

## Decision sequence

The [lock](results/lock.json) preceded all study draws. Each split kept 12 source symmetry families for construction, six for credit, six for validation and ten in reserve. The older polynomial reserve was unused. All arms in a run shared initial programs, tasks and addressed randomness.

**Opportunity passed.** The [screen](results/opportunity/summary.json) enumerated 1,575 paths across 64 separate roots. We varied the last two decisions that could affect the final champion, including abstention, using the matched fixed policy's earlier history. A chooser with knowledge of the final validation outcomes reached 174 of 384 statements against 126 for F, 112 for B and 112 for M. Its per-run mean efficiency was 38.12% above F. This conditional ceiling includes each path's training bill. The cost of evaluating every path belongs to the diagnostic. Perfect foresight is unavailable to the engine.

**Development failed.** We trained seven arms on 192 fresh paired roots for eight generations. The [training archive](results/development/fit.jsonl.gz) was sealed before the [validation draw](results/development/evaluation.json). Every champion faced six unseen statements with two restarts each. One or two successful restarts counted as a single solve. Each arm started at 207 of 1,152 run–statement observations.

| Arm | How a block earns its place | Solved | Coverage | Solves per million units |
| --- | --- | ---: | ---: | ---: |
| B | Ordinary variable-length search | 367 | 31.86% | 0.12971 |
| F | First recurring block, comparison budget spent on ordinary edits | 367 | 31.86% | 0.12957 |
| M | First recurring block, comparison outcomes ignored | 360 | 31.25% | 0.12710 |
| I | Most immediate successes before the extra edit | 341 | 29.60% | 0.12039 |
| H | Most descendant successes without subtracting the copy | 357 | 30.99% | 0.12603 |
| D | Best positive net descendant successes over the copy | 364 | 31.60% | 0.12851 |
| R | Editable selector starting from D | 344 | 29.86% | 0.12134 |

D needed at least a 5% efficiency gain over each of B, F and M, with a positive lower paired 95% endpoint and no coverage loss. Its observed differences were −0.93%, −0.82% and +1.11%. D minus B averaged −0.00120 solves per million units with interval [−0.01392, +0.01187]. D led I by 6.75% and H by 1.97%. Neither comparison excluded zero. R changed its selector 415 times, made 519 choices that differed from D's rule on the same candidate sets and trailed D by 5.58% in final efficiency. These are development estimates. No incremental gain from recursive controller changes is established.

Each arm paid for 240 program–problem evaluations per generation at 96 trials each, or 1,920 evaluations over eight generations. D used 19.84% of its training work on evaluating the matched pairs. The largest training bill was 1,840,249 units against a 2,200,000 cap. All failures count. Efficiency averages run-level ratios using cumulative training, package loading and one snapshot evaluation. The [work model](../language/environment.py) is an approximation. [Elapsed times](results/development/timing.json) include all arms. The offline diagnostics and earlier snapshot checks cannot affect online learning. Intervals use 5,000 bootstrap resamples of whole paired roots to keep dependent observations together.

## What predicted future success?

D admitted 948 instructions across its 192 libraries, including 267 nested definitions up to four levels deep. Of those admissions 827 could influence the next generation. We evaluated every candidate's four possible deployments on the six validation families using fresh tapes. Each named program was paired with its corresponding copy. These follow-up hits count individual attempts, so they have a different denominator from final solver coverage.

D's selected instructions gained 1,609 hits and lost 1,414 against their copies. The net of **+195** was +1.016 per run with a 95% interval of [+0.385, +1.620]. Of these, 139 came at the original site and 56 after relocation. The relocated gain alone was inconclusive. On D's same candidate sets, always choosing the first block gave +132 and choosing by raw descendant hits gave +187. D's 63-hit advantage over the first choice had an interval of [−0.453, +1.083] per run. The second required prediction criterion failed. The evidence supports a local benefit over the sampled copies. It leaves open whether the credit calculation improves on a simpler selector.

### What an admission displaced

In a [post-run replay](results/withdrawals.json) we separately withheld each of D's 827 deployed admissions, allowing rediscovery. The parent pool and first eight ordinary mutations matched at the next step. Each withdrawn deployment freed four slots for ordinary B proposals. We rescored those proposals on the exact same validation tasks and tapes as the named descendants. A second [diagnostic](results/edits.json) removed only the outside substitution with each insertion and kept the same choices.

| Proposal in the same four slots | Hits in 19,848 attempts | Hit rate |
| --- | ---: | ---: |
| Copied span plus outside edit | 2,258 | 11.38% |
| Learned block plus outside edit | 2,453 | 12.36% |
| Copied span alone | 2,646 | 13.33% |
| Ordinary B mutation | 2,749 | 13.85% |
| Learned block alone | 2,839 | 14.30% |

The original deployments lost 296 hits to ordinary proposals. Removing the extra substitution recovered 386 hits for learned blocks and 388 for copied spans. The resulting 90-hit advantage for a single learned insertion was +0.469 hits per run with a 95% interval of [−0.281, +1.219]. This is a local, exploratory result. It does not re-evolve the population under a single-insertion policy. The original admission rule and training contexts are held fixed.

At least one new named descendant entered the next elite pool in 496 of 827 cases and led it in 159. Withholding the admission changed the next champion in 284 cases. The same instruction was rediscovered 100 times. Keeping the instruction led to a higher final score in 220 paired histories, a tie in 409 and a lower score in 198. Effects overlap because several withdrawals can share a later trajectory. They cannot be added to estimate the benefit of the whole library.

### Prespecified intervention

[Run zero](results/example/intervention.json) was the first qualifying R journal. In generation four its edited selector admitted the block starting `5ac8dec5`. Withdrawing this admission changed the next champion and raised final validation coverage from zero to one statement. Restoring the admission rebuilt every journal byte and returned coverage to zero. D from the beginning solved two and reproduced the archived D events. This is an example of causal influence, with an adverse outcome.

## Reproduce and extend

Use Python 3.12 from the Encabulator checkout. Windows requires LLVM clang++ and an MSVC linker. Linux uses `CXX` or g++ with support for 128-bit integers. The Python code uses the standard library.

```text
python -m unittest research.recursive.persistent.credit.test_credit
python -m research.recursive.persistent.credit.study replay
python -m research.recursive.persistent.credit.audit
python -m research.recursive.persistent.credit.intervention
python -m research.recursive.persistent.credit.withdrawals
python -m research.recursive.persistent.credit.edits
```

The [audit](audit.py) checks stage seals, family partitions, trial costs, every recorded success in the main streams, the 64,970 training pairs, 42,692 follow-up pairs, 35,500 instruction specializations and 1,536 sampled scalar replays. The [scoring archive](results/development/scores.jsonl.gz) includes all nine snapshots. The [journal](results/example/journal/00000004.json) records proposals, matched examples, credits and selector updates. The [portable package](results/example/package.json) expands and executes in the original Loop 7 VM. A journal is required to resume learning.

```text
python -m research.recursive.persistent.credit.run start ../practice-credit --arm R --steps 8
python -m research.recursive.persistent.credit.run resume ../practice-credit --steps 2
python -m research.recursive.persistent.credit.run verify ../practice-credit
python -m research.recursive.persistent.credit.run fork ../practice-credit ../direct-credit --arm D
python -m research.recursive.persistent.credit.run export ../practice-credit ../credit-solver.json
python -m research.recursive.persistent.credit.run solve ../credit-solver.json research/recursive/persistent/credit/results/example/tasks.json
```

For a withdrawal use `run fork ../practice-credit ../withdrawn-credit --remove GENERATION FULL_HASH` with an actual admission. A fork from the withdrawn journal without a cut restores the original. For a separate replication use `study lock --out ../fresh-credit` and then `study pilot --out ../fresh-credit` with the same module prefix. Audit and intervention take `--out ../fresh-credit --save` for the first write. When development has run, use the same flags with withdrawals and then edits.

**Next test.** Compare an optional single insertion with the exact ordinary proposal it would replace on new practice histories. Keep B's proposal if there is insufficient evidence for replacement. Measure downstream effects and charge for the choice. Keep [blocker 1](../../BLOCKERS.md) active.
