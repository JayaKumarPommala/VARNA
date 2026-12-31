"""Gate 1 evidence coverage and current RC1 fail-closed checks; synthetic."""
import json
import unittest
from pathlib import Path
from reference.codec import Document, Feature, TLV, nasal_tlv, encode_unchecked, decode, validate, uleb, RULES, CodecError, pack_tokens, unpack_tokens, encode

class Gate1Tests(unittest.TestCase):
    def test_evidence_matrix(self):
        data=json.loads((Path(__file__).parents[1]/'docs/gate1-evidence.json').read_text())
        rows=data['rows']
        keys={'nasikya','yama_insert','yama_modify','yama_dvirvacana'}
        self.assertEqual(len(rows),52)
        self.assertEqual({(r['profile_id'],r['rule_key']) for r in rows},{(p,k) for p in (*range(1,13),128) for k in keys})
        self.assertEqual(sum(data['counts'].values()),52)
        for r in rows:
            p,k=r['profile_id'],r['rule_key']
            if r['ruling_state']!='NO_ASSERTION':
                self.assertTrue(r['primary_locator'])
                self.assertNotEqual(r['authority_tier'],'none')
            with self.subTest(profile=p,rule=k):
                kind=2 if k=='nasikya' else 1
                relation={'nasikya':1,'yama_insert':1,'yama_modify':2,'yama_dvirvacana':3}[k]
                origin=46 if kind==2 else 0
                rid={(4,'nasikya'):2,(4,'yama_insert'):1,(11,'yama_insert'):4,(11,'nasikya'):5}.get((p,k),0)
                if rid: self.assertIn(rid,RULES)
                doc=Document((origin,19),(Feature(0,tlvs=(nasal_tlv(kind,relation,origin,1,p,rid,1),)),),mode=1 if p==128 else 0,profile=p,source=b'opaque' if p==128 else None)
                want=0 if rid else 11 if (p,k)==(2,'nasikya') else 14
                self.assertEqual(int(validate(encode_unchecked(doc))),want)

    def test_profile_128(self):
        self.assertEqual(uleb(128),bytes.fromhex('80 01'))
        original='अ॒'.encode()
        doc=Document((25,),mode=1,profile=128,source=original)
        self.assertEqual(decode(encode_unchecked(doc)).source,original)
        self.assertEqual(int(validate(encode_unchecked(Document((25,),profile=128)))),14)
        for provenance in (0,1):
            t=nasal_tlv(2,1,46,1,128,0,provenance)
            self.assertEqual(t.payload,bytes.fromhex('02 01 2E 01 80 01 00')+bytes([provenance]))
            d=Document((46,19),(Feature(0,tlvs=(t,)),),mode=1,profile=128,source=original)
            self.assertEqual(int(validate(encode_unchecked(d))),14)
        bad=TLV(11,bytes.fromhex('02 01 2E 01 80'))
        d=Document((46,19),(Feature(0,tlvs=(bad,)),),mode=1,profile=128,source=original)
        self.assertEqual(int(validate(encode_unchecked(d))),16)

    def test_shaunaka_nasikya_rule5(self):
        # Conservative subset of CA I.4.9 commentary examples;
        # all 5 nasal targets × 3 relations × 3 provenance values.
        for n in (4,9,14,19,24):
            for relation in (1,2,3):
                for provenance in (0,1,2):
                    with self.subTest(n=n,relation=relation,provenance=provenance):
                        t=nasal_tlv(2,relation,46,1,11,5,provenance)
                        d=Document((46,n),(Feature(0,tlvs=(t,)),),profile=11)
                        raw=encode_unchecked(d)
                        want=0 if n in (14,19,24) and relation==1 else 11
                        self.assertEqual(int(validate(raw)),want)
                        if want==0: self.assertEqual(decode(raw),d)
        # Explicit boundary (ID 54) and wrong authority cannot be bypassed.
        t=nasal_tlv(2,1,46,2,11,5,1)
        d=Document((46,54,24),(Feature(0,tlvs=(t,)),),profile=11)
        self.assertEqual(int(validate(encode_unchecked(d))),11)
        for profile in (3,4,128):
            t=nasal_tlv(2,1,46,1,profile,5,1)
            d=Document((46,24),(Feature(0,tlvs=(t,)),),profile=profile,mode=1 if profile==128 else 0,source=b'opaque' if profile==128 else None)
            self.assertEqual(int(validate(encode_unchecked(d))),14)
        # Corpus-backed words, not full accented verses; explicit annotation.
        # AVŚ 1.19.4 brahma; AVŚ 9.6.46 aparāhṇaḥ.
        manifest=json.loads((Path(__file__).parent/'fixtures/attested/shaunaka_nasikya.json').read_text())
        for row in manifest['cases']:
            tokens,idx=tuple(row['tokens']),row['origin_index']
            t=nasal_tlv(2,1,46,1,11,5,1)
            d=Document(tokens,(Feature(idx,tlvs=(t,)),),profile=11)
            raw=encode_unchecked(d)
            self.assertEqual(int(validate(raw)),0)
            self.assertEqual(decode(raw),d)

    def test_shaunaka_rule5_golden_manifest(self):
        # Exact literals in the two separately labelled fixture suites.
        seen=set()
        for suite in ('attested','synthetic'):
            data=json.loads((Path(__file__).parent/'fixtures'/suite/'shaunaka_nasikya.json').read_text())
            self.assertEqual(data['authority_profile'],11)
            self.assertEqual(data['rule_id'],5)
            for row in data['cases']:
                with self.subTest(vector=row['id'],suite=suite):
                    self.assertNotIn(row['id'],seen)
                    seen.add(row['id'])
                    self.assertEqual('locator' in row,suite=='attested')
                    ids=tuple(row['tokens'])
                    primary=bytes.fromhex(row['primary_hex'])
                    self.assertEqual(row['padding_bits'],2*(len(ids)%4))
                    self.assertEqual(pack_tokens(ids),primary)
                    self.assertEqual(unpack_tokens(primary,len(ids)),ids)
                    self.assertEqual(row['provenance'],1)
                    t=nasal_tlv(2,1,46,row['following_index_delta'],11,5,row['provenance'])
                    self.assertEqual(uleb(t.type)+uleb(len(t.payload))+t.payload,bytes.fromhex(row['tlv_hex']))
                    d=Document(ids,(Feature(row['origin_index'],tlvs=(t,)),),profile=11)
                    raw=bytes.fromhex(row['frame_hex'])
                    self.assertEqual(encode_unchecked(d),raw)
                    self.assertEqual(int(validate(raw)),row['status'])
                    if row['status']==0:
                        self.assertEqual(decode(raw),d)
                        self.assertEqual(encode(d),raw)
                    else:
                        with self.assertRaises(CodecError) as error:
                            decode(raw)
                        self.assertEqual(int(error.exception.status),row['status'])
                        self.assertEqual(error.exception.level,row['level'])
                        with self.assertRaises(CodecError):
                            encode(d)
        self.assertEqual(seen,{f'TV-S5-0{i}' for i in range(1,7)})

    def test_dvirvacana_pending_manifest(self):
        # Candidate relation 3 is never accepted until a scoped registry rule exists.
        self.assertNotIn(0,RULES)
        self.assertNotIn(6,RULES)
        seen=set()
        for suite in ('attested','synthetic'):
            manifest=json.loads((Path(__file__).parent/'fixtures'/suite/'dvirvacana_pending.json').read_text())
            for row in manifest['cases']:
                with self.subTest(vector=row['id']):
                    self.assertNotIn(row['id'],seen)
                    seen.add(row['id'])
                    self.assertEqual('locator' in row,suite=='attested')
                    ids=tuple(row['tokens']); i=row['origin_index']
                    self.assertEqual(pack_tokens(ids),bytes.fromhex(row['primary_hex']))
                    self.assertEqual(row['padding_bits'],2*(len(ids)%4))
                    self.assertEqual(unpack_tokens(bytes.fromhex(row['primary_hex']),len(ids)),ids)
                    self.assertEqual(row['rule_id'],0)
                    t=nasal_tlv(1,3,ids[i],row['following_index_delta'],row['authority_profile'],0,1)
                    self.assertEqual(uleb(t.type)+uleb(len(t.payload))+t.payload,bytes.fromhex(row['tlv_hex']))
                    d=Document(ids,(Feature(i,tlvs=(t,)),),profile=row['authority_profile'])
                    raw=bytes.fromhex(row['frame_hex'])
                    self.assertEqual(encode_unchecked(d),raw)
                    self.assertEqual(int(validate(raw)),row['status'])
                    with self.assertRaises(CodecError) as error:
                        decode(raw)
                    self.assertEqual((int(error.exception.status),error.exception.level),(row['status'],row['level']))
                    with self.assertRaises(CodecError):
                        encode(d)
        self.assertEqual(seen,{f'TV-DV3-0{i}' for i in range(1,8)})
