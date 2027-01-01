import json, unittest, os, sys
from pathlib import Path
from integration.heritage_evidence import native,slp,OUT
from integration.derivational_evidence import read
from integration.knowledge_index import verified_forms
from integration.varna_locus import digest

class HeritageAudit(unittest.TestCase):
    def test_queue_reconciles(self):
        m,forms=verified_forms(OUT);p=json.loads((OUT/'derivation-manifest.json').read_bytes())
        sub=OUT/'heritage';h=json.loads((sub/'manifest.json').read_bytes())
        self.assertEqual(h['parent_sha256'],digest((OUT/'derivation-manifest.json').read_bytes()))
        q=read(OUT,p['files'][1]); before={i:(s,n,c) for i,s,n,c in q}
        rows=read(sub,h['files'][0]); ids={i for i,*_ in rows}
        self.assertEqual(len(ids),len(rows))
        self.assertTrue(all(before[i][2] for i in ids))
        self.assertEqual(sum(before[i][1] for i in ids),h['counts']['new_occurrences'])
        self.assertEqual(read(sub,h['files'][1]),[r for r in q if r[0] not in ids])
        self.assertEqual(h['counts']['covered_occurrences']+h['counts']['unresolved_occurrences'],m['counts']['occurrences'])
        marked=read(sub,h['files'][2]);self.assertTrue(all(not before[i][2] and i not in ids for i,*_ in marked))
        self.assertEqual(sum(before[i][1] for i,*_ in marked),h['counts']['marked_avagraha_candidates'])
        for i,aa,ss,_ in rows:
            target=slp(bytes.fromhex(forms[i]['native']))
            for a in aa:
                s,stem,tags=a['heritage']
                self.assertTrue(native(s) and tags)
                self.assertEqual(target,s[:-1]+'H' if a['rules'] else s)
                self.assertTrue(all(t[0] in ('na','pa','v','uf','vu','ab') for t in tags))
            for a in ss:
                self.assertTrue(all(native(s) for s in a['heritage_members']))
                self.assertEqual(len(a['junction_rules']),len(a['heritage_members'])-1)
    def test_replay(self):
        p=os.environ.get('VARNA_PANINI_PATH')
        if not p:self.skipTest('pinned Pāṇini path absent')
        sys.path.insert(0,p)
        from sanskrit_engine.sandhi import join
        from sanskrit_engine.phonology import parse
        from integration.heritage_evidence import iast
        from reference.adapters import roman
        rev={v:roman['slp1'][k] for k,v in roman['iast'].items() if k<=48}
        _,forms=verified_forms(OUT);sub=OUT/'heritage';h=json.loads((sub/'manifest.json').read_bytes())
        from integration.knowledge_index import parse_chunk
        def replay(a):
            parts=a['heritage_members'];s=parts[-1]
            for l,rules in reversed(list(zip(parts[:-1],a['junction_rules']))):
                if not rules:s=l+s
                elif '8.3.23' in rules:s=l[:-1]+'M'+s
                elif '6.1.113' in rules:s=l[:-2]+"o'"+s[1:]
                elif '6.1.114' in rules:s=l[:-2]+'o'+s
                elif '6.1.109' in rules:s=l+"'"+s[1:]
                else:
                    d=join(iast(l[-1]),iast(s[0]),boundary='internal' if a['kind']=='heritage_compound' else 'external')
                    self.assertTrue(d.output)
                    s=l[:-1]+''.join(rev[x] for x in parse(d.output))+s[1:]
            if a['terminal_rules']:s=s[:-1]+'H'
            return s
        for i,aa,ss,_ in read(sub,h['files'][0]):
            target=slp(bytes.fromhex(forms[i]['native']))
            for a in ss:self.assertEqual(replay(a),target,(i,a))
        for i,ss,_ in read(sub,h['files'][2]):
            t,_=parse_chunk(forms[i]['surface'])
            target=''.join("'" if x==55 else roman['slp1'][x] for x in t)
            for a in ss:self.assertEqual(replay(a),target,(i,a))
    def test_upload_manifest(self):
        u=json.loads((OUT/'uploaded-witnesses.json').read_bytes())
        self.assertEqual(len(u['files']),6)
        self.assertEqual(sum(x['pages'] for x in u['files']),4883)
        self.assertEqual(len(u['bri']['matches']),u['bri']['unique_exact_paragraph_matches'])
