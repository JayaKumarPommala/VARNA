"""RC2 mandatory metadata; no unaudited positive phonetic rule."""
import unittest
from reference.codec import *
from tests.test_codec import plain
def vectors():
    def vec(name,tokens,idx,tlvs,status,level,profile=1,fields=()):
        return name,Document(tuple(tokens),(Feature(idx,fields,tuple(tlvs)),),profile=profile),status,level
    for origin,flags,status,level in ((0,0,0,0),(1,0,0,0),(2,0,0,0),(1,1,0,0),(1,2,0,0),(2,1,20,10),(3,0,10,10),(1,4,10,10)):
        yield vec(f'origin-{origin}-{flags}',(25,0,19),1,[origin_tlv(origin,flags,'VP IV.101')],status,level)
    yield vec('origin-invalid-utf8',(0,),0,[TLV(13,b'\x01\x00\x01\xff')],20,10)
    yield vec('origin-truncated',(0,),0,[TLV(13,b'\x01\x00\x02x')],16,8)
    yield vec('origin-wrong-anchor',(25,),0,[origin_tlv(1)],11,9)
    yield vec('origin-duplicate',(0,),0,[origin_tlv(0),origin_tlv(1)],20,10)
    yield vec('origin-no-school',(0,),0,[origin_tlv(1,1)],14,11,0)
    for school in (2,3):
        for label,tokens,index,flags,origin,status,level in (
            ('rukma',(40,29,0,24,25),2,1,1,14,11),
            ('bare',(0,19),0,1,1,11,9),
            ('tmanya',(15,24,25,19,39,26),0,0,1,11,9),
            ('postspirant',(25,0,19),1,3,1,11,9),
            ('spirant',(25,0,19),1,0,2,11,9)):
            n=nasal_tlv(1,3,tokens[index],1,school,6,1)
            yield vec(f'{school}-{label}',tokens,index,[n,origin_tlv(origin,flags)],status,level,school)
    for origin,s,l in ((1,14,11),(2,11,9),(0,14,11)):
        yield vec(f'shak-origin-{origin}',(0,19),0,[nasal_tlv(1,1,0,1,1,0,1),origin_tlv(origin)],s,l)
    for mark in range(6):
        for rec in range(4):
            for svara in (0,1,2,3):
                if mark>4 or rec>2:s,l=10,10
                elif (mark==4 and not svara) or (mark in (1,2,3) and svara):s,l=20,10
                else:s,l=0,0
                yield vec(f'accent-{mark}-{rec}-{svara}',(25,),0,[accent_state_tlv(mark,rec)],s,l,1,((0,svara),) if svara else ())
    yield vec('accent-invalid-anchor',(0,),0,[accent_state_tlv(1)],11,9)
    yield vec('accent-duplicate',(25,),0,[accent_state_tlv(1),accent_state_tlv(2)],20,10)
    yield vec('accent-truncated',(25,),0,[TLV(15,b'\x01')],16,8)
    for rank in range(8):
        for movement in (0,1):
            status,level=(0,0) if rank<=6 and movement==0 else (11,9)
            yield vec(f'narada-{rank}-{movement}',(25,),0,[TLV(7,uleb(129)+bytes((1,rank,movement)))],status,level)
    for profile in range(1,9):
        yield vec(f'unbound-pitch-{profile}',(25,),0,[TLV(7,bytes((profile,1,0,0)))],14,11)
    yield vec('unknown-origin-blocking-ambiguity',(0,),0,[ambiguity(3,1,1,()),origin_tlv(0)],19,12)
    for profile in (5,6,7,8,9,10,12):
        yield f'archive-identity-{profile}',Document((25,),mode=1,profile=profile,source=b'a'),0,0
        yield f'compute-identity-{profile}',Document((25,),profile=profile),14,11
        d=Document((0,19),(Feature(0,tlvs=(nasal_tlv(1,1,0,1,profile,1,1),)),),mode=1,profile=profile,source=b'kn')
        yield f'archive-no-inference-{profile}',d,14,11
class RC2Tests(unittest.TestCase):
    def test_vectors(self):
        for name,d,s,l in vectors():
            with self.subTest(name=name):
                raw=encode_unchecked(d)
                try:
                    self.assertEqual(decode(raw),d)
                    got=(0,0)
                except CodecError as e:got=(int(e.status),e.level)
                self.assertEqual(got,(s,l))
                if not s:self.assertEqual(encode(d),raw)
