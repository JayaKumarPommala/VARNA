"""Read-only citation slices on the *published reader snapshot*, not the unavailable prior archive.

Coordinates are UTF-8 bytes in two distinct streams. A slice is a source reading
unit, not an assertion that its printed number is a unique metrical verse.
"""
import argparse, base64, csv, gzip, hashlib, json, re, sqlite3, struct
from collections import Counter, defaultdict
from pathlib import Path
from integration.varna_locus import ROOT, LocusIndex, digest, load
from integration.corpus_triage import REF, BRIH, DELIM, DIGITS

RAW='f1a2d8c3fe97b751c97831a9e9e06e50c46a3711f2b3a79d3c91d23a49a1e424'
PROJECTION='ae01ff630c2661e76caeb53d332d3f5903ed42835a72e6665653a6c5ffc1f0e5'
RANGE=re.compile(r'॥\s*([०-९0-9]+\s*-\s*[०-९0-9]+)\s*॥')
SPECIAL_BRIH=re.compile(r'बृह\.\s*([०-९0-9]+[,.][०-९0-9]+[,.][०-९0-9]+)\s*॥')
HEADING=re.compile(r'(?=(॥[^॥]+॥))')
DIVISIONS=('adhyaya','mundaka','prashna','valli','prapathaka','chapter','khanda','brahmana','anuvaka','section','pada','kanda','part')
NUMBERS=('number_in_brahmana','number_in_khanda','number_in_valli','number_in_prashna','number_in_adhyaya')
STATUS=('explicit_single','explicit_range','heading_only','unnumbered')

def byte_offsets(s):
    b=[0]
    for c in s:b.append(b[-1]+len(c.encode()))
    return b

def projection_map(raw,projection):
    """Map each projected character's *end* to exact raw UTF-8 byte end."""
    offsets=byte_offsets(raw); out=[]; chars=[]
    for j,m in enumerate(re.finditer(r'\S+',raw)):
        if j:
            chars.append(' ');out.append(offsets[m.start()])
        for i in range(m.start(),m.end()):
            chars.append(raw[i]);out.append(offsets[i+1])
    if ''.join(chars)!=projection: raise ValueError('projection mismatch')
    return [0]+out

def residual_ledger(root=ROOT):
    p=root/'integration/residual-audit/positions.csv'
    expected=load(p.parent/'results.json')['ledger_sha256']
    if digest(p.read_bytes())!=expected:raise ValueError('residual ledger digest mismatch')
    d=defaultdict(dict)
    with p.open(encoding='utf-8') as f:
        for row in csv.DictReader(f):
            d[int(row['work_index']),int(row['record_index'])][int(row['position'])]=row['role']
    return d

