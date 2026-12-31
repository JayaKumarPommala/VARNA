import base64, unittest
from collections import Counter
from integration.varna_locus import LocusIndex, digest
from integration.bridge import MASKS

class LocusTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.index=LocusIndex()
    def test_complete_snapshot(self):
        counts=Counter()
        for slug,w in self.index.works.items():
            work=self.index.work(slug)
            self.assertEqual(len(work['records']),w['count'])
            for n,r in enumerate(work['records'],1):
                self.assertEqual(r['n'],n)
                self.assertEqual(digest(r['sa'].encode()),r['sha256'])
                t=base64.b64decode(r['ids']); p=r['projection'].encode()
                self.assertTrue(all(x<64 for x in t))
                for i,a,l,h,reason,amb,slot in r['markers']:
                    self.assertEqual(p[a:a+l].hex(),h)
                    self.assertEqual(t[i],slot)
                s=self.index.searchable(r)
                counts.update(records=1,positions=len(t),markers=len(r['markers']),guards=len(r['guards']),searchable=sum(x<64 for x in s),evidence=len(r['evidence']))
        self.assertEqual(dict(counts),self.index.catalog['counts'])
        self.assertEqual(len(self.index.works),108)
        self.assertEqual(self.index.catalog['masks'],{k:f'{v:016X}' for k,v in MASKS.items()})
    def test_locus_search_and_barriers(self):
        r=self.index.locus('isha',1)
        self.assertIn('ईशा',r['sa'])
        self.assertIn(('isha',1,None),list(self.index.search('ईशा',slug='isha')))
        self.assertIn(('isha',1,None),list(self.index.search('īśā','iast','isha')))
        self.assertTrue(list(self.index.search('duration_verified','evidence')))
        self.assertTrue(list(self.index.search('ac','mask','isha')))
        synthetic={'ids':base64.b64encode(bytes([0,57,19,25])).decode(),'markers':[[1]],'guards':[[3]]}
        self.assertEqual(self.index.searchable(synthetic),bytes([0,255,19,255]))
        self.assertNotIn(bytes([0,19]),self.index.searchable(synthetic))
        with self.assertRaises(KeyError): self.index.locus('isha',0)
        with self.assertRaises(ValueError): list(self.index.search([64],'native'))
