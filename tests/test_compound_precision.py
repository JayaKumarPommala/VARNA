"""Negative tests for exact structural replay; no new grammatical claim."""
import unittest
from integration.compound_precision import junction, replay, witness
from integration.attested_analysis import group_trees

def leaf(ids,lemma,w=None):
    t={'native':bytes(ids).hex(),'lemmas':[lemma],'leaf':True}
    if w is not None:t['corpus_witness']=w
    return t

def node(l,r,ids,rules):
    return {'native':bytes(ids).hex(),'left':l,'right':r,'rules':rules,'leaf':False}

class CompoundPrecision(unittest.TestCase):
    def test_five_literal_junctions(self):
        for l,r,rule,out in [(25,26,'6.1.101',[26]),(25,27,'6.1.87',[35]),
                            (26,37,'6.1.88',[38]),(27,25,'6.1.77',[39,25]),
                            (35,25,'6.1.78',[25,39,25])]:
            self.assertEqual(junction(bytes([0,25,l]),bytes([r,19,25]),[rule]),
                             bytes([0,25,*out,19,25]))
    def test_reject_invalid_trace_preconditions(self):
        for l,r,trace in [(25,27,[]),(25,27,['6.1.87','6.1.101']),
                          (27,29,['6.1.101']),(0,25,['6.1.77']),(27,28,['6.1.77']),
                          (25,27,['8.2.39']),(25,27,['6.1.88'])]:
            with self.subTest(trace=trace),self.assertRaises(ValueError):
                junction(bytes([l]),bytes([r]),trace)
    def test_tree_mutations_rejected_before_grouping(self):
        l=leaf([0,25,25],'synthetic-left');r=leaf([27,19,25],'synthetic-right')
        t=node(l,r,[0,25,35,19,25],['6.1.87'])
        self.assertEqual(len(group_trees([t])[0]),1)
        for bad in [{**t,'native':'0019191319'},{**t,'rules':['6.1.87','6.1.101']},
                    {**t,'left':{**l,'native':'00'}},{**t,'left':{**l,'lemmas':[]}}]:
            with self.subTest(bad=bad),self.assertRaises(ValueError):group_trees([bad])
    def test_witness_locator_validation(self):
        witness([0,'sent-1','1'],[['source','digest']])
        for bad in [[-1,'sent-1','1'],[True,'sent-1','1'],[1,'sent-1','1'],
                    [0,'','1'],[0,'sent-1','0'],[0,'sent-1','1-2']]:
            with self.subTest(bad=bad),self.assertRaises(ValueError):
                witness(bad,[['source','digest']])

class TaddhitaPrecision(unittest.TestCase):
    def test_two_source_receipts_and_archived_loci(self):
        import json
        from pathlib import Path
        from integration.taddhita_precision import audit
        p=Path(__file__).resolve().parents[1]/'docs/taddhita-precision-results.json'
        report=json.loads(p.read_bytes())
        local=audit()
        self.assertEqual(len(report['forms']),2)
        # Verify all receipt fields against the current published candidate and
        # immutable corpus; raw external bytes require the optional source replay.
        for a,b in zip(report['forms'],local['forms']):
            self.assertTrue(a['source_file_verified'])
            self.assertIn('source_features',a)
            self.assertEqual({k:v for k,v in a.items() if k not in ('source_file_verified','source_features')},
                             {k:v for k,v in b.items() if k!='source_file_verified'})

if __name__=='__main__':unittest.main()