def make_slices(wi,r,residual):
    raw,p=r['sa'],r['projection']; offsets=byte_offsets(p); mapping=projection_map(raw,p)
    rawb,pb=raw.encode(),p.encode()
    marks={m[0]:m for m in r['markers']}
    byoff={m[1]:m for m in r['markers']}
    def chars(a,b,allowed,only_digits=False):
        pos=[]
        for j in range(a,b):
            if only_digits and p[j] not in DIGITS:continue
            if p[j].isspace():continue
            m=byoff.get(offsets[j])
            if not m or not allowed(m):return []
            pos.append(m[0])
        return pos
    events=[] # (start,end,status,raw label, marker positions)
    for m in REF.finditer(p):
        positions=chars(*m.span(1),lambda x:x[4]=='R01')
        if not positions:continue
        end=m.end(1)
        close=re.match(r'\s*'+DELIM,p[end:])
        if close:end+=close.end()
        events.append((m.start(),end,'explicit_single',m.group(1),positions))
    for regex in (BRIH,SPECIAL_BRIH):
        if wi!=9:continue
        for m in regex.finditer(p):
            group=2 if regex is BRIH else 1
            pos=chars(*m.span(group),lambda x:x[4]=='R02' or residual.get(x[0])=='reference_number',only_digits=regex is SPECIAL_BRIH)
            if not pos:continue
            # include audited abbreviation punctuation in the locator; don't invent a semantic division.
            pos=sorted(set(pos)|{x[0] for x in r['markers'] if offsets[m.start()]<=x[1]<offsets[m.end()] and (x[4]=='R02' or residual.get(x[0])=='reference_number')})
            # SPECIAL_BRIH can duplicate BRIH. Prefer the full match.
            if any(e[1]==m.end() and e[3]==m.group(group) for e in events):continue
            events.append((m.start(),m.end(),'explicit_single',m.group(group),pos))
    for m in RANGE.finditer(p):
        pos=chars(*m.span(1),lambda x:residual.get(x[0])=='reference_range',True)
        if not pos:continue
        events.append((m.start(),m.end(),'explicit_range',m.group(1),pos))
    # Only isolate bounded, audited headings; bare section numbers stay annotation markers.
    for m in HEADING.finditer(p):
        a,b=m.span(1)
        pos=[i for i,x in marks.items() if offsets[a]<=x[1]<offsets[b] and residual.get(i) in ('heading_colon','section_number')]
        if pos and not any(a<e[1] and b>e[0] for e in events):
            events.append((a,b,'heading_only',m.group(1),pos))
    events.sort(key=lambda e:(e[1],e[0]))
    slices=[]; start=0
    def emit(end,status,label=None,anchors=()):
        nonlocal start
        if end<=start:return
        # Assign intervening original whitespace to the next slice, and final whitespace to the last.
        a=mapping[start];b=len(rawb) if end==len(p) else mapping[end]
        x,y=offsets[start],offsets[end]
        ids=[m[0] for m in r['markers'] if x<=m[1] and m[1]+m[2]<=y]
        guards=[g[0] for g in r['guards'] if x<=g[2] and g[2]+g[3]<=y]
        evidence=[e for e in r['evidence'] if int(e['position']) in ids or int(e['position']) in guards]
        div=[(k,r['ref'][k]) for k in DIVISIONS if k in r['ref']]
        upstream={k:r['ref'][k] for k in NUMBERS if k in r['ref']}
        if not div and r['ref'].get('unit')=='mantra':upstream['passage']=r['ref']['passage']
        # Level 3 is the preserved printed label, not a guessed verse number.
        row={'id':[wi,r['n']-1,len(slices)],'status':status,'raw_ref':label,'ref_positions':list(anchors),
             'byte_start':a,'byte_length':b-a,'projection_start':x,'projection_length':y-x,
             'sha256':digest(rawb[a:b]),'projection_sha256':digest(pb[x:y]),
             'divisions':div,'upstream_numbers':upstream,
             'level_1':div[0] if div else None,'level_2':div[1] if len(div)>1 else None,
             'level_3':label if status.startswith('explicit_') else None,
             'overlay_counts':dict(Counter(e['state'] for e in evidence)),'marker_count':len(ids),'guard_count':len(guards),
             'structural_annotations':[[i,residual[i]] for i in ids if residual.get(i) in ('reference_range','reference_number','section_number','heading_colon')]}
        slices.append(row); start=end
    for a,b,status,label,anchors in events:
        if b<=start:continue
        if status=='heading_only':
            if a<start:continue
            if a>start and p[start:a].strip():emit(a,'unnumbered')
        emit(b,status,label,anchors)
    if start<len(p):emit(len(p),'unnumbered')
    if not slices:raise ValueError('empty source projection; no inferred slice')
    assert b''.join(rawb[x['byte_start']:x['byte_start']+x['byte_length']] for x in slices)==rawb
    assert b''.join(pb[x['projection_start']:x['projection_start']+x['projection_length']] for x in slices)==pb
    # Every ledger entry stays inside exactly one slice, even if not a numbering anchor.
    assert sum(x['marker_count'] for x in slices)==len(r['markers'])
    assert sum(x['guard_count'] for x in slices)==len(r['guards'])
    assert sum(sum(x['overlay_counts'].values()) for x in slices)==len(r['evidence'])
    return slices

