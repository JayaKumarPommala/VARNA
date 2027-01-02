"""Add DCS parallel word-form evidence and bounded recursive compound candidates.
No contextual alignment or selection, no RC2 mutation."""
import argparse,gzip,json,sqlite3,subprocess,sys,hashlib,re
from collections import defaultdict,Counter
from functools import lru_cache
from pathlib import Path
from integration.knowledge_expansion import read_overlay,db as expansion_db,pack_json
from integration.knowledge_index import ROOT,PANINI,canonical_json
from integration.varna_locus import digest,load
from reference.adapters import roman
PIN='8aeed5a1343d0e48b64eb32af8c00e8c6eb29359'
OUT=ROOT/'reader/knowledge'
LIMIT=48; DEPTH=4; PER_NODE=8
def member_key(n):
    if n['leaf']:return ((n['native'],tuple(n['lemmas'])),)
    return member_key(n['left'])+member_key(n['right'])
def group_trees(trees,cap=PER_NODE):
    """Deduplicate ordered member analyses; keep distinct bracketings as witnesses."""
    from integration.compound_precision import replay
    groups={}
    for t in trees:
        # Reject malformed rule traces or broken recursive output before publishing.
        _,k=replay(t)
        g=groups.setdefault(k,[])
        if t not in g:g.append(t)
    keys=sorted(groups)
    return [{'members':[[a,list(b)] for a,b in k],'trees':groups[k]} for k in keys[:cap]],len(keys)>cap
