import gzip
import json
import unittest
from collections import Counter
from integration.residual_completion import build, context, replay, native, SCOPES, DEST
from integration.varna_locus import digest

class ResidualCompletion(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.report=build()
    def test_exact_native_replay(self):
        for i,a in SCOPES.items():
            with self.subTest(i=i):self.assertEqual(replay(i),native(a['surface']))
    def test_context_rejection(self):
        for i in SCOPES:
            self.assertFalse(context(i,'brihadaranyaka','',''))
        self.assertFalse(context(1895,'unrelated','','इति उपास्ते'))
        self.assertFalse(context(1895,'brihadaranyaka','','इदम् उपास्ते'))
    def test_complete_partition(self):
        r=self.report
        self.assertEqual(r['counts'],{'sacred_syllable':824,'editorial_citation':229,'contextual_source_candidate':99,'open_marked':4752,'open_clean':8326})
        self.assertEqual(sum(r['counts'].values()),14230)
        self.assertEqual(len({(x[1],x[2],x[4]) for x in r['rows']}),14230)
        self.assertEqual(r['candidate_occurrences'],107927)
        self.assertEqual(r['candidate_unresolved'],14131)
        self.assertEqual(r['still_open'],13078)
    def test_published_receipts(self):
        m=json.loads((DEST/'manifest.json').read_bytes())
        b=(DEST/'receipt.json.gz').read_bytes()
        self.assertEqual(m['file']['sha256'],digest(b))
        self.assertEqual(json.loads(gzip.decompress(b)),json.loads(json.dumps(self.report)))
        self.assertEqual(Counter(x[0] for x in self.report['rows'] if x[-1]=='contextual_source_candidate'),Counter({22768:53,13472:18,1895:28}))
