"""Additive exact source-range and licensed derivational candidates. No contextual selection."""
import argparse,gzip,json,re,sqlite3,subprocess,sys
from collections import Counter,defaultdict
from functools import lru_cache
from pathlib import Path
from integration.knowledge_index import PANINI,canonical_json,verified_forms,parse_chunk
from integration.attested_analysis import OUT
from integration.knowledge_expansion import pack_json
from integration.varna_locus import digest
from reference.adapters import roman

def read(out,f):
    b=(out/f['name']).read_bytes();assert digest(b)==f['sha256'];return json.loads(gzip.decompress(b))

def build(source,panini,out):
    assert subprocess.check_output(['git','-C',str(panini),'rev-parse','HEAD'],text=True).strip()==PANINI
    assert not subprocess.check_output(['git','-C',str(panini),'diff','--name-only','HEAD'],text=True).strip()
    sys.path.insert(0,str(panini))
    import sanskrit_engine as p
    from sanskrit_engine.phonology import parse,VOWELS
    from sanskrit_engine import neuter,feminine,nominals
    from sanskrit_engine.sandhi import join_tokens
    fwd={**roman['iast'],55:"'"};rev={v:k for k,v in fwd.items()}
    def render(k):return ''.join(fwd[t] for t in k)
    @lru_cache(300000)
    def key(s):
        if not re.fullmatch(r"[a-zāīūṛṝḷḹṅñṭḍṇśṣṃḥḻ']+",s):return b''
        try:
            k=bytes(rev[t] for part in re.split("(')",s) if part for t in ([part] if part=="'" else parse(part)))
            return k if render(k)==s else b''
        except (ValueError,KeyError):return b''
    m,forms=verified_forms(out);parent=(out/'reverse-manifest.json').read_bytes();pm=json.loads(parent)
    full=json.loads((out/'full-manifest.json').read_bytes());assert pm['parent_sha256']==digest((out/'full-manifest.json').read_bytes())
    queue=read(out,pm['files'][1]);files=read(out,full['files'][1])
    clean=defaultdict(list);marked=defaultdict(list);audit=[];stats=Counter()
    for i,s,n,_ in queue:
        z=forms[i]
        if z['clean'] and n==len(z['occ']):clean[bytes.fromhex(z['native'])].append(i)
        count=len(z['occ'])-z['clean']
        if count:
            t,ft=parse_chunk(s)
            typ='explicit_avagraha_only' if 55 in t and not ft and all(x<=52 or x==55 for x in t) else 'accent_or_nasal_feature' if ft else 'opaque_or_other'
            audit.append([i,typ,count,t.hex()]);stats[typ]+=count
            if any(ord(ch) in (0x951,0x952,0x953,0x954) or 0x1cd0<=ord(ch)<=0x1cff for ch in s):stats['written_vedic_extension_occurrences']+=count
            if typ=='explicit_avagraha_only' and key(render(t))==t:marked[t].append(i)
    want=set(clean)|set(marked);target_text={render(k):k for k in want if all(x in fwd for x in k) and key(render(k))==k}
    prefixes={k[:i] for k in clean for i in range(1,len(k))}
    rows=defaultdict(list);ranges=defaultdict(dict);stems={};known={}
    # Exact MWT records are upstream annotations, not reconstructions.
    for fid,(name,h) in enumerate(files):
        raw=(source/name).read_bytes();assert digest(raw)==h,name
        sent='';pending=[];tokens={}
        def flush():
            if not sent:return
            for no,s,k in pending:
                a,b=map(int,no.split('-'))
                members=[tokens.get(t) for t in range(a,b+1)]
                if not all(members) or any(x[2] in ('PUNCT','X','SYM','_') for x in members):continue
                # Keep all distinct upstream analyses up to explicit cap.
                signature=tuple(tuple(x) for x in members)
                d=ranges[k]
                if signature in d:d[signature]['attestations']+=1;continue
                if len(d)>=32:stats['range_candidates_over_cap']+=1;continue
                d[signature]=dict(lemma=' + '.join(x[1] for x in members),kind='attested_surface_span',features=['DCS explicit token range'],rules=[],concept=None,source='Exact written saṃhitā span; upstream member annotations, not a contextual selection',range_witness=[fid,sent,no],written=s,members=[list(x) for x in members],attestations=1)
        for line in raw.decode().splitlines():
            if line.startswith('# sent_id = '):
                flush();sent=line[12:].strip();pending=[];tokens={};continue
            if not line or line.startswith('#'):continue
            c=line.split('\t')
            if len(c)!=10 or not sent:continue
            no,word,lemma,pos,_,feat,*_=c
            if '-' in no:
                if word in target_text and re.fullmatch(r'\d+-\d+',no):pending.append((no,word,target_text[word]))
                continue
            if not no.isdigit() or pos in ('PUNCT','X','SYM','_'):continue
            # Store tokens only within sentence, including the literal upstream MISC field.
            tokens[int(no)]=(word,lemma,pos,feat,c[9])
            k=key(word);lk=key(lemma)
            if not k or not lk:continue
            w=[fid,sent,no]
            if len(k)>=3:known.setdefault(k,(lemma,w))
            if pos in ('NOUN','PROPN','ADJ','NUM') and len(lk)>=3:stems.setdefault(lk,(lemma,w))
        flush()
        if fid%4000==0:print('source files',fid,'exact span types',len(ranges),flush=True)
    print('source inventory verified',len(files),'range types',len(ranges),'stems',len(stems),flush=True)
    for k,d in ranges.items():rows[k].extend(d.values())
    def add_derivation(request,kind,base,qualification=None,gender=None):
        try:r=p.derive_prakriya(request)
        except (ValueError,KeyError,NotImplementedError):return
        if not r.completed:return
        rules=list(dict.fromkeys(x.rule for x in r.steps))
        def add(surface,cell,tr):
            k=key(surface)
            if k not in clean:return
            z=dict(lemma=base,kind=kind,features=[request.relation,request.affix]+list(cell),rules=rules+tr,concept=None,source='Conditional Pāṇinian forward replay; relation and contextual reading not asserted',request=dict(base=base,relation=request.relation,affix=request.affix),derived_stem=r.output,inflection=list(cell))
            if qualification:z['stem_witness']=qualification
            if z not in rows[k]:rows[k].append(z)
        stats[kind+'_completed_requests']+=1
        add(r.output,(),[])
        if gender:
            fn={'Neut':neuter.inflect_neuter,'Fem':feminine.inflect_ap,'Masc':nominals.inflect}[gender]
            for c in nominals.CASES:
                for n in nominals.NUMBERS:
                    try:d=fn(r.output,c,n)
                    except (ValueError,KeyError,NotImplementedError):continue
                    add(d.output,(gender,c,n),[x.rule for x in d.trace])
    for root,rel,aff,gender in [('bhū','prior','ktvā',None),('kṛ','prior','ktvā',None),('bhū','past_agent','ktavatu',None),('kṛ','agent','tṛc',None),('kṛ','obligation','tavya','Neut'),('paṭh','obligation','anīyar','Neut')]+[(x,'purpose','tumun',None) for x in ('bhū','kṛ','paṭh','aj')]:
        add_derivation(p.KrtRequest(root,rel,'Enumerated supported root and conditional relation',aff),'reverse_krt',root,gender=gender)
        if gender: add_derivation(p.KrtRequest(root,rel,'Enumerated supported root and conditional relation',aff),'reverse_krt',root,gender='Masc')
    # The source stem qualifies only the base; the proposed abstract relation is not asserted.
    for k,(lemma,w) in sorted(stems.items()):
        if lemma.endswith('a') and (k+key('tv') in prefixes or k+key('t') in prefixes):
            for aff,g in [('tva','Neut'),('tal','Fem')]:
                add_derivation(p.TaddhitaRequest(lemma,'abstract_property','Attested nominal base; conditional relation',aff),'reverse_taddhita',lemma,w,g)
        if lemma in ('nara','dakṣa'):
            add_derivation(p.TaddhitaRequest(lemma,'descendant','Attested nominal base; conditional relation',''),'reverse_taddhita',lemma,w)
        if lemma in ('go','dhana','jñāna','uras'):
            add_derivation(p.TaddhitaRequest(lemma,'possession','Attested nominal base; conditional relation','matup'),'reverse_taddhita',lemma,w)
    # Extend prior recursive compound search to deeper nodes. All leaf attestations
    # remain distinct; no semantic relation or samāsa class is inferred.
    vowels={i for i,v in fwd.items() if v in VOWELS};j=defaultdict(set)
    for a in vowels:
        for b in vowels:
            r=join_tokens((fwd[a],),(fwd[b],),boundary='internal')
            if r.output and (z:=key(r.output)):j[z].add((a,b,tuple(x.rule for x in r.steps)))
    CAP=8;DEPTH=4;LMAX=48
    @lru_cache(150000)
    def solve(t,final,depth):
        d=known if final else stems;ans=[];limited=False
        if t in d and len(t)>=3:
            lemma,w=d[t];ans.append(dict(native=t.hex(),lemmas=[lemma],leaf=True,corpus_witness=w))
        if depth==0 or len(t)<5:return tuple(ans),limited
        def combine(l,r,rules):
            nonlocal limited
            if len(l)<3 or len(r)<3 or len(l)>=len(t) or len(r)>=len(t):return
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
                for a,b,rules in sorted(j.get(t[cut:cut+width],())):combine(t[:cut]+bytes([a]),bytes([b])+t[cut+width:],rules)
            if len(ans)>=CAP:limited=True;break
        return tuple(ans),limited
    from integration.attested_analysis import group_trees
    results=[];gained=set();used=set();marked_rows=[]
    def collect(t):
        if t['leaf']:used.add(t['corpus_witness'][0])
        else:collect(t['left']);collect(t['right'])
    for idx,(k,ids) in enumerate(sorted(clean.items())):
        aa=rows[k];groups=[];limited=False
        # Deeper search only if no stronger evidence exists, as before.
        if not aa and 5<=len(k)<=LMAX:
            tt,limited=solve(k,True,DEPTH);groups,overflow=group_trees([t for t in tt if not t['leaf']]);limited|=overflow
        elif not aa and len(k)>LMAX:limited=True
        for i in ids:
            n=forms[i]['clean']
            if limited:stats['limited_forms']+=1
            if not(aa or groups):continue
            results.append([i,aa,groups,limited]);gained.add(i);stats['new_clean_occurrences']+=n
            for kind in set(a['kind'] for a in aa):stats[kind+'_occurrences']+=n
            if groups:stats['recursive_occurrences']+=n
            stats['recursive_groups']+=len(groups)
            for a in aa:
                for field in ('range_witness','stem_witness'):
                    if field in a:used.add(a[field][0])
            for g in groups:
                for t in g['trees']:collect(t)
        if idx%2000==0:print('recursive targets',idx,'of',len(clean),'covered',stats['new_clean_occurrences'],flush=True)
    for k,ids in sorted(marked.items()):
        if not ranges[k]:continue
        aa=list(ranges[k].values())
        for a in aa:used.add(a['range_witness'][0])
        for i in ids:
            marked_rows.append([i,aa]);stats['marked_avagraha_parallel_occurrences']+=len(forms[i]['occ'])-forms[i]['clean']
    nq=[]
    for i,s,n,b in queue:
        if i in gained:n-=forms[i]['clean']
        if n:nq.append([i,s,n,b])
    stats.setdefault('written_vedic_extension_occurrences',0)
    stats.update(new_forms=len(gained),covered_occurrences=pm['counts']['covered_occurrences']+stats['new_clean_occurrences'],unresolved_occurrences=sum(x[2] for x in nq),source_files=len(files),marked_audit_occurrences=sum(x[2] for x in audit),range_candidate_rows=sum(len(aa) for _,aa,_,_ in results if aa and aa[0]['kind']=='attested_surface_span'),marked_parallel_forms=len(marked_rows))
    assert stats['covered_occurrences']+stats['unresolved_occurrences']==m['counts']['occurrences']
    results.sort();marked_rows.sort()
    man=dict(version=1,parent_sha256=digest(parent),panini_commit=PANINI,dcs_commit=full['dcs_commit'],dcs_source=full['dcs_source'],dcs_attribution=full['dcs_attribution'],dcs_license=full['dcs_license'],sources={str(i):files[i] for i in sorted(used)},counts=dict(stats),limits=dict(depth=DEPTH,length=LMAX,per_node=CAP,range_candidates=32),files=[pack_json(out/'derivation-analysis.json.gz',results),pack_json(out/'derivation-remaining.json.gz',nq),pack_json(out/'derivation-marked.json.gz',marked_rows),pack_json(out/'derivation-marked-audit.json.gz',audit)])
    (out/'derivation-manifest.json').write_bytes(canonical_json(man));print(json.dumps(stats),flush=True)

