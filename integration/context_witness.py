"""Exact same-work contextual witness locators. No raw text copied or parse promoted."""
import argparse, base64, collections, gzip, json, re, sqlite3, sys, unicodedata
from pathlib import Path
from functools import lru_cache
from integration.knowledge_index import verified_forms,canonical_json,parse_chunk
from integration.derivational_evidence import read
from integration.knowledge_expansion import pack_json
from integration.varna_locus import LocusIndex,digest
from integration.heritage_evidence import OUT
from reference.adapters import roman
FLANK=8
MAX_HITS=12
SOURCES=('commentary','edition-witnesses','witnesses','mukta-supplement')

def target_patterns(out,queue):
    m,forms=verified_forms(out);ix=LocusIndex();bywork=collections.defaultdict(lambda:collections.defaultdict(list))
    qids={i for i,s,n,c in queue if c}
    byrecord=collections.defaultdict(list)
    for i in sorted(qids):
        for o in forms[i]['occ']:
            if not o[9] and o[7]>=0:byrecord[o[0],o[1]].append((i,o))
    for w in m['works']:
        for ri,r in enumerate(ix.work(w['id'])['records']):
            rs=byrecord.get((w['i'],ri))
            if not rs:continue
            native=base64.b64decode(r['ids'])
            blocked={x[0] for x in r['markers']+r['guards']}|{x['index'] for x in r['features']}
            # Only literal clean segments plus ordinary whitespace, never cross
            # punctuation, features, unresolved markers or record boundaries.
            run=bytearray();pos={}
            def flush():
                for i,o in rs:
                    a=o[7];b=a+o[8]
                    if a not in pos or b-1 not in pos:continue
                    x=pos[a];y=pos[b-1]+1
                    if x<FLANK or y+FLANK>len(run):continue
                    if bytes(run[x:y]).hex()!=forms[i]['native']:continue
                    pat=bytes(run[x-FLANK:y+FLANK])
                    bywork[w['id']][pat[:FLANK]].append((pat,i,o))
                run.clear();pos.clear()
            for k,x in enumerate(native):
                if k in blocked or (x>52 and x!=54):flush();continue
                if x==54:continue
                pos[k]=len(run);run.append(x)
            flush()
    return bywork

def source_runs(text,script,panini):
    from sanskrit_engine.phonology import parse
    rev={v:k for k,v in roman['iast'].items() if k<=52}
    # Split punctuation separately. No stripping accents, avagraha, digits or
    # uncertain editorial glyphs; such material terminates a match.
    rx=r'[a-zāīūṛṝḷḹṅñṭḍṇśṣṃḥḻ]+' if script=='iast' else r'[\u0900-\u0963]+'
    chunks=re.compile(r'\s+|'+rx+r'|.',re.DOTALL)
    offsets=[0]
    for ch in text:offsets.append(offsets[-1]+len(ch.encode()))
    run=bytearray();spans=[]
    def flush():
        if run:yield bytes(run),list(spans)
        run.clear();spans.clear()
    for m in chunks.finditer(text):
        s=m.group()
        if s.isspace():continue
        # Adjacent non-whitespace token-like glyphs (punctuation/accents) may
        # make a word incomplete; never treat parts as new independent words.
        if not re.fullmatch(rx,s) or any(unicodedata.category(ch)[0] in 'LMN' or ch in "’'ऽ" for ch in (text[m.start()-1:m.start()] if m.start() else '')+(text[m.end():m.end()+1])):
            yield from flush();continue
        if script=='iast':
            try:t=bytes(rev[x] for x in parse(s))
            except (KeyError,ValueError):yield from flush();continue
            if ''.join(roman['iast'][x] for x in t)!=s:yield from flush();continue
        else:
            t,ft=parse_chunk(s)
            if ft or not t or any(x>52 for x in t):yield from flush();continue
        if not t:yield from flush();continue
        spans.append((len(run),len(run)+len(t),offsets[m.start()],offsets[m.end()]))
        run.extend(t)
    yield from flush()

