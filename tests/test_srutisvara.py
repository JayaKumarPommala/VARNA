import unittest
from fractions import Fraction
from hashlib import sha256
from reference.codec import Document, Feature, encode, decode, CodecError
from reference.adapters import ingest
from vrc_engine import realize, realize_bundle, articulation, compare_aligned, Observation
from vrc_engine.srutisvara import PAUSES, NAME

def raw(ts, features=(), profile=4):
    return encode(Document(tuple(ts),tuple(features),profile=profile))

def tp(ts, **kwargs): return realize(raw(ts),profile='taittiriya',**kwargs)

class Srutisvara(unittest.TestCase):
    def test_inventory(self):
        for t in range(53):
            a=articulation(t); self.assertTrue(a.place); self.assertTrue(a.manner)
        for i in range(5):
            for j in range(5):
                a=articulation(5*i+j)
                self.assertEqual(a.voiced,j>=2)
                self.assertEqual(a.aspirated,None if j==4 else j in (1,3))
                self.assertEqual(a.nasal,j==4)
        for t in (-1,53,64,True):
            with self.assertRaises(ValueError): articulation(t)

    def test_exact_quantities(self):
        f=raw([25,26,27,28,29,30,31,32,33,34,35,36,37,38,47,48,0],
              (Feature(0,((1,3),)),))
        a=realize(f,profile='taittiriya')
        self.assertEqual([s.matra for s in a.segments],
            list(map(Fraction,[3,2,1,2,1,2,1,2,1,2,2,2,2,2,1,.5,.5])))
        self.assertEqual(a.source_sha256,sha256(f).hexdigest())
        self.assertFalse(a.certified)
        self.assertEqual(f,raw([25,26,27,28,29,30,31,32,33,34,35,36,37,38,47,48,0],(Feature(0,((1,3),)),)))

    def test_pause_hierarchy(self):
        self.assertEqual(PAUSES,{'rg':Fraction(3),'pada':Fraction(2),'vivrtti':Fraction(1),'same-pada-vivrtti':Fraction(1,2)})
        for kind in ('rg','pada'):
            p=tp([25,56,26],pause_at={1:kind})
            self.assertEqual(p.events[0].matra,PAUSES[kind])
        for tokens,pos,kind in [([25,54,26],1,'vivrtti'),([25,26],1,'same-pada-vivrtti')]:
            p=tp(tokens,pause_at={pos:kind})
            self.assertEqual(p.events[0].matra,PAUSES[kind])
        with self.assertRaises(ValueError): tp([25,0,25],pause_at={1:'rg'})
        with self.assertRaises(ValueError): tp([25,0,25],pause_at={1:'vivrtti'})
        with self.assertRaises(ValueError): tp([25,54,26],connected_words=[1],pause_at={1:'pada'})

    def test_accent_and_pracaya(self):
        ts=[25,0,25,0,25,0,25,0,25]
        fs=tuple(Feature(i,((0,v),)) for i,v in zip(range(0,9,2),(1,2,2,2,1)))
        r=realize(raw(ts,fs),profile='taittiriya',accent_basis='lexical')
        self.assertEqual([s.accent for s in r.segments if s.native_id==25],
                         ['udatta','dependent-svarita','pracaya','anudatta','udatta'])
        f=raw([25,25,25],(Feature(0,((0,1),)),Feature(1,((0,2),)),Feature(2,((0,1),))))
        r=realize(f,profile='taittiriya',accent_basis='lexical')
        self.assertEqual(r.segments[1].accent,'anudatta')
        x=ingest('अ॑ अ॒','devanagari',profile=4,notation='rigvedic-bars')
        self.assertEqual(realize_bundle(x,profile='taittiriya').segments[0].accent,'surface-svarita')
        with self.assertRaises(ValueError): realize_bundle(x,profile='taittiriya',accent_basis='lexical')

    def test_svarabhakti_gate(self):
        # Original Taittirīya Saṃhitā 1.3.14.1 (VedaVMS 5.2 example):
        # agnir.hotā, surface excerpt, no synthetic accent assignment.
        f=ingest('अग्निर्होता','devanagari',profile=4).wire
        r=realize(f,profile='taittiriya')
        self.assertEqual([(e.kind,e.value) for e in r.events],[('svarabhakti','r-vocalic-transition')])
        self.assertIsNone(r.events[0].matra)
        for s in (43,44,45,46):
            p=tp([25,40,s,0,25],patha='krama')
            self.assertEqual(p.events[0].kind,'exception')
            p=tp([25,40,s,2,25],patha='krama')
            self.assertEqual(p.events[0].kind,'svarabhakti')
        self.assertFalse(tp([25,41,43,25]).events)
        self.assertEqual(tp([25,41,43,25],vedavms=True).events[0].kind,'svarabhakti')
        self.assertFalse(tp([25,40,54,46,25]).events)
        self.assertEqual(tp([25,40,54,46,25],connected_words=[2]).events[0].kind,'svarabhakti')

    def test_nasal_and_teacher_alternatives(self):
        for t in range(25):
            p=tp([25,24,54,t,25],connected_words=[2])
            self.assertEqual(p.events[0].value,str(t//5*5+4))
            self.assertEqual(p.segments[1].native_id,24)
            self.assertFalse(tp([25,24,54,t,25]).events)
        for t in (39,42):
            p=tp([25,24,54,t,25],connected_words=[2])
            self.assertFalse(p.events)
            self.assertTrue(any('5.30' in msg for _,msg in p.unresolved))
            p=tp([25,24,54,t,25],connected_words=[2],nasal_glides='assimilation')
            self.assertEqual(p.events[0].value,str(t))
            p=tp([25,24,54,t,25],connected_words=[2],nasal_glides='retain')
            self.assertFalse(p.events)
        self.assertFalse(tp([25,24,54,40,25],connected_words=[2]).events)
        self.assertEqual(tp([25,47,45,25],vedavms=True).events[0].value,'gm')
        self.assertEqual(tp([25,47,45,15,25],vedavms=True).events[0].value,'gg')
        self.assertFalse(tp([25,47,45,25]).events)

    def test_visarga_and_classical_fixture(self):
        for t in (0,1,20,21,43,44,45):
            r=tp([25,48,t,25]); self.assertEqual(r.events[0].kind,'visarga')
            self.assertEqual(r.segments[1].native_id,48)
            verified=tp([25,48,t,25],visarga_clear=[1])
            self.assertEqual(verified.events[0].value,str({0:49,1:49,20:50,21:50,43:43,44:44,45:45}[t]))
        self.assertEqual(tp([25,48,0,44,25],visarga_clear=[1]).events[0].value,'retain-visarga-before-kṣ')
        verse=('नित्यो नैमित्तिकश्चैव तथा प्राकृतिको लयः',
               'आत्यन्तिकश्च कथितः कालस्य गतिरीदृशी')
        for text in verse:
            b=ingest(text,'devanagari')
            conn=[i for i,t in enumerate(decode(b.wire).tokens) if t==54]
            p=realize_bundle(b,profile='classical',connected_words=conn)
            self.assertTrue(all(s.accent in ('not-vedic','not-applicable') for s in p.segments))
            self.assertEqual(sum(s.native_id in range(25,39) for s in p.segments),16)
            self.assertFalse(p.events); self.assertTrue(p.timing_complete)
        with self.assertRaises(ValueError): realize(b.wire,profile='classical',vedavms=True)
        with self.assertRaises(CodecError): realize(b.wire,profile='taittiriya')
        with self.assertRaises(CodecError): realize(raw([25],profile=1),profile='classical')

    def test_alignment(self):
        f=raw([25,26,25],profile=0)
        p=realize(f,profile='classical')
        obs=[Observation(0,25,0,100,170,'central',True),
             Observation(1,26,100,300,170,'central',True),
             Observation(2,25,300,400,170,'central',True)]
        kw=dict(source_sha256=sha256(f).hexdigest(),recording_sha256='a'*64,
                duration_ms=400,witness='synthetic QA, not reciter')
        a=compare_aligned(p,obs,**kw)
        self.assertEqual(a['matra_estimate_ms'],100)
        self.assertEqual(a['sama_median_absolute_relative_error'],0)
        self.assertEqual(a['varna_place_matches'],3)
        self.assertEqual(a['bala_feature_matches'],3); self.assertFalse(a['certified'])
        b=compare_aligned(p,obs[:1],**kw)
        self.assertIsNone(b['sama_median_absolute_relative_error'])
        for bad in ([obs[1],obs[0]], [Observation(0,26,0,100)], [Observation(0,25,0,401)]):
            with self.assertRaises(ValueError): compare_aligned(p,bad,**kw)
        with self.assertRaises(ValueError): compare_aligned(p,obs,**dict(kw,source_sha256='bad'))

    def test_input_gates(self):
        for value in (float('nan'),float('inf'),0,-1,True):
            with self.assertRaises(ValueError): tp([25],base_matra_ms=value)
        with self.assertRaises(ValueError): tp([25,54,25],connected_words=[0])
        with self.assertRaises(ValueError): tp([25,54,25],connected_words=[1],patha='pada')
        self.assertEqual(NAME,'Śrutisvara (श्रुतिस्वर)')

    def test_full_native_pair_isolation(self):
        # 53×53 surface pairs in each profile. No overlay may rewrite the
        # canonical source, create a physical phone ID, or certify a rendering.
        for a in range(53):
            for b in range(53):
                for profile, name in ((4,'taittiriya'),(0,'classical')):
                    f=raw([25,a,b,25],profile=profile)
                    r=realize(f,profile=name)
                    self.assertEqual([x.native_id for x in r.segments],[25,a,b,25])
                    self.assertEqual(r.source_sha256,sha256(f).hexdigest())
                    self.assertFalse(r.certified)
                    if name=='classical':
                        self.assertFalse(r.events)
                    if name=='taittiriya':
                        if a==40 and b in (43,44,45,46):
                            self.assertTrue(any(x.kind=='svarabhakti' for x in r.events))
                        if a==47:
                            self.assertFalse(any(x.kind=='nasal' for x in r.events))
