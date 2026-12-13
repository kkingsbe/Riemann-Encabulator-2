# When a coordinate becomes an editing tool

Study 4 · 13 December 2026 · [Interactive demonstration](Recoding-Lab.html) · [Frozen protocol](protocol.json) · [Confirmation design](CONFIRM.md) · [Mathematical result](THEOREM.md)

**The first 48 runs missed the full success criterion. In 256 fresh random splits of the same finite system, allowing learned coordinates to act as editors improved expected coverage by 0.708 percentage points over a trained library with frozen editors.** Direct self-application contributed an uncertain 0.091 points. These are different comparisons. On this task, editing with learned operators includes composing two different discoveries.

## What counts as a discovery

Starting from a binary ring, update each bit by a rule on its left, central and right neighbors. A new coordinate is a truth table f mapping a sliding window of k bits to one bit. Seek an exact identity between two routes to the same output. Update the input by elementary rule r and then encode, or encode first and update by rule s. This is a semiconjugacy onto the image of the encoding. The equations must hold on every nonempty ring. These rules are the same elementary dynamics as in the upstream [conservation work](../../accumulation/ca/README.md). This study adds a new search and verifier alongside the original simulator.

The [C search](scan.c) groups all 2^(k+2) input words by the three overlapping encoded bits. Each group must have a single updated value, defining the corresponding bit of s. Require that every group is nonempty. A [separate scalar checker](truth.py) expands each positive claim again using strings. Every word occurs on a ring and the equation is local, so this finite check proves the identity for every length. Coverage of the eight triples does not imply that every output ring is realizable.

The benchmark fixes f(0…0)=0, requires both endpoints to matter and removes constants and unary source and target rules. It also excludes source and target related by reflection or color exchange. Of 256 elementary rules, 248 remain as possible sources in 83 symmetry families. Each run reserves 41 entire families for testing. A family scores one hit per test width if any member obtains any qualifying proof. Target families may recur. The catalogue contains 17, 49 and 446 identities of widths two, three and four, respectively, under these restrictions. A relationship missing from this catalogue is new only relative to that bounded list.

## How discoveries feed back

1. Sample 8,192 normalized truth tables depending on all four inputs. Keep 16 with proven four-bit identities, selected for complementary coverage of the training families.
2. For each generation propose 128 distinct four-bit tables outside the current bank. Most recursive draws substitute one table A into one input of B, leaving three raw inputs. Both A and B can be learned. One quarter of raw draws instead flip a truth-table entry. Duplicates and invalid tables are refilled. The fixed control evolves A and keeps B at generation zero. Mutation and restart arms use bit flips and random tables respectively.
3. Apply every candidate and incumbent to the same 20 ways to replace a single input with one of five two-bit gates. Admission requires a four-bit proof. Then greedily select 16 operators by marginal coverage of five-bit source families, links and proof counts. Selection uses training sources only.
4. Freeze all six generations. At each new width, give every bank the same 32 fresh target and slot combinations. The targets are three- or four-bit functions built from contiguous bracketings of AND, OR, XOR and two directed differences. Each bank supplies 16 operators, yielding 512 attempts including duplicate truth tables. No test-time feedback is allowed. Simple untrained operators and a reference derived from exhaustive four-bit enumeration also compete.

The mutable objects are Boolean truth tables with semantics as both coordinates and operators. The interpreter, scoring function, gate vocabulary, source universe and verifier are fixed. Search budgets match accepted attempts across the trained arms. They do not equalize raw proposal retries or CPU time. No language model was trained.

## Main experiment

The protocol was committed at 2879b8e. The 48 training histories were sealed at 67922bc before the test seed was drawn. These local commits are reproducibility records without third-party timing. The catalogue and pilot history were visible during design. The initial study used 3,936 family-by-width cases with repeated families across runs. Bootstrap intervals resample the paired runs, never individual cases.

