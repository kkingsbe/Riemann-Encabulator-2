# Closed Loop 7 · Recursive abstraction discovery

[Blocker register](../../BLOCKERS.md) · [Frozen protocol](PROTOCOL.md) · [Results](results/summary.json) · [Audit](results/audit.json) · [Withdrawal](results/example/intervention.json)

**The engine can use learned instructions to change which instructions it learns next. We found no improvement from doing so.** Simple variable-length search had the highest observed coverage.

This study implements the four-way comparison proposed after the separate learning-rule Experiment 7. That report described eight positions with eight choices apiece. Its learner was unavailable in this checkout. A uses the eight-byte solver from [this fork](../../discovery/machine.cpp), with the same byte semantics and a new common training harness. The two experiments' scores and search-space sizes are not interchangeable.

## What changed

A solver is a short program that proposes edits to a candidate mathematical map. Every successful map must intertwine the updates of two binary cellular automata. We independently [check](../../codes/truth.py) all 64 possible six-bit inputs, require both endpoints to matter and all target neighbourhoods to occur, and reject equivalent source and target families. Any local mismatch refutes the law. Conversely each output cell uses one such neighbourhood, so agreement on all 64 suffices on every ring.

* **A** mutates exactly eight bytes. **B** can delete, change and splice spans, with up to sixteen expanded bytes.
* **C** and **D** also infer reusable instructions from two or three successive tokens found in at least two distinct successful programs. The miner canonicalizes operand choices, records support and gives each definition a hash. An admitted block can contain earlier calls. The next round can insert it into solvers and parse it as one token inside a larger definition. Once names exist, they replace B's copied or random insertions. C versus B therefore measures that substitution along with the mining and probing policy.
* **C** selects by recurrence with fixed tie breaks. **D** uses the same instruction set to transform bit masks of the candidates. It can replace, prepend to or extend its selector with an admitted call if the new program improves practice performance. It makes each selection before observing that round's probe results. An injected probe must solve at least one practice task for the block to enter the library. A probe can succeed because of its surrounding program. This check alone cannot establish the block's usefulness.
* Both C and D score controller challengers. Only D installs a winner. Learning can change other aspects of the search indirectly through the new library. The miner, mutation modes, controller update test, scorer and mathematical checker remain fixed.

### What an instruction proves

A call consists of a definition hash and an operand shift from zero to three. The shift rotates the four operand choices together and leaves operand-free operations alone. Base bytes have their original semantics. Every call refers to an earlier checked definition. Inductively, substituting its checked bytes at the call site has exactly the same effect as recursive inlining. Nested shifts add modulo four. The [separate expander](checker.py) checks all four instances before admission. Execution uses the expanded tape at its actual position, including inactive slots. There is no uncharged execution inside a name. These definitions enlarge the reusable vocabulary within the existing 16-byte limit. They make no claim of new primitive computability or a larger set of attainable programs than B.

In the [worked package](results/example/package.json), the block starting `024ff700` expands to `[5, 0]`. In generation three, `06ba2dae` called it after byte 163. In generation five, the selector executed `06ba2dae` with argument three as part of choosing which new instructions to retain. The final solver comprises five calls that expand to sixteen bytes. The [journal](results/example/journal/00000005.json) carries the evidence of recurrence, challenger scores and selection. The portable package alone checks definitions and runs the solver. Establishing how it was learned requires the journal.

## Four matched arms

The [lock](results/lock.json) predates the [pilot seed](results/seed.json). The practice screen cleared its proxy threshold with 556 possible probe hits against 322 fixed hits. The [training archive](results/fit.jsonl.gz) was sealed before drawing the [assessment seed](results/held.json). The [assessment archive](results/test.jsonl.gz) contains every frozen snapshot's results. Each of 256 independent paired runs draws ten withheld source families from the same known bank. Two attempts at a statement count for at most one solve. The denominator is 2,560 run–statement observations per arm. Statements recur across runs. All arms started at 483 solves.

| Generation 8 | Verified statements | Coverage | Solves per million work units |
| --- | ---: | ---: | ---: |
| A · Fixed format | 829 | 32.38% | 0.21886 |
| B · Variable length | 852 | 33.28% | 0.22493 |
| C · Cumulative library | 766 | 29.92% | 0.20196 |
| D · Editable selector | 754 | 29.45% | 0.19878 |

**Primary decision failed.** D minus C averaged −0.00318 verified statements per million work units, or −1.57% relative. The 95% paired bootstrap interval for the absolute difference was [−0.01347, +0.00711]. D solved more statements in 50 runs, tied 162 and solved fewer in 44. Its losses were larger in aggregate. Coverage differed by −0.47 percentage points with a paired interval of [−1.99, +1.05] points. Removing the shadow tournament charge from C puts D at −1.60%. The data establish neither a positive gain nor a reliable disadvantage. B's lead is descriptive.

Each training generation ran 20 programs on the same 12 practice problems for 96 trials apiece. The highest charge was 1,837,547 of 2,200,000 allowed work units. Efficiency averages per-run ratios using all training to date plus loading and testing the current champion. The [work model](environment.py) charges full frames, verification, search and library overhead. It approximates compute. It does not time-match branches, price every host operation or include offline monitoring of earlier snapshots. [Phase times](results/timing.json) cover all four arms together.

