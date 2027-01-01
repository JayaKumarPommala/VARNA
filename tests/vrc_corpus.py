"""Read-only VRC audit of the published 108-Upaniṣad source shards.

Original sa bytes are ingested with no asserted school or accent interpretation.
Opaque/ambiguous records are counted as blocked, never silently repaired.
"""
import collections
import gzip
import json
from pathlib import Path
from reference.adapters import ingest
from reference.codec import CodecError
from vrc_engine import accent_inventory, scan_pada, compare_bundles

def source_witnesses():
    root=Path('tests/fixtures/attested')
    rows=json.loads((root/'vedic_excerpts.json').read_text())
    rows.append(dict(json.loads((root/'rigveda_1_1_1.json').read_text()),profile=1))
    counts=collections.Counter()
    for r in rows:
        b=ingest(r['text'],r.get('source_format','devanagari'),profile=r['profile'],notation=r['notation'])
        assert b.recover()==r['text'].encode()
        counts['recovered']+=1
        try: result=compare_bundles(b,b)
        except CodecError as e:
            assert e.status==19
            counts['blocked']+=1
            continue
        assert all(state in ('match','unresolved') for _,state in result)
        counts['compared']+=1
        counts.update(state for _,state in result)
    return dict(counts)

def run():
    counts=collections.Counter(); blocks=collections.Counter(); works=[]
    for path in sorted(Path('reader/data').glob('*.json.gz')):
        work=json.load(gzip.open(path,'rt',encoding='utf-8'))
        local=collections.Counter()
        for record in work['records']:
            source=record['sa']; bundle=ingest(source,'devanagari',profile=128)
            d=bundle.document()
            assert d.source==source.encode('utf-8'),(path.name,record['n'])
            counts['source_recovery']+=1; local['records']+=1
            try: accents=accent_inventory(bundle.wire)
            except CodecError as e:
                assert e.status==19,(path.name,record['n'],e.status)
                blocks[str(int(e.status))]+=1; local['opaque_or_ambiguous']+=1
                continue
            assert tuple(x.index for x in accents)==tuple(i for i,t in enumerate(d.tokens) if 25<=t<=38)
            assert not any(x.svara for x in accents), (path.name,record['n'])
            local['accent_inventory_pass']+=1
            # Scan only records with a nucleus and no explicit verse delimiters.
            # Counts are formal scans, not proof that these passages are metrical.
            if accents and 56 not in d.tokens:
                try: scan=scan_pada(bundle.wire)
                except CodecError as e:
                    assert e.status==19,(path.name,record['n'],e.status)
                    local['scan_unsupported']+=1
                else:
                    assert len(scan)==len(accents)
                    local['formal_scan_pass']+=1
            else: local['scan_not_applicable']+=1
        counts.update(local)
        works.append({'work':work['work']['id'],**dict(local)})
    assert len(works)==108 and counts['records']==8328 and counts['source_recovery']==8328
    assert counts['accent_inventory_pass']+counts['opaque_or_ambiguous']==counts['records']
    return {'works':len(works),'totals':dict(counts),'expected_block_statuses':dict(blocks),
            'failures':0,'source_witnesses':source_witnesses(),'work_counts':works}
if __name__=='__main__': print(json.dumps(run(),indent=2))
