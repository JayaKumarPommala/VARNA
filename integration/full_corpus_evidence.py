"""Pinned full DCS candidate pass; direct and bounded recursive evidence, never contextual selection."""
import argparse, gzip, hashlib, json, re, subprocess, sys, sqlite3
from collections import Counter, defaultdict
from functools import lru_cache
from pathlib import Path
from integration.attested_analysis import OUT,PIN,read_attested,group_trees
from integration.knowledge_index import PANINI,canonical_json
from integration.knowledge_expansion import read_overlay,pack_json
from integration.varna_locus import digest
from reference.adapters import roman
def build(source,git_tree,panini,out):
    assert subprocess.check_output(['git','-C',str(panini),'rev-parse','HEAD'],text=True).strip()==PANINI
    assert subprocess.check_output(['git','-C',str(git_tree),'rev-parse','HEAD'],text=True).strip()==PIN
    sys.path.insert(0,str(panini))
    from sanskrit_engine.phonology import parse,VOWELS
    from sanskrit_engine.sandhi import join_tokens
    forward=roman['iast'];reverse={v:k for k,v in forward.items()}
    @lru_cache(500000)
    def key(s):
        if not re.fullmatch(r'[a-zāīūṛṝḷḹṅñṭḍṇśṣṃḥ]+',s):return b''
        try:
            k=bytes(reverse[x] for x in parse(s))
            return k if ''.join(forward[x] for x in k)==s else b''
        except (ValueError,KeyError):return b''
    m,forms,e,overlay=read_overlay(out)
    for i,aa,ss in overlay:forms[i]['analyses'].extend(aa);forms[i]['splits']=ss
    a,ar=read_attested(out)
    for i,aa,tt,_ in ar:forms[i]['analyses'].extend(aa);forms[i]['recursive']=tt
    parent=(out/'parallel-manifest.json').read_bytes();p=json.loads(parent)
    f=p['files'][0];raw=(out/f['name']).read_bytes();assert digest(raw)==f['sha256']
    for i,aa in json.loads(gzip.decompress(raw)):forms[i]['analyses'].extend(aa)
    old={i for i,f in enumerate(forms) if f['analyses'] or f.get('splits') or f.get('recursive')}
    targets=defaultdict(list);concepts=defaultdict(set)
    for i,f in enumerate(forms):
        if i not in old and f['clean']:targets[bytes.fromhex(f['native'])].append(i)
        for x in f['analyses']:
            if x['concept']:concepts[x['lemma']].add(x['concept'])
    tree=dict((path,meta.split()[2]) for meta,path in (line.split('\t',1) for line in subprocess.check_output(['git','-C',str(git_tree),'-c','core.quotePath=false','ls-tree','-r','HEAD:dcs/data/conllu/files'],text=True).splitlines()) if path.endswith('.conllu'))
    files=[];direct=defaultdict(dict);known={};stems={};counts=Counter()
    for file in sorted(source.rglob('*.conllu')):
        rel=file.relative_to(source).as_posix();raw=file.read_bytes()
        assert hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()==tree[rel],rel
        fid=len(files);files.append([rel,digest(raw)]);sid=''
        for line in raw.decode().splitlines():
            if line.startswith('# sent_id = '):sid=line[12:].strip()
            if not line or line[0]=='#':continue
            cs=line.split('\t')
            if len(cs)!=10 or not cs[0].isdigit() or not sid:continue
            no,word,lemma,pos,_,feat,*_=cs
            if pos in ('PUNCT','X','SYM','_'):continue
            k=key(word);lk=key(lemma)
            if not k or not lk:continue
            counts['source_tokens']+=1
            w=[fid,sid,no]
            # One existence witness per member; not claiming all possible members or POS.
            if len(k)>=3:known.setdefault(k,(lemma,w))
            if pos in ('NOUN','PROPN','ADJ','NUM') and len(lk)>=3:stems.setdefault(lk,(lemma,w))
            if k in targets:
                v=direct[k].setdefault((lemma,pos,feat),[0,w]);v[0]+=1
        if len(files)%2000==0:print('scanned',len(files),'files',counts['source_tokens'],'tokens',flush=True)
    assert len(files)==len(tree)
    print('full corpus verified',len(files),len(known),len(stems),flush=True)
    j=defaultdict(set);vowels={i for i,v in forward.items() if v in VOWELS}
    for x in vowels:
        for y in vowels:
            r=join_tokens((forward[x],),(forward[y],),boundary='internal')
            if r.output and (z:=key(r.output)):j[z].add((x,y,tuple(q.rule for q in r.steps)))
    # Dynamic parser uses explicit leaf attestations, both branchings, exact forward licensed junctions.
    # Limit per subproblem; any hit to cap propagates incompleteness, no selection.
    CAP=8; LMAX=40; DEPTH=3
    @lru_cache(160000)
    def solve(t,final,depth):
        d=known if final else stems;ans=[];limited=False
        if t in d and len(t)>=3:
            lemma,w=d[t];ans.append(dict(native=t.hex(),lemmas=[lemma],leaf=True,corpus_witness=w))
        if depth==0 or len(t)<5:return tuple(ans),limited
        def combine(l,r,rules):
            nonlocal limited
            if len(l)<3 or len(r)<3 or len(l)>=len(t) or len(r)>=len(t):return
            # Avoid recursive searches at every impossible partition when depth=1.
            if depth==1 and (l not in stems or r not in (known if final else stems)):return
            aa,al=solve(l,False,depth-1);bb,bl=solve(r,final,depth-1)
            limited|=al or bl
            for u in aa:
                for v in bb:
                    n=dict(native=t.hex(),left=u,right=v,rules=list(rules),leaf=False)
                    if n not in ans:
                        if len(ans)>=CAP:limited=True;return
                        ans.append(n)
        for cut in range(2,len(t)-1):
            l,r=t[:cut],t[cut:]
            if not(l[-1] in vowels and r[0] in vowels):combine(l,r,())
            for width in (1,2,3):
                if cut+width>=len(t):continue
                for x,y,rules in sorted(j.get(t[cut:cut+width],())):combine(t[:cut]+bytes([x]),bytes([y])+t[cut+width:],rules)
            if len(ans)>=CAP:limited=True;break
        return tuple(ans),limited
    rows=[];new=set();stats=Counter()
    for idx,(k,ids) in enumerate(targets.items()):
        aa=[]
        for (lemma,pos,feat),(n,w) in sorted(direct.get(k,{}).items()):
            c=sorted(concepts[lemma]);aa.append(dict(lemma=lemma,kind='dcs_full_candidate',features=[pos]+([] if feat in ('_','') else feat.split('|')),rules=[],concept=c[0] if len(c)==1 else None,source='DCS whole-corpus exact unsandhied form, not contextual alignment',full_witness=w,attestations=n))
        # Direct matches retain exact source evidence; do not speculate splitting those.
        tt=[];limited=False
        if not aa and 5<=len(k)<=LMAX:
            t,limited=solve(k,True,DEPTH);tt=[n for n in t if not n['leaf']]
        elif not aa and len(k)>LMAX:limited=True
        groups,overflow=group_trees(tt);limited|=overflow
        for i in ids:
            n=forms[i]['clean']
            if aa or groups or limited:rows.append([i,aa,groups,limited])
            if aa or groups:new.add(i)
            if aa:stats['direct_occurrences']+=n
            if groups:stats['compound_occurrences']+=n;stats['compound_groups']+=len(groups)
            if limited:stats['limited_forms']+=1
        if idx%4000==0:print('candidate pass',idx,'/',len(targets),stats,flush=True)
    rows.sort();covered=sum(forms[i]['clean'] for i in old|new)
    assert covered==p['counts']['covered_occurrences']+stats['direct_occurrences']+stats['compound_occurrences']
    queue=[]
    for i,f in enumerate(forms):
        n=len(f['occ'])-(f['clean'] if i in old|new else 0)
        if n:queue.append([i,f['surface'],n,bool(f['clean'])])
    queue.sort(key=lambda x:(-x[2],x[0]));assert sum(x[2] for x in queue)==m['counts']['occurrences']-covered
    stats.update(source_tokens=counts['source_tokens'],source_files=len(files),source_works=len({s.split('/')[0] for s,_ in files}),new_forms=len(new),covered_occurrences=covered,unresolved_occurrences=m['counts']['occurrences']-covered)
    # Retain only source locators actually used by the published candidates in the browser manifest.
    used=set()
    def collect(n):
        if n['leaf']:used.add(n['corpus_witness'][0])
        else:collect(n['left']);collect(n['right'])
    for _,aa,gs,_ in rows:
        for x in aa:used.add(x['full_witness'][0])
        for g in gs:
            for t in g['trees']:collect(t)
    # Shared tree objects may appear repeatedly: remap each witness list once.
    ix={f:i for i,f in enumerate(sorted(used))};seen=set()
    def remap(w):
        if id(w) not in seen:seen.add(id(w));w[0]=ix[w[0]]
    def rewrite(n):
        if n['leaf']:remap(n['corpus_witness'])
        else:rewrite(n['left']);rewrite(n['right'])
    for _,aa,gs,_ in rows:
        for x in aa:remap(x['full_witness'])
        for g in gs:
            for t in g['trees']:rewrite(t)
    man=dict(version=1,parent_sha256=digest(parent),dcs_commit=PIN,dcs_source=p['dcs_source'],dcs_attribution=p['dcs_attribution'],dcs_license=p['dcs_license'],sources=[files[f] for f in sorted(used)],counts=dict(stats),limits=dict(depth=DEPTH,length=LMAX,members_per_node=CAP),analysis_files=[pack_json(out/f'full-analysis-{i//1200:02}.json.gz',rows[i:i+1200]) for i in range(0,len(rows),1200)],files=[pack_json(out/'full-remaining.json.gz',queue),pack_json(out/'full-source-audit.json.gz',files)])
    (out/'full-manifest.json').write_bytes(canonical_json(man));print(json.dumps(stats),flush=True)
