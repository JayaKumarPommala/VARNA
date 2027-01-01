"""RC2 corpus audit: classify opaque source positions without modifying their frames.
Structural/literal exact-source postings are a separate index, never phoneme IDs.
"""
import argparse
from collections import Counter, defaultdict
from hashlib import sha256
import json
from pathlib import Path
import re
import unicodedata as U
from reference.adapters import ingest
from reference.codec import Reader
from integration.bridge import SearchIndex

BASELINE_CORPUS='edc968729f4598d9f3f290032eb2c020cca023c4f78bc080086b7ad47edf1a94'
BASELINE=(8328,1313523,1294814,18709)
DIGITS='०१२३४५६७८९0123456789'
NUMBER=f'[{DIGITS}]+(?:[.,][{DIGITS}]+)*'
# Danda-delimited reference, including the final reference at EOF.
# Single digits elsewhere are NOT automatically classified as numbering.
DELIM=r'(?:[।॥]|\.\.)'
REF=re.compile(DELIM+r'\s*('+NUMBER+r')(?=\s*(?:'+DELIM+r'|$))')
BRIH=re.compile(r'॥\s*बृह(\.)\s*('+NUMBER+r')(?=\s*॥)')
PERIOD_PAIR=re.compile(r'\.\.')
PUNCT={'-','—',',','[',']','(',')','|'}
REASONS={
 'R01':('U-01','resolved_structural','Danda-delimited printed numeric reference'),
 'R02':('U-01','resolved_structural','Brihadaranyaka printed reference abbreviation and number'),
 'R03':('U-01','resolved_structural','Explicit punctuation glyph; no phonetic or boundary removal'),
 'R04':('U-01','resolved_structural','Explicit ASCII double-period divider'),
 'R05':('U-01','resolved_structural','Zero-width non-joiner after virama before a recognized consonant; shaping only'),
 'R06':('U-02','unresolved_phonetic','Number outside verified reference pattern; duration, chant or numbering uncertain'),
 'R07':('U-02','unresolved_phonetic','Vedic nasalization sign; school-specific realization not assigned'),
 'R08':('U-03','unresolved_phonetic','Om sign: exact orthographic identity, no unique recitation expansion asserted'),
 'R09':('U-03','unresolved_phonetic','RRA or unattached/disputed vowel sign; no correction of source'),
 'R10':('U-03','unresolved_phonetic','Full stop or colon outside verified divider/reference context; function uncertain'),
 'R11':('U-03','unresolved_phonetic','Other unsupported or ambiguous source'),
 'R12':('U-04','unresolved_phonetic','Extended slot 63 without permanent resolution'),
}
CONSONANTS=set('कखगघङचछजझञटठडढणतथदधनपफबभमयरलवशषसहळ')

def reference_offsets(text,work):
    offsets=[0]
    for ch in text: offsets.append(offsets[-1]+len(ch.encode()))
    out={}
    for m in PERIOD_PAIR.finditer(text):
        for i in range(*m.span()): out[offsets[i]]='R04'
    for m in REF.finditer(text):
        for i in range(*m.span(1)): out[offsets[i]]='R01'
    if work=='brihadaranyaka':
        for m in BRIH.finditer(text):
            for group in (1,2):
                for i in range(*m.span(group)): out[offsets[i]]='R02'
    for i,ch in enumerate(text):
        if ch=='\u200c' and i and i+1<len(text) and text[i-1]=='्' and text[i+1] in CONSONANTS:
            out[offsets[i]]='R05'
    return out

def blocked_positions(d):
    blocked={i for i,t in enumerate(d.tokens) if t==57}
    ambiguity=set()
    for f in d.features:
        for x in f.tlvs:
            if x.type==5:
                r=Reader(x.payload); r.byte(); span=r.var()
                ambiguity.update(range(f.index,f.index+span))
    return blocked|ambiguity,ambiguity

def classify(d,work):
    """Return one classification per blocked position; exact archived bytes, not normalized glyphs."""
    blocked,ambiguity=blocked_positions(d)
    refs=reference_offsets(d.source.decode('utf-8'),work)
    rows={}
    for pos,n,off,length in d.source_map:
        raw=d.source[off:off+length]
        s=raw.decode('utf-8')
        for i in range(pos,pos+n):
            if i not in blocked: continue
            if i in rows: raise AssertionError('overlapping source mappings')
            if d.tokens[i]==63: reason='R12'
            elif s in ('ॊ','ॆ'): reason='R09'
            elif i in ambiguity:
                reason='R07' if s in ('ꣳ','ँ') else 'R09' if 'ऱ' in s else 'R11'
            elif off in refs and len(s)==1: reason=refs[off]
            elif s and all(ch in DIGITS for ch in s): reason='R06'
            elif s in PUNCT: reason='R03'
            elif s in ('ꣳ','ँ'): reason='R07'
            elif s=='ॐ': reason='R08'
            elif s in ('ऱ','ऱ्','ृ','ॊ','ॆ'): reason='R09'
            elif s in ('.',':'): reason='R10'
            else: reason='R11'
            rows[i]=(off,length,raw,reason,int(i in ambiguity),d.tokens[i])
    if set(rows)!=blocked: raise AssertionError('unmapped barrier; no automatic classification')
    return rows

