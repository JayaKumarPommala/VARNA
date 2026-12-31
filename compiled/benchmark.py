"""Single-thread wall-clock microbenchmarks; compile separately, exclude setup."""
import ctypes as C
import json,platform,statistics,subprocess,sys,time,gc
from pathlib import Path
from reference.codec import Document,Feature,TLV,encode,validate,decode,pack_tokens
from compiled.binding import Native,document,options,buf,B
def measure(fn,loops):
    fn() # warmup
    vals=[]
    for _ in range(5):
        start=time.perf_counter_ns()
        for _ in range(loops):fn()
        vals.append((time.perf_counter_ns()-start)/loops)
    return {'median_ns':round(statistics.median(vals)), 'samples_ns':[round(x) for x in vals]}
def run(lib):
    native=Native(lib);rows=[]
    def add(name,n,op,py,cpp,loops,frame_size):
        a=measure(py,loops);b=measure(cpp,loops)
        rows.append(dict(workload=name,tokens=n,frame_bytes=frame_size,operation=op,iterations_per_sample=loops,python=a,compiled=b,speedup=round(a['median_ns']/b['median_ns'],2)))
    for name,n in [('plain',100),('plain',10000),('plain',100000),('accent',10000),('archive',10000)]:
        # Deterministic legal token sequence; accents annotate only vowels.
        ids=tuple(25 if j%2==0 else 0 for j in range(n))
        feat=tuple(Feature(j,((0,1),(2,1))) for j in range(0,n,10)) if name=='accent' else ()
        d=Document(ids,feat,mode=1 if name=='archive' else 0,profile=128 if name=='archive' else 0,source=(b'a k '*n) if name=='archive' else None)
        raw=encode(d); rr=buf(raw); opt=options(); obj,keep=document(d); out=(B*len(raw))(); tokenout=(B*n)()
        def enc_native():
            res=native.encode_fn(C.byref(obj),C.byref(opt),out,len(out))
            if res.status:raise RuntimeError(res.status)
        def val_native():
            res=native.validate_fn(rr,len(raw),C.byref(opt))
            if res.status:raise RuntimeError(res.status)
        def dec_native():
            res=native.decode_tokens_fn(rr,len(raw),C.byref(opt),tokenout,n)
            if res.status:raise RuntimeError(res.status)
            return tuple(tokenout)
        enc_native();assert bytes(out)==raw;assert dec_native()==ids;val_native()
        loops=200 if n==100 else (10 if n==10000 else 2)
        add(name,n,'validated_encode_prepared',lambda:encode(d),enc_native,loops,len(raw))
        # separately report end-to-end wrapper including marshalling/output bytes.
        add(name,n,'validated_encode_binding',lambda:encode(d),lambda:native.encode(d),loops,len(raw))
        add(name,n,'validate_prepared',lambda:validate(raw),val_native,loops,len(raw))
        add(name,n,'decode_tokens_tuple',lambda:decode(raw).tokens,dec_native,loops,len(raw))
        ib=buf(bytes(ids));pb=(B*((6*n+7)//8))()
        def native_pack():
            r=native.pack_fn(ib,n,pb,len(pb))
            if r.status:raise RuntimeError(r.status)
            return bytes(pb)
        assert native_pack()==pack_tokens(ids)
        add(name,n,'pack_bytes',lambda:pack_tokens(ids),native_pack,loops,len(raw))
    cpu=next((s.split(':',1)[1].strip() for s in Path('/proc/cpuinfo').read_text().splitlines() if s.startswith('model name')),platform.processor())
    return dict(cpu=cpu,platform=platform.platform(),python=platform.python_version(),compiler=subprocess.check_output(['g++','--version'],text=True).splitlines()[0],build='-std=c++17 -O3 -DNDEBUG -fPIC -shared -lcrypto',samples=5,scope='One process, one calling thread; same documents; prepared native buffers exclude marshalling except binding operation; no subprocess or disk I/O timed.',rows=rows)
if __name__=='__main__':
    gc.disable();print(json.dumps(run(sys.argv[1]),indent=2))
