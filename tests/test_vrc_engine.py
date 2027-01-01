import unittest
from reference.codec import Document, Feature, CodecError, encode
from reference.adapters import ingest
from vrc_engine import (schedule, project_join, project_sakala_ekibhava, compare_bundles,
                        witness_plan, verify_events, audit_schedule, Event)
from vrc_engine.variants import WORDS, WITNESSES
from integration.varna_recitation import schedule as legacy_schedule

def frame(tokens,profile=4,fields=()):
    return encode(Document(tuple(tokens),tuple(fields),profile=profile))
def join(a,b,**kw):
    return project_join(frame([a]),frame([b]),eligibility='attested-clear',**kw)

class VRCTests(unittest.TestCase):
    def test_legacy(self):
        self.assertIs(schedule,legacy_schedule)

    def test_scoped_join(self):
        for family in ((25,26),(27,28),(29,30)):
            for a in family:
                for b in family:
                    self.assertEqual(join(a,b).projected,(family[1],))
        for a in (25,26):
            for b,v in ((27,35),(28,35),(29,37),(30,37),(35,36),(36,36),(37,38),(38,38)):
                self.assertEqual(join(a,b).projected,(v,))
        for b in (31,33):
            with self.assertRaises(CodecError) as e: join(25,b)
            self.assertEqual(e.exception.status,14)
        for profile in (1,2,3,5,6,7,8,9,10,11,12,128):
            with self.assertRaises(CodecError) as e:
                project_join(frame([25],profile),frame([27],profile),eligibility='attested-clear')
            self.assertEqual(e.exception.status,14)

    def test_blocked_unknown(self):
        with self.assertRaises(CodecError) as e: project_join(frame([25]),frame([27]))
        self.assertEqual(e.exception.status,19)
        with self.assertRaises(CodecError) as e:
            project_join(frame([25],fields=(Feature(0,((1,3),)),)),frame([27]),eligibility='attested-clear')
        self.assertEqual(e.exception.status,19)

    def test_accent(self):
        for a,b in ((1,1),(1,2),(2,1)):
            x,y=frame([25],fields=(Feature(0,((0,a),)),)),frame([27],fields=(Feature(0,((0,b),)),))
            self.assertIsNone(project_join(x,y,eligibility='attested-clear').accent)
            self.assertEqual(project_join(x,y,eligibility='attested-clear',accent_basis='lexical').accent,1)
            self.assertEqual(project_sakala_ekibhava(a,b,eligibility='attested-clear',basis='lexical'),1)
        self.assertIsNone(project_sakala_ekibhava(0,1,eligibility='attested-clear',basis='lexical'))
        with self.assertRaises(CodecError): project_sakala_ekibhava(1,2)
        x=ingest('अ','devanagari',profile=1)
        y=ingest('अ','devanagari',notation='rigvedic-bars',profile=1)
        with self.assertRaises(CodecError): compare_bundles(x,y)

    def test_witnesses(self):
        raw=ingest(' '.join(WORDS),'devanagari',profile=1).wire
        for k in WITNESSES:
            plan=witness_plan(raw,k)
            self.assertFalse(plan.certified)
            self.assertTrue(verify_events(plan,plan.events))
            self.assertFalse(verify_events(plan,plan.events[:-1]))
            self.assertEqual({i for e in plan.events for i in e.positions},set(range(8)))
        p=witness_plan(raw,'puspamala-rv-1.1.1')
        self.assertEqual(sum(e.kind=='iti-pause' for e in p.events),6)
        self.assertEqual(sum(e.kind=='parigraha' for e in p.events),3)
        p=witness_plan(raw,'kramamala-rv-1.1.1')
        self.assertEqual(p.events[-1],Event('words',(7,6)))
        with self.assertRaises(CodecError): witness_plan(frame([25],1),'kramamala-rv-1.1.1')

    def test_forward_reverse_are_independent(self):
        padas=frame([25]),frame([27])
        before=tuple(map(bytes,padas))
        plan,rows=audit_schedule(padas,'jata',eligible_edges={(0,1)})
        self.assertEqual([r.blocked_status for r in rows],[None,19,None])
        self.assertEqual(rows[0].projection.projected,(35,))
        self.assertEqual(before,padas)

    def test_attested_taittiriya_join(self):
        from vrc_engine import compare_join_witness
        # TS 1.1.1: independently displayed pada and saṃhitā texts.
        def dev(s): return ingest(s,'devanagari',profile=4).wire
        x,y=dev('त्वा'),dev('ऊर्जे')
        result=project_join(x,y,eligibility='attested-clear')
        self.assertTrue(compare_join_witness(result,dev('त्वोर्जे')))
        self.assertFalse(compare_join_witness(result,dev('त्वार्जे')))
        self.assertIsNone(result.accent)
