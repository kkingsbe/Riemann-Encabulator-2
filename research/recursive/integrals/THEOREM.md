# The limit of longer term selectors

**Post-pilot result.** For the two development groups used to check successive improvements, no expression of any finite size in this pilot's term language saves the required 5% over the strongest fixed method. This is a finite result for the public fields, the six primitives, a single restricted solve with fallback and the stated work model.

## What the solver certifies

For the vector field f in three variables, a polynomial I is a first integral if its derivative along the field is identically zero. Write I as a sum of coefficients cₐ times monomials xᵃ. Each column of the linear system is

```text
D(xᵃ) = sum over i with aᵢ > 0 of aᵢ x^(a−eᵢ) fᵢ.
```

The equation for each output monomial sets its coefficient in the sum to zero. A nonzero vector in the kernel gives a solution after excluding constants. Every row with a single surviving coefficient forces that unknown to zero, so deleting it and repeating preserves every solution. The remaining dependency search in the [solver](solver.py) uses integer column operations with exact common-factor cancellation.

If a linear first integral J with nonzero x coefficient is supplied, its powers through degree d are already known. For each homogeneous degree j, the coefficient of pure xʲ in Jʲ is nonzero and its coefficient in every other power is zero. Subtracting a unique multiple of Jʲ clears that coordinate. Deleting all pure x powers therefore gives exactly one representative of each class modulo the span of the known powers and constants. The claim of novelty is confined to that quotient.

The [independent audit](audit.py) differentiates words by deleting one variable occurrence at a time. It checks positive witnesses with exact integer arithmetic and verifies every negative decision using rank modulo the prime 1,000,003. To test a restricted set of columns, it takes the full modular kernel and sets each omitted coordinate to zero. If these restrictions eliminate the entire modular kernel, the restricted columns have a nonzero maximal minor modulo the prime. That integer minor is also nonzero over the rationals. A nontrivial modular kernel by itself never certifies a rational solution.

For duplicate screening consider a monomial xᵃ in component i. Rescaling time and coordinates multiplies its coefficient by a common factor times the product of the coordinate scales with exponents a−eᵢ. A rational linear relation among the rows (1, a−eᵢ) cancels all those factors after clearing denominators. The corresponding product of absolute coefficient magnitudes is invariant. The audit computes the relations by row reduction and compares the resulting prime exponents under all six coordinate permutations. All 200 public systems have distinct signatures. Equal signatures would have required further review. This check does not exclude equivalence under general changes of basis.

## An extra integral in the generator

One template per group sets f = u × b, where bᵢ = aᵢ + cᵢ xᵢ. Whatever the polynomial vector u, the polynomial

```text
Q = sum over i of (2 aᵢ xᵢ + cᵢ xᵢ²)
```

has gradient 2b, perpendicular to u × b. The perturbations modify u only. Thus **Q is conserved in all 50 of these fields**, including the ten perturbed examples. The [post-run calculation](bound.py) reconstructs and independently checks Q in every one. The experimenters identified this pattern after assessment of the public pilot. The solver found individual polynomials by elimination.

For example, the generator used H = 4x³ + 3y³ + z³ − 4xyz in case `dev1-0-0`. The solver returned Q = −7x² + 4y² − 2z² − 6x − 4y + 4z. A search confined to monomials involving at most two variables cannot represent the term xyz. It can represent all of Q. In total, that restricted search alone solved 162 fields, and its fallback supplied eight additional solutions.

## Closing the language

At a fixed degree, each selector denotes a subset of the full monomial basis. Projection to the quotient for known J commutes with unions and intersections. The six primitive sets remain fixed across all fields of the same degree. Every compound expression denotes the union or intersection of its two inputs. Calling a saved expression has the same cost as expanding its tree.

The [closure procedure](bound.py) begins with all six sets at size one. Finalize the cheapest remaining set and combine it with every previously finalized set, charging one plus both tree sizes. A new set can always be realized by its recorded tree. At termination verify two facts independently of queue order.

1. Each minimum has a realizing primitive or two smaller recorded parents with the stated size.
2. For every pair S, T, both S ∪ T and S ∩ T are present. Each stored size is at most size(S) + size(T) + 1.

By structural induction, any finite expression denotes one of the recorded sets and costs at least its recorded size. Conversely, the recorded tree attains the size. Repeating a set on both sides cannot lower the minimum. On an individual field, equal masks give equal restricted and fallback solve work, and each extra node incurs a positive charge. It therefore suffices to test the shortest tree per mask. This argument allows unlimited depth, including balanced and unbalanced trees.

| Public group | Degree | All masks | Largest minimum tree, nodes | Fixed work | Least possible work | Savings |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Development 1 | 4 | 98 | 11 | 70,033 | 68,459 | 2.25% |
| Development 2 | 5 | 334 | 13 | 179,085 | 179,085 | 0.00% |
| Calibration 2 | 5 | 334 | 13 | 168,863 | 152,536 | 9.67% |
| Development 3 | 6 | 662 | 17 | 238,697 | 229,798 | 3.73% |
| Calibration 3 | 6 | 662 | 17 | 396,394 | 354,606 | 10.54% |

The first row's cheapest mask loses eight budgeted solves. The other minima retain all 34 available solves per group. Even ignoring the solve requirement, the second and third development minima miss the threshold. A method must clear both development and calibration at its stage. Therefore neither link qualifies at any expression depth. The [extended audit](results/bound.json) includes 47,720 additional restricted solves, for 83,600 restricted and 600 full decisions in total.

## Sensitivity and scope

Drop the 50 fields with the extra quadratic and repeat the mask comparison on the remaining 150. Development 2 still gives 142,704 against 142,704. Development 3 gives 188,072 against 192,464, a 2.28% saving. There is still no successful link. This diagnostic changes the group sizes and cannot replace the original test.

This result leaves open methods that inspect the field itself before selecting terms, combine several probes, change the equation system, reuse shared computations within an expression, or synthesize different mathematical operations. A proof for one of those settings would need a new bound.
