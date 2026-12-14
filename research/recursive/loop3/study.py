"""Locked public opportunity check and a separate persistence exercise."""
import argparse
import gzip
import json
from hashlib import sha256
from pathlib import Path
import secrets
import tempfile
import time

from ..integrals.audit import canonical_field, symbols
from ..persistent.engine import Engine, settings, sources as engine_sources
from ..persistent.library import Library, digest, encode, require
from ..persistent.search import evaluate
from .bank import canonical, selected, template
from .bound import analyze, best_split, gate, measure_tree
from .domain import HERE, SPEC, Polynomial, deploy, panel, sources

OUT = HERE/'results'
ROUNDS = 6


def write(path, data):
    with path.open('xb') as f:
        f.write(encode(data))


def read(path):
    return json.loads(path.read_bytes())


def config(seed, arm='recursive', sample=2):
    return settings(seed, arm=arm, proposals=300, nodes=127, examples=4*sample, keep=6)


def design():
    files = sources()
    for name in ('study.py', 'run.py', 'bound.py', 'PROTOCOL.md'):
        files[name] = sha256((HERE/name).read_bytes()).hexdigest()
    files.update({'../persistent/'+k: v for k, v in engine_sources().items()})
    return dict(sources=files, spec=SPEC, rounds=ROUNDS, config=config('PUBLIC'))


def sample_rows(data, seed, number, size):
    return [e['row'] for e in data[number-1]
            if e['entry']['slot'] in selected(seed, number, e['entry']['family'], size)]


class Cache(Polynomial):
    """Share deterministic measurements between arms. Each arm still pays its own bill."""
    def __init__(self, data, seed, size):
        super().__init__(size)
        self.data, self.seed = data, seed

    def observe(self, index, seed):
        require(seed == self.seed, 'seed mismatch')
        return sample_rows(self.data, seed, 2*index-1, self.per_family)


def preflight(seed):
    data, stats, costs, seen, supports = [], [], [], set(), set()
    operations = rejected = 0
    for i in range(1, 2*ROUNDS+1):
        for family in range(4):
            key = canonical(template(seed, i, family))
            require(key not in supports, 'overlapping support')
            supports.add(key)
        entries = panel(seed, i)
        for m in entries:
            entry = m['entry']
            operations += m['operations']
            rejected += entry['attempt']
            field = [symbols(p) for p in entry['case']['field']]
            sig = canonical_field(field)
            require(sig not in seen, 'possible rescaling or relabeling')
            seen.add(sig)
        data.append(entries)
        stats.append(analyze([m['row'] for m in entries]))
        if i % 2:
            sample = sample_rows(data, seed, i, 2)
            costs.append(sum(sum(r['costs'].values()) for r in sample))
        print('Public panel', i, 'residuals', stats[-1]['residuals'],
              'maximum saving', stats[-1]['saving'], flush=True)
    return data, dict(panels=stats, gate=gate(stats, costs), operations=operations,
                      excluded=rejected, supports=len(supports), fields=len(seen),
                      evidence=digest(data))


def development(engine, data):
    reports = []
    for event in engine.history:
        i = event['generation']
        rows = [m['row'] for m in data[2*i-1]]
        # 'best' was selected by that generation using development only.
        key = event['best']['key']
        training = engine.domain.observe(i, engine.config['seed'])
        fixed = best_split(training)
        reports.append(dict(key=key, depth=engine.lib.depths[key]-1,
                            transfer=evaluate(engine.lib, key, rows),
                            stump=measure_tree(fixed, rows), dev=event['best'],
                            count=event['evaluated'], admissions=len(event['admitted'])))
    return reports


def summarize(engine, data):
    lib = engine.lib
    by_key = {a['key']: e['generation'] for e in engine.history for a in e['admitted']}
    two = sum(all(lib.records[p]['parents'] for p in node['parents'])
              for node in lib.records.values() if node['parents'])
    reports = development(engine, data)
    total = {k: sum(r['transfer'][k] for r in reports) for k in ('work', 'solves')}
    return dict(status=engine.status(), reports=reports, paired=two,
                transfer=total, distinct_admissions=len(by_key))


def intervention_targets(engine):
    # Decide from the training history before looking at calibration.
    events = engine.history
    when = {a['key']: e['generation'] for e in events for a in e['admitted']}
    root = events[-1]['best']['key']
    def ancestors(k):
        path = []
        while engine.lib.records[k]['parents']:
            k = max(engine.lib.records[k]['parents'], key=lambda p: (engine.lib.depths[p], p))
            if k in when:
                path.append([when[k], k])
        return path[::-1]
    if len(ancestors(root)) < 2:
        root = max(engine.lib.records, key=lambda k: (engine.lib.depths[k], k))
    return root, ancestors(root)[:2]


