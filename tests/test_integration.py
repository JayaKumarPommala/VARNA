import json, os, random, tempfile, unittest
from pathlib import Path
from reference.codec import *
from reference.adapters import ingest, roman
from integration.bridge import Frame, MASKS, SearchIndex, khagola_call, LEGACY_SYMBOLS

def frame(ids, features=()):
    return encode(Document(tuple(ids),tuple(features)))
def text(s):
    return ingest(s,'iast').wire

class Integration(unittest.TestCase):
    def test_masks_and_native_slots(self):
        names={'ac':'a i u ṛ ḷ e o ai au','hal':'k kh g gh ṅ c ch j jh ñ ṭ ṭh ḍ ḍh ṇ t th d dh n p ph b bh m y r l v ś ṣ s h',
               'haś':'h y v r l ñ m ṅ ṇ n jh bh gh ḍh dh j b g ḍ d','khar':'kh ph ch ṭh th c ṭ t k p ś ṣ s',
               'śal':'ś ṣ s h','yaṇ':'y v r l','jaś':'j b g ḍ d','jhaṣ':'jh bh gh ḍh dh'}
        names['al']=names['ac']+' '+names['hal']
        rev={v:k for k,v in roman['iast'].items()}
        for name, sounds in names.items():
            self.assertEqual(sum(1<<rev[x] for x in set(sounds.split())),MASKS[name])
        seq=tuple(range(53))+(54,55,56)
        f=Frame(frame(seq))
        self.assertEqual(f.packed(),(56,pack_tokens(seq)))
        for name,mask in MASKS.items():
            self.assertEqual(f.mask(name),tuple(i for i,t in enumerate(seq) if mask>>t&1))
    def test_panini_and_legacy_ids(self):
        f=Frame(text('rāma'))
        self.assertEqual(f.panini(),('r','ā','m','a'))
        self.assertEqual(f.legacy_search_ids(),tuple(LEGACY_SYMBOLS.index(x) for x in 'rAma'))
        self.assertNotEqual(f.tokens(),f.legacy_search_ids())
        for i in (34,49,50,52,54,55,56):
            with self.assertRaises(CodecError): Frame(frame((i,))).panini()
        for i in (49,50,52,54,55,56):
            with self.assertRaises(CodecError): Frame(frame((i,))).legacy_search_ids()
    def test_accent_and_opaque_fail_closed(self):
        raw=frame((25,), (Feature(0,((0,1),), (accent_state_tlv(4),)),))
        f=Frame(raw)
        for fn in (f.panini,f.legacy_search_ids):
            with self.assertRaises(CodecError) as e: fn()
            self.assertEqual(e.exception.status,15)
        self.assertEqual(f.panini(base_only=True),('a',))
        self.assertEqual(f.raw,raw)
        opaque=Frame(encode(Document((57,),mode=1,profile=128,source=b'\xff',source_map=((0,1,0,1),))))
        self.assertEqual(opaque.recover(),b'\xff')
        with self.assertRaises(CodecError) as e: opaque.tokens()
        self.assertEqual(e.exception.status,19)
        amb=Frame(encode(Document((25,), (Feature(0,tlvs=(ambiguity(1,1,1,()),)),))))
        with self.assertRaises(CodecError) as e: amb.tokens()
        self.assertEqual(e.exception.status,19)
    def test_search_and_exact_recovery(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'index.db'; idx=SearchIndex(p)
            a=frame((0,25,0,25,54,0,25)); sid=idx.add('synthetic',a)
            self.assertEqual(idx.add('synthetic',a),sid)
            self.assertEqual(list(idx.find(frame((0,25)))),[(sid,0,2),(sid,2,4),(sid,5,7)])
            self.assertEqual(list(idx.find(frame((25,0)))),[(sid,1,3)])
            self.assertEqual(list(idx.find(frame((25,25)))),[])
            acc=frame((25,), (Feature(0,((0,1),)),)); un=frame((25,))
            ac=idx.add('accent',acc); uc=idx.add('unaccented',un)
            self.assertEqual(list(idx.find(acc,exact_features=True)),[(ac,0,1)])
            with self.assertRaises(CodecError): list(idx.find(acc))
            self.assertIn((uc,0,1),list(idx.find(un,exact_features=True)))
            ar=encode(Document((57,),mode=1,profile=128,source=b'\xff',source_map=((0,1,0,1),)))
            op=idx.add('opaque',ar); self.assertEqual(idx.frame(op).recover(),b'\xff')
            self.assertNotIn(op,[x[0] for x in idx.find(un)])
            partial=encode(Document((25,57,25),mode=1,profile=128,source=b'a?a',source_map=((1,1,1,1),)))
            ps=idx.add('partial',partial)
            self.assertIn((ps,0,1),list(idx.find(un)))
            self.assertIn((ps,2,3),list(idx.find(un)))
            self.assertNotIn(ps,[x[0] for x in idx.find(frame((25,25)))])
            # Ambiguity spans are barriers, even if an archive retains alternatives.
            amb=encode(Document((25,0,25),(Feature(1,tlvs=(ambiguity(1,1,1,()),)),)))
            ai=idx.add('ambiguous',amb)
            self.assertNotIn(ai,[x[0] for x in idx.find(frame((0,)))])
            self.assertIn((ai,2,3),list(idx.find(un)))
            idx.close(); idx=SearchIndex(p); self.assertEqual(idx.frame(sid).raw,a); idx.close()
    def test_khagola_wire_identity(self):
        label=text('nakṣatra')
        calls=[]
        for b in range(256):
            packet=bytes((b,)); reply=bytes((b,0,255))
            def transport(data):
                self.assertIs(data,packet); calls.append(data); return reply
            self.assertIs(khagola_call(label,packet,transport,expected_label=label),reply)
        request=bytes(range(256)); response=bytes(1032)
        self.assertIs(khagola_call(label,request,lambda x:response,expected_label=label),response)
        with self.assertRaises(ValueError): khagola_call(text('rāśi'),request,lambda x:self.fail(),expected_label=label)
        self.assertEqual(len(calls),256)
    def test_upstream_when_available(self):
        if not os.environ.get('VARNA_UPSTREAM'): self.skipTest('pinned external Sanskrit package not supplied')
        from sanskrit_engine import pratyahara,phonology,text_index,sandhi
        rev={v:k for k,v in roman['iast'].items()}
        for name,start,marker in [('ac','a','C'),('hal','h','L'),('al','a','L'),('haś','h','Ś'),('khar','kh','R'),('śal','ś','L'),('yaṇ','y','Ṇ'),('jaś','j','Ś'),('jhaṣ','jh','Ṣ')]:
            result=pratyahara.expand(start,marker)
            self.assertEqual(sum(1<<rev[s] for s in set(result.sounds)),MASKS[name])
        for s in ('rāma','agni','śiva','kṛṣṇa','saṃskṛta','brahma'):
            f=Frame(text(s)); self.assertEqual(f.panini(),phonology.parse(s))
            self.assertEqual(f.legacy_search_ids(),tuple(text_index.ids(text_index.lex(phonology.render(f.panini(),'devanagari')))))
        a,b=Frame(text('a')),Frame(text('i'))
        result=sandhi.join_tokens(a.panini(),b.panini(),left='a',right='i',script='iast')
        self.assertEqual(result.output,'e')
        db=text_index.open_db(':memory:')
        s='राम'.encode()
        sid=text_index.ingest(db,s,work='synthetic',witness='fixture',locator='1',profile='devanagari')
        self.assertEqual(text_index.reconstruct(db,sid),s)
        native_id=Frame(ingest(s,'devanagari').wire).legacy_search_ids()
        self.assertEqual(tuple(x[0] for x in db.execute('SELECT pid FROM phoneme WHERE source_id=? ORDER BY position',(sid,))),native_id)
        db.close()
    def test_actual_khagola_when_available(self):
        lib=os.environ.get('VARNA_KHAGOLA_LIB')
        if not lib: self.skipTest('pinned external Khagola library not supplied')
        import ctypes as C
        import struct
        kh=C.CDLL(lib).kh_eval
        Word=C.c_int64
        kh.argtypes=[C.POINTER(Word),C.POINTER(Word)]
        kh.restype=C.c_int
        def transport(payload):
            inp=(Word*32)(*struct.unpack('<32q',payload)); out=(Word*128)()
            status=kh(inp,out)
            return struct.pack('<129q',status,*out)
        label=text('kālacakra')
        for p in range(108):
            for policy in range(6):
                words=[10*p,3,0,1,policy,0,0,0,0,4]+[0]*22
                req=struct.pack('<32q',*words)
                direct=transport(req)
                self.assertEqual(struct.unpack_from('<q',direct)[0],0)
                self.assertEqual(khagola_call(label,req,transport,expected_label=label),direct)
