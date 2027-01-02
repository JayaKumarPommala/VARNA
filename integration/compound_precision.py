"""Independent native-ID replay of published internal compound candidates.

Checks only the five already-supported junction families. This does not
assert contextual samasa, identify a preferred analysis, or validate external
witness text without the independently pinned source.
"""
import argparse, gzip, hashlib, json
from collections import Counter
from pathlib import Path
from integration.knowledge_index import verified_forms

ROOT=Path(__file__).resolve().parents[1]/'reader/knowledge'
VOWELS=frozenset(range(25,39))
# Literal native-ID expectations independent of the generation algorithm.
LONG={25:26,26:26,27:28,28:28,29:30,30:30,31:32,32:32}
GUNA={27:(35,),28:(35,),29:(37,),30:(37,),31:(25,40),32:(25,40)}
VRDDHI={35:(36,),36:(36,),37:(38,),38:(38,)}
YAN={27:39,28:39,29:42,30:42,31:40,32:40,33:41}
AYAV={35:(25,39),37:(25,42),36:(26,39),38:(26,42)}

def require(condition,message):
    if not condition:raise ValueError(message)

def native(hexstr):
    require(isinstance(hexstr,str) and len(hexstr)%2==0,'invalid native hex')
    try:t=bytes.fromhex(hexstr)
    except ValueError:raise ValueError('invalid native hex') from None
    require(bool(t) and t.hex()==hexstr and all(x<=52 for x in t),'invalid native token or noncanonical hex')
    return t

def junction(l,r,rules):
    """Replay one internal junction; require the complete trace, not just rule 0."""
    require(bool(l and r),'empty junction')
    require(isinstance(rules,list),'invalid rule trace')
    a,b=l[-1],r[0]
    if not rules:
        require(not(a in VOWELS and b in VOWELS),'unlicensed unchanged vowel junction')
        return l+r
    require(len(rules)==1,'unsupported additional rule in internal trace')
    rule=rules[0];rep=None
    if a in VOWELS and b in VOWELS:
        if rule=='6.1.101' and a in LONG and b in LONG and LONG[a]==LONG[b]:rep=(LONG[a],)
        elif rule=='6.1.87' and a in (25,26):rep=GUNA.get(b)
        elif rule=='6.1.88' and a in (25,26):rep=VRDDHI.get(b)
        elif rule=='6.1.77' and a in YAN and not (a in LONG and b in LONG and LONG[a]==LONG[b]):rep=(YAN[a],b)
        elif rule=='6.1.78' and a in AYAV:rep=AYAV[a]+(b,)
    require(rep is not None,'unsupported internal junction or rule precondition: '+str(rules))
    return l[:-1]+bytes(rep)+r[1:]

def witness(w,sources):
    require(isinstance(w,list) and len(w)==3,'invalid corpus witness')
    fid,sent,token=w
    require(type(fid) is int and fid>=0 and isinstance(sent,str) and bool(sent)
            and isinstance(token,str) and token.isascii() and token.isdigit() and int(token)>0,'invalid source locator')
    require(str(fid) in sources if isinstance(sources,dict) else fid<len(sources),'unregistered source witness')

def replay(t,sources=None,counts=None,depth=0):
    require(depth<=8,'compound depth exceeds audited bound')
    require(type(t.get('leaf')) is bool,'invalid tree node flag')
    out=native(t['native'])
    if t['leaf']:
        require(len(out)>=3,'short compound leaf')
        ll=t['lemmas']
        require(isinstance(ll,list) and ll and all(isinstance(x,str) and x for x in ll)
                and ll==sorted(set(ll)),'invalid leaf lemma inventory')
        if sources is not None:witness(t.get('corpus_witness'),sources)
        if counts is not None:counts['leaves']+=1
        return out,((t['native'],tuple(ll)),)
    l,lm=replay(t['left'],sources,counts,depth+1)
    r,rm=replay(t['right'],sources,counts,depth+1)
    require(max(len(l),len(r))<len(out),'nonshrinking recursive compound')
    require(junction(l,r,t['rules'])==out,'internal junction output mismatch')
    if counts is not None:counts['junctions']+=1;counts['rule:'+','.join(t['rules']) if t['rules'] else 'unchanged_junctions']+=1
    return out,lm+rm

def verified(path,meta):
    raw=(path/meta['name']).read_bytes()
    require(hashlib.sha256(raw).hexdigest()==meta['sha256'],'shard digest mismatch')
    return json.loads(gzip.decompress(raw))

def audit(path=ROOT):
    path=Path(path)
    _,forms=verified_forms(path);result={}
    for layer in ('attested','full','derivation'):
        m=json.loads((path/(layer+'-manifest.json')).read_bytes())
        c=Counter();seen=set()
        files=m['analysis_files'] if layer=='full' else [m['files'][0]]
        for f in files:
            for i,aa,groups,limited in verified(path,f):
                require(type(i) is int and 0<=i<len(forms) and i not in seen,'duplicate or invalid form ID')
                seen.add(i)
                require(type(limited) is bool and forms[i]['clean']>0,'invalid candidate scope')
                require(len(groups)<=8,'compound group cap exceeded')
                keys=set()
                for g in groups:
                    key=tuple((x,tuple(y)) for x,y in g['members'])
                    require(len(key)>=(3 if layer=='attested' else 2) and key not in keys,'invalid or repeated member group')
                    keys.add(key);trees=set()
                    require(bool(g['trees']),'compound without replay tree')
                    for t in g['trees']:
                        fingerprint=json.dumps(t,sort_keys=True,separators=(',',':'))
                        require(fingerprint not in trees,'duplicate tree');trees.add(fingerprint)
                        # The first layer predates per-leaf witness locators.
                        out,members=replay(t,None if layer=='attested' else m['sources'],c)
                        require(out.hex()==forms[i]['native'] and members==key,'tree does not match form or member key')
                        c['trees']+=1
                    c['groups']+=1
                if groups:c['forms_with_trees']+=1
        c['candidate_rows']=len(seen);result[layer]=dict(c)
    return {'schema':1,'layers':result,'total_trees':sum(x['trees'] for x in result.values()),
            'total_groups':sum(x['groups'] for x in result.values()),
            'total_junctions':sum(x['junctions'] for x in result.values()),
            'scope':'structural replay only; no contextual grammatical selection; external witness contents not verified by this audit'}

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--report',type=Path);a=p.parse_args()
    result=json.dumps(audit(),ensure_ascii=False,indent=2)+'\n'
    if a.report:a.report.write_text(result)
    print(result,end='')