def build(panini,out=OUT,queue_dir=None):
    sys.path.insert(0,str(panini/'sanskrit-engine' if (panini/'sanskrit-engine').is_dir() else panini))
    # Accept the preceding immutable residual ledger; contextual evidence is
    # independent of any new generated-grammar coverage.
    queue_dir=queue_dir or out/'heritage'/'loop'
    parent=(queue_dir/'manifest.json').read_bytes();pm=json.loads(parent);queue=read(queue_dir,pm['files'][1])
    patterns=target_patterns(out,queue);counts=collections.Counter();hits=collections.defaultdict(list);sources=[]
    for name in SOURCES:
        d=out/name;raw=(d/'manifest.json').read_bytes();man=json.loads(raw)
        for w in man['works']:
            work=w['work'];pats=patterns.get(work)
            if not pats:continue
            sh=w.get('shard',w);file=sh.get('name',sh.get('file'));b=(d/file).read_bytes();assert digest(b)==sh['sha256']
            payload=json.loads(gzip.decompress(b))
            sid=len(sources);sources.append(dict(collection=name,work=work,file=file,sha256=sh['sha256'],manifest_sha256=digest(raw),source=w['source'],license=w.get('license',w.get('rights')),tier='commentary' if name=='commentary' else 'edition_or_mixed_witness'))
            for section,records in [('records',payload['records']),('verse_context',payload.get('verse_context',[]))]:
                for ri,r in enumerate(records):
                    if r.get('uncertain'):continue
                    text=r.get('iast',r.get('text'))
                    if text is None:continue
                    assert digest(text.encode())==r['sha256']
                    counts['source_records']+=1
                    script='iast' if 'iast' in r else 'devanagari'
                    for run,spans in source_runs(text,script,panini):
                        if len(run)<2*FLANK+2:continue
                        ends={x[1] for x in spans};starts={x[0] for x in spans}
                        for k in range(len(run)-2*FLANK-1):
                            for pat,i,o in pats.get(run[k:k+FLANK],()):
                                if not run.startswith(pat,k):continue
                                a=k+FLANK;b=k+len(pat)-FLANK
                                # Target must correspond to whole written units in
                                # the witness. Interior boundaries are evidence of spacing,
                                # not inferred independent pada or morphological analysis.
                                if a not in starts or b not in ends:continue
                                ss=[s for s in spans if a<=s[0] and s[1]<=b]
                                if not ss:continue
                                key=(i,o[0],o[1],o[3]);v=hits[key]
                                h=dict(source=sid,section=section,record=ri,record_sha256=r['sha256'],raw_start=ss[0][2],raw_length=ss[-1][3]-ss[0][2],native_boundaries=[s[1]-a for s in ss[:-1]],tier=r.get('tier',section))
                                if h in v:continue
                                if len(v)<MAX_HITS:v.append(h)
                                else:counts['additional_hits_over_cap']+=1
    rows=[[list(k),v] for k,v in sorted(hits.items())]
    counts.update(matched_occurrences=len(rows),with_internal_written_boundaries=sum(any(h['native_boundaries'] for h in v) for _,v in rows),matches=sum(len(v) for _,v in rows),source_collections=len({s['collection'] for s in sources}),source_works=len({s['work'] for s in sources}),pattern_occurrences=sum(len(x) for d in patterns.values() for x in d.values()))
    dest=out/'context-witness';dest.mkdir(exist_ok=True)
    manifest=dict(version=1,parent_manifest=str(queue_dir.relative_to(out)/'manifest.json'),parent_sha256=digest(parent),scope='Literal same-work native-match with eight clean phonemes either side and whole written source units; whitespace only normalized, no inferred accent or parse; provenance locators only',flank=FLANK,max_hits=MAX_HITS,sources=sources,counts=dict(counts),file=pack_json(dest/'matches.json.gz',rows))
    (dest/'manifest.json').write_bytes(canonical_json(manifest));print(dict(counts),flush=True)
def db(out,path):
    d=out/'context-witness';m=json.loads((d/'manifest.json').read_bytes())
    with sqlite3.connect(path) as c:
        c.execute('CREATE TABLE context_witness(form_id INTEGER,work INTEGER,record INTEGER,raw_start INTEGER,payload TEXT,PRIMARY KEY(form_id,work,record,raw_start))')
        for k,v in read(d,m['file']):c.execute('INSERT INTO context_witness VALUES (?,?,?,?,?)',(*k,json.dumps(v,ensure_ascii=False)))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('panini',type=Path);a=p.parse_args();build(a.panini)
