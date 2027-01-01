"""Hosted CI subset; intentionally excludes only ten external-data methods.
The local release gate is tests.run_full_regression and requires all of them.
Any unexpected skip or missing exclusion is a failure.
"""
import unittest
from pathlib import Path

EXTERNAL = {
    'test_derivational_evidence.DerivationalEvidence.test_licensed_replay',
    'test_derivational_evidence.DerivationalEvidence.test_range_source_witnesses',
    'test_heritage_evidence.HeritageAudit.test_replay',
    'test_heritage_loop.HeritageLoop.test_exact_replay',
    'test_heritage_loop.HeritageLoop.test_source_members',
    'test_integration.Integration.test_actual_khagola_when_available',
    'test_integration.Integration.test_upstream_when_available',
    'test_reverse_derivation.ReverseDerivation.test_exact_source_witnesses',
    'test_reverse_derivation.ReverseDerivation.test_forward_replay',
    'test_sandhi_context.SandhiContext.test_replay',
}
def flatten(suite):
    for item in suite:
        if isinstance(item,unittest.TestSuite):
            yield from flatten(item)
        else:
            yield item

def main():
    suite=unittest.defaultTestLoader.discover(str(Path(__file__).parent))
    if unittest.defaultTestLoader.errors:
        raise RuntimeError("Test discovery failed:\n" + "\n".join(unittest.defaultTestLoader.errors))
    all_tests=list(flatten(suite))
    excluded={t.id() for t in all_tests if t.id() in EXTERNAL}
    if excluded!=EXTERNAL:
        raise RuntimeError(f'External test inventory changed: missing {sorted(EXTERNAL - excluded)}')
    print('Public CI subset: 10 named external tests excluded; not a full release result.',flush=True)
    result=unittest.TextTestRunner(verbosity=2).run(unittest.TestSuite(t for t in all_tests if t.id() not in EXTERNAL))
    return 0 if result.wasSuccessful() and not result.skipped and not result.expectedFailures else 1
if __name__=='__main__':raise SystemExit(main())