SCHEMA="""
PRAGMA foreign_keys=ON;
CREATE TABLE snapshot(key TEXT PRIMARY KEY,value TEXT NOT NULL);
CREATE TABLE works(work_index INTEGER PRIMARY KEY,slug TEXT UNIQUE NOT NULL,meta TEXT NOT NULL);
CREATE TABLE varna_source(id INTEGER PRIMARY KEY,work_index INTEGER NOT NULL REFERENCES works,record_index INTEGER NOT NULL,raw BLOB NOT NULL,projection BLOB NOT NULL,raw_sha256 TEXT NOT NULL,packed BLOB NOT NULL, UNIQUE(work_index,record_index));
CREATE TABLE varna_locus(work_index INTEGER NOT NULL,record_index INTEGER NOT NULL,slice_seq INTEGER NOT NULL,source_id INTEGER NOT NULL REFERENCES varna_source,byte_start INTEGER NOT NULL,byte_length INTEGER NOT NULL,projection_start INTEGER NOT NULL,projection_length INTEGER NOT NULL,locus_status TEXT NOT NULL,raw_ref TEXT,meta TEXT NOT NULL,level_1 TEXT GENERATED ALWAYS AS (json_extract(meta,'$.level_1')) VIRTUAL,level_2 TEXT GENERATED ALWAYS AS (json_extract(meta,'$.level_2')) VIRTUAL,level_3 TEXT GENERATED ALWAYS AS (json_extract(meta,'$.level_3')) VIRTUAL,raw_ref_marker_positions TEXT GENERATED ALWAYS AS (json_extract(meta,'$.ref_positions')) VIRTUAL,PRIMARY KEY(work_index,record_index,slice_seq));
CREATE INDEX locus_citation ON varna_locus(work_index,raw_ref);
CREATE INDEX locus_source ON varna_locus(source_id,slice_seq);
CREATE TABLE varna_token(source_id INTEGER NOT NULL REFERENCES varna_source,pos INTEGER NOT NULL,token INTEGER NOT NULL,PRIMARY KEY(source_id,pos));
CREATE INDEX token_lookup ON varna_token(token,source_id,pos);
CREATE TABLE varna_marker(source_id INTEGER NOT NULL REFERENCES varna_source,pos INTEGER NOT NULL,byte_start INTEGER NOT NULL,byte_count INTEGER NOT NULL,glyph BLOB NOT NULL,reason TEXT NOT NULL,PRIMARY KEY(source_id,pos));
CREATE INDEX marker_lookup ON varna_marker(glyph,source_id,pos);
CREATE TABLE varna_projection_guard(source_id INTEGER NOT NULL,pos INTEGER NOT NULL,marker_pos INTEGER NOT NULL,byte_start INTEGER NOT NULL,byte_count INTEGER NOT NULL,PRIMARY KEY(source_id,pos),FOREIGN KEY(source_id,marker_pos) REFERENCES varna_marker(source_id,pos));
CREATE TABLE varna_residual(source_id INTEGER NOT NULL,pos INTEGER NOT NULL,role TEXT NOT NULL,PRIMARY KEY(source_id,pos),FOREIGN KEY(source_id,pos) REFERENCES varna_marker(source_id,pos));
CREATE TABLE varna_evidence(source_id INTEGER NOT NULL,pos INTEGER NOT NULL,meta TEXT NOT NULL,PRIMARY KEY(source_id,pos));
CREATE VIEW varna_notation AS SELECT source_id,pos,meta FROM varna_evidence WHERE json_extract(meta,'$.state')='written_sign_only';
"""

def j(v):return json.dumps(v,ensure_ascii=False,separators=(',',':'))

