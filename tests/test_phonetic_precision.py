"""Explicit phonetic oracles, not merely adapter round trips.

Tables are written independently of the adapter lookup data. Synthetic minimal
pairs exercise the frozen IDs, not claims of lexical or Vedic attestation.
"""
import unittest
from reference.adapters import Bundle, ingest, render
from reference.codec import CodecError, Feature

# The ordering is the frozen published native inventory, not Unicode ordering.
DEV_C = 'क ख ग घ ङ च छ ज झ ञ ट ठ ड ढ ण त थ द ध न प फ ब भ म य र ल व श ष स ह'.split()
IAST_C = 'k kh g gh ṅ c ch j jh ñ ṭ ṭh ḍ ḍh ṇ t th d dh n p ph b bh m y r l v ś ṣ s h'.split()
SLP_C = 'k K g G N c C j J Y w W q Q R t T d D n p P b B m y r l v S z s h'.split()
C_IDS = (*range(25), *range(39,47))
DEV_V = 'अ आ इ ई उ ऊ ऋ ॠ ऌ ॡ ए ऐ ओ औ'.split()
DEV_SIGN = ['', *'ा ि ी ु ू ृ ॄ ॢ ॣ े ै ो ौ'.split()]
IAST_V = 'a ā i ī u ū ṛ ṝ ḷ ḹ e ai o au'.split()
SLP_V = 'a A i I u U f F x X e E o O'.split()

class PhoneticPrecision(unittest.TestCase):
    def check(self, source, fmt, ids, features=(), notation='unresolved', profile=128):
        b=ingest(source,fmt,notation=notation,profile=profile)
        self.assertEqual(b.document().tokens,tuple(ids),(source,fmt))
        self.assertEqual(b.document().features,tuple(features),(source,fmt))
        self.assertEqual(Bundle.from_bytes(b.to_bytes()).recover(),source.encode())
        return b

    def test_explicit_consonant_vowel_oracle(self):
        for c,dev,ia,slp in zip(C_IDS,DEV_C,IAST_C,SLP_C):
            for v,ds,iv,sv in zip(range(25,39),DEV_SIGN,IAST_V,SLP_V):
                for fmt,text in (('devanagari',dev+ds),('iast',ia+iv),('slp1',slp+sv)):
                    self.check(text,fmt,(c,v))
            for fmt,text in (('devanagari',dev+'्'),('iast',ia),('slp1',slp)):
                self.check(text,fmt,(c,))

    def test_independent_vowels(self):
        for v,d,i,s in zip(range(25,39),DEV_V,IAST_V,SLP_V):
            for fmt,text in (('devanagari',d),('iast',i),('slp1',s)):
                self.check(text,fmt,(v,))

    def test_nasalization_codas_and_accent(self):
        for text,ids,fields in [
            ('अं',(25,47),()),('अः',(25,48),()),('अँ',(25,),(Feature(0,((2,1),)),)),
            ('अ॒',(25,),(Feature(0,((0,2),)),)),('अ॑',(25,),(Feature(0,((0,3),)),)),
            ('अं॑',(25,47),(Feature(0,((0,3),)),)),
            ('आँ॒',(26,),(Feature(0,((0,2),(2,1))),)),
            ('अᳵक',(25,49,0,25),()),('अᳶप',(25,50,20,25),()),
        ]:
            self.check(text,'devanagari',ids,fields,'rigvedic-bars',1)
        for text,accent in [('á',1),('a̱',2),('à',7),('á̄',1),('ā́',1)]:
            self.check(text,'iast',(26 if '̄' in text else 25,),
                       (Feature(0,((0,accent),)),),'lexical')

    def test_conflicting_dependent_signs(self):
        # Do not expose any disputed vowel as an established phoneme.
        for s in ('काॊ','किॆ','काि','क्ॊ','का्','क््','केा'):
            b=ingest(s,'devanagari')
            self.assertEqual(b.document().tokens,(0,57),s)
            self.assertEqual(b.document().features[0].tlvs[0].type,5,s)
            self.assertEqual(Bundle.from_bytes(b.to_bytes()).recover(),s.encode())
            with self.assertRaises(CodecError): render(b,'iast')
        for revision in ('adapter-rc1','adapter-rc2'):
            b=ingest('काॊ','devanagari',_revision=revision)
            self.assertEqual(Bundle.from_bytes(b.to_bytes()).document().tokens,(0,26,57))

    def test_attested_rv_1_1_1_literal_oracle(self):
        from tests.test_adapters import load
        row=load('attested/rigveda_1_1_1.json')
        # Independently transcribed by printed word and vowel-sign position.
        words=[
            (25,2,19,27,24,28,51,35),(20,29,40,37,46,27,15,25,47),
            (39,25,7,9,25,45,39,25),(17,35,42,25,24,31,15,42,27,7,25,24,56),
            (46,37,15,26,40,25,47),(40,25,15,19,25,18,26,15,25,24,25,24,56)]
        ids=[]
        for i,w in enumerate(words):
            if i: ids.append(54)
            ids.extend(w)
        f=tuple(Feature(i,((0,k),)) for i,k in
                [(0,2),(5,3),(10,2),(14,3),(20,2),(26,3),(29,2),(33,2),
                 (38,3),(45,3),(54,2),(58,3)])
        self.check(row['text'],'devanagari',ids,f,'rigvedic-bars',1)

if __name__=='__main__': unittest.main()
