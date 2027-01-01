import unittest
from reference.codec import Document, Feature, CodecError, encode, decode, accent_state_tlv, pack_tokens
from reference.adapters import ingest
from integration.varna_recitation import (
    METHODS, METRES, schedule, plan_frame, packed_word, scan_pada, assess_metre,
    accent_inventory, compare_accents, word_spans, verify_order,
)

def frame(tokens, features=(), profile=1):
    return encode(Document(tuple(tokens),tuple(features),profile=profile))

def dev(s, notation='unresolved'):
    return ingest(s,'devanagari',notation=notation,profile=1).wire

class RecitationTests(unittest.TestCase):
    def test_first_windows(self):
        expected={
            'samhita':((0,1,2,3),),
            'pada':((0,),(1,),(2,),(3,)),
            'krama':((0,1),(1,2),(2,3)),
            'jata':((0,1),(1,0),(0,1),(1,2),(2,1),(1,2),(2,3),(3,2),(2,3)),
            'mala':((0,1),(1,0),(0,1),(1,2),(2,1),(1,2),(2,3),(3,2),(2,3)),
            'shikha':((0,1),(1,0),(0,1,2),(1,2),(2,1),(1,2,3)),
            'rekha':((0,1),(1,0),(0,1),(1,2,3),(3,2,1),(1,2)),
            'dhvaja':((0,1),(2,3),(1,2),(1,2),(2,3),(0,1)),
            'danda':((0,1),(1,0),(0,1),(1,2),(2,1,0),(0,1),(1,2),(2,3),(3,2,1,0)),
            'ratha':((0,1),(2,3),(1,0),(3,2)),
            'ghana':((0,1),(1,0),(0,1,2),(2,1,0),(0,1,2),
                     (1,2),(2,1),(1,2,3),(3,2,1),(1,2,3)),
        }
        for method in METHODS:
            with self.subTest(method=method):
                self.assertEqual(schedule(method,4).groups, expected[method])
        self.assertTrue(schedule('mala',4).pause_between_groups)
        self.assertFalse(schedule('jata',4).pause_between_groups)
        self.assertEqual(sum(map(len,schedule('ghana',3).groups)),13)

    def test_synthetic_matrix(self):
        for method in METHODS:
            for n in range(1,65):
                if method=='ratha' and (n<4 or n%2): continue
                p=schedule(method,n)
                self.assertEqual(p.covered,tuple(sorted({i for g in p.groups for i in g})))
                self.assertTrue(all(0<=i<n for g in p.groups for i in g))
                self.assertEqual(p.complete_coverage,len(p.covered)==n)
                self.assertFalse(p.certified)
                if method in ('samhita','pada','krama','jata','mala','dhvaja','danda','ratha') and n>=2:
                    self.assertTrue(p.complete_coverage)
        for tracks in (2,3,4):
            p=schedule('ratha',tracks*3,tracks=tracks)
            self.assertTrue(p.complete_coverage)
        self.assertFalse(schedule('rekha',9).complete_coverage)
        self.assertFalse(schedule('ghana',2).complete_coverage)

    def test_order_rejection(self):
        for m in METHODS:
            p=schedule(m,8)
            self.assertEqual(verify_order(p,p.groups),(True,None,'exact scheduled order'))
            self.assertFalse(verify_order(p,p.groups[:-1])[0])
            self.assertFalse(verify_order(p,p.groups+((0,),))[0])
            self.assertFalse(verify_order(p,((99,),)+p.groups[1:])[0])

    def test_source_word_projection(self):
        raw=dev('तत् सवितुः वरेण्यम्')
        before=bytes(raw); original=decode(raw)
        plan, groups=plan_frame(raw,'shikha')
        self.assertEqual(plan.groups,((0,1),(1,0),(0,1,2)))
        for g in groups:
            for (a,b),tokens in g: self.assertEqual(tokens,original.tokens[a:b])
        for i,(a,b) in enumerate(word_spans(raw)):
            self.assertEqual(packed_word(raw,i),(b-a,pack_tokens(original.tokens[a:b])))
        self.assertEqual(raw,before)

    def test_guards(self):
        for m,n in [('ratha',5),('ratha',2),('bad',4),('jata',0)]:
            with self.assertRaises(ValueError): schedule(m,n)
        with self.assertRaises(CodecError) as e: schedule('danda',100,max_positions=100)
        self.assertEqual(e.exception.status,22)
        for s in ('अ । इ',' अ','अ '):
            with self.assertRaises(ValueError): word_spans(dev(s))
        with self.assertRaises(CodecError): word_spans(dev('अ३'))

    def test_gayatri_and_parallel_restoration(self):
        padas=('तत्सवितुर्वरेण्यं','भर्गो देवस्य धीमहि','धियो यो नः प्रचोदयात्')
        original=tuple(map(dev,padas)); restored=(dev('तत्सवितुर्वरेणियं'),*original[1:])
        got=assess_metre(original,'gayatri')
        self.assertEqual(got['actual'],(7,8,8))
        self.assertEqual(got['count_variant'],'nicrt')
        self.assertFalse(got['shape_matches'])
        self.assertEqual(assess_metre(restored,'gayatri')['actual'],(8,8,8))
        self.assertTrue(assess_metre(restored,'gayatri')['shape_matches'])
        self.assertEqual(decode(original[0]).source,padas[0].encode())

    def test_metres_and_weights(self):
        for metre,shape in METRES.items():
            self.assertTrue(assess_metre([frame((25,)*n) for n in shape],metre)['shape_matches'])
        for tokens,weight in [((25,),'L'),((26,),'G'),((25,47),'G'),((25,48),'G'),
                              ((25,0,0,25),'GL'),((25,0,54,0,25),'GL'),((25,0,25),'LL'),
                              ((25,0),'G'),((25,54,25),'LL')]:
            self.assertEqual(''.join(x.weight for x in scan_pada(frame(tokens))),weight)
        s=scan_pada(frame((25,),(Feature(0,((1,3),)),)))
        self.assertEqual((len(s),s[0].weight,s[0].duration),(1,'P',3))
        with self.assertRaises(ValueError): scan_pada(frame((0,)))
        with self.assertRaises(ValueError): scan_pada(frame((25,56,25)))
        with self.assertRaises(CodecError): scan_pada(dev('अ३'))

    def test_accent_witness(self):
        # RV 3.62.10, two independently accessible digital displays; same printed
        # surface bars, not evidence that those displays are independent editions.
        s='तत्स॑वि॒तुर्वरे॑ण्यं॒ भर्गो॑ दे॒वस्य॑ धीमहि ।धियो॒ यो नः॑ प्रचो॒दया॑त् ॥'
        raw=dev(s,'rigvedic-bars'); rows=accent_inventory(raw)
        self.assertEqual(len(rows),23)
        self.assertGreater(sum(bool(x.svara) for x in rows),0)
        compare=compare_accents(raw,dev(s,'rigvedic-bars'))
        self.assertEqual(len(compare),23)
        self.assertEqual(sum(st=='match' for _,st in compare),sum(bool(x.svara) for x in rows))
        self.assertTrue(any(st=='unresolved' for _,st in compare))
        self.assertEqual(decode(raw).source,s.encode())
        altered=dev(s.replace('स॑','स॒',1),'rigvedic-bars')
        self.assertEqual(sum(st=='mismatch' for _,st in compare_accents(raw,altered)),1)

    def test_accent_states(self):
        for state in (0,1,2,3,4):
            fields=((0,1),) if state==4 else ()
            raw=frame((25,),(Feature(0,fields,(accent_state_tlv(state),)),))
            self.assertEqual(accent_inventory(raw)[0].mark,state)
            self.assertEqual(compare_accents(raw,raw)[0][1],'match' if state in (3,4) else 'unresolved')
        a=frame((25,), (Feature(0,((0,1),)),))
        b=frame((25,), (Feature(0,((0,2),)),))
        self.assertEqual(compare_accents(a,b),((0,'mismatch'),))
        with self.assertRaises(CodecError): compare_accents(a,frame((26,)))
        with self.assertRaises(CodecError): compare_accents(a,frame((25,),profile=2))
        with self.assertRaises(CodecError): compare_accents(a,frame((25,),profile=0))

if __name__=='__main__': unittest.main()
