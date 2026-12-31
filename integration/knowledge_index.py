"""Additive, evidence-linked search projection; never mutates an RC2 record."""
import argparse, base64, gzip, hashlib, json, re, sqlite3, subprocess, unicodedata
from collections import Counter, defaultdict
from functools import lru_cache
from pathlib import Path
from integration.varna_locus import ROOT, LocusIndex, digest, load
from integration.locus_slices import byte_offsets, projection_map
from integration.bridge import MASKS
from reference.adapters import ingest, roman
from reference.codec import unpack_tokens, pack_tokens

PANINI='aba3c2da1f81c2dd813bb7a90798413067a68b8c'
LEXICON=ROOT/'integration/knowledge_lexicon.json'
CHUNKS=re.compile(r'\s+|[।॥]|[^\s।॥]+')
def canonical_json(x):return (json.dumps(x,ensure_ascii=False,separators=(',',':'))+'\n').encode()
@lru_cache(maxsize=None)
def parse_chunk(s):
    d=ingest(s,'devanagari',profile=128).document()
    return bytes(d.tokens),bool(d.features)
def lexical(s):
    return any(0x900<=ord(c)<=0x97f and unicodedata.category(c).startswith('L') for c in s)

def morphology(forms,lex):
    # The pinned engine is used, not an invented suffix-stripping analyzer.
    import sanskrit_engine as p
    from sanskrit_engine import gana_045 as g,nominals,neuter,feminine
    from sanskrit_engine.lexical_native_042 import PE,NU
    from sanskrit_engine.phonology import parse
    rev={v:k for k,v in roman['iast'].items()}
    native=defaultdict(list)
    for i,f in enumerate(forms):
        if f['native'] and f['clean']:native[bytes.fromhex(f['native'])].append(i)
    def add(output,analysis):
        if not output:return
        try:key=bytes(rev[x] for x in parse(output))
        except (KeyError,ValueError):return
        for i in native.get(key,[]):
            if analysis not in forms[i]['analyses']:forms[i]['analyses'].append(analysis)
    for lemma,gender,concept in lex['regular']:
        fn={'m':nominals.inflect,'n':neuter.inflect_neuter,'f':feminine.inflect_ap}[gender]
        for case in nominals.CASES:
            for number in nominals.NUMBERS:
                try:r=fn(lemma,case,number)
                except (ValueError,KeyError,NotImplementedError):continue
                add(r.output,dict(lemma=lemma,kind='nominal',features=[gender,case,number],rules=list(dict.fromkeys(x.rule for x in r.trace)),concept=concept))
    surfaces={f['surface']:f for f in forms}
    for lemma,concept,aliases in lex['aliases']:
        for a in aliases:
            f=surfaces.get(a)
            if f and f['clean']:
                f['analyses'].append(dict(lemma=lemma,kind='editorial_alias',features=[],rules=[],concept=concept))
    slpmap=roman['slp1']
    keys={''.join(slpmap[t] for t in k) for k in native if all(t in slpmap for t in k)}
    for profile in g.profiles().values():
        for (voice,lakara),(pattern,ops) in profile.licenses.items():
            if voice not in ('p','a') or lakara=='Let':continue
            for cell in range(9):
                try:
                    op,end=pattern.split(ops,cell)
                    word=g.stem(profile.base,profile.gana,op)+end
                    if lakara in g.PAST and pattern.name!='RV augmentless':word=g.augment(word)
                    if word not in keys:continue
                    q=p.LexicalTinanta(p.RootRef(profile.code),lakara,PE[cell//3],NU[cell%3],g.P if voice=='p' else g.A)
                    d=p.derive_prakriya(q)
                    if not d.completed:continue
                    add(d.output,dict(lemma=g.iast(profile.base),root=profile.code,kind='finite',features=[lakara,PE[cell//3],NU[cell%3],voice],rules=list(dict.fromkeys(x.rule for x in d.steps)),concept=None))
                except (ValueError,KeyError,NotImplementedError):continue
    for f in forms:
        f['analyses'].sort(key=lambda a:canonical_json(a))

def build(panini,out,dbpath):
    import sys
    if subprocess.check_output(['git','-C',str(panini),'rev-parse','HEAD'],text=True).strip()!=PANINI:raise ValueError('Pāṇini pin mismatch')
    if subprocess.check_output(['git','-C',str(panini),'diff','--name-only','HEAD'],text=True).strip():raise ValueError('modified Pāṇini')
    sys.path.insert(0,str(panini))
    out=Path(out);out.mkdir(parents=True,exist_ok=True)
    lex=load(LEXICON);ix=LocusIndex();loci=json.load(gzip.open(ix.root/'loci.json.gz'))['works']
    forms={};counts=Counter();statements=[];work_counts=[]
    for w in ix.catalog['works']:
        wi=w['i'];slug=w['id'];wc=Counter()
        for r in ix.work(slug)['records']:
            ri=r['n']-1;p=r['projection'];raw=r['sa'].encode();mapping=projection_map(r['sa'],p);off=byte_offsets(p)
            ids=base64.b64decode(r['ids'])
            assert bytes(unpack_tokens(bytes.fromhex(r['packed']),len(ids)))==ids
            assert digest(raw)==r['sha256']
            chunks=[(m,parse_chunk(m.group())) for m in CHUNKS.finditer(p)]
            aligned=b''.join(t for _,(t,_) in chunks)==ids
            blocked={x[0] for x in r['markers']+r['guards']}
            ss=loci[slug][ri];pos=0
            def slice_for(a,b):
                return next((s['id'][2] for s in ss if s['byte_start']<=a and b<=s['byte_start']+s['byte_length']),-1)
            for m,(t,features) in chunks:
                start=pos;pos+=len(t);s=m.group()
                if not lexical(s):continue
                a,b=m.span();ra=mapping[a+1]-len(p[a].encode());rb=mapping[b]
                assert raw[ra:rb]==s.encode()
                seq=slice_for(ra,rb)
                status=0 if aligned and t and not features and all(x<=52 for x in t) and not any(i in blocked for i in range(start,pos)) else 1
                f=forms.setdefault(s,dict(surface=s,native='',packed='',mask='0000000000000000',clean=0,analyses=[],occ=[]))
                if status==0:
                    if f['native']:assert f['native']==t.hex()
                    f['native']=t.hex();f['packed']=pack_tokens(t).hex()
                    f['mask']=f'{sum(1<<x for x in set(t)):016X}';f['clean']+=1
                f['occ'].append([wi,ri,seq,ra,rb-ra,off[a],off[b]-off[a],start if aligned else -1,len(t) if aligned else 0,status])
                wc['occurrences']+=1;wc['clean' if status==0 else 'barriers']+=1
            for target,quote,relation,left,right,note in lex['statements']:
                if target!=slug:continue
                for hit in re.finditer(re.escape(quote),p):
                    a,b=hit.span();ra=mapping[a+1]-len(p[a].encode());rb=mapping[b]
                    statements.append(dict(work=wi,record=ri,slice=slice_for(ra,rb),raw_start=ra,raw_len=rb-ra,quote=quote,actual=raw[ra:rb].decode(),left=left,right=right,relation=relation,note=note))
            wc['records']+=1;wc['positions']+=len(ids);wc['aligned_records']+=int(aligned)
        counts.update(wc);work_counts.append(dict(wc))
    forms=sorted(forms.values(),key=lambda f:f['surface']);print('Corpus',dict(counts),'forms',len(forms),flush=True)
    morphology(forms,lex)
    counts['forms']=len(forms);counts['analyzed_forms']=sum(bool(f['analyses']) for f in forms);counts['analyses']=sum(len(f['analyses']) for f in forms)
    counts['derived_forms']=sum(any(a['kind']!='editorial_alias' for a in f['analyses']) for f in forms)
    counts['analyzed_occurrences']=sum(f['clean'] for f in forms if f['analyses'])
    counts['derived_occurrences']=sum(f['clean'] for f in forms if any(a['kind']!='editorial_alias' for a in f['analyses']))
    counts['finite_forms']=sum(any(a['kind']=='finite' for a in f['analyses']) for f in forms)
    counts['unresolved_occurrences']=counts['occurrences']-counts['analyzed_occurrences']
    counts['ambiguous_forms']=sum(len(f['analyses'])>1 for f in forms)
    counts['statements']=len(statements);counts['concepts']=len(lex['concepts'])
    counts['concept_mentions']=sum(f['clean']*len({a['concept'] for a in f['analyses'] if a['concept']}) for f in forms)
    files=[]
    for i in range(0,len(forms),2000):
        name=f'forms-{i//2000:02}.json.gz';data=gzip.compress(canonical_json(forms[i:i+2000]),compresslevel=9,mtime=0)
        (out/name).write_bytes(data);files.append(dict(name=name,sha256=digest(data),forms=len(forms[i:i+2000]),bytes=len(data)))
    manifest=dict(version=1,source_digest=ix.catalog['source_digest'],projection_digest=ix.catalog['projection_digest'],panini_commit=PANINI,lexicon_sha256=digest(LEXICON.read_bytes()),columns=['work','record','slice','raw_start','raw_length','projection_start','projection_length','token_start','token_count','status'],counts=dict(counts),works=ix.catalog['works'],work_counts=work_counts,concepts=lex['concepts'],statements=statements,files=files,masks=ix.catalog['masks'])
    (out/'manifest.json').write_bytes(canonical_json(manifest))
    if dbpath:sqlite_build(dbpath,manifest,forms)
    print(json.dumps(dict(counts),indent=2),flush=True)

def verified_forms(path):
    path=Path(path);m=load(path/'manifest.json');forms=[]
    for file in m['files']:
        raw=(path/file['name']).read_bytes()
        if digest(raw)!=file['sha256']:raise ValueError('knowledge shard digest mismatch')
        rows=json.loads(gzip.decompress(raw))
        if len(rows)!=file['forms']:raise ValueError('knowledge shard count mismatch')
        forms.extend(rows)
    return m,forms

def sqlite_build(path,m,forms):
    path=Path(path)
    if path.exists():raise FileExistsError(path)
    c=sqlite3.connect(path)
    c.executescript("""
    CREATE TABLE metadata(key TEXT PRIMARY KEY,value TEXT);
    CREATE TABLE work(id INTEGER PRIMARY KEY, slug TEXT UNIQUE,title TEXT);
    CREATE TABLE locus(work INTEGER,record INTEGER,slice INTEGER,PRIMARY KEY(work,record,slice));
    CREATE TABLE form(id INTEGER PRIMARY KEY,surface TEXT UNIQUE,native TEXT,packed TEXT,mask TEXT);
    CREATE TABLE occurrence(form_id INTEGER,work INTEGER,record INTEGER,slice INTEGER,raw_start INTEGER,raw_length INTEGER,projection_start INTEGER,projection_length INTEGER,token_start INTEGER,token_count INTEGER,status INTEGER,PRIMARY KEY(work,record,raw_start));
    CREATE TABLE analysis(form_id INTEGER,lemma TEXT,kind TEXT,root TEXT,features TEXT,rules TEXT,concept TEXT);
    CREATE TABLE concept(id TEXT PRIMARY KEY,label TEXT,description TEXT,category TEXT,aliases TEXT);
    CREATE TABLE statement(id INTEGER PRIMARY KEY,work INTEGER,record INTEGER,slice INTEGER,raw_start INTEGER,raw_length INTEGER,quote TEXT,actual TEXT,subject TEXT,object TEXT,relation TEXT,note TEXT);
    CREATE INDEX occurrence_form ON occurrence(form_id,status);
    CREATE INDEX analysis_lemma ON analysis(lemma);
    CREATE INDEX analysis_concept ON analysis(concept);
    CREATE VIEW concept_mention AS SELECT DISTINCT a.concept,o.work,o.record,o.slice,o.raw_start,o.raw_length,o.form_id FROM analysis a JOIN occurrence o ON o.form_id=a.form_id WHERE o.status=0 AND a.concept IS NOT NULL;
    CREATE VIEW concept_cooccurrence AS SELECT DISTINCT a.concept AS subject,b.concept AS object,a.work,a.record,a.slice FROM concept_mention a JOIN concept_mention b ON a.work=b.work AND a.record=b.record AND a.slice=b.slice AND a.raw_start<>b.raw_start AND a.concept<b.concept WHERE a.slice>=0;
    CREATE VIEW graph_edge AS SELECT 'work:'||work AS subject,'contains_record' AS predicate,'record:'||work||':'||record AS object FROM locus UNION SELECT 'record:'||work||':'||record,'contains_slice','slice:'||work||':'||record||':'||slice FROM locus UNION SELECT 'slice:'||work||':'||record||':'||slice,'attests_written_form','form:'||form_id FROM occurrence WHERE slice>=0 UNION SELECT 'form:'||a.form_id,'candidate_lemma','lemma:'||a.lemma||COALESCE(':'||a.root,'') FROM analysis a UNION SELECT 'lemma:'||lemma||COALESCE(':'||root,''),'candidate_concept','concept:'||concept FROM analysis WHERE concept IS NOT NULL;
    """)
    c.executemany('INSERT INTO metadata VALUES (?,?)',[(k,json.dumps(v,ensure_ascii=False)) for k,v in m.items() if k not in ('works','statements','concepts')])
    c.executemany('INSERT INTO work VALUES (?,?,?)',[(w['i'],w['id'],w['name']) for w in m['works']])
    source_loci=json.load(gzip.open(ROOT/'reader/loci.json.gz'))
    if source_loci['report']['projection_digest']!=m['projection_digest']:raise ValueError('locus digest mismatch')
    c.executemany('INSERT INTO locus VALUES (?,?,?)',[tuple(s['id']) for rows in source_loci['works'].values() for row in rows for s in row])
    c.executemany('INSERT INTO concept VALUES (?,?,?,?,?)',[(a,b,d,e,json.dumps(f,ensure_ascii=False)) for a,b,d,e,f in m['concepts']])
    for i,f in enumerate(forms):
        c.execute('INSERT INTO form VALUES (?,?,?,?,?)',(i,f['surface'],f['native'],f['packed'],f['mask']))
        c.executemany('INSERT INTO occurrence VALUES (?,?,?,?,?,?,?,?,?,?,?)',[(i,*o) for o in f['occ']])
        c.executemany('INSERT INTO analysis VALUES (?,?,?,?,?,?,?)',[(i,a['lemma'],a['kind'],a.get('root'),json.dumps(a['features']),json.dumps(a['rules']),a['concept']) for a in f['analyses']])
    c.executemany('INSERT INTO statement VALUES (?,?,?,?,?,?,?,?,?,?,?,?)',[(i,*[s[k] for k in ('work','record','slice','raw_start','raw_len','quote','actual','left','right','relation','note')]) for i,s in enumerate(m['statements'])]);c.commit();c.close()

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--panini');p.add_argument('--from-static',action='store_true');p.add_argument('--out',default=ROOT/'reader/knowledge');p.add_argument('--sqlite');a=p.parse_args()
    if a.from_static and a.sqlite:sqlite_build(a.sqlite,*verified_forms(a.out))
    elif a.panini:build(a.panini,a.out,a.sqlite)
    else:p.error('provide --panini or --from-static --sqlite')