def db(out,path):
    """Add full evidence to a database already containing the prior parallel layer."""
    m=json.loads((out/'full-manifest.json').read_bytes())
    assert m['parent_sha256']==digest((out/'parallel-manifest.json').read_bytes())
    with sqlite3.connect(path) as c:
        c.executescript('CREATE TABLE full_dcs_attestation(form_id INTEGER,payload TEXT);CREATE TABLE full_compound_candidate(form_id INTEGER,tree TEXT);CREATE TABLE full_search_limit(form_id INTEGER PRIMARY KEY);')
        for f in m['analysis_files']:
            raw=(out/f['name']).read_bytes();assert digest(raw)==f['sha256']
            for i,aa,gs,limited in json.loads(gzip.decompress(raw)):
                for x in aa:
                    c.execute('INSERT INTO full_dcs_attestation VALUES (?,?)',(i,json.dumps(x,ensure_ascii=False)))
                    c.execute('INSERT INTO analysis VALUES (?,?,?,?,?,?,?)',(i,x['lemma'],x['kind'],None,json.dumps(x['features']),json.dumps(x['rules']),x['concept']))
                c.executemany('INSERT INTO full_compound_candidate VALUES (?,?)',[(i,json.dumps(g,ensure_ascii=False)) for g in gs])
                if limited:c.execute('INSERT INTO full_search_limit VALUES (?)',(i,))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('git_tree',type=Path);p.add_argument('panini',type=Path);p.add_argument('--out',type=Path,default=OUT);a=p.parse_args();build(a.source,a.git_tree,a.panini,a.out)
