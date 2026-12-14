# Persistent recursive engine

Start with [Study 9](integrated/README.md) to run an investigator that extends its own working language and uses the resulting representations for further discovery. The [journal command](integrated/run.py) supports restart, deployment and verification. The [example](integrated/THEOREM.md) transfers a learned product program between linear maps and weighted graphs.

[Closed Loop 7I](exchange/README.md) applies a learned proof strategy in two mathematical environments. The [example](exchange/THEOREM.md) derives a finite-field point count with a rule trained only on graphs. The [deployment command](exchange/run.py) accepts new questions and checks proof receipts.

[Closed Loop 7H](agenda/README.md) runs an autonomous research journal. The engine diagnoses delays in its own proofs, generates new questions, constructs candidate laws and chooses how to spend its experiment budget. The [example](agenda/THEOREM.md) traces three successive decisions before the independent evaluation.

[Closed Loop 7G](frontier/README.md) demonstrates online learning that repays its own costs. The [example](frontier/THEOREM.md) follows a conditional proof as arcs close and reopen. The audit removes unfinished proofs while keeping completed routes.

[Closed Loop 7F](implications/README.md) demonstrates proofs that transfer to tasks with different hypotheses. The [worked example](implications/THEOREM.md) shows how one claim becomes two safe bounds on different structures.

[Closed Loop 7E](envelopes/README.md) developed verified proposal rules that improve discovery of further rules in the same proof search. Its [example](envelopes/THEOREM.md) links the saved checkpoints, intervention costs and transfer argument.

[Observable discovery](observables/README.md) infers new coordinates and their operators, verifies exact polynomial identities, persists its discoveries and reuses the resulting language on new equations. [The example](observables/THEOREM.md) includes the final scalar system re-entering the same search. [Loop 7C](insertion/README.md) records the preceding feasibility screen on program insertions.

The [downstream credit experiment](credit/README.md) adds matched descendants, an option to abstain and a selector that learns from paired outcomes. It reuses the instruction language, deployment format and replay journal. A separate journal preserves the original Loop 7 experiment. [The comparison](credit/PROTOCOL.md) specifies what earns credit and when to open assessment.

The [recursive instruction language](language/README.md) turns recurring program fragments into parameterized instructions. Solvers, definitions and the selector that chooses the next instructions can all call them. The language journal supports restart, replay, per-admission withdrawal, a frozen-selector fork and deployment. [Closed Loop 7](language/PROTOCOL.md) fixes the comparison and [the blocker register](../BLOCKERS.md) tracks what remains.

The [failure and recovery extension](guards/README.md) adds independently checked row dependencies, a library of conditional replacement equations and a journal with three withdrawal types. The default experimental run uses a fixed similarity threshold, checks for a breakdown during elimination and remembers just the replacement. The [proof](guards/THEOREM.md) explains when the engine can continue safely.

The [plan scheduler](scheduling/README.md) turns a verified elimination into a conditional program. It selects plans using current field features and past costs. Every changed pivot must work on the current equations before the engine can save the revised program. Its separate journal supports restart, proof replay, export and per-admission withdrawal. See the [worked chain](scheduling/THEOREM.md) for an example of a saved program changing twice.

The [algebraic extension](reductions/README.md) adds a second type of library. It discovers formulas for combining equations, proves cancellation identities and reuses derived equations in later searches. Its journal stays separate so the original strategy run remains replayable. The commands below operate the original strategy engine.

The engine grows a library of executable strategies across process restarts. A strategy is an ordered choice between two earlier strategies, or a trusted primitive. The polynomial application in [Closed Loop 3](../loop3/README.md) uses this engine. A separate four-action example in [the tests](test_engine.py) checks that two learned parents can produce an improvement unavailable to the single-split control.

## Run it

From the Encabulator checkout use Python 3.12. The engine and this environment use the standard library. Keep mutable runs outside the frozen study directory. Each command below finishes after a bounded amount of work.

