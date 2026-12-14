"""Tests for agenda generation, independent proofs, interventions and persistence."""
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase, main

from .calculus import restore, verify
from .field import Field, practice
from .review import Examiner, certify, examination
from .engine import ARMS, CONTROLS, FIXED, LIMITS, Investigator, Journal
from .research import propose
from .score import behavior, summarize
from .study import OUT, entries, read, design, digest, signature
from .run import describe


def scalar(mask, n, rules):
    def has(i, j):
        return mask >> ((i % n)*n+j % n) & 1
    return sum(1 << (x*n+y) for x in range(n) for y in range(n)
               if has(x, y) or any(all(has(x+i, y+j) for i, j in r) for r in rules))


class TestAgenda(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = practice('exercise')
        cls.primary = Investigator(cls.data, root='exercise')
        cls.primary.run()

    def test_two_representations_against_scalar(self):
        for n in (3, 7, 11):
            data = examination('wrapping', n, 3)
            rules = [[[-12, -4], [7, 2]], [[-1, 2], [0, -1], [1, 3]]]
            book = restore(rules, [])
            field = Field(data)
            oracle = Examiner(rules, data)
            packed, rows = field.initial, oracle.start
            values = data['seeds']
            for _ in range(5):
                values = [scalar(v, n, rules) for v in values]
                packed = field.step(packed, book)
                rows = oracle.apply(rows, book)
                self.assertEqual(packed, sum(v << (j*n*n) for j, v in enumerate(values)))
                for j, v in enumerate(values):
                    self.assertEqual(v, sum(1 << (x*n+y) for x in range(n) for y in range(n)
                                            if rows[x] >> (3*y+j) & 1))

    def test_one_parallel_layer_cannot_chain(self):
        a = [[[-2, 0], [-1, 0]]]
        start = (1 << 9) | 1
        x = Examiner(a, dict(size=9, seeds=[start]))
        self.assertEqual(sum(v.bit_count() for v in x.first), 3)
        self.assertEqual(sum(v.bit_count() for v in x.second), 4)
        self.assertEqual(sum(v.bit_count() for v in x.closed), 9)
        self.assertEqual(x.grade([])['new'], 0)

    def test_reentry_as_goal_and_instruction(self):
        a = [[[-2, 0], [-1, 0]]]
        p = [{'if':[[-3, 0], [-2, 0]], 'proof':[[0, -1, 0], [0, 0, 0]]},
             {'if':[[-5, 0], [-4, 0]], 'proof':[[0, -3, 0], [1, -2, 0], [1, 0, 0]]}]
        self.assertEqual(len(restore(a, p)), 3)
        self.assertEqual(certify(a, p)[1], [1, 2])
        with self.assertRaises(ValueError):
            certify(a, p[1:])

    def test_no_eval_or_unchecked_proof_steps(self):
        axioms = self.data['axioms']
        for edit in ('hypothesis', 'future', 'bool', 'code', 'invalid conclusion', 'duplicate'):
            p = deepcopy(self.primary.papers[:1])
            if edit == 'hypothesis':
                p[0]['if'][0][0] += 900
            elif edit == 'future':
                p[0]['proof'][0][0] = 5
            elif edit == 'bool':
                p[0]['proof'][0][0] = True
            elif edit == 'code':
                p[0]['pass'] = True
            elif edit == 'invalid conclusion':
                p[0]['proof'][-1][-1] = 6
            else:
                p += p
            for checker in (certify, restore):
                with self.subTest(edit=edit, checker=checker.__name__), self.assertRaises(ValueError):
                    checker(axioms, p)

    def test_absent_evidence_stops(self):
        data = deepcopy(self.data)
        data['boards']['seeds'] = [1]
        project = Investigator(data)
        event, = project.run()
        self.assertTrue(event['done'])
        self.assertFalse(event['paper'])
        self.assertEqual(event['tests'], [])
        with self.assertRaises(ValueError):
            project.step()

    def test_mathematical_candidates_from_observations(self):
        book = restore(self.data['axioms'], [])
        history, requests, plans, counts = propose(self.primary.field, book)
        self.assertGreater(history[3].bit_count(), history[2].bit_count())
        self.assertGreater(len(requests), 1)
        self.assertGreaterEqual(counts['plans'], len(plans))
        for plan in plans:
            verify(book, plan['rule'], plan['proof'])
            self.assertGreater(sum(plan['signal']), 0)
            self.assertEqual(requests[plan['q']]['goal'][0], plan['proof'][-1][0])

    def test_each_refreshed_cycle(self):
        log = self.primary.history
        diagnostics = behavior(log)
        self.assertGreater(diagnostics['pivots'], 0)
        self.assertGreater(diagnostics['rejected'], 0)
        self.assertTrue(diagnostics['varied'])
        for a, b in zip(log, log[1:]):
            hit = a['receipt']['reach'][2]
            self.assertEqual(hit+describe(a)['measured'], b['receipt']['reach'][2])
            self.assertTrue(all(q['reasons'] for q in a['questions']))

    def test_fixed_orders_and_probes(self):
        for name in ARMS:
            agent = Investigator(self.data, name, 'exercise')
            log = agent.run()
            self.assertLessEqual(len(log), 10)
            self.assertLessEqual(sum(len(e['tests']) for e in log), LIMITS['probes'])
            certify(self.data['axioms'], agent.papers)
            if name in FIXED:
                self.assertEqual([e['chosen'] for e in log], log[0]['schedule'])
            if name == 'focus':
                for e in log:
                    if e['paper']:
                        self.assertEqual(e['paper']['proof'][-1][0], log[0]['schedule'][e['cycle']-1])
            if name in ('half', 'stale'):
                k = 5 if name == 'half' else 0
                self.assertEqual(self.primary.papers[:k+1], agent.papers[:k+1])
                self.assertEqual(len(set(e['receipt']['hash'] for e in log[k:])), 1)

    def test_reproducible_lottery(self):
        def sample(key):
            return Investigator(self.data, 'tournament', key).run()
        self.assertEqual(sample('x'), sample('x'))
        self.assertNotEqual(sample('x'), sample('y'))

    def test_cap_cannot_be_exceeded(self):
        for name, limit in LIMITS.items():
            with self.assertRaises(ValueError):
                Investigator(self.data).charge({name:limit+1})
        with self.assertRaises(ValueError):
            Investigator(self.data, 'declare-success')

    def test_restart_and_tamper(self):
        with TemporaryDirectory() as d:
            base = Path(d)/'log'
            x = Journal.start(base, self.data, root='exercise')
            x.advance(3)
            y = Journal(base)
            self.assertEqual(y.advance(7), self.primary.export())
            self.assertEqual(Journal(base).agent.history, self.primary.history)
            file = base/'00000004.json'
            file.write_bytes(file.read_bytes()+b' ')
            with self.assertRaises(ValueError):
                Journal(base)

    def test_symmetric_duplicates(self):
        a = self.data['axioms']
        b = [[[-y, x] for x, y in reversed(r)] for r in a[::-1]]
        self.assertEqual(signature(a), signature(b))

    def test_preserved_comparisons(self):
        self.assertEqual(read(OUT/'lock.json'), design())
        s = OUT/'assessment'
        self.assertEqual(read(s/'seal.json')['outputs'], digest(read(s/'publications.json')))
        rows = list(entries(s/'exam.jsonl.gz'))
        self.assertEqual(len(rows), 192)
        computed = summarize(rows, 'assessment')
        self.assertTrue(computed['passed'])
        for f in ('pairs', 'mixed'):
            self.assertEqual(computed[f], read(s/'summary.json')[f])
            self.assertEqual(computed[f]['metrics']['leader'], 'focus')
            self.assertEqual(computed[f]['mechanism']['sustained'], 96)
        for row in rows:
            row['arms'][CONTROLS[0]]['new'] = row['arms']['auto']['new']
        self.assertFalse(summarize(rows, 'development')['passed'])


if __name__ == '__main__':
    main()
