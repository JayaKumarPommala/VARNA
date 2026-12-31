import csv,json,unittest
from hashlib import sha256
from pathlib import Path
from collections import Counter
from integration.final_evidence_audit import EvidenceIndex,certify,PLUTA,KAMPA
from reference.adapters import ingest
from reference.codec import Document,encode
ROOT=Path(__file__).resolve().parents[1]/'integration'/'final-evidence'

class FinalEvidenceTest(unittest.TestCase):
    def test_manifest_complete(self):
        rows=list(csv.DictReader((ROOT/'positions.csv').read_text().splitlines()))
        report=json.loads((ROOT/'results.json').read_text())
        self.assertEqual(len(rows),1557)
        self.assertEqual(len({(r['locator'],r['position']) for r in rows}),1557)
        self.assertEqual(Counter(r['state'] for r in rows),report['states'])
        self.assertEqual(Counter(r['role'] for r in rows),report['roles'])
        self.assertEqual(sha256((ROOT/'positions.csv').read_bytes()).hexdigest(),report['ledger_sha256'])
        self.assertEqual({(r['locator'],int(r['position'])) for r in rows if r['role']=='collated_pluta'},set(PLUTA))
        self.assertEqual({(r['locator'],int(r['position'])) for r in rows if r['role']=='parallel_kampa'},set(KAMPA))
        self.assertEqual(sum(r['native_candidate']=='31' for r in rows),42)
        self.assertEqual(report['written_accent_range_scan'],{'U+A8F3':356})
        self.assertEqual(report['archive_records'],8328)
        self.assertEqual(report['original_postings'],1294776)
    def test_collations_are_two_witnesses(self):
        pairs=json.loads((ROOT/'rra-collation.json').read_text())['pairs']
        self.assertEqual(len(pairs),42)
        self.assertEqual(len({p['byte_start'] for p in pairs}),42)
        for p in pairs:
            self.assertEqual(p['native_id'],31)
            self.assertGreaterEqual(len({h['witness'] for h in p['hits']}),2)
            for h in p['hits']:
                self.assertGreaterEqual(h['context_chars_each_side'],6)
                self.assertEqual(len(h['context_sha256']),64)
    def test_certificate_requires_context_and_two_witnesses(self):
        raw='देवाः सर्वे क्ऱृत्वा कर्म गताः'
        lines=['L1: देवाः सर्वे कृत्वा कर्म गताः']
        self.assertEqual(certify(raw,[lines,lines,[]])[0]['native_id'],31)
        with self.assertRaises(ValueError):certify(raw,[lines,[],[]])
        with self.assertRaises(ValueError):certify(raw,[['L1: कृत्वा'],['L1: कृत्वा'],[]])
    def test_parallel_not_exact_posting(self):
        idx=EvidenceIndex(':memory:')
        source='देवाः सर्वे क्ऱृत्वा कर्म गताः'
        sid,_=idx.add_audited('65:0',ingest(source,'devanagari').wire,'parama')
        pos=idx.db.execute("SELECT pos FROM varna_marker WHERE glyph=?",( 'ऱ'.encode(),)).fetchone()[0]
        before=list(idx.db.execute('SELECT * FROM varna_token'))
        with idx.db:idx.db.execute('INSERT INTO varna_final_evidence VALUES(?,?,?,?,?,?,?,?)',(sid,pos,'witness_rra_vocalic_r','parallel_reading','test',pos,31,None))
        self.assertEqual(len(list(idx.find_witness_candidate(31))),1)
        self.assertEqual(list(idx.db.execute('SELECT * FROM varna_token')),before)
        self.assertEqual(idx.frame(sid).recover(),source.encode())
        self.assertEqual(list(idx.find(encode(Document((0,31,15))))),[])
        idx.close()
if __name__=='__main__':unittest.main()