def db(out,path):
    m=json.loads((out/'derivation-manifest.json').read_bytes());assert m['parent_sha256']==digest((out/'reverse-manifest.json').read_bytes())
    with sqlite3.connect(path) as c:
        c.executescript('CREATE TABLE derivational_candidate(form_id INTEGER,kind TEXT,payload TEXT);CREATE INDEX derivation_form ON derivational_candidate(form_id);CREATE TABLE derivational_marked(form_id INTEGER,payload TEXT);')
        for i,aa,gg,_ in read(out,m['files'][0]):
            for a in aa:c.execute('INSERT INTO derivational_candidate VALUES(?,?,?)',(i,a['kind'],json.dumps(a,ensure_ascii=False)))
            for g in gg:c.execute('INSERT INTO derivational_candidate VALUES(?,?,?)',(i,'recursive_compound',json.dumps(g,ensure_ascii=False)))
            for a in aa:c.execute('INSERT INTO analysis VALUES(?,?,?,?,?,?,?)',(i,a['lemma'],a['kind'],None,json.dumps(a['features']),json.dumps(a['rules']),None))
        for i,aa in read(out,m['files'][2]):c.execute('INSERT INTO derivational_marked VALUES(?,?)',(i,json.dumps(aa,ensure_ascii=False)))
if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('source',type=Path);ap.add_argument('panini',type=Path);ap.add_argument('--out',type=Path,default=OUT);a=ap.parse_args();build(a.source,a.panini,a.out)
