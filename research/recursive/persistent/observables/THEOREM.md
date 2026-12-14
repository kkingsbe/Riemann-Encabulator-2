# Why the representation can be used as a new operator language

[Experiment](README.md) · [Independent checker](checker.py) · [Worked publication](results/example/solution.json) · [Next use](results/example/followup.json)

## Contract

A system of dimension $n$ contains any ordered list of polynomial maps $T$ and polynomial vector fields $F$ over the integers. A candidate view is a tuple of polynomials $P=(p_1,\ldots,p_m)$ with $0<m<n$. An admission supplies a new system of dimension $m$ with one corresponding action for each input action. Each action carries a coefficient identity.

* For a map the required identity is $P(T(x))=U(P(x))$.
* For a field it is $J_P(x)F(x)=G(P(x))$, where $J_P$ is the Jacobian of $P$.

For any polynomial $h$ on the new coordinates, substitution gives $(h\circ P)\circ T=(h\circ U)\circ P$. The chain rule gives $D_F(h\circ P)=(D_G h)\circ P$. These two identities apply one link at a time, so any number of checked reductions can be composed. A polynomial fixed by every induced map and killed by every induced derivative lifts to an invariant of the original system. For an ordinary differential equation the conservation claim holds along differentiable solutions wherever they exist.

The checker also requires a full-row-rank Jacobian at one integer point. At that point some square minor is nonzero. Varying just those inputs gives an image with nonempty interior over the reals, so no nonzero polynomial in the new variables vanishes identically on the image. This excludes vacuous constant or redundant coordinates. Failure to find such a point in three deterministic tries is only a rejection by this test.

## How the proof is checked

The proposer uses sorted lists of variable indices, sparse multiplication and fraction-free column reduction. The checker independently encodes each monomial as an integer with one six-bit digit per variable. It rejects noncanonical terms and any degree bound that could allow a carry. On that restricted representation, adding keys exactly multiplies monomials. The checker evaluates the two sides of every defining identity, combines equal monomials with exact integers and requires coefficient equality. The Jacobian rank computation also uses integer elimination.

For the final result, the checker re-expands every intermediate lift, checks the terminal scalar law and separately checks the full raw polynomial in the input variables. An additional audit evaluates the maps and uses dual numbers at two integer points for each distinct answer. The coefficient identities are the proof. The point checks can catch implementation mistakes but cannot substitute for the identities.

## A worked recursive extension

In the first [coupled assessment question](results/example/question.json), the engine began with 24 shuffled variables. It found 12 sums including $s_0=x_0+x_4$. It treated the learned actions on these sums as its next input. The second reduction produced six quadratic coordinates. For example,

$$
q_0=s_3^2+s_4^2+s_8^2+s_{11}^2,\qquad
q_4=s_3s_6+s_4s_5+s_8s_9+s_{10}s_{11}.
$$

The engine inferred $q_0'=q_0+4q_1-4q_4$ for the first discrete update. These coordinates have a geometric interpretation as the six entries of a symmetric Gram matrix of three vectors. The learning algorithm receives neither that interpretation nor a list of candidate dot products.

Solving for a common invariant in the six coordinates gave

$$
\begin{aligned}
H={}&-4q_0q_1-q_0q_2-4q_0q_5-4q_1q_2+8q_1q_3-4q_2q_4\\
    &+q_3^2+4q_3q_4+4q_3q_5+4q_4^2-8q_4q_5+4q_5^2.
\end{aligned}
$$

The twelve terms expand to 126 terms in the intermediate sums and [1,620 terms](results/example/invariant.json) in the original variables. The published one-coordinate system has two identity maps and zero derivative. Its proof includes the intermediate 12- and 6-coordinate systems. The complete run cost 617,735 units including 81,460 spent learning and reloading the calibration library.

### Reuse on changed equations

After the assessment, [reenter.py](reenter.py) took the [entire publication](results/example/operators.json) as an ordinary library. It doubled each discrete update and added radial drift $x$ to the field. It asked the same interpreter to infer new actions on every layer, including the last scalar coordinate. It derived $H\mapsto16H$ under either map and $\dot H=4H$ along the field, using 26,904 units with both library loads. These laws follow independently from homogeneity of degree four. They are new consequences on this input. The engine did not add an opcode for scaling or Euler's identity.

## Limits of this proof

The engine verifies a sufficient representation. It does not prove minimal dimension, completeness of the sampled coordinates, uniqueness of the invariant, or novelty in the mathematical literature. Failure at a work cap says nothing about solvability with another method. A verified representation is reusable wherever the new action identities check. The same grouping can fail to close after changing the equations.