def build(path,manifest=None,reader=ROOT/'reader'):
    path=Path(path)
    if path.exists():raise FileExistsError(path)
    ix=LocusIndex(reader); cat=ix.catalog
    if (cat['source_digest'],cat['projection_digest'])!=(RAW,PROJECTION):raise ValueError('snapshot mismatch')
    ledger=residual_ledger(); rawhash=hashlib.sha256(); phash=hashlib.sha256()
    counts=Counter(); all_slices={}; matched=Counter()
    db=sqlite3.connect(path)
    try:
        db.executescript(SCHEMA)
        with db:
            for k,v in [('raw_digest',RAW),('projection_digest',PROJECTION),('prior_archive_digest',cat['old_archive_digest']),('scope','public_reader_snapshot')]:db.execute('INSERT INTO snapshot VALUES(?,?)',(k,v))
            sid=0
            for slug,w in ix.works.items():
                wi=w['i']; work=ix.work(slug); db.execute('INSERT INTO works VALUES(?,?,?)',(wi,slug,j(w)))
                out=[]
                for r in work['records']:
                    sid+=1; ri=r['n']-1; raw=r['sa'].encode(); proj=r['projection'].encode()
                    if digest(raw)!=r['sha256']:raise ValueError('record checksum mismatch')
                    for h,b in ((rawhash,raw),(phash,proj)):h.update(struct.pack('<Q',len(b)));h.update(b)
                    rs=ledger.get((wi,ri),{}); slices=make_slices(wi,r,rs); out.append(slices)
                    db.execute('INSERT INTO varna_source VALUES(?,?,?,?,?,?,?)',(sid,wi,ri,raw,proj,r['sha256'],bytes.fromhex(r['packed'])))
                    db.executemany('INSERT INTO varna_locus VALUES(?,?,?,?,?,?,?,?,?,?,?)',((wi,ri,s['id'][2],sid,s['byte_start'],s['byte_length'],s['projection_start'],s['projection_length'],s['status'],s['raw_ref'],j(s)) for s in slices))
                    db.executemany('INSERT INTO varna_token VALUES(?,?,?)',((sid,i,t) for i,t in enumerate(ix.searchable(r)) if t<64))
                    db.executemany('INSERT INTO varna_marker VALUES(?,?,?,?,?,?)',((sid,i,a,n,bytes.fromhex(h),reason) for i,a,n,h,reason,_,_ in r['markers']))
                    db.executemany('INSERT INTO varna_projection_guard VALUES(?,?,?,?,?)',((sid,*g) for g in r['guards']))
                    db.executemany('INSERT INTO varna_residual VALUES(?,?,?)',((sid,i,role) for i,role in rs.items()))
                    db.executemany('INSERT INTO varna_evidence VALUES(?,?,?)',((sid,int(e['position']),j(e)) for e in r['evidence']))
                    counts.update(records=1,raw_bytes=len(raw),projection_bytes=len(proj),slices=len(slices))
                    counts.update(s['status'] for s in slices)
                    refs={i for s in slices for i in s['ref_positions']}
                    for m in r['markers']:
                        role=rs.get(m[0],m[4])
                        if role in ('R01','R02','reference_range','reference_number','heading_colon','section_number') and m[0] in refs:matched[role]+=1
                all_slices[slug]=out
            assert (rawhash.hexdigest(),phash.hexdigest())==(RAW,PROJECTION)
            assert (counts['records'],counts['raw_bytes'],counts['projection_bytes'])==(8328,3419521,3416749)
            assert db.execute('SELECT count(*) FROM varna_token').fetchone()[0]==1294776
            assert db.execute('SELECT count(*) FROM varna_marker').fetchone()[0]==18709
            assert db.execute('SELECT count(*) FROM varna_projection_guard').fetchone()[0]==38
            assert db.execute('SELECT count(*) FROM varna_evidence').fetchone()[0]==1557
            assert db.execute('SELECT count(*) FROM varna_token JOIN varna_projection_guard USING(source_id,pos)').fetchone()[0]==0
            assert db.execute('PRAGMA integrity_check').fetchone()[0]=='ok'
            assert not db.execute('PRAGMA foreign_key_check').fetchall()
        report={'scope':'public_reader_snapshot','raw_digest':RAW,'projection_digest':PROJECTION,'counts':dict(counts),'anchor_marker_counts':dict(matched),'native_postings':1294776,'markers':18709,'guards':38,'evidence':1557}
        if manifest:
            data={'report':report,'works':all_slices}
            Path(manifest).write_bytes(gzip.compress(j(data).encode(),mtime=0))
        return report
    except Exception:
        db.close();path.unlink(missing_ok=True);raise
    finally:db.close()

