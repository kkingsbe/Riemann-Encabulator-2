"""An algebraic extension of the persistent engine with its own versioned journal."""
from pathlib import Path

from ..engine import Engine, commit, records, sources as engine_sources
from ..library import digest, encode, require
from .checker import KIND, MAX_ROWS
from .environment import Residuals, training
from .miner import PAIR_LIMIT, discover
from .rules import Rulebook
from .solver import POLICY


def settings(seed, *, keep=3, pair_limit=PAIR_LIMIT, cut=None):
    require(type(seed) is str and seed and type(keep) is int and keep > 0 and
            type(pair_limit) is int and pair_limit > 0, 'invalid budget')
    require(cut is None or (type(cut) is list and len(cut) == 2 and type(cut[0]) is int
                            and cut[0] > 0 and type(cut[1]) is str), 'intervention')
    return dict(seed=seed, keep=keep, pair_limit=pair_limit, cut=cut)


def header(domain, config):
    return dict(format=2, engine=engine_sources(), domain=domain.version,
                type=KIND, max_rows=MAX_ROWS, policy=digest(POLICY), config=settings(**config))


class ReductionEngine(Engine):
    """Reuse the original engine's step, run, atomic storage and evidence chain."""

    @classmethod
    def start(cls, path, config):
        description = header(Residuals(), config)
        path = Path(path)
        path.mkdir(parents=True, exist_ok=False)
        commit(path, 0, None, description)
        return cls(path)

    def __init__(self, path, *, verify=False):
        self.path, self.domain = Path(path), Residuals()
        log = records(self.path)
        self.head, initial = next(log)
        self.config = initial['config']
        require(initial == header(self.domain, self.config), 'engine, adapter or policy drift')
        self.lib = Rulebook()
        self.history = []
        for key, item in log:
            event, rows = item['event'], item['rows']
            i = len(self.history)+1
            require(rows['generation'] == event['generation'] == i, 'wrong generation')
            if verify:
                require(rows == self.domain.observe(i, self.config['seed']), 'input drift')
                require(event == self._plan(rows), 'search drift')
            self._advance(key, event)

    def _plan(self, rows):
        i = len(self.history)+1
        matrices, setup = training(i, self.config['seed'])
        require(rows == self.domain.observe(i, self.config['seed']), 'observations changed')
        result = discover(matrices.items(), self.lib, self.config['keep'],
                          pair_limit=self.config['pair_limit'])
        result['generation'] = i
        result['setup'] = setup
        result['cost'] = dict(total=setup+sum(result['work'].values())+len(encode(result['admitted'])))
        cut = self.config['cut']
        if cut and i == cut[0]:
            require(any(a['key'] == cut[1] for a in result['admitted']), 'unknown withdrawal')
            result['withdrawn'] = cut[1]
        return result

    def _advance(self, key, event):
        for a in event['admitted']:
            self.lib.admit(a['key'], a['body'])
        if 'withdrawn' in event:
            self.lib.withdraw(event['withdrawn'])
        self.head = key
        self.history.append(event)

    def fork(self, path, *, cut=None):
        if cut:
            require(0 < cut[0] <= len(self.history) and any(
                a['key'] == cut[1] for a in self.history[cut[0]-1]['admitted']), 'unknown withdrawal')
        other = self.start(path, dict(self.config, cut=cut))
        for _ in self.history:
            other.step()
        return other

    def status(self):
        return dict(generations=len(self.history), operations=len(self.lib.dispatch),
                    depth=max(self.lib.depths.values()), head=self.head,
                    work=sum(e['cost']['total'] for e in self.history))

    def export(self):
        return dict(type=KIND, policy=digest(POLICY), operations=self.lib.export())


def load(doc):
    require(set(doc) == {'type', 'policy', 'operations'} and doc['type'] == KIND and
            doc['policy'] == digest(POLICY), 'incompatible archive')
    return Rulebook.load(doc['operations'])
