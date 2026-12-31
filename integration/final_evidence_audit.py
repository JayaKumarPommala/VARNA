"""Non-destructive, witness-scoped audit of all 1,557 effective residual positions."""
import argparse,csv,json,re,sqlite3
from collections import Counter
from hashlib import sha256
from pathlib import Path
from reference.codec import decode
from integration.residual_audit import ResidualIndex,STRUCT

# Explicitly collated positions in the pinned source; never a generic digit rule.
# Evidence identifiers resolve to named edition URLs in the Markdown report.
PLUTA={
 ('6:17',188):('गच्छी','T6'),('6:17',236):('समश्नुता','T6'),
 ('7:21',111):('इदमदर्शनमिती','A13'),
 ('8:126',46):('मनुष्या','C293'),('8:288',105):('ह्यरा','C418'),
 ('8:385',73):('पुनरावर्तन्त','C53'),('8:385',141):('व्यावर्तना','C53'),
 ('8:386',31):('सम्पूर्यत','C53'),('15:3',481):('रक्षते','AR3'),
 ('15:3',493):('रक्षतो','AR3'),('24:52',62):('बालाका','K4'),
 ('24:52',683):('दागा','K4')}
KAMPA={('80:7',39):('सुप्राव्ये','RV125',2),('105:20',298):('तन्वं','RV71',1)}
WITNESSES=('SD-parama','Titi-parama','SD-paramahansaparivrAjaka')
def clean(t):return ''.join(x for x in t if '\u0900'<=x<='\u0963' or x=='ꣳ')
def fix(t):return t.replace('्ऱृ','ृ').replace('ऱृ','ऋ')
def certify(source,lines):
    """Compare both sides of each proposed correction; produce source-local certificates."""
    texts=[]
    for seq in lines:
        t='';coords=[]
        for l in seq:
            a,b=l.split(':',1);part=clean(b);t+=part;coords.extend([int(a[1:])]*len(part))
        texts.append((t,coords))
    result=[]
    for m in re.finditer('ऱृ',source):
        left=clean(fix(source[max(0,m.start()-17):m.start()]));right=clean(fix(source[m.end():m.end()+17]))
        v='ऋ'
        if left.endswith('्'):left=left[:-1];v='ृ'
        hits=[]
        for name,(t,coords) in zip(WITNESSES,texts):
            for n in range(10,5,-1):
                fragment=left[-n:]+v+right[:n]
                i=t.find(fragment)
                if i>=0:
                    hits.append({'witness':name,'line_start':coords[i],'line_end':coords[i+len(fragment)-1],
                                 'context_chars_each_side':n,'context_sha256':sha256(fragment.encode()).hexdigest()})
                    break
        if len(hits)<2:raise ValueError('insufficient textual alignment')
        result.append({'byte_start':len(source[:m.start()].encode()),'replacement':v,'native_id':31,'hits':hits})
    return result

class EvidenceIndex(ResidualIndex):
    def __init__(self,path):
        super().__init__(path)
        self.db.executescript("""CREATE TABLE IF NOT EXISTS varna_final_evidence(
          source_id INTEGER NOT NULL,pos INTEGER NOT NULL,role TEXT NOT NULL,
          state TEXT NOT NULL,evidence TEXT NOT NULL,anchor INTEGER,native_candidate INTEGER,
          value INTEGER, PRIMARY KEY(source_id,pos),
          FOREIGN KEY(source_id) REFERENCES varna_source(id));
          CREATE INDEX IF NOT EXISTS varna_final_evidence_role ON varna_final_evidence(role,source_id,pos);
          CREATE INDEX IF NOT EXISTS varna_final_evidence_candidate ON varna_final_evidence(native_candidate,source_id,pos);""")
    def find_evidence(self,role):
        return self.db.execute('SELECT * FROM varna_final_evidence WHERE role=? ORDER BY source_id,pos',(role,))
    def find_witness_candidate(self,token):
        # Separate from original exact lexical search; never bridges a barrier.
        return self.db.execute("SELECT * FROM varna_final_evidence WHERE native_candidate=? AND state='parallel_reading' ORDER BY source_id,pos",(token,))

