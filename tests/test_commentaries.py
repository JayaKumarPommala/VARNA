import unittest
from pathlib import Path
from integration.varna_locus import LocusIndex, load

class CommentaryRegisterTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.index=LocusIndex()
        cls.reg=load(cls.index.root/'commentaries.json')
    def test_all_works_and_index_locators(self):
        self.assertEqual(set(self.reg['works']),set(self.index.works))
        self.assertEqual(len(self.reg['volumes']),8)
        self.assertEqual(sum(len(r['locations']) for r in self.reg['works'].values()),111)
        for slug,w in self.index.works.items():
            r=self.index.commentary_references(slug)
            self.assertEqual(r['scope'],'work')
            self.assertEqual(r['entry']['number'],w['i']+1)
            self.assertIn(r['entry']['master_scan_page'],range(526,531))
            self.assertTrue(all(p['printed_page']>0 for p in r['entry']['locations']))
            self.assertEqual(r['locus_specific'],[])
            self.assertTrue(r['source']['pdf'].startswith('https://'))
    def test_split_parts_and_printed_pages(self):
        expected={'nrisimha-tapani':[174,223],'rama-tapani':[305,326],'gopala-tapani':[41,58]}
        actual={s:[x['printed_page'] for x in r['locations']] for s,r in self.reg['works'].items() if len(r['locations'])>1}
        self.assertEqual(actual,expected)
        for s in expected:
            self.assertEqual([x['part'] for x in self.reg['works'][s]['locations']],['Pūrva','Uttara'])
        for s,p in [('isha',1),('brihadaranyaka',226),('hamsa',559),('muktika',345)]:
            self.assertEqual(self.reg['works'][s]['locations'][0]['printed_page'],p)
    def test_scope_is_not_locus_alignment(self):
        r=self.index.commentary_references('isha',1)
        self.assertEqual(r['scope'],'work')
        self.assertEqual(r['locus_specific'],[])
        self.assertIn('No passage-by-passage alignment',r['source']['verification'])
        with self.assertRaises(KeyError): self.index.commentary_references('isha',0)
        with self.assertRaises(KeyError): self.index.commentary_references('unknown')
        # At least one prior evidence link remains reachable at its exact locus.
        found=False
        for slug in self.index.works:
            for rec in self.index.work(slug)['records']:
                if rec['evidence'] and self.index.commentary_references(slug,rec['n'])['locus_specific']:
                    found=True; break
            if found: break
        self.assertTrue(found)
    def test_document_and_reader_links(self):
        root=self.index.root.parent
        md=(root/'docs/VARNA_v0.2_Upanishad_Commentary_Register.md').read_text()
        html=(root/'index.html').read_text()
        for slug in self.index.works:
            self.assertIn(f'../reader/index.html#{slug}/1',md)
            self.assertIn(f'href="reader/index.html#{slug}/1"',html)
        self.assertIn('id="commentaries"',html)

if __name__=='__main__': unittest.main()
