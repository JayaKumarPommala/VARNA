"""Additional isolated Brahmayogin mixed editions; corrupt records quarantined."""
import argparse,csv,json,unicodedata
from collections import Counter,defaultdict
from pathlib import Path
from integration.commentary_witness import WORD, PIN, SRC, LIC
from integration.knowledge_index import ROOT,canonical_json
from integration.knowledge_expansion import pack_json
from integration.varna_locus import digest,load
OUT=ROOT/'reader/knowledge/mukta-supplement'
WORKS={'advayatArakopaniSat-M00102-IAST.txt':'advayataraka','amRtanAdopaniSat-M00104-IAST.txt':'amritanada','brahmavidyopaniSat-M00105-IAST.txt':'brahmavidya','darzanopaniSat-M00296-IAST.txt':'darshana','haMsopaniSat-M00107-IAST.txt':'hamsa','kSurikopaniSat-M00108-IAST.txt':'kshurika','maNDalabrAhmaNopaniSat-M00110-IAST.txt':'mandala-brahmana','mahAvAkyopaniSat-M00109-IAST.txt':'mahavakya','pAzupatabrahmopaniSat-M00112-IAST.txt':'pashupatabrahma','trizikhibrAhmaNopaniSat-M00297-IAST.txt':'trishikhi-brahmana','vArAhopaniSat-M00298-IAST.txt':'varaha','yogatattvopaniSat-M00302-IAST.txt':'yogatattva','yogazikhopaniSat-M00301-IAST.txt':'yoga-shikha','zANDilyopaniSat-M00113-IAST.txt':'shandilya'}
def build(source,out):
    out.mkdir(parents=True,exist_ok=True);catalogue={Path(x['path']).name:x for x in csv.DictReader((source/'catalog.csv').open())}
    reg=load(ROOT/'reader/commentaries.json')['works'];entries=[];counts=Counter();quarantine=[]
    for file,w in WORKS.items():
        md=catalogue[file];assert md['license']=='CC BY-NC 4.0' and md['commentator']=='brahmayogin' and w in reg
        raw=(source/file).read_bytes();s=raw.decode();common=dict(work=w,source=SRC+'texts/'+file,source_sha256=digest(raw),title=md['main_title'],catalogue=md['catalog_no'],credit='Muktabodha Indological Research Institute; staff under Mark S. G. Dyczkowski; pinned muktabodha-corpus',license=LIC,printed=reg[w])
        if '\ufffd' in s:
            quarantine.append(dict(common,replacement_count=s.count('\ufffd'),reason='Source contains Unicode replacement characters; no reconstructed or indexed Sanskrit.'))
            continue
        lines=s.splitlines(keepends=True);stop=next(i for i,line in enumerate(lines) if 'END OF FILE' in line);records=[];posts=defaultdict(Counter)
        i=0
        while i<stop:
            if not lines[i].strip():i+=1;continue
            j=i+1
            while j<stop and lines[j].strip():j+=1
            txt=''.join(lines[i:j]);r=len(records)
            # Do not infer commentary boundaries from repeated heading tokens.
            records.append(dict(line_start=i+1,line_end=j,iast=txt,sha256=digest(txt.encode()),tier='mixed_mula_commentary'))
            for h in WORD.finditer(unicodedata.normalize('NFC',txt)):posts[h.group().lower()][r]+=1
            i=j
        vals=dict(records=len(records),written_occurrences=sum(sum(z.values()) for z in posts.values()),explicit_sections=0)
        counts.update(vals)
        entries.append(dict(common,counts=vals,shard=pack_json(out/(w+'.json.gz'),dict(records=records,terms=[[t,sorted(v.items())] for t,v in sorted(posts.items())]))))
    man=dict(version=1,pin=PIN,scope='Mixed mūla/commentary, not commentary-only. Damaged source not promoted.',works=entries,quarantine=quarantine,counts=dict(counts,works=len(entries)),all_work_register_sha256=digest((ROOT/'reader/commentaries.json').read_bytes()))
    (out/'manifest.json').write_bytes(canonical_json(man));print(json.dumps(man['counts']))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('--out',type=Path,default=OUT);a=p.parse_args();build(a.source,a.out)
