"""Synthetic structural regression cases, not attested Sanskrit compounds."""
import unittest
from integration.attested_analysis import group_trees,leaf_eligible,member_key
def leaf(t,l):return {'native':bytes(t).hex(),'lemmas':[l],'leaf':True}
def join(l,r):return {'native':l['native']+r['native'],'left':l,'right':r,'rules':[],'leaf':False}
A=leaf([0,25,19],'A');B=leaf([15,25,24],'B');C=leaf([20,25,19],'C')
class ThreeMemberRegression(unittest.TestCase):
    def test_left_branching(self):
        t=join(join(A,B),C);groups,over=group_trees([t])
        self.assertFalse(over);self.assertEqual(len(groups),1);self.assertEqual(groups[0]['trees'],[t])
        self.assertEqual(member_key(t),member_key(join(A,join(B,C))))
    def test_right_branching(self):
        t=join(A,join(B,C));groups,over=group_trees([t])
        self.assertFalse(over);self.assertEqual(groups[0]['members'],[[v['native'],v['lemmas']] for v in (A,B,C)])
    def test_dual_branch_dedup(self):
        l,r=join(join(A,B),C),join(A,join(B,C))
        groups,over=group_trees([l,r,l]);self.assertFalse(over);self.assertEqual(len(groups),1)
        self.assertEqual(groups[0]['trees'],[l,r])
    def test_single_vowel_rejection(self):
        self.assertFalse(leaf_eligible(bytes([25])))
        self.assertTrue(leaf_eligible(bytes([0,25,19])))
    def test_nine_distinct_ambiguities(self):
        # All share surface; lemma alternatives are distinct hypotheses.
        ts=[join(join(leaf([0,25,19],f'A{i}'),B),C) for i in range(9)]
        groups,over=group_trees(ts);self.assertTrue(over);self.assertEqual(len(groups),8)
        self.assertEqual(groups,group_trees(list(reversed(ts)))[0])
        self.assertFalse(group_trees(ts[:8])[1])
