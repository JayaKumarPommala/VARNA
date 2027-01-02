"""Verified occurrence-level residual disposition; never mutates the archived tokens."""
import argparse
import gzip
import html
import json
import re
from collections import Counter
from functools import lru_cache
from pathlib import Path
from integration.knowledge_index import verified_forms, canonical_json, parse_chunk
from integration.varna_locus import ROOT, LocusIndex, digest
from integration.compound_precision import require

OUT = ROOT / 'reader/knowledge'
DEST = OUT / 'residual-review'
SCOPES = {
    22768: dict(surface='पश्येमाक्षभिर्यजत्राः', members=['पश्येम','अक्षभिः','यजत्राः'], rules=['6.1.101','8.2.66'],
                source='Ṛgveda 1.89.8, padapāṭha: पश्येम । अक्षऽभिः । यजत्राः', url='https://rigveda.sanatana.in/describe/rikMandala/1.89.8', count=53),
    13472: dict(surface='तद्वक्तारमवतु', members=['तत्','वक्तारम्','अवतु'], rules=['8.2.39'],
                source='Taittirīya śānti, Gita Press edition; repeated तन्मामवतु context', url='https://sarvakosh.com/hi/granth/taittiriya-upanishad-gita-press/27', count=18),
    1895: dict(surface='अहमेतमुपास', members=['अहम्','एतम्','उपासे'], rules=['6.1.78','8.3.19'],
               source='Bṛhadāraṇyaka 2.1.2–13; Kauṣītaki Brāhmaṇa 4.2–17 (separate witnesses); following इति required',
               url='https://sanskritdocuments.org/doc_upanishhat/brinew-proofed.pdf#page=65', parallel_url='https://vedapath.app/en/upanishads/kaushitaki/4/4.2', count=28),
}

def native(s):
    t,f=parse_chunk(s)
    require(not f and t and all(x<=52 for x in t),'not a clean native form')
    return t

def replay(i):
    a,b,c=(native(x) for x in SCOPES[i]['members'])
    if i==22768:
        require(a[-1]==b[0]==25 and b[-1]==48 and c[0]==39,'vowel/ru precondition')
        # attested lexical -bhis, not arbitrary visarga substitution
        return a[:-1]+bytes([26])+b[1:-1]+bytes([40])+c
    if i==13472:
        require(a[-1]==15 and b[0]==42 and b[-1]==24 and c[0]==25,'voicing precondition')
        return a[:-1]+bytes([17])+b+c
    if i==1895:
        require(a[-1]==b[-1]==24 and c[-1]==35 and native('इति')[0]==27,'e before i precondition')
        # e -> ay, with optional word-final y loss before the following vowel.
        return a+b+c[:-1]+bytes([25])
    raise ValueError('unreviewed scope')

def context(i, slug, before, after):
    if i==22768:return 'भद्रं' in before[-25:] and 'कर्णेभिः' in before[-150:]
    if i==13472:return 'तन्मामवतु' in before[-50:] and 'अवतु' in after[:50]
    if i==1895:return slug in ('brihadaranyaka','kaushitaki-brahmana') and after.lstrip().startswith('इति') and ('पास्त' in after[:400])
    return False

def commentary_receipt(out):
    d=out/'commentary'
    m=json.loads((d/'manifest.json').read_bytes())
    w=next(x for x in m['works'] if x['work']=='brihadaranyaka')
    raw=(d/w['file']).read_bytes()
    require(digest(raw)==w['sha256'],'commentary shard mismatch')
    r=json.loads(gzip.decompress(raw))['records'][76]
    b=r['iast'].encode(); f='asminkāryakaraṇasaṅghāte upāse'.encode()
    require(digest(b)==r['sha256'] and b.count(f)==1 and r['ref']=='BrhUpBh_2,1.2','commentary locus mismatch')
    return dict(ref=r['ref'],source=w['source'],source_sha256=w['source_sha256'],
                record_sha256=r['sha256'],byte_start=b.index(f),byte_length=len(f),fragment_sha256=digest(f),
                tier='Kāṇva recension commentary gloss; not an accent or a Kauṣītaki witness')

