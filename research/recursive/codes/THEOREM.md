# One coordinate change for three different dynamics

**Claim.** A single Boolean sliding-block code can simultaneously intertwine elementary cellular automata 42 → 34, 76 → 4 and 247 → 209 on every nonempty periodic binary word. Require that all eight consecutive binary triples occur somewhere among its encoded outputs. Under this requirement, the smallest possible input window has six bits. Exactly three six-bit truth tables work. The minimum and count are finite computer-assisted results. An explicit seven-bit solution came from the search. The following family and analysis came from studying that solution afterward.

A sliding-block code applies the same local function at every position. Denote by H the resulting transformation of a ring and by Rₖ one synchronous step of rule k. The identity is H Rₖ = Rₛ H. A symbol at index i has left neighbor i−1 and right neighbor i+1, with wraparound. Rule k on bits a,b,c reads bit 4a+2b+c of k with the least significant bit numbered zero. Changing the common spatial offset of H preserves the equations. Reaching all eight triples makes every target table entry testable. It does not imply surjectivity on whole rings.

## What the program found

In zero-based lineage 3, generation five retained B(a,b,c,d) = c ∧ (d ∨ (a ∧ ¬b)), truth table 35976. Its training identity was 127 → 55. Generation six evaluated B(a,B(a,b,c,d),c,d). This simplifies to C(a,b,c,d) = c ∧ (d ∨ (a ∧ b)), truth table 51336, with training identity 72 → 4. The generator supplied no named formula for either code.

Test card 30, using zero-based indexing, supplied slot zero and the four-bit target A(a,b,c,d) = d ∧ ¬c ∧ ¬(a ∧ b), truth table 546. The first operator in the final library took that target to H(a,b,c,d,e,f,g) = C(A(a,b,c,d),e,f,g). Its table, with the value at 0000000 as bit zero, is 0x888888888888c8888888c8888888c888. The same code passes all three pairs on the held-out sources. The search returned individual identities. The observation that they share a flexible construction arose during follow-up.

## A family with a necessary and sufficient condition

Fix m ≥ 1 and a Boolean predicate P on m bits. Define

~~~
prefix_i = (x_{i−m−2}, …, x_{i−3})
H(x)_i = x_i ∧ (x_{i+1} ∨ (x_{i−1} ∧ x_{i−2} ∧ P(prefix_i))).
~~~

The first two identities hold for every P. The third holds **if and only if P vanishes on every m-bit word whose zeros are separated by at least three positions**. Separation here is linear within the prefix, so the forbidden substrings are 00 and 010. Subject to this condition, all eight encoded triples occur if and only if P is nonzero.

For m = 3, P(a,b,c) = ¬c ∧ ¬(a ∧ b) gives the learned seven-bit code. For m = 2, P(a,b) = ¬a ∧ ¬b gives the shorter witness 0x888888888888c888. For larger m any nonempty choice of prefixes containing 00 or 010 is a valid support, so there are infinitely many local solutions as window size varies. For example P can require that the first two prefix bits are zero, making the first bit essential for every m ≥ 2.

### Two identities from run lengths

In a mixed cyclic word H marks every one in a run except its last. It can additionally mark that last site only for runs of length at least three. A singleton disappears. A run of length two produces an isolated one. Every longer run produces at least two adjacent ones. The starts of the marked runs are exactly the starts of original runs of length at least two.

* Rule 42 keeps the first two sites of each run of ones, or just the singleton, and moves the result one step left. Applying H leaves only the shifted starts of runs of length at least two. Rule 34 on H(x) gives precisely these positions since its formula is ¬b ∧ c.
* Rule 76 removes the interior of every run of length at least three. Its only remaining adjacent pairs come from runs of length exactly two. Applying H marks their first positions. These are exactly the isolated ones of H(x), selected by rule 4.

On either constant word the two equalities hold by direct substitution. This also handles rings shorter than the window by periodic repetition.

### Why the prefix criterion is exact

Write y = R₂₄₇(x). Its zeros are exactly the starts of runs of at least two ones in x, since it outputs zero only on 011. These zeros are separated by at least three positions. Conversely, every periodic word with such zero spacing is attainable. At each zero position put a pair of ones in x starting there, and fill the other sites with zeros. Use the all-zero input if y has no zeros.

On u = H(x), rule 209 computes (a ∧ b) ∨ (¬b ∧ ¬c). Its zeros are exactly the starts of runs of ones in u and their immediate predecessors. Consequently R₂₀₉(H(x)) at position i equals y_i ∧ y_{i+1}. The optional last-site clause in H(y) must therefore always be off just before a zero of y. The stated restriction on P suffices. For necessity, append 1110 to any separated prefix, pad with ones and repeat periodically, leaving enough ones across the seam to separate zeros. This is an attainable y. At the third of those consecutive ones, any nonzero P on that prefix violates the required identity.

If P is zero everywhere the output x_i ∧ x_{i+1} cannot contain 101. For nonzero P pick a prefix on which it is one and follow it in the input by 111011. Starting at the third one, the output contains 101. The other seven triples occur for every P. Use constant words, isolated runs of exactly two among zeros for the three singleton patterns, and a long run between zeros for 011 and 110. These constructions may use different rings.

## Minimum window by complete finite search

For width k and word w of length k+2, let v₀,v₁,v₂ be its overlapping k-blocks and let y be the central k outputs of rule r. The exact local condition is

~~~
f(y) = s(f(v₀), f(v₁), f(v₂)).
~~~

Every local word occurs on a ring and every ring gives such words at every site. These equations are necessary and sufficient, even when a short ring repeats within a window. For each of the three pairs and every w, [joint.py](joint.py) forbids the eight assignments formed by guessing the three values and flipping the required output. Repeated variables with conflicting guesses make that forbidden assignment impossible, so it can be omitted. A partial assignment matching all but one literal of a forbidden pattern forces the last literal to differ. After these implications, the search branches on both values of a remaining bit. This is exhaustive by induction on the free bits. It imposes no color, endpoint or grammar restrictions before testing coverage.

| Input width | Satisfy the three equalities | Also reach all eight triples |
|---:|---:|---:|
| 1 | 0 | 0 |
| 2 | 1 | 0 |
| 3 | 2 | 0 |
| 4 | 3 | 0 |
| 5 | 5 | 0 |
| 6 | 21 | 3 |
| 7 | 743 | 245 |

At width five the only tables are 0x88888888, 0xc0c0c0c0, 0xd0c0c0c0, 0xf000f000 and 0xff000000. All omit 101. Every shorter code embeds by ignoring extra arguments. The three full-coverage width-six tables are 0x888888888888c888, 0xd2c0c0c0d0c0c0c0 and 0xd3c0c0c0d0c0c0c0. At width seven 239 of the 245 use both endpoints. The [finite record](results/joint.json) includes the rejected width-five contexts. Without the triple-coverage condition the adjacent AND code already works at width two.

This is a local computer-assisted proof plus a written family argument. Historical priority, formal proof-assistant verification and external review are open.
