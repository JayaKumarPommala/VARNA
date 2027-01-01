import json,os,unittest,gzip
from pathlib import Path
from integration.heritage_evidence import OUT,slp
from integration.heritage_loop import leaves,replay
from integration.heritage_sandhi import extended_junctions,search
from integration.context_witness import target_patterns,source_runs,FLANK
from integration.knowledge_index import verified_forms,parse_chunk
from integration.derivational_evidence import read
from integration.varna_locus import digest
from reference.adapters import roman

class SandhiContext(unittest.TestCase):
    def test_reconcile(self):
        p=OUT/'heritage'/'loop';d=OUT/'heritage'/'sandhi'
        old=json.loads((p/'manifest.json').read_bytes());m=json.loads((d/'manifest.json').read_bytes())
        self.assertEqual(m['parent_sha256'],digest((p/'manifest.json').read_bytes()))
        q=read(p,old['files'][1]);rows=read(d,m['files'][0]);ids={r[0] for r in rows}
        self.assertEqual(len(ids),len(rows))
        self.assertEqual(sum(r[2] for r in q if r[0] in ids),m['counts']['new_occurrences'])
        self.assertTrue(all(r[3] for r in q if r[0] in ids))
        self.assertEqual(read(d,m['files'][1]),[r for r in q if r[0] not in ids])
        self.assertEqual(m['counts']['covered_occurrences']+m['counts']['unresolved_occurrences'],122058)
        self.assertEqual(m['counts']['marked_remaining'],5805)
    def test_replay(self):
        p=os.environ.get('VARNA_PANINI_PATH')
        if not p:self.skipTest('pinned engine unavailable')
        j=extended_junctions(Path(p));_,forms=verified_forms(OUT);d=OUT/'heritage'/'sandhi'
        m=json.loads((d/'manifest.json').read_bytes())
        inv=None
        if os.environ.get('VARNA_HERITAGE_XML'):
            from integration.heritage_loop import inventory
            inv=inventory(Path(os.environ['VARNA_HERITAGE_XML']))[:2]
        for target,l,r in [('balamindriyARi','balam','indriyARi'),('prARaScakzus','prARas','cakzus'),('Ayureti','Ayus','eti')]:
            ts,_=search(target,{}, {l:l,r:r},j['external'],'external',2)
            self.assertTrue(ts,target)
            self.assertTrue(all(replay(t,j['external'])==target for t,_ in ts))
        def check(i,ss,marked):
            if marked:
                k,_=parse_chunk(forms[i]['surface']);target=''.join("'" if x==55 else roman['slp1'][x] for x in k)
            else:target=slp(bytes.fromhex(forms[i]['native']))
            for a in ss:
                t=a['tree'];mode='internal' if a['kind']=='heritage_compound' else 'external'
                actual=replay(t,j[mode])
                if a['terminal_rules']:actual=actual[:-1]+'H'
                self.assertEqual(actual,target);self.assertEqual([x[0] for x in leaves(t)],a['heritage_members'])
                if inv:
                    ls=leaves(t)
                    for z,(surface,stem) in enumerate(ls):
                        source=inv[0] if mode=='internal' and z<len(ls)-1 else inv[1]
                        self.assertEqual(source.get(surface),stem)
        for i,_,ss,_ in read(d,m['files'][0]):check(i,ss,False)
        for i,ss,_ in read(d,m['files'][2]):check(i,ss,True)
    def test_context_locators(self):
        m=json.loads((OUT/'context-witness'/'manifest.json').read_bytes())
        p=OUT/m['parent_manifest'];self.assertEqual(digest(p.read_bytes()),m['parent_sha256'])
        rows=read(OUT/'context-witness',m['file']);self.assertEqual(len(rows),m['counts']['matched_occurrences'])
        self.assertEqual(len({tuple(k) for k,v in rows}),len(rows))
        _,forms=verified_forms(OUT);cache={}
        panini=os.environ.get('VARNA_PANINI_PATH')
        patterns={}
        if panini:
            extended_junctions(Path(panini))
            pm=json.loads(p.read_bytes());q=read(p.parent,pm['files'][1]);bywork=target_patterns(OUT,q)
            patterns={ (i,o[0],o[1],o[3]):pat for d in bywork.values() for vs in d.values() for pat,i,o in vs }
        for k,vs in rows:
            i,wi,ri,raw=k
            self.assertTrue(any(o[0]==wi and o[1]==ri and o[3]==raw and not o[9] for o in forms[i]['occ']))
            for h in vs:
                sid=h['source'];s=m['sources'][sid]
                if sid not in cache:
                    d=OUT/s['collection'];b=(d/s['file']).read_bytes()
                    self.assertEqual(digest(b),s['sha256']);self.assertEqual(digest((d/'manifest.json').read_bytes()),s['manifest_sha256']);cache[sid]=json.loads(gzip.decompress(b))
                r=cache[sid][h['section']][h['record']];t=r.get('iast',r.get('text'));b=t.encode()
                self.assertEqual(digest(b),h['record_sha256'])
                self.assertTrue(b[h['raw_start']:h['raw_start']+h['raw_length']].decode())
                self.assertTrue(all(0<x<len(bytes.fromhex(forms[i]['native'])) for x in h['native_boundaries']))
                if panini:
                    pat=patterns[tuple(k)];ok=False
                    for run,spans in source_runs(t,'iast' if 'iast' in r else 'devanagari',Path(panini)):
                        aa=[x[0] for x in spans if x[2]==h['raw_start']]
                        bb=[x[1] for x in spans if x[3]==h['raw_start']+h['raw_length']]
                        if aa and bb:
                            a,b0=aa[0],bb[0]
                            if a>=FLANK and run[a-FLANK:b0+FLANK]==pat:
                                self.assertEqual([x[1]-a for x in spans if a<=x[0] and x[1]<b0],h['native_boundaries']);ok=True
                    self.assertTrue(ok,(k,h))