def build(out=OUT):
    out=Path(out); m,forms=verified_forms(out); ix=LocusIndex()
    p=out/'heritage/sandhi/manifest.json'; parent=p.read_bytes(); pm=json.loads(parent)
    f=pm['files'][1]; raw=(p.parent/f['name']).read_bytes()
    require(digest(raw)==f['sha256'],'queue digest mismatch')
    queue=json.loads(gzip.decompress(raw))
    require(sum(x[2] for x in queue)==pm['counts']['unresolved_occurrences'],'queue count mismatch')
    @lru_cache(maxsize=108)
    def work(slug):return ix.work(slug)['records']
    rows=[]; seen=set(); counts=Counter(); scoped=Counter()
    for i,s,n,clean in queue:
        form=forms[i]
        require(form['surface']==s and len(form['occ'])==n,'queue/form mismatch')
        for o in form['occ']:
            wi,ri,sl,off,size=o[:5]; marked=o[9]; slug=m['works'][wi]['id']
            r=work(slug)[ri]; b=r['sa'].encode()
            require(digest(b)==r['sha256'] and b[off:off+size]==s.encode(),'source receipt mismatch')
            k=(wi,ri,off);require(k not in seen,'duplicate occurrence');seen.add(k)
            before=b[:off].decode(); after=b[off+size:].decode()
            status='open_marked' if marked else 'open_clean'
            if i in SCOPES:
                require(not marked and clean and s==SCOPES[i]['surface'] and context(i,slug,before,after),f'unverified context {i} {slug} {ri} {before[-60:]!r} {after[:120]!r}')
                require(replay(i)==native(s)==bytes.fromhex(form['native']),'native replay mismatch')
                status='contextual_source_candidate';scoped[i]+=1
            elif s=='ॐ':status='sacred_syllable'
            elif s=='बृह.' and slug=='brihadaranyaka' and re.match(r'\s*[०-९]+\s*[,.][०-९]+',after):status='editorial_citation'
            counts[status]+=1
            rows.append([i,wi,ri,sl,off,size,r['sha256'],status])
    require(scoped==Counter({i:v['count'] for i,v in SCOPES.items()}),'scope coverage mismatch')
    require(len(rows)==len(seen)==14230,'incomplete residual review')
    return dict(version=1,parent_sha256=digest(parent),queue_sha256=digest(raw),counts=dict(counts),scopes=SCOPES,commentary_receipt=commentary_receipt(out),
                baseline_candidate_occurrences=pm['counts']['covered_occurrences'],
                candidate_occurrences=pm['counts']['covered_occurrences']+counts['contextual_source_candidate'],
                candidate_unresolved=len(rows)-counts['contextual_source_candidate'],
                still_open=counts['open_clean']+counts['open_marked'],
                columns=['form_id','work_index','record_index','slice_seq','byte_start','byte_length','record_sha256','status'],
                rows=rows)

def page(report):
    h=html.escape
    ix=LocusIndex(); works=ix.catalog['works']
    rows=[]
    for i,wi,ri,sl,off,size,sha,status in report['rows']:
        if status!='contextual_source_candidate':continue
        w=works[wi]; a=SCOPES[i]
        rows.append(f'<tr><td>{h(a["surface"])}</td><td>{h(" + ".join(a["members"]))}</td><td><a href="../../index.html#{h(w["id"])}/{ri+1}">{h(w["name"])} · {ri+1}</a></td><td>{off}</td><td><a href="{h(a.get("parallel_url",a["url"]) if w["id"]=="kaushitaki-brahmana" else a["url"],quote=True)}">Witness</a></td></tr>')
    return '''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>VARṆA · Residual evidence review</title><link rel="stylesheet" href="../../style.css"><style>main{max-width:1100px;margin:auto;padding:1.5rem}td,th{padding:.5rem;text-align:left;border-bottom:1px solid #ccc}table{width:100%}input{width:min(100%,28rem);padding:.6rem}</style><body><header><a href="../index.html">Knowledge index</a></header><main><h1>Residual evidence review</h1><p>14,230 occurrence receipts checked. 99 contextual division candidates; 824 sacred syllables and 229 editorial references separately classified. 13,078 remain open. This is not a complete morphological parse or an accent reconstruction.</p><p>Search the occurrence-specific candidates. Parallel witnesses and the immutable archive remain distinct.</p><label for="q">Filter by Sanskrit or work</label> <input id="q" type="search"><p><a href="receipt.json.gz">Full machine-readable evidence ledger</a> · <a href="manifest.json">Manifest</a></p><table><thead><tr><th>Written form</th><th>Candidate division</th><th>Source locus</th><th>Byte offset</th><th>Evidence</th></tr></thead><tbody>'''+''.join(rows)+'''</tbody></table></main><script>document.getElementById("q").addEventListener("input",e=>{const q=e.target.value.normalize("NFC").toLowerCase();for(const r of document.querySelectorAll("tbody tr"))r.hidden=!r.textContent.normalize("NFC").toLowerCase().includes(q);});</script></body></html>'''

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--write',action='store_true');args=parser.parse_args()
    report=build(); receipt=gzip.compress(canonical_json(report),mtime=0)
    # Normalize the gzip OS byte across CPython/zlib platforms.
    receipt=receipt[:9]+bytes([255])+receipt[10:]
    manifest={k:v for k,v in report.items() if k!='rows'}
    manifest['file']={'name':'receipt.json.gz','sha256':digest(receipt),'bytes':len(receipt)}
    files={'receipt.json.gz':receipt,'manifest.json':canonical_json(manifest),'index.html':page(report).encode()}
    if args.write:
        DEST.mkdir(exist_ok=True)
        for name,data in files.items():(DEST/name).write_bytes(data)
    else:
        published=json.loads((DEST/'manifest.json').read_bytes())
        old=(DEST/'receipt.json.gz').read_bytes()
        require(digest(old)==published['file']['sha256'] and gzip.decompress(old)==canonical_json(report),'published residual receipt mismatch')
        require({k:v for k,v in published.items() if k!='file'}==json.loads(canonical_json({k:v for k,v in manifest.items() if k!='file'})),'published manifest mismatch')
        require((DEST/'index.html').read_bytes()==files['index.html'],'published page mismatch')
    print(json.dumps(report['counts'],ensure_ascii=False))

if __name__=='__main__':main()
