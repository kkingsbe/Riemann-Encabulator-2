"""Regenerate the first training-defined intervention, including journal recovery."""
import argparse
from pathlib import Path
from tempfile import TemporaryDirectory

from ..library import digest, require
from .engine import LanguageEngine, deploy
from .environment import OUT, ROUNDS, assessment
from .study import changed, entries, read, write


def selected(out):
    for i, rec in enumerate(entries(out/'fit.jsonl.gz')):
        events = rec['arms']['D']['events']
        for e in events:
            if changed(e):
                key = next(t[0] for t in e['before'] if type(t) is list)
                first = next(row['generation'] for row in events
                             if any(a['key'] == key for a in row['admissions']))
                return i, rec, e['generation'], [first, key]
    raise ValueError('no intervention opportunity')


def run(out, directory):
    index, rec, g, cut = selected(out)
    journal = directory/'journal'
    obj = LanguageEngine.start(journal, rec['root'])
    list(obj.run(ROUNDS//2))
    obj = LanguageEngine(journal)
    list(obj.run(ROUNDS-len(obj.history)))
    obj = LanguageEngine(journal)
    removed = obj.fork(directory/'removed', cut=cut)
    restored = removed.fork(directory/'restored')
    frozen = obj.fork(directory/'fixed', arm='C')
    require(obj.history == rec['arms']['D']['events'] and frozen.history == rec['arms']['C']['events']
            and restored.head == obj.head and restored.export() == obj.export(), 'failed control')
    tasks = assessment(rec['root'], read(out/'held.json')['seed'])

    def describe(engine):
        result = deploy(engine.export(), tasks)
        event = engine.history[g-1]
        return dict(**engine.status(), solver=result['code'], selector=event['before'],
                    admissions=[a['key'] for a in event['admissions'] if not a['withdrawn']],
                    solved=len({tuple(tasks[i][:2]) for i, _ in result['result']['hits']}),
                    redeveloped=cut[1] in engine.search.lib.records)

    result = dict(index=index, selection_generation=g, cut=cut, full=describe(obj),
                  removed=describe(removed), restored=describe(restored), frozen=describe(frozen))
    for name, data in [('package', obj.export()), ('tasks', tasks), ('solution', deploy(obj.export(), tasks)),
                       ('intervention', result)]:
        write(directory/(name+'.json'), data)
    return result


def files(folder):
    return {p.relative_to(folder): p.read_bytes() for p in folder.rglob('*.json')}


def main(out, save):
    archive = out/'example'
    if save:
        archive.mkdir()
        result = run(out, archive)
    else:
        with TemporaryDirectory() as temp:
            result = run(out, Path(temp))
            require(files(Path(temp)) == files(archive), 'intervention drift')
    print('Intervention', digest(result), result['index'], result['cut'],
          [result[k]['solved'] for k in ['full', 'removed', 'restored', 'frozen']])


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--save', action='store_true')
    parser.add_argument('--out', type=Path, default=OUT)
    args = parser.parse_args()
    main(args.out, args.save)
