# One formula covers ten other rules at every width from five onward

The first training run of [Study 8](README.md) supplies a concrete chain. The system found tables at widths four and five and solved a new six-bit problem with their descendant. The generalization and proof below are a separate analysis by the research assistant after scoring. The experiment receives no credit for discovering this theorem.

## From a recorded witness to a family

In run 0 the newly admitted parent had hexadecimal truth table **FFF2**. It encoded rule 186 as 250, among other verified laws. The constructor replaced the bit in slot 2 (counting from the right starting at zero) by the OR of two adjacent bits. The resulting table **FFFFFFF2** still mapped 186 to 250. The same replacement produced **FFFFFFFFFFFFFFF2** and solved held-out rule 214 → 250 in episode 101, at attempt 502. Run and episode indices start at zero. The deployed method won 75 of 192 episodes against the expert’s 49. Blocking this parent left the expert in place after validation. The [aggregate comparison](results/summary.json) went the other way.

Read an input word from left to right as a binary integer. At every width k ≥ 2 define Fₖ to vanish exactly at 0, 2 and 3. Equivalently, take the OR of the first k−2 bits and the indicator that the last two bits are 01. Bit j of the truth table gives the value at input j. Its integer is 2^(2^k) − 14. Splitting any input in the OR prefix by another OR grows the family by one bit.

## Classification

**Theorem.** For each k ≥ 5 the sliding map Fₖ intertwines the elementary binary rule R with rule 250 exactly for

**158, 178, 182, 186, 190, 214, 222, 242, 246, 250 and 254.**

The map depends on both endpoints and realizes all eight output triples. The study excludes the self-map 250 → 250, leaving ten admissible identities. Width five is minimal for 214 → 250 **within this formula family**. No minimum over other maps is claimed.

**Identity.** Let Uᵣ(x) be the word formed by applying R to all overlapping triples of x. Rule 250 takes the OR of the two outer bits. For every word x of length k+2 we need

    Fₖ(Uᵣ(x)) = Fₖ(first k bits of x) OR Fₖ(last k bits of x).

Since this is a local identity, it applies at every position on every ring, including rings with repeated positions.

### Necessity

Write bⱼ for R on the three-bit binary form of j. All zeros forces b₀ = 0 and all ones forces b₇ = 1. Now put a single one at the far left or far right. Only the first or last updated bit can be nonzero, forcing b₄ = b₁ = 1.

Take a length k+2 prefix of the repeating word 1010… . Its first bit makes the right side one. If b₂ and b₅ both vanish every updated bit is zero, a contradiction. Likewise the repeating word 110110… requires at least one of b₃, b₅ and b₆ to be one. Enumerating the four remaining free bits under these two restrictions leaves exactly the eleven rules listed above.

### Sufficiency

The [short checker](family.py) verifies the identity at k = 5 for all 128 seven-bit words for each of the eleven rules. The finite step can also be reproduced by hand using this loop.

    for each listed R and every seven-bit word x
        form y from the five successive R outputs
        check that y is outside {0, 2, 3} exactly when
        either the first or the last five bits of x are outside {0, 2, 3}

For the induction step, write the longer input as a, b, c followed by the remaining bits. Remove a and apply the width k identity to the suffix. Call its common value D. The first k bits of the suffix begin with b and c, so D includes b OR c. Because Fₖ₊₁ on a word is its first bit OR Fₖ on its suffix, the longer identity reduces to

    R(a,b,c) OR D = a OR D.

If b or c is one then both sides are one. Otherwise R(a,0,0) = a by b₀ = 0 and b₄ = 1. This proves the identity for all larger widths.

### Nondegeneracy and the lower bound

Either endpoint alone changes the all-zero output to one. For triples 000 through 111 in binary order, take the following integers as (k+2)-bit words, padding with leading zeros.

| Output triple | 000 | 001 | 010 | 011 | 100 | 101 | 110 | 111 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Input integer | 0 | 1 | 2 | 8 | 2^(k+1) | 4 | 2^k | 16 |

The three k-bit windows have integer values floor(x/4), floor(x/2) modulo 2^k and x modulo 2^k. Checking membership in {0, 2, 3} gives the stated triples for every k ≥ 5. For rule 214 the words 0100, 01000 and 101100 violate the identity at widths two, three and four respectively.

Run `python -B -m research.recursive.library.family` from the fork root to check the finite base, induction conditions, lower bound, example and the original scalar verifier at widths five through seven.
