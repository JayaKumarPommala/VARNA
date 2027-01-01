"""Regression and adversarial VRC tests; no scholarly rule expansion."""
import io
import json
import logging
import random
import unittest
from dataclasses import replace
from unittest.mock import patch
from reference.codec import (CodecError, Document, Feature, TLV, encode, decode,
                             accent_state_tlv)
from reference.adapters import ingest
from vrc_engine import *
from vrc_engine.variants import WITNESSES, WORDS

def frame(tokens,profile=4,features=()):
    return encode(Document(tuple(tokens),tuple(features),profile=profile))

class DiagnosticsTests(unittest.TestCase):
    def setUp(self):
        self.stream=io.StringIO(); self.handler=logging.StreamHandler(self.stream)
        self.handler.setFormatter(JSONFormatter())
        self.old=LOGGER.level; LOGGER.setLevel(logging.DEBUG); LOGGER.addHandler(self.handler)
        self.addCleanup(LOGGER.removeHandler,self.handler); self.addCleanup(LOGGER.setLevel,self.old)

    def rows(self):
        return [json.loads(line) for line in self.stream.getvalue().splitlines()]

    def test_correlated_events_and_privacy(self):
        x,y=frame([25]),frame([27])
        plan,rows=audit_schedule([x,y],'jata',eligible_edges={(0,1)})
        self.assertEqual([x.blocked_status for x in rows],[None,19,None])
        events=self.rows()
        self.assertEqual(len(set(r['trace_id'] for r in events)),1)
        summary=next(r for r in events if r['event']=='boundary_summary')
        self.assertEqual((summary['boundaries'],summary['distinct_edges'],summary['blocked']),(3,2,{'19':1}))
        self.assertTrue(any(r['event']=='join_candidate' for r in events))
        self.assertNotIn(x.hex(),self.stream.getvalue())
        self.assertNotIn(y.hex(),self.stream.getvalue())

    def test_invalid_rejected_unexpected(self):
        with self.assertRaises(CodecError): word_spans(b'private-frame')
        with self.assertRaises(ValueError): schedule('private-method',4)
        with patch('vrc_engine.recitation.decode',side_effect=RuntimeError('private-secret')):
            with self.assertRaises(RuntimeError): word_spans(b'private-frame')
        events=self.rows()
        rejected=next(r for r in events if r['event']=='rejected')
        self.assertEqual((rejected['status'],rejected['validation_level']),(16,1))
        self.assertTrue(any(r['event']=='invalid_input' for r in events))
        self.assertTrue(any(r['event']=='unexpected_error' and r['level']=='ERROR' for r in events))
        self.assertNotIn('private-',self.stream.getvalue())
        self.assertEqual(len({r['trace_id'] for r in events}),3)

    def test_nonthrowing_mismatch(self):
        p=schedule('krama',3)
        self.assertFalse(verify_order(p,((0,1),))[0])
        a,b=frame([25],features=(Feature(0,((0,1),(3,1))),)),frame([25],features=(Feature(0,((0,1),(3,2))),))
        self.assertEqual(compare_accents(a,b),((0,'mismatch'),))
        self.assertTrue(any(r['event']=='order_mismatch' for r in self.rows()))
        self.assertTrue(any(r['event']=='accent_mismatch' for r in self.rows()))

class DeepRegression(unittest.TestCase):
    def test_strict_positions_and_witness_events(self):
        raw=frame([25,54,27])
        for index in (-1,2,True,1.0):
            with self.assertRaises(IndexError): packed_word(raw,index)
        p=schedule('pada',2)
        for positions in (((False,),(True,)),((0.0,),(1.0,))):
            self.assertFalse(verify_order(p,positions)[0])
        raw=ingest(' '.join(WORDS),'devanagari',profile=1).wire
        for k in WITNESSES:
            p=witness_plan(raw,k)
            self.assertFalse(verify_events(p,p.events+(Event('words',(0,)),)))
            for i,e in enumerate(p.events):
                if e.positions:
                    altered=replace(e,positions=tuple(float(n) for n in e.positions))
                    self.assertFalse(verify_events(p,p.events[:i]+(altered,)+p.events[i+1:]))

    def test_pitch_kampa_and_notation(self):
        def a(fields=(),tlvs=()):
            return frame([25],1,(Feature(0,fields,tlvs),))
        for bit,values in ((3,(1,2)),(5,(0,1,2,3))):
            for x in values:
                for y in values:
                    self.assertEqual(compare_accents(a(((0,1),(bit,x))),a(((0,1),(bit,y))))[0][1],'match' if x==y else 'mismatch')
            self.assertEqual(compare_accents(a(((0,1),)),a(((0,1),(bit,values[0]))))[0][1],'mismatch')
        bars=ingest('अ॑','devanagari',notation='rigvedic-bars',profile=1)
        self.assertEqual(compare_bundles(bars,bars),((0,'match'),))
        forged=replace(bars,notation='lexical')
        with self.assertRaises(ValueError): compare_bundles(forged,forged)

    def test_resource_and_edge_guards(self):
        raw=frame([25,54,27])
        with self.assertRaises(CodecError) as e: plan_frame(raw,'jata',max_projected_tokens=5)
        self.assertEqual(e.exception.status,22)
        x,y=frame([25]),frame([27])
        for kw in ({'max_input_tokens':1},{'max_projected_tokens':5}):
            with self.assertRaises(CodecError) as e: audit_schedule([x,y],'jata',**kw)
            self.assertEqual(e.exception.status,22)
        for edge in ((0,2),(False,1),(0,),(-1,1),(0,1.0)):
            with self.assertRaises(ValueError): audit_schedule([x,y],'jata',eligible_edges=[edge])
        with patch('vrc_engine.engine._document', wraps=__import__('vrc_engine.recitation',fromlist=['_document'])._document) as validate:
            plan,rows=audit_schedule([x,y],'jata',eligible_edges=[(0,1)])
            self.assertEqual(validate.call_count,2)
        self.assertIs(rows[0].projection,rows[2].projection)

    def test_explicit_enums(self):
        for v in (True,False,1.0,4,-1,None):
            with self.assertRaises(ValueError): project_sakala_ekibhava(v,1,eligibility='attested-clear',basis='lexical')
        with self.assertRaises(ValueError): project_join(frame([25]),frame([27]),accent_basis='typo')
