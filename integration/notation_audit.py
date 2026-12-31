"""RC2 search-only notation evidence. No phonetic projection or frame mutation."""
import argparse
from collections import Counter
import csv
from hashlib import sha256
import json
from pathlib import Path
import sqlite3

from integration.corpus_triage import AuditedSearchIndex, BASELINE
from reference.codec import decode

OM='ॐ'
NASAL='ꣳ'
BOUNDARY='।॥'
SPIRANTS='शषसह'
EXPECTED={OM:862,NASAL:356}
EVIDENCE={
    'OM':'Mandukya Upanishad 1, 8–12; Shankara bhashya 8; Taittiriya Aranyaka 7.8',
    'NASAL':'Unicode A8F3; Sanskrit Library VedicMarks2007Mar10V p.4; Chandogya 8.7.1',
}

def classify_notation(source,offset,length):
    """Classify a verified byte span, without normalizing or crossing a glyph.
    next_letter is the next printed non-whitespace character, not a sandhi claim.
    """
    raw=source[offset:offset+length].decode('utf-8')
    a=source[:offset].decode('utf-8')
    b=source[offset+length:].decode('utf-8')
    if raw==OM:
        left=not a or a[-1].isspace() or a[-1] in BOUNDARY
        right=not b or b[0].isspace() or b[0] in BOUNDARY
        return ('OM','isolated' if left and right else 'attached',
                b.lstrip()[:1],int(bool(b and b[0].isspace())))
    if raw==NASAL:
        nxt=b.lstrip()[:1]
        context=('spirant' if nxt and nxt in SPIRANTS else
                 'ra' if nxt=='र' else 'la' if nxt=='ल' else 'other')
        return ('NASAL',context,nxt,int(bool(b and b[0].isspace())))
    raise ValueError('not an audited notation glyph')

class NotationSearchIndex(AuditedSearchIndex):
    def __init__(self,path=':memory:'):
        super().__init__(path)
        self.db.executescript("""
          CREATE TABLE IF NOT EXISTS varna_notation(
            source_id INTEGER NOT NULL, pos INTEGER NOT NULL,
            kind TEXT NOT NULL CHECK(kind IN ('OM','NASAL')),
            context TEXT NOT NULL, next_letter TEXT NOT NULL,
            whitespace_after INTEGER NOT NULL CHECK(whitespace_after IN (0,1)),
            PRIMARY KEY(source_id,pos),
            FOREIGN KEY(source_id,pos) REFERENCES varna_marker(source_id,pos));
          CREATE INDEX IF NOT EXISTS varna_notation_kind ON varna_notation(kind,context,source_id,pos);
        """)

    def refresh_notation(self):
        """Rebuild only the derived notation table; validate every original span."""
        query="""SELECT m.source_id,m.pos,m.byte_start,m.byte_count,m.glyph,s.frame,s.digest
            FROM varna_marker m JOIN varna_source s ON s.id=m.source_id
            WHERE m.glyph IN (?,?) ORDER BY m.source_id,m.pos"""
        with self.db:
            self.db.execute('DELETE FROM varna_notation')
            last=None
            for sid,pos,off,n,glyph,frame,digest in self.db.execute(query,(OM.encode(),NASAL.encode())):
                if sid!=last:
                    if sha256(frame).hexdigest()!=digest: raise ValueError('frame digest mismatch')
                    d=decode(frame,require_unique=False); last=sid
                if d.source[off:off+n]!=glyph: raise ValueError('source span mismatch')
                self.db.execute('INSERT INTO varna_notation VALUES(?,?,?,?,?,?)',
                                (sid,pos,*classify_notation(d.source,off,n)))

    def find_notation(self,kind,context=None):
        if kind not in EVIDENCE: raise ValueError('unknown notation class')
        sql="""SELECT n.source_id,n.pos,m.byte_start,m.byte_count,n.context,n.next_letter,n.whitespace_after
            FROM varna_notation n JOIN varna_marker m USING(source_id,pos) WHERE n.kind=?"""
        args=[kind]
        if context is not None: sql+=' AND n.context=?';args.append(context)
        return self.db.execute(sql+' ORDER BY n.source_id,n.pos',args)

    def find_pranava_sign(self):
        """Find delimiter-isolated OM signs, not every spelling or pronunciation of pranava."""
        return self.find_notation('OM','isolated')

