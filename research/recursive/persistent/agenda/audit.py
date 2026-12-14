"""Independent cross-checks of the sealed results and the decisions that produced them."""
from collections import Counter
import gzip
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory

from .calculus import restore
from .engine import ARMS, LIMITS, FIXED, Journal
from .field import Field
from .review import Examiner, examination
from .score import FAMILIES, summarize
from .study import OUT, STAGES, check_lock, draw, entries, publication, read, store
from ..library import digest, require


def raw_hash(path):
    with gzip.open(path, 'rb') as f:
        return sha256(f.read()).hexdigest()


def repeat_session(data, root, expected):
    with TemporaryDirectory() as tmp:
        folder = Path(tmp)/'research'
        agent = Journal.start(folder, data, 'auto', root)
        agent.advance(5)
        mid = agent.head
        resumed = Journal(folder)
        submitted = resumed.advance(5)
        final = Journal(folder)
        require(final.agent.history == expected and final.agent.export() == submitted and
                final.head == resumed.head, 'restart divergence')
        return [mid, final.head]


def count_delta(field, book, t, grade):
    """Second representation of every scored site and publication prefix."""
    last = field.step(field.step(field.initial, book[:5]), book[:5])
    base = last
    curve = []
    for depth in range(6, len(book)+1):
        rules = book[:depth]
        last = field.step(field.step(field.initial, rules), rules)
        curve.append((last ^ base).bit_count())
    require(grade['curve'] == curve and grade['new'] == (last ^ base).bit_count(),
            'ground count mismatch')
    n, b = t['size'], len(t['seeds'])
    packed = sum(1 << (j*n*n+i*n+k) for i, bits in enumerate(grade['extra'])
                 for k in range(n) for j in range(b) if bits >> (k*b+j) & 1)
    require(packed == last ^ base, 'wrong implication support')


def inspect(data, events, submitted):
    """Check that every selected goal is a real delay and the trial return is realized."""
    axioms = data['axioms']
    book = restore(axioms, [])
    panel = Examiner(axioms, data['boards'])
    original = sum(x.bit_count() for x in panel.second)
    curve = panel.grade(submitted)['curve']
    earlier = 0
    for step, event in enumerate(events):
        first = panel.apply(panel.start, book)
        second = panel.apply(first, book)
        layers = [panel.start, first, second, panel.apply(second, book)]
        reach = [sum(row.bit_count() for row in x) for x in layers]
        require(event['receipt']['reach'] == reach and reach[2] == original+earlier,
                'incorrect diagnosis')
        for q in event['questions']:
            require(q['reasons'] and sum(q['lag']) > 0, 'missing disposition')
        if not event['paper']:
            require(event['done'], 'empty publication')
            continue
        pick = event['chosen']
        winner = dict(event['tests'])[pick]
        require(winner == max(dict(event['tests']).values()) == curve[step]-earlier > 0,
                'unrealized practice gain')
        earlier = curve[step]
        q, = [q for q in event['questions'] if 'scheduled' in q['reasons']]
        outer, holes = q['goal']
        calls = event['paper']['proof']
        path = [c[0] for c in calls[:-1]]+[pick]
        require(calls[-1] == [outer, 0, 0] and path in q['plans'] and
                [c[1:] for c in calls[:-1]] == holes, 'method does not answer question')
        # Missing premises from the selected outer rule must be exactly
        # those filled by the program at actual delayed sites.
        n, b = panel.side, panel.count
        expected = [0, 0]
        for depth in (1, 2):
            def occupied(delay, x, y):
                return (layers[delay][x % n] >> (b*(y % n)+j)) & 1
            for x in range(n):
                new = layers[depth+1][x] ^ layers[depth][x]
                while new:
                    bit = new & -new
                    new -= bit
                    y, j = divmod(bit.bit_length()-1, b)
                    if not all(occupied(depth, x+a, y+c) for a, c in book[outer]):
                        continue
                    missing = [[a, c] for a, c in book[outer] if not occupied(depth-1, x+a, y+c)]
                    if missing == holes:
                        expected[depth-1] += 1
        require(expected == q['lag'], 'false bottleneck')
        book = restore(axioms, submitted[:step+1])


