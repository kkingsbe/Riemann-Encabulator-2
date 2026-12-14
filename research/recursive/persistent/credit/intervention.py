"""Withdraw one downstream admission, rerun its descendants and restore exactly."""
import argparse
from pathlib import Path
from tempfile import TemporaryDirectory

from ..language.engine import deploy
from ..language.environment import ROUNDS
from ..language.intervention import files
from ..language.study import entries, read, write
from ..library import digest, require
from .engine import CreditEngine
from .environment import OUT, panel
from .search import top


def selected(folder):
    for arm in ('R', 'D'):
        for i, record in enumerate(entries(folder/'fit.jsonl.gz')):
            for e in record['arms'][arm]['events'][:-1]:
                if e['admissions'] and (arm == 'D' or (e['before'] != [2] and
                        e['pick'] != top(e['values'], 0))):
                    return i, record, arm, [e['generation'], e['admissions'][0]['key']]
    raise ValueError('no deployment')


def describe(job, tasks, g, key):
    code = deploy(job.export(), tasks)
    return dict(**job.status(), solver=code['code'],
                solved=len({tuple(tasks[i][:2]) for i, _ in code['result']['hits']}),
                later_use=job.history[g]['used'], present=key in job.search.lib.records,
                next_champion=job.history[g]['pool'][0])


def run(folder, archive):
    i, record, arm, cut = selected(folder)
    journal = archive/'journal'
    full = CreditEngine.start(journal, record['root'], arm)
    list(full.run(4))
    full = CreditEngine(journal)
    list(full.run(ROUNDS-4))
    full = CreditEngine(journal)
    removed = full.fork(archive/'removed', cut=cut)
    restored = removed.fork(archive/'restored')
    direct = full.fork(archive/'direct', arm='D')
    require(files(restored.path) == files(full.path) and full.export() == restored.export(),
            'inexact recovery')
    require(full.history == record['arms'][arm]['events'] and
            direct.history == record['arms']['D']['events'], 'changed training trajectory')
    require(full.history[cut[0]]['used'] and not removed.history[cut[0]]['used'],
            'withdrawal missed deployment')
    tape = read(folder/'evaluation.json')['seed']
    tasks = panel(record['root'], 'validation', [tape, 'snapshot'], 2)
    result = dict(index=i, cut=cut, arm=arm)
    for name, job in (('full', full), ('removed', removed), ('restored', restored), ('direct', direct)):
        result[name] = describe(job, tasks, *cut)
    write(archive/'intervention.json', result)
    write(archive/'package.json', full.export())
    write(archive/'tasks.json', tasks)
    write(archive/'solution.json', deploy(full.export(), tasks))
    return result


def main(out, save):
    if not (out/'development').is_dir():
        require(read(out/'decision.json')['last_stage'] == 'opportunity', 'no development archive')
        print('Stopped at opportunity screen')
        return
    archive = out/'example'
    if save:
        archive.mkdir()
        result = run(out/'development', archive)
    else:
        with TemporaryDirectory() as tmp:
            result = run(out/'development', Path(tmp))
            require(files(Path(tmp)) == files(archive), 'intervention drift')
    print(digest(result), 'run', result['index'], result['cut'],
          [result[k]['solved'] for k in ['full', 'removed', 'restored', 'direct']])


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--save', action='store_true')
    parser.add_argument('--out', type=Path, default=OUT)
    args = parser.parse_args()
    main(args.out, args.save)
