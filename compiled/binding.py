"""Test/benchmark ctypes adapter; codec itself is native C++, no Python dependency."""
import ctypes as C
import os
from pathlib import Path
from subprocess import run
import tempfile
from reference.codec import CodecError, MAX64, Limits
U=C.c_uint64
B=C.c_uint8
P=C.POINTER(B)
class Options(C.Structure):
    _fields_=[(x,U) for x in ('tokens','records','bytes','depth','candidates','components','points')]+[('unique',C.c_int),('target',C.c_int),('target_bits',U),('target_tlvs',C.POINTER(U)),('target_count',U)]
class Result(C.Structure):
    _fields_=[('status',C.c_int),('level',C.c_int),('size',U)]
class TLV(C.Structure):
    _fields_=[('type',U),('data',P),('len',U)]
class Record(C.Structure):
    _fields_=[('index',U),('mask',U),('fields',U*7),('tlvs',C.POINTER(TLV)),('count',U)]
class Doc(C.Structure):
    _fields_=[('tokens',P),('n',U),('records',C.POINTER(Record)),('count',U),('mode',C.c_int),('profile',U),('archive',C.c_int),('source',P),('source_len',U),('maps',C.POINTER(U)),('map_count',U)]
def build(path):
    run([os.environ.get('CXX','g++'),'-std=c++17','-O3','-DNDEBUG','-fPIC','-shared',str(Path(__file__).with_name('codec.cpp')),str(Path(__file__).with_name('integrity.cpp')),'-lcrypto','-o',str(path)],check=True)
def buf(raw): return (B*len(raw)).from_buffer_copy(raw)
def options(limits=None,require_unique=None,target_features=None):
    names=('tokens','records','bytes','depth','candidates','components','points')
    default=(1000000,100000,16000000,8,128,128,4096)
    vals=[_uint(getattr(limits,x,d)) for x,d in zip(names,default)]
    targets=sorted(_uint(k) for typ,k in (target_features or ()) if typ=='tlv')
    a=(U*len(targets))(*targets)
    bits=sum(1<<_uint(k,63) for typ,k in (target_features or ()) if typ=='bit')
    return Options(*vals,-1 if require_unique is None else int(require_unique),target_features is not None,bits,a,len(targets))
def _uint(value, maximum=MAX64, level=4):
    if type(value) is not int or not 0<=value<=maximum:
        raise CodecError(17,level,'integer does not fit native field')
    return value

def document(d):
    # Check before ctypes performs modulo conversion. Keep native serialization independent.
    _uint(d.profile)
    if type(d.mode) is not int or d.mode not in (0,1,2):
        raise CodecError(4,3,'invalid mode')
    for t in d.tokens:
        if type(t) is not int or not 0<=t<=63: raise CodecError(8,7,'token outside six bits')
    prev=-1
    for f in d.features:
        if f.index<=prev: raise CodecError(9,8,'feature order')
        _uint(f.index); prev=f.index
        keys=[k for k,v in f.fields]
        if keys!=sorted(set(keys)) or any(type(k) is not int or not 0<=k<=6 for k in keys):
            raise CodecError(10,10,'invalid field mask')
        for k,v in f.fields:
            if k==2 and v!=1: raise CodecError(20,10,'nasal presence value')
            _uint(v,65535 if k==6 else 255,8)
        for t in f.tlvs: _uint(t.type)
    for row in d.source_map:
        if len(row)!=4: raise CodecError(13,11,'invalid source map shape')
        for v in row: _uint(v)

    keep=[]
    tok=buf(bytes(d.tokens)); source=buf(d.source or b''); maps=(U*(4*len(d.source_map)))(*(k for row in d.source_map for k in row))
    recs=(Record*len(d.features))()
    keep.extend((tok,source,maps,recs))
    for i,f in enumerate(d.features):
        ts=(TLV*len(f.tlvs))();keep.append(ts)
        for j,t in enumerate(f.tlvs):
            b=buf(t.payload);keep.append(b);ts[j]=TLV(t.type,b,len(b))
        fields=U*7;v=fields()
        for k,x in f.fields:v[k]=x
        recs[i]=Record(f.index,sum(1<<k for k,x in f.fields),v,ts,len(ts))
    return Doc(tok,len(tok),recs,len(recs),d.mode,d.profile,d.source is not None,source,len(source),maps,len(d.source_map)),keep
class Native:
    def __init__(self,path):
        self.lib=C.CDLL(str(path))
        for name,args in {
            'validate':[P,U,C.POINTER(Options)],
            'reencode':[P,U,C.POINTER(Options),P,U],
            'decode_tokens':[P,U,C.POINTER(Options),P,U],
            'encode':[C.POINTER(Doc),C.POINTER(Options),P,U],
            'pack':[P,U,P,U],
            'unpack':[P,U,U,P,U],
            'encode_standalone':[P,U,P,U],
            'decode_standalone':[P,U,C.POINTER(Options),P,U]
        }.items():
            f=getattr(self.lib,'varna_'+name);f.argtypes=args;f.restype=Result;setattr(self,name+'_fn',f)
    def validate(self,raw,**kw):
        r=self.validate_fn(buf(raw),len(raw),C.byref(options(**kw)));return r.status,r.level
    def encode(self,d,**kw):
        try:
            lim=kw.get('limits') or Limits()
            if len(d.tokens)>lim.tokens or len(d.features)>lim.records or len(d.source or b'')>lim.bytes or len(d.source_map)>lim.records:
                raise CodecError(22,4,'encoder resource limits')
            if sum(len(f.tlvs) for f in d.features)>lim.records: raise CodecError(22,8,'cumulative TLV count')
            if sum(len(t.payload) for f in d.features for t in f.tlvs)>lim.bytes: raise CodecError(22,4,'cumulative payload size')
            obj,keep=document(d);opt=options(**kw)
        except CodecError as e:
            return (int(e.status),e.level),None
        cap=52+len(d.tokens)+len(d.source or b'')+100+40*len(d.source_map)+sum(100+sum(20+len(t.payload) for t in f.tlvs) for f in d.features)
        b=(B*cap)();r=self.encode_fn(C.byref(obj),C.byref(opt),b,cap);return (r.status,r.level),bytes(b[:r.size]) if not r.status else None
    def reencode(self,raw,**kw):
        b=(B*len(raw))();r=self.reencode_fn(buf(raw),len(raw),C.byref(options(**kw)),b,len(b));return (r.status,r.level),bytes(b[:r.size]) if not r.status else None
    def decode_tokens(self,raw,n,**kw):
        b=(B*n)();r=self.decode_tokens_fn(buf(raw),len(raw),C.byref(options(**kw)),b,n);return (r.status,r.level),tuple(b[:r.size]) if not r.status else None