| Generation | A solved | B solved | C solved | D solved | D per million | D new per marginal million |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 0 | 483 | 483 | 483 | 483 | 12.3580 | 12.3580 |
| 1 | 721 | 752 | 702 | 702 | 1.3822 | 0.8920 |
| 2 | 792 | 781 | 697 | 697 | 0.7135 | 0.5077 |
| 3 | 790 | 788 | 750 | 746 | 0.5159 | 0.4052 |
| 4 | 810 | 766 | 764 | 765 | 0.3994 | 0.3048 |
| 5 | 860 | 806 | 765 | 747 | 0.3133 | 0.2202 |
| 6 | 825 | 800 | 750 | 773 | 0.2708 | 0.1827 |
| 7 | 839 | 824 | 779 | 785 | 0.2362 | 0.1198 |
| 8 | 829 | 852 | 766 | 754 | 0.1988 | 0.1316 |

Generation zero pays only for evaluation. The cumulative denominator grows against ten fixed problems per run, so falling efficiency partly reflects the measurement. The last column counts first solves since generation zero using just the current round's work. The summary includes first and second differences. Neither curve shows sustained acceleration. These are rediscoveries of withheld identities in a known solvable catalogue.

## What the interventions tell us

D made 812 selector edits in 253 runs. Across the 256 separate libraries it admitted 3,099 definitions including 1,667 nested ones. Maximum dependency depth was six. Compared to the frozen choice on D's own candidates, 428 selections and 391 effective admissions changed. The final library differed from C in 192 runs and the final solver differed in 122.

The first qualifying example was run index one. Withdrawing the generation-three instruction changed both generation-five admissions. It did not reappear. D then solved three statements instead of two. Restoring it reproduced the original journal hash and two solves. Freezing the selector from the beginning reproduced the C journal events and four solves. This shows causal influence on learning. The case argues against claiming a benefit.

The audit verified 277,326 training hits, 31,724 assessment hits and all 24,700 specializations. It also replayed 1,024 selected solver episodes using scalar code. Across changed choices the editable selector won 141, tied 119 and lost 168 times in immediate hits. On D's own slates it scored 6,323 against 6,408 for the fixed rule, despite retrospective improvements at installation.

### Why probe success is a weak target

The [post-run diagnostic](opportunity.py) uses only C's practice histories. It never loads assessment outcomes. A lookup table fitted on the other 255 runs predicted the best two slots from the four masks and candidate count. It earned 6,442 hits against 6,353 for fixed order. Fitting and scoring on the same runs earned 8,668, an optimistic comparison. This is one predictor and does not bound all selectors.

For each of 1,792 decisions before the last round, we also enumerated all legal pairs of choices or the only available choice. We held the parent pool and random tapes fixed, applied each admission gate and rebuilt the next eight mutants. Every original choice reproduced its baseline. Across 43,708 [alternatives](results/opportunity.json), maximizing current hits increased them from 5,655 to 9,828. The next generation's best parent or mutant scored **6,847 instead of 6,842**. It improved 57 times and worsened 61 times. Perfect foresight for this one step could have achieved 7,233. This is a local upper bound conditional on C's observed histories. It excludes subsequent probes, later feedback and the expense of trying alternatives.

The next test should preserve B's ordinary insertions and estimate an instruction's added value relative to copying a comparable span. Require predictable gains on fresh practice problems before spending a new assessment. See [blocker 1](../../BLOCKERS.md).

## Reproduce or continue

Run from the Encabulator checkout with Python 3.12 and a C++17 compiler supporting 128-bit integers. Windows uses LLVM clang++ and the MSVC linker. Linux uses `CXX` or g++. The Python code uses the standard library.

```text
python -m unittest research.recursive.persistent.language.test_language
python -m research.recursive.persistent.language.study replay
python -m research.recursive.persistent.language.audit
python -m research.recursive.persistent.language.intervention
python -m research.recursive.persistent.language.opportunity
```

For a new experiment use `study lock --out ../new-study` and then `study pilot --out ../new-study` with the same module prefix. Keep the sealed results intact. The three post-run commands accept `--out ../new-study --save` to create evidence there for the first time.

```text
python -m research.recursive.persistent.language.run start ../practice --arm D --steps 8
python -m research.recursive.persistent.language.run resume ../practice --steps 2
python -m research.recursive.persistent.language.run verify ../practice
python -m research.recursive.persistent.language.run fork ../practice ../fixed --arm C
python -m research.recursive.persistent.language.run export ../practice ../solver.json
python -m research.recursive.persistent.language.run solve ../solver.json research/recursive/persistent/language/results/example/tasks.json
```

For a withdrawal use `run fork ../practice ../withdrawn --remove GENERATION FULL_HASH` with a recorded admission. A second fork without a cut rebuilds the original. Continuing beyond generation eight uses a rolling window of eight observed slates and the original guard horizon. It is an engineering check outside the pilot. Do not tune against the published task file.
