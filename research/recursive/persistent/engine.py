"""Append-only generations with deterministic restart, intervention and replay."""
from hashlib import sha256
import json
import os
from pathlib import Path
import tempfile

from .library import Library, digest, encode, require
from .search import generation


def sources():
    root = Path(__file__).parent
    return {p.name: sha256(p.read_bytes()).hexdigest() for p in sorted(root.glob('*.py'))
            if not p.name.startswith('test_')}


def commit(folder, index, previous, data):
    """Expose only a complete, flushed record. A stale writer cannot replace a generation."""
    body = dict(index=index, previous=previous, data=data)
    key = digest(body)
    target = folder / f'{index:08d}.json'
    f = tempfile.NamedTemporaryFile(dir=folder, delete=False)
    temp = Path(f.name)
    try:
        with f:
            f.write(encode(dict(body=body, hash=key)))
            f.flush()
            os.fsync(f.fileno())
        if os.name == 'nt':
            os.rename(temp, target)  # Windows refuses an existing destination.
        else:
            os.link(temp, target)    # POSIX rename would replace a newer generation.
    finally:
        temp.unlink(missing_ok=True)
    return key


def records(path):
    files = sorted(path.glob('*.json'))
    require(files, 'missing run')
    previous = None
    for i, file in enumerate(files):
        require(file.name == f'{i:08d}.json', 'checkpoint gap')
        raw = file.read_bytes()
        rec = json.loads(raw)
        b = rec['body']
        require(raw == encode(rec) and b['index'] == i and b['previous'] == previous and
                rec['hash'] == digest(b), 'corrupt checkpoint')
        previous = rec['hash']
        yield previous, b['data']


def settings(seed, *, arm='recursive', proposals=256, nodes=63, examples=40, keep=4, cut=None):
    require(arm in ('recursive', 'flat', 'random') and type(seed) is str and seed, 'run identity')
    require(all(type(x) is int and x > 0 for x in (proposals, nodes, examples, keep)), 'budget')
    require(cut is None or (type(cut) is list and len(cut) == 2 and type(cut[0]) is int
                            and cut[0] > 0 and type(cut[1]) is str), 'bad intervention')
    return dict(seed=seed, arm=arm, proposals=proposals, nodes=nodes,
                examples=examples, keep=keep, cut=cut)


class Engine:
    """A domain supplies spec, version and observe(round_number, seed)."""

    @classmethod
    def start(cls, path, domain, config):
        path = Path(path)
        require(config == settings(**config), 'settings')
        Library(domain.spec)
        path.mkdir(parents=True, exist_ok=False)
        commit(path, 0, None, dict(format=1, engine=sources(), domain=domain.version,
                                   spec=domain.spec, config=config))
        return cls(path, domain)

    def __init__(self, path, domain, *, verify=False):
        self.path, self.domain = Path(path), domain
        log = records(self.path)
        self.head, header = next(log)
        self.config = settings(**header['config'])
        require(header == dict(format=1, engine=sources(), domain=domain.version,
                               spec=domain.spec, config=self.config), 'code or domain drift')
        self.lib = Library(domain.spec)
        self.history = []
        for key, entry in log:
            i = len(self.history)+1
            rows = entry['rows']
            if verify:
                require(domain.observe(i, self.config['seed']) == rows, 'witness replay failed')
            expected = self._plan(rows)
            require(entry['event'] == expected, 'admission replay failed')
            self._advance(key, expected)

    def _plan(self, rows):
        i = len(self.history)+1
        seed = digest([self.config['seed'], i, 'proposals'])
        event = generation(self.lib, rows, self.config, i, seed)
        cut = self.config['cut']
        if cut and i == cut[0]:
            require(any(a['key'] == cut[1] for a in event['admitted']), 'unknown withdrawal')
            event['withdrawn'] = cut[1]
            if event['best']['key'] == cut[1]:
                remaining = [event['incumbent']] + [
                    dict(key=a['key'], **a['score']) for a in event['admitted'] if a['key'] != cut[1]]
                event['best'] = min(remaining, key=lambda s: (s['work'], -s['solves'], s['key']))
        return event

    def _advance(self, key, event):
        for admission in event['admitted']:
            self.lib.admit(admission['key'], admission['body'])
        if 'withdrawn' in event:
            self.lib.withdraw(event['withdrawn'])
        self.head = key
        self.history.append(event)

    def step(self):
        """Generate new problems, verify, select, then commit exactly one generation."""
        i = len(self.history)+1
        rows = self.domain.observe(i, self.config['seed'])
        event = self._plan(rows)
        key = commit(self.path, i, self.head, dict(rows=rows, event=event))
        self._advance(key, event)
        return event

    def run(self, steps):
        require(type(steps) is int and steps > 0, 'positive step budget')
        for _ in range(steps):
            yield self.step()

    def fork(self, path, *, cut=None, arm=None):
        """Rerun every search with the same problem seeds. Allow later rediscovery."""
        config = dict(self.config, cut=cut, arm=arm or self.config['arm'])
        if cut:
            require(0 < cut[0] <= len(self.history) and
                    any(a['key'] == cut[1] for a in self.history[cut[0]-1]['admitted']),
                    'select a recorded admission')
        other = Engine.start(path, self.domain, config)
        for _ in self.history:
            other.step()
        return other

    def status(self):
        return dict(generations=len(self.history), methods=len(self.lib.records),
                    depth=max(self.lib.depths.values())-1, head=self.head,
                    work=sum(e['cost']['total'] for e in self.history))
