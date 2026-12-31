import gzip, json, sqlite3, tempfile, unittest, unicodedata
from pathlib import Path
from collections import Counter, defaultdict
from integration.knowledge_expansion import read_overlay, db
from integration.commentary_index import db as commentary_db, WORD
from integration.varna_locus import ROOT,digest
OUT=ROOT/'reader/knowledge'
class ExpansionTest(unittest.TestCase):
    def test_overlay_and_frequency(self):
        m,forms,e,overlay=read_overlay(OUT)
        self.assertEqual(len({i for i,_,_ in overlay}),len(overlay))
        c=Counter()
        for i,aa,ss in overlay:
            self.assertTrue(forms[i]['clean'])
            self.assertTrue(aa or ss)
            for s in ss:
                left,right=bytes.fromhex(s['left']),bytes.fromhex(s['right'])
                self.assertTrue(left and right and all(x<=52 for x in left+right))
                self.assertTrue(s['left_lemmas'] and s['right_lemmas'])
                if not s['rules']:self.assertEqual((left+right).hex(),forms[i]['native'])
            forms[i]['analyses'].extend(aa);forms[i]['splits']=ss
        for f in forms:
            if f['analyses']:c['direct']+=f['clean']
            if f.get('splits'):c['split']+=f['clean']
            if f['analyses'] or f.get('splits'):c['union']+=f['clean']
        self.assertEqual((c['direct'],c['split'],c['union']),(39541,5707,44882))
        self.assertEqual(m['counts']['occurrences']-c['union'],77176)
        f=e['files'][1];raw=(OUT/f['name']).read_bytes();self.assertEqual(digest(raw),f['sha256'])
        rows=json.loads(gzip.decompress(raw));self.assertEqual(sum(r[1] for r in rows),103498)
        self.assertEqual(rows,sorted(rows,key=lambda r:(-r[1],r[0])))
    def test_commentaries(self):
        p=OUT/'commentary';m=json.loads((p/'manifest.json').read_text());self.assertEqual(m['expansion_manifest_sha256'],digest((OUT/'expansion-manifest.json').read_bytes()))
        totals=Counter()
        for w in m['works']:
            b=(p/w['file']).read_bytes();self.assertEqual(digest(b),w['sha256'])
            self.assertEqual(w['license'],'https://creativecommons.org/licenses/by-nc-sa/4.0/')
            self.assertTrue(w['source_sha256'] and w['credit'])
            d=json.loads(gzip.decompress(b));actual=defaultdict(Counter)
            for i,r in enumerate(d['records']):
                self.assertEqual(digest(r['iast'].encode()),r['sha256'])
                self.assertTrue(r['ref']);totals['records']+=1
                for hit in WORD.finditer(unicodedata.normalize('NFC',r['iast'])):actual[hit.group().lower()][i]+=1
            self.assertEqual(set(actual),{t[0] for t in d['terms']})
            for term,native,post,tags in d['terms']:
                self.assertEqual(dict(post),dict(actual[term]))
                totals['written_occurrences']+=sum(k for _,k in post)
                if native:
                    self.assertTrue(all(v<=52 for v in bytes.fromhex(native)))
                    totals['native_occurrences']+=sum(k for _,k in post)
                totals['concept_mentions']+=len(tags)*sum(k for _,k in post)
            totals['distinct_terms']+=len(actual)
        self.assertEqual(dict(totals),m['counts'])
    def test_rebuild_sqlite(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/'index.sqlite';db(OUT,path);commentary_db(OUT/'commentary',path)
            with sqlite3.connect(path) as c:
                self.assertEqual(c.execute('select count(*) from occurrence').fetchone()[0],122058)
                self.assertEqual(c.execute('select count(*) from split_candidate').fetchone()[0],2327)
                self.assertEqual(c.execute('select count(*) from commentary_record').fetchone()[0],1202)
                self.assertEqual(c.execute('select sum(count) from commentary_term').fetchone()[0],111143)
                self.assertEqual(c.execute('select sum(count) from commentary_concept_mention').fetchone()[0],8330)
