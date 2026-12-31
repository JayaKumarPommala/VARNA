import gzip,json,unittest
from collections import Counter
from integration.attested_analysis import OUT,read_attested,member_key
from integration.knowledge_expansion import read_overlay
from integration.varna_locus import digest
from test_attested_analysis import replay
def verified(p,f):
    b=(p/f['name']).read_bytes();assert digest(b)==f['sha256'];return json.loads(gzip.decompress(b))
class FullCorpusEvidence(unittest.TestCase):
    def test_full_candidates_and_replay(self):
        m,forms,e,overlay=read_overlay(OUT)
        for i,aa,ss in overlay:forms[i]['analyses'].extend(aa);forms[i]['splits']=ss
        a,rows=read_attested(OUT)
        for i,aa,gs,_ in rows:forms[i]['analyses'].extend(aa);forms[i]['recursive']=gs
        raw=(OUT/'parallel-manifest.json').read_bytes();p=json.loads(raw)
        for i,aa in verified(OUT,p['files'][0]):forms[i]['analyses'].extend(aa)
        old={i for i,f in enumerate(forms) if f['analyses'] or f.get('splits') or f.get('recursive')}
        h=json.loads((OUT/'full-manifest.json').read_bytes());self.assertEqual(h['parent_sha256'],digest(raw));seen=set();new=set();c=Counter()
        sources=verified(OUT,h['files'][1]);self.assertEqual(len(sources),h['counts']['source_files']);self.assertTrue(set(map(tuple,h['sources']))<=set(map(tuple,sources)))
        def check_tree(t):
            if t['leaf']:
                f,s,n=t['corpus_witness'];self.assertLess(f,len(h['sources']));self.assertTrue(s and n)
            else:check_tree(t['left']);check_tree(t['right'])
        for shard in h['analysis_files']:
            for i,aa,gs,limited in verified(OUT,shard):
                self.assertNotIn(i,old|seen);seen.add(i);f=forms[i];self.assertGreater(f['clean'],0)
                if aa or gs:new.add(i)
                if aa:c['direct_occurrences']+=f['clean']
                if gs:c['compound_occurrences']+=f['clean'];c['compound_groups']+=len(gs)
                if limited:c['limited_forms']+=1
                self.assertLessEqual(len(gs),8)
                for x in aa:
                    j,s,t=x['full_witness'];self.assertLess(j,len(h['sources']));self.assertTrue(s and t and x['attestations'])
                for g in gs:
                    k=tuple((a,tuple(b)) for a,b in g['members']);self.assertGreaterEqual(len(k),2)
                    for t in g['trees']:
                        self.assertEqual(member_key(t),k);self.assertEqual(replay(t).hex(),f['native']);check_tree(t)
        for k,n in c.items():self.assertEqual(n,h['counts'][k])
        self.assertEqual(sum(forms[i]['clean'] for i in old|new),h['counts']['covered_occurrences'])
        self.assertEqual(sum(r[2] for r in verified(OUT,h['files'][0])),h['counts']['unresolved_occurrences'])
        self.assertEqual(h['counts']['covered_occurrences']+h['counts']['unresolved_occurrences'],m['counts']['occurrences'])
    def test_commentary_register_and_quarantine(self):
        p=OUT/'commentary-register';m=json.loads((p/'manifest.json').read_bytes());rs=verified(p,m['shard'])
        self.assertEqual(len({r['work'] for r in rs}),108);self.assertEqual(sum(bool(r['local']) for r in rs),47)
        self.assertEqual(sum(len(r['witnesses']) for r in rs),109)
        self.assertEqual(sum(len(w['anchors']) for r in rs for w in r['witnesses']),m['counts']['visible_passage_links'])
        p=OUT/'mukta-supplement';m=json.loads((p/'manifest.json').read_bytes());self.assertEqual(len(m['works']),13);self.assertEqual(m['quarantine'][0]['replacement_count'],1210)
        for w in m['works']:
            for r in verified(p,w['shard'])['records']:
                self.assertEqual(digest(r['iast'].encode()),r['sha256']);self.assertNotIn('\ufffd',r['iast']);self.assertEqual(r['tier'],'mixed_mula_commentary')
