"""Regression tests for the independent 8853960 implementation audit."""
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from dataclasses import replace
from reference.codec import *
from reference.adapters import ingest, Bundle
from compiled.binding import Native, build
from integration.bridge import SearchIndex
from vrc_engine.integrity import seal_frame, IntegrityError

class AuditHardening(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=TemporaryDirectory()
        path=Path(cls.tmp.name)/'native.so'
        build(path); cls.native=Native(path)
    @classmethod
    def tearDownClass(cls): cls.tmp.cleanup()
    def status(self,doc,status,level,**kw):
        raw=encode_unchecked(doc)
        self.assertEqual(self.native.validate(raw,**kw),(status,level))
        if status:
            with self.assertRaises(CodecError) as e: decode(raw,**kw)
            self.assertEqual((e.exception.status,e.exception.level),(status,level))
        else: self.assertEqual(decode(raw,**kw),doc)
    def test_native_overflow_and_order(self):
        for d,status,level in (
            (Document((25,),profile=2**64+4),17,4),
            (Document((25,),(Feature(0,((0,2**64+1),)),)),17,8),
            (Document((25,),(Feature(2**64,((0,1),)),)),17,4),
            (Document((25,),(Feature(0,((2,1),(0,1))),)),10,10),
            (Document((25,),(Feature(0,((0,1),(0,2))),)),10,10)):
            with self.subTest(d=d):
                self.assertEqual(self.native.encode(d),((status,level),None))
                with self.assertRaises(CodecError) as e: encode(d)
                self.assertEqual((e.exception.status,e.exception.level),(status,level))
    def test_conflicting_timing(self):
        a=TLV(3,bytes((2,0,32,1,1,0,0)))
        b=TLV(3,bytes((2,0,32,2,1,0,0)))
        self.status(Document((25,),(Feature(0,tlvs=(a,b)),)),20,10)
        self.status(Document((25,),(Feature(0,tlvs=(a,)),)),0,0)
    def test_duplicate_nasal_event(self):
        a,b=(nasal_tlv(1,1,0,1,4,1,p) for p in (0,1))
        self.status(Document((0,19),(Feature(0,tlvs=(a,b)),),profile=4),20,10)
        self.status(Document((0,19),(Feature(0,tlvs=(a,)),),profile=4),0,0)
    def test_source_map(self):
        base=Document((57,57),mode=1,profile=128,source=b'xy')
        for maps in (((0,0,0,1),(0,2,0,2)),((0,2,0,2),(1,1,1,1))):
            self.status(replace(base,source_map=maps),13,11)
        self.status(replace(base,source_map=((0,1,0,1),(1,1,1,1))),0,0)
        # NFD/other source clusters may share a byte extent; no token overlap.
        self.status(replace(base,source_map=((0,1,0,2),(1,1,0,2))),0,0)
    def test_cumulative_nested_tokens(self):
        a=candidate(0,(0,25,0))
        b=candidate(0,(1,25,0))
        d=Document((25,),(Feature(0,tlvs=(ambiguity(1,1,0,tuple(sorted((a,b)))),)),))
        self.status(d,22,8,limits=Limits(tokens=6))
        self.status(d,0,0,limits=Limits(tokens=7))
    def test_cumulative_tlvs(self):
        # Each record meets its local limit; combined mandatory+optional TLVs do not.
        records=tuple(Feature(i,tlvs=(TLV(2,b'a'),TLV(4,b'b'))) for i in range(2))
        self.status(Document((25,25),records),22,8,limits=Limits(records=3))
        self.status(Document((25,25),records),0,0,limits=Limits(records=4))
    def test_short_vowel_and_search(self):
        q=encode(Document((0,25)))
        ix=SearchIndex()
        try:
            for raw in ('कॆ','कॊ'):
                fresh=ingest(raw,'devanagari')
                self.assertEqual(fresh.document().tokens,(0,57))
                self.assertEqual(Bundle.from_bytes(fresh.to_bytes()).recover(),raw.encode())
                self.assertEqual(self.native.validate(fresh.wire,require_unique=False),(0,0))
                ix.add('new '+raw,fresh.wire)
                legacy=ingest(raw,'devanagari',_revision='adapter-rc1')
                self.assertEqual(legacy.document().tokens,(0,25,57))
                self.assertEqual(Bundle.from_bytes(legacy.to_bytes()).wire,legacy.wire)
                ix.add('old '+raw,legacy.wire)
            self.assertEqual(list(ix.find(q)),[])
            sid=ix.add('control',ingest('क','devanagari').wire)
            self.assertEqual(list(ix.find(q)),[(sid,0,2)])
        finally: ix.close()
    def test_profile_and_integrity(self):
        a=encode(Document((25,),profile=4)); b=encode(Document((25,),profile=11))
        key=bytes(range(32)); context=b'test-locus'
        ix=SearchIndex(require_receipt=True)
        try:
            with self.assertRaises(IntegrityError): ix.add('bad',a)
            with self.assertRaises(IntegrityError): ix.add('bad',b,receipt=seal_frame(a,key=key,context=context),key=key,context=context)
            sid=ix.add('a',a,receipt=seal_frame(a,key=key,context=context),key=key,context=context)
            ix.add('b',b,receipt=seal_frame(b,key=key,context=context),key=key,context=context)
            self.assertEqual(list(ix.find(a,exact_profile=True)),[(sid,0,1)])
            self.assertEqual(len(list(ix.find(a))),2)
        finally: ix.close()
    def test_scale(self):
        n=8000
        d=Document((57,)*n,mode=1,profile=128,source=b'x'*n,source_map=tuple((i,1,i,1) for i in range(n)))
        self.status(d,0,0)
