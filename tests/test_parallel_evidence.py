import gzip,json,unittest
from collections import Counter,defaultdict
from integration.attested_analysis import OUT,read_attested
from integration.knowledge_expansion import read_overlay
from integration.varna_locus import digest
from integration.edition_witness import WORD
class ParallelEvidence(unittest.TestCase):
    def test_parallel_coverage(self):
        m,forms,e,overlay=read_overlay(OUT)
        for i,aa,ss in overlay:forms[i]['analyses'].extend(aa);forms[i]['splits']=ss
        a,rows=read_attested(OUT)
        for i,aa,g,_ in rows:forms[i]['analyses'].extend(aa);forms[i]['recursive']=g
        old={i for i,f in enumerate(forms) if f['analyses'] or f.get('splits') or f.get('recursive')}
        p=json.loads((OUT/'parallel-manifest.json').read_bytes())
        self.assertEqual(p['parent_sha256'],digest((OUT/'attested-manifest.json').read_bytes()))
        def get(i):
            f=p['files'][i];b=(OUT/f['name']).read_bytes();self.assertEqual(digest(b),f['sha256']);return json.loads(gzip.decompress(b))
        new=set()
        for i,aa in get(0):
            self.assertNotIn(i,old|new);new.add(i);self.assertGreater(forms[i]['clean'],0)
            for x in aa:
                self.assertEqual(x['kind'],'dcs_parallel_candidate')
                f,s,t=x['parallel_witness'];self.assertLess(f,len(p['sources']));self.assertTrue(s and t and x['attestations'])
        self.assertEqual(sum(forms[i]['clean'] for i in new),p['counts']['new_occurrences'])
        self.assertEqual(sum(forms[i]['clean'] for i in old|new),p['counts']['covered_occurrences'])
        self.assertEqual(sum(r[2] for r in get(1)),p['counts']['unresolved_occurrences'])
        self.assertEqual(p['counts']['covered_occurrences']+p['counts']['unresolved_occurrences'],m['counts']['occurrences'])
    def test_edition_witnesses(self):
        d=OUT/'edition-witnesses';m=json.loads((d/'manifest.json').read_bytes())
        self.assertEqual([w['counts']['numbered_anchors'] for w in m['works']],[35,64,113])
        for w in m['works']:
            f=w['shard'];b=(d/f['name']).read_bytes();self.assertEqual(digest(b),f['sha256']);a=json.loads(gzip.decompress(b))
            anchors={v['anchor'] for v in a['verse_context'] if v['anchor']};post=defaultdict(Counter)
            for i,r in enumerate(a['records']):
                self.assertEqual(digest(r['text'].encode()),r['sha256'])
                if r['preceding_anchor']:self.assertIn(r['preceding_anchor'],anchors)
                for t in WORD.findall(r['text']):post[t][i]+=1
            self.assertEqual(a['terms'],[[t,[list(x) for x in sorted(ps.items())]] for t,ps in sorted(post.items())])
            self.assertEqual(sum(sum(ps.values()) for ps in post.values()),w['counts']['written_occurrences'])
            self.assertTrue(all(r['tier'] in ('source_prose_block','printed_marker') for r in a['records']))
            self.assertEqual(sum('[?]' in r['text'] for r in a['records']),w['counts']['uncertain_blocks'])
