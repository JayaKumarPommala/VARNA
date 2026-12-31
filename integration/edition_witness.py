"""Isolated digital Sanskrit edition witnesses; no facsimile certification or root updates."""
import argparse, re, gzip, json, sqlite3
from collections import Counter, defaultdict
from pathlib import Path
from lxml import html
from integration.knowledge_index import ROOT, canonical_json
from integration.knowledge_expansion import pack_json
from integration.varna_locus import digest
OUT=ROOT/'reader/knowledge/edition-witnesses'
SOURCES=[
 ('kena','kena-upanishad-commentary','kena-upanishad-commentary-content','Anandashrama 6, Agashe, 1909 (third edition)','Śaṅkara'),
 ('mundaka','mundaka-upanishad-commentary','mundaka-upanishad-commentary-content','Anandashrama 9, Apate, 1909, pp. 1–47','Śaṅkara'),
 ('shvetashvatara','shvetashvatara-upanishad-commentary','sv-content','Anandashrama 17, 1927 (third impression)','Traditionally attributed to Śaṅkara; authorship uncertain')]
WORD=re.compile(r'[\u0904-\u0939\u093c-\u094d\u0950-\u0963\u0972-\u097f]+')
def build(source,out):
    out.mkdir(parents=True,exist_ok=True)
    entries=[]
    for work,slug,file,edition,author in SOURCES:
        url='https://moderntranslationproject.com/shankara/'+slug+'/sanskrit/'
        raw=(source/('varna-'+file+'.html')).read_bytes()
        meta=(source/('varna-'+('sv-mtp' if work=='shvetashvatara' else slug)+'.html')).read_bytes()
        assert 'Ancient Sanskrit text, public domain' in html.fromstring(meta).text_content()
        a=html.fromstring(raw).xpath('//article[@class="text page"]')[0]
        records=[];verses=[];post=defaultdict(Counter); anchor=None; heading=None
        for i,x in enumerate(a):
            if x.tag=='h2':heading=x.get('id');anchor=None;continue
            if x.tag=='div' and x.get('class')=='verse':
                p=x.xpath('./p[not(@class)]')[0]
                ids=x.xpath('.//a[@class="sec lead"]/@id');anchor=ids[0] if ids else None
                text=p.text_content()
                scans=[{'page':z.get('data-page'),'caption':z.get('data-cap')} for z in x.xpath('.//a[@data-page]')]
                verses.append(dict(anchor=anchor,source_order=i,text=text,sha256=digest(text.encode()),scans=scans))
                continue
            assert x.tag=='p' and x.get('class') is None
            text=x.text_content()
            assert WORD.search(text) or re.fullmatch(r"[०-९।॥ ]+",text)
            j=len(records)
            records.append(dict(source_order=i,preceding_anchor=anchor,heading=heading,text=text,sha256=digest(text.encode()),tier="source_prose_block" if WORD.search(text) else "printed_marker",uncertain='[?]' in text))
            for t in WORD.findall(text):post[t][j]+=1
        counts=dict(prose_blocks=len(records),verse_blocks=len(verses),numbered_anchors=sum(bool(v['anchor']) for v in verses),terms=len(post),written_occurrences=sum(sum(p.values()) for p in post.values()),uncertain_blocks=sum(r['uncertain'] for r in records))
        entries.append(dict(work=work,edition=edition,author=author,source=url+'commentary/',metadata=url,source_sha256=digest(raw),metadata_sha256=digest(meta),rights='Ancient Sanskrit, public domain (source copyright record); no modern translation, editorial prose or scan images copied',verification='HTML block and linked page-locator audit only; full facsimile collation pending',counts=counts,shard=pack_json(out/(work+'.json.gz'),dict(records=records,verse_context=verses,terms=[[t,sorted(p.items())] for t,p in sorted(post.items())]))))
    m=dict(version=1,works=entries,scope='Source-separated Sanskrit prose blocks, including embedded quotations, transitions and colophons. Preceding anchor is navigation, not automatic verse alignment. No accent inference or canonical postings.')
    (out/'manifest.json').write_bytes(canonical_json(m))
    print(json.dumps([(w['work'],w['counts']) for w in entries],ensure_ascii=False))
def db(out,path):
    m=json.loads((out/'manifest.json').read_text())
    with sqlite3.connect(path) as c:
        c.executescript('CREATE TABLE edition_witness_record(work TEXT,record INTEGER,anchor TEXT,text TEXT,sha256 TEXT,PRIMARY KEY(work,record));CREATE TABLE edition_witness_term(work TEXT,term TEXT,record INTEGER,count INTEGER,PRIMARY KEY(work,term,record));')
        for w in m['works']:
            s=w['shard'];b=(out/s['name']).read_bytes();assert digest(b)==s['sha256'];d=json.loads(gzip.decompress(b))
            c.executemany('INSERT INTO edition_witness_record VALUES(?,?,?,?,?)',[(w['work'],i,r['preceding_anchor'],r['text'],r['sha256']) for i,r in enumerate(d['records'])])
            c.executemany('INSERT INTO edition_witness_term VALUES(?,?,?,?)',[(w['work'],t,i,n) for t,ps in d['terms'] for i,n in ps])
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('--out',type=Path,default=OUT);p.add_argument('--sqlite',type=Path);a=p.parse_args();build(a.source,a.out)
    if a.sqlite:db(a.out,a.sqlite)
