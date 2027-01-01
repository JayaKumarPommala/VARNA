"""Separate LGPL-LR Heritage resource: generated hypotheses, never contextual proof."""
import argparse, collections, gzip, hashlib, json, re, sqlite3, sys, subprocess
import xml.etree.ElementTree as ET
from pathlib import Path
from functools import lru_cache
from integration.knowledge_index import verified_forms, canonical_json, PANINI
from integration.derivational_evidence import read
from integration.knowledge_expansion import pack_json
from integration.varna_locus import digest
from integration.attested_analysis import OUT
from reference.adapters import roman

PIN='b47f05f5f91552284e71caf7d808415b9b1776087aeb778cddf001bf10f07955'
URL='https://sanskrit.uohyd.ac.in/SKT/DATA/XML/SL_morph.xml.gz'
SL={v:k for k,v in roman['slp1'].items() if k<=48}
IA=roman['iast']
def native(s):
    try:return bytes(SL[c] for c in s)
    except KeyError:return b''
def iast(s):
    return ''.join(IA[x] for x in native(s))
def slp(t):return ''.join(roman['slp1'][x] for x in t)
def structured(e):
    return [e.tag,dict(sorted(e.attrib.items())),[structured(x) for x in e]]

def build(src,panini,out=OUT):
    assert digest(src.read_bytes())==PIN
    assert subprocess.check_output(['git','-C',str(panini),'rev-parse','HEAD'],text=True).strip()==PANINI
    sys.path.insert(0,str(panini))
    from sanskrit_engine.sandhi import join_tokens
    from sanskrit_engine.phonology import VOWELS,parse
    m,forms=verified_forms(out); parent=(out/'derivation-manifest.json').read_bytes();pm=json.loads(parent)
    queue=read(out,pm['files'][1]);targets={i:slp(bytes.fromhex(forms[i]['native'])) for i,_,n,c in queue if c and n==forms[i]['clean']==len(forms[i]['occ'])}
    targetset=set(targets.values()); lookup=set(targetset);counts=collections.Counter()
    for s in targetset:
        if s.endswith('H'):lookup.update([s[:-1]+'s',s[:-1]+'r'])
    # Store only full inflected tags for whole-word hypotheses; preverbs and initial
    # compound stems are never claimed to be independently inflected pada forms.
    final={};initial={}; direct=collections.defaultdict(list)
    with gzip.open(src,'rb') as f:
        events=ET.iterparse(f,events=('start','end'));_,root=next(events)
        for ev,e in events:
            if ev!='end' or e.tag not in ('f','pv'):continue
            counts['xml_records']+=1
            s=e.get('form','');k=native(s)
            if not k:
                counts['unsupported_source_records']+=1
            elif e.tag=='f':
                stem=e.find('s');st=stem.get('stem','') if stem is not None else ''
                tags=[x for x in e if x.tag!='s']
                base=st.split('#',1)[0]
                if native(base) and tags:
                    full=[x for x in tags if x.tag in ('na','pa','v','uf','vu','ab')]
                    if any(x.tag=='iic' for x in tags) and len(s)>=3:
                        initial.setdefault(s,st)
                    if full and len(s)>=2:final.setdefault(s,st)
                    if full and s in lookup:
                        a=[s,st,[structured(x) for x in full]]
                        if a not in direct[s]:direct[s].append(a)
            root.clear()
    counts['initial_types']=len(initial);counts['terminal_types']=len(final)
    print('parsed',dict(counts),flush=True)
    # Pure internal vowel replay; no heuristic consonant mutation or fabricated lemma.
    vowels={roman['slp1'][i] for i,v in IA.items() if v in VOWELS}
    junction=collections.defaultdict(set)
    for x in sorted(vowels):
        for y in sorted(vowels):
            r=join_tokens((iast(x),),(iast(y),),boundary='internal')
            if r.output:
                try:z=''.join(roman['slp1'][next(i for i,v in IA.items() if v==t)] for t in parse(r.output))
                except (KeyError,StopIteration,ValueError):continue
                junction[z].add((x,y,tuple(a.rule for a in r.steps)))
    CAP=8
    @lru_cache(100000)
    def solve(s,end,depth):
        d=final if end else initial
        ans=[];limited=False
        if s in d:ans.append(([s],[d[s]],[]))
        if depth==0 or len(s)<5:return tuple(ans),limited
        def add(l,r,rules):
            nonlocal limited
            if min(len(l),len(r))<3 or max(len(l),len(r))>=len(s) or l not in initial:return
            rr,lim=solve(r,end,depth-1);limited|=lim
            for parts,stems,tr in rr:
                item=([l]+parts,[initial[l]]+stems,[list(rules)]+tr)
                if item not in ans:
                    if len(ans)>=CAP:limited=True;return
                    ans.append(item)
        for i in range(2,len(s)-1):
            if not(s[i-1] in vowels and s[i] in vowels):add(s[:i],s[i:],())
            for n in (1,2,3):
                if i+n>len(s):continue
                for x,y,rules in sorted(junction.get(s[i:i+n],())):add(s[:i]+x,y+s[i+n:],rules)
            if len(ans)>=CAP:limited=True;break
        return tuple(ans),limited
    # Restricted external rules: explicit boundary and exact reconstructible form.
    # No optional nasal substitution or unlicensed final consonant changes.
    external=collections.defaultdict(set)
    for x in sorted(vowels):
        for y in sorted(vowels):
            r=join_tokens((iast(x),),(iast(y),),boundary='external')
            if r.output:
                try:z=''.join(roman['slp1'][next(i for i,v in IA.items() if v==t)] for t in parse(r.output))
                except (KeyError,StopIteration,ValueError):continue
                external[z].add((x,y,tuple(a.rule for a in r.steps)))
    voiced=set('gGjJqQdDbBNYRNnmrylvh')
    consonants=set('kKgGNcCjJYwWqQRtTdDnpPbBmyrlvSzsh')
    # Only before consonants licensed by haś; no claimed general aḥ deletion.
    for y in sorted(voiced):external['o'+y].add(('as',y,('8.2.66','6.1.114','6.1.87')))
    for y in sorted(consonants):
        if y!='h':external['M'+y].add(('m',y,('8.3.23',)))
    for x in ('e','o'):external[x+"'"].add((x,'a',('6.1.109',)))
    external["o'"].add(('as','a',('8.2.66','6.1.113','6.1.87','6.1.109')))
    @lru_cache(140000)
    def words(s,depth):
        ans=[];limited=False
        if s in final:ans.append(([s],[final[s]],[]))
        if depth==0 or len(s)<3:return tuple(ans),limited
        def add(l,r,rules):
            nonlocal limited
            if min(len(l),len(r))<2 or max(len(l),len(r))>=len(s) or l not in final:return
            rr,lim=words(r,depth-1);limited|=lim
            for parts,stems,tr in rr:
                item=([l]+parts,[final[l]]+stems,[list(rules)]+tr)
                if item not in ans:
                    if len(ans)>=CAP:limited=True;return
                    ans.append(item)
        for i in range(1,len(s)-1):
            if s[i-1] in vowels and s[i] in consonants:add(s[:i],s[i:],())
            for n in (1,2,3):
                if i+n>len(s):continue
                for x,y,rules in sorted(external.get(s[i:i+n],())):add(s[:i]+x,y+s[i+n:],rules)
            if len(ans)>=CAP:limited=True;break
        return tuple(ans),limited
    def external_candidates(s):
        out=[];limited=False
        for variant,extra in [(s,[])]+([(s[:-1]+x,['8.3.15']+(['8.2.66'] if x=='s' else [])) for x in ('s','r')] if s.endswith('H') else []):
            sub,lim=words(variant,3);limited|=lim
            for parts,stems,tr in sub:
                if len(parts)<2:continue
                if len(out)>=CAP:limited=True;break
                out.append(dict(kind='heritage_external_sandhi',left=native(parts[0]).hex(),right=''.join(native(p).hex() for p in parts[1:]),left_lemmas=[iast(stems[0].split('#',1)[0])],right_lemmas=[iast(t.split('#',1)[0]) for t in stems[1:]],members=[iast(p) for p in parts],heritage_members=parts,heritage_stems=stems,junction_rules=tr,terminal_rules=extra,rules=[x for y in tr for x in y]+extra,boundary='conditional external saṃhitā segmentation; no contextual choice'))
        return out,limited
    rows=[]; gained=set()
    for i,s in targets.items():
        aa=[];ss=[];limited=False
        def form_candidates(w,rule):
            for literal,st,tags in direct.get(w,[]):
                lemma=iast(st.split('#',1)[0]);aa.append(dict(lemma=lemma,kind='heritage_morphology',features=[json.dumps(t,ensure_ascii=False,separators=(',',':')) for t in tags],rules=rule,concept=None,source='Heritage 3.84 generated form; conditional final visarga where indicated; not contextual proof',heritage=[literal,st,tags]))
        form_candidates(s,[])
        if s.endswith('H'):
            for x in ('s','r'):form_candidates(s[:-1]+x,['8.3.15']+(['8.2.66'] if x=='s' else []))
        if not aa and len(s)<=48:
            for variant,extra in [(s,[])]+([(s[:-1]+x,['8.3.15']+(['8.2.66'] if x=='s' else [])) for x in ('s','r')] if s.endswith('H') else []):
                sub,lim=solve(variant,True,3);limited|=lim
                for parts,stems,tr in sub:
                    if len(parts)<2:continue
                    if len(ss)>=CAP:limited=True;break
                    ss.append(dict(kind='heritage_compound',left=native(parts[0]).hex(),right=''.join(native(p).hex() for p in parts[1:]),left_lemmas=[iast(stems[0].split('#',1)[0])],right_lemmas=[iast(t.split('#',1)[0]) for t in stems[1:]],members=[iast(p) for p in parts],heritage_members=parts,heritage_stems=stems,junction_rules=tr,terminal_rules=extra,rules=[x for y in tr for x in y]+extra,boundary='conditional internal compound; Heritage iic and inflected terminal; right branching only'))
        elif not aa:limited=True
        if not aa and not ss and len(s)<=48:
            ss,lim=external_candidates(s);limited|=lim
        if limited:counts['limited_forms']+=1
        if not(aa or ss):continue
        n=forms[i]['clean'];gained.add(i);rows.append([i,aa,ss,limited]);counts['new_occurrences']+=n
        if aa:counts['morphology_occurrences']+=n
        if any(a['kind']=='heritage_compound' for a in ss):counts['compound_occurrences']+=n
        if any(a['kind']=='heritage_external_sandhi' for a in ss):counts['external_sandhi_occurrences']+=n
        if any(a['rules'] for a in aa):counts['conditional_visarga_occurrences']+=n
    marked=[]
    from integration.knowledge_index import parse_chunk
    for i,s,n,c in queue:
        if c:continue
        t,ft=parse_chunk(s)
        if 55 not in t or ft or any(x>48 and x!=55 for x in t):continue
        target=''.join("'" if x==55 else roman['slp1'][x] for x in t)
        if len(target)>48:continue
        cand,limited=external_candidates(target)
        if cand:marked.append([i,cand,limited]);counts['marked_avagraha_candidates']+=n
    nq=[[i,s,n,c] for i,s,n,c in queue if i not in gained]
    counts.update(new_forms=len(gained),covered_occurrences=pm['counts']['covered_occurrences']+counts['new_occurrences'],unresolved_occurrences=sum(r[2] for r in nq),marked_unchanged=5805)
    assert counts['covered_occurrences']+counts['unresolved_occurrences']==m['counts']['occurrences']
    sub=out/'heritage';sub.mkdir(exist_ok=True)
    man=dict(version=1,parent_sha256=digest(parent),source=URL,source_sha256=PIN,source_version='3.84 (2026-09-30)',copyright='Gérard Huet 1994–2026',license='LGPL-LR; see heritage/LICENSE.txt',modified='2026-12-31: selection, conversion and conditional candidate annotations',panini_commit=PANINI,counts=dict(counts),limits=dict(depth=3,max_native=48,compounds=CAP),files=[pack_json(sub/'analysis.json.gz',sorted(rows)),pack_json(sub/'remaining.json.gz',nq),pack_json(sub/'marked.json.gz',marked)])
    (sub/'manifest.json').write_bytes(canonical_json(man));print(json.dumps(counts),flush=True)
def db(out,path):
    sub=out/'heritage';m=json.loads((sub/'manifest.json').read_bytes());assert m['parent_sha256']==digest((out/'derivation-manifest.json').read_bytes())
    with sqlite3.connect(path) as c:
        c.execute('CREATE TABLE heritage_candidate(form_id INTEGER,kind TEXT,payload TEXT)')
        c.execute('CREATE INDEX heritage_form ON heritage_candidate(form_id)')
        c.execute('CREATE TABLE heritage_marked(form_id INTEGER,payload TEXT)')
        for i,cand,_ in read(sub,m['files'][2]):c.execute('INSERT INTO heritage_marked VALUES (?,?)',(i,json.dumps(cand,ensure_ascii=False)))
        for i,aa,ss,_ in read(sub,m['files'][0]):
            for a in aa+ss:c.execute('INSERT INTO heritage_candidate VALUES (?,?,?)',(i,a['kind'],json.dumps(a,ensure_ascii=False)))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('panini',type=Path);a=p.parse_args();build(a.source,a.panini)
