# What can another generation add?

There are two different depth questions. The [locked bound](bound.py) asks how cheaply any decision tree could solve the public tasks. The [post-run audit](audit.py) asks how many tests a learned method really needs to reproduce its solver choices. Both calculations are exact on the given observations. Neither claims a result for unseen fields.

## Least possible work at arbitrary depth

Let U be a nonempty set of fields. Let L(U) be the lowest total work of one primitive on U. For a test t write A and B for the two subsets it produces. After field inspection has been paid, define

```text
F(U) = min( L(U),  min over nonempty splits [ |U| + F(A) + F(B) ] )
```

At the root compare L(U) to F(U) plus the cost of inspecting the fields once. If F(U) is attained by a leaf, the bare leaf wins this comparison.

**Proof.** A program either uses one primitive or starts with a Boolean test. If a branch is empty, deleting that test on U reduces work and preserves all actions on U. Otherwise both children receive fewer examples. Each field incurs one decision and then exactly the work of its selected child. Induction on the number of fields gives the recurrence, and choosing the minimizing child programs realizes each minimum. Shared parent records change storage and discovery costs. At deployment each field follows just one path, so sharing cannot lower this execution bound. The calculation ignores size, discovery, reachability and solve-count constraints, making it optimistic for the actual learner.

| Panel | Best primitive or one test | Least possible work | Maximum saving |
| --- | ---: | ---: | ---: |
| Development 2 | 770,050 | 770,050 | 0.00% |
| Calibration 2 | 877,688 | 854,364 | 2.66% |
| Development 3 | 775,444 | 764,700 | 1.39% |
| Calibration 3 | 865,535 | 855,728 | 1.13% |

For calibration three the unrestricted saving is 9,807 per sweep. Multiplying by 50 gives the maximum affordable startup of 490,350. Even if all search and bookkeeping were free, the locked first three rounds of sampled primitive evaluations cost 4,579,707. Replacing the proposal rule alone while retaining those evaluations and solvers cannot meet this margin. Other primitives, different evaluation costs or workloads could change it.

## Minimum depth for a learned behavior

Group the 480 fields by their twelve Boolean features. This gives 31 distinct observations. For a learned policy P, label each observation with the primitive P selects. Let D(U) be zero if all labels in U match. Otherwise define

```text
D(U) = 1 + min over nonempty splits [ max(D(A), D(B)) ]
```

A leaf can represent precisely a constant label. Every other tree must split U, and its worst-case depth is one plus the larger child depth. Deleting tests that never split and applying induction proves this second formula. It measures solver choice, without preserving the original number of tests or exact cost. An unobserved combination of features could separate two otherwise equivalent trees.

All 29 admissions gave distinct solver choices on the public bank. Eleven needed only one test in the worst case, fifteen needed two and three needed three. Four stored trees had structural depth three. One was reducible on these observations.

The withdrawal target illustrates the difference. On its false branch it tested the same predicate twice. Once the first test failed, the second could only fail too. The [audit](results/audit.json) shows that this method has structural depth three and minimum depth two. The final winner's minimum is also two. Deeper dependencies alone cannot establish that past discoveries helped later searches.

## Why composition preserves correctness

Each primitive must either return a polynomial whose exact directional derivative vanishes or provide a certified absence in the bounded basis. The checker differentiates monomials independently and verifies the modular rank bound. A full-column-rank minor modulo a prime is nonzero over the rationals. For positive examples the witness and a one-dimensional modular kernel establish exact nullity one after omitting constants.

A branch over two sound parents selects one of them and changes no input coefficients. By induction over the parent-first records, solver selection preserves the parents' guarantee. This is conditional on sound primitive verification. It gives no guarantee of a cost improvement. Fresh deployment checks the selected answer again.
