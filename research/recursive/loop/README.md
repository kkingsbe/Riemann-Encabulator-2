# Closed-loop draft. Pilot of the preflight gate

**The pilot gate says stop.** On chains of five maps, a greedy optimizer comes within 0.27% of the least work any fixed order of checks can achieve. The hand-written `nested` rule is within 5.11%. A learner in this language has nothing to find that a conventional optimizer does not already find. Reach and amortization fail as well.

This is an unlocked draft by Claude at Kyle's request, outside every archive, lock and workflow. The pilot used only the seven families already used for development in Studies 8H-B and 8H-C. It is not the lock-time gate.

[Draft protocol](PROTOCOL.md) · [Gate](gate.py) · [Tests](test_gate.py) · [Pilot record](results/pilot.json)

## What the gate computes

The [gate](gate.py) extends the 8H-C interpreter, row charges and certified proof basis from four maps to any chain length. For each panel it computes the exact work of the frozen fixed controls, a greedy optimizer that inserts the best check at any position until none lowers work, and the least work over justified programs of any length by branch and bound. It also computes a per-path oracle bound, which charges every chain only its cheapest single stopping event.

It fits nothing. At four leaves the generalized model reproduces 8H-C exactly: the compiled plan's 51,671,040 units, every fixed plan against the old search, the four-check optimum and the 1,942,918,400-unit development bill before programs are scored.

## Pilot on already-seen families

All leaves have width four. Every rule position lies in families 2, 4, 10, 12, 34, 42 and 200. The four-leaf panel is the stored 8H-C development evidence. The other two were measured here, with at most 2,048 chains per directed pair.

| Leaves | Chains used | Population | Valid | Source families with a completion | Fail at endpoints |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 3 | 15,484 | 16,508 | 1,923 | 5 | 13,140 |
| 4 | 37,904 | 37,904 | 12 | 1 | 37,472 |
| 5 | 80,108 | 2,017,304 | 44 | 3 | 80,044 |

| Leaves | `nested` | Greedy | Exact optimum | Optimum under greedy | Optimum under `nested` | Best with six checks | Oracle bound |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 3 | 33,080,832 | 32,901,888 | 32,901,888 | 0.00% | 0.54% | 32,901,888 | 28,550,400 |
| 4 | 53,145,600 | 52,219,904 | 51,408,896 | 1.55% | 3.27% | 51,408,896 | 44,497,920 |
| 5 | 109,171,200 | 103,879,424 | 103,594,752 | 0.27% | 5.11% | 117,875,712 | 76,483,968 |

All three branch-and-bound searches finished, so the optimum column is exact for these panels.

## The three conditions

1. **Reach fails.** The draft asks for 30 completions from four source families. Four leaves gave 12 from one family, all 10 → 34. Five leaves gave 44 from three.
2. **Headroom fails.** The strongest control must exceed the optimum by 5%. The margins are 1.55% at four leaves and 0.27% at five.
3. **Amortization fails.** Evidence for the three development panels costs 34,988,954,360 units. The optimum saves at most 5,576,448 units per sweep against `nested` at five leaves. Break-even is 6,274 sweeps. The draft stops above 100 at twice break-even.

## What the numbers say

* At five leaves 99.92% of chains fail an endpoint test. Nearly all work is spent rejecting them, and ordering about eleven endpoint and coverage checks is the whole problem.
* The best program of at most six checks costs 117,875,712, which is worse than `nested`. A short flat search cannot express a good order. This is the limit 8H-C met with four checks.
* A library of earlier winners would let a short search reach long orders. It would then land near the optimum, where greedy already is. The Conventional arm would tie the Recursive arm and both links would fail.
* Word checks add nothing here. On every suffix they reject the same number of chains as coverage. On prefixes they reject none, except 137 chains on the four-leaf prefix at five leaves. No optimum uses one.
* The oracle bound is 26.2% under the five-leaf optimum. No fixed order can reach it. Only a method that chooses checks per chain could, for example from the rules or leaves in the chain. That is my reading of where room remains, not a result.

## Limits

One shape and seven families. The five-leaf panel is a 4% sample. The same panel stands in for calibration. The thresholds are proposals. Wider leaves and unseen families may differ, and the pilot says nothing about them. A lock-time gate must place these seven families in development groups, since their five-leaf labels have now been seen.

## Reproduce

Run from the fork root with NumPy and a C++17 compiler. The recorded run used Windows 11, Python 3.14.2, NumPy 2.4.4 and the Clang build under `C:\Program Files\LLVM`. Earlier studies recorded Python 3.12 and NumPy 2.3.5.

```sh
python -B -m unittest research.recursive.loop.test_gate
python -B -m research.recursive.loop.gate pilot --cap 2048
```

The pilot overwrites the files in `results`. All 17 tests passed. The pilot took about two minutes.
