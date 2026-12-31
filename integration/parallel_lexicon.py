"""Additional exact DCS type attestation, not contextual analysis or root edits."""
import argparse,gzip,json,re,subprocess,sys,sqlite3
from collections import defaultdict,Counter
from functools import lru_cache
from pathlib import Path
from integration.attested_analysis import OUT,PIN
from integration.knowledge_expansion import read_overlay,pack_json
from integration.knowledge_index import PANINI,canonical_json
from integration.varna_locus import digest
from reference.adapters import roman
def build(source,panini,out):
    assert subprocess.check_output(['git','-C',str(panini),'rev-parse','HEAD'],text=True).strip()==PANINI
    sys.path.insert(0,str(panini))
    from sanskrit_engine.phonology import parse
    forward=roman['iast'];reverse={v:k for k,v in forward.items()}
    @lru_cache(None)
    def key(s):
        if not re.fullmatch(r'[a-zāīūṛṝḷḹṅñṭḍṇśṣṃḥ]+',s):return b''
        try:
            k=bytes(reverse[x] for x in parse(s))
            return k if ''.join(forward[x] for x in k)==s else b''
        except (ValueError,KeyError):return b''
    m,forms,e,overlay=read_overlay(out)
    for i,aa,ss in overlay:forms[i]['analyses'].extend(aa);forms[i]['splits']=ss
    parent=(out/'attested-manifest.json').read_bytes();a=json.loads(parent)
    raw=(out/a['files'][0]['name']).read_bytes();assert digest(raw)==a['files'][0]['sha256']
    for i,aa,g,_ in json.loads(gzip.decompress(raw)):forms[i]['analyses'].extend(aa);forms[i]['recursive']=g
    old={i for i,f in enumerate(forms) if f['analyses'] or f.get('splits') or f.get('recursive')}
    targets=defaultdict(list)
    for i,f in enumerate(forms):
        if f['clean'] and i not in old:targets[bytes.fromhex(f['native'])].append(i)
    concepts=defaultdict(set)
    for f in forms:
        for x in f['analyses']:
            if x['concept']:concepts[x['lemma']].add(x['concept'])
    direct=defaultdict(dict);files=[];source_tokens=0
    for p in sorted(source.rglob('*.conllu')):
        raw=p.read_bytes();rel=p.relative_to(source).as_posix();fid=len(files);files.append([rel,digest(raw)]);sid=''
        for line in raw.decode().splitlines():
            if line.startswith('# sent_id = '):sid=line[12:].strip()
            if not line or line.startswith('#'):continue
            cs=line.split('\t')
            if len(cs)!=10 or not cs[0].isdigit() or not sid:continue
            no,word,lemma,pos,_,feat,*_=cs
            k=key(word)
            if not k or not key(lemma) or pos in ('PUNCT','X','SYM','_'):continue
            source_tokens+=1
            if k not in targets:continue
            item=direct[k].setdefault((lemma,pos,feat),[0,[fid,sid,no]]);item[0]+=1
    rows=[];new=set()
    for k,sigs in direct.items():
        aa=[]
        for (lemma,pos,feat),(n,w) in sorted(sigs.items()):
            c=sorted(concepts[lemma]);aa.append(dict(lemma=lemma,kind='dcs_parallel_candidate',features=[pos]+([] if feat in ('_','') else feat.split('|')),rules=[],concept=c[0] if len(c)==1 else None,source='DCS cross-work exact unsandhied form, not contextual alignment',parallel_witness=w,attestations=n))
        for i in targets[k]:rows.append([i,aa]);new.add(i)
    rows.sort();new_count=sum(forms[i]['clean'] for i in new);covered=sum(forms[i]['clean'] for i in old|new);assert covered==a['counts']['covered_occurrences']+new_count
    queue=[]
    for i,f in enumerate(forms):
        n=len(f['occ'])-(f['clean'] if i in old|new else 0)
        if n:queue.append([i,f['surface'],n,bool(f['clean'])])
    queue.sort(key=lambda x:(-x[2],x[0]));assert sum(x[2] for x in queue)==m['counts']['occurrences']-covered
    counts=dict(source_files=len(files),source_works=len({p.split('/')[0] for p,_ in files}),source_tokens=source_tokens,new_forms=len(new),new_occurrences=new_count,covered_occurrences=covered,unresolved_occurrences=m['counts']['occurrences']-covered)
    man=dict(version=1,parent_sha256=digest(parent),dcs_commit=PIN,dcs_source=a['dcs_source'],dcs_attribution=a['dcs_attribution'],dcs_license=a['dcs_license'],sources=files,counts=counts,files=[pack_json(out/'parallel-analysis.json.gz',rows),pack_json(out/'parallel-remaining.json.gz',queue)])
    (out/'parallel-manifest.json').write_bytes(canonical_json(man));print(json.dumps(counts))
def db(out,path):
    man=json.loads((out/'parallel-manifest.json').read_bytes())
    assert man['parent_sha256']==digest((out/'attested-manifest.json').read_bytes())
    f=man['files'][0];raw=(out/f['name']).read_bytes();assert digest(raw)==f['sha256']
    with sqlite3.connect(path) as c:
        c.execute('CREATE TABLE dcs_parallel_attestation(form_id INTEGER,payload TEXT)')
        for i,aa in json.loads(gzip.decompress(raw)):
            for x in aa:
                c.execute('INSERT INTO dcs_parallel_attestation VALUES (?,?)',(i,json.dumps(x,ensure_ascii=False)))
                c.execute('INSERT INTO analysis VALUES (?,?,?,?,?,?,?)',(i,x['lemma'],x['kind'],None,json.dumps(x['features']),json.dumps(x['rules']),x['concept']))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('panini',type=Path);p.add_argument('--out',type=Path,default=OUT);a=p.parse_args();build(a.source,a.panini,a.out)
