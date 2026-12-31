"""Additive grammatical evidence overlay on the immutable RC2 knowledge shards."""
import argparse, gzip, json, sqlite3, subprocess, sys
from collections import Counter, defaultdict
from functools import lru_cache
from pathlib import Path
from integration.knowledge_index import ROOT, PANINI, LEXICON, canonical_json, verified_forms, sqlite_build, parse_chunk
from integration.varna_locus import digest,load
from reference.adapters import roman
LEX=ROOT/'integration/knowledge_expansion_lexicon.json'
OUT=ROOT/'reader/knowledge'

def pack_json(path,data):
    raw=gzip.compress(canonical_json(data),compresslevel=9,mtime=0);path.write_bytes(raw)
    return dict(name=path.name,sha256=digest(raw),bytes=len(raw))

def pronouns():
    """Classical paradigm cells; source table, not inferred from suffixes."""
    def row(lemma,gender,number,cases,words,source):
        for c,s in zip(cases.split(),words.split()):
            for word in s.split('/'):
                yield word,dict(lemma=lemma,kind='attested_paradigm',features=[gender,number,c],rules=[],concept=None,source=source)
    cases='nom acc ins dat abl gen loc'
    for lemma,pre,nom,neut in [('tad','t','saḥ','tat'),('yad','y','yaḥ','yat'),('kim','k','kaḥ','kim'),('etad','et','eṣaḥ','etat')]:
        for gender,words in [('m',f'{nom} {pre}am {pre}ena {pre}asmai {pre}asmāt {pre}asya {pre}asmin'),('n',f'{neut} {neut} {pre}ena {pre}asmai {pre}asmāt {pre}asya {pre}asmin'),('f',f'{"sā" if lemma=="tad" else "eṣā" if lemma=="etad" else pre+"ā"} {pre}ām {pre}ayā {pre}asyai {pre}asyāḥ {pre}asyāḥ {pre}asyām')]:
            yield from row(lemma,gender,'singular',cases,words,'W7 §§495, 499, 504, 506')
            yield from row(lemma,gender,'dual',cases,f'{pre+"au" if gender=="m" else pre+"e"} {pre+"au" if gender=="m" else pre+"e"} {pre}ābhyām {pre}ābhyām {pre}ābhyām {pre}ayoḥ {pre}ayoḥ','W7 §§495, 499, 504, 506')
            plural={'m':f'{pre}e {pre}ān {pre}aiḥ {pre}ebhyaḥ {pre}ebhyaḥ {pre}eṣām {pre}eṣu','n':f'{pre}āni {pre}āni {pre}aiḥ {pre}ebhyaḥ {pre}ebhyaḥ {pre}eṣām {pre}eṣu','f':f'{pre}āḥ {pre}āḥ {pre}ābhiḥ {pre}ābhyaḥ {pre}ābhyaḥ {pre}āsām {pre}āsu'}[gender]
            yield from row(lemma,gender,'plural',cases,plural,'W7 §§495, 499, 504, 506')
    for lemma,sg,du,pl in [('asmad','aham mām/mā mayā mahyam/me mat mama/me mayi','āvām āvām/nau āvābhyām āvābhyām/nau āvābhyām āvayoḥ/nau āvayoḥ','vayam asmān/naḥ asmābhiḥ asmabhyam/naḥ asmat asmākam/naḥ asmāsu'),('yuṣmad','tvam tvām/tvā tvayā tubhyam/te tvat tava/te tvayi','yuvām yuvām/vām yuvābhyām yuvābhyām/vām yuvābhyām yuvayoḥ/vām yuvayoḥ','yūyam yuṣmān/vaḥ yuṣmābhiḥ yuṣmabhyam/vaḥ yuṣmat yuṣmākam/vaḥ yuṣmāsu')]:
        for number,words in [('singular',sg),('dual',du),('plural',pl)]:yield from row(lemma,'any',number,cases,words,'W7 §491')
    for gender,sg,du,pl in [
        ('m','ayam imam anena asmai asmāt asya asmin','imau imau ābhyām ābhyām ābhyām anayoḥ anayoḥ','ime imān ebhiḥ ebhyaḥ ebhyaḥ eṣām eṣu'),
        ('n','idam idam anena asmai asmāt asya asmin','ime ime ābhyām ābhyām ābhyām anayoḥ anayoḥ','imāni imāni ebhiḥ ebhyaḥ ebhyaḥ eṣām eṣu'),
        ('f','iyam imām anayā asyai asyāḥ asyāḥ asyām','ime ime ābhyām ābhyām ābhyām anayoḥ anayoḥ','imāḥ imāḥ ābhiḥ ābhyaḥ ābhyaḥ āsām āsu')]:
        for n,w in [('singular',sg),('dual',du),('plural',pl)]:yield from row('idam',gender,n,cases,w,'W7 §501')
    # Contextual surface alternants are not independently resolved case forms.
    for lemma,word in [('tad','sa'),('tad','so'),('yad','ya'),('yad','yo'),('kim','ko'),('asmad','no'),('yuṣmad','vo'),('tad','ta'),('tad','tad'),('yad','yad')]:
        yield word,dict(lemma=lemma,kind='contextual_alias',features=[],rules=[],concept=None,source='W7; contextual surface, exact boundary unverified')
    # Sarva is a pronominal adjective, not an ordinary masculine a-stem.
    for gender,sg,du,pl in [
        ('m','sarvaḥ sarvam sarveṇa sarvasmai sarvasmāt sarvasya sarvasmin','sarvau sarvau sarvābhyām sarvābhyām sarvābhyām sarvayoḥ sarvayoḥ','sarve sarvān sarvaiḥ sarvebhyaḥ sarvebhyaḥ sarveṣām sarveṣu'),
        ('n','sarvam sarvam sarveṇa sarvasmai sarvasmāt sarvasya sarvasmin','sarve sarve sarvābhyām sarvābhyām sarvābhyām sarvayoḥ sarvayoḥ','sarvāṇi sarvāṇi sarvaiḥ sarvebhyaḥ sarvebhyaḥ sarveṣām sarveṣu'),
        ('f','sarvā sarvām sarvayā sarvasyai sarvasyāḥ sarvasyāḥ sarvasyām','sarve sarve sarvābhyām sarvābhyām sarvābhyām sarvayoḥ sarvayoḥ','sarvāḥ sarvāḥ sarvābhiḥ sarvābhyaḥ sarvābhyaḥ sarvāsām sarvāsu')]:
        for n,w in [('singular',sg),('dual',du),('plural',pl)]:yield from row('sarva',gender,n,cases,w,'W7 §§522–525')

