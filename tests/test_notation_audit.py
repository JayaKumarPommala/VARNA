import csv,json,unittest
from collections import Counter
from hashlib import sha256
from pathlib import Path
from integration.notation_audit import NotationSearchIndex,classify_notation
from reference.adapters import ingest
from reference.codec import Document,encode

class NotationAudit(unittest.TestCase):
    def test_om_context(self):
        for text,context in [('ॐ अ','isolated'),('अ।ॐ॥','isolated'),('ॐकार','attached'),('अॐ','attached')]:
            b=text.encode(); p=b.index('ॐ'.encode())
            self.assertEqual(classify_notation(b,p,3)[:2],('OM',context))
    def test_nasal_context(self):
        for text,context,letter,space in [('अꣳ स','spirant','स',1),('अꣳश','spirant','श',0),('अꣳर','ra','र',0),
                ('अꣳल्ल','la','ल',0),('अꣳ।र','other','।',0),('अꣳ','other','',0)]:
            b=text.encode(); p=b.index('ꣳ'.encode())
            self.assertEqual(classify_notation(b,p,3),('NASAL',context,letter,space))
        with self.assertRaises(ValueError): classify_notation('ँ'.encode(),0,3)
    def test_queries_are_not_phonetic_or_boundary_bridges(self):
        idx=NotationSearchIndex()
        source='अॐइ ॐ अꣳस क्ँ'
        b=ingest(source,'devanagari')
        sid,_=idx.add_audited('r',b.wire,'test')
        before=list(idx.db.execute('SELECT * FROM varna_token'))
        idx.refresh_notation(); idx.refresh_notation()
        self.assertEqual(len(list(idx.find_notation('OM'))),2)
        self.assertEqual(len(list(idx.find_pranava_sign())),1)
        self.assertEqual(len(list(idx.find_notation('NASAL','spirant'))),1)
        self.assertEqual(len(list(idx.find_marker('ँ'))),1)
        self.assertEqual(list(idx.db.execute('SELECT * FROM varna_token')),before)
        self.assertEqual(list(idx.find(encode(Document((25,27))))),[])
        self.assertEqual(list(idx.find(encode(Document((37,24))))),[])
        self.assertEqual(idx.frame(sid).raw,b.wire)
        self.assertEqual(idx.frame(sid).recover(),source.encode())
        idx.close()
    def test_ledger_matches_prior_exact_positions(self):
        root=Path(__file__).resolve().parents[1]/'integration'
        p=root/'notation-audit/positions.csv'
        report=json.loads((p.parent/'results.json').read_text())
        self.assertEqual(sha256(p.read_bytes()).hexdigest(),report['ledger_sha256'])
        expected={}
        key=lambda row:tuple(int(row[k]) for k in ('work_index','record_index','position','byte_start','byte_count'))
        for part in sorted((root/'corpus-audit').glob('positions-*.csv')):
            with part.open() as f:
                for r in csv.DictReader(f):
                    glyph=bytes.fromhex(r['glyph_hex']).decode()
                    if glyph in ('ॐ','ꣳ'): expected[key(r)]='OM' if glyph=='ॐ' else 'NASAL'
        seen={};counts=Counter()
        with p.open() as f:
            for r in csv.DictReader(f):
                k=key(r);self.assertNotIn(k,seen);seen[k]=r['kind'];counts[r['kind'],r['context']]+=1
        self.assertEqual(seen,expected)
        self.assertEqual(len(seen),1218)
        self.assertEqual(dict(counts),{(k,c):n for k,cs in report['contexts'].items() for c,n in cs.items()})
