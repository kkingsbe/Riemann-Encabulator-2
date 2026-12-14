"""Versioned guard and replacement journals using the persistent engine's commit loop."""
from pathlib import Path

from ..engine import commit, records
from ..library import digest, encode, require
from ..scheduling.engine import SchedulingEngine
from ..scheduling.environment import check
from .environment import sources, window
from .scheduler import Guarded, MODES


def settings(seed, *, method='patched_fixed', cut=None):
    require(type(seed) is str and seed and method in MODES, 'bad identity')
    require(cut is None or (type(cut) is list and len(cut) == 3 and
                            cut[0] in ('watch', 'remedy', 'plan') and type(cut[1]) is int
                            and cut[1] > 0 and type(cut[2]) is str), 'bad intervention')
    return dict(seed=seed, method=method, cut=cut)


def header(config):
    return dict(format=4, sources=digest(sources()), config=settings(**config))


def build(method, cut=None):
    options = {}
    if cut:
        kind, event, ref = cut
        arg = dict(watch='withdraw', remedy='patch_cut', plan='plan_cut')[kind]
        options[arg] = [event, ref if kind == 'plan' else int(ref)]
    return Guarded(method, **options)


def admissions(receipts):
    for i, r in enumerate(receipts, 1):
        t = r['attempt'] or {}
        for field, kind, name in [('admissions', 'watch', 'added'), ('remedies', 'remedy', 'position')]:
            for a in t.get(field, []):
                if not a['withdrawn']:
                    yield [kind, i, str(a['body'][name])], a['key']
        if r['saved'] == 'saved':
            yield ['plan', i, r['proposal']], r['proposal']


class GuardEngine(SchedulingEngine):
    @classmethod
    def start(cls, path, config):
        initial = header(config)
        path = Path(path)
        path.mkdir(parents=True, exist_ok=False)
        commit(path, 0, None, initial)
        return cls(path)

    def __init__(self, path):
        self.path = Path(path)
        log = records(self.path)
        self.head, initial = next(log)
        self.config = initial['config']
        require(initial == header(self.config), 'changed engine or sources')
        self.scheduler = build(self.config['method'], self.config['cut'])
        self.history = []
        for key, event in log:
            require(encode(self._next()) == encode(event), 'journal replay failed')
            self.history.append(event)
            self.head = key

    def _next(self):
        entries = window(self.config['seed'], len(self.history)+1)
        receipts = []
        for e in entries:
            r = self.scheduler.process(e['case'])
            require(check(e['case'], r) == int(bool(r['answer'])) == int(bool(e['witness'])),
                    'outcome mismatch')
            receipts.append(r)
        return dict(inputs=digest(entries), receipts=receipts, catalog=digest(self.export()),
                    work=sum(r['work'] for r in receipts))

    def fork(self, path, *, cut=None):
        if cut:
            data = [r for e in self.history for r in e['receipts']]
            require(any(item == cut for item, _ in admissions(data)), 'unknown admission')
        alt = self.start(path, dict(self.config, cut=cut))
        for _ in self.history:
            alt.step()
        return alt

    def status(self):
        return dict(super().status(), method=self.scheduler.method,
                    guards=len(self.scheduler.rules.records), remedies=len(self.scheduler.remedies.items))
