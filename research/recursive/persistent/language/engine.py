"""Persistent language induction with restart, intervention and portable deployment."""
from pathlib import Path

from ..engine import Engine, commit, records
from ..library import digest, encode, require
from .algebra import Vocabulary
from .environment import ARMS, sources
from .search import Search
from .vm import evaluate


def header(root, arm, cut):
    require(type(root) is str and root and arm in ARMS, 'invalid run')
    require(cut is None or (type(cut) is list and len(cut) == 2 and type(cut[0]) is int
                            and cut[0] > 0 and type(cut[1]) is str), 'invalid cut')
    return dict(format=5, root=root, arm=arm, cut=cut, sources=digest(sources()))


def export(search):
    return dict(library=search.lib.export(), selector=search.controller.copy(),
                solver=search.lib.parse(search.pool[0]))


def load(doc):
    require(type(doc) is dict and set(doc) == {'library', 'selector', 'solver'}, 'invalid export')
    lib = Vocabulary.load(doc['library'])
    return lib, lib.expand(doc['selector']), lib.expand(doc['solver'])


def deploy(doc, rows):
    lib, _, solver = load(doc)
    return dict(result=evaluate([solver], rows)[0], code=solver,
                load=len(encode(doc))+sum(4*len(b['expansion']) for b in lib.records.values()))


class LanguageEngine(Engine):
    @classmethod
    def start(cls, path, root, arm='D', cut=None):
        initial = header(root, arm, cut)
        path = Path(path)
        path.mkdir(parents=True, exist_ok=False)
        commit(path, 0, None, initial)
        return cls(path)

    def __init__(self, path):
        self.path = Path(path)
        log = records(self.path)
        self.head, start = next(log)
        root, arm, cut = start['root'], start['arm'], start['cut']
        require(start == header(root, arm, cut), 'changed interpreter or run')
        self.search = Search(root, arm, cut)
        self.history = []
        for key, event in log:
            require(encode(self.search.step()) == encode(event), 'admission replay failed')
            self.history.append(event)
            self.head = key

    def step(self):
        try:
            event = self.search.step()
            key = commit(self.path, len(self.history)+1, self.head, event)
        except Exception:
            self.__init__(self.path)
            raise
        self.history.append(event)
        self.head = key
        return event

    def fork(self, path, *, cut=None, arm=None):
        if cut:
            require(arm is None and 0 < cut[0] <= len(self.history) and any(
                a['key'] == cut[1] and not a['withdrawn']
                for a in self.history[cut[0]-1]['admissions']), 'unknown withdrawal')
        other = self.start(path, self.search.root, arm or self.search.arm, cut)
        for _ in self.history:
            other.step()
        return other

    def export(self):
        return export(self.search)

    def status(self):
        return dict(generations=len(self.history), head=self.head, arm=self.search.arm,
                    instructions=len(self.search.lib.records),
                    depth=max(self.search.lib.depths.values(), default=0),
                    selector_changes=sum(e['before'] != e['after'] for e in self.history),
                    work=sum(e['work'] for e in self.history))
