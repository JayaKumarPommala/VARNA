import csv,json,unittest
from collections import Counter
from hashlib import sha256
from pathlib import Path
from integration.residual_audit import ResidualIndex,role,STRUCT
from reference.adapters import ingest
from reference.codec import Document,encode

def classify(loc,text,g,reason):
    b=text.encode(); g=g.encode();return role(loc,b,b.index(g),len(g),reason)

class ResidualAudit(unittest.TestCase):
    def test_scoped_pluta(self):
        self.assertEqual(classify('1:29','व्यद्युतदा३इति','३','R06'),'confirmed_pluta')
        self.assertEqual(classify('0:29','व्यद्युतदा३इति','३','R06'),'unresolved_number')
        self.assertEqual(classify('8:173','आ३२१११','३','R06'),'chant_number')
        self.assertEqual(classify('8:307','सत्यकाम३३','३','R06'),'unresolved_number')
    def test_references_and_graphic_identity(self):
        self.assertEqual(classify('38:92','॥ ९३-१ ॥','३','R06'),'reference_range')
        self.assertEqual(classify('47:86','॥ 5.1 प्रथम: खण्ड: ॥','5','R06'),'section_number')
        self.assertEqual(classify('26:58','.......यश्च','.', 'R10'),'dotted_run')
        self.assertEqual(classify('65:0','क्ऱृत्वा','ऱ','R09'),'rra_vocalic_r_sequence')
        self.assertEqual(classify('33:6','तॆजो','ॆ','R09'),'written_short_e')
    def test_pluta_search_is_anchored_not_native_rewrite(self):
        idx=ResidualIndex()
        source='व्यद्युतदा३इति'
        frame=ingest(source,'devanagari')
        sid,_=idx.add_audited('1:29',frame.wire,'kena')
        before=list(idx.db.execute('SELECT * FROM varna_token'))
        idx.refresh_residual();idx.refresh_residual()
        row,=idx.find_residual('confirmed_pluta')
        self.assertEqual(row[-1],3);self.assertEqual(row[-2],row[1]-1)
        self.assertEqual(idx.db.execute('SELECT token FROM varna_token WHERE source_id=? AND pos=?',(sid,row[-2])).fetchone()[0],26)
        self.assertEqual(list(idx.find(encode(Document((26,27))))),[])
        self.assertEqual(list(idx.db.execute('SELECT * FROM varna_token')),before)
        self.assertEqual(idx.frame(sid).recover(),source.encode())
        idx.close()
    def test_ledger_exhaustive(self):
        root=Path(__file__).resolve().parents[1]/'integration'
        key=lambda r:tuple(int(r[k]) for k in ('work_index','record_index','position','byte_start','byte_count'))
        expected={}
        for p in sorted((root/'corpus-audit').glob('positions-*.csv')):
            with p.open() as f:
                for r in csv.DictReader(f):
                    if r['reason'] in ('R06','R09','R10','R07') and bytes.fromhex(r['glyph_hex']).decode()!='ꣳ':expected[key(r)]=r['reason']
        report=json.loads((root/'residual-audit/results.json').read_text());p=root/'residual-audit/positions.csv'
        self.assertEqual(sha256(p.read_bytes()).hexdigest(),report['ledger_sha256'])
        seen={};counts=Counter()
        with p.open() as f:
            for r in csv.DictReader(f):
                k=key(r);self.assertNotIn(k,seen);seen[k]=r['reason'];counts[r['role']]+=1
                if r['role']=='confirmed_pluta':
                    self.assertEqual(int(r['anchor']),int(r['position'])-1);self.assertEqual(r['matras'],'3')
                else:self.assertEqual((r['anchor'],r['matras']),('',''))
        self.assertEqual(seen,expected);self.assertEqual(len(seen),681)
        self.assertEqual(dict(counts),report['roles'])
        self.assertEqual(sum(counts[k] for k in STRUCT),380)
        self.assertEqual(counts['confirmed_pluta'],22)
