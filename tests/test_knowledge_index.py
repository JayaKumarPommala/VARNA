import base64, gzip, json, sqlite3, tempfile, unittest
from pathlib import Path
from integration.knowledge_index import verified_forms, sqlite_build
from integration.varna_locus import ROOT,LocusIndex
from reference.codec import unpack_tokens
class KnowledgeTest(unittest.TestCase):
    def test_all_occurrences_and_graph(self):
        m,forms=verified_forms(ROOT/'reader/knowledge');ix=LocusIndex()
        self.assertEqual(m['source_digest'],ix.catalog['source_digest'])
        self.assertEqual(m['projection_digest'],ix.catalog['projection_digest'])
        self.assertEqual(m['masks'],ix.catalog['masks'])
        records={(w['i'],r['n']-1):r for w in m['works'] for r in ix.work(w['id'])['records']}
        seen=set();count=clean=analyzed=0
        for f in forms:
            if f['clean']:
                t=bytes.fromhex(f['native'])
                self.assertEqual(bytes(unpack_tokens(bytes.fromhex(f['packed']),len(t))),t)
                self.assertEqual(int(f['mask'],16),sum(1<<i for i in set(t)))
            for o in f['occ']:
                w,r,s,a,l,p,n,i,k,status=o;rec=records[w,r]
                self.assertNotIn((w,r,a),seen);seen.add((w,r,a));count+=1
                self.assertEqual(rec['sa'].encode()[a:a+l],f['surface'].encode())
                self.assertEqual(rec['projection'].encode()[p:p+n],f['surface'].encode())
                if not status:
                    clean+=1;analyzed+=bool(f['analyses'])
                    self.assertEqual(base64.b64decode(rec['ids'])[i:i+k].hex(),f['native'])
                    self.assertFalse(any(i<=x[0]<i+k for x in rec['markers']+rec['guards']))
        self.assertEqual((count,clean,analyzed),(m['counts']['occurrences'],m['counts']['clean'],m['counts']['analyzed_occurrences']))
        self.assertEqual(len({(w,r) for w,r,a in seen}),8328)
        for s in m['statements']:
            self.assertEqual(records[s['work'],s['record']]['sa'].encode()[s['raw_start']:s['raw_start']+s['raw_len']].decode(),s['actual'])
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/'index.sqlite';sqlite_build(path,m,forms)
            with sqlite3.connect(path) as c:
                self.assertEqual(c.execute('select count(*) from locus').fetchone()[0],8604)
                self.assertEqual(c.execute('select count(*) from work').fetchone()[0],108)
                self.assertEqual(c.execute('select count(*) from occurrence').fetchone()[0],count)
                self.assertEqual(c.execute('select count(*) from concept_mention').fetchone()[0],m['counts']['concept_mentions'])
                self.assertEqual(c.execute('select count(*) from concept_mention m join occurrence o on m.work=o.work and m.record=o.record and m.raw_start=o.raw_start where o.status!=0').fetchone()[0],0)
                self.assertGreater(c.execute('select count(*) from concept_cooccurrence').fetchone()[0],0)
if __name__=='__main__':unittest.main()
