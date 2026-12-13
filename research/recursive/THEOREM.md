# A common minimal set of conservation tests

Consider a periodic binary word. A test applies an elementary cellular automaton once, then compares the cyclic sums of a given real function of four consecutive bits before and after that update. Count every start, with wraparound. The same test works with cyclic averages. A ring is critical if half of neighboring pairs differ, including the pair at the seam.

**Finite certificate.** These eight critical rings suffice for all 256 elementary rules at once. For each rule separately, any real width-four observable that passes those eight tests is conserved on every nonempty periodic word of every length. Eight is the smallest possible number of single-ring tests, even if noncritical rings or longer rings are allowed. No claim is made that 16 is the shortest possible length.

Rings are written in update order. The next bit at site i is bit 4a + 2b + c of the rule number, counting from the least significant bit, where a, b and c are the left, central and right input bits.


```text
1101111000100100
0111011011000100
0101111110010001
1100101110011101
0110000011010110
0010100001100100
1111111010110100
0000101110110100
```

## Checking this certificate

Each ring gives one row in 16 columns. Its entries are the changes in counts of all four-bit blocks. The dot product with the observable is the change in its cyclic sum. Every test row belongs to the unrestricted row span, so equality of ranks proves equality of the two kernels.

The unrestricted rank is finite. Use a directed graph whose vertices are five-bit words and whose edges are six-bit words directed from prefix to suffix. Each edge gives the four-bit output minus the four-bit central input in one-hot coordinates. Every closed walk spells a periodic word and its summed edge row measures the change. This includes words shorter than the window.

Integrate edge weights along fixed paths from the zero vertex to obtain a potential at each vertex. Subtract the potential difference from each edge. The resulting rows vanish against a given observable exactly when its sum is conserved on all closed walks. Indeed, vanishing cycle sums make path integrals independent of the path by appending a common return path. Conversely, potential differences telescope. This is the calculation in [panel.py](panel.py). The independent Boolean polynomial calculation in the upstream [verifier](../accumulation/ca/verify.py) agrees for all 256 cases.

| Rank | 0 | 4 | 5 | 6 | 7 | 8 |
|---|---:|---:|---:|---:|---:|---:|
| Rules | 3 | 3 | 6 | 22 | 54 | 168 |

Rule 0 alone has rank 8. Each added ring can increase the rank by at most one. This certifies optimality in test count.

The search in [discover.py](discover.py) replaces one of eight words at a time. It uses approximate singular vectors to favor rows that complete many deficient spans. Only the exact checker certifies an answer. The stored certificate is portable even if a different linear algebra backend changes the heuristic's trajectory.

## General statement and proof

**Proposition.** Let r be any positive integer. For all elementary binary cellular automata, there exists a common set of exactly 2^(r−1) critical rings, all of the same length, sufficient to test conservation of any real r-block observable. This count is optimal. The length may depend on r.

**1. Dimension bound.** On the binary overlap graph with r-bit edges and (r−1)-bit vertices, the space of functions with zero sum on every cycle consists of gradients. Its dimension is 2^(r−1)−1 by strong connectivity. This also holds for r=1, using one vertex and two loops. Quotienting all 2^r observables by gradients leaves dimension 2^(r−1)+1. Constants are conserved by every map. Therefore each rule's unrestricted defect rank is at most m = 2^(r−1). Rule 0 takes every input to the zero ring. Any observable conserved under it has the same cyclic mean on all rings, so after subtracting a constant it is a gradient. Hence the rank for rule 0 is exactly m.

**2. Critical circulations suffice.** Use the larger overlap graph with (r+2)-bit edges, so the one-step defect depends on one edge. Let V be its space of real circulations. Put charge +1 on an edge if its first two bits differ and −1 otherwise. Write Q for the total charge, a linear functional on V. A critical ring has zero charge.

Strictly positive, zero-charge flows exist. The all-ones flow is one example. Positive rational points of the subspace W = V ∩ ker Q are dense in its positive cone, which spans W. Each such rational point can be scaled to positive integer edge multiplicities. An Euler tour then realizes the flow as a single critical ring, since the full graph is strongly connected and flow is balanced at each vertex.

Fix a rule and an observable passing every critical test. Its summed defect is linear on V and vanishes on W, so it is a scalar multiple of Q. The constant input rings of length one each have charge −1, so the two constant inputs have the same defect. A rule restricts to a deterministic map on those two inputs. On a periodic orbit of that map the defects telescope to zero. Thus the shared defect is zero and the scalar vanishes. The critical and unrestricted spans have equal rank.

**3. Simultaneous choice.** For a rule of rank d, the m row vectors obtained from m variable flows in W can achieve rank d by step 2. Select a d-by-d minor which is a nonzero polynomial on W^m. Use the constant polynomial 1 for rank zero. The product of these minors over the finite family of rules is still a nonzero polynomial, since W^m is a vector space. A nonzero real polynomial cannot vanish on a nonempty open subset of this space. In particular there are positive rational flows on which the product is nonzero, by continuity and density.

Scale each flow to a positive integer circulation, take its Euler tour and repeat tours to reach a common length. These scalings preserve every rank. This gives the required m rings. The rule 0 bound proves optimality.

This is a written argument derived during the investigation. No historical priority, Lean formalization or external review is claimed. The finite certificate was found separately from the editor training runs. The upstream [critical sampling argument](../accumulation/ca/THEOREMS.md) studies when an entire sector at a prescribed length suffices. Here the optimization variable is the number of individual rings, with free common length.
