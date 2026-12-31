import gzip,json,os,sys,unittest
from collections import Counter
from pathlib import Path
from integration.attested_analysis import OUT
from integration.knowledge_index import PANINI,verified_forms
from integration.varna_locus import digest
from reference.adapters import roman

def load(f):
    raw=(OUT/f['name']).read_bytes();assert digest(raw)==f['sha256'];return json.loads(gzip.decompress(raw))

class ReverseDerivation(unittest.TestCase):
    def test_coverage_and_loci(self):
        m,forms=verified_forms(OUT);raw=(OUT/'full-manifest.json').read_bytes();p=json.loads(raw)
        r=json.loads((OUT/'reverse-manifest.json').read_bytes())
        self.assertEqual(r['parent_sha256'],digest(raw));self.assertEqual(r['panini_commit'],PANINI)
        old={i:n for i,s,n,c in load(p['files'][0])};new={i:n for i,s,n,c in load(r['files'][1])}
        c=Counter();seen=set();sources=load(p['files'][1])
        def witness(w):
            i,s,t=w;self.assertEqual(r['sources'][str(i)],sources[i]);self.assertTrue(s and t)
        for i,aa,ss,limited in load(r['files'][0]):
            self.assertNotIn(i,seen);seen.add(i);f=forms[i];n=f['clean']
            self.assertGreater(n,0);self.assertEqual(old[i],len(f['occ']))
            self.assertTrue(aa or ss);self.assertLessEqual(len(ss),r['limits']['sandhi_candidates_per_form'])
            self.assertEqual(old[i]-new.get(i,0),n)
            for a in aa:
                self.assertTrue(a['rules'])
                if a['kind']=='reverse_nominal':witness(a['qualification']['witness'])
                else:self.assertEqual(a['kind'],'reverse_finite')
            for s in ss:
                self.assertIn(len(s['members']),(2,3));self.assertEqual(len(s['witnesses']),len(s['members']))
                self.assertEqual(len(s['junction_rules']),len(s['members'])-1)
                for w in s['witnesses']:witness(w)
                for k,word in zip(s['member_native'],s['members']):
                    self.assertEqual(''.join(roman['iast'][t] for t in bytes.fromhex(k)),word)
            c['new_occurrences']+=n
        self.assertEqual(c['new_occurrences'],r['counts']['new_occurrences'])
        self.assertEqual(sum(old.values())-sum(new.values()),c['new_occurrences'])
        self.assertEqual(sum(new.values()),r['counts']['unresolved_occurrences'])
        self.assertEqual(r['counts']['covered_occurrences']+sum(new.values()),m['counts']['occurrences'])
        self.assertEqual(len(seen),r['counts']['new_forms'])

    @unittest.skipUnless(os.environ.get('VARNA_DCS_PATH'),'pinned DCS corpus not installed')
    def test_exact_source_witnesses(self):
        from collections import defaultdict
        r=json.loads((OUT/'reverse-manifest.json').read_bytes());expect=defaultdict(lambda:defaultdict(set))
        for _,aa,ss,_ in load(r['files'][0]):
            for a in aa:
                if 'qualification' in a:
                    q=a['qualification'];f,s,t=q['witness'];expect[f][s,t].add(q['word'])
            for x in ss:
                for (f,s,t),word in zip(x['witnesses'],x['members']):expect[f][s,t].add(word)
        for f,locs in expect.items():
            name,h=r['sources'][str(f)];raw=(Path(os.environ['VARNA_DCS_PATH'])/name).read_bytes()
            self.assertEqual(digest(raw),h);sent=''
            for line in raw.decode().splitlines():
                if line.startswith('# sent_id = '):sent=line[12:].strip()
                if not line or line.startswith('#'):continue
                fields=line.split('\t');key=sent,fields[0]
                if key in locs:self.assertEqual(locs.pop(key),{fields[1]})
            self.assertFalse(locs)

    @unittest.skipUnless(os.environ.get('VARNA_PANINI_PATH'),'pinned engine not installed')
    def test_forward_replay(self):
        sys.path.insert(0,os.environ['VARNA_PANINI_PATH'])
        import sanskrit_engine as p
        from sanskrit_engine import nominals,neuter,feminine
        from sanskrit_engine.phonology import parse,VOWELS
        from sanskrit_engine.stop_sandhi import join_stops,PLACE
        from sanskrit_engine.sandhi import join_tokens
        r=json.loads((OUT/'reverse-manifest.json').read_bytes());_,forms=verified_forms(OUT)
        funcs=dict(Masc=nominals.inflect,Neut=neuter.inflect_neuter,Fem=feminine.inflect_ap)
        for i,aa,ss,_ in load(r['files'][0]):
            target=''.join(roman['iast'][x] for x in bytes.fromhex(forms[i]['native']))
            for a in aa:
                if a['kind']=='reverse_nominal':
                    g,c,n=a['features'];q=a['qualification']
                    self.assertEqual(funcs[g](a['lemma'],q['case'],q['number']).output,q['word'])
                    d=funcs[g](a['lemma'],c,n);self.assertEqual(d.output,target)
                else:
                    la,pe,nu,voice,prayoga=a['features']
                    from sanskrit_engine import gana_045 as g
                    d=p.derive_prakriya(p.LexicalTinanta(p.RootRef(a['root']),la,pe,nu,g.P if voice=='p' else g.A,prayoga))
                    self.assertTrue(d.completed);self.assertEqual(d.output,target)
            for s in ss:
                combined=s['members'][0]
                for right,rules in zip(s['members'][1:],s['junction_rules']):
                    l,rr=parse(combined),parse(right)
                    if l[-1] in VOWELS and rr[0] in VOWELS:
                        d=join_tokens(l,rr,boundary='external');combined=d.output;self.assertEqual([x.rule for x in d.steps],rules)
                    elif l[-1] in PLACE:
                        d=join_stops(combined,right,pada_boundary=True,samhita=True);combined=d.output;self.assertEqual([x.rule for x in d.trace],rules)
                    else:
                        self.assertIn(l[-1],VOWELS);self.assertNotIn(rr[0],VOWELS);self.assertFalse(rules);combined+=right
                self.assertEqual(combined,target)
                rev={v:k for k,v in roman['iast'].items()};self.assertEqual(bytes(rev[t] for t in parse(combined)).hex(),forms[i]['native'])
