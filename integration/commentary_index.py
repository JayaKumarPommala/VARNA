"""Noncommercial, source-attributed commentary tier; no root-corpus mutation."""
import argparse,gzip,json,re,sqlite3,sys,unicodedata,xml.etree.ElementTree as ET
from pathlib import Path
from collections import Counter,defaultdict
from integration.knowledge_index import ROOT,PANINI,canonical_json
from integration.varna_locus import digest,load
from reference.adapters import roman
PIN='96e96220c686c9083d1646f85d5289cf0ab9e9ff'
SOURCE='https://github.com/ambuda-org/gretil/blob/'+PIN+'/1_sanskr/tei/'
LICENSE='https://creativecommons.org/licenses/by-nc-sa/4.0/'
OUT=ROOT/'reader/knowledge/commentary'
NS='{http://www.tei-c.org/ns/1.0}'
ID='{http://www.w3.org/XML/1998/namespace}id'
# All source files have explicit CC BY-NC-SA 4.0 statements. Excluded works not extrapolated.
CONFIG={
 'sa_IzopaniSad-or-IzAvAsyopaniSadkANva-recension-comm.xml':('isha','IsUpBh','IsUp','end'),
 'sa_aitareyopaniSad-comm.xml':('aitareya','AitUpBh','AitUp','div'),
 'sa_bRhadAraNyakopaniSadkANva-recension-comm.xml':('brihadaranyaka','BrhUpBh','BrhUp','div'),
 'sa_chAndogyopaniSad-comm.xml':('chandogya','ChUpBh','ChUp','div'),
 'sa_mANDUkyopaniSad-comm.xml':('mandukya','MandUpC','MandUp','div'),
 'sa_praznopaniSad-comm.xml':('prashna','PrUpBh','PrUp','div'),
 'sa_taittirIyopaniSad-zaMkarabhASya.xml':('taittiriya','TaittUBh','TaittU','note'),
 'sa_zaMkara-kaThopaniSadbhASya.xml':('katha','KaUBh','KaU','end'),
}
def txt(x):return ''.join(x.itertext())
def flatten(x):return '\n'.join(txt(p) for p in x) if list(x) else txt(x)
def extract(root,bh,mu,mode):
    body=root.find('.//'+NS+'body')
    mk=re.compile(r'(?<![A-Za-z])'+bh+r'_[0-9]+(?:[.,/][0-9]+)*')
    ml=re.compile(r'(?<![A-Za-z])'+mu+r'_[0-9]+(?:[.,/][0-9]+)*')
    if mode=='note':
        for note in body.iter(NS+'note'):
            ref=note.get(ID,'')
            if note.get('type')=='commentary' and mk.fullmatch(ref):
                yield ref,flatten(note).strip()
            elif note.get('type')=='commentary':
                # Opening metrical bhāṣya: individual explicit note descendants only.
                for e in note:
                    ref=e.get(ID,'')
                    if mk.fullmatch(ref):yield ref,flatten(e).strip()
    elif mode=='div':
        for div in body.iter(NS+'div'):
            # Inspect immediate children; nested divs are considered separately.
            children=[(e,txt(e)) for e in div if e.tag!=NS+'div']
            for idx,(e,s) in enumerate(children):
                hit=mk.search(s)
                if not hit or not re.fullmatch(r'[\s_]*',s[:hit.start()]):continue
                ref=hit.group()
                if bh=='MandUpC' and int(ref.split('_')[1])>12:continue
                chunks=[s[hit.end():]]
                for _,later in children[idx+1:]:
                    if mk.search(later) or ml.search(later) or re.match(r'\s*(START|END)\b',later):break
                    chunks.append(later)
                text='\n'.join(chunks).strip()
                # Reject any unit whose own explicit heading is mixed with a mūla marker.
                if not ml.search(text) and text:yield ref,text
    else:
        active=None;chunks=[]
        for e in body:
            s=txt(e)
            h=ml.search(s)
            if h:active=h.group().split('_',1)[1];chunks=[];continue
            if active is None:continue
            hit=mk.search(s)
            if hit:
                ref=hit.group()
                if ref.split('_',1)[1]==active:
                    # Preserve the source text within the paired anchors, remove only the terminal locator.
                    chunks.append(s[:hit.start()].rstrip('/ '))
                    text='\n'.join(chunks).strip()
                    if text:yield ref,text
                active=None;chunks=[]
            else:chunks.append(s)
