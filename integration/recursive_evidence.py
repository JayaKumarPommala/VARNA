"""Finite native chart over attested Sanskrit-Vedic lexical units.

No statistical ranking, inferred affix, accent deletion, or source rewrite.
Search completeness is only relative to the explicit junction vocabulary
and verified finite inventory; resource exhaustion is separate from no path.
"""
import argparse, gzip, hashlib, html, json, re
from collections import defaultdict, Counter
from functools import lru_cache
from pathlib import Path

from integration.knowledge_index import verified_forms, parse_chunk, canonical_json
from integration.varna_locus import digest, LocusIndex
from integration.residual_witness_replay import external, word, source_runs, OUT
from integration.compound_precision import junction, require, VOWELS
from reference.adapters import roman

DEST=OUT/'recursive-evidence'
PIN='e5254651453d43bc1ff297231ad412b191ef14d0'
URL='https://github.com/UniversalDependencies/UD_Sanskrit-Vedic/blob/master/sa_vedic-ud-test.conllu'
CAP=8
STATES=6000
MAXLEN=80
WORKS={'AU':'aitareya','BĀU':'brihadaranyaka','ChU':'chandogya','TU':'taittiriya','ŚvetU':'shvetashvatara'}
# The inventory and the rule execution are independent. An attested lemma
# isn't necessarily the historical root, and a tree isn't a semantic samāsa.
RU_A=('8.2.66','6.1.113','6.1.87','6.1.109')
PRONOUNS=(bytes([45,25,48]),bytes([39,25,48]))
VOWEL_RULES=[('6.1.101',),('6.1.87',),('6.1.88',),('6.1.77',),('6.1.78',)]
EXTERNAL_RULES=VOWEL_RULES+[('6.1.109',),('8.2.66','6.1.113','6.1.87','6.1.109'),
 ('8.2.66','6.1.114','6.1.87'),('8.2.66',),('8.3.23',),
 ('8.3.23','8.4.58','8.4.59'),('8.3.32',),('8.2.39',),('8.2.39','8.4.55'),
 ('8.2.66','8.3.15','8.3.34'),('8.2.66','8.3.15','8.3.34','8.4.40'),
 ('8.2.66','8.3.15','8.3.34','8.4.41')]

def join(l,r,rr,mode):
    if mode=='external' and tuple(rr)==RU_A and l in PRONOUNS:
        # saḥ / yaḥ are independently attested nominatives with s-final
        # underlying forms. Do not restore arbitrary visarga as s.
        return external(l[:-1]+bytes([45]),r,rr)
    if not rr and mode=='external':
        # Restrict unchanged external joins to uncontroversial vowel +
        # consonant. Other unchanged clusters require scoped rule evidence.
        require(l[-1] in VOWELS and r[0] not in VOWELS,'external identity scope')
    return junction(l,r,list(rr)) if mode=='internal' else external(l,r,rr)

@lru_cache(maxsize=2)
def transitions(mode):
    tab=defaultdict(set)
    for a in range(49):
        for b in range(49):
            l=bytes([a]);r=bytes([b])
            for rr in [()]+(VOWEL_RULES if mode=='internal' else EXTERNAL_RULES):
                try:z=join(l,r,rr,mode)
                except ValueError:continue
                tab[z].add((l,r,rr))
    if mode=='external':
        for l in PRONOUNS:
            r=bytes([25]);z=join(l,r,RU_A,mode)
            tab[z].add((l,r,RU_A))
        for a in VOWELS:
            for x in (4,14,19,45):
                for b in range(49):
                    l=bytes([a,x]);r=bytes([b])
                    for rr in EXTERNAL_RULES:
                        try:z=join(l,r,rr,mode)
                        except ValueError:continue
                        tab[z].add((l,r,rr))
    return {z:tuple(sorted(v)) for z,v in sorted(tab.items())}

