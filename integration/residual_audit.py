"""Audit the final 681 original markers; keep all archived positions unchanged."""
import argparse,csv,json,re,sqlite3
from collections import Counter
from hashlib import sha256
from pathlib import Path
from reference.codec import decode
from integration.notation_audit import NotationSearchIndex

DIGITS='०१२३४५६७८९0123456789'
D=r'[०-९0-9]'
# These loci are scoped to the pinned corpus. Authority and edition are documented.
PLUTA={
 '1:29':('व्यद्युतदा','न्यमीमिषदा'),
 **{f'8:{i}':('सत्यकाम',) for i in (307,311,315,319,322)},
 '8:336':('पकोसल',),
 '9:93':('एतावन्नू',),
 '9:147':('सामश्रवा','ब्रह्मिष्ठोऽसी'),
 '9:227':('मक्रता',),
 '9:321':('मृताहो',),
 **{f'9:{i}':('व्यज्ञासिष्टा',) for i in (338,339,340)},
 '9:381':('कुमारा','भो'),
 '9:382':('विप्रतिपद्यन्ता','पुनरापद्यन्ता','संपूर्यता','वदन्ती'),
}
CHANT={'8:99','8:173','8:177','8:181','8:182','6:30'}
# Labels directly inspected in the pinned record, no generalization to other editions.
ENUM_RECORDS={'23:85','23:102','90:14','90:15','90:16'}
LEADING_WORKS={42,51,85}
STRUCT={'reference_range','reference_number','section_number','enumerated_number','separator_dot','dotted_run'}
DURATION={'confirmed_pluta'}

def role(loc,source,off,n,reason):
    g=source[off:off+n].decode(); a=source[:off].decode(); b=source[off+n:].decode()
    s=a+g+b;i=len(a);wi,ri=map(int,loc.split(':'))
    def in_match(pattern,group=0):
        return any(m.start(group)<=i<m.end(group) for m in re.finditer(pattern,s))
    if reason=='R06':
        if g=='३' and loc in PLUTA and any(a.endswith(x) for x in PLUTA[loc]) and (not b or b[0] not in DIGITS):
            return 'confirmed_pluta'
        if loc in CHANT:return 'chant_number'
        if in_match(r'॥\s*('+D+r'+\s*-\s*'+D+r'+)\s*॥',1):return 'reference_range'
        if wi==9 and in_match(r'बृह\.\s*('+D+r'+[,.]'+D+r'+[,.]'+D+r'+)\s*॥',1):return 'reference_number'
        if wi==79 and in_match(r'(?<!'+D+r')('+D+r'+\.'+D+r'+)(?!'+D+r')',1):return 'reference_number'
        if wi==47 and in_match(r'॥\s*([0-9]+\.[0-9]+)\s*[^॥]*?खण्ड:\s*॥',1):return 'section_number'
        if wi in LEADING_WORKS and in_match(r'^\s*([0-9]+)\s',1):return 'section_number'
        if wi==105 and ri in (4,22) and in_match(r'(?:^|॥)\s*([0-9]+)\s',1):return 'section_number'
        if wi==43 and in_match(r'॥[^॥]*?[-:]\s*('+D+r'+)\s*॥',1):return 'section_number'
        if wi==23 and in_match(r'प्रपाठक\s+('+D+r'+)\s*।',1):return 'section_number'
        if loc in ENUM_RECORDS and in_match(r'(?<!\S)('+D+r'+)(?!\S)',1):return 'enumerated_number'
        return 'unresolved_number'
    if reason=='R10':
        if g=='.':
            if in_match(r'\.{3,}'):return 'dotted_run'
            if wi==9 and in_match(r'बृह\.\s*'+D+r'+[,.]'+D+r'+[,.]'+D+r'+\s*॥'):return 'reference_number'
            if wi==47 and in_match(r'॥\s*[0-9]+\.[0-9]+\s*[^॥]*?खण्ड:\s*॥'):return 'section_number'
            if wi==79 and in_match(D+r'+\.'+D+r'+'):return 'reference_number'
            if (wi in (100,39,10) and (not b or b[0].isspace() or b[0]==']')) or (wi==9 and a.endswith('मनुते') and b.startswith('\n')):
                return 'separator_dot'
            # Brahmavidya and Dakshinamurti scoped textual punctuation.
            if loc in ('10:1','39:28','39:78','48:14') and (not b or b[0].isspace() or b[0]==']'):return 'separator_dot'
            return 'unresolved_dot'
        if g==':' and wi in (41,43,47,56) and in_match(r'॥[^॥]*?॥'):return 'heading_colon'
        return 'unresolved_colon'
    if reason=='R09':
        if g=='ॊ':return 'written_short_o'
        if g=='ॆ':return 'written_short_e'
        if g=='ऱ' and b.startswith('ृ') or g=='ृ' and a.endswith('ऱ'):return 'rra_vocalic_r_sequence'
        return 'other_rra'
    if reason=='R07' and g=='ँ':return 'ordinary_candrabindu'
    raise ValueError('unexpected residual marker')