def run(base,target,out,witness=None):
    base,target,out=Path(base),Path(target),Path(out)
    if target.exists():raise FileExistsError(target)
    out.mkdir(parents=True,exist_ok=True)
    with sqlite3.connect(f'{base.resolve().as_uri()}?mode=ro',uri=True) as src,sqlite3.connect(target) as dst:src.backup(dst)
    idx=EvidenceIndex(target);db=idx.db
    frame=db.execute("SELECT frame FROM varna_source WHERE locator='65:0'").fetchone()[0]
    raw=decode(frame,require_unique=False).source
    manifest=out/'rra-collation.json'
    if witness:
        rows=certify(raw.decode(),json.loads(Path(witness).read_text()))
        manifest.write_text(json.dumps({'source_sha256':sha256(raw).hexdigest(),'pairs':rows},ensure_ascii=False,indent=2)+'\n')
    cert=json.loads(manifest.read_text());assert cert['source_sha256']==sha256(raw).hexdigest()
    pairs={p['byte_start']:p for p in cert['pairs']};assert len(pairs)==42
    counts=Counter();states=Counter();glyphs=Counter();ledger=[];seen=set();last=None
    def add(sid,loc,pos,role,state,ev,anchor=None,native=None,value=None):
        assert (sid,pos) not in seen;seen.add((sid,pos));counts[role]+=1;states[state]+=1
        db.execute('INSERT INTO varna_final_evidence VALUES(?,?,?,?,?,?,?,?)',(sid,pos,role,state,ev,anchor,native,value))
        ledger.append((loc,pos,role,state,ev,anchor,native,value))
    with db:
        db.execute('DELETE FROM varna_final_evidence')
        for sid,loc,pos,off,n,g,kind,role,old_anchor,matras,f in db.execute("""SELECT m.source_id,s.locator,m.pos,m.byte_start,m.byte_count,m.glyph,n.kind,r.role,r.anchor,r.matras,s.frame FROM varna_marker m JOIN varna_source s ON s.id=m.source_id LEFT JOIN varna_notation n USING(source_id,pos) LEFT JOIN varna_residual r USING(source_id,pos) WHERE n.kind IS NOT NULL OR r.role IS NOT NULL ORDER BY m.source_id,m.pos"""):
            if role in STRUCT:continue
            if sid!=last:d=decode(f,require_unique=False);last=sid
            assert d.source[off:off+n]==g
            before=d.source[:off].decode();key=(loc,pos)
            if kind:
                add(sid,loc,pos,kind,'written_sign_only','NOTATION');continue
            if key in PLUTA:
                suffix,ev=PLUTA[key];assert g.decode()=='३' and before.rstrip().endswith(suffix)
                j=pos-1
                if d.tokens[j]==54 and before[-1].isspace():j-=1
                assert 25<=d.tokens[j]<=38
                add(sid,loc,pos,'collated_pluta','duration_verified',ev,j,None,3)
            elif key in KAMPA:
                suffix,ev,k=KAMPA[key];assert before.rstrip().endswith(suffix)
                # Source numeral is not a length indication: store the parallel witness kampa class.
                j=pos-1
                while d.tokens[j] in (54,47):j-=1
                assert 25<=d.tokens[j]<=38
                add(sid,loc,pos,'parallel_kampa','parallel_accent',ev,j,None,k)
            elif role=='rra_vocalic_r_sequence':
                assert loc=='65:0'
                offset=off if g.decode()=='ऱ' else off-3
                assert offset in pairs
                add(sid,loc,pos,'witness_rra_vocalic_r','parallel_reading','PARAMA:'+str(offset),pos if g.decode()=='ऱ' else pos-1,31 if g.decode()=='ऱ' else None)
            elif role=='other_rra' and loc=='97:256':
                assert g.decode()=='ऱ्' and d.source[off+n:].decode().startswith('हस्वो')
                # Source order differs from the alternate witness: no individual token substitution.
                add(sid,loc,pos,'witness_hrasva_variant','parallel_reading','VARAHA')
            elif role=='unresolved_colon' and loc=='46:5':
                assert g==b':' and before.endswith('संकेत')
                add(sid,loc,pos,'witness_visarga','parallel_reading','NIRVANA',pos,48)
            elif role=='unresolved_dot' and loc=='9:262':
                assert before.endswith('अद्द्')
                add(sid,loc,pos,'witness_editorial_artifact','parallel_reading','BRHAD437')
            elif role=='ordinary_candrabindu' and loc=='8:505':
                assert before.endswith('िदद्')
                add(sid,loc,pos,'witness_idam_variant','parallel_reading','C687')
            elif role=='confirmed_pluta':
                add(sid,loc,pos,role,'duration_verified','PRIOR-PLUTA',old_anchor,None,matras)
            elif role in ('written_short_e','written_short_o'):
                add(sid,loc,pos,role,'written_quality_verified','UNICODE-SHORT',None,None,1)
            else:
                add(sid,loc,pos,role,'unresolved','SOURCE-ONLY')
        for sid,loc,pos,mp in db.execute('SELECT g.source_id,s.locator,g.pos,g.marker_pos FROM varna_projection_guard g JOIN varna_source s ON s.id=g.source_id'):
            add(sid,loc,pos,'short_vowel_guard','guard_retained','UNICODE-SHORT',mp)
        assert len(seen)==1557
    # Rescan source, not the derived indexes, for actually written accents.
    for frame,digest in db.execute('SELECT frame,digest FROM varna_source'):
        assert sha256(frame).hexdigest()==digest
        d=decode(frame,require_unique=False)
        glyphs.update(x for x in d.source.decode() if x in '॒॑' or 0x1cd0<=ord(x)<0x1d00 or 0xa8e0<=ord(x)<0xa900)
    assert db.execute('PRAGMA integrity_check').fetchone()[0]=='ok'
    assert not db.execute('PRAGMA foreign_key_check').fetchall()
    db.execute('ATTACH DATABASE ? AS baseline',(str(base.resolve()),))
    for table in ('varna_source','varna_marker','varna_token','varna_projection_guard','varna_notation','varna_residual'):
        for l,r in [('main','baseline'),('baseline','main')]:
            assert not db.execute(f'SELECT * FROM {l}.{table} EXCEPT SELECT * FROM {r}.{table} LIMIT 1').fetchone(),table
    db.execute('DETACH DATABASE baseline')
    with (out/'positions.csv').open('w',newline='',encoding='utf-8') as f:
        w=csv.writer(f,lineterminator='\n');w.writerow(('locator','position','role','state','evidence','anchor','native_candidate','value'));w.writerows(sorted(ledger,key=lambda r:(tuple(map(int,r[0].split(':'))),r[1])))
    report={'effective_positions':len(seen),'roles':dict(sorted(counts.items())),'states':dict(sorted(states.items())),'written_accent_range_scan':{f'U+{ord(k):04X}':v for k,v in glyphs.items()},'new_collated_pluta':counts['collated_pluta'],'parallel_kampa':counts['parallel_kampa'],'rra_pairs':42,'original_postings':db.execute('SELECT count(*) FROM varna_token').fetchone()[0],'parallel_r_candidate_postings':len(list(idx.find_witness_candidate(31))),'archive_records':db.execute('SELECT count(*) FROM varna_source').fetchone()[0],'original_tables_identical':True,'integrity':'ok','ledger_sha256':sha256((out/'positions.csv').read_bytes()).hexdigest()}
    (out/'results.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2));idx.close()

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('base');p.add_argument('target');p.add_argument('out');p.add_argument('--witness');a=p.parse_args();run(a.base,a.target,a.out,a.witness)
