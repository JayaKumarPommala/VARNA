import csv,json,tempfile,unittest
from collections import Counter
from hashlib import sha256
from pathlib import Path
from reference.adapters import ingest
from reference.codec import Document,encode
from integration.corpus_triage import AuditedSearchIndex,classify,REASONS,BASELINE

def doc(s): return ingest(s,'devanagari').document()
def marks(s,work='test'):
    return [(g.decode(),r) for _,(_,_,g,r,_,_) in sorted(classify(doc(s),work).items())]

class CorpusTriage(unittest.TestCase):
    def test_reference_vs_possible_pluta(self):
        self.assertEqual(marks('अ३इ ॥ ३ ॥'),[('३','R06'),('३','R01')])
        self.assertEqual(marks('अ ॥ १.२ ॥'),[('१','R01'),('.','R01'),('२','R01')])
        self.assertEqual(marks('हा ३ वु'),[('३','R06')])
        self.assertEqual(marks('॥ बृह.१,१.१ ॥','brihadaranyaka'),[('.','R02'),('१','R02'),(',','R02'),('१','R02'),('.','R02'),('१','R02')])
        self.assertNotEqual(marks('॥ बृह.१,१.१ ॥','test'),marks('॥ बृह.१,१.१ ॥','brihadaranyaka'))
    def test_opaque_and_literal(self):
        self.assertEqual(marks('ॐ अꣳ'),[('ॐ','R08'),('ꣳ','R07')])
        self.assertEqual(marks('अ:इ . उ'),[(':','R10'),('.','R10')])
        self.assertEqual(marks('अ..इ'),[('.','R04'),('.','R04')])
        self.assertEqual(marks('द्\u200cभ'),[('\u200c','R05')])
    def test_rebuilt_index_exact_markers_and_barriers(self):
        source='अ-इ ॥ १ ॥ अ३इ ॐ'
        b=ingest(source,'devanagari')
        with tempfile.TemporaryDirectory() as p:
            db=Path(p)/'index.db'; idx=AuditedSearchIndex(db)
            sid,rows=idx.add_audited('r',b.wire,'test')
            self.assertEqual(idx.add_audited('r',b.wire,'test')[0],sid)
            self.assertEqual(idx.frame(sid).recover(),source.encode())
            self.assertEqual(len(list(idx.find_marker('१','R01'))),1)
            self.assertEqual(len(list(idx.find_marker('३','R06'))),1)
            self.assertEqual(len(list(idx.find_marker('ॐ','R08'))),1)
            self.assertEqual(len(list(idx.find_resolved_structure())),2)
            self.assertEqual(list(idx.find(encode(Document((25,27))))),[])
            self.assertEqual(len(list(idx.find(encode(Document((25,)))))),2)
            idx.close(); idx=AuditedSearchIndex(db)
            self.assertEqual(idx.frame(sid).raw,b.wire)
            self.assertEqual(len(list(idx.find_marker('ॐ'))),1);idx.close()
    def test_dependent_vowel_guard(self):
        b=ingest('कॊ', 'devanagari',_revision='adapter-rc1')
        idx=AuditedSearchIndex()
        sid,_=idx.add_audited('r',b.wire,'test')
        self.assertEqual(tuple(idx.db.execute('SELECT pos,token FROM varna_token WHERE source_id=?',(sid,))),((0,0),))
        self.assertEqual(tuple(idx.db.execute('SELECT pos,marker_pos FROM varna_projection_guard WHERE source_id=?',(sid,))),((1,2),))
        self.assertEqual(idx.frame(sid).raw,b.wire)
        self.assertEqual(len(list(idx.find_marker('ॊ'))),1)
        self.assertEqual(list(idx.find(encode(Document((0,25))))),[])
        idx.close()
    def test_corrected_dependent_vowel_import(self):
        b=ingest('कॊ','devanagari'); idx=AuditedSearchIndex()
        try:
            sid,rows=idx.add_audited('r',b.wire,'test')
            self.assertEqual(b.document().tokens,(0,57))
            self.assertEqual(rows[1][3],'R09')
            self.assertEqual(list(idx.find(encode(Document((0,25))))),[])
            self.assertEqual(list(idx.db.execute('SELECT pos FROM varna_projection_guard')),[])
        finally: idx.close()
    def test_published_position_ledger(self):
        root=Path(__file__).resolve().parents[1]/'integration/corpus-audit'
        r=json.loads((root/'results.json').read_text()); positions=set(); reasons=Counter(); forms=Counter()
        for name,digest in r['ledger_sha256'].items():
            p=root/name; self.assertEqual(sha256(p.read_bytes()).hexdigest(),digest)
            with p.open() as f:
                for row in csv.DictReader(f):
                    key=tuple(int(row[k]) for k in ('work_index','record_index','position'))
                    self.assertNotIn(key,positions);positions.add(key)
                    self.assertEqual(int(row['slot']),57)
                    self.assertEqual(len(bytes.fromhex(row['glyph_hex'])),int(row['byte_count']))
                    reasons[row['reason']]+=1;forms[row['glyph_hex']]+=1
        self.assertEqual(len(positions),BASELINE[3])
        self.assertEqual(dict(reasons),{k:v['count'] for k,v in r['reasons'].items() if v['count']})
        self.assertEqual(dict(forms),{v['hex']:v['count'] for v in r['forms']})
        self.assertEqual(sum(n for k,n in reasons.items() if REASONS[k][1]=='resolved_structural'),r['structural_resolved'])

        guard=root/'projection-guards.csv'
        self.assertEqual(sha256(guard.read_bytes()).hexdigest(),r['projection_guard_sha256'])
        with guard.open() as f:
            rows=list(csv.DictReader(f))
        self.assertEqual(len(rows),r['projection_guards'])
        for row in rows:
            w,i,g,m=(int(row[k]) for k in ('work_index','record_index','suppressed_position','marker_position'))
            self.assertEqual(g+1,m)
            self.assertIn((w,i,m),positions)
            self.assertNotIn((w,i,g),positions)
