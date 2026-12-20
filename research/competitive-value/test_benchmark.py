import random
import unittest
from benchmark import grouped, direct, parse, pairs, sql, streaming_witness

class Tests(unittest.TestCase):
    def test_properties(self):
        rng=random.Random(2026)
        for n in range(1,101):
            rows=[((str(rng.randrange(6)),), str(rng.randrange(4))) for _ in range(n)]
            expected=pairs(rows)
            for _ in range(2):
                got,w=grouped(rows)
                self.assertEqual((got,direct(rows),sql(rows)), (expected,)*3)
                self.assertEqual(streaming_witness(rows),(got,w))
                self.assertEqual(w is None, expected==0)
                if w:
                    a,b=map(rows.__getitem__,w)
                    self.assertEqual(a[0],b[0]); self.assertNotEqual(a[1],b[1])
                rng.shuffle(rows)
    def test_invalid(self):
        for s in ('','a,b,c,d,e,f,\n','a,b,c'):
            with self.assertRaises(ValueError):
                parse(s,-1)
    def test_unique_and_concentrated(self):
        self.assertEqual(grouped([((i,), i%2) for i in range(100)]),(0,None))
        self.assertEqual(grouped([((), i%2) for i in range(100)]),(2500,(0,1)))

if __name__=='__main__':
    unittest.main()
