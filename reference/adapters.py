"""Provisional VARNA adapters: explicit formats, exact Archive recovery, strict target checks.
No transliteration dependency. Unicode is used only in this module.
"""
from dataclasses import dataclass
from hashlib import sha256
from functools import lru_cache
from base64 import b64encode,b64decode
import json, re, unicodedata as U
from .codec import Document, Feature, TLV, encode, decode, candidate, ambiguity, CodecError, Limits

REVISION='adapter-rc3'
PREVIOUS_REVISION='adapter-rc2'
LEGACY_REVISION='adapter-rc1'
NO_SCHOOL=128
V=set(range(25,39))
C=set(range(25))|set(range(39,47))|{51,52}
names='KA KHA GA GHA NGA CA CHA JA JHA NYA TTA TTHA DDA DDHA NNA TA THA DA DHA NA PA PHA BA BHA MA'.split()
vnames='A AA I II U UU VOCALIC_R VOCALIC_RR VOCALIC_L VOCALIC_LL E AI O AU'.split()
semis='YA RA LA VA SHA SSA SA HA'.split()
scripts={'devanagari':'DEVANAGARI','bengali':'BENGALI','gujarati':'GUJARATI','gurmukhi':'GURMUKHI','odia':'ORIYA','telugu':'TELUGU','kannada':'KANNADA','malayalam':'MALAYALAM','tamil':'TAMIL','grantha':'GRANTHA','sharada':'SHARADA','brahmi':'BRAHMI','siddham':'SIDDHAM','nandinagari':'NANDINAGARI','newa':'NEWA','tirhuta':'TIRHUTA'}

def nfd(s): return U.normalize('NFD',s)
def lookup(p,s):
    try: return U.lookup(p+' '+s.replace('_',' '))
    except KeyError: return ''
def table(cons,vowels,other,sep=' '):
    return {i:x for i,x in zip(list(range(39))+list(range(39,53)),cons.split(sep)+vowels.split(sep)+other.split(sep)) if x!='-'}
# Explicit numerical tables; '-' means unavailable, not a transliteration alias.
roman={
'iast':table('k kh g gh ṅ c ch j jh ñ ṭ ṭh ḍ ḍh ṇ t th d dh n p ph b bh m','a ā i ī u ū ṛ ṝ ḷ ḹ e ai o au','y r l v ś ṣ s h ṃ ḥ - - ḻ ḻh'),
'iso15919':table('k kh g gh ṅ c ch j jh ñ ṭ ṭh ḍ ḍh ṇ t th d dh n p ph b bh m','a ā i ī u ū r̥ r̥̄ l̥ l̥̄ ē ai ō au','y r l v ś ṣ s h ṁ ḥ - - ḷ ḷh'),
'itrans':table('k kh g gh ~N ch Ch j jh ~n T Th D Dh N t th d dh n p ph b bh m','a A i I u U RRi RRI LLi LLI e ai o au','y r l v sh Sh s h M H - - L -'),
'hk':table('k kh g gh G c ch j jh J T Th D Dh N t th d dh n p ph b bh m','a A i I u U R RR lR lRR e ai o au','y r l v z S s h M H - - L -'),
'slp1':table('k K g G N c C j J Y w W q Q R t T d D n p P b B m','a A i I u U f F x X e E o O','y r l v S z s h M H Z V L |'),
'wx':table('k K g G f c C j J F t T d D N w W x X n p P b B m','a A i I u U q Q L - e E o O','y r l v S R s h M H - - - -'),
'velthuis':table('k kh g gh "n c ch j jh ~n .t .th .d .dh .n t th d dh n p ph b bh m','a aa i ii u uu .r .rr .l .ll e ai o au','y r l v "s .s s h .m .h - - L -'),
'ipa':table('k kʰ ɡ ɡʱ ŋ t͡ɕ t͡ɕʰ d͡ʑ d͡ʑʱ ɲ ʈ ʈʰ ɖ ɖʱ ɳ t̪ t̪ʰ d̪ d̪ʱ n̪ p pʰ b bʱ m','ɐ aː i iː u uː r̩ r̩ː l̩ l̩ː eː aɪ oː aʊ','j r l ʋ ɕ ʂ s ɦ - - - - ɭ ɭʱ')}
# Exact Appendix D basic SLP2 numerical subset, transported as explicit hex units.
slp2_bases={
**dict(zip(range(25),[0x480,0x483,0x486,0x489,0x48c,0x48e,0x491,0x494,0x497,0x49a,0x49c,0x49f,0x4a2,0x4a6,0x4aa,0x4ac,0x4af,0x4b2,0x4b5,0x4b8,0x4ba,0x4bd,0x4c0,0x4c3,0x4c6])),
**dict(zip(range(25,39),[0x000,0x030,0x080,0x0b0,0x100,0x130,0x180,0x1b0,0x200,0x230,0x298,0x300,0x398,0x400])),
39:0x4c8,40:0x4cd,41:0x4ce,42:0x4d1,43:0x4d6,44:0x4d7,45:0x4d8,46:0x4d9,47:0x4e3,48:0x4db,49:0x4e1,50:0x4e2,51:0x4a5,52:0x4a9}
# Basic values checked against Appendix D, pp. 207–214.
FORMATS=tuple(roman)+('slp2',)+tuple(scripts)
ALIASES={'harvard-kyoto':'hk','iso':'iso15919','oriya':'odia','slp2-hex':'slp2'}
def fmt(f):
    f=ALIASES.get(f.lower(),f.lower())
    if f not in FORMATS: raise ValueError('unsupported format: '+f)
    return f