def exercise(target, seed, data):
    runs = {}
    sample = Cache(data, seed, 2)
    primary = Engine.start(target/'journal', sample, config(seed))
    for i in range(ROUNDS):
        primary = Engine(target/'journal', sample)
        primary.step()
    primary = Engine(target/'journal', sample, verify=True)
    runs['recursive'] = primary
    root, cuts = intervention_targets(primary)
    with tempfile.TemporaryDirectory() as scratch:
        tmp = Path(scratch)
        for arm in ('flat', 'random'):
            runs[arm] = primary.fork(tmp/arm, arm=arm)
        full = Engine.start(tmp/'full', Cache(data, seed, 10), config(seed, sample=10))
        list(full.run(ROUNDS))
        runs['full'] = full
        for j, cut in enumerate(cuts):
            name = 'remove'+str(j+1)
            runs[name] = primary.fork(tmp/name, cut=cut)
        restored = primary.fork(tmp/'restored')
        require(restored.head == primary.head and restored.history == primary.history,
                'restoration drift')
        comparison = {k: summarize(v, data) for k, v in runs.items()}
        histories = {k: v.history for k, v in runs.items()}

    winner = primary.history[-1]['best']['key']
    archive = primary.lib.export(winner)
    library = Library.load(SPEC, archive)
    decisions = []
    for m in data[-1]:
        result = deploy(library, winner, m['entry']['case'])
        trusted = m['results'][result['strategy']]
        require(result['answer'] == trusted['answer'], 'fresh solver disagreement')
        decisions.append(result)
    final = comparison['recursive']['reports'][-1]['transfer']
    require(sum(r['work'] for r in decisions) == final['work'], 'deployment price drift')
    return dict(arms=comparison, cuts=cuts, target=root, restored=restored.head,
                winner=digest(archive), load=len(encode(archive)), fresh=digest(decisions),
                histories=digest(histories)), histories, archive, decisions


def compressed(file, data, replay):
    if replay:
        require(json.loads(gzip.decompress(file.read_bytes())) == data, 'archive drift')
    else:
        with file.open('xb') as stream:
            stream.write(gzip.compress(encode(data), mtime=0))


def run(out, replay):
    lock = design()
    require(lock == read(out/'lock.json'), 'source drift')
    if not replay:
        write(out/'seed.json', dict(lock=digest(lock), public=secrets.token_hex(16)))
    draw = read(out/'seed.json')
    require(draw['lock'] == digest(lock), 'seed drift')
    seed = draw['public']
    start, cpu = time.perf_counter(), time.process_time()
    data, pilot = preflight(seed)
    print('Controlled study gate', pilot['gate'], flush=True)
    measured = time.perf_counter()
    compressed(out/'proofs.json.gz', data, replay)
    if replay:
        require(read(out/'pilot.json') == pilot, 'preflight drift')
    else:
        write(out/'pilot.json', pilot)
    with tempfile.TemporaryDirectory() as scratch:
        result, histories, archive, answers = exercise(Path(scratch) if replay else out, seed, data)
    result.update(seed=draw, pilot=digest(pilot))
    compressed(out/'histories.json.gz', histories, replay)
    outputs = {'summary': result, 'winner': archive, 'case': data[-1][0]['entry']['case'],
               'deployment': answers}
    for name, obj in outputs.items():
        if replay:
            require(read(out/(name+'.json')) == obj, name+' drift')
        else:
            write(out/(name+'.json'), obj)
    require(lock == design(), 'source changed during run')
    if replay:
        restored = Engine(out/'journal', Polynomial(), verify=True)
        require(restored.head == result['restored'], 'archived journal drift')
    else:
        write(out/'clock.json', dict(screen_s=measured-start,
                                     exercise_and_archive_s=time.perf_counter()-measured,
                                     cpu_s=time.process_time()-cpu))
    print('Summary', digest(result), result['arms']['recursive']['status'], flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=['lock', 'pilot', 'replay'])
    parser.add_argument('--out', type=Path, default=OUT)
    args = parser.parse_args()
    if args.action == 'lock':
        args.out.mkdir(parents=True, exist_ok=False)
        spec = design()
        write(args.out/'lock.json', spec)
        print('Design', digest(spec))
    else:
        run(args.out, args.action == 'replay')
