import unittest
from integration.recursive_evidence import chart, replay, leaves, source, join

class RecursiveEvidence(unittest.TestCase):
    def test_both_branchings(self):
        a,b,c=bytes([0,25]),bytes([15,25]),bytes([20,25])
        lex={a,b,c}
        trees,status,_=chart(a+b+c,lex,lex,'internal')
        self.assertEqual(status,'exhausted')
        self.assertEqual(len(trees),2)
        self.assertEqual(len(trees[0][0]),1)
        self.assertTrue(any(len(t[0])==3 for t in trees))
        for t in trees:
            self.assertEqual(replay(t,lex,lex,'internal'),a+b+c)
            self.assertEqual(leaves(t),[a.hex(),b.hex(),c.hex()])
    def test_lexical_roles(self):
        a,b=bytes([0,25]),bytes([15,25])
        trees,_,_=chart(a+b,set(),{a,b},'internal')
        self.assertEqual(trees,[])
        trees,_,_=chart(a+b,set(),{a,b},'external')
        self.assertTrue(trees)
    def test_single_vowel_not_a_leaf(self):
        a,b=bytes([25]),bytes([15,25])
        self.assertFalse(chart(a+b,{a,b},{a,b},'internal')[0])
    def test_over_cap_and_budget(self):
        a=bytes([0,25]);lex={a}
        trees,status,_=chart(a*6,lex,lex,'internal')
        self.assertEqual(len(trees),8)
        self.assertEqual(status,'limited')
        trees,status,_=chart(a*6,lex,lex,'internal',budget=1)
        self.assertEqual(status,'limited')
        self.assertFalse(trees)
    def test_no_unlicensed_accent_or_origin(self):
        with self.assertRaises(ValueError):
            join(bytes([25]),bytes([27]),(),'external')
        with self.assertRaises(ValueError):
            source(b'not the pinned file')
    def test_fused_vowel(self):
        a,b=bytes([0,25]),bytes([27,15,25])
        target=bytes([0,35,15,25])
        trees,_,_=chart(target,{a},{b},'internal')
        self.assertTrue(any(t[2]==('6.1.87',) for t in trees))
        for t in trees:self.assertEqual(replay(t,{a},{b},'internal'),target)

if __name__=='__main__':unittest.main()
