"""Append verified plans to the persistent engine and replay choices on restart."""
from pathlib import Path

from ..engine import Engine, commit, records
from ..library import digest, encode, require
from .archive import BOOK
from .environment import check, sources, window
from .pivots import compile_pair
from .scheduler import Scheduler


def settings(seed, *, cut=None):
    require(type(seed) is str and seed, 'bad public seed')
    require(cut is None or (type(cut) is list and len(cut) == 2 and type(cut[0]) is int
                            and cut[0] > 0 and type(cut[1]) is str), 'bad withdrawal')
    return dict(seed=seed, cut=cut)


def header(config):
    return dict(format=3, sources=digest(sources()), config=settings(**config))


class SchedulingEngine(Engine):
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
        require(initial == header(self.config), 'engine or data drift')
        self.scheduler = Scheduler('adaptive', compile_pair(BOOK), self.config['cut'])
        self.history = []
        for key, event in log:
            require(encode(self._next()) == encode(event), 'decision or proof drift')
            self.history.append(event)
            self.head = key

    def _next(self):
        entries = window(self.config['seed'], len(self.history)+1)
        receipts = []
        for e in entries:
            rec = self.scheduler.process(e['case'])
            bound = check(e['case'], rec)
            require(bound == int(bool(e['witness'])) == int(bool(rec['answer'])), 'bad decision')
            receipts.append(rec)
        return dict(inputs=digest(entries), receipts=receipts, catalog=digest(self.export()),
                    work=sum(r['work'] for r in receipts))

    def step(self):
        # A failed commit must never leave uncommitted plans in the running engine.
        try:
            event = self._next()
            key = commit(self.path, len(self.history)+1, self.head, event)
        except Exception:
            self.__init__(self.path)
            raise
        self.history.append(event)
        self.head = key
        return event

    def fork(self, path, *, cut=None):
        if cut:
            receipts = [r for e in self.history for r in e['receipts']]
            require(0 < cut[0] <= len(receipts) and receipts[cut[0]-1]['saved'] == 'saved'
                    and receipts[cut[0]-1]['proposal'] == cut[1], 'unknown admission')
        other = self.start(path, dict(self.config, cut=cut))
        for _ in self.history:
            other.step()
        return other

    def export(self):
        return self.scheduler.export()

    def status(self):
        return dict(generations=len(self.history), cases=self.scheduler.events,
                    plans=len(self.scheduler.table), head=self.head,
                    work=sum(e['work'] for e in self.history))