@dataclass(frozen=True)
class Script:
    cons:dict; independent:dict; dependent:dict; signs:dict; virama:str; nasal:str; ambiguous:dict

@lru_cache(maxsize=None)
def script(f):
    p=scripts[f]
    cons={i:lookup(p,'LETTER '+k) for i,k in enumerate(names)}
    cons.update({39+i:lookup(p,'LETTER '+k) for i,k in enumerate(semis)})
    cons[51]=lookup(p,'LETTER LLA')
    iv={25+i:lookup(p,'LETTER '+k) for i,k in enumerate(vnames)}
    dv={25+i:lookup(p,'VOWEL SIGN '+k) for i,k in enumerate(vnames) if i}
    # E/O are long Sanskrit vowels. Southern letters EE/OO where available.
    for token,key in ((35,'EE'),(37,'OO')):
        if lookup(p,'LETTER '+key): iv[token]=lookup(p,'LETTER '+key)
        if lookup(p,'VOWEL SIGN '+key): dv[token]=lookup(p,'VOWEL SIGN '+key)
    signs={47:lookup(p,'SIGN ANUSVARA'),48:lookup(p,'SIGN VISARGA'),55:lookup(p,'SIGN AVAGRAHA')}
    if f=='devanagari': signs.update({49:'ᳵ',50:'ᳶ'})
    if f=='kannada': signs.update({49:'ೱ',50:'ೲ'})
    if f=='brahmi': signs[55]=''
    if f=='tamil': signs[48]='' # aytam does not prove Sanskrit visarga
    if f=='gurmukhi': signs[47]='' # bindi/tippi are underspecified
    vir=lookup(p,'SIGN VIRAMA') or ('𑁆' if f=='brahmi' else '')
    nasal=lookup(p,'SIGN CANDRABINDU')
    # Tamil stop letters collapse multiple Sanskrit contrasts.
    amb={}
    if f=='tamil':
        for i in (0,5,10,15,20):
            if cons.get(i): amb[nfd(cons[i])]=tuple(range(i,i+4))
        # Tamil CA can also represent a sibilant; do not assert exhaustive reading.
    return Script({i:nfd(x) for i,x in cons.items() if x},
        {i:nfd(x) for i,x in iv.items() if x},{i:nfd(x) for i,x in dv.items() if x},
        {i:nfd(x) for i,x in signs.items() if x},nfd(vir),nfd(nasal),amb)
def invert(m): return {v:k for k,v in m.items()}
def prefixes(m): return sorted(m,key=lambda x:(-len(x),x))
def match(text,i,m,keys):
    return next(((m[k],len(k)) for k in keys if text.startswith(k,i)),None)