def chart(target,initial,final,mode,cap=CAP,budget=STATES):
    """All branchings, including arbitrarily many members within length bound.

    Strictly shrinking surfaces are a termination invariant. Caps affect
    materialization, never are reported as unique or exhaustive solutions.
    """
    if len(target)>MAXLEN:return [],'length_limit',0
    table=transitions(mode);width=max(map(len,table));states=0;limited=False
    @lru_cache(None)
    def solve(w,end):
        nonlocal states,limited
        if states>=budget:
            limited=True
            return ()
        states+=1
        paths=[]
        allowed=final if end or mode=='external' else initial
        if len(w)>=2 and w in allowed:paths.append((w.hex(),))
        for cut in range(len(w)):
            for n in range(1,min(width,len(w)-cut)+1):
                for x,y,rr in table.get(w[cut:cut+n],()):
                    l=w[:cut]+x;r=y+w[cut+n:]
                    if min(len(l),len(r))<2 or max(len(l),len(r))>=len(w):continue
                    try:
                        if join(l,r,rr,mode)!=w:continue
                    except ValueError:continue
                    left=solve(l,False)
                    if not left:continue
                    right=solve(r,end)
                    for a in left:
                        for b in right:
                            t=(a,b,rr)
                            if t in paths:continue
                            paths.append(t)
                            if len(paths)>cap:
                                limited=True
                                return tuple(paths[:cap+1])
        return tuple(paths)
    trees=[x for x in solve(target,True) if len(x)==3]
    return trees[:cap], 'limited' if limited or len(trees)>cap else 'exhausted',states

def replay(t,initial,final,mode,end=True):
    if len(t)==1:
        w=bytes.fromhex(t[0]);require(len(w)>=2 and w in (final if end or mode=='external' else initial),'unattested leaf')
        return w
    require(len(t)==3,'bad tree')
    l=replay(t[0],initial,final,mode,False);r=replay(t[1],initial,final,mode,end)
    z=join(l,r,tuple(t[2]),mode)
    require(max(len(l),len(r))<len(z),'non-shrinking tree')
    return z

def leaves(t):
    if len(t)==1:return [t[0]]
    return leaves(t[0])+leaves(t[1])

def source(raw):
    require(hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()==PIN,'UD blob mismatch')
    records=[]
    for chunk in raw.decode().strip().split('\n\n'):
        meta={};rows=[]
        for line in chunk.splitlines():
            if line.startswith('# ') and '=' in line:
                k,v=line[2:].split('=',1);meta[k.strip()]=v.strip()
            elif not line.startswith('#'):
                c=line.split('\t')
                if len(c)==10 and c[0].isdigit():rows.append(c)
        if 'sent_id' in meta and 'citation_text' in meta:records.append((meta,rows))
    return records