def leaf_eligible(t):return len(t)>=3
DCS_URL='https://github.com/OliverHellwig/sanskrit/blob/'+PIN+'/dcs/data/conllu/files/'
def build(source,panini,out):
    assert subprocess.check_output(['git','-C',str(panini),'rev-parse','HEAD'],text=True).strip()==PANINI
    sys.path.insert(0,str(panini))
    from sanskrit_engine.phonology import parse,VOWELS
    from sanskrit_engine.sandhi import join_tokens
    from sanskrit_engine.stop_sandhi import join_stops,PLACE
    forward=roman['iast'];reverse={v:k for k,v in forward.items()}
    @lru_cache(None)
    def key(s):
        # Strict reversible input. Reject editorial punctuation and unrepresentable symbols.
        if not s or not re.fullmatch(r'[a-zāīūṛṝḷḹṅñṭḍṇśṣṃḥ]+',s):return b''
        try:
            t=bytes(reverse[x] for x in parse(s))
            return t if ''.join(forward[x] for x in t)==s else b''
        except (ValueError,KeyError):return b''
    m,forms,e,overlay=read_overlay(out)
    for i,aa,ss in overlay:forms[i]['analyses'].extend(aa);forms[i]['splits']=ss
    surfaces=defaultdict(list);known=defaultdict(set);stems=defaultdict(set)
    concepts=defaultdict(set)
    for i,f in enumerate(forms):
        if not f['clean']:continue
        k=bytes.fromhex(f['native']);surfaces[k].append(i)
        for a in f['analyses']:
            known[k].add(a['lemma'])
            if a['concept']:concepts[a['lemma']].add(a['concept'])
            if a['kind'] in ('nominal','editorial_alias') and key(a['lemma']):stems[key(a['lemma'])].add(a['lemma'])
    # DCS corpus has unsandhied word forms. Retain source file, sentence, token and source annotation.
    direct=defaultdict(dict);files=[];counts=Counter()
    for p in sorted(source.rglob('*.conllu')):
        raw=p.read_bytes();rel=p.relative_to(source).as_posix()
        files.append([rel,digest(raw)]);sid='';fileid=len(files)-1
        for line in raw.decode('utf-8').splitlines():
            if line.startswith('# sent_id = '):sid=line[12:].strip()
            if not line or line[0]=='#':continue
            cols=line.split('\t')
            if len(cols)!=10 or not cols[0].isdigit() or not sid:continue
            no,word,lemma,pos,_,feat,*_=cols
            k=key(word);lk=key(lemma)
            if not k or not lk or pos in ('PUNCT','X','SYM','_'):continue
            counts['source_tokens']+=1
            known[k].add(lemma)
            if pos in ('NOUN','PROPN','ADJ','NUM') and len(lk)>=3:stems[lk].add(lemma)
            if k not in surfaces:continue
            sig=(lemma,pos,feat)
            entry=direct[k].setdefault(sig,[0,[fileid,sid,no]])
            entry[0]+=1
    print('DCS',len(files),counts,'matched forms',len(direct),flush=True)
    # Generate replayable reverse junctions from pinned Pāṇini sandhi.
    j=defaultdict(set)
    for x in range(53):
        for y in range(53):
            if x not in forward or y not in forward:continue
            a,b=forward[x],forward[y]
            if a in VOWELS and b in VOWELS:
                r=join_tokens((a,),(b,),boundary='internal')
                if r.output and (z:=key(r.output)):j[z].add((x,y,tuple(s.rule for s in r.steps)))
            # Internal compound candidates using consonant sandhi: only unchanged
            # boundary concatenations and licensed internal vowel operations.
    # Each node stores its exact output; nested nodes are independently replayable.
    # Left child is nominal stem, right is stem or final attested word.
    # Depth/length/candidate ceilings are explicit and never reported as exhaustive.
    truncated=set(); incomplete=set()
    @lru_cache(maxsize=200000)
    def solve(t,final,depth):
        out=[];dictionary=known if final else stems
        if t in dictionary and leaf_eligible(t):
            out.append({'native':t.hex(),'lemmas':sorted(dictionary[t]),'leaf':True})
        if depth==0 or len(t)<5:return tuple(out)
        def append(l,r,rules):
            if len(l)<3 or len(r)<3 or len(l)>=len(t) or len(r)>=len(t):return
            # require at least one side licensed immediately or a shorter recursive child.
            left=solve(l,False,depth-1);right=solve(r,final,depth-1)
            if l in incomplete or r in incomplete:incomplete.add(t)
            for a in left:
                for b in right:
                    item={'native':t.hex(),'left':a,'right':b,'rules':list(rules),'leaf':False}
                    if item in out:continue
                    if len(out)>=PER_NODE:
                        truncated.add(t);incomplete.add(t);return
                    out.append(item)
        for cut in range(1,len(t)):
            if len(out)>=PER_NODE:truncated.add(t);incomplete.add(t);break
            l,r=t[:cut],t[cut:]
            if not (forward[l[-1]] in VOWELS and forward[r[0]] in VOWELS):append(l,r,())
            for width in (1,2,3):
                if cut+width>len(t):continue
                for x,y,rules in sorted(j.get(t[cut:cut+width],())):
                    append(t[:cut]+bytes([x]),bytes([y])+t[cut+width:],rules)
        return tuple(out)
    def leaves(n):return 1 if n['leaf'] else leaves(n['left'])+leaves(n['right'])
    results=[];frequency=[];resolution=Counter()
    for t,idxs in surfaces.items():
        aa=[]
        for (lemma,pos,feat),(count,witness) in sorted(direct.get(t,{}).items()):
            c=sorted(concepts[lemma]);aa.append(dict(lemma=lemma,kind='dcs_attested_candidate',features=[pos]+([] if feat in ('_','') else feat.split('|')),rules=[],concept=c[0] if len(c)==1 else None,source='DCS exact unsandhied word-form attestation (not contextual alignment)',witness=witness,attestations=count))
        # To avoid parsing every Sanskrit editorial string, recurse only on the previous
        # unresolved forms or forms with a prior binary segmentation.
        needs=any(not forms[i]['analyses'] and not forms[i].get('splits') or forms[i].get('splits') for i in idxs)
        trees=[]
        if needs and len(t)<=LIMIT and len(t)>=7:
            trees=[n for n in solve(t,True,DEPTH) if not n['leaf'] and leaves(n)>=3]
        elif needs and len(t)>LIMIT:resolution['long_limit_forms']+=1
        for i in idxs:
            f=forms[i];old=bool(f['analyses'] or f.get('splits'));n=f['clean']
            resolution['concept_mentions']+=n*len({a['concept'] for a in f['analyses']+aa if a['concept']})
            groups,overflow=group_trees(trees)
            limited=overflow or t in incomplete or (needs and len(t)>LIMIT)
            if aa or groups or limited:results.append([i,aa,groups,limited])
            if limited:resolution['incomplete_forms']+=1
            if aa:resolution['dcs_matched_forms']+=1;resolution['dcs_matched_occurrences']+=n
            if groups:resolution['recursive_forms']+=1;resolution['recursive_occurrences']+=n;resolution['recursive_trees']+=sum(len(g['trees']) for g in groups);resolution['recursive_member_groups']+=len(groups)
            if not old and aa:resolution['new_direct_occurrences']+=n
            if not old and groups:resolution['new_recursive_occurrences']+=n
            if not old and (aa or groups):resolution['new_union_occurrences']+=n
            if old or aa or groups:resolution['covered_occurrences']+=n
            if not old and not aa and not trees:frequency.append([i,f['surface'],len(f['occ']),n])
    resolution['unresolved_occurrences']=m['counts']['occurrences']-resolution['covered_occurrences']
    resolution['truncated_nodes']=len(truncated)
    concept_mentions=resolution.pop('concept_mentions')
    resolution['source_tokens']=counts['source_tokens'];resolution['source_files']=len(files);resolution['source_works']=len({p.split('/')[0] for p,_ in files})
    resolution['unresolved_marked_occurrences']=sum(len(f['occ'])-f['clean'] for f in forms)
    resolution['concept_mentions']=concept_mentions
    # Explicit per-form unresolved counts, including marked occurrences of candidate-bearing forms.
    union={i for i,a,t,limited in results if a or t}
    queue=[]
    for i,f in enumerate(forms):
        n=len(f['occ']) if not (f['analyses'] or f.get('splits') or i in union) else len(f['occ'])-f['clean']
        if n:queue.append([i,f['surface'],n, bool(f['clean'])])
    queue.sort(key=lambda r:(-r[2],r[0]))
    assert sum(r[2] for r in queue)==resolution['unresolved_occurrences']
    results.sort(key=lambda x:x[0])
    man={'version':1,'parent_sha256':digest((out/'expansion-manifest.json').read_bytes()),'dcs_commit':PIN,'dcs_attribution':'Oliver Hellwig, Digital Corpus of Sanskrit, CC BY 3.0','dcs_source':DCS_URL,'dcs_license':'https://creativecommons.org/licenses/by/3.0/','files':[pack_json(out/'attested-analysis.json.gz',results),pack_json(out/'remaining-frequency.json.gz',queue)],'sources':files,'limits':{'max_native_tokens':LIMIT,'max_tree_depth':DEPTH,'max_candidates_per_node':PER_NODE},'counts':dict(resolution)}
    (out/'attested-manifest.json').write_bytes(canonical_json(man));print(json.dumps(resolution,indent=2),flush=True)
