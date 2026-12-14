"""Contract, proof corruption and causal test checks for Study 9."""
from copy import deepcopy
from functools import lru_cache
from itertools import product
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

from .calculus import Bill, pack, parse, operations, definitions
from .engine import Journal, run, checkpoints, apply
from .examiner import restore, check_tape
from .problems import FAMILIES, source, practice, crossing, exam
from .trial import train, export
from .solve import prove, check
from .score import useful
from .study import design, read, OUT, N
from ..library import digest


class Rules(TestCase):
    def setUp(self):
        self.book = pack([], [b'\0\1',b'\1\0',bytes([6,7])], Bill())

    def test_order(self):
        meanings = restore(self.book,Bill())
        self.assertEqual(meanings[8],(0,1,1,0))
        with self.assertRaises(ValueError):
            check_tape(bytes([1,0,0,1]),bytes([8]),meanings,Bill())
        with self.assertRaises(ValueError):
            check_tape(bytes([0,1,1]),bytes([6]),meanings,Bill())

    def test_invalid(self):
        for term in [[8,6],[6],[True,1],[6,6],[7,6],[-1,1]]:
            b = deepcopy(self.book)
            r = dict(word=b[2]['word'],term=term)
            b[2] = dict(**r,id=digest(r))
            with self.assertRaises(ValueError):
                restore(b,Bill())
        with self.assertRaises(ValueError):
            pack(self.book,[bytes([0,1])],Bill())

    def test_minimal_segmentation(self):
        meanings = restore(self.book,Bill())
        @lru_cache(None)
        def shortest(t):
            return 0 if not t else 1+min(shortest(t[len(w):]) for w in meanings
                                          if t[:len(w)]==w)
        for w in product(range(2),repeat=8):
            result = parse(bytes(w),self.book,Bill())
            self.assertEqual(len(result),shortest(w))
            check_tape(bytes(w),result,meanings,Bill())

    def test_both_algebras(self):
        for f in FAMILIES:
            q = crossing(source('fixture',f),f,'word')
            q['word'] = bytes([0,1,1,0]*10).hex()
            result = prove(q,self.book)
            self.assertEqual(result['answer'],prove(q,[])['answer'])
            self.assertEqual(result['products'],12)
            check(q,self.book,result)
            for key in ['products','total']:
                fake = deepcopy(result)
                fake[key] += 1
                with self.assertRaises(ValueError):
                    check(q,self.book,fake)
            result['answer'][0][0] += 1
            with self.assertRaises(ValueError):
                check(q,self.book,result)

    def test_capability_is_a_program(self):
        self.assertEqual(definitions(self.book)[-1],bytes([0,1,1,0]))
        self.assertEqual(operations(self.book,bytes([8,8])),4)


class Protocol(TestCase):
    def test_keys_and_size(self):
        self.assertEqual(design(),read(OUT/'lock.json'))
        self.assertEqual(len({read(OUT/f/'test-key.json')['key'] for f in FAMILIES}),2)
        for f in FAMILIES:
            self.assertEqual(read(OUT/f/'summary.json')['n'],N)

    def test_receipts_are_bound(self):
        p = practice(source('one','routes'),'one')
        e = run(p,'one',stop=1)[0]
        with self.assertRaises(ValueError):
            apply(e['candidates'],e)

    def test_restart(self):
        p = practice(source('journal','linear'),'journal')
        events = run(p,'journal')
        with TemporaryDirectory() as tmp:
            dest = Path(tmp)/'sample'
            j = Journal.start(dest,p,'journal')
            for i in range(6):
                if i in (1,2,4):
                    j = Journal(dest)
                self.assertEqual(j.step(),events[i])
            self.assertEqual(Journal(dest).book,list(checkpoints(events))[-1])
            with self.assertRaises(ValueError):
                j.step()
            path = dest/'00000002.json'
            path.write_bytes(path.read_bytes()+b' ')
            with self.assertRaises(ValueError):
                Journal(dest)

    def test_blinding_and_forks(self):
        doc,_ = train(('fork','linear'))
        data = export(doc)
        self.assertEqual(set(data),{'root','family','paths','interventions'})
        books = data['paths']['recursive']
        for i in (1,2):
            self.assertEqual(data['interventions']['remove'+str(i)][0],books[i-1])
            self.assertEqual(data['interventions']['mute'+str(i)][0],books[i])
            self.assertEqual(doc['forks'][str(i)]['restored'],digest(doc['branches']['recursive'][i:]))
        self.assertEqual(doc['branches']['memory'][0]['result'],doc['branches']['recursive'][0]['result'])
        self.assertTrue(all(e['view']==w for e,w in zip(doc['branches']['memory'],doc['words'])))

    def test_useful_requires_both(self):
        self.assertTrue(useful(204,400,3))
        self.assertFalse(useful(205,400,3))
        self.assertFalse(useful(200,205,3))
        self.assertTrue(useful(511,600,2))
        self.assertFalse(useful(512,600,2))

    def test_separate_examination(self):
        for f in FAMILIES:
            m = source('split',f)
            q = exam(m,f,'x',2)
            r = crossing(m,f,'y')
            self.assertNotEqual(q['family'],r['family'])
            self.assertNotEqual(q['word'],r['word'])
            self.assertNotIn(bytes.fromhex(q['word']),practice(m,'split'))
