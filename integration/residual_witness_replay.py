"""Exact-context witness and independent avagraha replay audit.

A candidate is never a selected grammatical parse. All original source bytes,
accent states, unknown symbols, and archive frames remain untouched.
"""
import argparse
import base64
import gzip
import html
import json
import re
from collections import Counter, defaultdict
from functools import lru_cache
from pathlib import Path
from integration.compound_precision import require, junction
from integration.context_witness import SOURCES, FLANK
from integration.heritage_evidence import native
from integration.knowledge_index import verified_forms, parse_chunk, canonical_json
from integration.varna_locus import LocusIndex, digest
from integration.residual_completion import OUT, DEST as PARENT
from reference.adapters import ingest, roman

DEST=OUT/'residual-witness-review'
BHR='https://upanishads.org.in/u/brihadaranyaka/p/'
SCOPES={
 39691:('विष्णोः यत् परमम्','Ṛgveda 1.22.21 padapāṭha','https://vedshala.org/rigveda/1/22/21',10),
 3018:('इदम् अमृतम् इदम्','Bṛhadāraṇyaka 2.5; final m before following brahma',BHR+'2.5.2',12),
 34148:('यः च अयम् अध्यात्मं','Bṛhadāraṇyaka 2.5; written final anusvāra retained',BHR+'2.5.2',12),
 4263:('एतम् एवम् उपास्ते','Bṛhadāraṇyaka 2.1, repeated gārgya passage',BHR+'2.1.2',9),
 15267:('तेजोमयः अमृतमयः','Bṛhadāraṇyaka 2.5',BHR+'2.5.2',15),
 23836:('पुरुषः अयम् एव','Bṛhadāraṇyaka 2.5',BHR+'2.5.2',13),
 35005:('यः अयम् आत्मा','Bṛhadāraṇyaka 2.5',BHR+'2.5.2',13),
}
def scope_replay(i):
    parts=[parse_chunk(x)[0] for x in SCOPES[i][0].split()]
    if i==39691:
        a,b,c=parts
        require(a[-2:]==bytes([37,48]) and b[0]==39 and c[-1]==24,'Viṣṇoḥ lexical s/ru')
        return a[:-1]+bytes([40])+b+c[:-1]+bytes([47])
    if i==3018:
        a,b,c=parts
        require(a[-1]==b[-1]==c[-1]==24,'m ending')
        return a+b+c[:-1]+bytes([47])
    if i==34148:
        a,b,c,d=parts
        require(a[-1]==48 and b[0]==5 and b[-1]==c[0]==25 and c[-1]==24 and d[0]==25,'ścutva and savarṇa')
        return a[:-1]+bytes([43])+b[:-1]+bytes([26])+c[1:]+d
    if i==4263:return b''.join(parts)
    a=parts[0];require(a[-2:]==bytes([25,48]),'lexical as ending')
    return external(a[:-1]+bytes([45]),b''.join(parts[1:]),('8.2.66','6.1.113','6.1.87','6.1.109'))

def scope_context(i,slug,ref,before,after):
    if i==39691:return 'तद्विप्रासो विपन्यवो जागृवांसः समिन्धते' in before[-100:] and after.lstrip().startswith('पदम')
    if slug!='brihadaranyaka' or ref.get('adhyaya')!=2:return False
    if i==4263:return ref.get('brahmana')==1 and 4<=ref.get('number_in_brahmana',0)<=12 and before.rstrip().endswith('स य') and 'अहमेतमुपास इति' in before[-100:]
    if ref.get('brahmana')!=5 or not 1<=ref.get('number_in_brahmana',0)<=14:return False
    if i==3018:return before.rstrip().endswith('योऽयमात्मा ।') and after.lstrip().startswith('ब्रह्मेदं सर्वम्')
    if i==34148:return before.rstrip().endswith('तेजोमयोऽमृतमयः पुरुषो') and 'तेजोमयोऽमृतमयः' in after[:150]
    if i==15267:return after.lstrip().startswith('पुरुषो')
    if i==23836:return before.rstrip().endswith('तेजोमयोऽमृतमयः') and after.lstrip().startswith('स योऽयमात्म')
    if i==35005:return before.rstrip().endswith('स') and after.lstrip().startswith('।')
    return False
