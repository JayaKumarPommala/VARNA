"""Source-backed archive/cross-render checks, optional external corpus stress test.
Run from repository root: python -m compiled.corpus_check LIB [CORPUS_JSON]
No download, no inferred school on external corpus.
"""
import sys,json,collections,hashlib
from pathlib import Path
from reference.adapters import ingest,render,FORMATS,signature,Bundle
from reference.codec import CodecError,encode,decode
from compiled.binding import Native
def check(native,source,profile,notation,targets,source_format="devanagari"):
    b=ingest(source,source_format,notation=notation,profile=profile);d=b.document()
    assert b.recover()==source.encode('utf-8')
    assert native.validate(b.wire)==(0,0)
    assert native.reencode(b.wire)==((0,0),b.wire)
    assert native.decode_tokens(b.wire,len(d.tokens))==((0,0),d.tokens)
    assert native.encode(d)==((0,0),b.wire)
    results=collections.Counter()
    for f in targets:
        try: txt=render(b,f,notation=notation)
        except CodecError as e:
            assert int(e.status) in (15,19),e
            results['blocked_'+str(int(e.status))]+=1
        else:
            assert signature(ingest(txt,f,notation=notation,profile=profile).document())==signature(d)
            results['strict_roundtrip']+=1
    return {'source_bytes':len(d.source),'tokens':len(d.tokens),'opaque':d.tokens.count(57),'accent_fields':sum(0 in dict(f.fields) for f in d.features),**results}
def main():
    native=Native(sys.argv[1]);rows=json.loads(Path('tests/fixtures/attested/vedic_excerpts.json').read_text())
    rv=json.loads(Path('tests/fixtures/attested/rigveda_1_1_1.json').read_text());rows.append(dict(rv,profile=1))
    results=[];tot=collections.Counter()
    for r in rows:
        stats=check(native,r['text'],r['profile'],r['notation'],FORMATS,r.get('source_format','devanagari'));tot.update(stats)
        results.append({'id':r['id'],'profile':r['profile'],**stats})
    out={'source_backed_excerpts':len(rows),'totals':dict(tot),'rows':results,'mismatches':0}
    if len(sys.argv)>2:
        raw=Path(sys.argv[2]).read_bytes();data=json.loads(raw);c=collections.Counter();n=0
        for work in data:
            for row in work['records']:
                c.update(check(native,row['sanskrit'],128,'unresolved',()))
                n+=1
        out['external_corpus']={'sha256':hashlib.sha256(raw).hexdigest(),'works':len(data),'records':n,'totals':dict(c),'scope':'Workspace-supplied unaccented/unspecified-school text; not independently collated. Exact archival and codec parity only.'}
    print(json.dumps(out,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
