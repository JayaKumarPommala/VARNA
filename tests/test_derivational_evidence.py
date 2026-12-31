import gzip,json,os,sys,unittest
from collections import Counter,defaultdict
from pathlib import Path
from integration.knowledge_index import PANINI,verified_forms,parse_chunk
from integration.attested_analysis import OUT,member_key
from integration.derivational_evidence import read
from integration.varna_locus import digest
from reference.adapters import roman
from test_attested_analysis import replay
from integration.commentary_locator_index import OUT as COUT,REGISTER,term
class DerivationalEvidence(unittest.TestCase):
    def test_coverage_and_tree_replay(self):
        m,forms=verified_forms(OUT);parent=(OUT/'reverse-manifest.json').read_bytes();p=json.loads(parent)
        h=json.loads((OUT/'derivation-manifest.json').read_bytes());self.assertEqual(h['parent_sha256'],digest(parent));self.assertEqual(h['panini_commit'],PANINI)
        old={i:n for i,s,n,c in read(OUT,p['files'][1])};new={i:n for i,s,n,c in read(OUT,h['files'][1])}
        seen=set();total=0
        def witness(w):
            self.assertIn(str(w[0]),h['sources']);self.assertTrue(w[1] and w[2])
        def tree(t):
            if t['leaf']:witness(t['corpus_witness'])
            else:tree(t['left']);tree(t['right'])
        for i,aa,gs,_ in read(OUT,h['files'][0]):
            self.assertNotIn(i,seen);seen.add(i);self.assertTrue(aa or gs);f=forms[i];n=f['clean']
            self.assertGreater(n,0);self.assertEqual(old[i],len(f['occ']));self.assertEqual(old[i]-new.get(i,0),n);total+=n
            for a in aa:
                if a['kind']=='attested_surface_span':
                    witness(a['range_witness']);self.assertEqual(''.join(roman['iast'][x] for x in bytes.fromhex(f['native'])),a['written'])
                    lo,hi=map(int,a['range_witness'][2].split('-'));self.assertEqual(len(a['members']),hi-lo+1)
                else:
                    self.assertIn(a['kind'],('reverse_krt','reverse_taddhita'));self.assertTrue(a['rules'])
                    if 'stem_witness' in a:witness(a['stem_witness'])
            for g in gs:
                for t in g['trees']:
                    self.assertEqual(replay(t).hex(),f['native']);tree(t)
        self.assertEqual(total,h['counts']['new_clean_occurrences'])
        self.assertEqual(sum(old.values())-sum(new.values()),total)
        self.assertEqual(sum(new.values())+h['counts']['covered_occurrences'],m['counts']['occurrences'])
        audit=read(OUT,h['files'][3]);self.assertEqual(sum(x[2] for x in audit),5805)
        self.assertEqual(sum(x[2] for x in audit if x[1]=='accent_or_nasal_feature'),672)
        for i,aa in read(OUT,h['files'][2]):
            t,ft=parse_chunk(forms[i]['surface']);self.assertFalse(ft);self.assertIn(55,t)
            self.assertEqual(old[i]-new[i],0)
            for a in aa:
                witness(a['range_witness']);self.assertEqual(''.join("'" if x==55 else roman['iast'][x] for x in t),a['written'])
    @unittest.skipUnless(os.environ.get('VARNA_PANINI_PATH'),'pinned engine unavailable')
    def test_licensed_replay(self):
        sys.path.insert(0,os.environ['VARNA_PANINI_PATH'])
        import sanskrit_engine as p
        from sanskrit_engine import nominals,neuter,feminine
        _,forms=verified_forms(OUT);h=json.loads((OUT/'derivation-manifest.json').read_bytes())
        for i,aa,_,_ in read(OUT,h['files'][0]):
            for a in aa:
                if a['kind'] not in ('reverse_krt','reverse_taddhita'):continue
                q=a['request'];fn=p.KrtRequest if a['kind']=='reverse_krt' else p.TaddhitaRequest
                d=p.derive_prakriya(fn(q['base'],q['relation'],'Conditional candidate replay',q['affix']));self.assertTrue(d.completed);self.assertEqual(d.output,a['derived_stem'])
                out=d.output
                if a['inflection']:
                    g,c,n=a['inflection'];out={'Neut':neuter.inflect_neuter,'Fem':feminine.inflect_ap,'Masc':nominals.inflect}[g](out,c,n).output
                self.assertEqual(out,''.join(roman['iast'][x] for x in bytes.fromhex(forms[i]['native'])))
    @unittest.skipUnless(os.environ.get('VARNA_DCS_PATH'),'pinned DCS corpus unavailable')
    def test_range_source_witnesses(self):
        h=json.loads((OUT/'derivation-manifest.json').read_bytes());expect=defaultdict(lambda:defaultdict(list))
        for aa in [a for _,a,_,_ in read(OUT,h['files'][0])]+[a for _,a in read(OUT,h['files'][2])]:
            for a in aa:
                if 'range_witness' in a:
                    f,s,t=a['range_witness'];expect[f][s].append(a)
        for f,sents in expect.items():
            path,sha=h['sources'][str(f)];raw=(Path(os.environ['VARNA_DCS_PATH'])/path).read_bytes();self.assertEqual(digest(raw),sha)
            sent='';tokens={}
            def flush():
                if sent in sents:
                    for a in sents.pop(sent):
                        t=a['range_witness'][2];self.assertEqual(tokens[t][1],a['written']);lo,hi=map(int,t.split('-'))
                        self.assertEqual([[x[1],x[2],x[3],x[5],x[9]] for x in (tokens[str(i)] for i in range(lo,hi+1))],a['members'])
            for l in raw.decode().splitlines():
                if l.startswith('# sent_id = '):flush();sent=l[12:].strip();tokens={};continue
                if not l or l.startswith('#'):continue
                c=l.split('\t')
                if len(c)==10:tokens[c[0]]=c
            flush();self.assertFalse(sents)

class CommentaryLocators(unittest.TestCase):
    def test_unordered_indexes(self):
        m=json.loads((COUT/'manifest.json').read_bytes());self.assertEqual(m['register_sha256'],digest((REGISTER/'manifest.json').read_bytes()))
        loc=read(COUT,m['locators']);self.assertEqual(len(loc),1893);self.assertEqual(len({x['work'] for x in loc}),61)
        self.assertEqual(sum(x['words'] for x in loc),m['counts']['words'])
        count=0;hits=[]
        for f in m['shards']:
            for k,ps in read(COUT,f):
                self.assertEqual(len(k),64);self.assertTrue(k.startswith(f['prefix']));count+=1
                self.assertEqual(ps,sorted(ps));self.assertTrue(all(0<=i<len(loc) and n>0 for i,n in ps))
                if k==term('brahma'):hits=ps
        self.assertEqual(count,m['counts']['query_hashes']);self.assertTrue(hits)
        for v in loc:self.assertNotIn('text',v);self.assertTrue(v['url'].startswith(v['source']+'.'))
