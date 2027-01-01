"""Read-only RC2 locus snapshot. No encoder, registry or native ID changes."""
import argparse, base64, csv, gzip, hashlib, json, re, struct, subprocess
from collections import defaultdict, Counter
from pathlib import Path
from reference.adapters import ingest, roman
from reference.codec import decode, pack_tokens
from integration.bridge import MASKS
from integration.corpus_triage import classify, dependent_vowel_guards

ROOT=Path(__file__).resolve().parents[1]
UPSTREAM='61dcc7340fbca31b2cd5b386f9f3db879f342fe8'
OLD_DIGEST='1c3b3e50216ac116bb24fd388c01a06a108606cf8f1c4524fc3255ed2c4a06ca'
def load(p): return json.loads(Path(p).read_text(encoding='utf-8'))
def dump(p,obj): Path(p).write_text(json.dumps(obj,ensure_ascii=False,separators=(',',':'))+'\n',encoding='utf-8')
def digest(b): return hashlib.sha256(b).hexdigest()
def b64(b): return base64.b64encode(b).decode('ascii')
def rows(p):
    with p.open(encoding='utf-8',newline='') as f: yield from csv.DictReader(f)

def build(src,out):
    src=Path(src); out=Path(out); out.mkdir(parents=True,exist_ok=True)
    assert subprocess.check_output(['git','-C',str(src),'rev-parse','HEAD'],text=True).strip()==UPSTREAM
    assert not subprocess.check_output(['git','-C',str(src),'status','--porcelain'],text=True).strip()
    old=defaultdict(dict); guards=defaultdict(dict); evidence=defaultdict(list)
    for p in sorted((ROOT/'integration/corpus-audit').glob('positions-*.csv')):
        for r in rows(p):
            key=int(r['work_index']),int(r['record_index'])
            old[key][int(r['position'])]=(int(r['byte_start']),int(r['byte_count']),bytes.fromhex(r['glyph_hex']),r['reason'],int(r['ambiguity_tlv']),int(r['slot']))
    for r in rows(ROOT/'integration/corpus-audit/projection-guards.csv'):
        guards[int(r['work_index']),int(r['record_index'])][int(r['suppressed_position'])]=(int(r['marker_position']),int(r['byte_start']),int(r['byte_count']))
    for r in rows(ROOT/'integration/final-evidence/positions.csv'):
        evidence[tuple(map(int,r['locator'].split(':')))].append(r)
    catalog=[]; counts=Counter(); rawhash=hashlib.sha256(); phash=hashlib.sha256()
    for wi,slug in enumerate(load(src/'catalog.json')):
        folder=src/'data'/slug; meta=load(folder/'index.json')
        records=[]
        for ri,p in enumerate(sorted(folder.glob('*/index.json'),key=lambda p:int(p.parent.name))):
            r=load(p); assert r['number']==ri+1
            raw=r['text'].encode(); projection=' '.join(r['text'].split()); pb=projection.encode()
            for h,b in ((rawhash,raw),(phash,pb)): h.update(struct.pack('<Q',len(b))); h.update(b)
            d=decode(ingest(pb,'devanagari',profile=128,_revision='adapter-rc1').wire,require_unique=False)
            assert d.source==pb
            key=wi,ri; m=classify(d,slug); g=dependent_vowel_guards(d,m)
            assert m==old.get(key,{}),(key,'marker mismatch',m,old.get(key,{}))
            assert g==guards.get(key,{}),(key,'guard mismatch')
            tokens=bytes(d.tokens); blocked=set(m)|set(g)
            ev=evidence.get(key,[])
            assert all(int(e['position']) in blocked for e in ev),(key,'unmatched evidence')
            features=[{'index':f.index,'fields':[[k, v.hex() if isinstance(v,bytes) else v] for k,v in f.fields], 'tlvs':[[x.type,x.payload.hex()] for x in f.tlvs]} for f in d.features]
            record={'n':ri+1,'ref':r['reference'],'sa':r['text'],'iast':r.get('iast',''),'projection':projection,'sha256':digest(raw),'ids':b64(tokens),'packed':pack_tokens(d.tokens).hex(),'markers':[[i,off,n,b.hex(),reason,amb,t] for i,(off,n,b,reason,amb,t) in sorted(m.items())],'guards':[[i,*v] for i,v in sorted(g.items())],'evidence':ev,'features':features}
            records.append(record); counts.update(records=1,positions=len(tokens),markers=len(m),guards=len(g),searchable=len(tokens)-len(blocked),evidence=len(ev))
        assert len(records)==meta['mantra_count'],(slug,len(records),meta['mantra_count'])
        entry={'id':slug,'i':wi,'title':meta['title'],'name':meta['name'],'veda':meta['veda'],'count':len(records)}
        path=out/(slug+'.json.gz'); path.write_bytes(gzip.compress((json.dumps({'work':entry,'meta':meta,'records':records},ensure_ascii=False,separators=(',',':'))+'\n').encode(),compresslevel=9,mtime=0))
        entry['sha256']=digest(path.read_bytes()); catalog.append(entry)
    assert (len(catalog),counts['records'],counts['markers'],counts['guards'],counts['evidence'])==(108,8328,18709,38,1557),counts
    result={'upstream_commit':UPSTREAM,'source':'https://github.com/vedicscriptures/upanishads','old_archive_digest':OLD_DIGEST,'source_digest':rawhash.hexdigest(),'projection_digest':phash.hexdigest(),'byte_identical_to_prior_archive':rawhash.hexdigest()==OLD_DIGEST,'counts':dict(counts),'works':catalog,'masks':{k:f'{v:016X}' for k,v in MASKS.items()},'labels':{str(k):v for k,v in roman['iast'].items()}}
    dump(out.parent/'catalog.json',result)
    print(json.dumps({k:v for k,v in result.items() if k not in ('works','masks','labels')},indent=2))

