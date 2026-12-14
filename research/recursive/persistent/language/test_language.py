"""Regression, rejection and intervention checks for the language experiment."""
from copy import deepcopy
from pathlib import Path
from random import Random
from tempfile import TemporaryDirectory
import unittest

from ...codes.truth import REPS
from ...discovery.independent import solve
from ..library import digest, encode
from .algebra import LIMIT, Vocabulary, rotate
from .checker import check_occurrences, inline
from .engine import LanguageEngine, deploy, load
from .environment import ARMS, CAP, OUT, ROUNDS, assessment, families, training
from .opportunity import crossfit
from .search import BASE, Search
from .study import compare, design, read, stream
from .vm import evaluate, scalar


def add(lib, tokens):
    body, binding = lib.definition(tokens)
    key = digest(body)
    lib.admit(key, body)
    return [key, binding]


class GrammarTests(unittest.TestCase):
    def test_nested_registration(self):
        lib = Vocabulary()
        pair = add(lib, [19, 0])
        child = add(lib, [pair, 12])
        self.assertEqual(lib.depths[child[0]], 2)
        for i in range(4):
            tokens = [[child[0], i], pair]
            code = lib.expand(tokens)
            self.assertEqual(inline(tokens, lib.records), code)
            self.assertEqual(lib.parse(code), tokens)
        self.assertEqual(Vocabulary.load(lib.export()).expand([child]), [19, 0, 12])

    def test_operand_renaming(self):
        for x in range(256):
            self.assertEqual(rotate(rotate(x, 1), 3), x)
        lib = Vocabulary()
        add(lib, [19, 0])
        with self.assertRaises(ValueError):
            add(lib, [11, 0])

    def test_bad_arguments(self):
        lib = Vocabulary()
        pair = add(lib, [0, 3])
        for seq in ([], [True], [256], [-1], [[pair[0], 4]], [['unknown', 0]],
                    [[pair[0], True]], [pair]*(LIMIT//2+1)):
            with self.assertRaises(ValueError):
                lib.expand(seq)

    def test_invalid_proof_even_after_rehash(self):
        lib = Vocabulary()
        body, _ = lib.definition([0, 3])
        body['expansion'][1] = 0
        with self.assertRaises(ValueError):
            lib.admit(digest(body), body)

    def test_no_forward_or_self_reference(self):
        lib = Vocabulary()
        add(lib, [add(lib, [2, 0]), 13])
        doc = lib.export()
        doc['definitions'].reverse()
        with self.assertRaises(ValueError):
            Vocabulary.load(doc)

    def test_duplicate_support(self):
        body, _ = Vocabulary().definition([0, 2])
        b = dict(body=body, occurrences=[[0, 0, 0], [1, 0, 0]])
        success = dict(hits=[[0, 4]])
        for examples, scores in [([[0, 2], [0, 2]], [success]*2),
                                 ([[0, 2], [0, 3]], [success]*2),
                                 ([[0, 2], [0, 2, 8]], [success, dict(hits=[])])]:
            with self.assertRaises(ValueError):
                check_occurrences(b, examples, scores, {})


class SolverTests(unittest.TestCase):
    def test_original_program(self):
        rng = Random(3501)
        for row in training('replay', 2):
            code = list(rng.randbytes(8))
            loss, f, _ = solve(int.from_bytes(bytes(code), 'little'), [4]+row)
            self.assertEqual(scalar(code, row), (loss, f*2))
            self.assertEqual(evaluate([code], [row])[0]['loss'], loss)

    def test_extended_vm(self):
        rng = Random(8023)
        rows = training('native', 1)
        programs = [list(rng.randbytes(n)) for n in (1, 4, 9, 13, 16)]
        for p, result in zip(programs, evaluate(programs, rows)):
            traced = [scalar(p, row) for row in rows]
            self.assertEqual(result['loss'], sum(x for x, _ in traced))
            self.assertEqual(result['hits'], [[i, f] for i, (x, f) in enumerate(traced) if not x])

    def test_bad_inputs_do_not_reach_native_code(self):
        for p, t in [([0]*17, [18, 76, 10, 96]), ([1], [18, 18, 10, 96]),
                     ([1], [18, 76, -1, 96]), ([1], [18, 76, 10, 3])]:
            with self.assertRaises(ValueError):
                evaluate([p], [t])

    def test_disjoint_groups(self):
        for i in range(8):
            practice, held = families(str(i))
            self.assertFalse(set(practice) & set(held))
            self.assertEqual(set(held), {REPS[r] for r, *_ in assessment(str(i), 'new')})
            self.assertTrue({REPS[r] for r, *_ in training(str(i), 1)} <= set(practice))

    def test_identical_start_and_limits(self):
        seen = []
        for a in ARMS:
            obj = Search('frozen', a)
            seen.append(evaluate(obj.pool, training('frozen', 1)))
            for _ in range(ROUNDS):
                e = obj.step()
                self.assertLessEqual(e['work'], CAP)
                self.assertEqual(len(e['programs']), 20)
                if a == 'A':
                    self.assertTrue(all(len(p) == 8 for p in e['programs']))
                if a in 'AB':
                    self.assertFalse(e['admissions'])
                if a != 'D':
                    self.assertEqual(e['after'], BASE)
        self.assertTrue(all(v == seen[0] for v in seen))


class ReplayTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name)
        self.case = OUT/'example'
        self.evidence = read(self.case/'intervention.json')

    def test_restore_and_freeze(self):
        original = LanguageEngine(self.case/'journal')
        other = original.fork(self.base/'withdrawal', cut=self.evidence['cut'])
        restored = other.fork(self.base/'copy')
        frozen = original.fork(self.base/'fixed', arm='C')
        self.assertEqual(restored.head, original.head)
        self.assertEqual(frozen.head, self.evidence['frozen']['head'])
        self.assertNotEqual(original.export(), other.export())
        self.assertEqual(original.history[0]['programs'], frozen.history[0]['programs'])
        g = self.evidence['selection_generation']-1
        self.assertNotEqual(original.history[g]['admissions'], other.history[g]['admissions'])

    def test_restart_and_stale_writer(self):
        path = self.base/'run'
        a = LanguageEngine.start(path, 'continue')
        b = LanguageEngine(path)
        a.step()
        with self.assertRaises(OSError):
            b.step()
        self.assertEqual(b.head, a.head)
        b.step()
        self.assertEqual(LanguageEngine(path).head, b.head)
        with self.assertRaises(ValueError):
            b.fork(self.base/'unknown', cut=[1, 'missing'])

    def test_rehashed_tamper(self):
        path = self.base/'forged'
        job = LanguageEngine.start(path, 'tamper')
        job.step()
        event = path/'00000001.json'
        data = read(event)
        data['body']['data']['work'] -= 1
        data['hash'] = digest(data['body'])
        event.write_bytes(encode(data))
        with self.assertRaises(ValueError):
            LanguageEngine(path)

    def test_exported_solver(self):
        package = read(self.case/'package.json')
        tasks = read(self.case/'tasks.json')
        self.assertEqual(deploy(package, tasks), read(self.case/'solution.json'))
        for field in ('solver', 'selector'):
            broken = deepcopy(package)
            broken[field] = [['untrusted', 0]]
            with self.assertRaises(ValueError):
                load(broken)

    def test_sealed_sources(self):
        contract = read(OUT/'lock.json')
        self.assertEqual(digest(contract), read(OUT/'seed.json')['lock'])
        self.assertEqual(design()['sources'], contract['sources'])

    def test_no_trailing_record(self):
        path = self.base/'a.gz'
        stream(path, [1, 2], False)
        with self.assertRaises(ValueError):
            stream(path, [1], True)

    def test_crossfit_excludes_whole_run(self):
        example = dict(count=3, masks=[3]*4, scores=[[1, 0], [1, 0], [7, 0]])
        scores = crossfit([[example]*3])
        self.assertEqual(scores['held_run'], scores['fixed'])
        self.assertGreater(scores['fit_all'], scores['held_run'])

    def test_decision_rule(self):
        self.assertTrue(compare([2]*10, [1]*10, 1)['passed'])
        self.assertFalse(compare([2]*10, [1]*10, -1)['passed'])
        self.assertFalse(compare([1.01]*10, [1]*10, 0)['passed'])
        self.assertFalse(compare([1]*10, [1]*10, 0)['passed'])
