"""Exercise search storage / recovery on project excerpts and optionally a local corpus."""
import json,sys
from collections import Counter
from pathlib import Path
from integration.bridge import SearchIndex
from reference.adapters import ingest
from reference.codec import Document,encode

def audit(rows):
    counts=Counter(); idx=SearchIndex()
    try:
        for locator,raw,fmt,notation,profile in rows:
            b=ingest(raw,fmt,notation=notation,profile=profile)
            sid=idx.add(locator,b.wire)
            f=idx.frame(sid)
            assert f.raw==b.wire and f.recover()==raw.encode('utf-8')
            d=f.document(unique=False)
            counts['records']+=1
            counts['tokens']+=len(d.tokens)
            state=idx.db.execute('SELECT searchable FROM varna_source WHERE id=?',(sid,)).fetchone()[0]
            indexed=idx.db.execute('SELECT count(*) FROM varna_token WHERE source_id=?',(sid,)).fetchone()[0]
            counts['indexed_tokens']+=indexed
            if state==1:
                counts['fully_searchable']+=1
                assert indexed==len(d.tokens)
            elif state==2:
                counts['partially_searchable']+=1
                assert 0<indexed<len(d.tokens)
            else:
                counts['archive_only']+=1
                assert indexed==0
        return dict(counts)
    finally: idx.close()

def main():
    rows=json.loads(Path('tests/fixtures/attested/vedic_excerpts.json').read_text())
    rv=json.loads(Path('tests/fixtures/attested/rigveda_1_1_1.json').read_text()); rows.append(dict(rv,profile=1))
    result={'source_backed':audit((r['id'],r['text'],r.get('source_format','devanagari'),r['notation'],r['profile']) for r in rows)}
    if len(sys.argv)>1:
        data=json.loads(Path(sys.argv[1]).read_text())
        result['external']=audit((f'{i}:{j}',r['sanskrit'],'devanagari','unresolved',128) for i,w in enumerate(data) for j,r in enumerate(w['records']))
    print(json.dumps(result,indent=2))
if __name__=='__main__': main()