class LocusIndex:
    """Read-only public snapshot; native search never crosses unresolved/guard positions."""
    def __init__(self,path=ROOT/'reader'):
        self.root=Path(path); self.catalog=load(self.root/'catalog.json'); self.works={w['id']:w for w in self.catalog['works']}
    def work(self,slug):
        w=self.works[slug]; p=self.root/'data'/(slug+'.json.gz'); raw=p.read_bytes()
        if digest(raw)!=w['sha256']: raise ValueError('shard digest mismatch')
        return json.loads(gzip.decompress(raw))
    def locus(self,slug,n):
        if not isinstance(n,int) or not 1<=n<=self.works[slug]['count']: raise KeyError((slug,n))
        r=self.work(slug)['records'][n-1]
        if digest(r['sa'].encode())!=r['sha256']: raise ValueError('source digest mismatch')
        return r
    def commentary_references(self,slug,n=None):
        """Return work-level edition and optional separately verified locus links."""
        if slug not in self.works: raise KeyError(slug)
        reg=load(self.root/'commentaries.json')
        entry=reg['works'][slug]
        result={'scope':'work','source':reg['source'],'volume':reg['volumes'][entry['volume']],
                'entry':entry,'locus_specific':[]}
        if n is not None:
            r=self.locus(slug,n); refs=load(self.root/'evidence-sources.json')
            links={}
            for e in r['evidence']:
                key=e['evidence']
                for label,url in refs.get(key,refs.get(key.split(':')[0],[])):
                    if re.search(r'commentary|bhāṣya|khaṇḍārtha',label,re.I): links[url]=label
            result['locus_specific']=[{'label':label,'url':url} for url,label in links.items()]
        return result
    @staticmethod
    def searchable(record):
        t=bytearray(base64.b64decode(record['ids']))
        for row in record['markers']+record['guards']: t[row[0]]=255
        return bytes(t)
    def search(self,query,mode='sanskrit',slug=None):
        if mode=='native':
            q=bytes(query)
            if not q or any(t>63 for t in q): raise ValueError('native IDs required')
        elif mode=='mask': mask=MASKS[query]
        elif mode in ('sanskrit','iast','evidence'):
            if not isinstance(query,str) or not query.strip(): raise ValueError('query required')
            q=query
        else: raise ValueError('unknown search mode')
        for w in ([slug] if slug else self.works):
            for r in self.work(w)['records']:
                if mode=='native':
                    stream=self.searchable(r); start=stream.find(q)
                    while start>=0:
                        yield w,r['n'],start
                        start=stream.find(q,start+1)
                elif mode=='mask':
                    for i,t in enumerate(self.searchable(r)):
                        if t<64 and mask>>t&1: yield w,r['n'],i
                elif mode=='evidence':
                    for e in r['evidence']:
                        if q.casefold() in ' '.join(e.values()).casefold(): yield w,r['n'],int(e['position'])
                elif q in r['projection' if mode=='sanskrit' else 'iast']: yield w,r['n'],None

if __name__=='__main__':
    p=argparse.ArgumentParser(); p.add_argument('source'); p.add_argument('--out',default=ROOT/'reader/data'); a=p.parse_args(); build(a.source,a.out)
