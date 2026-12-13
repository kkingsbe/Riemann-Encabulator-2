# Study 6 · Learning which solver edits to try next

**There is a small, measurable benefit to updating the choice of training examples.** In the 1,024-run replication, the final editor produced solvers that succeeded on 21.185% of the held-out tasks. The control that kept using its first shortlist model scored 21.038%. The paired gain was 0.147 percentage points (adjusted interval +0.067 to +0.230). Both continued fitting their final prediction models and both collected the same amount of evidence.

**The full criterion failed.** The updated editor passed six of seven comparisons. It lost by 0.070 points on four-bit tasks to a simpler strategy that selected for diversity across its history without consulting past edit rewards. At five bits it led that strategy by 0.325 points. The combined gain was positive, but we required positive differences at both sizes.

## What the program learns

The [Study 5 machine](../discovery/README.md) runs eight one-byte instructions. Its job is to find a Boolean encoding that commutes with two cellular automata updates. The code can change a bit, splice answers, cross two candidates or perform other bounded operations. The host enforces the candidate budget and checks each solution exactly.

The new [editor](editor.py) gets 64 possible one-byte edits of the strongest member of a random four-program population and tests eight. During training it records changes to code and their measured outcomes, even for edits it would reject. A ridge regression fitted to centered differences within each group accumulates across generations. Each subsequent generation can use it to decide which experiences to collect. A generation uses twelve fresh groups. Across eight generations each arm measures 768 edits per run. The instructor, feature map, update rule, generator, selection rule and verifier stay fixed.

At assessment the frozen editor sees twelve new groups, calibrates on separate source families, and selects the parent or a single edit for each. The selected programs start with no saved answers. They search new families at widths four and five with 96 and 256 attempts respectively. Equal weight goes to both widths, then to each randomized run. Repeated calls for the same program on the same episode can share work. All comparisons match the number of attempts available, not wall time. Graph cut optima are a secondary transfer test.

## Three experiments

| Study | Runs | Question | Result |
|---|---:|---|---|
| [6A](protocol.md) | 192 | Does accumulated experience help? | Late generations gained 0.577 points over early ones. Self-directed collection trailed passive collection by 0.063 points. [Numbers](results/summary.json) |
| [6B](INFORMATION.md) | 192 | Can the editor choose diverse, promising edits? | It beat random collection by 0.281 points, with inconclusive results against both diversity controls. [Numbers](info_run/summary.json) |
| [6C](CONFIRM.md) | 1,024 | Does the effect survive a larger test and a frozen shortlist? | The advantage over random collection was 0.249 points. The fourth comparison below failed. [Numbers](replication/summary.json) |

In 6A the editor kept two random training choices and tested six further edits it expected to succeed. The [6B design](information.py) kept the two random choices, shortlisted the most promising 31 of the remaining 62 and selected six that added the most information under its model. Testing always used the highest predictions without exploratory picks. The [6C replication](confirm.py) kept this policy and introduced controls for a random shortlist and first-generation scores.

| Replication comparison | Advantage in points | Paired 99.29% interval | Four-bit | Five-bit | Pass |
|---|---:|---:|---:|---:|---|
| Random training | +0.249 | +0.157 to +0.346 | +0.143 | +0.356 | Yes |
| Choose predicted winners | +0.345 | +0.249 to +0.441 | +0.249 | +0.441 | Yes |
| Diversity in each batch | +0.230 | +0.134 to +0.327 | +0.020 | +0.441 | Yes |
| Diversity over all training | +0.127 | +0.036 to +0.222 | −0.070 | +0.325 | No |
| Freeze shortlist scores after G1 | +0.147 | +0.067 to +0.230 | +0.042 | +0.252 | Yes |
| Equally sized random shortlist | +0.182 | +0.086 to +0.281 | +0.018 | +0.347 | Yes |
| Mean of generations 1 and 2 | +0.720 | +0.622 to +0.821 | +0.453 | +0.987 | Yes |

The focused editor scored 20.271%, 20.659%, 20.950% and 21.185% at generations 1, 2, 4 and 8. These are frozen policies evaluated on the same unseen programs. They provide no evidence of acceleration. A hand-written, unrestricted choice of an entire solver from Study 5 scored 27.960% when run directly. That is a useful reference outside the single-edit competition. On graphs the updated editor scored 16.589% versus 16.563% under random training. General transfer remains unestablished.

In an exploratory count from 6A, 1,420 of 18,432 deployment proposals from the last active editor replaced a live single-bit flip with a different operation or a disabled instruction. Random proposals did this 2,823 times. This is a clue about what the model learned. Isolating a causal effect would require manipulating this choice independently.

All intervals resample whole paired runs 20,000 times. Each design splits its own 5% error allowance over its planned comparisons. The follow-ups were designed after seeing earlier results. No pooling or global multiplicity correction across studies. The algorithms reuse a finite bank of previously satisfiable problems, with disjoint source families within each split. Results measure variation in this particular problem bank, random tapes and starting programs. No novelty claim, open-ended recursion, language-model weight changes or external replication is implied.

## Offline use and verification

From this folder use Python 3.12. The viewer alone uses the standard library. Open the generated HTML locally, choose a generation, and inspect any of the 2,304 fresh pupils in 6A. Run and solver numbers in the viewer start at one. Archives use zero-based indices.

~~~sh
python3 -B explorer.py /tmp/Encabulator-06.html
~~~

Full verification uses Linux, NumPy 2.3.5, a C11 compiler named cc and a C++17 compiler named g++ with 128-bit integers. The stored runs used Python 3.12.16. Floating-point library changes may affect quantization. No external services are used.

~~~sh
export OPENBLAS_NUM_THREADS=1
python3 -B -m unittest -v test_memory test_information
python3 -B profile_edits.py
python3 -B audit.py
python3 -B audit.py --information
python3 -B check_replication.py --jobs 4
python3 -B experiment.py replay results --jobs 7
python3 -B information.py replay info_run --jobs 7
python3 -B confirm.py replay replication --jobs 7
~~~

The audits check all stored winners against the separate mathematical verifier, recompute the scores and replay one predetermined test episode in pure Python per domain per run. Full replay evaluates all programs again and compares decompressed archives, digests and summaries. A and B store raw training scores and choices. C uses generation hashes and calibration hashes to keep the archive smaller. All three preserve seeds, code hashes, deployed predictors, test episodes, selected programs and exact witnesses. Use parsers supporting integers larger than 53 bits.

To run a fresh trial, select the appropriate script and a new output directory. Preserve the fit archive before drawing the second seed.

~~~sh
out=$(mktemp -d)
python3 -B confirm.py fit "$out" --seed "$(python3 -c 'import secrets; print(secrets.token_hex(16))')"
python3 -B confirm.py test "$out" --seed "$(python3 -c 'import secrets; print(secrets.token_hex(16))')"
~~~

The design and training commits were 1bb9de3 and df8d0d5 for 6A, b158123 and c7172c6 for 6B, then 2cc042b and 23e377d for 6C. They establish local ordering, without outside blinding. The three test records are at 899e83c, 6066dcc and 2f99d24.
