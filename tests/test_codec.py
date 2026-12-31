"""Deterministic executable conformance tests and full-frame fixtures."""
import json, random, unittest
from dataclasses import replace
from pathlib import Path
from struct import pack, pack_into
from reference.codec import *

def plain(tokens=(25,),**kw): return Document(tuple(tokens),**kw)
def with_tlv(t,tokens=(25,),**kw): return plain(tokens,features=(Feature(0,tlvs=(t,)),),**kw)
def mutate_header(raw,off,value):
    b=bytearray(raw); b[off:off+len(value)]=value
    b[48:52]=pack('<I',crc32c(b[:48])); return bytes(b)
def ambiguous(cands=None):
    if cands is None: cands=(candidate(0,(0,)),candidate(0,(2,)))
    return ambiguity(1,1,1,cands)

def fixtures():
    good=encode(plain())
    archive=encode(plain(mode=1,profile=4,source=b'original'))
    bad_archive=bytearray(archive); bad_archive[-2]^=1 # modifies digest, map count stays intact
    # Feature section contains one record indexed out of bounds.
    unordered=bytearray(encode(plain(features=(Feature(0,((0,1),)),))))
    unordered[57]=1 # header 52, packed base 1, feature count 4, record delta 1
    old=TLV(5,bytes.fromhex('03 01 01 02 04 04 01 00 00 05 0B 02 03 F0 00'))
    bit6=TLV(5,bytes.fromhex('03 01 01 02 04 04 01 00 00 0A 0B 02 03 F0 01 01 40 00 01 00'))
    f={
      1:(b'X'+good[1:],{},1),
      2:(mutate_header(good,4,b'\x01\x00'),{},1),
      3:(good[:48]+bytes([good[48]^1])+good[49:],{},2),
      4:(mutate_header(good,6,pack('<H',3)),{},3),
      5:(mutate_header(good,16,pack('<Q',53)),{},5),
      6:(good[:-1]+bytes([good[-1]|1]),{},6),
      7:(encode_unchecked(plain((53,))),{},6),
      8:(encode_unchecked(plain((58,))),{},7),
      9:(bytes(unordered),{},8),
      10:(encode_unchecked(with_tlv(TLV(0,b''))),{},10),
      11:(encode_unchecked(with_tlv(nasal_tlv(2,1,46,1,2,2,0),(46,19),profile=2)),{},9),
      12:(encode_unchecked(plain((26,),features=(Feature(0,((1,3),)),))),{},10),
      13:(bytes(bad_archive),{},11),
      14:(encode_unchecked(plain(mode=2)),{},11),
      15:(encode(plain(features=(Feature(0,((2,1),)),))),{'target_features':set()},12),
      16:(good[:51],{},1),
      17:(encode_unchecked(with_tlv(TLV(3,bytes((1,0,0))+uleb(2**32)+uleb(1)+b'\x00\x00'))),{},8),
      18:(encode_unchecked(plain((63,))),{},9),
      19:(encode(with_tlv(ambiguous(),(0,))),{},12),
      20:(encode_unchecked(with_tlv(TLV(3,bytes.fromhex('01 01 04 02 04 00 00')),(25,25))),{},10),
      21:(encode_unchecked(with_tlv(TLV(9,b''))),{},9),
      22:(good,{'limits':Limits(tokens=0)},4)
    }
    return f,old,bit6