def dependent_vowel_guards(d,rows):
    """Suppress default inherent a before an unsupported explicit vowel sign.
    A source consonant + short e/o is not a consonant + a + an unknown independent sound.
    No replacement vowel or new native ID is asserted.
    """
    guards={}
    for i,(off,length,glyph,reason,amb,token) in rows.items():
        if glyph.decode() not in ('ॆ','ॊ'): continue
        if (i>=2 and d.tokens[i-1]==25 and d.tokens[i-2] in (set(range(25))|set(range(39,47))|{51,52})
                and d.source[:off].decode()[-1:] in CONSONANTS):
            guards[i-1]=(i,off,length)
    return guards

class AuditedSearchIndex(SearchIndex):
    """Add exact archived-glyph and role postings; original positional search stays strict."""
    def __init__(self,path=':memory:'):
        super().__init__(path)
        self.db.executescript("""
          CREATE TABLE IF NOT EXISTS varna_marker(
            source_id INTEGER NOT NULL REFERENCES varna_source(id),
            pos INTEGER NOT NULL, byte_start INTEGER NOT NULL, byte_count INTEGER NOT NULL,
            glyph BLOB NOT NULL, reason TEXT NOT NULL, ambiguous INTEGER NOT NULL,
            token INTEGER NOT NULL, PRIMARY KEY(source_id,pos));
          CREATE INDEX IF NOT EXISTS varna_marker_glyph ON varna_marker(glyph,source_id,pos);
          CREATE INDEX IF NOT EXISTS varna_marker_reason ON varna_marker(reason,source_id,pos);
          CREATE TABLE IF NOT EXISTS varna_projection_guard(
            source_id INTEGER NOT NULL REFERENCES varna_source(id),
            pos INTEGER NOT NULL, marker_pos INTEGER NOT NULL,
            byte_start INTEGER NOT NULL, byte_count INTEGER NOT NULL,
            PRIMARY KEY(source_id,pos),
            FOREIGN KEY(source_id,marker_pos) REFERENCES varna_marker(source_id,pos));
        """)
    def add_audited(self,locator,raw,work):
        sid=self.add(locator,raw)
        f=self.frame(sid); d=f.document(unique=False)
        rows=classify(d,work)
        with self.db:
            self.db.executemany('INSERT OR IGNORE INTO varna_marker VALUES(?,?,?,?,?,?,?,?)',
                ((sid,i,*entry) for i,entry in sorted(rows.items())))
            guards=dependent_vowel_guards(d,rows)
            self.db.executemany('INSERT OR IGNORE INTO varna_projection_guard VALUES(?,?,?,?,?)',
                ((sid,i,*entry) for i,entry in sorted(guards.items())))
            self.db.executemany('DELETE FROM varna_token WHERE source_id=? AND pos=?',((sid,i) for i in guards))
        stored=self.db.execute('SELECT pos,byte_start,byte_count,glyph,reason,ambiguous,token FROM varna_marker WHERE source_id=? ORDER BY pos',(sid,)).fetchall()
        assert stored==[(i,*entry) for i,entry in sorted(rows.items())]
        return sid,rows
    def find_marker(self,glyph,reason=None):
        if isinstance(glyph,str): glyph=glyph.encode()
        if not glyph: raise ValueError('empty marker query')
        sql='SELECT source_id,pos,byte_start,byte_count,reason FROM varna_marker WHERE glyph=?'
        args=[glyph]
        if reason is not None: sql+=' AND reason=?';args.append(reason)
        return self.db.execute(sql+' ORDER BY source_id,pos',args)
    def find_resolved_structure(self):
        return self.db.execute("SELECT source_id,pos,byte_start,byte_count,glyph,reason FROM varna_marker WHERE reason IN ('R01','R02','R03','R04','R05') ORDER BY source_id,pos")

