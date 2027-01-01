"""VARNA v0.2 reference candidate dialect RC1. Numeric API; no script adapter.
See docs/VARNA_v0.2_Reference_Codec.md. Standard library only.
"""
from dataclasses import dataclass, field
from fractions import Fraction
from hashlib import sha256
from struct import pack, unpack
from enum import IntEnum
from math import gcd

class Status(IntEnum):
    OK=0; BAD_SIGNATURE=1; UNSUPPORTED_VERSION=2; HEADER_CHECKSUM=3
    INVALID_MODE=4; SECTION_BOUNDS=5; NONZERO_PADDING=6; TERMINATOR_RULE=7
    RESERVED_SEGMENT=8; FEATURE_ORDER=9; RESERVED_FEATURE=10; ILLEGAL_ATTACHMENT=11
    NONCANONICAL_PLUTA=12; ARCHIVE_MISMATCH=13; MISSING_PROFILE=14
    LOSSY_TARGET=15; TRUNCATED=16; OVERFLOW=17; MISSING_REQUIRED_FEATURE=18
    AMBIGUOUS_ANALYSIS=19; NONCANONICAL_RECORD=20; UNSUPPORTED_EXTENSION=21
    RESOURCE_LIMIT=22

class CodecError(ValueError):
    def __init__(self, status, level, detail, offset=None, index=None):
        self.status=Status(status); self.level=level; self.detail=detail
        self.offset=offset; self.index=index
        super().__init__(f"{self.status.name} (level {level}): {detail}")
def fail(code, level, detail, offset=None, index=None):
    raise CodecError(code,level,detail,offset,index)
MAX64=2**64-1
MAGIC=b'\xd6VN\x01'
HEADER=52
NAPS={4,9,14,19,24}
VOWELS=set(range(25,39))
LONG_PAIRED={26,28,30,32,34}
PROFILE_IDS={1,2,3,4,11,128} # 128: unresolved school, adapter archive only
ARCHIVE_IDENTITY_ONLY={5,6,7,8,9,10,12}
# Registry scoped to directly inspected clauses; no general acoustic claims.
RULES={1:(4,1,{1},NAPS),2:(4,2,{1},{14,19,24}),4:(11,1,{1},NAPS),5:(11,2,{1},{14,19,24})}
@dataclass(frozen=True)
class Limits:
    tokens:int=1_000_000
    records:int=100_000
    bytes:int=16_000_000
    depth:int=8
    candidates:int=128
    components:int=128
    points:int=4096
@dataclass(frozen=True)
class TLV:
    type:int
    payload:bytes
@dataclass(frozen=True)
class Feature:
    index:int
    fields:tuple=() # ordered (bit number, integer); bit 2 has value 1 and no payload
    tlvs:tuple=()
@dataclass(frozen=True)
class Document:
    tokens:tuple
    features:tuple=()
    mode:int=0 # 0 compute, 1 archive, 2 interchange
    profile:int=0 # 0 unspecified
    source:bytes|None=None
    source_map:tuple=() # (token start, token count, byte start, byte count)

def crc32c(raw):
    c=0xffffffff
    for b in raw:
        c^=b
        for _ in range(8):
            c=(c>>1)^(0x82f63b78 if c&1 else 0)
    return c^0xffffffff

def uleb(n):
    if not isinstance(n,int) or n<0 or n>MAX64: fail(17,4,'ULEB128 uint64 domain')
    b=bytearray()
    while n>=128:
        b.append((n&127)|128); n>>=7
    b.append(n)
    return bytes(b)

class Reader:
    def __init__(self,data,offset=0): self.data=data; self.i=0; self.offset=offset
    @property
    def pos(self): return self.offset+self.i
    def take(self,n):
        if n<0 or n>len(self.data)-self.i: fail(16,8,'bounded field truncated',self.pos)
        p=self.i; self.i+=n; return self.data[p:self.i]
    def byte(self): return self.take(1)[0]
    def uint(self,n): return int.from_bytes(self.take(n),'little')
    def var(self):
        p=self.pos; n=0
        for k in range(10):
            b=self.byte()
            if k==9 and b>1: fail(17,8,'ULEB128 overflow',p)
            n|=(b&127)<<(7*k)
            if b<128:
                if k and b==0: fail(20,8,'overlong ULEB128',p)
                return n
        fail(17,8,'ULEB128 overflow',p)
    def sub(self,n):
        p=self.pos; return Reader(self.take(n),p)
    def done(self):
        if self.i!=len(self.data): fail(20,8,'trailing data in bounded record',self.pos)

