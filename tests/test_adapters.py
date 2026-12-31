import unittest, json, unicodedata
from pathlib import Path
from reference.adapters import *
from reference.codec import encode_unchecked, validate, Status, Reader, tlv_bytes
FIX=Path(__file__).parent/'fixtures'
def load(path): return json.loads((FIX/path).read_text())
class AdapterTests(unittest.TestCase):
    def test_common_matrix(self):
        row=load('synthetic/common_rama.json'); forms=row['forms']; expected=tuple(row['tokens'])
        self.assertEqual(set(forms),set(FORMATS))
        for sf,source in forms.items():
            b=ingest(source,sf)
            self.assertEqual(b.document().tokens,expected)
            self.assertEqual(Bundle.from_bytes(b.to_bytes()).recover(),source.encode())
            for tf,target in forms.items():
                with self.subTest(source=sf,target=tf):
                    self.assertEqual(render(b,tf),target)
                    self.assertEqual(signature(ingest(target,tf).document()),signature(b.document()))
    def test_accent_matrix(self):
        fs=tuple(scripts)+('iast','iso15919','itrans')
        origin=ingest('रा॑म॒','devanagari',notation='rigvedic-bars',profile=1)
        self.assertEqual(origin.document().features,(Feature(1,((0,3),)),Feature(3,((0,2),))))
        for sf in fs:
            raw=render(origin,sf,notation='rigvedic-bars')
            b=ingest(raw,sf,notation='rigvedic-bars',profile=1)
            self.assertEqual(Bundle.from_bytes(b.to_bytes()).recover(),raw.encode())
            for tf in fs:
                with self.subTest(source=sf,target=tf):
                    output=render(b,tf,notation='rigvedic-bars')
                    self.assertEqual(signature(ingest(output,tf,notation='rigvedic-bars',profile=1).document()),signature(origin.document()))
    def test_lexical_and_pluta(self):
        for source,feat in (('a/',1),('a\\',2),('a^',7)):
            b=ingest(source,'slp1')
            for f in ('iast','iso15919'):
                v=render(b,f,notation='lexical')
                self.assertEqual(signature(ingest(v,f,notation='lexical').document()),signature(b.document()))
            self.assertEqual(render(b,'slp2'),{1:'002',2:'004',7:'006'}[feat])
        b=ingest('A3/~','slp1')
        self.assertEqual(b.document().tokens,(25,))
        self.assertEqual(render(b,'slp1'),'a3/~')
        with self.assertRaises(CodecError): render(b,'iast',notation='lexical')
    def test_unknown_and_ambiguity(self):
        for raw,sf in [('கா','tamil'),('॑','devanagari'),('अ᳚','devanagari'),('a/8','slp1'),('ਅੰ','gurmukhi'),('अ꣡','devanagari')]:
            b=ingest(raw,sf)
            self.assertIn(57,b.document().tokens)
            self.assertTrue(any(t.type==5 for f in b.document().features for t in f.tlvs))
            self.assertEqual(Bundle.from_bytes(b.to_bytes()).recover(),raw.encode())
            with self.assertRaises(CodecError): render(b,'iast')
        self.assertEqual(ingest('கா','tamil').document().features[0].tlvs[0].payload[3],4)
        with self.assertRaises(CodecError): render(ingest('ga','slp1'),'tamil')
        with self.assertRaises(CodecError): render(ingest('kha','slp1'),'iast') # k+h vs aspirate kh
    def test_archive_bytes_and_sidecar(self):
        for data in (b'',b'\xff\x00',b'\xef\xbb\xbf',b' \r\n', 'ra\u0304ma\t॥ १२\u200d'.encode()):
            for f in FORMATS:
                b=ingest(data,f)
                self.assertEqual(Bundle.from_bytes(b.to_bytes()).recover(),data)
        raw='ra\u0304ma'
        out,side=convert(raw,'iast','devanagari')
        self.assertEqual(out,'राम')
        self.assertEqual(Bundle.from_bytes(side).recover(),raw.encode())
        o=json.loads(side); o['format']='slp1'
        with self.assertRaises(ValueError): Bundle.from_bytes(json.dumps(o).encode())
        o=json.loads(side); o['archive_sha256']='0'*64
        with self.assertRaises(ValueError): Bundle.from_bytes(json.dumps(o).encode())
    def test_attested(self):
        row=load('attested/rigveda_1_1_1.json')
        b=ingest(row['text'],row['source_format'],notation=row['notation'],profile=1)
        self.assertNotIn(57,b.document().tokens)
        self.assertEqual(Bundle.from_bytes(b.to_bytes()).recover(),row['text'].encode())
        self.assertGreater(len(b.document().features),0)
        for f in ('iast','iso15919','devanagari','telugu','kannada','malayalam','grantha','sharada'):
            with self.subTest(f=f):
                v=render(b,f,notation='rigvedic-bars')
                self.assertEqual(signature(ingest(v,f,notation='rigvedic-bars',profile=1).document()),signature(b.document()))
    def test_vectors(self):
        for v in load('synthetic/worked_vectors.json'):
            raw=bytes.fromhex(v['tlv']); r=Reader(raw)
            t=TLV(r.var(),r.take(r.var()));r.done(); self.assertEqual(tlv_bytes(t),raw)
            framed=encode_unchecked(Document(tuple(v['tokens']),(Feature(0,tlvs=(t,)),),profile=v['profile']))
            self.assertEqual(validate(framed),v['status'])
            if v['status']:
                with self.assertRaises(CodecError) as cm: decode(framed)
                self.assertEqual(cm.exception.level,v['level'])
    def test_inventory_matrix(self):
        counts=load('synthetic/inventory_counts.json')
        for f,n in counts.items():
            passed=0
            for i in range(53):
                b=Bundle(f,'unresolved',encode(Document((i,),mode=1,profile=128,source=b'')))
                try:
                    out=render(b,f)
                except CodecError as e:
                    self.assertIn(int(e.status),(15,19))
                    continue
                self.assertEqual(ingest(out,f).document().tokens,(i,))
                passed+=1
            self.assertEqual(passed,n,f)
    def test_no_school_archive_only(self):
        self.assertEqual(validate(encode_unchecked(Document((25,),profile=128))),14)
        self.assertEqual(ingest('a','slp1').document().profile,128)
if __name__=='__main__': unittest.main(verbosity=2)
