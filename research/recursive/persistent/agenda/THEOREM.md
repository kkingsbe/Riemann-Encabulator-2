# A research question that did not exist in cycle one

[Results](README.md) · [Checked publications](results/assessment/publications.json) · [Full decision journal](results/assessment/journal.jsonl.gz)

## What the proof programs mean

On the integer lattice, write $P \Rightarrow 0$ for a law. If every point in the finite set $P$ is occupied, then the origin must eventually be occupied. The law holds at every translation. Initially we have five such rules. Occupancy persists. A program line $[j,x,y]$ uses the current rule numbered $j$ to infer the site $(x,y)$. Its required inputs are the offsets of rule $j$ translated by $(x,y)$.

Suppose the outer rule is $P \Rightarrow 0$ and a premise $h$ arrives late. A previously proved law $Q \Rightarrow 0$ supplies $h$ from $h+Q$. Hence

$$
\big((P\setminus\{h\}) \cup (h+Q)\big)\Rightarrow 0.
$$

This argument can replace two premises in one program. The investigator proposes substitutions from the derivations of actual late premises. It discards circular results, wide supports, duplicates and rules already implied by a single smaller support. The [admission checker](calculus.py) starts with the exact proposed hypotheses, requires all inputs of every instruction and checks the last conclusion. Each referenced rule has a smaller index. Induction over publications and then instructions proves the new rule for every initial set of sites.

The [examiner](review.py) uses the converse proof traversal. Starting at the desired conclusion it expands lines in reverse, checks every cited rule and requires exactly the submitted hypotheses as outstanding leaves. Neither implementation interprets source code supplied by the investigator.

Every proof survives reducing coordinates modulo the side length of a periodic square. A valid translated premise maps to a valid translated premise, even when two points coincide under that reduction. Persistence permits repeated uses. Thus every application of a learned law stays inside the unrestricted closure of the axioms. An independent closure calculation checks this inclusion again for each prefix of the submitted library.

## A recorded chain

Take assessment theory 2, identifier beginning `ac53bd0e`, from [the inputs](results/assessment/theories.json). It was selected after assessment to illustrate one of the three longest chains. Indices start at zero. Let $a_k=(-k,0)$. Axiom 0 uses $a_2$ and $a_1$ to force the origin. Axiom 1 uses $(-1,2)$ and $(2,2)$.

**Cycle 1.** The investigator finds 29 instances of the second premise of axiom 0 arriving late on the way to layer two, and 42 on the way to layer three. Could another premise set replace this dependency? Its preferred experiment adds 66 practice conclusions versus 61 for the other candidate. It publishes rule 5.

| Starting sites | Instruction | Newly forced site |
| --- | --- | --- |
| $a_3,a_2$ | Apply axiom 0 at $a_1$ | $a_1$ |
| $a_2,a_1$ | Apply axiom 0 at the origin | Origin |

**Cycle 2.** The engine now diagnoses its own rule 5. Both of its premises arrive late together in 30 and 43 cases. No research question could name rule 5 before it existed. The leading forecast produces 57 additional practice consequences. A rival produces 82, so the engine changes its choice. It publishes rule 6 from $a_5,a_4$.

| Starting sites | Instruction | Newly forced site |
| --- | --- | --- |
| $a_5,a_4$ | Apply axiom 0 at $a_3$ | $a_3$ |
| $a_5,a_4$ | Apply rule 5 at $a_2$ | $a_2$ |
| $a_3,a_2$ | Apply rule 5 at the origin | Origin |

**Cycle 3.** The next target switches to both premises of axiom 1. Assume $(-3,2)$ and $(-2,2)$. Axiom 0 forces $(-1,2)$, and rule 6 forces $(2,2)$ from the same assumptions. Axiom 1 now fires. The resulting rule 7 converts a vertical pair of occupied sites into a conclusion two columns away. The better trial added 68 practice conclusions against the predicted favorite's 53.

Seven further decisions followed without intervention. In cycles 4 and 5 the system studied different missing premises of rule 7, making the program a new object of research. The last rule depends through earlier proofs on all ten publication levels. That is the depth of the dependency graph. A causal gain at each of ten links would require a different experiment.

| After cycle | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Autonomous | 94 | 212 | 330 | 422 | 539 | 644 | 756 | 881 | 978 | 1,099 |
| Precommitted topics | 94 | 179 | 232 | 328 | 401 | 467 | 490 | 510 | 546 | 567 |

These are cumulative **new board and site implications** in a retrospective evaluation on the same twelve unseen 17 by 17 squares. The investigator never saw these scores. The examiner generated those squares after the complete portfolios were sealed. The [assessment report](results/assessment/summary.json) includes all 192 theories and the [audit](results/audit.json) includes every loss.

## What the bound buys

A proved rule takes one parallel layer to apply. Its proof can contain many sequential primitive inferences. A two-layer library can therefore derive facts the primitive solver cannot yet see. It never increases the set of conclusions available at infinite depth. The [extra-depth comparison](results/stress.json) quantifies this distinction.
