"""Regression oracles for base-token and exact-feature search boundaries."""
import tempfile
import unittest
from pathlib import Path
from integration.bridge import SearchIndex
from reference.adapters import ingest
from reference.codec import Document, Feature, TLV, encode, nasal_tlv

def frame(tokens,features=(),profile=1):
    return encode(Document(tuple(tokens),tuple(features),profile=profile))

class SearchPrecision(unittest.TestCase):
    def test_historical_explicit_vowel_conflicts(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'index.db'
            ix=SearchIndex(path)
            try:
                # Simulate a stale posting from an older installation.
                old=ingest('काॊ','devanagari',_revision='adapter-rc2')
                stale=ix.add('stale',old.wire)
                ix.db.execute('INSERT OR REPLACE INTO varna_token VALUES(?,?,?)',(stale,1,26))
                ix.db.commit()
                for rev in ('adapter-rc1','adapter-rc2','adapter-rc3'):
                    for raw in ('काॊ','काि','का्','किॆ','कॊ'):
                        b=ingest(raw,'devanagari',_revision=rev)
                        sid=ix.add(rev+raw,b.wire)
                        self.assertEqual(ix.frame(sid).recover(),raw.encode())
                a=ix.add('valid long',ingest('का','devanagari').wire)
                i=ix.add('valid short',ingest('कि','devanagari').wire)
                # Explicit independent vowel is not the same as a dependent sign.
                independent=ix.add('independent',ingest('क्आ','devanagari').wire)
                ix.close(); ix=SearchIndex(path)
                self.assertEqual(list(ix.find(frame((26,)))),[(a,1,2),(independent,1,2)])
                self.assertEqual(list(ix.find(frame((27,)))),[(i,1,2)])
                self.assertEqual(list(ix.find(frame((25,)))),[])
            finally: ix.close()

    def test_unknown_adjacent_accent_not_exact(self):
        ix=SearchIndex()
        try:
            cases=[
                ('अ॒॑','devanagari','rigvedic-bars'),
                ('अ॑३','devanagari','rigvedic-bars'),
                ('अं॒॑','devanagari','rigvedic-bars'),
                ('a/8','slp1','unresolved'),
                ('â','iast','lexical'),
                ('á̂','iast','lexical'),
                ('aṃ̂','iast','lexical'),
            ]
            for raw,fmt,note in cases:
                b=ingest(raw,fmt,notation=note,profile=1)
                d=b.document(); vowel=next(t for t in d.tokens if t==25)
                q=frame((vowel,),tuple(f for f in d.features if f.index==0))
                sid=ix.add(raw,b.wire)
                self.assertNotIn(sid,[x[0] for x in ix.find(q,exact_features=True,exact_profile=True)])
                self.assertIn(sid,[x[0] for x in ix.find(frame((25,)))])
            # A combining mark on unrelated punctuation is not a vowel accent.
            punctuation=ingest('a?̂','iast',notation='lexical',profile=1)
            p=ix.add('punctuation',punctuation.wire)
            self.assertIn((p,0,1),list(ix.find(frame((25,)),exact_features=True)))
            # A space is a boundary, not an adjacent unresolved accent.
            good=ingest('अ॑','devanagari',notation='rigvedic-bars',profile=1)
            separated=ingest('अ॑ १','devanagari',notation='rigvedic-bars',profile=1)
            a=ix.add('good',good.wire); b=ix.add('separated',separated.wire)
            self.assertEqual(list(ix.find(good.wire,exact_features=True,exact_profile=True)),[(a,0,1),(b,0,1)])
        finally: ix.close()

    def test_cross_token_features_cannot_be_clipped(self):
        ix=SearchIndex()
        try:
            nasal=Feature(0,tlvs=(nasal_tlv(1,1,0,1,4,1,0),))
            timing=Feature(0,tlvs=(TLV(3,bytes((1,1,0,1,1,0,0))),))
            for name,feature,profile in (('nasal',nasal,4),('timing',timing,1)):
                raw=frame((0,19),(feature,),profile)
                sid=ix.add(name,raw)
                q=frame((19,),profile=profile)
                self.assertIn((sid,1,2),list(ix.find(q)))
                self.assertNotIn((sid,1,2),list(ix.find(q,exact_features=True,exact_profile=True)))
                self.assertEqual(list(ix.find(raw,exact_features=True,exact_profile=True)),[(sid,0,2)])
        finally: ix.close()

if __name__=='__main__': unittest.main()
