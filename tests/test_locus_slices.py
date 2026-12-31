import gzip,json,tempfile,unittest
from pathlib import Path
from collections import Counter
from integration.locus_slices import build,SliceIndex,RAW,PROJECTION,ROOT
from integration.varna_locus import digest

class SliceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp=tempfile.TemporaryDirectory()
        cls.path=Path(cls.temp.name)/'index.db'
        cls.report=build(cls.path)
        cls.index=SliceIndex(cls.path)
    @classmethod
    def tearDownClass(cls):
        cls.index.close();cls.temp.cleanup()
    def test_coverage_and_guards(self):
        r=self.report
        self.assertEqual((r['counts']['records'],r['counts']['raw_bytes'],r['counts']['projection_bytes']),(8328,3419521,3416749))
        self.assertEqual(r['counts']['slices'],8604)
        self.assertEqual(r['counts']['explicit_range'],19)
        self.assertEqual(r['anchor_marker_counts']['reference_range'],66)
        self.assertEqual(r['anchor_marker_counts']['R01'],14584)
        self.assertEqual(r['anchor_marker_counts']['R02'],1486)
        self.assertEqual(r['native_postings'],1294776)
        self.assertEqual(r['evidence'],1557)
        db=self.index.db
        self.assertEqual(db.execute('SELECT count(*) FROM varna_locus').fetchone()[0],8604)
        self.assertEqual(db.execute('SELECT count(*) FROM varna_token JOIN varna_projection_guard USING(source_id,pos)').fetchone()[0],0)
        self.assertEqual(db.execute('SELECT count(*) FROM varna_token JOIN varna_marker USING(source_id,pos)').fetchone()[0],0)
        # Byte coverage, source hash, contiguous nonoverlapping ranges for all records.
        for sid,raw,projection,sha in db.execute('SELECT id,raw,projection,raw_sha256 FROM varna_source'):
            self.assertEqual(digest(raw),sha)
            last=pl=0
            for meta, in db.execute('SELECT meta FROM varna_locus WHERE source_id=? ORDER BY slice_seq',(sid,)):
                s=json.loads(meta);self.assertEqual(s['byte_start'],last);self.assertEqual(s['projection_start'],pl)
                last+=s['byte_length'];pl+=s['projection_length']
                self.assertEqual(digest(raw[s['byte_start']:last]),s['sha256'])
                self.assertEqual(digest(projection[s['projection_start']:pl]),s['projection_sha256'])
            self.assertEqual((last,pl),(len(raw),len(projection)))
    def test_pg_positive_negative(self):
        ix=self.index;db=ix.db
        o=list(ix.find_marker('ॊ'));e=list(ix.find_marker('ॆ'))
        self.assertEqual((len(o),len(e)),(37,1))
        markers={(w,r,p,a,n) for w,r,p,a,n in o+e}
        guards=db.execute('SELECT s.work_index,s.record_index,g.source_id,g.pos,g.marker_pos,g.byte_start,g.byte_count FROM varna_projection_guard g JOIN varna_source s ON s.id=g.source_id').fetchall()
        self.assertEqual(len(guards),38)
        for w,r,sid,pos,marker,off,n in guards:
            self.assertIn((w,r,marker,off,n),markers)
            original=ix.reader.locus(ix._work(w)['id'],r+1)
            from base64 import b64decode
            native=b64decode(original['ids'])
            self.assertEqual(native[pos],25)
            self.assertEqual(pos+1,marker)
            self.assertFalse(db.execute('SELECT 1 FROM varna_token WHERE source_id=? AND pos IN (?,?)',(sid,pos,marker)).fetchone())
            self.assertFalse(db.execute('SELECT 1 FROM varna_token a JOIN varna_token b ON a.source_id=b.source_id AND b.pos=a.pos+1 JOIN varna_token c ON a.source_id=c.source_id AND c.pos=b.pos+1 WHERE a.source_id=? AND a.pos=? AND b.token=25',(sid,pos-1)).fetchone())
            self.assertFalse(db.execute('SELECT 1 FROM varna_token WHERE source_id=? AND pos=? AND token IN (35,37)',(sid,marker)).fetchone())
        # An actual unguarded adjacent consonant + inherent a remains searchable.
        w,r,pos,t=db.execute('SELECT s.work_index,s.record_index,a.pos,a.token FROM varna_token a JOIN varna_token b ON a.source_id=b.source_id AND b.pos=a.pos+1 JOIN varna_source s ON s.id=a.source_id WHERE a.token BETWEEN 0 AND 24 AND b.token=25 LIMIT 1').fetchone()
        self.assertIn((w,r,pos),list(ix.find([t,25])))
    def test_api_and_boundaries(self):
        ix=self.index
        self.assertEqual(len(ix.list_works()),108)
        self.assertEqual(len(ix.list_works(search_prefix='isha')),1)
        self.assertEqual(len(ix.list_works(offset=107,limit=1)),1)
        with self.assertRaises(ValueError):ix.list_works(limit=0)
        with self.assertRaises(KeyError):ix.get_toc('missing')
        for w in ix.reader.works:
            toc=ix.get_toc(w)
            self.assertTrue(ix.step_locus(toc[0]['id'],'prev')['at_boundary'])
            self.assertTrue(ix.step_locus(toc[-1]['id'],'next')['at_boundary'])
            for a,b in zip(toc,toc[1:]):
                self.assertEqual(ix.step_locus(a['id'],'next')['target'],b['id'])
            result=ix.read_locus(toc[0]['id'])
            self.assertEqual(digest(result['sanskrit'].encode()),toc[0]['sha256'])
            self.assertEqual(result['commentary']['scope'],'work')
        with self.assertRaises(KeyError):ix.read_locus((0,0,999))
        ranges=[s for w in ix.reader.works for s in ix.get_toc(w) if s['status']=='explicit_range']
        self.assertEqual(len(ranges),19)
        self.assertTrue(all('-' in s['raw_ref'] for s in ranges))
        self.assertEqual([s['raw_ref'] for s in ix.get_toc('brihadaranyaka') if s['id'][1]==312],['४,४.१९'])
        first=ix.get_toc('isha')[0]
        self.assertNotIn('evidence',ix.read_locus(first['id'],False))
    def test_publish_manifest(self):
        data=json.loads(gzip.decompress((ROOT/'reader/loci.json.gz').read_bytes()))
        self.assertEqual(data['report'],self.report)
        for slug,records in data['works'].items():
            self.assertEqual([s for rec in records for s in rec],self.index.get_toc(slug))
        with self.assertRaises(sqlite_error()): self.index.db.execute('DELETE FROM varna_locus')

def sqlite_error():
    import sqlite3
    return sqlite3.OperationalError
