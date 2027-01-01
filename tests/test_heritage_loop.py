import json, os, unittest
from pathlib import Path
from integration.heritage_loop import search_form,replay,leaves,junctions
from integration.heritage_evidence import OUT,slp
from integration.knowledge_index import verified_forms,parse_chunk
from integration.derivational_evidence import read
from integration.varna_locus import digest
from reference.adapters import roman

class HeritageLoop(unittest.TestCase):
    def test_binary_tree_synthetic(self):
        j={'bc':(('b','c',()),),'de':(('d','e',()),)}
        initial={'ab':'a','cd':'c','abcd':'ac'}
        final={'ef':'e'}
        ts,_=search_form('abcdef',initial,final,j,'internal',3)
        self.assertTrue(any(len(leaves(t))==3 for t,_ in ts))
        self.assertTrue(all(replay(t,j)=='abcdef' for t,_ in ts))
        with self.assertRaises(ValueError):replay((('ab','a'),('cd','c'),'b','c','xx',()),j)
    def test_reconcile(self):
        sub=OUT/'heritage';p=json.loads((sub/'manifest.json').read_bytes());d=sub/'loop'
        m=json.loads((d/'manifest.json').read_bytes())
        self.assertEqual(m['parent_sha256'],digest((sub/'manifest.json').read_bytes()))
        q=read(sub,p['files'][1]);old={r[0]:r for r in q};rows=read(d,m['files'][0]);gained={r[0] for r in rows}
        self.assertEqual(len(gained),len(rows))
        self.assertTrue(all(old[i][3] for i in gained))
        self.assertEqual(sum(old[i][2] for i in gained),m['counts']['new_occurrences'])
        self.assertEqual(read(d,m['files'][1]),[r for r in q if r[0] not in gained])
        self.assertEqual(m['counts']['covered_occurrences']+m['counts']['unresolved_occurrences'],122058)
        self.assertEqual(m['counts']['marked_remaining'],5805)
        self.assertTrue(all(not old[i][3] for i,*_ in read(d,m['files'][2])))
    def test_exact_replay(self):
        p=os.environ.get('VARNA_PANINI_PATH')
        if not p:self.skipTest('pinned engine unavailable')
        j=junctions(Path(p));_,forms=verified_forms(OUT);sub=OUT/'heritage'/'loop'
        m=json.loads((sub/'manifest.json').read_bytes())
        def check(i,ss,marked):
            if marked:
                k,_=parse_chunk(forms[i]['surface']);target=''.join("'" if x==55 else roman['slp1'][x] for x in k)
            else:target=slp(bytes.fromhex(forms[i]['native']))
            for a in ss:
                t=a['tree'];mode='internal' if a['kind']=='heritage_compound' else 'external'
                actual=replay(t,j[mode])
                if a['terminal_rules']:actual=actual[:-1]+'H'
                self.assertEqual(actual,target)
                self.assertEqual([x[0] for x in leaves(t)],a['heritage_members'])
        for i,_,ss,_ in read(sub,m['files'][0]):check(i,ss,False)
        for i,ss,_ in read(sub,m['files'][2]):check(i,ss,True)
    def test_source_members(self):
        p=os.environ.get('VARNA_HERITAGE_XML')
        if not p:self.skipTest('pinned XML source unavailable')
        from integration.heritage_loop import inventory
        initial,final,_=inventory(Path(p))
        sub=OUT/'heritage'/'loop';m=json.loads((sub/'manifest.json').read_bytes())
        def check(a):
            ls=leaves(a['tree'])
            for i,(surface,stem) in enumerate(ls):
                d=initial if a['kind']=='heritage_compound' and i<len(ls)-1 else final
                self.assertEqual(d.get(surface),stem)
        for _,_,ss,_ in read(sub,m['files'][0]):
            for a in ss:check(a)
        for _,ss,_ in read(sub,m['files'][2]):
            for a in ss:check(a)
