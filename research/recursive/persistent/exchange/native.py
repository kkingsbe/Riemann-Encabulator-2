"""One checked proof and receipt per question and method, plus independent billing."""
from contextlib import contextmanager
import os
from pathlib import Path
from shutil import which
import subprocess as sp
from tempfile import TemporaryDirectory
from time import perf_counter, process_time

from .domains import original, translate
from ..library import require, digest

HERE = Path(__file__).resolve().parent
DIM = 21


def build(directory):
    paths = {}
    for name in ('split', 'review'):
        src = HERE/(name+'.cpp')
        dest = Path(directory)/(name+('.exe' if os.name == 'nt' else ''))
        if os.name == 'nt' and which('cl'):
            cmd = ['cl', '/nologo', '/std:c++17', '/O2', '/EHsc', '/Fe:'+str(dest), str(src)]
        else:
            cmd = [os.getenv('CXX', 'g++'), '-std=c++17', '-O3', str(src), '-o', str(dest)]
        sp.run(cmd, cwd=directory, check=True)
        paths[name] = dest
    return paths


def line(values):
    return ' '.join(map(str, values))+'\n'


def vector(program):
    require(len(program) == DIM and all(type(w) is int and abs(w) <= 10**6 for w in program),
            'bad program')
    return line(program)


class Lab:
    def __init__(self, binaries):
        self.binaries = binaries
        self.receipts = {}

    @contextmanager
    def measure(self, name):
        self.times = dict(split=0., review=0.)
        start, cpu = perf_counter(), process_time()
        yield
        self.receipts[name] = dict(wall=perf_counter()-start, python_cpu=process_time()-cpu,
                                   native_cpu=self.times.copy())

    def call(self, name, data):
        proc = sp.run([self.binaries[name]], input=data, text=True, capture_output=True)
        require(proc.returncode == 0, name+' rejected batch')
        self.times[name] += float(proc.stderr)
        return proc.stdout

    def prove(self, questions, programs):
        names = list(programs)
        data = (line([len(names), len(questions)]) +
                ''.join(vector(programs[k]) for k in names) +
                ''.join(line(translate(q['question'])) for q in questions))
        rows = self.call('split', data).splitlines()
        require(len(rows) == len(questions)*len(names), 'missing proof')
        stream = iter(rows)
        out = []
        for q in questions:
            proofs = {}
            for k in names:
                cost, count, proof = next(stream).split()
                proofs[k] = dict(cost=int(cost), count=int(count), proof=proof)
            out.append(dict(id=q['id'], claims=proofs))
        self.verify(questions, out, names)
        return out

    def verify(self, questions, records, names):
        require(names and len(set(names)) == len(names) and len(records) == len(questions),
                'coverage')
        data = [line([len(names), len(records)])]
        for q, row in zip(questions, records):
            require(q['id'] == row['id'] == digest(q['question']) and
                    set(row['claims']) == set(names), 'mismatched record')
            data.append(line(original(q['question'])))
            answers = set()
            for k in names:
                a = row['claims'][k]
                require(type(a['cost']) is int and type(a['count']) is int and
                        isinstance(a['proof'], str) and a['proof'].isascii() and
                        not any(c.isspace() for c in a['proof']), 'invalid certificate')
                answers.add(a['count'])
                data.append(line([a['cost'], a['count'], a['proof']]))
            require(len(answers) == 1 and (not q['planted'] or 0 not in answers), 'disagreement')
        require(int(self.call('review', ''.join(data))) == len(names)*len(records), 'bad coverage')


@contextmanager
def laboratory():
    with TemporaryDirectory() as temp:
        yield Lab(build(temp))