def read_attested(out):
    m=load(out/'attested-manifest.json')
    if m['parent_sha256']!=digest((out/'expansion-manifest.json').read_bytes()):raise ValueError('expansion parent digest')
    f=m['files'][0];b=(out/f['name']).read_bytes()
    if digest(b)!=f['sha256']:raise ValueError('attestation digest')
    return m,json.loads(gzip.decompress(b))
def db(out,path):
    from integration.knowledge_expansion import read_overlay
    from integration.knowledge_index import sqlite_build
    m,forms,e,overlay=read_overlay(out);a,rows=read_attested(out)
    # preserve prior tables and expand canonical analysis view with sourced candidates.
    expansion_db(out,path)
    with sqlite3.connect(path) as c:
        c.executescript('CREATE TABLE dcs_attestation(form_id INTEGER, payload TEXT); CREATE TABLE recursive_compound(form_id INTEGER, tree TEXT); CREATE TABLE recursive_search_limit(form_id INTEGER PRIMARY KEY); CREATE INDEX dcs_form ON dcs_attestation(form_id); CREATE INDEX recursive_form ON recursive_compound(form_id);')
        for i,aa,tt,limited in rows:
            for x in aa:
                c.execute('INSERT INTO dcs_attestation VALUES (?,?)',(i,json.dumps(x,ensure_ascii=False)))
                c.execute('INSERT INTO analysis VALUES (?,?,?,?,?,?,?)',(i,x['lemma'],x['kind'],None,json.dumps(x['features']),json.dumps(x['rules']),x['concept']))
            c.executemany('INSERT INTO recursive_compound VALUES (?,?)',[(i,json.dumps(t,ensure_ascii=False)) for t in tt]);
            if limited:c.execute('INSERT INTO recursive_search_limit VALUES (?)',(i,))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--dcs',type=Path);p.add_argument('--panini');p.add_argument('--out',type=Path,default=OUT);p.add_argument('--sqlite');a=p.parse_args()
    if a.dcs:build(a.dcs,a.panini,a.out)
    if a.sqlite:db(a.out,a.sqlite)