def audit(out):
    check_lock(out)
    used = set()
    for stage in STAGES:
        folder = out/stage
        tasks = draw(stage, read(folder/'research-key.json')['key'], used)
        require(tasks == read(folder/'theories.json'), 'changed subjects')
    sealed = read(folder/'seal.json')
    key = read(folder/'examination-key.json')
    exports = read(folder/'publications.json')
    exams = list(entries(folder/'exam.jsonl.gz'))
    summary = summarize(exams, 'assessment')
    summary.update(exam=raw_hash(folder/'exam.jsonl.gz'), seal=digest(sealed))
    require(summary == read(folder/'summary.json') and sealed['outputs'] == digest(exports)
            and sealed['journal'] == raw_hash(folder/'journal.jsonl.gz') and
            sealed['design'] == digest(read(out/'lock.json'))
            and key['seal'] == digest(sealed), 'bad seals')
    result = {}
    for family in FAMILIES:
        result[family] = dict(totals={m:Counter() for m in ARMS}, decisions=Counter(),
                              depths=Counter(), probes=Counter(), changes=Counter(),
                              records=[], stop=Counter())
    for task, log, submitted, exam in zip(tasks, entries(folder/'journal.jsonl.gz'), exports, exams,
                                           strict=True):
        root, data = task['root'], task['data']
        r = result[task['family']]
        require(submitted == publication(log) and log['root'] == root == exam['root'] and
                exam['tasks'] == examination(digest([key['key'], root])) and
                exam['behavior'] == submitted['behavior'], 'input or submission mismatch')
        field = Field(exam['tasks'])
        for arm in ARMS:
            turns = log['arms'][arm]
            methods = submitted['arms'][arm]
            book = restore(data['axioms'], methods)
            count_delta(field, book, exam['tasks'], exam['arms'][arm])
            total = Counter()
            for j, e in enumerate(turns):
                require(e['cycle'] == j+1 and e['done'] == (j == len(turns)-1), 'bad stop')
                total.update(e.get('work', {}))
                total.update(probes=len(e['tests']), papers=int(e['paper'] is not None))
                require(total == Counter(e['total']) and total <= Counter(LIMITS), 'unbilled work')
                require(all(q['reasons'] for q in e['questions']), 'lost rejection reasons')
                if arm == 'focus' and e['paper']:
                    require(e['paper']['proof'][-1][0] == turns[0]['schedule'][j], 'topic changed')
            if arm in FIXED:
                require([t['chosen'] for t in turns] == turns[0]['schedule'], 'changed schedule')
            r['totals'][arm].update(total)
        events = log['arms']['auto']
        papers = submitted['arms']['auto']
        inspect(data, events, papers)
        if 'restart' not in r:
            r['restart'] = repeat_session(data, root, events)
        behavior = submitted['behavior']
        for k in ('questions', 'pivots', 'late', 'changed', 'rejected', 'publications'):
            r['decisions'][k] += behavior[k]
        r['probes'].update(behavior['sizes'])
        r['depths'].update(exam['arms']['auto']['depths'])
        r['stop'].update(e['stop'] for e in events)
        for method, cut in [('half', 5), ('stale', 0)]:
            alternative = submitted['arms'][method]
            require(alternative[:cut+1] == papers[:cut+1], 'unmatched intervention prefix')
            r['changes'][method] += alternative != papers
        delta = exam['arms']['auto']['new']-exam['arms']['focus']['new']
        r['records'].append(dict(root=root, delta=delta, papers=len(papers),
                                 depth=max(exam['arms']['auto']['depths'], default=0)))
    for r in result.values():
        r['probes'] = {str(k):v for k, v in r['probes'].items()}
        r['depths'] = {str(k):v for k, v in r['depths'].items()}
    return result


if __name__ == '__main__':
    findings = audit(OUT)
    dest = OUT/'audit.json'
    store(dest, findings, dest.exists())
    for name, report in findings.items():
        print(name, {k:v for k, v in report.items() if k not in ('records', 'totals')})
