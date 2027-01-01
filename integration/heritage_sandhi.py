"""Additional source-backed boundary paths; exact output, not contextual parse."""
import argparse, collections, json, sqlite3
from functools import lru_cache
from pathlib import Path
from integration.heritage_loop import inventory,junctions,leaves,replay,rules,CAP,MAXLEN
from integration.heritage_evidence import PIN,native,iast,slp,OUT
from integration.knowledge_index import PANINI,verified_forms,canonical_json,parse_chunk
from integration.derivational_evidence import read
from integration.knowledge_expansion import pack_json
from integration.varna_locus import digest
from reference.adapters import roman

# The left suffix includes the conditioning vowel for rules which need it.
# Rules apply only at a hypothesized pada boundary, never to canonical source.
def extended_junctions(panini):
    js=junctions(panini)
    j=collections.defaultdict(set,{k:set(v) for k,v in js['external'].items()})
    sv='aAiIuUfFxXeEoO';short='aiufx';long='AIUFXeEoO'
    voiced='gGjJqQdDbBNYQRnmrylvh'
    cs='kKgGNcCjJYwWqQRtTdDnpPbBmyrlvSzsh'
    def add(z,x,y,rr=()):j[z].add((x,y,tuple(rr)))
    for y in sv:
        # 8.3.23 is consonant-conditioned; before a vowel, retain m.
        add('m'+y,'m',y);add('r'+y,'r',y)
        for v in 'iIuUfFxX':
            add(v+'r'+y,v+'s',y,('8.2.66',))
        for n in 'NRn':
            for v in short:add(v+n+n+y,v+n,y,('8.3.32',))
            for v in long:add(v+n+y,v+n,y)
    for y in voiced:
        if y!='r':
            for v in 'iIuUfFxX':add(v+'r'+y,v+'s',y,('8.2.66',))
        # Dental nasal retained before these voiced non-palatal, non-retroflex
        # consonants; no obligatory place substitution is asserted here.
        if y in 'gGdDbBmnvyh':add('n'+y,'n',y)
    for y in 'tT':
        add('s'+y,'s',y,('8.2.66','8.3.15','8.3.34'))
    for y in 'cC':
        add('S'+y,'s',y,('8.2.66','8.3.15','8.3.34','8.4.40'))
    for y in 'wW':
        add('z'+y,'s',y,('8.2.66','8.3.15','8.3.34','8.4.41'))
    # Optional pada-final parasavarṇa of anusvāra, with explicit stop place.
    for nasal,stops in [('N','kKgG'),('Y','cCjJ'),('R','wWqQ'),('n','tTdD'),('m','pPbB')]:
        for y in stops:add(nasal+y,'m',y,('8.3.23','8.4.58','8.4.59'))
    # As in the preceding registry, outputs from the base vowel and stop engine
    # are kept; this extension adds conditioned, not unconditional, substitutions.
    js['external']={z:tuple(sorted(v)) for z,v in j.items()}
    return js

def search(s,initial,final,j,mode,depth,budget=6000):
    limited=False
    maxwidth=max(map(len,j))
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
            for width in range(1,maxwidth+1):
                z=w[i:i+width]
                if len(z)!=width:continue
                for x,y,rr in j.get(z,()):
                    l=w[:i]+x;r=y+w[i+width:]
                    if min(len(l),len(r))<2 or max(len(l),len(r))>=len(w):continue
                    # Try actual leaf witnesses first; otherwise recurse only when
                    # the remaining member budget permits both branches.
                    for a in solve(l,mode=='external',n-1):
                        na=len(leaves(a))
                        if na>=n:continue
                        for b in solve(r,end,n-na):
                            t=(a,b,x,y,z,rr)
                            if t not in ans:
                                ans.append(t)
                                if len(ans)>CAP:limited=True;return tuple(ans[:CAP])
                    if budget<0:return tuple(ans)
        return tuple(ans)
    results=[]
    for w,terminal in [(s,[])]+([(s[:-1]+x,['8.3.15']+(['8.2.66'] if x=='s' else [])) for x in ('s','r')] if s.endswith('H') else []):
        for t in solve(w,True,depth):
            if len(t)==2:continue
            assert replay(t,j)==w
            if terminal:assert w[:-1]+'H'==s
            if (t,terminal) not in results:results.append((t,terminal))
            if len(results)>=CAP:limited=True;break
        if len(results)>=CAP:break
    return results,limited