def charspans(raw):
    """NFD per combining cluster and byte mapping to the original cluster."""
    text=raw.decode('utf-8'); chunks=[]; start=0; byte=0
    for ch in text:
        end=byte+len(ch.encode())
        if not chunks or U.combining(ch)==0:
            chunks.append([ch,byte,end])
        else: chunks[-1][0]+=ch; chunks[-1][2]=end
        byte=end
    return ''.join(nfd(x[0]) for x in chunks),[(a,b) for x,a,b in chunks for _ in nfd(x)]
def err(msg,status=15): raise CodecError(status,12,msg)
def accent_maps(f,notation):
    if f=='slp1': return {'/':(0,1),'\\':(0,2),'^':(0,7),'~':(2,1),'3':(1,3)}
    if notation=='lexical' and f in ('iast','iso15919'):
        return {'\u0301':(0,1),'\u0331':(0,2),'\u0300':(0,7),'\u0303':(2,1)}
    if notation=='rigvedic-bars':
        if f in scripts: return {'॑':(0,3),'॒':(0,2)}
        if f=='itrans': return {"\\'":(0,3),'\\_':(0,2),'.N':(2,1)}
        if f in ('iast','iso15919'): return {'\u032d':(0,3),'\u0331':(0,2),'\u0303':(2,1)}
    return {}
@dataclass(frozen=True)
class Bundle:
    format:str
    notation:str
    wire:bytes
    revision:str=REVISION
    def document(self): return decode(self.wire,require_unique=False)
    def recover(self): return self.document().source
    def to_bytes(self):
        return json.dumps({'revision':self.revision,'unicode_version':U.unidata_version,'format':self.format,'notation':self.notation,'archive_b64':b64encode(self.wire).decode(),'archive_sha256':sha256(self.wire).hexdigest()},sort_keys=True,separators=(',',':')).encode()
    @classmethod
    def from_bytes(cls,raw):
        if len(raw)>24_000_000: raise ValueError('adapter envelope too large')
        o=json.loads(raw); w=b64decode(o['archive_b64'],validate=True)
        if o['revision'] not in (REVISION,PREVIOUS_REVISION,LEGACY_REVISION) or o.get('unicode_version')!=U.unidata_version or sha256(w).hexdigest()!=o['archive_sha256']: raise ValueError('revision or digest mismatch')
        f=fmt(o['format']); note=o['notation']
        if note not in ('unresolved','lexical','rigvedic-bars'): raise ValueError('unknown notation')
        d=decode(w,require_unique=False)
        if d.mode!=1 or d.source is None: raise ValueError('not an archive')
        # Verify deterministic parse, binding metadata to source rather than trusting header labels.
        if ingest(d.source,f,notation=note,profile=d.profile,_revision=o['revision']).wire!=w: raise ValueError('archive does not match pinned adapter parsing')
        return cls(f,note,w,o['revision'])

