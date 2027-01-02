"""Occurrence-specific review; not a general Sanskrit parser or a wire change."""
import argparse
import gzip
import html
import json
from pathlib import Path
from integration.knowledge_index import verified_forms, parse_chunk
from integration.varna_locus import ROOT, LocusIndex, digest
from integration.compound_precision import require
from integration.taddhita_precision import audit as tal_audit

OUT=ROOT/'reader/knowledge'
REPORT=ROOT/'docs/contextual-derivation-results.json'
PAGE=OUT/'contextual-derivation.html'
SUTRA='https://sanskritdocuments.org/learning_tools/ashtadhyayi/vyakhya/'
RULES={
    '5.1.119':'तस्य भावस्त्वतलौ',
    '5.4.50':'अभूततद्भावे कृभ्वस्तियोगे सम्पद्यकर्तरि च्विः',
    '7.4.32':'अस्य च्वौ',
    '1.4.61':'ऊर्यादिच्विडाचश्च',
    '2.2.18':'कुगतिप्रादयः',
    '7.1.37':'समासेऽनञ्पूर्वे क्त्वो ल्यप्',
    '3.4.21':'समानकर्तृकयोः पूर्वकाले',
    '3.3.158':'समानकर्तृकेषु तुमुन्',
}
RULE_SOURCES={x:SUTRA+x.split('.')[0]+'/'+x+'.htm' for x in RULES}
# The Sanskrit Documents file for the gati rule uses an alternate numbering.
RULE_SOURCES['1.4.61']='https://www.bhagavadgita.org.in/panini/1/4/61'
RULE_SOURCES['2.2.18']='https://www.sanskritam.world/vyakaranam/sutraani/2/2/18?tab=vyakhya'
# A deliberately finite whitelist of source occurrences; never suffix search.
# record (one-based), source byte start, exact adjacent contextual anchor.
SCOPE={
    49169:('tripura-tapini','स्पष्ट','कृ','क्त्वा','कृत्वा','कृत्य',[
        (6,6628,'परां विद्यां स्पष्टीकृत्वा हृदये निधाय'),
        (7,1295,'त्रिपुराविद्यां स्पष्टीकृत्वा जातवेदसे'),
        (7,2976,'विद्यां त्रिपुरेशीं स्पष्टीकृत्वा जातवेदस'),
        (7,3566,'विद्यामात्मासनरूपिणीं स्पष्टीकृत्वा जातवेदसे'),
        (7,4740,'सदोदितां स्पष्टीकृत्वा जातवेदसे'),
        (7,5240,'मालिनीं विद्यां स्पष्टीकृत्वा जातवेदसे'),
        (7,5688,'त्रिपुरां विद्यां स्पष्टीकृत्वा जातवेदस')]),
    49009:('nadabindu','स्थिर','भू','क्त्वा','भूत्वा','भूय',[
        (39,130,'तत्र तत्र स्थिरीभूत्वा तेन सार्धं विलीयते')]),
    49078:('paingala','स्थूल','कृ','तुमुन्','कर्तुं',None,[
        (2,3532,'सूक्ष्मतन्मात्राणि भूतानि स्थूलीकर्तुं सोऽकामयत')]),
}
def native(s):
    t,f=parse_chunk(s)
    require(not f and t and all(x<=52 for x in t),'non-clean scoped native form')
    return t

def join_cvi(base,verbal):
    # Limited a-final base / consonant-initial verb; literal native IDs.
    b,v=native(base),native(verbal)
    require((base,verbal) in {('स्पष्ट','कृत्वा'),('स्पष्ट','कृत्य'),('स्थिर','भूत्वा'),('स्थिर','भूय'),('स्थूल','कर्तुं')} and b[-1]==25 and v[0]<=24,'outside reviewed cvi scope')
    return b[:-1]+bytes([28])+v

def receipt(ix,work,n,off,s,anchor):
    r=ix.locus(work,n); b=r['sa'].encode(); w=s.encode(); a=anchor.encode()
    require(b[off:off+len(w)]==w,'source span mismatch')
    idx=anchor.index(s)
    start=off-len(anchor[:idx].encode())
    require(start>=0 and b[start:start+len(a)]==a,'context anchor mismatch')
    return dict(work=work,record=n,byte_start=off,byte_length=len(w),record_sha256=r['sha256'],anchor_start=start,anchor_length=len(a),anchor_sha256=digest(a))

def nadabindu_witness(out):
    d=Path(out)/'witnesses';m=json.loads((d/'manifest.json').read_bytes())
    w=next(x for x in m['works'] if x['work']=='nadabindu')
    raw=(d/w['shard']['name']).read_bytes()
    require(digest(raw)==w['shard']['sha256'],'commentary shard digest mismatch')
    rs=json.loads(gzip.decompress(raw))['records']
    results=[]
    for i,fragment in [(61,'sthirībhūtvā tena sārdhaṃ vilīyate'),(69,'manaḥ sthirībhavet tena nādena sākaṃ cidākāśe vilīyata')]:
        r=rs[i];b=r['iast'].encode();f=fragment.encode()
        require(digest(b)==r['sha256'] and b.count(f)==1,'commentary locus mismatch')
        results.append(dict(record=i,line_start=r['line_start'],line_end=r['line_end'],record_sha256=r['sha256'],byte_start=b.index(f),byte_length=len(f),fragment_sha256=digest(f)))
    return dict(source=w['source'],source_sha256=w['source_sha256'],shard_sha256=w['shard']['sha256'],tier='mixed text and Upaniṣad Brahmayogin commentary; contextual gloss, not a lyap exemption',locators=results)