# IAST spelling is the supplied transcription. Do not automatically split fused source words.
WORD=re.compile(r"[a-zāīūṛṝḷḹṅñṭḍṇśṣṃḥ]+(?:['’][a-zāīūṛṝḷḹṅñṭḍṇśṣṃḥ]+)*",re.I)
def build(src,panini,out):
    sys.path.insert(0,str(panini))
    from sanskrit_engine.phonology import parse
    reverse={v:k for k,v in roman['iast'].items()}
    # Concept evidence remains distinct from root and is only an exact native-form candidate.
    from integration.knowledge_expansion import read_overlay
    _,forms,exp,overlay=read_overlay(out.parent)
    for i,aa,ss in overlay:forms[i]['analyses'].extend(aa)
    tags=defaultdict(set)
    for f in forms:
        if f['clean']:tags[f['native']].update(a['concept'] for a in f['analyses'] if a.get('concept'))
    out.mkdir(parents=True,exist_ok=True);entries=[];allstats=Counter()
    for filename,(work,bh,mu,mode) in CONFIG.items():
        path=src/filename;raw=path.read_bytes();root=ET.fromstring(raw)
        lic=root.find('.//'+NS+'licence')
        if lic is None or lic.get('target')!=LICENSE:raise ValueError('source license absent or changed')
        title=txt(root.find('.//'+NS+'title'))
        refs=defaultdict(list)
        for ref,s in extract(root,bh,mu,mode):
            if s and s not in refs[ref]:refs[ref].append(s)
        # Duplicate reference blocks are preserved individually under part number.
        records=[];post=defaultdict(Counter);native_cache={};counts=Counter()
        for ref,parts in refs.items():
            for part,s in enumerate(parts):
                r=len(records);records.append({'ref':ref,'part':part,'iast':s,'sha256':digest(s.encode())})
                for hit in WORD.finditer(unicodedata.normalize('NFC',s)):
                    term=hit.group().lower()
                    # Preserve written term even if no strict native projection exists.
                    if term not in native_cache:
                        try:
                            t=bytes(reverse[x] for x in parse(term))
                            native_cache[term]=t.hex() if t and all(x<=52 for x in t) else ''
                        except (ValueError,KeyError):native_cache[term]=''
                    post[term][r]+=1;counts['written_occurrences']+=1
                    if native_cache[term]:counts['native_occurrences']+=1
        counts['records']=len(records);counts['distinct_terms']=len(post)
        data=dict(records=records,terms=[[k,native_cache[k],sorted(v.items()),sorted(tags.get(native_cache[k],()))] for k,v in sorted(post.items())])
        counts['concept_mentions']=sum(sum(v.values())*len(tags.get(native_cache[k],())) for k,v in post.items())
        b=gzip.compress(canonical_json(data),compresslevel=9,mtime=0);name=work+'.json.gz';(out/name).write_bytes(b)
        attribution=[txt(x).strip() for x in root.findall('.//'+NS+'respStmt')]
        entries.append(dict(work=work,source_title=title,source=SOURCE+filename,source_sha256=digest(raw),license=LICENSE,credit=attribution,extract_mode=mode,counts=dict(counts),file=name,sha256=digest(b),bytes=len(b)))
        allstats.update(counts);print(work,dict(counts),flush=True)
    result=dict(version=1,source_commit=PIN,license=LICENSE,evidence_tier='commentary',scope='Explicit bhāṣya anchors only. Quotations inside commentary belong to the commentary section, not independently to the mūla. Unassigned prefaces, standalone mūla, other commentaries and unmarked sections omitted.',counts=dict(allstats),works=entries,concepts=exp['concepts'],expansion_manifest_sha256=digest((out.parent/'expansion-manifest.json').read_bytes()))
    (out/'manifest.json').write_bytes(canonical_json(result))
    print(dict(allstats))
def db(out,path):
    man=load(out/'manifest.json')
    with sqlite3.connect(path) as c:
        c.executescript('CREATE TABLE commentary_source(work TEXT PRIMARY KEY,metadata TEXT); CREATE TABLE commentary_record(work TEXT,record INTEGER,ref TEXT,part INTEGER,iast TEXT,sha256 TEXT,PRIMARY KEY(work,record)); CREATE TABLE commentary_term(work TEXT,term TEXT,native TEXT,record INTEGER,count INTEGER,PRIMARY KEY(work,term,record)); CREATE INDEX commentary_native ON commentary_term(native); CREATE TABLE commentary_concept(work TEXT,term TEXT,concept TEXT,PRIMARY KEY(work,term,concept)); CREATE VIEW commentary_concept_mention AS SELECT c.concept,t.* FROM commentary_concept c JOIN commentary_term t USING(work,term);')
        for e in man['works']:
            b=(out/e['file']).read_bytes()
            if digest(b)!=e['sha256']:raise ValueError('commentary digest mismatch')
            d=json.loads(gzip.decompress(b))
            c.execute('INSERT INTO commentary_source VALUES (?,?)',(e['work'],json.dumps(e,ensure_ascii=False)))
            c.executemany('INSERT INTO commentary_record VALUES (?,?,?,?,?,?)',[(e['work'],i,r['ref'],r['part'],r['iast'],r['sha256']) for i,r in enumerate(d['records'])])
            c.executemany('INSERT INTO commentary_term VALUES (?,?,?,?,?)',[(e['work'],t,n,r,k) for t,n,ps,cs in d['terms'] for r,k in ps]);c.executemany('INSERT INTO commentary_concept VALUES (?,?,?)',[(e['work'],t,cid) for t,n,ps,cs in d['terms'] for cid in cs])
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--source',type=Path);p.add_argument('--panini',type=Path);p.add_argument('--out',type=Path,default=OUT);p.add_argument('--sqlite');a=p.parse_args()
    if a.source:build(a.source,a.panini,a.out)
    if a.sqlite:db(a.out,a.sqlite)
