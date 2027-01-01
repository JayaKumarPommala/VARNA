import io
import json
import logging
import unittest
from dataclasses import replace
from unittest.mock import patch

from reference.adapters import ingest
from reference.codec import CodecError, Document, Feature, encode, decode
from vrc_engine import (FrameReceipt, IntegrityError, seal_frame, verify_frame,
                        project_join, LOGGER, JSONFormatter, accent_inventory)

def frame(tokens, profile=4, sval=0):
    return encode(Document(tuple(tokens), (Feature(0, ((0, sval),)),) if sval else (), profile=profile))

class Integrity(unittest.TestCase):
    def test_every_bit_and_truncation(self):
        samples = [frame([25,54,27]), frame([25], sval=7),
                   ingest('तत्स॑वि॒तुर्वरे॑ण्यं','devanagari',notation='rigvedic-bars',profile=1).wire]
        valid_changes = 0
        for raw in samples:
            receipt = seal_frame(raw)
            self.assertIs(verify_frame(raw,receipt),raw)
            candidates = [raw[:n] for n in range(len(raw))] + [raw+b'\0']
            candidates += [raw[:i]+bytes([raw[i]^(1<<b)])+raw[i+1:] for i in range(len(raw)) for b in range(8)]
            for candidate in candidates:
                try: decode(candidate,require_unique=True)
                except CodecError: pass
                else: valid_changes += 1
                with self.assertRaises(IntegrityError): verify_frame(candidate,receipt)
        self.assertGreater(valid_changes,0)

    def test_hmac_and_context_no_downgrade(self):
        raw=frame([25]); other=frame([27]); key=bytes(range(32))
        receipt=seal_frame(raw,key=key,context=b'work:1:version:1')
        self.assertIs(verify_frame(raw,receipt,key=key,context=b'work:1:version:1'),raw)
        for r,k,c in ((receipt,None,b''),(receipt,b'x'*32,b'work:1:version:1'),
                      (receipt,key,b'work:2:version:1'),(replace(receipt,hmac_sha256=None),key,b'work:1:version:1'),
                      (replace(receipt,sha256=seal_frame(other).sha256),key,b'work:1:version:1')):
            with self.assertRaises(IntegrityError): verify_frame(raw,r,key=k,context=c)
        with self.assertRaises(IntegrityError): verify_frame(other,receipt,key=key,context=b'work:1:version:1')

    def test_reject_before_decoder_and_log(self):
        raw=frame([25]); receipt=seal_frame(raw); other=frame([27])
        stream=io.StringIO(); handler=logging.StreamHandler(stream); handler.setFormatter(JSONFormatter())
        old=LOGGER.level; LOGGER.setLevel(logging.DEBUG); LOGGER.addHandler(handler)
        try:
            with patch('vrc_engine.integrity.decode',side_effect=AssertionError('decoder called')):
                with self.assertRaises(IntegrityError): verify_frame(other,receipt)
            rows=[json.loads(x) for x in stream.getvalue().splitlines()]
            self.assertTrue(any(r['event']=='integrity_rejected' for r in rows))
            self.assertNotIn(receipt.sha256,stream.getvalue())
        finally: LOGGER.removeHandler(handler); LOGGER.setLevel(old)

    def test_archive_is_intact_but_not_semantically_resolved(self):
        raw=encode(Document((57,),mode=1,profile=128,source=b'?',source_map=((0,1,0,1),)))
        self.assertEqual(verify_frame(raw,seal_frame(raw)),raw)
        with self.assertRaises(CodecError) as e: accent_inventory(raw)
        self.assertEqual(e.exception.status,19)

    def test_bad_receipt_and_input(self):
        raw=frame([25]); receipt=seal_frame(raw)
        for bad in (replace(receipt,length=True),replace(receipt,length=-1),replace(receipt,sha256='g'*64),replace(receipt,sha256='A'*64)):
            with self.assertRaises(IntegrityError): verify_frame(raw,bad)
        with self.assertRaises(TypeError): verify_frame(bytearray(raw),receipt)
        with self.assertRaises(ValueError): seal_frame(raw,key=b'short')
        with self.assertRaises(ValueError): seal_frame(raw,context=b'unbound')
        with self.assertRaises(CodecError): seal_frame(b'bad')
        self.assertEqual(accent_inventory(verify_frame(raw,receipt)),accent_inventory(raw))

class ScholarlyExtension(unittest.TestCase):
    def test_tp_7_both_vowel_families(self):
        for a in (25,26):
            for b in (37,38):
                r=project_join(frame([a]),frame([b]),eligibility='attested-clear')
                self.assertEqual((r.projected,r.rule),((38,),'Taittirīya Prātiśākhya X.7'))
                for p in (1,2,3,11):
                    with self.assertRaises(CodecError) as e:
                        project_join(frame([a],p),frame([b],p),eligibility='attested-clear')
                    self.assertEqual(e.exception.status,14)

        # Whitney p.227 cites this commentary example; not a TS verse.
        from vrc_engine import compare_join_witness
        dev=lambda t:ingest(t,'devanagari',profile=4).wire
        r=project_join(dev('ब्रह्म'),dev('ओदनम्'),eligibility='attested-clear')
        self.assertTrue(compare_join_witness(r,dev('ब्रह्मौदनम्')))
        self.assertFalse(compare_join_witness(r,dev('ब्रह्मोदनम्')))

    def test_tp_12_nitya_only(self):
        for a,b in ((7,2),(2,7),(3,2),(11,2),(2,11),(0,7),(7,7)):
            for basis in ('lexical','rigvedic-bars','unresolved'):
                r=project_join(frame([25],sval=a),frame([27],sval=b),
                               eligibility='attested-clear',accent_basis=basis)
                self.assertEqual((r.accent,r.accent_subtype),(3,1) if basis=='lexical' and (a,b) in ((7,2),(2,7)) else (None,None))