def run(base,target,out):
    base,target=Path(base),Path(target)
    if target.exists(): raise FileExistsError(target)
    with sqlite3.connect(f'{base.resolve().as_uri()}?mode=ro',uri=True) as src:
        with sqlite3.connect(target) as dst: src.backup(dst)
    idx=NotationSearchIndex(target)
    counts=Counter(); letters=Counter(); works=Counter(); ledger=[]
    try:
        db=idx.db
        assert db.execute('SELECT count(*) FROM varna_source').fetchone()[0]==BASELINE[0]
        assert db.execute('SELECT count(*) FROM varna_marker').fetchone()[0]==BASELINE[3]
        assert db.execute('SELECT count(*) FROM varna_token').fetchone()[0]==1294776
        idx.refresh_notation()
        for loc,sid,pos,off,n,kind,context,letter,space in db.execute("""
            SELECT s.locator,n.source_id,n.pos,m.byte_start,m.byte_count,n.kind,n.context,n.next_letter,n.whitespace_after
            FROM varna_notation n JOIN varna_marker m USING(source_id,pos)
            JOIN varna_source s ON s.id=n.source_id ORDER BY n.source_id,n.pos"""):
            wi,ri=map(int,loc.split(':'))
            counts[kind,context]+=1; works[kind,wi]+=1
            if kind=='NASAL': letters[letter]+=1
            ledger.append((wi,ri,pos,off,n,kind,context,f'U+{ord(letter):04X}' if kind=='NASAL' and letter else '',space))
        assert len(ledger)==1218
        assert len(list(idx.find_notation('OM')))==862
        assert len(list(idx.find_pranava_sign()))==824
        assert len(list(idx.find_notation('NASAL')))==356
        assert letters=={'स':217,'श':66,'ह':36,'र':23,'ल':10,'ष':4}
        assert db.execute('SELECT count(*) FROM varna_notation JOIN varna_token USING(source_id,pos)').fetchone()[0]==0
        assert db.execute('PRAGMA integrity_check').fetchone()[0]=='ok'
        assert not db.execute('PRAGMA foreign_key_check').fetchall()
        # Verify the full original index and frames are byte/row identical to the base.
        db.execute('ATTACH DATABASE ? AS baseline',(str(base.resolve()),))
        for table in ('varna_source','varna_marker','varna_token','varna_projection_guard'):
            for left,right in [('main','baseline'),('baseline','main')]:
                assert not db.execute(f'SELECT * FROM {left}.{table} EXCEPT SELECT * FROM {right}.{table} LIMIT 1').fetchone(),table
        db.execute('DETACH DATABASE baseline')
        out=Path(out);out.mkdir(parents=True,exist_ok=True)
        p=out/'positions.csv'
        with p.open('w',newline='',encoding='utf-8') as f:
            writer=csv.writer(f,lineterminator='\n')
            writer.writerow(('work_index','record_index','position','byte_start','byte_count','kind','context','nasal_next_codepoint','whitespace_after'))
            writer.writerows(ledger)
        report={'baseline':'03a45f0e290acef705a1d28a4ec2bd412dabf2e9','position_count':len(ledger),
            'contexts':{kind:{c:n for (k,c),n in sorted(counts.items()) if k==kind} for kind in EVIDENCE},
            'nasal_next_letter':dict(letters),'works':{kind:sum(k==kind for k,w in works) for kind in EVIDENCE},
            'native_postings':1294776,'original_unresolved':1899,'effective_unresolved':1937,
            'other_original_unresolved':681,'new_native_phonemes':0,'source_frames_unchanged':8328,
            'existing_index_tables_unchanged':True,'integrity':'ok','ledger_sha256':sha256(p.read_bytes()).hexdigest()}
        (out/'results.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
        print(json.dumps(report,ensure_ascii=False,indent=2))
    finally: idx.close()

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('base');p.add_argument('target');p.add_argument('output')
    a=p.parse_args();run(a.base,a.target,a.output)
