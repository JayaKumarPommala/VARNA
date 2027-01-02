import unittest
from integration.contextual_derivation import build, native, join_cvi, receipt, REPORT, PAGE, page
from integration.varna_locus import LocusIndex
import json

class ContextualDerivation(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.report=build()
    def test_reproducible_published_receipts(self):
        self.assertEqual(self.report,json.loads(REPORT.read_bytes()))
        self.assertEqual(PAGE.read_text(),page(self.report))
    def test_distinct_coverage_states(self):
        self.assertEqual(self.report['counts'], {'blocked_lyap':8,'context_supported_candidate':1,'existing_context_supported_candidate':2})
        self.assertEqual(self.report['baseline_unresolved'],14230)
        rows=self.report['rows']
        self.assertEqual(len({(x['work'],x['record'],x['byte_start']) for x in rows}),11)
        self.assertTrue(all(x['comparison'] and x['comparison']!=x['surface'] and '7.1.37' in x['rules'] for x in rows if x['status']=='blocked_lyap'))
    def test_native_scope_and_lyap(self):
        self.assertEqual(join_cvi('स्थूल','कर्तुं'),native('स्थूलीकर्तुं'))
        self.assertNotEqual(join_cvi('स्थिर','भूत्वा'),join_cvi('स्थिर','भूय'))
        for b,v in [('स्थिर','कर्तुं'),('राम','कृत्वा'),('स्थूल','अस्ति')]:
            with self.subTest(b=b,v=v),self.assertRaises(ValueError):join_cvi(b,v)
    def test_context_and_offset_cannot_be_guessed(self):
        ix=LocusIndex()
        self.assertEqual(receipt(ix,'nadabindu',39,130,'स्थिरीभूत्वा','तत्र तत्र स्थिरीभूत्वा तेन सार्धं विलीयते')['byte_start'],130)
        for off,a in [(131,'तत्र तत्र स्थिरीभूत्वा तेन सार्धं विलीयते'),(130,'तत्र स्थिरीभूत्वा विमुच्यते')]:
            with self.assertRaises(ValueError):receipt(ix,'nadabindu',39,off,'स्थिरीभूत्वा',a)
if __name__=='__main__':unittest.main()