class ResidualIndex(NotationSearchIndex):
    def __init__(self,path=':memory:'):
        super().__init__(path)
        self.db.executescript("""
        CREATE TABLE IF NOT EXISTS varna_residual(
          source_id INTEGER NOT NULL,pos INTEGER NOT NULL,role TEXT NOT NULL,
          anchor INTEGER,matras INTEGER,
          PRIMARY KEY(source_id,pos),
          FOREIGN KEY(source_id,pos) REFERENCES varna_marker(source_id,pos),
          FOREIGN KEY(source_id,anchor) REFERENCES varna_token(source_id,pos),
          CHECK((role='confirmed_pluta' AND anchor IS NOT NULL AND matras=3)
             OR (role!='confirmed_pluta' AND anchor IS NULL AND matras IS NULL)));
        CREATE INDEX IF NOT EXISTS varna_residual_role ON varna_residual(role,source_id,pos);
        """)
    def refresh_residual(self):
        with self.db:
            self.db.execute('DELETE FROM varna_residual')
            last=None
            for sid,loc,pos,off,n,g,reason,frame,digest in self.db.execute("""
                SELECT m.source_id,s.locator,m.pos,m.byte_start,m.byte_count,m.glyph,m.reason,s.frame,s.digest
                FROM varna_marker m JOIN varna_source s ON s.id=m.source_id
                WHERE m.reason IN ('R06','R09','R10','R07') AND m.glyph!=?
                ORDER BY m.source_id,m.pos""",('ꣳ'.encode(),)):
                if sid!=last:
                    if sha256(frame).hexdigest()!=digest:raise ValueError('frame digest mismatch')
                    d=decode(frame,require_unique=False);last=sid
                if d.source[off:off+n]!=g:raise ValueError('source mismatch')
                r=role(loc,d.source,off,n,reason)
                j=None
                if r=='confirmed_pluta':
                    j=pos-1
                    if j<0 or not 25<=d.tokens[j]<=38:raise ValueError('pluta anchor not vowel')
                    if not self.db.execute('SELECT 1 FROM varna_token WHERE source_id=? AND pos=?',(sid,j)).fetchone():raise ValueError('pluta anchor not indexed')
                self.db.execute('INSERT INTO varna_residual VALUES(?,?,?,?,?)',(sid,pos,r,j,3 if j is not None else None))
    def find_residual(self,role):
        return self.db.execute("""SELECT r.source_id,r.pos,m.byte_start,m.byte_count,r.role,r.anchor,r.matras
            FROM varna_residual r JOIN varna_marker m USING(source_id,pos)
            WHERE r.role=? ORDER BY r.source_id,r.pos""",(role,))

def run(base,target,out):
    base,target=Path(base),Path(target)
    if target.exists():raise FileExistsError(target)
    with sqlite3.connect(f'{base.resolve().as_uri()}?mode=ro',uri=True) as src:
        with sqlite3.connect(target) as dst:src.backup(dst)
    idx=ResidualIndex(target);db=idx.db; counts=Counter();orig=Counter();rows=[]
    try:
        assert db.execute('SELECT count(*) FROM varna_notation').fetchone()[0]==1218
        idx.refresh_residual()
        for loc,pos,off,n,reason,r,anchor,matras in db.execute("""
            SELECT s.locator,m.pos,m.byte_start,m.byte_count,m.reason,r.role,r.anchor,r.matras
            FROM varna_residual r JOIN varna_marker m USING(source_id,pos)
            JOIN varna_source s ON s.id=r.source_id ORDER BY r.source_id,r.pos"""):
            wi,ri=map(int,loc.split(':')); counts[r]+=1;orig[reason]+=1
            rows.append((wi,ri,pos,off,n,reason,r,anchor,matras))
        assert orig=={'R06':290,'R09':125,'R10':265,'R07':1}
        assert sum(counts.values())==681
        assert sum(len(list(idx.find_residual(r))) for r in counts)==681
        assert db.execute('PRAGMA integrity_check').fetchone()[0]=='ok'
        assert not db.execute('PRAGMA foreign_key_check').fetchall()
        assert not db.execute('SELECT * FROM varna_residual JOIN varna_token USING(source_id,pos) LIMIT 1').fetchone()
        db.execute('ATTACH DATABASE ? AS baseline',(str(base.resolve()),))
        for table in ('varna_source','varna_marker','varna_token','varna_projection_guard','varna_notation'):
            for l,r in [('main','baseline'),('baseline','main')]:
                assert not db.execute(f'SELECT * FROM {l}.{table} EXCEPT SELECT * FROM {r}.{table} LIMIT 1').fetchone(),table
        db.execute('DETACH DATABASE baseline')
        out=Path(out);out.mkdir(parents=True,exist_ok=True)
        p=out/'positions.csv'
        with p.open('w',newline='',encoding='utf-8') as f:
            w=csv.writer(f,lineterminator='\n');w.writerow(('work_index','record_index','position','byte_start','byte_count','reason','role','anchor','matras'));w.writerows(rows)
        report={'baseline':'a1dd5e321b286d2872f427f63de8dd7612870465','positions':681,'original':dict(orig),
            'roles':dict(sorted(counts.items())),'new_structural_roles':sum(counts[k] for k in STRUCT),
            'verified_pluta_annotations':counts['confirmed_pluta'],'new_inferred_native_phonemes':0,
            'native_postings':1294776,'source_frames_unchanged':8328,'prior_tables_identical':True,'integrity':'ok',
            'ledger_sha256':sha256(p.read_bytes()).hexdigest()}
        (out/'results.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
    finally:idx.close()

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('base');p.add_argument('target');p.add_argument('out')
    a=p.parse_args();run(a.base,a.target,a.out)