class SliceIndex:
    """Read-only SQLite API; source content and record-level packed view remain separate."""
    def __init__(self,path,reader=ROOT/'reader'):
        self.reader=LocusIndex(reader)
        self.db=sqlite3.connect(Path(path).resolve().as_uri()+'?mode=ro',uri=True)
        self.db.execute('PRAGMA query_only=ON')
        snap=dict(self.db.execute('SELECT key,value FROM snapshot'))
        if (snap.get('raw_digest'),snap.get('projection_digest'))!=(RAW,PROJECTION):raise ValueError('snapshot mismatch')
    def close(self):self.db.close()
    def _work(self,w):
        if isinstance(w,int) and not isinstance(w,bool):
            row=self.db.execute('SELECT slug FROM works WHERE work_index=?',(w,)).fetchone()
            if row:w=row[0]
        if w not in self.reader.works:raise KeyError(w)
        return self.reader.works[w]
    def list_works(self,volume_name=None,search_prefix=None,offset=0,limit=108):
        if type(offset)!=int or type(limit)!=int or offset<0 or not 1<=limit<=108:raise ValueError('invalid pagination')
        result=[]
        for slug,w in self.reader.works.items():
            c=self.reader.commentary_references(slug)
            if volume_name and volume_name.casefold() not in c['volume']['title'].casefold():continue
            if search_prefix and not any(str(w[k]).casefold().startswith(search_prefix.casefold()) for k in ('id','title','name')):continue
            sample=self.reader.work(slug)['records']
            keys={k for r in sample for k in r['ref']}
            div=[k for k in DIVISIONS if k in keys]
            result.append({**w,'division_label_template':{'level_1':div[0] if div else None,'level_2':div[1] if len(div)>1 else None,'level_3':'printed_reference'},'commentary':c['entry'],'volume':c['volume']})
        return result[offset:offset+limit]
    def get_toc(self,work,level_1=None,level_2=None):
        w=self._work(work)
        return [s for row in self.db.execute('SELECT meta FROM varna_locus WHERE work_index=? ORDER BY record_index,slice_seq',(w['i'],)) for s in [json.loads(row[0])] if (level_1 is None or s['level_1'] and s['level_1'][1]==level_1) and (level_2 is None or s['level_2'] and s['level_2'][1]==level_2)]
    def read_locus(self,slice_id,include_overlays=True):
        key=tuple(slice_id)
        if len(key)!=3 or any(type(x)!=int or x<0 for x in key):raise KeyError(key)
        row=self.db.execute('SELECT l.meta,s.raw,s.projection FROM varna_locus l JOIN varna_source s ON l.source_id=s.id WHERE l.work_index=? AND l.record_index=? AND l.slice_seq=?',key).fetchone()
        if not row:raise KeyError(key)
        s,raw,p=json.loads(row[0]),row[1],row[2]
        w=self._work(key[0]);r=self.reader.locus(w['id'],key[1]+1)
        if raw!=r['sa'].encode() or p!=r['projection'].encode():raise ValueError('record snapshot mismatch')
        a,b=s['byte_start'],s['projection_start'];z=b+s['projection_length']
        rb=raw[a:a+s['byte_length']];pb=p[b:z]
        if digest(rb)!=s['sha256'] or digest(pb)!=s['projection_sha256']:raise ValueError('slice digest mismatch')
        result={**s,'sanskrit':rb.decode(),'projection':pb.decode(),'record_iast':r['iast'],'record_packed':r['packed'],'record_native_view':self.reader.searchable(r),'record_scope':'IAST, packed and native views apply to the whole source record; no token-level alignment asserted','commentary':self.reader.commentary_references(w['id'],r['n']),'commentary_locus_specific_scope':'whole source record; verse-level alignment not asserted'}
        if include_overlays:
            markers=[m for m in r['markers'] if b<=m[1] and m[1]+m[2]<=z]
            guards=[g for g in r['guards'] if b<=g[2] and g[2]+g[3]<=z]
            ids={m[0] for m in markers}|{g[0] for g in guards}
            result.update(markers=markers,guards=guards,evidence=[e for e in r['evidence'] if int(e['position']) in ids],
                          residual=[{'position':i,'role':role} for i,role in self.db.execute('SELECT r.pos,r.role FROM varna_residual r JOIN varna_source s ON r.source_id=s.id WHERE s.work_index=? AND s.record_index=? ORDER BY r.pos',key[:2]) if i in ids])
        return result
    def step_locus(self,slice_id,direction,skip_headings=False):
        if direction not in ('prev','next'):raise ValueError('invalid direction')
        key=tuple(slice_id)
        if len(key)!=3 or any(type(x)!=int or x<0 for x in key):raise KeyError(key)
        if not self.db.execute('SELECT 1 FROM varna_locus WHERE (work_index,record_index,slice_seq)=(?,?,?)',key).fetchone():raise KeyError(key)
        op,order=('<','DESC') if direction=='prev' else ('>','ASC')
        row=self.db.execute(f"SELECT work_index,record_index,slice_seq FROM varna_locus WHERE work_index=? AND (record_index,slice_seq){op}(?,?) "+("AND locus_status!='heading_only' " if skip_headings else '')+f"ORDER BY record_index {order},slice_seq {order} LIMIT 1",key).fetchone()
        return {'target':list(row) if row else None,'at_boundary':row is None}
    def find_marker(self,glyph):
        if isinstance(glyph,str):glyph=glyph.encode()
        return self.db.execute('SELECT s.work_index,s.record_index,m.pos,m.byte_start,m.byte_count FROM varna_marker m JOIN varna_source s ON s.id=m.source_id WHERE glyph=? ORDER BY s.work_index,s.record_index,m.pos',(glyph,))
    def find(self,tokens):
        tokens=tuple(tokens)
        if not tokens or any(type(t)!=int or not 0<=t<64 for t in tokens):raise ValueError('native IDs required')
        if len(tokens)>32:
            return ((self.reader.works[w]['i'],n-1,pos) for w,n,pos in self.reader.search(tokens,'native'))
        joins=' '.join(f'JOIN varna_token t{i} ON t{i}.source_id=t0.source_id AND t{i}.pos=t0.pos+{i} AND t{i}.token=?' for i in range(1,len(tokens)))
        return self.db.execute('SELECT s.work_index,s.record_index,t0.pos FROM varna_token t0 '+joins+' JOIN varna_source s ON s.id=t0.source_id WHERE t0.token=? ORDER BY s.work_index,s.record_index,t0.pos',(*tokens[1:],tokens[0]))

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('database');p.add_argument('--manifest');a=p.parse_args()
    print(json.dumps(build(a.database,a.manifest),indent=2))