def build(out=OUT):
    out=Path(out);m,forms=verified_forms(out);ix=LocusIndex()
    parent=(out/'heritage/sandhi/manifest.json').read_bytes();pm=json.loads(parent)
    info=pm['files'][1];raw=(out/'heritage/sandhi'/info['name']).read_bytes()
    require(digest(raw)==info['sha256'],'remaining queue digest mismatch')
    queue={r[0]:r for r in json.loads(gzip.decompress(raw))}
    rows=[]
    for i,(w,base,root,aff,suffix,regular,anchors) in SCOPE.items():
        f=forms[i];s=f['surface'];q=queue[i]
        require(q==[i,s,len(anchors),True] and f['clean']==len(f['occ'])==len(anchors),'remaining coverage mismatch')
        require(join_cvi(base,suffix)==native(s)==bytes.fromhex(f['native']),'native surface replay mismatch')
        require({(o[1]+1,o[3]) for o in f['occ']}=={(n,off) for n,off,_ in anchors} and all(not o[9] and m['works'][o[0]]['id']==w for o in f['occ']),'scope mismatch')
        for n,off,anchor in anchors:
            r=receipt(ix,w,n,off,s,anchor)
            rules=['5.4.50','7.4.32','1.4.61','2.2.18']
            if regular:
                expected=join_cvi(base,regular)
                require(expected!=native(s),'lyap guard unexpectedly passes')
                status='blocked_lyap';rules+=['3.4.21','7.1.37']
                note='Attested written ktvā; ordinary compounded cvi analysis requires checking lyap, not replacing the source or asserting an exception.'
                comparison={'स्पष्ट':'स्पष्टी','स्थिर':'स्थिरी'}[base]+regular
                require(native(comparison)==expected,'comparison replay mismatch')
            else:
                require('सूक्ष्मतन्मात्राणि' in anchor and 'सोऽकामयत' in anchor,'desire/change context missing')
                status='context_supported_candidate';rules+=['3.3.158']
                note='The subtle elements are objects of the desired transformation; the same creator desires and performs making gross. Scoped cvi and tumun candidate, not a complete prakriya trace.'
                comparison=None
            rows.append(dict(form_id=i,surface=s,base=base,root=root,affix=aff,status=status,rules=rules,comparison=comparison,note=note,**r))
    # These two tal forms are already candidate-bearing; never count twice.
    anchors={9031:('तस्य चञ्चलता यैषा त्वविद्या वासनात्मिका','Feminine nominative singular supported by यैषा and वासनात्मिका; nearby मनोधर्मः illustrates the property.'),
             20515:('निरीहता निष्क्रियता सौम्यता निर्विकल्पता','Abstract feminine noun in a parallel list; case interpretation is a contextual reading, not an explicit commentary annotation.')}
    for t in tal_audit(out)['forms']:
        i=t['form_id'];anchor,note=anchors[i]
        r=receipt(ix,'maha',t['record'],t['raw_start'],t['written'],anchor)
        rows.append(dict(form_id=i,surface=t['written'],base=t['base'],root=None,affix='तल्',status='existing_context_supported_candidate',rules=['5.1.119'],comparison=None,note=note,**r))
    counts={s:sum(r['status']==s for r in rows) for s in sorted({r['status'] for r in rows})}
    return dict(schema=1,scope='Occurrence-specific candidate and blocker ledger; no corpus queue mutation, general derivation or unique contextual parse claim.',parent_sha256=digest(parent),baseline_unresolved=pm['counts']['unresolved_occurrences'],counts=counts,rules=RULES,rule_sources=RULE_SOURCES,commentary=nadabindu_witness(out),rows=rows)

def page(report):
    e=html.escape; tr=[]
    for r in report['rows']:
        links=' '.join('<a href="'+e(RULE_SOURCES[x],quote=True)+'">'+x+'</a>' for x in r['rules'])
        tr.append('<tr><td>'+e(r['surface'])+'</td><td><a href="../index.html#'+e(r['work'])+'/'+str(r['record'])+'">'+e(r['work'])+' / '+str(r['record'])+'</a></td><td>'+e(r['status'])+'</td><td>'+e(r['base'])+' · '+e(r['affix'])+' · '+links+'</td><td>'+e(r['note'])+(' Comparison: '+e(r['comparison']) if r['comparison'] else '')+'</td></tr>')
    return '<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Contextual derivation | VARṆA</title><link rel="stylesheet" href="../style.css"><style>main{max-width:1150px;margin:auto;padding:1.5rem}table{border-collapse:collapse;width:100%}td,th{padding:.7rem;vertical-align:top;border-bottom:1px solid #8885}th{text-align:left}section{overflow-x:auto}</style><header><a href="index.html">Research index</a> · <a href="../../#attested">Documentation</a></header><main><h1>Contextual kṛt and taddhita review</h1><p>11 occurrence reviews: eight lyap blockers, one new scoped candidate, two existing tal candidates. The baseline unresolved queue remains unchanged.</p><section><table><thead><tr><th>Written form</th><th>Archive locus</th><th>Evidence state</th><th>Derivation and sūtras</th><th>Review</th></tr></thead><tbody>'+''.join(tr)+'</tbody></table></section><p><a href="'+e(report['commentary']['source'],quote=True)+'">Nādabindu mixed text and Upaniṣad Brahmayogin commentary</a> · <a href="../../docs/contextual-derivation-results.json">Machine-readable evidence receipts</a></p></main></html>\n'

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--write',action='store_true');a=p.parse_args()
    r=build()
    if a.write:
        REPORT.write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n')
        PAGE.write_text(page(r))
    else:
        require(json.loads(REPORT.read_bytes())==r and PAGE.read_text()==page(r),'published contextual report mismatch')
    print(r['counts'])
