"""Isolated, fully billed runs. Timing is separate from deterministic receipts."""
from random import Random
from time import process_time_ns, perf_counter_ns
import gc

from .problem import N, QUESTIONS, COST_LIMIT, INF, ordering
from .solver import Solver
from .verifier import Judge
from ..library import digest, require, encode

# All methods receive the same adjacent-toll subset relaxation. The fixed
# direct portfolio also includes short and long cost-window lookahead.
ARMS = {
    'learn': ('scan', 0),
    'dfs': ('direct', 0),
    'pair': ('direct', 2),
    'four': ('direct', 4),
    'six': ('direct', 6),
    'eight': ('direct', 8),
    'restart': ('restart', 0),
    'global': ('global', 0),
    **{'limit'+str(k): ('global', 0, N, k) for k in (6, 7, 8, 9, 10)},
    'adaptive': ('global', 0),
}
CONTROLS = tuple(m for m in ARMS if m != 'learn')
SEGMENTS = (1, 8, 24, 48, 96, 97, 144, 192)


def execute(graph, stream, method):
    # Trials begin from empty memory. A warm method can retain all work
    # it would normally carry between queries. No future status is passed in.
    gc.collect()
    start, cpu = perf_counter_ns(), process_time_ns()
    solver = Solver(graph, *ARMS[method])
    judge = Judge(graph)
    charges = solver.bill
    charges['proof_setup'] = judge.setup_work
    initial = sum(charges.values())
    answers, ledger = [], []
    for i, closed in enumerate(stream, 1):
        if i == QUESTIONS//2+1:
            solver.checkpoint()
        if method == 'adaptive' and i == 1:
            # Get a measured price, then cap the all-open catalogue using it.
            verdict = solver.depth_first(closed)
            if verdict[0] < INF:
                solver.ceiling = min(6*N, verdict[0]+2)
            charges['select'] += 3
        else:
            verdict = solver.answer(closed)
        judge.check(closed, verdict)
        price, path = verdict
        answer = [price, None if path is None else list(path)]
        answers.append(answer)
        charges['answer'] += 1+(len(path) if path else 0)
        charges['proof'] = judge.work
        amount = sum(charges.values())
        require(amount <= COST_LIMIT, 'work cap reached')
        ledger.append(amount)
    # Hash the output and certify the separate experiment journal against
    # these delivered bytes. The results are never fed to another method.
    raw = encode(answers)
    out = digest(answers)
    charges['export'] += 2*((len(raw)+7)//8)
    ledger[-1] = sum(charges.values())
    require(ledger[-1] <= COST_LIMIT, 'final work cap')
    result = dict(cost=ledger[-1], ledger=dict(charges), initial=initial, curve=ledger,
                  counts=dict(solver.count), proof_nodes=judge.nodes, checkpoint=solver.checkpoints,
                  answers=answers, delivery=out, cutoff=solver.ceiling)
    # Include disposal of the retained library before stopping the clocks.
    del solver, judge
    return result, dict(cpu=process_time_ns()-cpu, wall=perf_counter_ns()-start)


def run(case, order, names):
    stream = ordering(case['variants'], order)
    methods = list(names)
    Random(digest([case['root'], order, 'order'])).shuffle(methods)
    results, times = {}, {}
    truth = None
    for method in methods:
        event, timing = execute(case['graph'], stream, method)
        prices = [v for v, _ in event['answers']]
        if truth is None:
            truth = prices
        require(prices == truth, 'different verified outcomes')
        results[method], times[method] = event, timing
    return dict(root=case['root'], order=order, variants=stream, results=results,
                positives=sum(x < INF for x in truth)), times
