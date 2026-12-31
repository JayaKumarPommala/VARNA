"""Unordered exact-word locator index over publicly displayed Sanskrit prose.
No transcription, ordered word stream, root blockquote, OCR correction or inferred
commentary content is redistributed. Source rights remain scoped at provider.
"""
import argparse,gzip,json,re,sqlite3,unicodedata
from collections import Counter,defaultdict
from functools import lru_cache
from pathlib import Path
from lxml import html
from integration.knowledge_index import ROOT,canonical_json
from integration.knowledge_expansion import pack_json
from integration.varna_locus import digest
from reference.adapters import ingest,render
from reference.codec import CodecError
OUT=ROOT/'reader/knowledge/commentary-locators'
REGISTER=ROOT/'reader/knowledge/commentary-register'
WORD=re.compile(r"[a-zA-ZāĀīĪūŪṛṚṝṜḷḶḹḸṅṄñÑṭṬḍḌṇṆśŚṣṢṃṂḥḤḻḺ'\u0300-\u036f]+")
def norm(s):return unicodedata.normalize('NFC',s).lower()
def term(s):return digest(norm(s).encode())
@lru_cache(100000)
def devanagari(s):
    try:return render(ingest(s,'iast'),'devanagari')
    except (ValueError,CodecError,UnicodeError):return None
def build(pages,out):
    out.mkdir(parents=True,exist_ok=True)
    reg=(REGISTER/'manifest.json').read_bytes();rm=json.loads(reg)
    raw=(REGISTER/rm['shard']['name']).read_bytes();assert digest(raw)==rm['shard']['sha256']
    rows=json.loads(gzip.decompress(raw));locators=[];works=[];post=defaultdict(Counter);stats=Counter()
    for w in rows:
        if w['local']:continue
        start=len(locators);words=0
        for v in w['witnesses']:
            raw=(pages/(v['url'].split('/')[-1]+'.html')).read_bytes();assert digest(raw)==v['sha256']
            h=html.fromstring(raw);anchors=dict(v['anchors'])
            for sec in h.xpath('//section[@id]'):
                labels=sec.xpath('./h3/a/text()');assert len(labels)==1
                label=labels[0].strip();assert label in anchors
                # Only provider-labelled Sanskrit prose; omit quotation blocks and surrounding metadata.
                prose=sec.xpath('./p[@lang="sa-Latn"]')
                if not prose:continue
                text='\n'.join(p.text_content() for p in prose);n=len(locators)
                terms=Counter(norm(x) for x in WORD.findall(unicodedata.normalize('NFC',text)) if any(ch.isalpha() for ch in x))
                locators.append(dict(work=w['work'],anchor=label,url=anchors[label],source=v['url'],source_sha256=v['sha256'],prose_sha256=digest(text.encode()),words=sum(terms.values())))
                words+=sum(terms.values())
                for t,c in terms.items():
                    post[term(t)][n]+=c
                    d=devanagari(t)
                    if d and norm(d)!=t:post[term(d)][n]+=c
        works.append(dict(work=w['work'],title=w['title'],passages=len(locators)-start,words=words))
        stats['words']+=words
    buckets=defaultdict(list)
    for k,p in sorted(post.items()):buckets[k[0]].append([k,sorted(p.items())])
    shards=[dict(prefix=k,**pack_json(out/f'terms-{k}.json.gz',v)) for k,v in sorted(buckets.items())]
    stats.update(works=len(works),passages=len(locators),query_hashes=len(post))
    manifest=dict(version=1,register_sha256=digest(reg),source='https://indike.org/pramana/',scope='Unordered literal word-locator hashes over partial provider Sanskrit prose; no text redistribution or facsimile collation, no claim of complete commentary',counts=dict(stats),works=works,locators=pack_json(out/'locators.json.gz',locators),shards=shards)
    (out/'manifest.json').write_bytes(canonical_json(manifest));print(json.dumps(stats),flush=True)
def db(out,path):
    m=json.loads((out/'manifest.json').read_bytes())
    def read(s):
        raw=(out/s['name']).read_bytes();assert digest(raw)==s['sha256'];return json.loads(gzip.decompress(raw))
    with sqlite3.connect(path) as c:
        c.executescript('CREATE TABLE external_commentary_locator(id INTEGER PRIMARY KEY,work TEXT,url TEXT,payload TEXT);CREATE TABLE external_commentary_term(hash TEXT,locator INTEGER,count INTEGER,PRIMARY KEY(hash,locator));')
        c.executemany('INSERT INTO external_commentary_locator VALUES(?,?,?,?)',[(i,r['work'],r['url'],json.dumps(r,ensure_ascii=False)) for i,r in enumerate(read(m['locators']))])
        for shard in m['shards']:
            c.executemany('INSERT INTO external_commentary_term VALUES(?,?,?)',[(k,i,n) for k,ps in read(shard) for i,n in ps])
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('pages',type=Path);a.add_argument('--out',type=Path,default=OUT);v=a.parse_args();build(v.pages,v.out)