def build(panini,out):
    assert subprocess.check_output(['git','-C',str(panini),'rev-parse','HEAD'],text=True).strip()==PANINI
    assert not subprocess.check_output(['git','-C',str(panini),'diff','--name-only','HEAD'],text=True).strip()
    sys.path.insert(0,str(panini))
    from sanskrit_engine import nominals,neuter,feminine
    from sanskrit_engine.phonology import parse,render,VOWELS
    from sanskrit_engine.sandhi import join_tokens
    from sanskrit_engine.stop_sandhi import join_stops,PLACE
    m,forms=verified_forms(out);lex=load(LEX);baselex=load(LEXICON)
    reverse={v:k for k,v in roman['iast'].items()}
    forward=roman['iast']
    known={};stems=defaultdict(set);surfaces=defaultdict(list)
    def key(s):
        try:return bytes(reverse[x] for x in parse(s))
        except (ValueError,KeyError):return b''
    for i,f in enumerate(forms):
        if f['clean'] and f['native']:
            k=bytes.fromhex(f['native']);surfaces[k].append(i)
            if f['analyses']:known.setdefault(k,set()).update(a['lemma'] for a in f['analyses'])
    extra=defaultdict(list)
    def add(word,a):
        k=key(word)
        if not k:return
        known.setdefault(k,set()).add(a['lemma'])
        for i in surfaces.get(k,[]):
            if a not in extra[i] and a not in forms[i]['analyses']:extra[i].append(a)
    for word,a in pronouns():
        add(word,a)
        if word.endswith('m'):
            add(word[:-1]+'ṃ',dict(a,kind='contextual_alias',rules=['8.3.23'],source=a['source']+'; anusvāra alternant, boundary not asserted'))
    for s in sorted(set(lex['indeclinables'])):
        add(s,dict(lemma=s,kind='editorial_indeclinable',features=['avyaya'],rules=[],concept=None,source='W16; editorial search lemma'))
        if s.endswith('m'):add(s[:-1]+'ṃ',dict(lemma=s,kind='contextual_alias',features=['avyaya'],rules=['8.3.23'],concept=None,source='W16; contextual anusvāra candidate'))
    conceptmap={s:c for s,_,c in baselex['regular']+lex['regular']+lex['stems'] if c}
    for lemma,gender,concept in baselex['regular']+lex['regular']+lex['stems']:
        if key(lemma):stems[key(lemma)].add(lemma)
    for lemma,gender,concept in lex['regular']:
        if lemma=='sarva':continue
        fn={'m':nominals.inflect,'n':neuter.inflect_neuter,'f':feminine.inflect_ap}[gender]
        for case in nominals.CASES:
            for number in nominals.NUMBERS:
                try:r=fn(lemma,case,number)
                except (ValueError,KeyError,NotImplementedError):continue
                add(r.output,dict(lemma=lemma,kind='nominal',features=[gender,case,number],rules=list(dict.fromkeys(x.rule for x in r.trace)),concept=concept,source='Pinned Pāṇini nominal API'))
                if r.output.endswith('m'):
                    add(r.output[:-1]+'ṃ',dict(lemma=lemma,kind='contextual_alias',features=[gender,case,number],rules=['8.3.23'],concept=concept,source='Completed nominal plus contextual anusvāra candidate; boundary not asserted'))
    for lemma,concept,aliases in lex['aliases']:
        if key(lemma):stems[key(lemma)].add(lemma)
        for s in aliases:
            try:k,marked=parse_chunk(s)
            except ValueError:continue
            if marked or not k or not all(x<=52 for x in k):continue
            known.setdefault(k,set()).add(lemma)
            for i in surfaces.get(k,[]):
                a=dict(lemma=lemma,kind='editorial_alias',features=[],rules=[],concept=concept,source='Explicit editorial lexicon')
                if a not in extra[i] and a not in forms[i]['analyses']:extra[i].append(a)
    # Add concept to existing lemma through explicit dictionary, without replacing prior tags.
    conceptmap.update({a:c for a,c,_ in lex['aliases'] if c})
    for i,f in enumerate(forms):
        for a in f['analyses']:
            c=conceptmap.get(a['lemma'])
            if c and a['concept'] is None:
                extra[i].append(dict(a,concept=c,source='Editorial semantic mapping'))
    # Reuse exact prior nominal/finite outputs as input for separately labelled
    # contextual surface candidates. These are NOT completed new derivations.
    for i,f in enumerate(forms):
        if not f['clean'] or not f['native']:continue
        k=bytes.fromhex(f['native']);word=''.join(forward[t] for t in k)
        if word.endswith('m'):variant=word[:-1]+'ṃ';rules=['8.3.23']
        elif word.endswith('aḥ'):variant=word[:-2]+'o';rules=['8.2.66','6.1.113','6.1.114']
        else:continue
        for a in f['analyses']+list(extra.get(i,[])):
            if a['kind'] not in ('nominal','finite','attested_paradigm','editorial_alias'):continue
            add(variant,dict(a,kind='contextual_alias',rules=rules,source='Exact lexical candidate + possible contextual alternation; following context not asserted'))
    print('Additional morphology forms',len(extra),'Known member shapes',len(known),flush=True)
    # Reverse index of two-sound junctions generated by actual forward Pāṇini functions.
    # Every proposed split exactly recombines into the observed native sequence.
    table=defaultdict(set)
    for x in sorted({k[-1] for k in set(known)|set(stems)}):
        for y in sorted({k[0] for k in known}):
            a,b=forward[x],forward[y]
            if a in VOWELS and b in VOWELS:
                for mode in ['external','internal']:
                    r=join_tokens((a,),(b,),boundary=mode)
                    if r.output:table[key(r.output)].add((x,y,tuple(s.rule for s in r.steps),mode))
            elif a in PLACE:
                r=join_stops(a,b,pada_boundary=True,samhita=True)
                if r.output:table[key(r.output)].add((x,y,tuple(s.rule for s in r.trace),'external'))
    # Additional restricted s/visarga junctions; no generalized visarga rewrite.
    # 8.3.34 + 8.4.40 before palatal stops; 8.2.66 + 6.1.113–114 after short a before voiced consonants.
    # Keys are native strings; explicit full left shape must be licensed.
    voiced=set('g gh j jh ḍ ḍh d dh b bh ṅ ñ ṇ n m y r l v h'.split())
    palatal={'c','ch'}
    # Non-changing concatenation is only a lexical-member proposal, never proof of samāsa.
    splits=defaultdict(list)
    for t,indexes in surfaces.items():
        if len(t)<4:continue
        found=set()
        def proposal(l,r,rules,mode,kind):
            if len(l)<2 or len(r)<2:return
            if kind=='compound' and (len(l)<3 or len(r)<3):return
            ld=stems if kind=='compound' else known
            if l not in ld or r not in known:return
            # Two exact phoneme components; no claimed source-byte boundary for merged sounds.
            found.add((kind,l.hex(),r.hex(),tuple(sorted(ld[l])),tuple(sorted(known[r])),tuple(rules),mode))
        for cut in range(1,len(t)):
            l,r=t[:cut],t[cut:]
            if not (forward[l[-1]] in VOWELS and forward[r[0]] in VOWELS):
                proposal(l,r,(),'unchanged','compound')
            for width in (1,2,3):
                if cut+width>len(t):continue
                for x,y,rules,mode in table.get(t[cut:cut+width],()):
                    l=t[:cut]+bytes([x]);r=bytes([y])+t[cut+width:]
                    if mode=='internal':proposal(l,r,rules,mode,'compound')
                    else:proposal(l,r,rules,mode,'sandhi')
        # Merged initial vowels where the left form consists of one sound are deliberately excluded.
        for cut in range(1,len(t)-1):
            x,y=forward[t[cut]],forward[t[cut+1]]
            if x=='ś' and y in palatal:
                for final,mode,kind in [('ḥ','external','sandhi'),('s','internal','compound')]:
                    l=t[:cut]+key(final);r=t[cut+1:]
                    proposal(l,r,('8.3.34','8.4.40'),mode,kind)
            if x=='o' and y in voiced:
                for final,mode,kind in [('aḥ','external','sandhi'),('as','internal','compound')]:
                    l=t[:cut]+key(final);r=t[cut+1:]
                    proposal(l,r,('8.2.66','6.1.113','6.1.114'),mode,kind)
        if found:
            rows=[dict(kind=k,left=l,right=r,left_lemmas=ll,right_lemmas=rr,rules=rs,boundary=b) for k,l,r,ll,rr,rs,b in sorted(found)]
            for idx in indexes:splits[idx]=rows
    print('Split forms',len(splits),flush=True)
    concepts={c[0]:c for c in m['concepts']}
    for cid,sa,label,cat in lex['concepts']:concepts.setdefault(cid,[cid,sa,label,cat,[label.lower(),cid]])
    # Keep all original occurrences and analysis rows immutable. Store new readings separately.
    rows=[];stats=Counter();freq=[]
    for i,f in enumerate(forms):
        aa=f['analyses']+extra.get(i,[]);ss=splits.get(i,[])
        if extra.get(i) or ss:rows.append([i,extra.get(i,[]),ss])
        clean=f['clean'];alln=len(f['occ'])
        if not f['analyses']:freq.append([f['surface'],alln,clean,bool(aa),bool(ss)])
        if aa:stats['candidate_occurrences']+=clean;stats['candidate_forms']+=1
        if any(a['kind'] in ('nominal','finite') for a in aa):stats['computed_occurrences']+=clean
        if any(a['kind']=='attested_paradigm' for a in aa):stats['paradigm_occurrences']+=clean
        if not f['analyses'] and aa:stats['new_direct_occurrences']+=clean;stats['new_direct_forms']+=1
        if ss:stats['split_occurrences']+=clean;stats['split_forms']+=1;stats['split_candidates']+=len(ss)
        if ss and not aa:stats['split_only_occurrences']+=clean
        if aa or ss:stats['any_occurrences']+=clean
        for k in ('sandhi','compound'):
            if any(s['kind']==k for s in ss):stats[k+'_forms']+=1;stats[k+'_occurrences']+=clean
        stats['concept_mentions']+=clean*len({a['concept'] for a in aa if a['concept']})
    stats['unresolved_occurrences']=m['counts']['occurrences']-stats['any_occurrences']
    stats['concepts']=len(concepts)
    stats['frequency_rows']=len(freq)
    freq.sort(key=lambda x:(-x[1],x[0]))
    result={'version':1,'base_manifest_sha256':digest((out/'manifest.json').read_bytes()),'panini_commit':PANINI,'lexicon_sha256':digest(LEX.read_bytes()),'counts':dict(stats),'concepts':list(concepts.values()),'sources':lex['sources'],'files':[]}
    result['files'].append(pack_json(out/'expansion.json.gz',rows))
    result['files'].append(pack_json(out/'frequency-audit.json.gz',freq))
    (out/'expansion-manifest.json').write_bytes(canonical_json(result))
    print(json.dumps(dict(stats),indent=2))

