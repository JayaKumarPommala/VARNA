"""Licensed mixed root/commentary editions, isolated from commentary-only postings."""
import argparse,csv,gzip,json,re,sqlite3,sys,unicodedata
from collections import Counter,defaultdict
from pathlib import Path
from integration.knowledge_index import ROOT,canonical_json
from integration.knowledge_expansion import pack_json
from integration.varna_locus import digest,load
from integration.commentary_index import WORD
OUT=ROOT/'reader/knowledge/witnesses'
PIN='44608ff3167d3b6f4186015e33bbf7694ebb6645'
SRC='https://github.com/tokushige-koyasan/muktabodha-corpus/blob/'+PIN+'/'
LIC='https://creativecommons.org/licenses/by-nc/4.0/'
# Manually inspected explicit vivaraṇam marker through the next heading (1-based inclusive).
YOGA={
'amRtabindUpaniSat-M00103-IAST.txt':('amritabindu',13,20),
'dhyAnabindUpaniSat-M00106-IAST.txt':('dhyanabindu',16,46),
'nAdabindUpaniSat-M00111-IAST.txt':('nadabindu',19,43),
'tejobindUpaniSat-M00114-IAST.txt':('tejobindu',15,22),
'yogacUDAmaNyupaniSat-M00299-IAST.txt':('yoga-chudamani',15,29),
'yogakuNDalyupaniSat-M00300-IAST.txt':('yoga-kundalini',15,26)}
SAM='saMnyAsa_upaniSads-M00334-IAST.txt'
HEADINGS={
'avadhūtopaniṣat':'avadhuta','āruṇyupaniṣat':'aruneya','kaṭharudropaniṣat':'katharudra','kuṇḍikopaniṣat':'kundika','jābālopaniṣat':'jabala','turīyātītāvadhūtopaniṣat':'turiyatita-avadhuta','nāradaparivrājakopaniṣat':'narada-parivrajaka','nirvāṇopaniṣat':'nirvana','parabrahmopaniṣat':'parabrahma','paramahaṃsaparivrājakopaniṣat':'paramahamsa-parivrajaka','paramahaṃsopaniṣat':'paramahamsa','brahmopaniṣat':'brahma','bhikṣukopaniṣat':'bhikshuka','maitreyopaniṣat':'maitreyi','yājñavalkyopaniṣat':'yajnavalkya','śāṭyāyanīyopaniṣat':'shatyayaniya','saṃnyāsopaniṣat':'sannyasa'}
def build(source,out):
    out.mkdir(parents=True,exist_ok=True)
    catalogue={Path(x['path']).name:x for x in csv.DictReader((source/'catalog.csv').open())}
    root_catalog=load(ROOT/'reader/commentaries.json')['works']
    entries=[];counts=Counter()
    for filename in [*YOGA,SAM]:
        metadata=catalogue[filename]
        assert metadata['license']=='CC BY-NC 4.0' and 'brahmayogin' in metadata['commentator']
        raw=(source/filename).read_bytes();lines=raw.decode().splitlines(keepends=True)
        stop=next(i for i,s in enumerate(lines) if 'END OF FILE' in s)
        if filename==SAM:
            starts=[(i,HEADINGS[s.strip()]) for i,s in enumerate(lines[:stop]) if s.strip() in HEADINGS]
            assert len(starts)==len(HEADINGS) and len({w for _,w in starts})==len(starts)
            divisions=[(w,i,(starts[j+1][0] if j+1<len(starts) else stop),None) for j,(i,w) in enumerate(starts)]
        else:
            w,a,b=YOGA[filename];assert lines[a-1].strip()=='vivaraṇam'
            divisions=[(w,0,stop,(a-1,b))]
        for w,start,end,explicit in divisions:
            assert w in root_catalog
            records=[];posts=defaultdict(Counter)
            # Split on original blank-line boundaries rather than inventing verse anchors.
            i=start
            while i<end:
                if not lines[i].strip():i+=1;continue
                j=i+1
                while j<end and lines[j].strip():j+=1
                txt=''.join(lines[i:j]);r=len(records)
                tier='explicit_vivaranam' if explicit and explicit[0]<=i and j<=explicit[1] else 'mixed_mula_commentary'
                records.append({'line_start':i+1,'line_end':j,'iast':txt,'sha256':digest(txt.encode()),'tier':tier})
                for h in WORD.finditer(unicodedata.normalize('NFC',txt)):
                    posts[h.group().lower()][r]+=1
                i=j
            data={'records':records,'terms':[[t,sorted(p.items())] for t,p in sorted(posts.items())]}
            values={'records':len(records),'written_occurrences':sum(sum(p.values()) for p in posts.values()),'explicit_sections':sum(r['tier']=='explicit_vivaranam' for r in records)}
            counts.update(values)
            entries.append(dict(work=w,source=SRC+'texts/'+filename,source_sha256=digest(raw),title=metadata['main_title'],catalogue=metadata['catalog_no'],credit='Muktabodha Indological Research Institute; staff under Mark S. G. Dyczkowski; transcription via pinned muktabodha-corpus',license=LIC,printed=root_catalog[w],line_start=start+1,line_end=end,counts=values,shard=pack_json(out/(w+'.json.gz'),data)))
    man={'version':1,'pin':PIN,'catalogue_sha256':digest((source/'catalog.csv').read_bytes()),'scope':'Mixed edition text, not a commentary-only concordance. Only six explicitly inspected vivaraṇam opening regions marked separately. Source lines, not inferred verse numbers.','counts':dict(counts,works=len(entries)),'works':entries,'all_work_register_sha256':digest((ROOT/'reader/commentaries.json').read_bytes())}
    (out/'manifest.json').write_bytes(canonical_json(man));print(json.dumps(man['counts'],indent=2))
def db(out,path):
    m=load(out/'manifest.json')
    with sqlite3.connect(path) as c:
        c.executescript('CREATE TABLE mixed_witness_source(work TEXT PRIMARY KEY,metadata TEXT); CREATE TABLE mixed_witness_record(work TEXT,record INTEGER,line_start INTEGER,line_end INTEGER,iast TEXT,tier TEXT,sha256 TEXT,PRIMARY KEY(work,record)); CREATE TABLE mixed_witness_term(work TEXT,term TEXT,record INTEGER,count INTEGER,PRIMARY KEY(work,term,record));')
        for w in m['works']:
            s=w['shard'];b=(out/s['name']).read_bytes();assert digest(b)==s['sha256'];d=json.loads(gzip.decompress(b))
            c.execute('INSERT INTO mixed_witness_source VALUES (?,?)',(w['work'],json.dumps(w,ensure_ascii=False)))
            c.executemany('INSERT INTO mixed_witness_record VALUES (?,?,?,?,?,?,?)',[(w['work'],i,r['line_start'],r['line_end'],r['iast'],r['tier'],r['sha256']) for i,r in enumerate(d['records'])])
            c.executemany('INSERT INTO mixed_witness_term VALUES (?,?,?,?)',[(w['work'],t,i,n) for t,ps in d['terms'] for i,n in ps])
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--source',type=Path);p.add_argument('--out',type=Path,default=OUT);p.add_argument('--sqlite');a=p.parse_args()
    if a.source:build(a.source,a.out)
    if a.sqlite:db(a.out,a.sqlite)