def build(src,panini,out=OUT):
    sub=out/'heritage'/'loop';parent=(sub/'manifest.json').read_bytes();pm=json.loads(parent)
    m,forms=verified_forms(out);queue=read(sub,pm['files'][1]);initial,final,n=inventory(src);js=extended_junctions(panini)
    print('inventory',n,len(initial),len(final),flush=True)
    targets={};marked={}
    for i,s,n,c in queue:
      if c:
        k=bytes.fromhex(forms[i]['native'])
        if all(x<=48 for x in k):targets[i]=slp(k)
      else:
        k,ft=parse_chunk(s)
        if not ft and 55 in k and all(x<=48 or x==55 for x in k):marked[i]=''.join("'" if x==55 else roman['slp1'][x] for x in k)
    # Avoid rediscovering marked candidates already present in earlier Heritage passes.
    prev=out/'heritage';old=json.loads((prev/'manifest.json').read_bytes())
    seenmarked={i for i,*_ in read(prev,old['files'][2])}|{i for i,*_ in read(sub,pm['files'][2])}
    rows=[];markedrows=[];gained=set();mg=set(seenmarked);counts=collections.Counter();passes=[]
    for depth in (2,3,4,6,8):
      stage=collections.Counter()
      for i,s,n,c in queue:
        if (c and i in gained) or (not c and i in mg):continue
        target=(targets if c else marked).get(i)
        if not target or len(target)>MAXLEN:continue
        stage['examined_forms']+=1
        result=[];limited=False
        modes=('external',) if depth<8 or not c else ('external','internal')
        for mode in modes:
            ts,lim=search(target,initial,final,js[mode],mode,depth);limited|=lim
            for t,terminal in ts:
                ls=leaves(t);parts=[x[0] for x in ls];stems=[x[1] for x in ls]
                result.append(dict(kind='heritage_compound' if mode=='internal' else 'heritage_external_sandhi',left=native(parts[0]).hex(),right=''.join(native(x).hex() for x in parts[1:]),left_lemmas=[iast(stems[0].split('#',1)[0])],right_lemmas=[iast(x.split('#',1)[0]) for x in stems[1:]],members=[iast(x) for x in parts],heritage_members=parts,heritage_stems=stems,tree=t,terminal_rules=terminal,rules=rules(t)+terminal,boundary='conditional pada/internal candidate; exact replay, not contextual derivation'))
        if limited:stage['limited_forms']+=1
        if not result:continue
        if len(result)>CAP:result=result[:CAP];limited=True
        if c:rows.append([i,[],result,limited]);gained.add(i);stage['new_occurrences']+=n;stage['new_forms']+=1
        else:markedrows.append([i,result,limited]);mg.add(i);stage['marked_candidate_occurrences']+=n
      passes.append(dict(depth=depth,**stage));counts.update(stage);print(passes[-1],flush=True)
    nq=[r for r in queue if r[0] not in gained]
    counts.update(covered_occurrences=pm['counts']['covered_occurrences']+counts['new_occurrences'],unresolved_occurrences=sum(r[2] for r in nq),clean_remaining=sum(r[2] for r in nq if r[3]),marked_remaining=sum(r[2] for r in nq if not r[3]))
    assert counts['covered_occurrences']+counts['unresolved_occurrences']==m['counts']['occurrences']
    dest=out/'heritage'/'sandhi';dest.mkdir(exist_ok=True)
    sutras=panini/'sanskrit-engine/sanskrit_engine/data/sutranI.tsv'
    if not sutras.exists():sutras=panini/'sanskrit_engine/data/sutranI.tsv'
    wanted={'8.2.66','8.3.15','8.3.23','8.3.32','8.3.34','8.4.40','8.4.41','8.4.58','8.4.59'}
    evidence=dict(line.split('\t',1) for line in sutras.read_text().splitlines() if line.split('\t')[0] in wanted)
    assert set(evidence)==wanted
    manifest=dict(version=1,parent_sha256=digest(parent),source_sha256=PIN,panini_commit=PANINI,rule_source_sha256=digest(sutras.read_bytes()),sutras=evidence,passes=passes,counts=dict(counts),limits=dict(max_native=MAXLEN,candidates=CAP,depths=[2,3,4,6,8],states_per_search=6000),files=[pack_json(dest/'analysis.json.gz',sorted(rows)),pack_json(dest/'remaining.json.gz',nq),pack_json(dest/'marked.json.gz',sorted(markedrows))])
    (dest/'manifest.json').write_bytes(canonical_json(manifest));print(dict(counts),flush=True)
def db(out,path):
    sub=out/'heritage'/'sandhi';m=json.loads((sub/'manifest.json').read_bytes())
    with sqlite3.connect(path) as c:
        c.executescript('CREATE TABLE heritage_sandhi_candidate(form_id INTEGER,kind TEXT,payload TEXT);CREATE INDEX heritage_sandhi_form ON heritage_sandhi_candidate(form_id);CREATE TABLE heritage_sandhi_marked(form_id INTEGER,payload TEXT);')
        for i,aa,ss,_ in read(sub,m['files'][0]):
            for a in aa+ss:c.execute('INSERT INTO heritage_sandhi_candidate VALUES (?,?,?)',(i,a['kind'],json.dumps(a,ensure_ascii=False)))
        for i,ss,_ in read(sub,m['files'][2]):c.execute('INSERT INTO heritage_sandhi_marked VALUES (?,?)',(i,json.dumps(ss,ensure_ascii=False)))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('panini',type=Path);a=p.parse_args();build(a.source,a.panini)