def ingest(raw,source_format,*,notation='unresolved',profile=NO_SCHOOL,_revision=REVISION):
    if _revision not in (REVISION,PREVIOUS_REVISION,LEGACY_REVISION): raise ValueError('unknown adapter revision')
    f=fmt(source_format)
    if notation not in ('unresolved','lexical','rigvedic-bars'): raise ValueError('unknown notation')
    if isinstance(raw,str): raw=raw.encode('utf-8')
    if len(raw)>1_000_000: err('adapter source exceeds provisional 1 MB limit',22)
    toks=[]; fields={}; extra={}; maps=[]; last_v=None
    def add(t,a,b):
        nonlocal last_v
        i=len(toks); toks.append(t)
        if t in V: last_v=i
        elif t not in (47,48,49,50): last_v=None
        if t==57: maps.append((i,1,a,b-a))
        return i
    def opaque(a,b,cause=None,readings=()):
        i=add(57,a,b)
        if cause:
            cs=sorted(set(candidate(0,tuple(x)) for x in readings),key=lambda z: z[1:])
            # every candidate here is tiny: length prefix fits one byte
            extra[i]=[ambiguity(cause,1,1,cs)]
        return i
    try: s, spans=charspans(raw)
    except UnicodeDecodeError:
        if raw: opaque(0,len(raw))
        doc=Document(tuple(toks),mode=1,profile=profile,source=raw,source_map=tuple(maps))
        return Bundle(f,notation,encode(doc),_revision)
    def rng(i,j): return (min(a for a,b in spans[i:j]),max(b for a,b in spans[i:j]))
    def emit(t,i,j): return add(t,*rng(i,j))
    def unknown(i,j,cause=None,reads=()): return opaque(*rng(i,j),cause,reads)
    def attach(idx,bit,val,i,j):
        if idx is None or (bit==2 and toks[idx] not in V|{39,41,42}) or (bit!=2 and toks[idx] not in V) or bit in fields.get(idx,{}):
            unknown(i,j,2); return
        fields.setdefault(idx,{})[bit]=val
        if bit==1 and toks[idx] in (26,28,30,32,34): toks[idx]-=1
    if f=='slp2':
        inv=invert(slp2_bases); vv={}
        for t,base in slp2_bases.items():
            if t in V:
                for a in range(8): vv[base+a]=(t,a)
        for m in re.finditer(r'\S+',s):
            a,b=m.span(); word=m.group()
            try: code=int(word,16) if re.fullmatch(r'[0-9A-Fa-f]{3}',word) else -1
            except ValueError: code=-1
            if code in vv:
                t,bits=vv[code]; idx=emit(t,a,b)
                if bits>>1: fields.setdefault(idx,{})[0]={1:1,2:2,3:7}[bits>>1]
                if bits&1: fields.setdefault(idx,{})[2]=1
            elif code in inv: emit(inv[code],a,b)
            else: unknown(a,b,2 if code>=0 else None)
    else:
        sc=script(f) if f in scripts else None
        if sc:
            base=invert(sc.cons)|invert(sc.independent)|invert(sc.signs)
            dep=invert(sc.dependent); dkeys=prefixes(dep)
            am=accent_maps(f,notation)
            if sc.nasal: am[sc.nasal]=(2,1)
        else:
            base={nfd(v):k for k,v in roman[f].items()}
            if f=='itrans': base.update({'aa':26,'ii':28,'uu':30,'R^i':31,'R^I':32,'L^i':33,'L^I':34,'w':42})
            if f=='iast': base['m\u0307']=47
            if f in ('itrans','velthuis'): base['.a']=55
            elif f!='ipa': base["'"]=55
            am=accent_maps(f,notation)
            if f=='itrans': am['.N']=(2,1)
            if f=='iast': am['~']=(2,1)
            if f=='hk': am['~']=(2,1)
            if f=='wx': am['z']=(2,1)
            if f=='velthuis': am['~m']=(2,1)
        keys=prefixes(base); akeys=prefixes(am)
        i=0
        while i<len(s):
            ch=s[i]
            if ch.isspace():
                j=i+1
                while j<len(s) and s[j].isspace(): j+=1
                emit(54,i,j); i=j; continue
            # Danda distinctions live in raw archive, boundary stream normalizes.
            punct=next((x for x in ('॥','।','||','|','..','.') if s.startswith(x,i) and (x in ('॥','।') or (f in ('slp1','wx') and x in ('.','..')) or (f in ('hk','itrans','velthuis','iast','iso15919') and x in ('|','||')))),None)
            if punct: emit(56,i,i+len(punct)); i+=len(punct); continue
            # Prefer base spelling over accent prefix (e.g. ITRANS ~n).
            hit=match(s,i,base,keys)
            inside=[]
            # Canonical combining order may place accent before the vowel's macron.
            # Match longer vowel spellings across internal accent codepoints only.
            if not sc and f in ('iast','iso15919'):
                for key in keys:
                    if base[key] not in V: continue
                    k=i; embedded=[]; good=True
                    for expected in key:
                        while k<len(s) and s[k]!=expected and k>i and s[k] in am and U.combining(s[k]):
                            embedded.append((am[s[k]],k)); k+=1
                        if k>=len(s) or s[k]!=expected: good=False; break
                        k+=1
                    if good and (hit is None or k-i>hit[1]):
                        hit=(base[key],k-i); inside=embedded
                        break
            if hit:
                t,width=hit; j=i+width
                if sc and t in C:
                    vowel=25; end=j
                    if sc.virama and s.startswith(sc.virama,j): vowel=None; end=j+len(sc.virama)
                    else:
                        dh=match(s,j,dep,dkeys)
                        if dh: vowel,w=dh; end=j+w
                        elif _revision!=LEGACY_REVISION and j<len(s) and 'VOWEL SIGN' in U.name(s[j],''):
                            # A written but unsupported dependent vowel is not inherent a.
                            end=j+1
                            while end<len(s) and 'VOWEL SIGN' in U.name(s[end],''): end+=1
                            if s[i:j] in sc.ambiguous: unknown(i,end,1)
                            else: emit(t,i,j); unknown(j,end,1)
                            i=end; continue
                    if _revision==REVISION and end<len(s) and (
                        'VOWEL SIGN' in U.name(s[end],'') or
                        (sc.virama and s.startswith(sc.virama,end))
                    ):
                        # Incompatible dependent signs or viramas do not establish a
                        # vowel/absence of vowel. Preserve the entire conflicting
                        # suffix as one barrier; never index the first sign as truth.
                        while end<len(s):
                            if sc.virama and s.startswith(sc.virama,end):
                                end+=len(sc.virama)
                            elif 'VOWEL SIGN' in U.name(s[end],''):
                                end+=1
                            else: break
                        if s[i:j] in sc.ambiguous: unknown(i,end,1)
                        else: emit(t,i,j); unknown(j,end,1)
                        i=end; continue
                    if s[i:j] in sc.ambiguous:
                        readings=[(x,) if vowel is None else (x,vowel) for x in sc.ambiguous[s[i:j]]]
                        unknown(i,end,1,readings); i=end; continue
                    # Nukta changes a consonant, not an independent source segment.
                    if end<len(s) and 'NUKTA' in U.name(s[end],''):
                        unknown(i,end+1,1); i=end+1; continue
                    emit(t,i,j)
                    if vowel is not None: emit(vowel,i,end)
                    i=end; continue
                idx=emit(t,i,j)
                for (bit,val),at in inside: attach(idx,bit,val,at,at+1)
                i=j; continue
            ah=match(s,i,am,akeys)
            if ah:
                (bit,val),w=ah
                # Do not convert tone-contour/length refinements to basic accents.
                if f=='slp1' and i+w<len(s) and s[i+w] in '1236789+#*':
                    j=i+w
                    while j<len(s) and s[j] in '1236789+#*': j+=1
                    unknown(i,j,2); i=j; continue
                idx=last_v if last_v is not None else (len(toks)-1 if toks else None)
                attach(idx,bit,val,i,i+w); i+=w; continue
            # Any unsupported mark, sign, punctuation, digit, joiner or foreign text remains opaque.
            cause=2 if (0x1cd0<=ord(ch)<=0x1cff or 0xa8e0<=ord(ch)<=0xa8ff or ch in '॒॑\u0300\u0301\u0331\u032d' or (f=='slp1' and ch in '1236789+#*')) else None
            if f=='gurmukhi' and ch in ('ਂ','ੰ'): cause=1
            if notation=='rigvedic-bars' and ch.isdecimal(): cause=2
            unknown(i,i+1,cause); i+=1
    if len(maps)>4096: err('adapter opaque span count exceeds provisional limit',22)
    features=tuple(Feature(i,tuple(sorted(fields.get(i,{}).items())),tuple(extra.get(i,()))) for i in sorted(fields.keys()|extra.keys()))
    doc=Document(tuple(toks),features,1,profile,raw,tuple(maps))
    return Bundle(f,notation,encode(doc),_revision)