def build(raw,out=OUT):
    records=source(raw)
    final=defaultdict(list);initial=defaultdict(list);all_tokens=defaultdict(list)
    for meta,rs in records:
        for c in rs:
            k=word(c[1],'iast')
            if not k or any(x>48 for x in k) or c[3] in ('PUNCT','X','SYM','_'):continue
            w=[meta['sent_id'],meta['citation_text'],meta.get('citation_chapter',''),c[0],c[1],c[2],c[3],c[5],c[9]]
            all_tokens[k].append(w)
            if len(k)<2:continue
            if 'Compound=Yes' in c[5] or 'Case=Cpd' in c[5]:initial[k].append(w)
            else:final[k].append(w)
    parent=out/'residual-witness-review';pm=(parent/'manifest.json').read_bytes();p=json.loads(pm)
    b=(parent/p['file']['name']).read_bytes();require(digest(b)==p['file']['sha256'],'parent receipt checksum')
    queue=[r for r in json.loads(gzip.decompress(b))['rows'] if r[4] is None]
    require(len(queue)==12994,'residual population')
    m,forms=verified_forms(out);counts=Counter();results={};used=set()
    for row in queue:
        k,scope,_,_,_=row;i=k[0]
        if scope=='other_marked':continue
        if i in results:continue
        t,ft=parse_chunk(forms[i]['surface'])
        if ft or not t or any(x>48 and x!=55 for x in t):continue
        hits=final.get(t,[])
        trees={};status={};states=0
        for mode in ('external','internal'):
            if mode=='internal' and 55 in t:continue
            ts,st,n=chart(t,initial,final,mode)
            for x in ts:
                require(replay(x,initial,final,mode)==t,'chart replay mismatch')
                used.update(leaves(x))
            trees[mode]=ts;status[mode]=st;states+=n
        if hits:used.add(t.hex())
        results[i]=dict(native=t.hex(),direct=bool(hits),trees=trees,status=status,states=states)
    rows=[];context=[]
    for r in queue:
        k,scope,_,_,_=r;i=k[0];d=results.get(i)
        if d is None:state='marked_not_analysed' if scope=='other_marked' else 'unsupported_native_scope'
        elif d['direct'] or any(d['trees'].values()):state='conditional_candidate'
        elif any(v!='exhausted' for v in d['status'].values()):state='search_limited'
        else:state='no_path_in_scope'
        # Exact same-work eight-token flanks and actual written boundary cuts
        # come from the parent witness collation; require the full external
        # tree to match those boundary positions without changing a glyph.
        if d and state=='conditional_candidate':
            for ti,t in enumerate(d['trees'].get('external',[])):
                ls=leaves(t)
                if ''.join(ls)!=d['native']:continue
                cuts=[];n=0
                for x in ls[:-1]:n+=len(x)//2;cuts.append(n)
                hs=[h for h in r[2] if h[6]==cuts]
                if hs:
                    context.append([k,ti,hs,ls])
                    state='context_supported_division'
                    break
        counts[state]+=1;counts['scope_'+scope]+=1
        counts['prior_marked_replay_overlap']+=bool(r[3] and state in ('conditional_candidate','context_supported_division'))
        rows.append([k,scope,state])
    counts['forms_examined']=len(results)
    counts['direct_forms']=sum(d['direct'] for d in results.values())
    counts['recursive_forms']=sum(any(d['trees'].values()) for d in results.values())
    counts['chart_states']=sum(d['states'] for d in results.values())
    counts['limited_forms']=sum(any(s!='exhausted' for s in d['status'].values()) for d in results.values())
    counts['source_sentences']=len(records);counts['source_full_forms']=len(final);counts['source_compound_forms']=len(initial)
    counts['contextual_promotions']=len(context)
    evidence={k:{'final':final.get(bytes.fromhex(k),[]),'initial':initial.get(bytes.fromhex(k),[])} for k in sorted(used)}
    return dict(version=1,parent_sha256=digest(pm),source_blob=PIN,source_sha256=digest(raw),source_url=URL,
                counts=dict(counts),scope='Conditional attested spelling and recursive junction candidates; exact same-work witness divisions reported separately. No kṛt/taddhita affix, Vedic accent or unique parse inferred.',
                forms=[[i,d] for i,d in sorted(results.items())],occurrences=rows,witnesses=evidence,context=context)

def validate(report,out=OUT):
    final={bytes.fromhex(k):v['final'] for k,v in report['witnesses'].items() if v['final']}
    initial={bytes.fromhex(k):v['initial'] for k,v in report['witnesses'].items() if v['initial']}
    for k,v in report['witnesses'].items():
        for w in v['final']+v['initial']:require(word(w[4],'iast').hex()==k,'witness native mismatch')
    for i,d in report['forms']:
        t=bytes.fromhex(d['native'])
        require(d['direct']==(t in final),'direct witness mismatch')
        for mode,trees in d['trees'].items():
            require(len(trees)<=CAP,'candidate cap')
            for tree in trees:require(replay(tree,initial,final,mode)==t,'tree replay mismatch')
    require(len(report['occurrences'])==12994==len({tuple(r[0]) for r in report['occurrences']}),'occurrence keys')
    parent=out/'residual-witness-review';p=(parent/'manifest.json').read_bytes()
    require(digest(p)==report['parent_sha256'],'parent manifest')
    b=(parent/json.loads(p)['file']['name']).read_bytes()
    require(digest(b)==json.loads(p)['file']['sha256'],'parent data')
    queue={tuple(r[0]):r for r in json.loads(gzip.decompress(b))['rows'] if r[4] is None}
    states={tuple(k):(scope,state) for k,scope,state in report['occurrences']}
    require(set(states)==set(queue),'residual queue agreement')
    ds=dict(report['forms']);promoted=set()
    for k,i,hs,ls in report['context']:
        key=tuple(k);d=ds[k[0]]
        require(key not in promoted and states[key][1]=='context_supported_division','promotion state')
        require(leaves(d['trees']['external'][i])==ls and ''.join(ls)==d['native'],'context replay')
        cuts=[];n=0
        for x in ls[:-1]:n+=len(x)//2;cuts.append(n)
        require(bool(hs) and all(h in queue[key][2] and h[6]==cuts for h in hs),'context witness cuts')
        promoted.add(key)
    require(promoted=={k for k,v in states.items() if v[1]=='context_supported_division'},'promotion coverage')
    for state,count in Counter(v[1] for v in states.values()).items():
        require(report['counts'][state]==count,'state count')
    require(report['counts']['contextual_promotions']==len(promoted),'promotion count')