```sh
python -m research.recursive.loop3.run start ../my-run --steps 3
python -m research.recursive.loop3.run status ../my-run
python -m research.recursive.loop3.run resume ../my-run --steps 5
python -m research.recursive.loop3.run verify ../my-run
python -m research.recursive.loop3.run export ../my-run ../method.json
python -m research.recursive.loop3.run solve ../method.json research/recursive/loop3/results/case.json
```

The distributed workspace also includes a separate continuation in `../Encabulator-Engine`. Use `status`, `verify` or `resume` on it. To recreate the continuation in a fresh checkout, use a new destination.

```sh
python -m research.recursive.loop3.run fork research/recursive/loop3/results/journal ../continuation
python -m research.recursive.loop3.run resume ../continuation --steps 2
```

A fork reruns the whole trajectory with identical seeds. These examples compare a search with reuse disabled and a run where one specific discovery is withdrawn before its first use. The original stays intact. A fork without a cut or alternate arm restores the unmodified trajectory.

```sh
python -m research.recursive.loop3.run fork research/recursive/loop3/results/journal ../flat --arm flat
python -m research.recursive.loop3.run fork research/recursive/loop3/results/journal ../cut --remove 1 68e70c85ef5e6af9958456a5ff117ef637ea30e42e0e8023646c9d54447af5cd
```

A new run accepts `--seed`, `--sample` (fields per family), `--proposals`, `--keep`, `--nodes` and `--arm`. The defaults draw a seed and use 2, 300, 6, 127 and recursive respectively. The arm and budgets stay fixed for a run. Each continuation chooses its own positive step count. There is no three-generation cap or background service. Access to new problems and the cost of retaining and replaying the growing history eventually limit a run.

## How an output becomes an input

[Library](library.py) assigns each method a SHA-256 key over canonical JSON with exactly three fields. Both leaves and internal nodes have the same type.

```json
{"type":"polynomial-strategy-v1","rule":"peel","parents":[]}
```

An internal node replaces the rule with a Boolean feature name and stores the hashes of the true and false methods in order. Either can itself have two parents. The evaluator follows the chosen branch until a primitive returns an answer. The model cannot submit executable code. Parent-first loading, a fixed grammar and content checks prevent circular or unresolved dependencies. Export includes the minimal dependency closure. A fresh interpreter needs the matching grammar and trusted primitive implementations.

[Search](search.py) samples pairs from the current library, measures them on fresh examples, checks for new behavior and retains locally useful methods. All new records become available together at the next generation. Reuse can change which candidates the engine proposes. It cannot alter the search algorithm, scores or verifier. The engine learns solver choices from verified outcomes. An individual polynomial answer is still a witness, not a callable strategy.

## Persistence and trust

[Engine](engine.py) writes a header followed by one hash-linked JSON file per completed generation. Each file includes the verified observation table, proposal digest, selected methods, parent scores, costs and best method. A flushed temporary file becomes visible with a no-overwrite rename on Windows or a hard link on POSIX. A competing stale writer fails without replacing a checkpoint. Interruption before publication leaves the previous generation intact. A fresh process can retry the same step.

Opening a run validates the chain, source versions and selection decisions. `verify` also regenerates the underlying mathematical evidence. Keep an external copy of the printed head hash to detect removal of the entire tail or replacement of a complete journal. Hashes alone do not authenticate the writer. Existing runs are pinned to their original source versions. Preserve those versions when changing the engine.

## Another domain

Supply a trusted adapter with a grammar `spec` containing a type, primitive names and Boolean test names, a version digest, and `observe(index, seed)`. Each observation supplies the publicly observable features, their inspection work, verified costs of all primitive solutions, budget and whether the problem has a solution. Include a digest of the mathematical evidence. Keep labels and costs outside the deployed feature computation. The domain must verify its own primitives, check witnesses and handle deployment. See [the polynomial adapter](../loop3/domain.py) for the boundary.

The generic engine can support other domains with conditional methods. New kinds of mathematical primitives, different composition semantics and automatic changes to the search procedure require further work.
