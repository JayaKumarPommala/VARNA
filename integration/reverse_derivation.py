"""Reverse candidates from pinned, independently witnessed Pāṇini forward replay."""
import argparse,gzip,json,re,subprocess,sys,sqlite3
from pathlib import Path
from collections import Counter,defaultdict
from functools import lru_cache
from integration.knowledge_index import PANINI,canonical_json,verified_forms
from integration.attested_analysis import OUT
from integration.knowledge_expansion import pack_json
from integration.varna_locus import digest
from reference.adapters import roman

def build(source,panini,out):
    assert subprocess.check_output(['git','-C',str(panini),'rev-parse','HEAD'],text=True).strip()==PANINI
    assert not subprocess.check_output(['git','-C',str(panini),'diff','--name-only','HEAD'],text=True).strip()
    sys.path.insert(0,str(panini))
    from sanskrit_engine import nominals,neuter,feminine
    from sanskrit_engine.phonology import parse,VOWELS
    from sanskrit_engine.sandhi import join_tokens
    from sanskrit_engine.stop_sandhi import join_stops,PLACE
    fwd=roman['iast'];rev={v:k for k,v in fwd.items()}
    @lru_cache(400000)
    def key(s):
        if not re.fullmatch(r'[a-zāīūṛṝḷḹṅñṭḍṇśṣṃḥ]+',s):return b''
        try:
            k=bytes(rev[x] for x in parse(s))
            return k if render(k)==s else b''
        except (ValueError,KeyError):return b''
    def render(k):return ''.join(fwd[x] for x in k)
    m,forms=verified_forms(out)
    parent=(out/'full-manifest.json').read_bytes();pm=json.loads(parent)
    def read(f):
        raw=(out/f['name']).read_bytes();assert digest(raw)==f['sha256'];return json.loads(gzip.decompress(raw))
    queue=read(pm['files'][0]);files=read(pm['files'][1])
    targets=defaultdict(list)
    for i,_,n,_ in queue:
        f=forms[i]
        if f['clean'] and n==len(f['occ']):targets[bytes.fromhex(f['native'])].append(i)
    prefixes={k[:i] for k in targets for i in range(1,len(k))}
    cases=dict(Nom='nominative',Acc='accusative',Voc='vocative',Ins='instrumental',Dat='dative',Abl='ablative',Gen='genitive',Loc='locative')
    numbers=dict(Sing='singular',Dual='dual',Plur='plural')
    funcs=dict(Masc=nominals.inflect,Neut=neuter.inflect_neuter,Fem=feminine.inflect_ap)
    known={};qualified={};attempted=set();counts=Counter()
    for fid,(path,h) in enumerate(files):
        raw=(source/path).read_bytes();assert digest(raw)==h,path
        sent=''
        for line in raw.decode().splitlines():
            if line.startswith('# sent_id = '):sent=line[12:].strip()
            if not line or line.startswith('#'):continue
            cols=line.split('\t')
            if len(cols)!=10 or not cols[0].isdigit() or not sent:continue
            no,word,lemma,pos,_,feat,*_=cols
            if pos in ('PUNCT','X','SYM','_'):continue
            k=key(word)
            if not k:continue
            ft=dict(z.split('=',1) for z in feat.split('|') if '=' in z)
            w=[fid,sent,no]
            # Cpd-tagged members are not independent word-boundary evidence.
            if ft.get('Case')!='Cpd' and (len(k)>=2 or pos in ('PART','ADV','INTJ')):
                known.setdefault(k,(lemma,pos,w))
            if pos not in ('NOUN','PROPN','ADJ','NUM'):continue
            g,c,n=ft.get('Gender'),cases.get(ft.get('Case')),numbers.get(ft.get('Number'))
            if g not in funcs or not c or not n or (lemma,g) in qualified:continue
            if not lemma.endswith('ā' if g=='Fem' else 'a'):continue
            lk=key(lemma)
            if len(lk)<2 or lk[:-1] not in prefixes:continue
            sig=(lemma,g,c,n,word)
            if sig in attempted:continue
            attempted.add(sig)
            # Nontrivial attested cell required to qualify the class hypothesis.
            if word==lemma:continue
            try:r=funcs[g](lemma,c,n)
            except (ValueError,KeyError,NotImplementedError):continue
            if r.output==word:qualified[lemma,g]=dict(word=word,case=c,number=n,witness=w)
        if fid%4000==0:print('source files',fid,'qualified',len(qualified),flush=True)
    print('verified sources',len(files),'word inventory',len(known),'qualified',len(qualified),flush=True)
    rows=defaultdict(list)
    for (lemma,g),w in sorted(qualified.items()):
        for c in nominals.CASES:
            for n in nominals.NUMBERS:
                try:r=funcs[g](lemma,c,n)
                except (ValueError,KeyError,NotImplementedError):continue
                k=key(r.output)
                if k not in targets:continue
                rows[k].append(dict(lemma=lemma,kind='reverse_nominal',features=[g,c,n],rules=list(dict.fromkeys(s.rule for s in r.trace)),concept=None,source='Qualified regular-class hypothesis; pinned forward suP replay, not contextual selection',qualification=w))
    # Finite requests use engine-licensed cells, including Karmani and Bhave,
    # and reviewed lexical preverbs, always subject to completed exact replay.
    import sanskrit_engine as engine
    from sanskrit_engine import gana_045 as g
    from sanskrit_engine.lexical_native_042 import PE,NU
    from sanskrit_engine.families_050 import PREFIXES,junction
    sm=roman['slp1'];sk={''.join(sm[x] for x in k) for k in targets if all(x in sm for x in k)}
    for profile in g.profiles().values():
        for (voice,la),(pattern,ops) in profile.licenses.items():
            if la=='Let':continue # contextual Vedic cells are not inferred
            for cell in range(9):
                try:
                    op,end=pattern.split(ops,cell);word=g.stem(profile.base,profile.gana,op)+end
                    if la in g.PAST and pattern.name!='RV augmentless':word=g.augment(word)
                    if profile.code in PREFIXES and ('review-050' in profile.flags or 'review-051' in profile.flags):
                        for prefix in reversed(PREFIXES[profile.code]):word,_=junction(prefix,word)
                    if word not in sk and not (word.endswith('s') and word[:-1]+'H' in sk):continue
                    for prayoga in (('Karmani','Bhave') if voice=='k' else ('Kartari',)):
                        req=engine.LexicalTinanta(engine.RootRef(profile.code),la,PE[cell//3],NU[cell%3],g.P if voice=='p' else g.A,prayoga)
                        d=engine.derive_prakriya(req)
                        if not d.completed:continue
                        k=key(d.output)
                        if k in targets:
                            a=dict(lemma=g.iast(profile.base),root=profile.code,kind='reverse_finite',features=[la,PE[cell//3],NU[cell%3],voice,prayoga],rules=list(dict.fromkeys(x.rule for x in d.steps)),concept=None,source='Pinned licensed tiṅ cell; exact replay, contextual tense and voice not selected')
                            if a not in rows[k]:rows[k].append(a)
                except (ValueError,KeyError,NotImplementedError):continue
    # Only actual external junctions supported by the pinned segmenter.
    j=defaultdict(set)
    for x,a in fwd.items():
        for y,b in fwd.items():
            try:
                if a in VOWELS and b in VOWELS:
                    r=join_tokens((a,),(b,),boundary='external');rules=tuple(s.rule for s in r.steps)
                elif a in PLACE:
                    r=join_stops(a,b,pada_boundary=True,samhita=True);rules=tuple(s.rule for s in r.trace)
                elif a in VOWELS and b not in VOWELS:
                    j[bytes([x,y])].add((x,y,()));continue
                else:continue
                if r.output and (z:=key(r.output)):j[z].add((x,y,rules))
            except (ValueError,KeyError,NotImplementedError):continue
    CAP=32
    def replay(l,r):
        x,y=fwd[l[-1]],fwd[r[0]]
        if x in VOWELS and y in VOWELS:return join_tokens(tuple(fwd[t] for t in l),tuple(fwd[t] for t in r),boundary='external').output
        if x in PLACE:return join_stops(render(l),render(r),pada_boundary=True,samhita=True).output
        if x in VOWELS and y not in VOWELS:return render(l+r)
    @lru_cache(120000)
    def solve(k,depth):
        result=[];limited=False
        if k in known:result.append(((k,),()))
        if depth<=1:return tuple(result),limited
        for cut in range(len(k)):
            for width in (1,2,3):
                if cut+width>len(k):continue
                for x,y,rules in sorted(j.get(k[cut:cut+width],())):
                    l=k[:cut]+bytes([x]);r=bytes([y])+k[cut+width:]
                    if r not in known or len(l)>=len(k) or len(r)>=len(k):continue
                    # Final junction is left-associated; do not infer an underlying compound.
                    ll,lim=solve(l,depth-1);limited|=lim
                    if not ll:continue
                    try:
                        if (outword:=replay(l,r)) is None or key(outword)!=k:continue
                    except (ValueError,KeyError,NotImplementedError):continue
                    for members,rr in ll:
                        c=(members+(r,),rr+(rules,))
                        if c in result:continue
                        if len(result)<CAP:result.append(c)
                        else:limited=True
        return tuple(result),limited
    records=[];gained=set()
    for k,ids in sorted(targets.items()):
        aa=rows[k];ss=[];limited=False
        candidates,limited=solve(k,3)
        for members,rr in candidates:
            if len(members)<2:continue
            # Store the full ordered segmentation as well as legacy two-sided display fields.
            z=dict(kind='reverse_external_sandhi',left=members[0].hex(),right=b''.join(members[1:]).hex(),left_lemmas=[known[members[0]][0]],right_lemmas=[known[t][0] for t in members[1:]],boundary='external; conditional saṃhitā replay',rules=[v for step in rr for v in step],junction_rules=[list(s) for s in rr],witnesses=[known[t][2] for t in members],members=[render(t) for t in members],member_native=[t.hex() for t in members])
            ss.append(z)
        if not(aa or ss):continue
        for i in ids:
            n=forms[i]['clean'];gained.add(i);records.append([i,aa,ss,limited])
            counts['new_occurrences']+=n
            if any(a['kind']=='reverse_nominal' for a in aa):counts['nominal_occurrences']+=n
            if any(a['kind']=='reverse_finite' for a in aa):counts['finite_occurrences']+=n
            if aa:counts['morphological_occurrences']+=n
            if ss:counts['sandhi_occurrences']+=n
            if aa and ss:counts['overlap_occurrences']+=n
            counts['nominal_candidates']+=sum(a['kind']=='reverse_nominal' for a in aa);counts['finite_candidates']+=sum(a['kind']=='reverse_finite' for a in aa);counts['sandhi_candidates']+=len(ss);counts['three_word_candidates']+=sum(len(x['members'])==3 for x in ss)
            counts['limited_forms']+=int(limited)
    records.sort();newq=[]
    for i,s,n,c in queue:
        if i in gained:n-=forms[i]['clean']
        if n:newq.append([i,s,n,c])
    counts.update(new_forms=len(gained),source_files=len(files),qualified_stems=len(qualified),covered_occurrences=pm['counts']['covered_occurrences']+counts['new_occurrences'],unresolved_occurrences=sum(x[2] for x in newq))
    assert counts['covered_occurrences']+counts['unresolved_occurrences']==m['counts']['occurrences']
    used=set()
    for _,aa,ss,_ in records:
        for a in aa:
            if 'qualification' in a:used.add(a['qualification']['witness'][0])
        for s in ss:used.update(w[0] for w in s['witnesses'])
    manifest=dict(version=1,parent_sha256=digest(parent),panini_commit=PANINI,dcs_commit=pm['dcs_commit'],dcs_source=pm['dcs_source'],dcs_attribution=pm['dcs_attribution'],dcs_license=pm['dcs_license'],sources={str(i):files[i] for i in sorted(used)},counts=dict(counts),limits=dict(external_members=3,sandhi_candidates_per_form=CAP),files=[pack_json(out/'reverse-analysis.json.gz',records),pack_json(out/'reverse-remaining.json.gz',newq)])
    (out/'reverse-manifest.json').write_bytes(canonical_json(manifest))
    print(json.dumps(counts),flush=True)

def db(out,path):
    m=json.loads((out/'reverse-manifest.json').read_bytes())
    assert m['parent_sha256']==digest((out/'full-manifest.json').read_bytes())
    f=m['files'][0];raw=(out/f['name']).read_bytes();assert digest(raw)==f['sha256']
    with sqlite3.connect(path) as c:
        c.executescript('CREATE TABLE reverse_candidate(form_id INTEGER,kind TEXT,payload TEXT);CREATE INDEX reverse_form ON reverse_candidate(form_id);')
        for i,aa,ss,_ in json.loads(gzip.decompress(raw)):
            for x in aa+ss:c.execute('INSERT INTO reverse_candidate VALUES (?,?,?)',(i,x['kind'],json.dumps(x,ensure_ascii=False)))
            for x in aa:c.execute('INSERT INTO analysis VALUES (?,?,?,?,?,?,?)',(i,x['lemma'],x['kind'],None,json.dumps(x['features']),json.dumps(x['rules']),None))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('panini',type=Path);p.add_argument('--out',type=Path,default=OUT);a=p.parse_args();build(a.source,a.panini,a.out)
