"""Two explicitly scoped tal witnesses; no claim of a general taddhita parser."""
import argparse, gzip, json
from pathlib import Path
from integration.knowledge_index import verified_forms, ROOT
from integration.compound_precision import require, verified
from integration.varna_locus import digest

OUT=ROOT/'reader/knowledge'
# Literal expectations, pinned to the actual written Mahopanisad occurrences.
EXPECT={
    9031:('cañcala','cañcalam','cañcalatā','चञ्चलता','051909051929190f1a',243),
    20515:('nirvikalpa','nirvikalpa','nirvikalpatā','निर्विकल्पता','131b282a1b00192914190f1a',491),
}

def audit(out=OUT,source_paths=None):
    out=Path(out);_,forms=verified_forms(out)
    m=json.loads((out/'derivation-manifest.json').read_bytes())
    require(m['dcs_commit']=='8aeed5a1343d0e48b64eb32af8c00e8c6eb29359','DCS pin mismatch')
    rows=verified(out,m['files'][0])
    maha=json.loads(gzip.decompress((ROOT/'reader/data/maha.json.gz').read_bytes()))
    got=[]
    for i,aa,_,_ in rows:
        ts=[a for a in aa if a['kind'] in ('reverse_taddhita','reverse_krt')]
        if not ts:continue
        require(i in EXPECT,'unreviewed derivational form; extend the literal audit first')
        base,word,result,written,ids,n=EXPECT[i];f=forms[i]
        require(f['surface']==written and f['native']==ids and f['clean']==len(f['occ'])==1,'target form mismatch')
        wi,ri,_,start,length,*_=f['occ'][0]
        r=maha['records'][ri];raw=r['sa'].encode()
        require(wi==60 and ri+1==n and digest(raw)==r['sha256'] and raw[start:start+length].decode()==written,'target locus mismatch')
        require(len(ts)==2 and {tuple(a['inflection']) for a in ts}=={(),('Fem','nominative','singular')},'candidate inventory mismatch')
        w=ts[0]['stem_witness'];fid,sent,token=w
        path,sha=m['sources'][str(fid)]
        for a in ts:
            require(a['kind']=='reverse_taddhita' and a['stem_witness']==w and a['lemma']==base
                    and a['request']=={'base':base,'relation':'abstract_property','affix':'tal'}
                    and a['derived_stem']==result==base+'tā' and a['rules'][0]=='5.1.119','scoped derivation mismatch')
        data={'form_id':i,'work':'maha','record':n,'raw_start':start,'raw_length':length,
              'target_sha256':r['sha256'],'written':written,'expected_iast':result,'base':base,
              'source_path':path,'source_sha256':sha,'sentence':sent,'token':token,
              'expected_source_form':word,'expected_source_lemma':base,
              'candidate_count':len(ts),'source_file_verified':False}
        if source_paths is not None:
            file=Path(source_paths[sent]);bytes_=file.read_bytes()
            require(digest(bytes_)==sha,'DCS source digest mismatch')
            current=None;matches=[]
            for line in bytes_.decode('utf-8').splitlines():
                if line.startswith('# sent_id = '):current=line[12:].strip()
                elif current==sent:
                    cols=line.split('\t')
                    if len(cols)==10 and cols[0]==token:matches.append(cols)
            require(len(matches)==1 and matches[0][1:5]==[word,base,'ADJ','_'],'DCS literal witness mismatch')
            data['source_file_verified']=True
            data['source_features']=matches[0][5]
        got.append(data)
    require({x['form_id'] for x in got}==set(EXPECT),'missing derivational forms')
    return {'schema':1,'sutra':'5.1.119','sutra_text':'तस्य भावस्त्वतलौ',
            'sutra_source':'https://sanskritdocuments.org/learning_tools/ashtadhyayi/vyakhya/5/5.1.119.htm',
            'dcs_commit':m['dcs_commit'],'forms':got,
            'scope':'literal scoped tal evidence, not contextual selection or general krt/taddhita coverage'}

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--source-87053',type=Path,required=True);p.add_argument('--source-655878',type=Path,required=True);p.add_argument('--report',type=Path);a=p.parse_args()
    data=json.dumps(audit(source_paths={'87053':a.source_87053,'655878':a.source_655878}),ensure_ascii=False,indent=2)+'\n'
    if a.report:a.report.write_text(data)
    print(data,end='')
