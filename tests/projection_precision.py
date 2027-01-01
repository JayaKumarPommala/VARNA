"""Compare fresh projection against the frozen, separately audited guard ledger."""
import argparse
import base64
import gzip
import json
from pathlib import Path
from reference.adapters import ingest
from integration.bridge import SearchIndex

def audit():
    root=Path(__file__).resolve().parents[1]
    counts=dict(works=0,records=0,unchanged_records=0,guarded_records=0,
                old_positions=0,fresh_positions=0,suppressed_inherent_a=0,
                preserved_opaque_markers=0,exact_source_recoveries=0,
                legacy_guard_records_verified=0,legacy_guard_positions_verified=0)
    for path in sorted((root/'reader/data').glob('*.json.gz')):
        work=json.loads(gzip.decompress(path.read_bytes()))
        counts['works']+=1
        for r in work['records']:
            old=base64.b64decode(r['ids'],validate=True)
            guards={g[0]:g for g in r['guards']}
            for pos,g in guards.items():
                if old[pos]!=25 or old[g[1]]!=57 or g[1]!=pos+1:
                    raise AssertionError((path.name,r['n'],g))
            expected=bytes(t for i,t in enumerate(old) if i not in guards)
            pb=r['projection'].encode()
            historical=ingest(pb,'devanagari',_revision='adapter-rc1').document()
            if bytes(historical.tokens)!=old or SearchIndex._legacy_vowel_guards(historical)!=set(guards):
                raise AssertionError((path.name,r['n'],'historical search guard mismatch'))
            counts['legacy_guard_records_verified']+=1
            counts['legacy_guard_positions_verified']+=len(guards)
            d=ingest(pb,'devanagari').document()
            if bytes(d.tokens)!=expected or d.source!=pb:
                raise AssertionError((path.name,r['n'],'unexpected fresh projection'))
            counts['records']+=1
            counts['guarded_records' if guards else 'unchanged_records']+=1
            counts['old_positions']+=len(old)
            counts['fresh_positions']+=len(d.tokens)
            counts['suppressed_inherent_a']+=len(guards)
            counts['preserved_opaque_markers']+=d.tokens.count(57)
            counts['exact_source_recoveries']+=1
    if (counts['works'],counts['records'],counts['old_positions'],counts['suppressed_inherent_a'])!=(108,8328,1313523,38):
        raise AssertionError(counts)
    return counts

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--report',type=Path)
    a=p.parse_args()
    result=json.dumps(audit(),indent=2)+'\n'
    if a.report: a.report.write_text(result)
    print(result,end='')