def read_overlay(out):
    out=Path(out);m,forms=verified_forms(out);e=load(out/'expansion-manifest.json')
    if e['base_manifest_sha256']!=digest((out/'manifest.json').read_bytes()):raise ValueError('base mismatch')
    f=e['files'][0];b=(out/f['name']).read_bytes()
    if digest(b)!=f['sha256']:raise ValueError('overlay digest mismatch')
    return m,forms,e,json.loads(gzip.decompress(b))

def db(out,path):
    m,forms,e,overlay=read_overlay(out)
    m=dict(m,concepts=e['concepts'])
    for i,aa,ss in overlay:forms[i]['analyses'].extend(aa)
    sqlite_build(path,m,forms)
    with sqlite3.connect(path) as c:
        c.executescript("CREATE TABLE additional_analysis(form_id INTEGER, payload TEXT); CREATE TABLE split_candidate(form_id INTEGER, kind TEXT, left_native TEXT, right_native TEXT, left_lemmas TEXT,right_lemmas TEXT,rules TEXT,boundary TEXT); CREATE INDEX split_form ON split_candidate(form_id); CREATE VIEW split_occurrence AS SELECT s.*,o.work,o.record,o.slice,o.raw_start,o.raw_length FROM split_candidate s JOIN occurrence o USING(form_id) WHERE o.status=0;")
        for i,aa,ss in overlay:
            c.executemany('INSERT INTO additional_analysis VALUES (?,?)',[(i,json.dumps(a,ensure_ascii=False)) for a in aa])
            c.executemany('INSERT INTO split_candidate VALUES (?,?,?,?,?,?,?,?)',[(i,s['kind'],s['left'],s['right'],json.dumps(s['left_lemmas']),json.dumps(s['right_lemmas']),json.dumps(s['rules']),s['boundary']) for s in ss])
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--panini');p.add_argument('--out',type=Path,default=OUT);p.add_argument('--sqlite');a=p.parse_args()
    if a.panini:build(a.panini,a.out)
    if a.sqlite:db(a.out,a.sqlite)
