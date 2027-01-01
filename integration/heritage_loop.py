"""Bounded multi-pass Heritage candidate search. Exact replay, never select a parse."""
import argparse, collections, gzip, json, sqlite3, subprocess, sys
from pathlib import Path
from functools import lru_cache
import xml.etree.ElementTree as ET
from integration.heritage_evidence import PIN,native,iast,slp,OUT
from integration.knowledge_index import PANINI,verified_forms,canonical_json,parse_chunk
from integration.derivational_evidence import read
from integration.knowledge_expansion import pack_json
from integration.varna_locus import digest
from reference.adapters import roman

CAP=8
MAXLEN=80
PASSES=(2,3,4,6)
def junctions(panini):
    assert subprocess.check_output(['git','-C',str(panini),'rev-parse','HEAD'],text=True).strip()==PANINI
    sys.path.insert(0,str(panini/'sanskrit-engine' if (panini/'sanskrit-engine').is_dir() else panini))
    from sanskrit_engine.sandhi import join_tokens
    from sanskrit_engine.stop_sandhi import join_stops,PLACE
    from sanskrit_engine.phonology import parse,VOWELS
    sv={roman['slp1'][i] for i,v in roman['iast'].items() if v in VOWELS}
    inv={v:roman['slp1'][i] for i,v in roman['iast'].items() if i<=48}
    cs=set('kKgGNcCjJYwWqQRtTdDnpPbBmyrlvSzsh')
    voiced=set('gGjJqQdDbBNYRNnmrylvh')
    out={mode:collections.defaultdict(set) for mode in ('internal','external')}
    for mode,j in out.items():
        for x in sorted(sv):
            for y in sorted(sv):
                try:r=join_tokens((iast(x),),(iast(y),),boundary=mode)
                except ValueError:continue
                if r.output:j[''.join(inv[t] for t in parse(r.output))].add((x,y,tuple(a.rule for a in r.steps)))
            for y in cs:j[x+y].add((x,y,()))
        if mode=='internal':
            # No mutation posited for already identical internal consonant boundaries.
            for x in cs:
                for y in cs|sv:j[x+y].add((x,y,()))
        else:
            for x in sorted(cs):
                if iast(x) not in PLACE:continue
                for y in sorted(cs|sv):
                    r=join_stops(iast(x),iast(y),pada_boundary=True,samhita=True)
                    if r.output:j[''.join(inv[t] for t in parse(r.output))].add((x,y,tuple(a.rule for a in r.trace)))
            # Previously qualified conditional junctions, plus retained r before haś.
            for y in voiced:
                j['o'+y].add(('as',y,('8.2.66','6.1.114','6.1.87')))
                j['r'+y].add(('r',y,()))
            for y in cs-{'h'}:j['M'+y].add(('m',y,('8.3.23',)))
            for x in ('e','o'):j[x+"'"].add((x,'a',('6.1.109',)))
            j["o'"].add(('as','a',('8.2.66','6.1.113','6.1.87','6.1.109')))
    return {m:{z:tuple(sorted(v)) for z,v in j.items()} for m,j in out.items()}

def inventory(src):
    assert digest(src.read_bytes())==PIN
    initial={};final={};n=0
    with gzip.open(src,'rb') as f:
        events=ET.iterparse(f,events=('start','end'));_,root=next(events)
        for ev,e in events:
            if ev!='end' or e.tag not in ('f','pv'):continue
            n+=1
            if e.tag=='f':
                s=e.get('form','');st=e.find('s')
                if st is not None and native(s):
                    stem=st.get('stem','')
                    if native(stem.split('#',1)[0]):
                        tags=tuple(x.tag for x in e if x.tag!='s')
                        if 'iic' in tags and len(s)>=3:initial.setdefault(s,stem)
                        if len(s)>=2 and set(tags)&{'na','pa','v','uf','vu','ab'}:final.setdefault(s,stem)
            root.clear()
    return initial,final,n

def leaves(t):
    if len(t)==2:return [t]
    return leaves(t[0])+leaves(t[1])
def rules(t):
    if len(t)==2:return []
    return rules(t[0])+rules(t[1])+list(t[5])
def replay(t,table):
    if len(t)==2:return t[0]
    l,r=replay(t[0],table),replay(t[1],table)
    x,y,z,rr=t[2:]
    if not l.endswith(x) or not r.startswith(y) or (x,y,tuple(rr)) not in table.get(z,()):raise ValueError('unlicensed junction')
    return l[:-len(x)]+z+r[len(y):]

def search_form(s,initial,final,j,mode,depth):
    # DP over both branches; each recursive surface is strictly shorter.
    # A bounded result is not an exhaustive analysis.
    budget=12000;limited=False
    @lru_cache(None)
    def solve(w,end,n):
        nonlocal budget,limited
        budget-=1
        if budget<0:limited=True;return ()
        d=final if end or mode=='external' else initial
        ans=[]
        if w in d:ans.append((w,d[w]))
        if n<=1 or len(w)<4:return tuple(ans)
        for i in range(len(w)):
            for width in (1,2,3):
                z=w[i:i+width]
                if len(z)!=width:continue
                for x,y,rr in j.get(z,()):
                    l=w[:i]+x;r=y+w[i+width:]
                    if min(len(l),len(r))<2 or max(len(l),len(r))>=len(w):continue
                    for a in solve(l,mode=='external',n-1):
                        na=len(leaves(a))
                        if na>=n:continue
                        for b in solve(r,end,n-na):
                            t=(a,b,x,y,z,rr)
                            if t not in ans:
                                ans.append(t)
                                if len(ans)>=CAP+1:limited=True;return tuple(ans[:CAP])
                    if budget<0:return tuple(ans)
        return tuple(ans)
    results=[]
    for w,terminal in [(s,[])]+([(s[:-1]+x,['8.3.15']+(['8.2.66'] if x=='s' else [])) for x in ('s','r')] if s.endswith('H') else []):
        for t in solve(w,True,depth):
            if len(t)==2:continue
            assert replay(t,j)==w
            if terminal:assert w[:-1]+'H'==s
            result=(t,terminal)
            if result not in results:results.append(result)
            if len(results)>=CAP:limited=True;break
        if len(results)>=CAP:break
    return results,limited