def signature(doc): return doc.tokens,doc.features
def render(bundle,target_format,*,notation='unresolved'):
    f=fmt(target_format); d=bundle.document()
    if 57 in d.tokens: err('opaque/ambiguous source cannot be rendered strictly',19 if any(t.type==5 for x in d.features for t in x.tlvs) else 15)
    feature={x.index:dict(x.fields) for x in d.features}
    if any(x.tlvs for x in d.features): err('target cannot express extension record')
    if f=='slp2':
        out=[]
        for i,t in enumerate(d.tokens):
            if t not in slp2_bases: err('SLP2 hex subset cannot express token '+str(t))
            fields=feature.get(i,{})
            if set(fields)-{0,2} or (fields and t not in V): err('SLP2 supported accent subset cannot express features')
            a={0:0,1:2,2:4,7:6}.get(fields.get(0,0))
            if a is None: err('unsupported SLP2 accent')
            out.append(f'{slp2_bases[t]+a+fields.get(2,0):03X}')
        result=' '.join(out)
    else:
        sc=script(f) if f in scripts else None
        amap=accent_maps(f,notation)
        if sc and sc.nasal: amap[sc.nasal]=(2,1)
        if f=='itrans': amap['.N']=(2,1)
        if f in ('iast','hk'): amap['~']=(2,1)
        if f=='wx': amap['z']=(2,1)
        if f=='velthuis': amap['~m']=(2,1)
        rev=invert(amap); out=[]; i=0
        def marks(idx):
            fields=feature.get(idx,{})
            chars=[]
            for bit in (1,0,2,3,4,5,6):
                if bit in fields:
                    key=(bit,fields[bit])
                    if key not in rev: err('target lacks feature '+str(key))
                    chars.append(rev[key])
            return ''.join(chars)
        while i<len(d.tokens):
            t=d.tokens[i]
            if t in (54,56):
                out.append(' ' if t==54 else ('.' if f in ('slp1','wx') else '।' if sc or f=='iso15919' else '|')); i+=1; continue
            if sc:
                if t in C:
                    if t not in sc.cons: err('target lacks consonant '+str(t))
                    st=sc.cons[t]; ann=marks(i)
                    if i+1<len(d.tokens) and d.tokens[i+1] in V:
                        v=d.tokens[i+1]
                        if v!=25 and v not in sc.dependent: err('target lacks dependent vowel '+str(v))
                        st+=sc.dependent.get(v,'')+marks(i+1); i+=1
                    else:
                        if not sc.virama: err('target lacks virama')
                        st+=sc.virama
                    out.append(st+ann)
                elif t in V:
                    if t not in sc.independent: err('target lacks independent vowel '+str(t))
                    out.append(sc.independent[t]+marks(i))
                else:
                    if t not in sc.signs: err('target lacks sign '+str(t))
                    out.append(sc.signs[t]+marks(i))
            else:
                if t==55: st='.a' if f in ('itrans','velthuis') else "'"
                else:
                    if t not in roman[f]: err('target lacks token '+str(t))
                    st=roman[f][t]
                out.append(st+marks(i))
            i+=1
        result=U.normalize('NFC',''.join(out))
    # Fail closed for digraph collisions, incompatible feature placement and ambiguous scripts.
    again=ingest(result,f,notation=notation,profile=d.profile).document()
    if signature(d)!=signature(again): err('target reparse differs; use source archive or another target')
    return result

def convert(raw,source_format,target_format,*,source_notation='unresolved',target_notation='unresolved',profile=NO_SCHOOL):
    """Return strict target text plus the complete original archive sidecar.
    On nonrepresentability callers retain the independently obtained ingest bundle.
    """
    b=ingest(raw,source_format,notation=source_notation,profile=profile)
    return render(b,target_format,notation=target_notation),b.to_bytes()

if __name__=='__main__':
    import argparse
    from pathlib import Path
    p=argparse.ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest='command',required=True)
    for op in ('archive','render','recover'):
        q=sub.add_parser(op); q.add_argument('input',type=Path); q.add_argument('output',type=Path)
        if op!='recover':
            q.add_argument('format',choices=FORMATS); q.add_argument('--notation',choices=('unresolved','lexical','rigvedic-bars'),default='unresolved')
    a=p.parse_args()
    try:
        if a.command=='archive': a.output.write_bytes(ingest(a.input.read_bytes(),a.format,notation=a.notation).to_bytes())
        else:
            b=Bundle.from_bytes(a.input.read_bytes())
            a.output.write_bytes(b.recover() if a.command=='recover' else render(b,a.format,notation=a.notation).encode())
    except CodecError as e:
        p.exit(int(e.status),str(e)+'\n')
