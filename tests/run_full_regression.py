"""Dependency-required regression runner: unlike ordinary discovery, skips fail.

Set VARNA_PANINI_PATH, VARNA_DCS_PATH, VARNA_HERITAGE_XML and VARNA_KHAGOLA_LIB.
The pinned Khagola library must be built independently from the documented
upstream revision; its SHA-256 is reported, not inferred from its filename.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import unittest

from integration.knowledge_index import PANINI
from integration.heritage_evidence import PIN

ROOT = Path(__file__).resolve().parents[1]

def sha(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f,'sha256').hexdigest()

def preflight():
    paths = {}
    for key in ('VARNA_PANINI_PATH','VARNA_DCS_PATH','VARNA_HERITAGE_XML','VARNA_KHAGOLA_LIB'):
        value=os.environ.get(key)
        if not value: raise ValueError(f'{key} is required')
        path=Path(value).resolve(strict=True)
        paths[key]=path
    panini=paths['VARNA_PANINI_PATH']
    # Accept the checkout root or the actual Python package parent.
    if not (panini/'sanskrit_engine').is_dir():
        panini=panini/'sanskrit-engine'
    if not (panini/'sanskrit_engine'/'__init__.py').is_file():
        raise ValueError('Pāṇini package parent not found')
    os.environ['VARNA_PANINI_PATH']=str(panini)
    if subprocess.check_output(['git','-C',str(panini),'rev-parse','HEAD'],text=True).strip()!=PANINI:
        raise ValueError('Pāṇini revision mismatch')
    subprocess.run(['git','-C',str(panini),'diff','--quiet','HEAD','--'],check=True)
    if sha(paths['VARNA_HERITAGE_XML'])!=PIN: raise ValueError('Heritage digest mismatch')
    if not paths['VARNA_DCS_PATH'].is_dir(): raise ValueError('DCS directory required')
    # The witness tests individually check the DCS corpus files against their manifests.
    os.environ['VARNA_UPSTREAM']='1'
    sys.path.insert(0,str(panini))
    return dict(panini_commit=PANINI, heritage_sha256=PIN,
                khagola_library_sha256=sha(paths['VARNA_KHAGOLA_LIB']))

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--report',type=Path)
    args=p.parse_args()
    evidence=preflight()
    suite=unittest.defaultTestLoader.discover(str(ROOT/'tests'))
    result=unittest.TextTestRunner(verbosity=2).run(suite)
    report=dict(**evidence, tests=result.testsRun,
                failures=len(result.failures), errors=len(result.errors),
                skipped=len(result.skipped), unexpected_successes=len(result.unexpectedSuccesses),
                passed=result.testsRun-len(result.failures)-len(result.errors)-len(result.skipped)-len(result.expectedFailures)-len(result.unexpectedSuccesses),
                success=result.wasSuccessful() and not result.skipped and not result.expectedFailures)
    print(json.dumps(report,indent=2))
    if args.report: args.report.write_text(json.dumps(report,indent=2)+'\n')
    return 0 if report['success'] else 1

if __name__=='__main__':
    raise SystemExit(main())