def run(corpus,dbpath,outdir):
    raw=Path(corpus).read_bytes(); h=sha256(raw).hexdigest()
    if h!=BASELINE_CORPUS: raise ValueError('corpus differs from the pinned 44ca05c input')
    data=json.loads(raw); out=Path(outdir);out.mkdir(parents=True,exist_ok=True)
    dbpath=Path(dbpath)
    if dbpath.exists(): raise FileExistsError('refusing to overwrite existing search database')
    idx=AuditedSearchIndex(dbpath)
    counts=Counter(); reasons=Counter(); forms=Counter(); blocks=Counter(); works=[]; manifest=[]; guard_manifest=[]; recovery=sha256()
    try:
        for wi,w in enumerate(data):
            wc=Counter()
            for ri,r in enumerate(w['records']):
                source=r['sanskrit'].encode(); b=ingest(source,'devanagari',profile=128,_revision='adapter-rc1')
                sid,rows=idx.add_audited(f'{wi}:{ri}',b.wire,w['slug'])
                frame=idx.frame(sid); assert frame.raw==b.wire and frame.recover()==source
                recovery.update(len(source).to_bytes(8,'little')); recovery.update(source)
                d=frame.document(unique=False)
                n=len(d.tokens); indexed=idx.db.execute('SELECT count(*) FROM varna_token WHERE source_id=?',(sid,)).fetchone()[0]
                guards=dependent_vowel_guards(d,rows)
                assert indexed+len(rows)+len(guards)==n
                counts.update(records=1,tokens=n,indexed=indexed+len(guards),effective_indexed=indexed,blocked=len(rows),projection_guards=len(guards))
                guard_manifest.extend((wi,ri,p,*entry) for p,entry in sorted(guards.items()))
                if not rows: counts['phonetic_full_records']+=1
                wr=Counter()
                for pos,(off,length,glyph,reason,amb,token) in sorted(rows.items()):
                    assert d.source[off:off+length]==glyph
                    reasons[reason]+=1; forms[glyph]+=1; wr[reason]+=1; wc[reason]+=1
                    blocks[REASONS[reason][0]]+=1
                    manifest.append((wi,ri,pos,off,length,glyph.hex(),reason,amb,token))
                if all(REASONS[reason][1]=='resolved_structural' for reason in wr): counts['records_without_unresolved_phonetic_barriers']+=1
            works.append({'work_index':wi,'slug':w['slug'],'source':w['source'],'records':len(w['records']),'reasons':dict(sorted(wc.items()))})
            if wi%10==0: print('audited works',wi+1,flush=True)
        assert tuple(counts[k] for k in ('records','tokens','indexed','blocked'))==BASELINE
        assert len(data)==108 and len(forms)==39 and sum(reasons.values())==18709
        assert idx.db.execute('SELECT count(*) FROM varna_marker').fetchone()[0]==18709
        assert idx.db.execute('SELECT count(*) FROM varna_marker m JOIN varna_token t ON m.source_id=t.source_id AND m.pos=t.pos').fetchone()[0]==0
        assert sum(len(list(idx.find_marker(g))) for g in forms)==18709
        resolved=sum(n for k,n in reasons.items() if REASONS[k][1]=='resolved_structural')
        assert sum(1 for _ in idx.find_resolved_structure())==resolved
        assert idx.db.execute('PRAGMA integrity_check').fetchone()[0]=='ok'
        assert not idx.db.execute('PRAGMA foreign_key_check').fetchall()
        # Verify all original posting positions and every barrier remain distinct and partition each frame.
        assert idx.db.execute('SELECT count(*) FROM varna_token').fetchone()[0]==counts['effective_indexed']
        assert idx.db.execute('SELECT count(*) FROM varna_projection_guard').fetchone()[0]==counts['projection_guards']==38
        assert idx.db.execute('SELECT count(*) FROM varna_projection_guard g JOIN varna_token t ON g.source_id=t.source_id AND g.pos=t.pos').fetchone()[0]==0
        report={'baseline_commit':'44ca05c8b91fc1811545213e51e7a65b9fbf11f1','corpus_sha256':h,
            'length_prefixed_recovered_sources_sha256':recovery.hexdigest(),'works':len(data),**counts,
            'structural_resolved':resolved,'phonetic_unresolved':18709-resolved,
            'combined_known_roles':counts['effective_indexed']+resolved,
            'exact_marker_postings':18709,'distinct_raw_spans':len(forms),'buckets':{k:blocks[k] for k in ('U-01','U-02','U-03','U-04')},
            'reasons':{k:{'bucket':REASONS[k][0],'state':REASONS[k][1],'description':REASONS[k][2],'count':reasons[k]} for k in REASONS},
            'forms':[{'hex':g.hex(),'glyph':g.decode(),'unicode':[f'U+{ord(c):04X}' for c in g.decode()],'names':[U.name(c,'UNKNOWN') for c in g.decode()],'count':n} for g,n in sorted(forms.items())],
            'work_breakdown':works,'index_integrity':'ok','source_recovery':8328,'phoneme_postings_overlap_markers':0}
        # Compact, deterministic, no source passages redistributed; all offsets recoverable from pinned corpus.
        head='work_index,record_index,position,byte_start,byte_count,glyph_hex,reason,ambiguity_tlv,slot\n'
        for part in range(4):
            chunk=manifest[part*5000:(part+1)*5000]
            p=out/f'positions-{part+1:02d}.csv'
            p.write_text(head+''.join(','.join(map(str,r))+'\n' for r in chunk))
        (out/'projection-guards.csv').write_text('work_index,record_index,suppressed_position,marker_position,byte_start,byte_count\n'+''.join(','.join(map(str,r))+'\n' for r in guard_manifest))
        report['projection_guard_sha256']=sha256((out/'projection-guards.csv').read_bytes()).hexdigest()
        report['ledger_sha256']={p.name:sha256(p.read_bytes()).hexdigest() for p in sorted(out.glob('positions-*.csv'))}
        (out/'results.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
        print(json.dumps({k:v for k,v in report.items() if k not in ('forms','work_breakdown')},indent=2))
    finally: idx.close()

def main():
    p=argparse.ArgumentParser();p.add_argument('corpus');p.add_argument('database');p.add_argument('output_directory')
    a=p.parse_args();run(a.corpus,a.database,a.output_directory)
if __name__=='__main__':main()