| Operators | Solved | Coverage |
|---|---:|---:|
| Untrained simple formulas | 89 | 2.26% |
| Starting library | 395 | 10.04% |
| Random proposals with retention | 434 | 11.03% |
| Mutation with retention | 530 | 13.47% |
| Trained with frozen editors | 537 | 13.64% |
| Recursive, generation six | 544 | 13.82% |
| Exhaustive four-bit reference | 596 | 15.14% |

The recursive progression was 395, 460, 494, 509, 518, 534 and 544. Its margin over frozen editors was +0.178 points with a paired 95% interval of −0.661 to +0.838. It lost at width six and won at width seven. The [original decision](results/report.json) remains a failure. A separate search starting from the entire qualifying four-bit catalogue did better. The final recursive bank produced 2,387 distinct (width, table, source, target) proofs across runs, including 15 directed family pairs outside the small catalogue. Other controls found as many or more such pairs.

## Selected intervention and fresh replication

In run 3, a learned operator applied to itself at generation six. Suppressing only that particular substitution, while replacing the lost attempt, dropped coverage from 17 to 13 out of 82 and restoring it recovered all four cases. This example was chosen after scores were visible. Its [three-rule identity](THEOREM.md) led to an independent minimum-width computation.

The [follow-up](follow.py) then blocked every learned operator outside the initial bank from substituting itself in all six generations. On the original draws the unrestricted program won 4 times and tied 44 times. Averaging over all possible test card draws gave 10 wins, 34 ties and 4 losses. A second experiment used [two locked comparisons](CONFIRM.md) committed at 35dc50f before a fresh seed. Each of 256 new splits reran training. A single split needed the specified extra warm-up block, shared by all arms. For each family we compute the chance of drawing at least one winning card among 32 without replacement, from 164 possible cards at width six or 1,668 at width seven. Linearity gives exact expected coverage up to floating point rounding. No sampling of test cards is necessary.

| Replication | Expected coverage | Recursive margin in percentage points | Paired 97.5% interval |
|---|---:|---:|---:|
| Frozen editors | 13.144% | +0.708 | +0.459 to +0.955 |
| Learned editors, direct self-application blocked | 13.762% | +0.091 | −0.008 to +0.209 |
| Full recursive search | 13.852% | — | — |

The first contrast passed at both widths. The direct self-application comparison missed its interval criterion. The [replication](results/confirmation.json) describes randomized runs on a known finite population. Generation gains shrank from 1.745 points early to 0.151 points at the last step. A gain from editing with learned encodings is compatible with ordinary evolutionary recombination. These experiments provide no test of general mathematical ability, long-run acceleration or improvement of the interpreter. A more demanding test would freeze the method for new dynamics and compare it to independently tuned symbolic regression under measured compute budgets.

## Replay and inspect

Use Linux, a C11 compiler named cc, Python 3.12 and NumPy 2.3.5. From this directory run the following. All workers are local. The longest command is the 256-run replication.

~~~sh
export OPENBLAS_NUM_THREADS=1
python3 -B -m unittest -v test_codes
python3 -B joint.py
python3 -B study.py replay results --jobs 6
python3 -B follow.py --jobs 6
python3 -B confirm.py --jobs 6
~~~

A fresh trial can be run in a separate directory. Keep the test seed independent of all fitting decisions.

~~~sh
out=$(mktemp -d)
python3 -B study.py fit "$out"
python3 -B study.py test "$out" --seed "$(python3 -c 'import secrets; print(secrets.token_hex(16))')"
~~~

[learn.py](learn.py) contains the language, composition and selection logic. [study.py](study.py) performs the split, sealing, comparison and bootstrap. The results directory contains gzip-compressed canonical JSON with hashes, histories, batches, test cards and successful proofs. Integer truth tables may be wider than 53 bits. Read the evidence with Python or another exact integer parser. [test_codes.py](test_codes.py) cross-checks the ring convention against the earlier panel simulator. The main study uses exact proof checks. There is no Lean formalization of this extension.
