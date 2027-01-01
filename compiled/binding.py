"""Test/benchmark ctypes adapter; codec itself is native C++, no Python dependency."""
import ctypes as C
import os
from pathlib import Path
from subprocess import run
import tempfile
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
    vals=[getattr(limits,x,d) for x,d in zip(names,default)]
    targets=sorted(k for typ,k in (target_features or ()) if typ=='tlv')
    a=(U*len(targets))(*targets)
    bits=sum(1<<k for typ,k in (target_features or ()) if typ=='bit')
    return Options(*vals,-1 if require_unique is None else int(require_unique),target_features is not None,bits,a,len(targets))
def document(d):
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
        obj,keep=document(d);opt=options(**kw);cap=52+len(d.tokens)+len(d.source or b'')+100+40*len(d.source_map)+sum(100+sum(20+len(t.payload) for t in f.tlvs) for f in d.features)
        b=(B*cap)();r=self.encode_fn(C.byref(obj),C.byref(opt),b,cap);return (r.status,r.level),bytes(b[:r.size]) if not r.status else None
    def reencode(self,raw,**kw):
        b=(B*len(raw))();r=self.reencode_fn(buf(raw),len(raw),C.byref(options(**kw)),b,len(b));return (r.status,r.level),bytes(b[:r.size]) if not r.status else None
    def decode_tokens(self,raw,n,**kw):
        b=(B*n)();r=self.decode_tokens_fn(buf(raw),len(raw),C.byref(options(**kw)),b,n);return (r.status,r.level),tuple(b[:r.size]) if not r.status else None