def packed_length(n): return 3*(n//4)+(n%4)
def pack_tokens(tokens):
    buf=bytearray(); acc=bits=0
    for t in tokens:
        if not isinstance(t,int) or not 0<=t<=63: fail(8,7,'token outside 6 bits')
        acc=(acc<<6)|t; bits+=6
        if bits>=8:
            bits-=8; buf.append(acc>>bits); acc&=(1<<bits)-1
    if bits: buf.append(acc<<(8-bits))
    return bytes(buf)
def unpack_tokens(raw,n):
    if len(raw)!=packed_length(n): fail(5,5,'packed length mismatch')
    if len(raw) and n%4 and raw[-1]&((1<<(2*(n%4)))-1): fail(6,6,'nonzero pad')
    acc=bits=0; out=[]
    for b in raw:
        acc=(acc<<8)|b; bits+=8
        while bits>=6 and len(out)<n:
            bits-=6; out.append(acc>>bits); acc&=(1<<bits)-1
    return tuple(out)
def primary_checks(tokens,mode):
    if 53 in tokens: fail(7,6,'EOS in framed stream',index=tokens.index(53))
    for i,t in enumerate(tokens):
        if 58<=t<=62 or (t==57 and mode!=1): fail(8,7,'reserved or unavailable primary ID',index=i)

def tlv_bytes(t): return uleb(t.type)+uleb(len(t.payload))+t.payload
def write_records(records,nested=False):
    out=bytearray(uleb(len(records)) if nested else pack('<I',len(records))); prev=-1
    for f in records:
        if f.index<=prev: fail(9,8,'features not strictly increasing')
        out.extend(uleb(f.index if prev<0 else f.index-prev-1)); prev=f.index
        keys=[k for k,v in f.fields]
        if keys!=sorted(set(keys)) or any(k not in range(7) for k in keys): fail(10,10,'invalid field mask')
        mask=sum(1<<k for k in keys)|(0x8000 if f.tlvs else 0)
        out.extend(pack('<H',mask))
        for k,v in f.fields:
            if k==2:
                if v!=1: fail(20,10,'nasal presence bit value must be 1')
                continue
            size=2 if k==6 else 1
            if not isinstance(v,int) or not 0<=v<1<<(8*size): fail(17,8,'fixed field overflow')
            out.extend(v.to_bytes(size,'little'))
        if f.tlvs:
            block=b''.join(tlv_bytes(t) for t in f.tlvs)
            out.extend(uleb(len(block))); out.extend(block)
    return bytes(out)

@dataclass
class Parsed:
    tokens:tuple
    features:tuple
    positions:tuple
    children:list=field(default_factory=list)
    semantics:list=field(default_factory=list)
    profile:int=0

# Parse complete bounded records before collecting later semantic faults.
# A reserved fixed-size mask field has no known framing: stop at discovery.
def read_records(r,tokens,mode,lim,depth=0,nested=False,profile=0,budget=None):
    # Limits are cumulative across the entire ambiguity tree, not per node.
    if budget is None: budget=[lim.tokens-len(tokens),lim.records,lim.records]
    if depth>lim.depth: fail(22,8,'nesting depth exceeded',r.pos)
    count=r.var() if nested else r.uint(4)
    if count>budget[1]: fail(22,8,'cumulative feature count exceeds limit',r.pos)
    budget[1]-=count
    if count>len(tokens): fail(9,8,'too many records for token count',r.pos)
    records=[]; positions=[]; parsed=Parsed(tokens,(),(),profile=profile); prev=-1
    for _ in range(count):
        pos=r.pos; delta=r.var()
        if prev>=0 and delta>MAX64-prev-1: fail(17,8,'index overflow',pos)
        idx=delta if prev<0 else prev+1+delta
        if idx>=len(tokens): fail(9,8,'feature index out of bounds',pos,idx)
        prev=idx; mask=r.uint(2)
        if mask&0x7f80: fail(10,10,'reserved fixed feature bits; cannot frame',pos,idx)
        fields=tuple((k,1 if k==2 else r.uint(2 if k==6 else 1)) for k in range(7) if mask&(1<<k))
        tlvs=[]; info=[]
        if mask&0x8000:
            block=r.sub(r.var())
            if not len(block.data): parsed.semantics.append((idx,pos,'empty_block',None))
            while block.i<len(block.data):
                tpos=block.pos; typ=block.var(); payload=block.sub(block.var())
                data=payload.data
                if not budget[2]: fail(22,8,'cumulative TLV count exceeds limit',tpos)
                budget[2]-=1
                value=parse_payload(typ,payload,parsed,idx,mode,lim,depth,budget)
                info.append((idx,tpos,typ,value)); tlvs.append(TLV(typ,data))
                if len(tlvs)>lim.records: fail(22,8,'TLV count exceeds limit',tpos)
        records.append(Feature(idx,fields,tuple(tlvs))); positions.append(pos)
        parsed.semantics.extend(info)
    parsed.features=tuple(records); parsed.positions=tuple(positions)
    return parsed

def parse_payload(typ,r,parsed,idx,mode,lim,depth,budget):
    if typ==11:
        v=(r.byte(),r.byte(),r.byte(),r.var(),r.var(),r.var(),r.byte())
    elif typ==13:
        v=(r.byte(),r.byte(),r.take(r.var()))
    elif typ==15:
        v=(r.byte(),r.byte())
    elif typ==3:
        k,rel,flags=r.byte(),r.byte(),r.byte()
        p,q=r.var(),r.var(); scope=r.byte(); c=r.var()
        if c>lim.components: fail(22,8,'component count exceeds limit',r.pos)
        v=(k,rel,flags,p,q,scope,tuple((r.byte(),r.var(),r.var()) for _ in range(c)))
    elif typ==7:
        prof=r.var(); k=r.var()
        if k>lim.points: fail(22,8,'pitch point count exceeds limit',r.pos)
        v=(prof,tuple((int.from_bytes(r.take(1),'big',signed=True),r.byte()) for _ in range(k)))
    elif typ==5:
        cause,span,policy,m=r.byte(),r.var(),r.byte(),r.var()
        if m>lim.candidates: fail(22,8,'candidate count exceeds limit',r.pos)
        if depth>=lim.depth: fail(22,8,'nesting depth exceeded',r.pos)
        bodies=[]
        for _ in range(m):
            c=r.sub(r.var()); bodies.append(c.data)
            prof,n=c.var(),c.var()
            if n>budget[0]: fail(22,8,'cumulative token count exceeds limit',c.pos)
            budget[0]-=n
            tokens=unpack_tokens(c.take(packed_length(n)),n)
            primary_checks(tokens,mode)
            child=read_records(c,tokens,mode,lim,depth+1,True,prof,budget); c.done()
            parsed.children.append(child)
        v=(cause,span,policy,bodies)
    else:
        return None
    r.done(); return v

def semantic_checks(root,mode,source_map,require_unique,target_features,active_profile):
    errors=[]
    def err(code,level,detail,pos=None,idx=None):
        e=CodecError(code,level,detail,pos,idx)
        key=lambda x:(x.level,x.offset if x.offset is not None else 0,x.index if x.index is not None else -1)
        if not errors or key(e)<key(errors[0]): errors[:]=[e]
    # Sort even malformed input so missing-map precedence stays deterministic.
    intervals=sorted((a,a+n) for a,n,_,_ in source_map if n)
    def check(p,nested=False):
        cursor=0; covered_until=0
        fmap={f.index:f for f in p.features}
        prof=p.profile if nested else active_profile
        if prof and ((prof not in PROFILE_IDS and not (mode==1 and not nested and prof in ARCHIVE_IDENTITY_ONLY)) or (prof==128 and (mode!=1 or nested))): err(14,11,'unknown or inapplicable profile')
        for i,t in enumerate(p.tokens):
            f=fmap.get(i); d=dict(f.fields) if f else {}
            if t==63:
                if 6 not in d: err(18,9,'escape requires extended ID',idx=i)
                elif d[6] not in (1,2): err(21,9,'unsupported extended ID',idx=i)
                else:
                    # Cannot reconstruct surface->base map in RC1; fail closed.
                    err(18,9,'surface mapping not supported; use base + TLV11',idx=i)
            elif 6 in d: err(11,9,'extended ID on native segment',idx=i)
            if not nested:
                while cursor<len(intervals) and intervals[cursor][0]<=i:
                    covered_until=max(covered_until,intervals[cursor][1]); cursor+=1
            if t==57 and (nested or i>=covered_until):
                err(18,9,'opaque token requires archive source map',idx=i)
        for f,pos in zip(p.features,p.positions):
            t=p.tokens[f.index]; d=dict(f.fields)
            if not d and not f.tlvs: err(20,10,'empty feature record',pos,f.index)
            if any(k in d for k in (0,1,2,3,4,5)) and t>=53: err(11,9,'phonetic feature on structural token',pos,f.index)
            if any(k in d for k in (0,1,3,5)) and t not in VOWELS: err(11,9,'vowel feature on nonvowel',pos,f.index)
            if 2 in d and t not in VOWELS|{39,41,42}: err(11,9,'nasalization attachment not supported',pos,f.index)
            if 0 in d and (d[0]>11 or (d[0]>>2 and d[0]&3!=3)): err(10,10,'reserved svara class/subtype',pos,f.index)
            if 1 in d:
                if t in LONG_PAIRED or d[1]<3: err(12,10,'pluta must use short paired base and >=3 mora',pos,f.index)
            for bit,allowed in ((3,{1,2}),(4,{1}),(5,{0,1,2,3})):
                if bit in d and d[bit] not in allowed: err(10,10,'reserved simple field',pos,f.index)
            keys=[(t.type,t.payload) for t in f.tlvs]
            if keys!=sorted(set(keys)): err(20,10,'TLVs not canonical or duplicate',pos,f.index)
            if target_features is not None:
                if any(('bit',k) not in target_features for k in d) or any(('tlv',x.type) not in target_features for x in f.tlvs):
                    err(15,12,'target cannot represent feature',pos,f.index)
        origins_by_index={}; accent_counts={}; nasal_events=set(); timing_events=set(); inherent_durations={}
        for idx,pos,typ,v in p.semantics:
            if typ==13: origins_by_index.setdefault(idx,[]).append(v)
            elif typ==15: accent_counts[idx]=accent_counts.get(idx,0)+1
        for idx,pos,typ,v in p.semantics:
            t=p.tokens[idx]; f=fmap[idx]
            if typ=='empty_block': err(20,10,'empty TLV block',pos,idx); continue
            if typ==0: err(10,10,'type zero reserved',pos,idx); continue
            if typ not in (3,5,7,11,13,15):
                if typ&1: err(21,9,'unsupported mandatory TLV',pos,idx)
                continue
            if typ==11:
                k,rel,s,delta,authority,rule,prov=v
                if k not in (1,2) or rel>3 or prov>2: err(10,10,'reserved nasal field',pos,idx); continue
                identity=(idx,k,rel,authority,rule)
                if identity in nasal_events: err(20,10,'duplicate nasal event regardless of provenance',pos,idx)
                nasal_events.add(identity)
                if (k==1 and (s>24 or s%5==4)) or (k==2 and s!=46) or s!=t:
                    err(11,9,'invalid nasal origin',pos,idx)
                if not delta or delta>=len(p.tokens)-idx or (delta<len(p.tokens)-idx and p.tokens[idx+delta] not in NAPS):
                    err(11,9,'following nasal index invalid',pos,idx)
                if delta!=1: err(11,9,'nonadjacent nasal not audited',pos,idx)
                origins=origins_by_index.get(idx,())
                if len(origins)==1 and k==1 and prov==1:
                    origin,flags,_=origins[0]
                    if origin==2 and authority==1:
                        err(11,9,'spirant-derived stop excluded for Shakala',pos,idx)
                    if rel==3 and authority in (2,3):
                        if origin==2 or flags&2 or not flags&1 or not idx or p.tokens[idx-1] not in VOWELS:
                            err(11,9,'doubling antecedent not established',pos,idx)
                if authority==2 and k==2: err(11,9,'Madhyandina inventory exclusion VP VIII.35',pos,idx)
                elif not authority or authority not in PROFILE_IDS or (prof and prof!=authority):
                    err(14,11,'missing, unknown or mismatched authority profile',pos,idx)
                elif rule not in RULES or RULES[rule][:2]!=(authority,k):
                    err(14,11,'positive rule not established for profile',pos,idx)
                else:
                    _,_,relations,nasals=RULES[rule]
                    if rel not in relations or (0<delta<len(p.tokens)-idx and p.tokens[idx+delta] not in nasals):
                        err(11,9,'rule does not authorize relation or nasal',pos,idx)
            elif typ==13:
                origin,flags,citation=v
                if origin>2 or flags&~3: err(10,10,'reserved origin class or flag',pos,idx)
                if t>24 or t%5==4: err(11,9,'origin anchor not oral stop',pos,idx)
                if len(origins_by_index.get(idx,()))!=1: err(20,10,'multiple origin records',pos,idx)
                if origin!=1 and flags&1: err(20,10,'doubling assertion requires primary origin',pos,idx)
                try: citation.decode('utf-8')
                except UnicodeDecodeError: err(20,10,'citation is not UTF-8',pos,idx)
                if flags and (prof not in PROFILE_IDS or prof==128): err(14,11,'derivation flags require asserted supported school',pos,idx)
            elif typ==15:
                mark,recitation=v
                if mark>4 or recitation>2: err(10,10,'reserved accent-state value',pos,idx)
                if t not in VOWELS: err(11,9,'accent-state anchor not vowel',pos,idx)
                if accent_counts.get(idx,0)!=1: err(20,10,'multiple accent-state records',pos,idx)
                svara=dict(f.fields).get(0,0)
                if (mark==4 and not svara) or (mark in (1,2,3) and svara):
                    err(20,10,'accent-state contradicts lexical svara',pos,idx)
            elif typ==3:
                k,rel,flags,num,den,scope,parts=v
                if k not in (1,2) or rel>2 or flags&0xc0 or ((flags>>2)&7)>5 or scope>1 or any(region not in (1,2,3,4) for region,_,_ in parts):
                    err(10,10,'reserved timing field',pos,idx)
                identity=(idx,k,rel)
                if identity in timing_events: err(20,10,'multiple timing assertions for one event',pos,idx)
                timing_events.add(identity)
                if rel==0 and den:
                    if idx in inherent_durations and inherent_durations[idx]!=Fraction(num,den):
                        err(20,10,'conflicting inherent durations',pos,idx)
                    inherent_durations[idx]=Fraction(num,den)
                pairs=[(num,den)]+[(a,b) for _,a,b in parts]
                if any(max(a,b)>2**32-1 for a,b in pairs): err(17,8,'rational uint32 overflow',pos,idx)
                elif any(not a or not b or gcd(a,b)!=1 for a,b in pairs): err(20,10,'rational not positive reduced',pos,idx)
                elif parts and sum((Fraction(a,b) for _,a,b in parts),Fraction())!=Fraction(num,den):
                    err(20,10,'component sum mismatch',pos,idx)
                if k==2 and not flags&0x20 and not any(x.type==5 for x in f.tlvs): err(18,9,'ranga nasal assertion missing',pos,idx)
                if t>=53 or (rel==1 and idx+1>=len(p.tokens)): err(11,9,'invalid timing anchor',pos,idx)
                if 1 in dict(f.fields) and rel==0 and den and Fraction(num,den)!=dict(f.fields)[1]:
                    err(20,10,'conflicting duration representations',pos,idx)
            elif typ==5:
                cause,span,policy,bodies=v
                if cause not in range(1,6) or policy>1: err(10,10,'reserved ambiguity field',pos,idx)
                if not span or span>len(p.tokens)-idx or len(bodies)==1 or bodies!=sorted(set(bodies)):
                    err(20,10,'invalid span or candidate ordering/count',pos,idx)
                if policy==1 and require_unique: err(19,12,'blocking unresolved analysis',pos,idx)
            elif typ==7:
                pp,points=v
                if not points: err(20,10,'empty contour',pos,idx)
                if any(m>3 for _,m in points): err(10,10,'reserved pitch movement',pos,idx)
                # Named rank is separately registered; no Kauthuma assumptions.
                if pp not in (*range(1,9),127,129): err(21,9,'unknown pitch profile',pos,idx)
                elif pp==129:
                    # Textual label inventory only, not a śākhā or acoustic map.
                    if any(not 0<=s<=6 or m!=0 for s,m in points): err(11,9,'named rank/movement outside textual inventory',pos,idx)
                elif pp!=127: err(14,11,'pitch scale not audited/registered',pos,idx)
                elif any(not -2<=s<=2 for s,_ in points): err(11,9,'step outside synthetic scale',pos,idx)
                if t not in VOWELS: err(11,9,'pitch anchor not vowel',pos,idx)
                if 5 in dict(f.fields): err(20,10,'simple pitch and contour simultaneously',pos,idx)
        for child in p.children: check(child,True)
    check(root)
    # Source-map integrity is treated by the caller in stage 11.
    return errors

def encode_unchecked(doc):
    """Construct bytes for fixtures; public encode() validates before returning."""
    base=pack_tokens(doc.tokens)
    feat=write_records(doc.features) if doc.features else b''
    prof=uleb(doc.profile) if doc.profile else b''
    source=b''
    if doc.source is not None:
        source=uleb(len(doc.source))+doc.source+sha256(doc.source).digest()+uleb(len(doc.source_map))
        for m in doc.source_map: source+=b''.join(uleb(x) for x in m)
    at=HEADER+len(base); offsets=[]
    for section in (feat,prof,source):
        offsets.append(at if section else 0); at+=len(section)
    flags=doc.mode|(4 if feat else 0)|(8 if prof else 0)|(16 if source else 0)
    h=pack('<4sBBHQQQQQ',MAGIC,0,2,flags,len(doc.tokens),52,*offsets)
    return h+pack('<I',crc32c(h))+base+feat+prof+source

def decode(raw,*,limits=Limits(),require_unique=None,target_features=None):
    if not isinstance(raw,bytes): raw=bytes(raw)
    if len(raw)<HEADER: fail(16,1,'short header')
    magic,major,minor,flags,n,bo,fo,po,so,crc=unpack('<4sBBHQQQQQI',raw[:HEADER])
    if magic!=MAGIC: fail(1,1,'bad signature',0)
    if (major,minor)!=(0,2): fail(2,1,'unsupported revision',4)
    if crc32c(raw[:48])!=crc: fail(3,2,'header CRC-32C mismatch',48)
    mode=flags&3
    if mode==3 or flags&~31 or bool(flags&4)!=bool(fo) or bool(flags&8)!=bool(po) or bool(flags&16)!=bool(so) or (mode==1)!=bool(so):
        fail(4,3,'mode or flag/offset mismatch',6)
    need=packed_length(n)
    if need>MAX64-HEADER: fail(17,4,'base offset arithmetic overflow',8)
    if n>limits.tokens or len(raw)>limits.bytes: fail(22,4,'container limits',8)
    offsets=[bo]+[x for x in (fo,po,so) if x]+[len(raw)]
    if bo!=HEADER or offsets!=sorted(offsets) or any(x>len(raw) or x<HEADER for x in offsets) or offsets[1]!=HEADER+need:
        fail(5,5,'invalid offsets or base extent',16)
    # Empty base allowed. Every indicated later section must be nonempty.
    if any(a>=b for a,b in zip(offsets[1:],offsets[2:])): fail(5,5,'empty/overlapping optional section')
    tokens=unpack_tokens(raw[HEADER:HEADER+need],n); primary_checks(tokens,mode)
    def section(off):
        end=min(x for x in (fo,po,so,len(raw)) if x>off)
        return Reader(raw[off:end],off)
    p=Parsed(tokens,(),())
    if fo:
        r=section(fo); p=read_records(r,tokens,mode,limits); r.done()
        if not p.features: fail(20,8,'empty feature section',fo)
    profile=0
    if po:
        r=section(po); profile=r.var(); r.done()
        if not profile: fail(20,8,'explicit zero profile',po)
    source=None; maps=(); integrity=[]
    if so:
        r=section(so); size=r.var()
        if size>limits.bytes: fail(22,8,'source exceeds limit',r.pos)
        source=r.take(size); digest=r.take(32); count=r.var()
        if count>limits.records: fail(22,8,'source map exceeds limit',r.pos)
        maps=tuple(tuple(r.var() for _ in range(4)) for _ in range(count)); r.done()
        if digest!=sha256(source).digest(): integrity.append(CodecError(13,11,'source digest mismatch',so))
        if maps!=tuple(sorted(set(maps))) or any(a>n or not b or b>n-a or c>size or d==0 or d>size-c for a,b,c,d in maps) or any(a+b>x or c>z for (a,b,c,d),(x,y,z,w) in zip(maps,maps[1:])):
            integrity.append(CodecError(13,11,'invalid source mapping',so))
    if mode in (1,2) and not profile: integrity.append(CodecError(14,11,'profile required by mode',po or 48))
    unique=(mode==0) if require_unique is None else require_unique
    errors=semantic_checks(p,mode,maps,unique,target_features,profile)+integrity
    if errors: raise min(errors,key=lambda e:(e.level,e.offset if e.offset is not None else 0,e.index if e.index is not None else -1))
    return Document(tokens,p.features,mode,profile,source,maps)

def encode(doc,*,limits=Limits()):
    if len(doc.tokens)>limits.tokens or len(doc.features)>limits.records or len(doc.source_map)>limits.records or (doc.source is not None and len(doc.source)>limits.bytes):
        fail(22,4,'encoder resource limits')
    if sum(len(f.tlvs) for f in doc.features)>limits.records:
        fail(22,8,'encoder cumulative TLV count')
    if sum(len(t.payload) for f in doc.features for t in f.tlvs)>limits.bytes:
        fail(22,4,'encoder cumulative TLV bytes')
    if doc.source_map and doc.source is None: fail(4,3,'source map requires source')
    raw=encode_unchecked(doc)
    # An unresolved analysis can be encoded/preserved; uniqueness is a decode policy.
    decoded=decode(raw,limits=limits,require_unique=False)
    if decoded!=doc: fail(20,10,'noncanonical document shape')
    return raw

def validate(raw,**kw):
    try: decode(raw,**kw); return Status.OK
    except CodecError as e: return e.status

def nasal_tlv(kind,relation,origin,delta,profile,rule,provenance):
    return TLV(11,bytes((kind,relation,origin))+uleb(delta)+uleb(profile)+uleb(rule)+bytes((provenance,)))
def origin_tlv(origin, flags=0, citation=''):
    raw=citation.encode('utf-8')
    return TLV(13,bytes((origin,flags))+uleb(len(raw))+raw)
def accent_state_tlv(mark,recitation=0):
    return TLV(15,bytes((mark,recitation)))
def yama_coordinates(s):
    if not isinstance(s,int) or not 0<=s<=24 or s%5==4: fail(11,9,'not an oral stop')
    return s//5,s%5+1

def candidate(profile,tokens,features=()):
    body=uleb(profile)+uleb(len(tokens))+pack_tokens(tokens)+write_records(features,True)
    return uleb(len(body))+body
def ambiguity(cause,span,policy,candidates):
    return TLV(5,bytes((cause,))+uleb(span)+bytes((policy,))+uleb(len(candidates))+b''.join(candidates))

def encode_standalone(tokens):
    primary_checks(tokens,0)
    if 63 in tokens: fail(18,9,'standalone escape lacks metadata')
    return pack_tokens((*tokens,53))
def decode_standalone(raw,limits=Limits()):
    if len(raw)>limits.bytes: fail(22,4,'standalone size limit')
    acc=bits=0; out=[]
    for j,b in enumerate(raw):
        acc=(acc<<8)|b; bits+=8
        while bits>=6:
            bits-=6; t=acc>>bits; acc&=(1<<bits)-1
            if t==53:
                if j!=len(raw)-1 or acc: fail(7,6,'data after EOS or nonzero padding')
                primary_checks(out,0)
                if 63 in out: fail(18,9,'standalone escape lacks metadata')
                return tuple(out)
            if len(out)>=limits.tokens: fail(22,4,'standalone token limit')
            out.append(t)
    fail(7,6,'missing standalone EOS')
