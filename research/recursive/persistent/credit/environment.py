"""Source-family separation for construction, credit, validation and reserve."""
from hashlib import sha256
from pathlib import Path
from random import Random

from ..language.environment import TRIES, bank, families, seed, sources as prior_sources
from ..library import require

HERE = Path(__file__).resolve().parent
OUT = HERE/'results'
ARMS = ('B', 'F', 'M', 'I', 'H', 'D', 'R')


def sources():
    files = {'../language/'+n: h for n, h in prior_sources().items()}
    for name in ('__init__.py', 'environment.py', 'search.py', 'engine.py'):
        files[name] = sha256((HERE/name).read_bytes()).hexdigest()
    return files


def split(root):
    practice, reserve = families(root)
    require(len(practice) == 24 and len(reserve) == 10, 'family bank changed')
    return dict(core=practice[:12], credit=practice[12:18],
                validation=practice[18:], reserve=reserve)


def panel(root, name, tape, repeats=1):
    require(name in ('core', 'credit', 'validation'), 'reserve inaccessible')
    rng = Random(seed(root, name, tape))
    tasks = []
    for family in split(root)[name]:
        pair = rng.choice(bank()[family])
        tasks.extend([*pair, rng.getrandbits(64), TRIES] for _ in range(repeats))
    return tasks