def build(src,panini,out=OUT):
    sub=out/'heritage';parent=(sub/'manifest.json').read_bytes();pm=json.loads(parent)
    m,forms=verified_forms(out);queue=read(sub,pm['files'][1])
    initial,final,n=inventory(src);js=junctions(panini)
    print('inventory',n,len(initial),len(final),flush=True)
    targets={}; marked={}
    for i,s,n,c in queue:
        if c:
            k=bytes.fromhex(forms[i]['native'])
            if all(x<=48 for x in k):targets[i]=slp(k)
        else:
            k,ft=parse_chunk(s)
            if not ft and 55 in k and all(x<=48 or x==55 for x in k):marked[i]=''.join("'" if x==55 else roman['slp1'][x] for x in k)
    rows=[];markedrows=[];gained=set();mg=set();counts=collections.Counter();passes=[]
    for depth in PASSES:
        stage=collections.Counter()
        for i,s,n,c in queue:
            if (c and i in gained) or (not c and i in mg):continue
            target=(targets if c else marked).get(i)
            if not target or len(target)>MAXLEN:continue
            stage['examined_forms']+=1
            result=[];limited=False
            for mode in (('internal','external') if c else ('external',)):
                ts,lim=search_form(target,initial,final,js[mode],mode,depth);limited|=lim
                for t,terminal in ts:
                    ls=leaves(t);parts=[x[0] for x in ls];stems=[x[1] for x in ls]
                    result.append(dict(kind='heritage_compound' if mode=='internal' else 'heritage_external_sandhi',left=native(parts[0]).hex(),right=''.join(native(x).hex() for x in parts[1:]),left_lemmas=[iast(stems[0].split('#',1)[0])],right_lemmas=[iast(x.split('#',1)[0]) for x in stems[1:]],members=[iast(x) for x in parts],heritage_members=parts,heritage_stems=stems,tree=t,terminal_rules=terminal,rules=rules(t)+terminal,boundary='conditional candidate; exact binary-tree replay; lexical witness, not contextual parse'))
            if limited:stage['limited_forms']+=1
            if not result:continue
            if len(result)>CAP:limited=True;result=result[:CAP]
            if c:
                rows.append([i,[],result,limited]);gained.add(i);stage['new_occurrences']+=n;stage['new_forms']+=1
            else:
                markedrows.append([i,result,limited]);mg.add(i);stage['marked_candidate_occurrences']+=n
        passes.append(dict(depth=depth,**stage));counts.update(stage);print(passes[-1],flush=True)
    nq=[r for r in queue if r[0] not in gained]
    counts.update(covered_occurrences=pm['counts']['covered_occurrences']+counts['new_occurrences'],unresolved_occurrences=sum(r[2] for r in nq),clean_remaining=sum(r[2] for r in nq if r[3]),marked_remaining=sum(r[2] for r in nq if not r[3]))
    assert counts['covered_occurrences']+counts['unresolved_occurrences']==m['counts']['occurrences']
    dest=sub/'loop';dest.mkdir(exist_ok=True)
    manifest=dict(version=1,parent_sha256=digest(parent),source_sha256=PIN,panini_commit=PANINI,passes=passes,counts=dict(counts),limits=dict(max_native=MAXLEN,candidates=CAP,depths=PASSES,states_per_search=12000),files=[pack_json(dest/'analysis.json.gz',sorted(rows)),pack_json(dest/'remaining.json.gz',nq),pack_json(dest/'marked.json.gz',sorted(markedrows))])
    (dest/'manifest.json').write_bytes(canonical_json(manifest));print(dict(counts),flush=True)
def db(out,path):
    sub=out/'heritage'/'loop';m=json.loads((sub/'manifest.json').read_bytes())
    with sqlite3.connect(path) as c:
        c.executescript('CREATE TABLE heritage_loop_candidate(form_id INTEGER,kind TEXT,payload TEXT);CREATE INDEX heritage_loop_form ON heritage_loop_candidate(form_id);CREATE TABLE heritage_loop_marked(form_id INTEGER,payload TEXT);')
        for i,aa,ss,_ in read(sub,m['files'][0]):
            for a in aa+ss:c.execute('INSERT INTO heritage_loop_candidate VALUES (?,?,?)',(i,a['kind'],json.dumps(a,ensure_ascii=False)))
        for i,ss,_ in read(sub,m['files'][2]):c.execute('INSERT INTO heritage_loop_marked VALUES (?,?)',(i,json.dumps(ss,ensure_ascii=False)))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('panini',type=Path);a=p.parse_args();build(a.source,a.panini)
