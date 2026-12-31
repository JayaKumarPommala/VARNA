import gzip,json,unittest,sqlite3,tempfile
from collections import Counter
from integration.attested_analysis import read_attested,db,member_key,OUT
from integration.knowledge_expansion import read_overlay
from integration.commentary_witness import db as witness_db
from integration.varna_locus import digest
from reference.adapters import roman
F=roman['iast'];R={v:k for k,v in F.items()}
def replay(n):
    output=bytes.fromhex(n['native'])
    if n['leaf']:
        assert len(output)>=3 and n['lemmas'];return output
    l,r=replay(n['left']),replay(n['right']);rules=n['rules']
    if not rules:
        assert l+r==output;return output
    a,b=F[l[-1]],F[r[0]]
    rule=rules[0]
    if rule=='6.1.101':
        fam={k:v for v,k1 in [('ā','aā'),('ī','iī'),('ū','uū'),('ṝ','ṛṝ')] for k in k1}
        assert fam[a]==fam[b];replacement=[fam[a]]
    elif rule=='6.1.87':
        assert a in ('a','ā');replacement={'i':['e'],'ī':['e'],'u':['o'],'ū':['o'],'ṛ':['a','r'],'ṝ':['a','r']}[b]
    elif rule=='6.1.88':
        assert a in ('a','ā');replacement=[{'e':'ai','ai':'ai','o':'au','au':'au'}[b]]
    elif rule=='6.1.77':replacement=[{'i':'y','ī':'y','u':'v','ū':'v','ṛ':'r','ṝ':'r','ḷ':'l'}[a],b]
    elif rule=='6.1.78':replacement={'e':['a','y'],'o':['a','v'],'ai':['ā','y'],'au':['ā','v']}[a]+[b]
    else:raise AssertionError('unsupported rule '+rule)
    assert l[:-1]+bytes(R[x] for x in replacement)+r[1:]==output
    return output
class AttestedTest(unittest.TestCase):
    def test_all_trees_and_queue(self):
        m,forms,e,overlay=read_overlay(OUT)
        for i,a,s in overlay:forms[i]['analyses'].extend(a);forms[i]['splits']=s
        a,rows=read_attested(OUT);seen=set();counts=Counter();covered=set()
        for i,aa,groups,limited in rows:
            self.assertNotIn(i,seen);seen.add(i);f=forms[i];self.assertGreater(f['clean'],0);self.assertLessEqual(len(groups),8)
            if aa or groups:covered.add(i)
            if limited:counts['incomplete_forms']+=1
            for x in aa:
                self.assertEqual(x['kind'],'dcs_attested_candidate');source,sentence,token=x['witness'];self.assertLess(source,len(a['sources']));self.assertTrue(sentence and token and x['attestations'])
            keys=set()
            for g in groups:
                k=tuple((x,tuple(y)) for x,y in g['members']);self.assertNotIn(k,keys);keys.add(k);self.assertGreaterEqual(len(k),3)
                for t in g['trees']:
                    self.assertEqual(member_key(t),k);self.assertEqual(replay(t).hex(),f['native']);counts['recursive_trees']+=1
            counts['recursive_member_groups']+=len(groups)
        self.assertEqual(counts['recursive_trees'],a['counts']['recursive_trees'])
        self.assertEqual(counts['recursive_member_groups'],a['counts']['recursive_member_groups'])
        self.assertEqual(counts['incomplete_forms'],a['counts']['incomplete_forms'])
        count=sum(f['clean'] for i,f in enumerate(forms) if f['analyses'] or f.get('splits') or i in covered)
        self.assertEqual(count,a['counts']['covered_occurrences'])
        q=a['files'][1];b=(OUT/q['name']).read_bytes();self.assertEqual(digest(b),q['sha256'])
        self.assertEqual(sum(r[2] for r in json.loads(gzip.decompress(b))),m['counts']['occurrences']-count)
    def test_mixed_witness_isolation(self):
        p=OUT/'witnesses';m=json.loads((p/'manifest.json').read_text());counts=Counter()
        for x in m['works']:
            s=x['shard'];b=(p/s['name']).read_bytes();self.assertEqual(digest(b),s['sha256']);d=json.loads(gzip.decompress(b))
            for r in d['records']:
                self.assertEqual(digest(r['iast'].encode()),r['sha256']);counts['records']+=1;counts['explicit_sections']+=r['tier']=='explicit_vivaranam'
            counts['written_occurrences']+=sum(n for t,ps in d['terms'] for i,n in ps)
        for k,n in counts.items():self.assertEqual(m['counts'][k],n)
        with tempfile.TemporaryDirectory() as d:
            path=d+'/research.sqlite';db(OUT,path);witness_db(p,path)
            with sqlite3.connect(path) as c:
                self.assertEqual(c.execute('select count(*) from occurrence').fetchone()[0],122058)
                self.assertEqual(c.execute('select count(*) from mixed_witness_record').fetchone()[0],counts['records'])
                self.assertEqual(c.execute("select count(*) from mixed_witness_record where tier='explicit_vivaranam'").fetchone()[0],counts['explicit_sections'])
                self.assertEqual(c.execute('select count(*) from recursive_compound').fetchone()[0],json.loads((OUT/'attested-manifest.json').read_text())['counts']['recursive_member_groups'])
