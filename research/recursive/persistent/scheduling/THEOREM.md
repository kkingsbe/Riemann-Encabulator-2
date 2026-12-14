# Why the solver can test a subset of equations

Let the candidate first integral be a polynomial in three variables with rational coefficients and total degree at most d. Ignore the constant term. There are N = 34 unknown coefficients at degree four and N = 55 at degree five. For a polynomial vector field F, form the linear map

    A(c) = F · ∇(Σᵤ cᵤ xᵘ).

Rows of A correspond to monomials of the derivative. The question is whether A has a nonzero kernel. All conclusions below concern this bounded problem.

## A plan is conditional

A plan gives N−1 distinct derivative monomials and N−1 distinct pivot columns in order. It contains no old coefficients. For a field term with coefficient a and exponent b in component i, the derivative row e can receive its contribution only from the basis exponent u = e−b+unitᵢ. If u is in the basis with uᵢ positive, add a uᵢ at column u. This is the usual derivative computed in reverse index order. The [interpreter](kernel.py) can cache these positions for each plan.

**Claim.** Suppose the selected rows allow N−1 successive nonzero pivots after any recorded row or column changes. A single full polynomial identity test then decides existence, including a certificate of absence when that test fails.

Let B contain exactly the selected rows. At each step divide by a nonzero pivot pⱼ, solve for its variable and substitute in all affected active rows. For another row t the new coefficients are

    t′ₖ = tₖ − tⱼ pₖ / pⱼ.

This is the two-row cancellation identity divided by a nonzero multiplier. Both the [symbolic lowering](pivots.py) and ordinary direct substitution give the same expression. Only entries present in the pivot need updating. Exact rational arithmetic preserves solutions. Each nonzero pivot removes an independent equation and one distinct variable. Thus rank B = N−1, and setting the sole free variable to one and lifting gives a nonzero vector v spanning ker B.

Every vector in ker A lies in ker B. If A(v) = 0, v gives a nonconstant first integral. Otherwise the only multiple of v annihilated by A is zero. The bounded problem then has no nonconstant solution. This last conclusion depends on the rank evidence. A failed identity on an arbitrary candidate proves no such thing.

A missing pivot allows a new nonzero choice among remaining equations and variables. Swapping those choices keeps the rank argument valid. If the solver cannot finish, it discards the partial answer and runs the full solver. A plan applies on a later field only after checking the pivots again. A separate [audit](audit.py) reconstructs the derivative by deleting letters in monomial words, replays pivots with integer cross-products and checks ranks modulo 1,000,003. A full-rank minor modulo this prime is nonzero over the rationals. On positives a nonzero identity supplies the matching lower bound on kernel dimension.

## One observed chain

Cases are numbered from one in the mixed stream. All four fields had degree four. The first three came from different templates. Cases 131 and 217 shared a template with different coefficients.

| Case | Observed action | Work | Full solve from scratch |
| ---: | --- | ---: | ---: |
| 61 | Fall back and store plan `27df955a7` | 12,027 | 9,513 |
| 66 | Change one pivot and save `5edd4d4d3` after proving full rank | 7,350 | 8,191 |
| 131 | Change eight pivots and save `e7d1aaf32` after proving an identity | 7,242 | 10,190 |
| 217 | Use that plan unchanged and prove full rank | 5,235 | 9,322 |

The [withdrawals](results/cascade.json) rebuild every later decision from the original stream. Suppressing registration still pays the original extraction and storage bill. Negative changes in the last column mean removal helped the entire run.

| Plan withheld | Case 217 work | Change on case 217 | Change across all 240 |
| --- | ---: | ---: | ---: |
| 61 | 6,470 | +1,235 | −31,575 |
| 66 | 6,490 | +1,255 | −15,110 |
| 131 | 6,510 | +1,275 | −9,869 |

This is a dependency chain with a measurable local effect. Selecting it after seeing the run makes it an illustration. Cache competition, lookup cost and feedback also change after a withdrawal. Effects from different forks cannot be added. Each intervention retained all 192 budgeted positive solves.

## How much can switching save?

Fix recorded costs c(i,m) of case i in stream m. A chooser that pays no selection or state maintenance cost and can take any recorded bill must spend at least Σᵢ minₘ c(i,m). Choosing each minimizer attains this sum. Compared with the cheapest whole stream, maximum savings equal minₘ Σᵢ c(i,m) minus that sum. This [calculation](bounds.py) allows inconsistent histories. It only bounds switching among these specific bills. A policy that creates new plans or changes the future state can change the available bills.

| Recorded alternatives | Mixed saving | Grouped saving |
| --- | ---: | ---: |
| Store repairs or use once | 3.97% | 0.90% |
| Also include fixed 90% reuse | 6.97% | 2.04% |
| Also include a full solve | 18.66% | 15.83% |

A narrower [diagnostic](results/bounds.json) keeps the charges for lookup and registration in the use-once run. With future state frozen, avoiding failed attempts alone would save 175,233 units in mixed order and 158,752 in grouped order. Even perfect avoidance of successful attempts whose trial bill exceeded a full solve saves just 3,650 and 3,301 more units respectively. These are retrospective diagnostics. An actual predictor must pay for its own checks and live with its changed history.
