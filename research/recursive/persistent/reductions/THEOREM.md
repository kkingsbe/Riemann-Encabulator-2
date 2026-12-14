# The operation the engine rediscovered

A learned operation uses a small block of homogeneous equations. It computes a polynomial combination that cancels several variables at once. All 16 learned formulas agree with **signed maximal minors** on their respective sparse blocks. This identification followed the run. The [synthesizer](synthesis.py) solves coefficient constraints and contains no determinant routine. The [audit](audit.py) constructs determinants separately.

## A validation example

Take panel 2, family 3, slot 0 from the [evidence](results/proofs.json.gz). After the usual zero and ratio deductions, three of its rows are 30, 136 and 40. Denote the coefficients of x³y, y⁴z, xy³z and xy⁴ by A, B, C and D respectively. In column order 32, 38, 43 and 44, the [input block](example.json) gives

```text
R₁ = −A + B          + D = 0
R₂ = 7A − 10B + 6C + 14D = 0
R₃ =      −B + 2C  −  3D = 0
```

Generation two discovered a rule whose first two column supports are encoded as 3 and 7. These integers are bit masks. Rows one and two contain A, and all three contain B. The engine uses symbolic entries rather than storing the values above. For a general block with the same pattern, write

```text
R₁ = aA + bB + U
R₂ = cA + dB + V
R₃ =      eB + W
```

The learned multipliers are **ce, −ae, ad−bc**. The weighted coefficient of A is ace − ace. That of B is bce − ade + (ad−bc)e. Both vanish identically. The new equation is therefore ceU − aeV + (ad−bc)W = 0.

In the example the weights evaluate to **−7, −1, 3**. The combination −7R₁ − R₂ + 3R₃ equals −30D. Consequently the coefficient of xy⁴ must be zero. The engine checks the integer equation before dividing by a common factor. At no point does it need the planted polynomial.

## Why every admitted formula is sound

Let M be the n by n−1 matrix of the columns the operation wants to eliminate, with the prescribed structural zeros. Let R be the full n-row matrix and x a vector satisfying Rx = 0. A candidate supplies one polynomial wᵢ per row. The checker expands each entry of wᵀM as a polynomial in independent symbols indexed by matrix position. It checks all resulting integer coefficients are zero, without sampling numerical values. Every specialization respecting the guard therefore has wᵀM = 0. Also wᵀRx = 0 follows from Rx = 0. Appending the derived row preserves every original solution, and keeping every premise prevents the solution space from growing.

The application checker verifies the exact support, multipliers and resulting integer combination on each instance. The engine skips zero multipliers and zero output. The procedure is sound even on singular blocks for which it finds nothing. Every output is another equation, so the argument applies inductively to later uses. The solver only inserts one- and two-term equations, then lifts its answer through the earlier deductions. An independent derivative and modular rank check validates the complete result.

## How the formula was inferred

The search learns the block shape from actual overlapping deductions. It allows each term in wᵢ to use exactly one active cell of each designated column and exactly one cell of each row other than i. There are at most (n−1)! such products. The engine does not know their signs in advance.

To cancel column j, multiply each candidate term by the j entry in its omitted row. Two identical products have to cancel. In this template, swapping that omitted row with the row picked in column j gives the partner. All other column choices are fixed by the product. Thus the corresponding signs must be opposite. The synthesizer builds these constraints, propagates signs, and rejects inconsistent, empty or unpaired proposals. A separate checker multiplies and collects the actual polynomials. The template, search limits and checker are supplied by the researchers.

## Why the determinant comparison works

Delete row i of M and take the determinant of the remaining square matrix. Give these minors alternating signs, starting with positive for row one. Their weighted sum against any designated column is the expansion of a square determinant with that column repeated. Swapping the repeated columns leaves the matrix unchanged while reversing its determinant, so the sum is zero. The [audit](audit.py) compares every learned polynomial with this independent expansion up to one common sign. It then recomputes numerical minors for archived applications and checks the claimed consequences from their original rows.

This establishes rediscovery of a known family in a restricted language. The engine has no general determinant primitive and the trial does not establish that it inferred a theorem for arbitrary block sizes. Neither does this identity establish that using a block formula is cheaper than eliminating one variable at a time.
