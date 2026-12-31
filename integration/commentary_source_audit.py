"""Public source locator audit. No external OCR transcription is promoted."""
import argparse,json
from pathlib import Path
from collections import Counter
from lxml.html import fromstring
from integration.knowledge_index import ROOT,canonical_json
from integration.knowledge_expansion import pack_json
from integration.varna_locus import digest
OUT=ROOT/'reader/knowledge/commentary-register'
def build(audit,pages,out):
    rows=json.loads(audit.read_text());root=json.loads((ROOT/'reader/catalog.json').read_bytes());assert [r['work'] for r in rows]==[w['id'] for w in root['works']]
    local={}
    for name in ('commentary','witnesses','edition-witnesses','mukta-supplement'):
        m=json.loads((ROOT/'reader/knowledge'/name/'manifest.json').read_bytes())
        for w in m['works']:local.setdefault(w['work'],[]).append(name)
    counts=Counter();out.mkdir(exist_ok=True,parents=True)
    for r in rows:
        r['local']=local.get(r['work'],[])
        for v in r['witnesses']:
            raw=(pages/(v['url'].split('/')[-1]+'.html')).read_bytes();assert digest(raw)==v['sha256'];h=fromstring(raw)
            anchors=[]
            for a in h.xpath('//section[@id]/h3/a[@href]'):
                url=a.get('href');label=a.text_content().strip()
                if url.startswith(v['url']+'.') and label:anchors.append([label,url])
            v['visible_passage_links']=len(anchors);v['anchors']=anchors
            counts[v['text_state']]+=1;counts['visible_passage_links']+=len(anchors)
    counts['works']=len(rows);counts['local_searchable_works']=len(local);counts['external_only_works']=len(rows)-len(local)
    # Per-source displayed metadata kept verbatim; source description itself may be truncated.
    m=dict(version=1,catalogue='https://indike.org/pramana/person/upanisadbrahmayogin',retrieved='2026-12-31',scope='Source metadata and externally hosted passage links only. No external OCR admitted as verified Sanskrit, no unverified verse alignments.',counts=dict(counts),shard=pack_json(out/'source-register.json.gz',rows))
    (out/'manifest.json').write_bytes(canonical_json(m));print(json.dumps(counts))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('audit',type=Path);p.add_argument('pages',type=Path);p.add_argument('--out',type=Path,default=OUT);a=p.parse_args();build(a.audit,a.pages,a.out)
