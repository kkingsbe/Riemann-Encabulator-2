# How a failed identity supplies an independent equation

## A proof of failure for the plan

Consider the linear map A that sends coefficients of a nonconstant polynomial basis to the coefficients of its derivative along the vector field. Work over the rationals, modulo constants, up to the chosen degree. A plan selects N−1 rows to try to reduce the N unknown coefficients to one free coordinate.

After j nonzero pivots, every remaining equation equals its original row minus a combination of the j earlier independent equations, up to nonzero scaling. A residual row that becomes identically zero therefore proves that its original equation belongs to their span. The selected N−1 equations cannot be independent, even after swapping variables or rows. In contrast, a zero in just the requested pivot column may leave an independent equation. The engine still tries ordinary pivot repair in that situation.

A guard names a degree and positions in the original ordered list of rows. On a new problem those positions are suggestions for where to check. The certificate is the **current** row index and exact pivot prefix reducing that equation to zero. The [checker](audit.py) reconstructs the equations by differentiating monomial words and replays the prefix with integer cross-products. A past observation alone can never veto an equation. A veto applies only to the attempted plan.

## Why twelve rows were insufficient

Suppose some k equations have a rational linear dependence. Clear its denominators and divide out the common divisor. For any prime p at least one coefficient of the resulting primitive vector remains nonzero modulo p. Its support can shrink, so the smallest support in the modular left kernel is a lower bound on k.

The [preflight](opportunity.py) uses p = 1,000,003. With a zero-dimensional kernel there is no dependence. In dimension one count the nonzero coordinates of a generator. In dimension two, each nonzero coordinate is a linear form in two parameters. Its zero set is a line. For a nonzero choice of parameters the largest number of simultaneously vanishing nonzero forms is the largest class of proportional forms. Subtract that multiplicity from their count. In higher dimension grant the conservative bound one.

The calculation refunds every recorded failure for which this lower bound is at most twelve. This grants the chooser the entire attempted bill, perfect knowledge and unchanged later costs. The resulting ceilings were 55,520 of 1,501,281 units in mixed order and 63,547 of 1,435,555 grouped. The ceilings apply only to these fixed histories and proof sizes. A separate nonzero-pattern matching test could refund at most 40,438 and 43,596 units. A matching is necessary for full row rank because a nonzero maximal minor must contain at least one nonzero permutation product.

## Recovery theorem

Keep independent rows B and their substitutions. If d free coordinates remain, back-substitution defines a linear map L from d-dimensional free vectors to ker B. Projection back onto those coordinates is the identity, so L is injective and spans ker B. Pick a free coordinate j. Set it to one and the other free coordinates to zero. Lift and normalize to a nonzero integer vector v proportional to L(eⱼ).

* If Av is zero, v is a verified first integral.
* If Av is nonzero and d = 1, there is no nonzero vector in ker A because ker A lies in the line spanned by v.
* If Av is nonzero and d exceeds one, choose any derivative row a with av nonzero. Every combination of B annihilates v, proving a is independent of B. The j-th coordinate of aL is nonzero. The [solver](kernel.py) checks that multiplying this coordinate by the actual integer vⱼ gives the observed derivative coefficient. It can then eliminate j and reduce d by one.

A remembered equation can avoid constructing that intermediate v. Project a onto the current free coordinates first. If aL is nonzero, choose any nonzero coordinate as pivot. Otherwise try the original construction. Each successful replacement reduces d, giving a finite procedure. A positive identity may finish early. A rank-based negative always needs N−1 independent pivots and the final failed identity. The conclusion is limited to the requested degree.

## What the engine learned on cases 38 and 121

Both fields used degree five, with different coefficients on the same template. At case 38, plan `62c0bbd7` lost row position 41, counted from zero, after 44 pivots. The remaining selected equations supported 53 pivots on 55 variables. The solver found a derivative with a nonzero coefficient at z⁸. That equation supplied pivot column 23. The engine stored the equation name [0, 0, 8] under the plan key and failed position. It stored no coefficients.

On case 121 the same breakdown occurred. The stored equation projected to a nonzero row. The engine solved the field in 5,348 units in the warm stream. Recomputing the replacement took 7,215. Withholding the original admission but charging both its original cost and subsequent rediscovery led to 7,373 at case 121. The [portable example](results/solution.json) pays separately for loading and cold geometry.

The [post-run reconstruction](bounds.py) found identical pivot sequences with and without memory in both orders. It independently priced the first lift, full derivative and row selection for every repair. Giving all 44 choices away for free could save 58,531 units if only those steps were removed and all other bills stayed fixed. Actual reuse avoided 6,597 units. Subtract 3,759 to store the discoveries, 44 to look them up and 33 to choose a projected pivot. The net was 2,761 in each order. The free-choice ceiling barely clears 5% before paying these overheads. It is specific to reproducing the recorded substitutions.

## The longest observed plan chain

The method combining learned monitoring with retention of revised plans produced the sequence 8 → 14 → 73 → 98 → 104 → 189 → 221 → 227 on the mixed stream. The first case stored the root, six more stored revisions, and the last used the result. The previous adaptive strategy produced the same seven plan hashes. These were ordinary pivot changes and did not need the new equation replacement operation.

The [post-run withdrawals](results/bounds.json) suppressed one admission at a time, kept its original cost and rebuilt the full stream. Positive numbers mean removal cost more. All replays retained all 192 budgeted positive solves.

| Plan from case | Change at 227 | Change across 240 | Rediscovered |
| ---: | ---: | ---: | --- |
| 8 | −1,493 | −20,254 | No |
| 14 | +3 | +683 | Yes |
| 73 | +21 | +8,157 | No |
| 98 | 0 | +5,603 | No |
| 104 | −26 | +5,891 | No |
| 189 | +212 | +8,179 | No |
| 221 | −1,795 | +527 | No |

This chain was selected after inspecting results. Changes include later feedback, search and competition for storage. They are neither independent nor additive. Six withdrawals increased aggregate work but removing the root decreased it. The method retaining the chain cost more than the one-use recovery control. These data establish ancestry and sensitivity to intervention, without establishing successive improvements.
