"""Reuse the append-only journal and the portable language package."""
from pathlib import Path

from ..engine import commit, records
from ..language.engine import LanguageEngine
from ..library import digest, encode, require
from .environment import ARMS, sources
from .search import Search


def header(root, arm, cut):
    require(type(root) is str and root and arm in ARMS, 'invalid run')
    require(cut is None or (type(cut) is list and len(cut) == 2 and type(cut[0]) is int
                            and cut[0] > 0 and type(cut[1]) is str), 'invalid cut')
    return dict(format=6, root=root, arm=arm, cut=cut, sources=digest(sources()))


class CreditEngine(LanguageEngine):
    @classmethod
    def start(cls, path, root, arm='R', cut=None):
        initial = header(root, arm, cut)
        path = Path(path)
        path.mkdir(parents=True, exist_ok=False)
        commit(path, 0, None, initial)
        return cls(path)

    def __init__(self, path):
        self.path = Path(path)
        log = records(self.path)
        self.head, h = next(log)
        root, arm, cut = h['root'], h['arm'], h['cut']
        require(h == header(root, arm, cut), 'changed experiment')
        self.search = Search(root, arm, cut)
        self.history = []
        for key, event in log:
            require(encode(self.search.step()) == encode(event), 'credit replay failed')
            self.history.append(event)
            self.head = key
