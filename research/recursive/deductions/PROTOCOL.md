# Closed Loop 2 · algebraic deduction feasibility

## Question and timing

Can composing verified equation reductions yield two successive, useful improvements on new polynomial systems? The first pilot [bounded term selection](../integrals/THEOREM.md). Keep its polynomial identity and final assessment reserve. Replace static term selection with operations that derive relations between unknown coefficients. This is a public opportunity test, with hindsight over candidate methods. No assessment field, assessment seed or fitted winner is needed here.

Lock the [generator](bank.py), [reductions](algebra.py), [registry](language.py), [cost ledger](ledger.py), [gate](gate.py), [runner](run.py), dependencies, thresholds and this protocol before drawing a public seed. During development only old generator smoke cases and toy equations were used for execution checks. Run all gates. A failure stops the study before fitting. If all pass, require an independent audit before designing the controlled training run, with equal-cost flat search, greedy and random libraries, whole-lineage replication, withdrawal before first use, downstream rediscovery, exact restoration and sealed transfer. A feasibility pass cannot itself demonstrate recursion.

## Inputs and screening

Use five public groups, each with four new polynomial support templates and ten systems per template. All supports differ from the other groups, the first pilot and its reserve even under coordinate permutations. Development 1 uses degree 4. Development 2 and calibration 2 use degree 5. Development 3 and calibration 3 use degree 6. These are different templates of a shared generator. The four old assessment descriptions stay untouched.

Construct eight fields per template as f = grad(H) × b where H has maximum allowed degree and a term involving all three variables. The auxiliary fields use cyclic couplings. For two negative slots perturb the first factor before the cross product. Exclude constants from the polynomial basis. Require exactly one independent integral in the bounded basis for positive slots and none for negatives. An exact coefficient identity and an upper bound on nullity modulo 1,000,003 must agree. Reject possible diagonal or time rescalings and permutations using the earlier independent checker. Log exclusions. Allow up to 32 draws per slot, then abort. Screening precedes strategy evaluation and never uses work or search outcomes. The sample measures a deliberately balanced task, not the frequency of conserved quantities in nature.

The algorithm receives the field and the degree only. Require at least 30 soluble fields across four templates in each group. A control that exhausts the available positive solves within the main budget on any later panel closes the solve opportunity there.

## Method language

Each operation consumes and returns a homogeneous integer coefficient system, including a reconstruction tape. A pivot eliminates one coefficient using an exact equation. The residual is solved by ordinary sparse elimination, then the original coefficients are reconstructed in reverse over the rationals, normalized to integers and verified by differentiating the resulting polynomial. Empty answers count only with a full-rank certificate from an independent implementation.

Each of the following primitive operations runs until it has no applicable step.

| Symbol | Action |
| --- | --- |
| Z | Set a coefficient forced by a singleton equation to zero. |
| R | Use a two-term row to fix the ratio of two coefficients. |
| L | Solve for a coefficient that occurs in only one equation. |
| T | Express one coefficient of a three-term row in terms of the other two. |
| D | Subtract scaled rows with identical supports to obtain a shorter equation. |
| S | Use singleton and ratio deductions together, prioritizing singletons. |

Choose the least frequent coefficient of a chosen row, then the lower index. For L choose the single-use column by index. A new method appends an operation different from the preceding one. The branch can run whenever a coefficient remains (*), when more than half remain (>) or when at most half remain (<). Hash the instruction and its parents. The result is callable in the same registry. Run the same enumeration rule through two, three and four primitive calls. Reuse does not discount any executed step.

Compare complete sparse elimination, singleton peeling then sparse elimination, the previous face-first method with complete fallback, ordinary elimination taking the shortest row and least frequent column, and all six single primitives including the fixed ratio implementation S. A greedy optimizer starts at the best primitive and takes its cheapest improving extension until it stops improving or reaches the same cap. Give controls free selection on each public panel. Compare to the cheaper fixed or greedy result, breaking work ties by more budgeted solves.

## Work and decisions

Use the [first pilot's](../integrals/solver.py) coefficient-visit units. Charge the derivative matrix build and column incidences, queue initialization and pops, pivot choice, touched coefficients, fraction-free scaling and normalization, sparse residual formation and solution, rational lifting, final identity checks and branch decisions per the locked interpreter. A singleton deletion counts as a single incidence update. Python copies, sorting, heap implementation, integer bit complexity, offline trace storage and common generation, screening and audit are outside this logical model. Observe clocks separately. Unlimited-work solvability must agree for every program. Score a positive under 2N² units per field for N free coefficients. Report N² and 4N² as sensitivity checks. Negatives incur work without scoring.

Require at least 5% lower execution work with no reduction in budgeted solves on **both** development and calibration of the corresponding stage. Report a hindsight per-field minimum separately. It is a bound and cannot authorize a run.

For each stage compare actual derivation traces on the corresponding public groups, ignoring inert steps. A trace is an ordered sequence of nonempty sweeps, each consisting of its row operations. Require each stage to add an effect absent from all shorter programs on those panels. At stage one check development only. Count A → B → C only if the same A and B are literal callable parents. This is an optimistic filter for potential novelty. It cannot establish causality.

Compare a perfect proposer with 15 draws without replacement from distinct new behaviors per link. If U of M behaviors qualify on both panels, its largest probability gain is choose(M−U,15) / choose(M,15), with draws capped at M. With no useful behavior the gain is zero. Require at least five percentage points at each link. This calculation bounds inclusion of a useful proposal, independently of selecting it for deployment.

Charge one development sweep per stage. Score all 90 two-call methods, then all 15 extensions of A and all 15 extensions of B. Share matrix setup and identical transitions and terminal solves within each training field. Charge every candidate, branch, serialized registration byte and expanded node. Include one validating load of the three admitted records into a fresh registry. Compare total cost after 100 sweeps of calibration 3. Require payback within 50 sweeps against the strongest comparator, a twofold margin. Report the startup floor even if nothing meets the other criteria. Only a chain satisfying both links and payback together can pass. Do not infer a learning result from enumeration.