def page(r):
    e=html.escape;counts=r['counts'];m,forms=verified_forms(OUT);ds=dict(r['forms']);rows=[]
    for k,scope,status in r['occurrences']:
        if status not in ('conditional_candidate','context_supported_division'):continue
        i,wi,ri,_=k;d=ds[i];w=m['works'][wi]
        info=['context-supported written division'] if status=='context_supported_division' else []
        def render(hexword):return ''.join("'" if x==55 else roman['iast'][x] for x in bytes.fromhex(hexword))
        details=[]
        for mode,ts in d['trees'].items():
            for t in ts:details.append(mode+': '+' + '.join(render(x) for x in leaves(t)))
        if status=='context_supported_division':
            c=next(x for x in r['context'] if x[0]==k)
            info.append(' / '.join(render(x) for x in c[3]))
        for mode,ts in d['trees'].items():
            if ts:info.append(mode+': '+str(len(ts)))
        if d['direct']:info.append('attested written form')
        rows.append(f'<tr><td>{e(forms[i]["surface"])}</td><td>{e(", ".join(info))}<details><summary>Candidate members</summary>{e("; ".join(details))}</details></td><td><a href="../../index.html#{e(w["id"])}/{ri+1}">{e(w["name"])} · {ri+1}</a></td></tr>')
    return f'<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>VARṆA · Recursive evidence</title><link rel="stylesheet" href="../../style.css"><main><p><a href="../index.html">Knowledge index</a></p><h1>Recursive Sanskrit evidence</h1><p>{e(r["scope"])}</p><table>'+''.join(f'<tr><th>{e(k.replace("_"," "))}</th><td>{v:,}</td></tr>' for k,v in counts.items())+'</table><p><a href="manifest.json">Manifest</a> · <a href="receipt.json.gz">Full candidate and witness receipt</a> · <a href="'+URL+'">UD Sanskrit-Vedic source</a> · <a href="ATTRIBUTION.md">CC BY-SA 4.0 attribution</a></p><label>Filter <input id="q" type="search"></label><table><thead><tr><th>Written form</th><th>Conditional evidence</th><th>Locus</th></tr></thead><tbody id="rows">'+''.join(rows)+'</tbody></table></main><script>document.getElementById("q").oninput=e=>{for(const r of document.querySelectorAll("#rows tr"))r.hidden=!r.textContent.includes(e.target.value)}</script></html>'

def main():
    p=argparse.ArgumentParser();p.add_argument('source',type=Path,nargs='?');p.add_argument('--write',action='store_true');a=p.parse_args()
    if a.source:
        r=build(a.source.read_bytes());validate(r)
        if a.write:
            DEST.mkdir(exist_ok=True);b=gzip.compress(canonical_json(r),mtime=0);b=b[:9]+bytes([255])+b[10:]
            (DEST/'receipt.json.gz').write_bytes(b)
            m={k:v for k,v in r.items() if k not in ('forms','occurrences','witnesses','context')}
            m['file']=dict(name='receipt.json.gz',sha256=digest(b),bytes=len(b))
            (DEST/'manifest.json').write_bytes(canonical_json(m));(DEST/'index.html').write_text(page(r))
        else:require(canonical_json(r)==gzip.decompress((DEST/'receipt.json.gz').read_bytes()),'source rebuild differs')
    else:
        m=json.loads((DEST/'manifest.json').read_bytes());b=(DEST/'receipt.json.gz').read_bytes();require(digest(b)==m['file']['sha256'],'receipt hash')
        r=json.loads(gzip.decompress(b));validate(r)
    print(json.dumps(r['counts'],ensure_ascii=False))

if __name__=='__main__':main()
