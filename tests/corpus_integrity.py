"""Authenticate every published reader projection without changing any corpus bytes.

The deterministic test key is public and only for interoperability testing.
Never use it to authenticate production records. No receipt/key/text is persisted.
"""
import argparse
import base64
import ctypes as C
import hashlib
import json
from pathlib import Path
import struct
import tempfile
from compiled.binding import build, Native, buf, P, U, Result
from integration.varna_locus import LocusIndex
from reference.adapters import ingest
from reference.codec import decode, pack_tokens
from tests.test_native_integrity import Receipt
from vrc_engine.integrity import seal_frame

def audit(native):
    functions={}
    for name in ('seal','verify'):
        f=getattr(native.lib,'varna_'+name+'_frame_v1')
        f.argtypes=[P,U,P,U,P,U,C.POINTER(Receipt),C.POINTER(Result)]
        f.restype=C.c_int
        functions[name]=f
    key=bytes(range(32))
    def call(name,raw,rc,context):
        result=Result()
        status=functions[name](buf(raw),len(raw),buf(key),len(key),buf(context),len(context),C.byref(rc),C.byref(result))
        return status,result.status,result.level
    ix=LocusIndex()
    aggregate=hashlib.sha256()
    counts=dict(works=0,records=0,positions=0,raw_bytes=0,projection_bytes=0,
                native_seals=0,python_receipt_matches=0,native_verifications=0,
                mutated_rejections=0,wrong_locus_rejections=0,packed_matches=0)
    for slug in ix.works:
        work=ix.work(slug)
        counts['works']+=1
        for r in work['records']:
            src=r['sa'].encode('utf-8')
            if hashlib.sha256(src).hexdigest()!=r['sha256']:
                raise AssertionError((slug,r['n'],'source digest'))
            pb=r['projection'].encode('utf-8')
            raw=ingest(pb,'devanagari',profile=128,_revision='adapter-rc1').wire
            doc=decode(raw,require_unique=False)
            if (doc.source!=pb or bytes(doc.tokens)!=base64.b64decode(r['ids'],validate=True)
                    or pack_tokens(doc.tokens).hex()!=r['packed']):
                raise AssertionError((slug,r['n'],'projection mismatch'))
            ctx=f"varna-reader-v1:{ix.catalog['projection_digest']}:{slug}:{r['n']}".encode()
            rc=Receipt()
            if call('seal',raw,rc,ctx)!=(0,0,0): raise AssertionError((slug,r['n'],'native seal'))
            py=seal_frame(raw,key=key,context=ctx)
            if (rc.length!=py.length or bytes(rc.sha256).hex()!=py.sha256
                    or bytes(rc.hmac_sha256).hex()!=py.hmac_sha256 or rc.authenticated!=1):
                raise AssertionError((slug,r['n'],'receipt mismatch'))
            if call('verify',raw,rc,ctx)!=(0,0,0): raise AssertionError((slug,r['n'],'verify'))
            mutated=raw[:-1]+bytes([raw[-1]^1])
            if call('verify',mutated,rc,ctx)!=(1,0,0): raise AssertionError((slug,r['n'],'tampered frame'))
            if call('verify',raw,rc,ctx+b':different')!=(1,0,0):
                raise AssertionError((slug,r['n'],'wrong locus'))
            aggregate.update(struct.pack('<Q',len(raw))); aggregate.update(raw)
            counts['positions']+=len(doc.tokens)
            counts['raw_bytes']+=len(src); counts['projection_bytes']+=len(pb)
            for field in ('records','native_seals','python_receipt_matches','native_verifications',
                          'mutated_rejections','wrong_locus_rejections','packed_matches'):
                counts[field]+=1
    expected=(108,8328,1313523,3419521,3416749)
    actual=tuple(counts[k] for k in ('works','records','positions','raw_bytes','projection_bytes'))
    if actual!=expected: raise AssertionError((actual,expected))
    if aggregate.hexdigest()!='6ba9df57318a4a3971fec242c0585b60042d77500f971536ab3f9a1614692045':
        raise AssertionError('reconstructed RC2 frame-stream digest changed')
    return dict(**counts, frame_stream_sha256=aggregate.hexdigest(),
                projection_digest=ix.catalog['projection_digest'])

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--report',type=Path)
    args=parser.parse_args()
    with tempfile.TemporaryDirectory() as d:
        lib=Path(d)/'native.so';build(lib)
        result=audit(Native(lib))
    content=json.dumps(result,indent=2)+'\n'
    print(content,end='')
    if args.report: args.report.write_text(content)

if __name__=='__main__':main()