class CodecTests(unittest.TestCase):
    def test_all_statuses(self):
        f,_,_=fixtures()
        self.assertEqual(validate(encode(plain())),Status.OK)
        for status,(raw,kw,level) in f.items():
            with self.subTest(status=status):
                with self.assertRaises(CodecError) as cm: decode(raw,**kw)
                self.assertEqual((int(cm.exception.status),cm.exception.level),(status,level),str(cm.exception))
                self.assertEqual(validate(raw,**kw),status)
    def test_yama_twenty_all_nasals(self):
        pairs=set()
        for s in range(25):
            if s%5==4:
                with self.assertRaises(CodecError): yama_coordinates(s)
                continue
            pairs.add(yama_coordinates(s))
            for n in sorted(NAPS):
                with self.subTest(stop=s,nasal=n):
                    d=with_tlv(nasal_tlv(1,1,s,1,4,1,1),(s,n),profile=4)
                    raw=encode(d)
                    self.assertEqual(decode(raw),d)
                    self.assertEqual(encode(decode(raw)),raw)
        self.assertEqual(pairs,{(v,c) for v in range(5) for c in range(1,5)})
    def test_nasikya(self):
        for n in sorted(NAPS):
            d=with_tlv(nasal_tlv(2,1,46,1,4,2,1),(46,n),profile=4)
            self.assertEqual(validate(encode_unchecked(d)),0 if n in (14,19,24) else 11)
        for profile,status in ((2,11),(3,14)):
            d=with_tlv(nasal_tlv(2,1,46,1,profile,2,0),(46,19),profile=profile)
            self.assertEqual(validate(encode_unchecked(d)),status)
        self.assertEqual(validate(encode_unchecked(with_tlv(nasal_tlv(1,2,0,1,4,1,1),(0,19),profile=4))),11)
        self.assertEqual(validate(encode_unchecked(with_tlv(nasal_tlv(1,1,4,1,4,1,1),(4,19),profile=4))),11)
        self.assertEqual(validate(encode_unchecked(with_tlv(nasal_tlv(1,1,0,2,4,1,1),(0,54,19),profile=4))),11)
    def test_nested_ambiguity_precedence(self):
        _,old,bit6=fixtures()
        for t in (old,bit6):
            self.assertEqual(validate(encode_unchecked(with_tlv(t,(0,)))),18)
        cands=(candidate(4,(0,19),()),candidate(11,(0,19),(Feature(0,tlvs=(nasal_tlv(1,1,0,1,11,4,1),)),)))
        tlv=ambiguity(3,2,1,cands)
        d=with_tlv(tlv,(0,19))
        raw=encode(d)
        self.assertEqual(validate(raw),19)
        self.assertEqual(decode(raw,require_unique=False),d)
        self.assertEqual(encode(decode(raw,require_unique=False)),raw)
        # Reject unsupported mandatory nested extension before unresolved policy.
        nested=candidate(11,(0,19),(Feature(0,tlvs=(TLV(9,b''),)),))
        self.assertEqual(validate(encode_unchecked(with_tlv(ambiguity(3,2,1,(cands[0],nested)),(0,19)))),21)
    def test_multifault(self):
        good=encode(plain())
        f,_,_=fixtures()
        cases=[
            (b'X'+good[1:20],16),
            (mutate_header(f[1][0],4,b'\x01\x00'),1),
            (bytes(bytearray(f[4][0])[:48])+b'\x00'*4,3),
            (mutate_header(f[6][0],16,pack('<Q',53)),5),
            (encode_unchecked(plain((58,)))[:-1]+bytes([pack_tokens((58,))[0]|1]),6),
            (encode_unchecked(plain((58,53))),7),
            (encode_unchecked(plain((63,),features=(Feature(0,tlvs=(TLV(0,b''),)),))),18),
            (encode_unchecked(plain((25,63),features=(Feature(0,tlvs=(ambiguous(),)),))),18),
            (encode_unchecked(plain((25,63),features=(Feature(0,tlvs=(TLV(3,bytes.fromhex('01 00 00 02 04 00 00')),)),))),18),
        ]
        for raw,status in cases:
            with self.subTest(status=status): self.assertEqual(validate(raw),status)
    def test_pack_goldens(self):
        self.assertEqual(crc32c(b'123456789'),0xE3069283)
        for seq,h in (((0,25,24,25),'019619'),((0,25,24),'019600'),((45,25,47,39,26,48),'b59be76b00')):
            self.assertEqual(pack_tokens(seq).hex(),h)
            self.assertEqual(unpack_tokens(bytes.fromhex(h),len(seq)),seq)
        for n in range(9):
            for s in range(64):
                seq=(s,)*n
                self.assertEqual(unpack_tokens(pack_tokens(seq),n),seq)
        for seq in ((),(0,),(0,25),(0,25,24),(0,25,24,25)):
            self.assertEqual(decode_standalone(encode_standalone(seq)),seq)
        self.assertEqual(encode_standalone((45,25,47,39,26,48)).hex(),'b59be76b0d40')
    def test_uleb(self):
        for n in (0,1,127,128,16383,16384,2**32-1,MAX64):
            r=Reader(uleb(n)); self.assertEqual(r.var(),n); r.done()
        for data,status in ((b'\x80',16),(b'\x80\x00',20),(b'\xff'*10,17)):
            with self.assertRaises(CodecError) as cm: Reader(data).var()
            self.assertEqual(cm.exception.status,status)
    def test_timing_pitch(self):
        ranga=bytes.fromhex('02 00 20 02 01 00 03 01 01 01 03 01 02 04 01 02')
        self.assertEqual(validate(encode(with_tlv(TLV(3,ranga)))),0)
        for h,status in (('02 00 00 02 01 00 00',18),('02 00 20 02 01 00 03 01 01 01 03 01 04 04 01 04',20)):
            self.assertEqual(validate(encode_unchecked(with_tlv(TLV(3,bytes.fromhex(h))))),status)
        for prof,status in ((127,0),(4,14)):
            p=TLV(7,bytes((prof,2,0,0,0xff,1)))
            self.assertEqual(validate(encode_unchecked(with_tlv(p))),status)
    def test_archive_and_optional_roundtrip(self):
        for original in (b'',b'\x00\xff\x80', 'नासिक्य'.encode()):
            d=plain((57,),mode=1,profile=4,source=original,source_map=((0,1,0,len(original)),)) if original else plain((),mode=1,profile=4,source=original)
            raw=encode(d); self.assertEqual(decode(raw),d); self.assertEqual(encode(decode(raw)),raw)
        d=with_tlv(TLV(8,b'\xff\x00')); self.assertEqual(decode(encode(d)),d)
        self.assertEqual(validate(encode(d),target_features=set()),15)
        self.assertEqual(validate(encode_unchecked(plain((57,),mode=1,profile=4,source=b'x'))),18)
    def test_seeded_roundtrip_and_truncation(self):
        rng=random.Random(8675309)
        legal=list(range(53))+[54,55,56]
        for _ in range(256):
            d=plain(tuple(rng.choice(legal) for _ in range(rng.randrange(65))))
            raw=encode(d); self.assertEqual(decode(raw),d); self.assertEqual(encode(decode(raw)),raw)
        raw=encode(with_tlv(nasal_tlv(1,1,2,1,4,1,1),(2,19),profile=4))
        for n in range(len(raw)): self.assertNotEqual(validate(raw[:n]),0)
        # Mutation smoke: every byte, every bit. A valid mutation is allowed.
        for i in range(len(raw)):
            for bit in range(8):
                b=bytearray(raw); b[i]^=1<<bit
                self.assertIn(validate(bytes(b)),Status)
    def test_declared_input_bounds(self):
        self.assertEqual(validate(encode(plain()),limits=Limits(bytes=1)),22)
        d=with_tlv(ambiguity(3,1,1,(candidate(0,(0,)),candidate(0,(2,)))),(0,))
        self.assertEqual(validate(encode(d),limits=Limits(depth=0)),22)
        self.assertEqual(validate(encode(d),limits=Limits(candidates=1)),22)

def write_vectors():
    f,old,bit6=fixtures()
    rows=[]
    for status,(raw,kw,level) in sorted(f.items()):
        desc={'require_unique':True} if status==19 else {}
        if status==15: desc['target_features']=[]
        if status==22: desc['limits']={'tokens':0}
        rows.append(dict(status=status,name='ERR_'+Status(status).name,level=level,hex=raw.hex(),options=desc))
    obj={'revision':'v0.2-RC1','status_fixtures':rows,'yama_fixtures':[
        dict(origin=s,varga=s//5,yama_class=s%5+1,following_nasal=n,hex=encode(with_tlv(nasal_tlv(1,1,s,1,4,1,1),(s,n),profile=4)).hex())
        for s in range(25) if s%5!=4 for n in sorted(NAPS)]}
    Path('tests/golden_vectors.json').write_text(json.dumps(obj,indent=2)+'\n')
if __name__=='__main__':
    write_vectors()
    unittest.main(verbosity=2)
