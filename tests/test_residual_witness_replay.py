import gzip
import json
import unittest
from collections import Counter
from integration.residual_witness_replay import (
    DEST, PARENT, OUT, SCOPES, external, scope_replay, scope_context,
    source_runs, word, page, candidate_replay)
from integration.knowledge_index import verified_forms,parse_chunk
from integration.varna_locus import digest

class ResidualWitnessReplay(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.m,cls.forms=verified_forms(OUT)
        cls.man=json.loads((DEST/'manifest.json').read_bytes())
        raw=(DEST/'receipt.json.gz').read_bytes()
        if digest(raw)!=cls.man['file']['sha256']:raise ValueError('receipt checksum')
        cls.report=json.loads(gzip.decompress(raw))
    def test_partition_and_frozen_parent(self):
        r=self.report;raw=(PARENT/'manifest.json').read_bytes()
        self.assertEqual(digest(raw),r['parent_manifest_sha256'])
        p=json.loads(raw);b=(PARENT/p['file']['name']).read_bytes()
        self.assertEqual(digest(b),r['parent_receipt_sha256'])
        before={tuple(x[:3]+[x[4]]) for x in json.loads(gzip.decompress(b))['rows'] if x[-1].startswith('open_')}
        rows=r['rows']; self.assertEqual(len(rows),13078)
        self.assertEqual({tuple(x[0]) for x in rows},before)
        c=r['counts']; self.assertEqual(sum(c[x] for x in ('clean','avagraha_only','other_marked')),len(rows))
        self.assertEqual(c['exact_witness_occurrences'],sum(bool(x[2]) for x in rows))
        self.assertEqual(c['written_boundary_occurrences'],sum(any(h[6] for h in x[2]) for x in rows))
        self.assertEqual(c['independent_marked_candidate_occurrences'],sum(x[3] for x in rows))
        self.assertEqual(c['open_without_either'],sum(not(x[2] or x[3]) for x in rows))
        self.assertEqual(c['new_contextual_candidates'],sum(x[4] is not None for x in rows))
        self.assertEqual(c['remaining_open_after_scoped_candidates'],len(rows)-c['new_contextual_candidates'])
    def test_scoped_divisions(self):
        for i,(_,_,_,n) in SCOPES.items():
            self.assertEqual(scope_replay(i),parse_chunk(self.forms[i]['surface'])[0])
            self.assertEqual(sum(x[0][0]==i and x[4] is not None for x in self.report['rows']),n)
            self.assertFalse(scope_context(i,'unrelated',{},'',''))
    def test_avagraha_oracle(self):
        self.assertEqual(external(bytes([45,25,45]),bytes([25,46,25,24]),['8.2.66','6.1.113','6.1.87','6.1.109']),bytes([45,37,55,46,25,24]))
        self.assertEqual(external(bytes([35]),bytes([25,15]),['6.1.109']),bytes([35,55,15]))
        with self.assertRaises(ValueError):external(bytes([35]),bytes([27,15]),['6.1.109'])
        with self.assertRaises(ValueError):external(bytes([25,45]),bytes([27,15]),['8.2.66','6.1.113','6.1.87','6.1.109'])
    def test_unknown_and_accent_barriers(self):
        self.assertEqual(word("so'haṃ",'iast'),parse_chunk('सोऽहं')[0])
        self.assertFalse(word('so’ham','iast'))
        self.assertFalse(word('áham','iast'))
        self.assertFalse(word('अ॒हम्','devanagari'))
        self.assertEqual(len(list(source_runs("aham । tvam",'iast'))),2)
        self.assertEqual(len(list(source_runs("aham tvam",'iast'))),1)
    def test_published_sources_and_replay(self):
        cache={}
        for sid,source in enumerate(self.report['witnesses']):
            d=OUT/source['collection'];b=(d/source['file']).read_bytes()
            self.assertEqual(digest(b),source['sha256'])
            self.assertEqual(digest((d/'manifest.json').read_bytes()),source['manifest_sha256'])
            cache[sid]=json.loads(gzip.decompress(b))
        for k,scope,hs,_,_ in self.report['rows']:
            t,_=parse_chunk(self.forms[k[0]]['surface'])
            for sid,section,ri,sha,off,size,cuts,tier in hs:
                rec=cache[sid][section][ri]
                b=rec.get('iast',rec.get('text')).encode()
                self.assertEqual(digest(b),sha)
                piece=b[off:off+size].decode();script='iast' if 'iast' in rec else 'devanagari'
                rr=list(source_runs(piece,script))
                self.assertEqual(len(rr),1)
                self.assertEqual(rr[0][0],t)
                self.assertEqual([x[1] for x in rr[0][1][:-1]],cuts)
        a={}
        for s in self.report['candidate_sources']:
            d=OUT/s['collection'];m=(d/'manifest.json').read_bytes()
            self.assertEqual(digest(m),s['manifest_sha256'])
            b=(d/json.loads(m)['files'][2]['name']).read_bytes()
            self.assertEqual(digest(b),s['file_sha256'])
            a[s['collection']]={i:aa for i,aa,_ in json.loads(gzip.decompress(b))}
        n=0
        for i,rs in self.report['candidate_replays']:
            t,_=parse_chunk(self.forms[i]['surface'])
            for d,ci,_ in rs:self.assertEqual(candidate_replay(a[d][i][ci],t),t);n+=1
        self.assertEqual(n,self.report['counts']['candidate_paths_replayed'])
    def test_published_page(self):
        self.assertEqual((DEST/'index.html').read_text(),page(self.report))