V=set(range(25,39))
C=set(range(25))|set(range(39,47))
VOICED={2,3,4,7,8,9,12,13,14,17,18,19,22,23,24,39,40,41,42,46}
S=45; R=40; A=25; AV=55
# The only additional accepted paths are explicitly enumerated. All
# unimplemented paths are reported, never normalized into a passing result.
def external(l,r,rr):
    require(bool(l and r),'empty leaf')
    a,b=l[-1],r[0];rr=tuple(rr)
    if not rr:
        require(not(a in V and b in V),'unchanged vowel pair')
        return l+r
    if rr==('6.1.109',):
        require(a in (35,37) and b==A,'pūrvarūpa precondition')
        return l+bytes([AV])+r[1:]
    if rr==('8.2.66','6.1.113','6.1.87','6.1.109'):
        require(l.endswith(bytes([A,S])) and b==A,'as/a precondition')
        return l[:-2]+bytes([37,AV])+r[1:]
    if rr==('8.2.66','6.1.114','6.1.87'):
        require(l.endswith(bytes([A,S])) and b in VOICED,'as/haś precondition')
        return l[:-2]+bytes([37])+r
    if rr==('8.2.66',):
        require(len(l)>=2 and a==S and l[-2] in (27,28,29,30,31,32,33,34) and (b in V or b in VOICED-{R}),'ru precondition')
        return l[:-1]+bytes([R])+r
    if rr==('8.3.23',):
        require(a==24 and b in C-{46},'anusvāra precondition')
        return l[:-1]+bytes([47])+r
    if rr==('8.3.23','8.4.58','8.4.59'):
        require(a==24 and b<25 and b%5<4,'parasavarṇa precondition')
        return l[:-1]+bytes([5*(b//5)+4])+r
    if rr==('8.3.32',):
        require(len(l)>=2 and a in (4,14,19) and l[-2] in (25,27,29,31,33) and b in V,'ṅam precondition')
        return l+bytes([a])+r
    if rr in (('8.2.66','8.3.15','8.3.34'),('8.2.66','8.3.15','8.3.34','8.4.40'),('8.2.66','8.3.15','8.3.34','8.4.41')):
        required={'8.3.34':(15,16),'8.4.40':(5,6),'8.4.41':(10,11)}
        require(a==S and b in required[rr[-1]],'sibilant precondition')
        return l[:-1]+bytes([{'8.3.34':45,'8.4.40':43,'8.4.41':44}[rr[-1]]])+r
    if rr in (('8.2.39',),('8.2.39','8.4.55')):
        require(a<25 and a%5<4,'stop precondition')
        z=5*(a//5)+(2 if rr==('8.2.39',) else 0)
        require((b in V or b in VOICED) if len(rr)==1 else b in C-VOICED,'voice precondition')
        return l[:-1]+bytes([z])+r
    # Restricted shared vowel oracle independent from Heritage generator.
    return junction(l,r,list(rr))

def src_native(s):
    n=native(s)
    require(bool(n),'unsupported source member')
    return n

def tree_replay(t,depth=0):
    require(depth<=8,'tree depth')
    if len(t)==2:return src_native(t[0]),[t[0]]
    require(len(t)==6,'malformed tree')
    l,lm=tree_replay(t[0],depth+1);r,rm=tree_replay(t[1],depth+1)
    x,y,z,rr=t[2:]
    b=external(l,r,rr)
    # Independently check recorded junction metadata; avagraha is structural.
    rev={**{v:k for k,v in roman['slp1'].items() if k<=48},"'":55}
    def seq(s):return bytes(rev[c] for c in s)
    xx,yy,zz=seq(x),seq(y),seq(z)
    require(xx and yy and l.endswith(xx) and r.startswith(yy) and l[:-len(xx)]+zz+r[len(yy):]==b,'junction metadata')
    return b,lm+rm

def candidate_replay(a,target):
    if 'tree' in a:
        b,parts=tree_replay(a['tree'])
        require(parts==a['heritage_members'],'member mismatch')
    else:
        parts=a['heritage_members'];rs=a['junction_rules']
        require(len(parts)==len(rs)+1,'trace count')
        b=src_native(parts[-1])
        for s,rr in reversed(list(zip(parts[:-1],rs))):b=external(src_native(s),b,rr)
    term=a['terminal_rules']
    if term:
        require((term==['8.3.15'] and b[-1]==R) or (term==['8.3.15','8.2.66'] and b[-1]==S),'terminal precondition')
        b=b[:-1]+bytes([48])
    require(b==target and AV in b,'exact marked reconstruction failed')
    return b

@lru_cache(maxsize=200000)
def word(s,script):
    if script=='iast':
        # Literal IAST, no combining accent, curly quote, or punctuation folding.
        if not re.fullmatch(r"[a-zāīūṛṝḷḹṅñṭḍṇśṣṃḥḻ']+",s):return b''
        d=ingest(s,'iast',profile=128).document();b=bytes(d.tokens);ft=bool(d.features)
        try:back=''.join("'" if x==55 else roman['iast'][x] for x in b)
        except KeyError:return b''
        if back!=s:return b''
    else:
        if not re.fullmatch(r'[\u0900-\u0963]+',s):return b''
        b,ft=parse_chunk(s)
    return b if not ft and b and all(x<=52 or x==55 for x in b) else b''

def source_runs(text,script):
    # Whitespace alone is ignorable between whole words. Punctuation, unknown
    # characters and unsupported accent forms split the context into barriers.
    rx=re.compile(r"\s+|[a-zāīūṛṝḷḹṅñṭḍṇśṣṃḥḻ']+|." if script=='iast' else r'\s+|[\u0900-\u0963]+|.',re.DOTALL)
    offsets=[0]
    for c in text:offsets.append(offsets[-1]+len(c.encode()))
    run=bytearray();sp=[]
    for m in rx.finditer(text):
        s=m.group()
        if s.isspace():continue
        # Reject pieces touching unrecognized letters, marks, numbers or apostrophes.
        neigh=(text[m.start()-1:m.start()] if m.start() else '')+text[m.end():m.end()+1]
        import unicodedata
        b=word(s,script) if not any(unicodedata.category(c)[0] in 'LMN' or c in "'’ऽ" for c in neigh) else b''
        if not b:
            if run:yield bytes(run),sp
            run=bytearray();sp=[]
            continue
        sp.append((len(run),len(run)+len(b),offsets[m.start()],offsets[m.end()]))
        run.extend(b)
    if run:yield bytes(run),sp

def build(out=OUT):
    out=Path(out); parent=out/'residual-review';pm=(parent/'manifest.json').read_bytes();p=json.loads(pm)
    raw=(parent/p['file']['name']).read_bytes();require(digest(raw)==p['file']['sha256'],'parent receipt digest')
    prior=json.loads(gzip.decompress(raw));remaining={tuple(x[:3]+[x[4]]):x for x in prior['rows'] if x[-1].startswith('open_')}
    require(len(remaining)==p['still_open']==13078,'remaining count')
    m,forms=verified_forms(out);ix=LocusIndex()
    byrec=defaultdict(list)
    for i in {x[0] for x in remaining.values()}:
        for o in forms[i]['occ']:
            k=(i,o[0],o[1],o[3])
            if k in remaining:byrec[o[0],o[1]].append((k,o))
    patterns=defaultdict(lambda:defaultdict(list));status={};targets={};counts=Counter();scoped={};scope_counts=Counter()
    for w in m['works']:
        for ri,r in enumerate(ix.work(w['id'])['records']):
            rs=byrec.get((w['i'],ri))
            if not rs:continue
            source=r['sa'].encode();require(digest(source)==r['sha256'],'archive digest')
            stream=base64.b64decode(r['ids']);blocked={x[0] for x in r['markers']+r['guards']}|{x['index'] for x in r['features']}
            # Split each record into runs; only whitespace boundaries skipped.
            loc={};runs=[];run=bytearray()
            for j,x in enumerate(stream):
                if j in blocked or (x>52 and x not in (54,55)):
                    if run:runs.append(bytes(run));run=bytearray()
                elif x!=54:
                    loc[j]=(len(runs),len(run));run.append(x)
            if run:runs.append(bytes(run))
            for k,o in rs:
                i=k[0];row=remaining[k];s=forms[i]['surface']
                require(row[6]==r['sha256'] and source[o[3]:o[3]+o[4]]==s.encode(),'archive span')
                t,ft=parse_chunk(s)
                scope='clean' if not o[9] else 'avagraha_only' if not ft and AV in t and all(x<=52 or x==AV for x in t) else 'other_marked'
                status[k]=scope;counts[scope]+=1
                if i in SCOPES:
                    before=source[:o[3]].decode();after=source[o[3]+o[4]:].decode()
                    require(not ft and scope_context(i,w['id'],r['ref'],before,after) and scope_replay(i)==t,'scoped source candidate mismatch: '+str(k))
                    scoped[k]=SCOPES[i][0];scope_counts[i]+=1
                if scope=='other_marked':continue
                targets[i]=t
                a=o[7];b=a+o[8]-1
                if a not in loc or b not in loc or loc[a][0]!=loc[b][0]:continue
                n,x=loc[a];y=loc[b][1]+1;run=runs[n]
                if run[x:y]!=t or x<FLANK or y+FLANK>len(run):continue
                pat=run[x-FLANK:y+FLANK]
                patterns[w['id']][pat[:FLANK]].append((pat,k))
                counts['context_eligible']+=1
    require(len(status)==len(remaining),'occurrence coverage')
    require(scope_counts==Counter({i:v[3] for i,v in SCOPES.items()}),'scope count mismatch')
    # Independent replay of previously generated marked candidates.
    replayed={};sources=[]
    for sub in ('heritage','heritage/loop','heritage/sandhi'):
        d=out/sub;raw=(d/'manifest.json').read_bytes();q=json.loads(raw);f=q['files'][2];b=(d/f['name']).read_bytes()
        require(digest(b)==f['sha256'],'candidate source checksum')
        sources.append(dict(collection=sub,manifest_sha256=digest(raw),file_sha256=digest(b)))
        for i,aa,limited in json.loads(gzip.decompress(b)):
            if i not in targets or AV not in targets[i]:continue
            for ci,a in enumerate(aa):
                counts['candidate_paths_examined']+=1
                try:candidate_replay(a,targets[i])
                except (ValueError,KeyError):counts['candidate_paths_not_independently_replayed']+=1;continue
                counts['candidate_paths_replayed']+=1
                replayed.setdefault(i,[]).append([sub,ci,limited])
    # Search all available pinned same-work original-text or commentary shards
    # using context and whole written units, not mere dictionary resemblance.
    hits=defaultdict(list);witnesses=[]
    for name in SOURCES:
        d=out/name;raw=(d/'manifest.json').read_bytes();man=json.loads(raw)
        for w in man['works']:
            pats=patterns.get(w['work'])
            if not pats:continue
            sh=w.get('shard',w);file=sh.get('name',sh.get('file'));b=(d/file).read_bytes()
            require(digest(b)==sh['sha256'],'witness checksum')
            payload=json.loads(gzip.decompress(b));sid=len(witnesses)
            witnesses.append(dict(collection=name,work=w['work'],file=file,sha256=sh['sha256'],manifest_sha256=digest(raw),source=w['source']))
            for section,rs in [('records',payload['records']),('verse_context',payload.get('verse_context',[]))]:
                for ri,r in enumerate(rs):
                    if r.get('uncertain'):continue
                    text=r.get('iast',r.get('text'))
                    if text is None:continue
                    require(digest(text.encode())==r['sha256'],'witness record checksum')
                    counts['witness_records']+=1
                    for run,sp in source_runs(text,'iast' if 'iast' in r else 'devanagari'):
                        if len(run)<2*FLANK+2:continue
                        starts={v[0]:v for v in sp};ends={v[1]:v for v in sp}
                        for x in range(len(run)-2*FLANK-1):
                            for pat,k in pats.get(run[x:x+FLANK],()):
                                if not run.startswith(pat,x):continue
                                a=x+FLANK;z=x+len(pat)-FLANK
                                if a not in starts or z not in ends:continue
                                ba,bz=starts[a][2],ends[z][3]
                                cuts=[v[1]-a for v in sp if a<=v[0] and v[1]<z]
                                h=[sid,section,ri,r['sha256'],ba,bz-ba,cuts,r.get('tier',section)]
                                if h not in hits[k] and len(hits[k])<12:hits[k].append(h)
    rows=[]
    for k in sorted(remaining):
        i=k[0];hs=hits.get(k,[]);rr=replayed.get(i,[])
        split=any(h[6] for h in hs)
        counts['exact_witness_occurrences']+=bool(hs)
        counts['written_boundary_occurrences']+=split
        counts['independent_marked_candidate_occurrences']+=bool(rr)
        counts['both_witness_and_replay']+=bool(hs and rr)
        counts['open_without_either']+=not(hs or rr)
        rows.append([list(k),status[k],hs,bool(rr),scoped.get(k)])
    counts['new_contextual_candidates']=len(scoped)
    counts['remaining_open_after_scoped_candidates']=len(rows)-len(scoped)
    return dict(version=1,scoped_sources={str(i):list(v) for i,v in SCOPES.items()},parent_manifest_sha256=digest(pm),parent_receipt_sha256=p['file']['sha256'],
                counts=dict(counts),candidate_sources=sources,witnesses=witnesses,
                candidate_replays=[[i,v] for i,v in sorted(replayed.items())],
                scope='Whole written source units with eight exact native tokens either side; avagraha retained. Independent scoped path replay is conditional, not contextual selection. No accent or unknown glyph inferred.',
                rows=rows)

def page(report):
    e=html.escape;c=report['counts'];m,forms=verified_forms(OUT)
    rows=[]
    for k,scope,hs,replay,scoped in report['rows']:
        if not (scoped or any(h[6] for h in hs)):continue
        i,wi,ri,off=k;w=m['works'][wi];surface=forms[i]['surface']
        cuts=sorted({tuple(h[6]) for h in hs if h[6]})
        t,_=parse_chunk(surface)
        def render(b):
            return ''.join("'" if x==55 else roman['iast'][x] for x in b)
        divisions=[]
        for cut in cuts:
            points=(0,)+cut+(len(t),)
            divisions.append(' | '.join(render(t[a:b]) for a,b in zip(points,points[1:])))
        link=f'../../index.html#{w["id"]}/{ri+1}'
        text='; '.join(divisions)
        source=SCOPES[i][2] if scoped else report['witnesses'][next(h[0] for h in hs if h[6])]['source']
        rows.append(f'<tr><td>{e(surface)}</td><td>{e(scoped or "")}</td><td>{e(text)}</td><td><a href="{e(link,quote=True)}">{e(w["name"])} · {ri+1}</a></td><td><a href="{e(source,quote=True)}">Witness</a></td></tr>')
    return f'''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>VARṆA · Residual witness audit</title><link rel="stylesheet" href="../../style.css"><style>main{{max-width:1150px;margin:auto;padding:1.5rem}}td,th{{padding:.45rem;text-align:left;border-bottom:1px solid #ccc}}table{{width:100%}}input{{padding:.6rem;width:min(100%,25rem)}}</style></head><body><header><a href="../index.html">Knowledge index</a></header><main><h1>Residual witness and replay audit</h1><p>All 13,078 open occurrences were checked without modifying archived text or assuming a unique parse. {c['new_contextual_candidates']} additional scoped divisions are supported by Sanskrit passage evidence. Other results are conditional replay or written-boundary evidence only.</p><table><tbody>{''.join(f'<tr><th>{e(k.replace("_"," "))}</th><td>{v:,}</td></tr>' for k,v in c.items())}</tbody></table><p>{e(report['scope'])}</p><p><a href="manifest.json">Manifest and source references</a> · <a href="receipt.json.gz">Occurrence-level evidence ledger</a></p><h2>Contextual divisions and witness spacing</h2><label for="q">Filter Sanskrit or work</label> <input id="q" type="search"><table><thead><tr><th>Archive form</th><th>Scoped candidate</th><th>Witness spacing (not a parse)</th><th>Locus</th><th>Evidence</th></tr></thead><tbody id="results">{''.join(rows)}</tbody></table><p>Exact context and written division are distinct from a proven morphological or Vedic accent analysis. No accent inference is performed.</p></main><script>document.getElementById("q").addEventListener("input",e=>{{const q=e.target.value.normalize("NFC").toLowerCase();for(const r of document.querySelectorAll("#results tr"))r.hidden=!r.textContent.normalize("NFC").toLowerCase().includes(q);}});</script></body></html>'''

def main():
    p=argparse.ArgumentParser();p.add_argument('--write',action='store_true');a=p.parse_args()
    r=build();print(json.dumps(r['counts'],ensure_ascii=False),flush=True)
    m={k:v for k,v in r.items() if k not in ('rows','candidate_replays')}
    if a.write:
        DEST.mkdir(exist_ok=True);b=gzip.compress(canonical_json(r),mtime=0);b=b[:9]+bytes([255])+b[10:]
        (DEST/'receipt.json.gz').write_bytes(b);m['file']={'name':'receipt.json.gz','sha256':digest(b),'bytes':len(b)}
        (DEST/'manifest.json').write_bytes(canonical_json(m));(DEST/'index.html').write_text(page(r))
    else:
        m0=json.loads((DEST/'manifest.json').read_bytes());b=(DEST/'receipt.json.gz').read_bytes()
        require(digest(b)==m0['file']['sha256'] and gzip.decompress(b)==canonical_json(r),'published receipt mismatch')
        require({k:v for k,v in m0.items() if k!='file'}==m and (DEST/'index.html').read_text()==page(r),'published report mismatch')
if __name__=='__main__':main()
