"""Independent native/Python detached receipt interoperability."""
import ctypes as C
import hashlib
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from compiled.binding import Native, build, buf, P, U, B, Result
from reference.codec import Document, encode
from vrc_engine.integrity import seal_frame, verify_frame, FrameReceipt

class Receipt(C.Structure):
    _fields_=[('length',U),('sha256',B*32),('hmac_sha256',B*32),('authenticated',B)]

class NativeIntegrity(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory()
        path=Path(cls.tmp.name)/'native.so'
        build(path)
        cls.native=Native(path)
        for name in ('seal','verify'):
            f=getattr(cls.native.lib,'varna_'+name+'_frame_v1')
            f.argtypes=[P,U,P,U,P,U,C.POINTER(Receipt),C.POINTER(Result)]
            f.restype=C.c_int
            setattr(cls,name+'_fn',f)
        cls.frame=encode(Document((0,25,22,26,48)))
        cls.key=bytes(range(32)) # test only
        cls.context=b'test-record-v1'
    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()
    def call(self,name,frame,receipt,key=None,context=b''):
        result=Result()
        status=getattr(self,name+'_fn')(buf(frame),len(frame),buf(key) if key else None,len(key or b''),buf(context) if context else None,len(context),C.byref(receipt),C.byref(result))
        return status,result.status,result.level
    def test_interoperable(self):
        for key,context in ((None,b''),(self.key,self.context)):
            r=Receipt()
            self.assertEqual(self.call('seal',self.frame,r,key,context),(0,0,0))
            py=seal_frame(self.frame,key=key,context=context)
            self.assertEqual(bytes(r.sha256).hex(),py.sha256)
            self.assertEqual(bytes(r.hmac_sha256).hex(),py.hmac_sha256 or '00'*32)
            self.assertEqual(verify_frame(self.frame,FrameReceipt(r.length,bytes(r.sha256).hex(),bytes(r.hmac_sha256).hex() if key else None),key=key,context=context),self.frame)
            self.assertEqual(self.call('verify',self.frame,r,key,context),(0,0,0))
    def test_mutation_and_no_downgrade(self):
        r=Receipt()
        self.assertEqual(self.call('seal',self.frame,r,self.key,self.context),(0,0,0))
        for i in range(len(self.frame)):
            for bit in range(8):
                m=bytearray(self.frame);m[i]^=1<<bit
                self.assertEqual(self.call('verify',bytes(m),r,self.key,self.context),(1,0,0))
        for n in range(len(self.frame)):
            self.assertEqual(self.call('verify',self.frame[:n],r,self.key,self.context),(1,0,0))
        self.assertEqual(self.call('verify',self.frame,r),(1,0,0))
        self.assertEqual(self.call('verify',self.frame,r,b'x'*32,self.context),(1,0,0))
        self.assertEqual(self.call('verify',self.frame,r,self.key,b'other'),(1,0,0))
        r.authenticated=0
        self.assertEqual(self.call('verify',self.frame,r,self.key,self.context),(1,0,0))
    def test_structural_failure_atomic(self):
        r=Receipt();r.length=42
        self.assertEqual(self.call('seal',b'bad',r),(3,16,1))
        self.assertEqual(r.length,42)
        r.length=3;r.sha256[:]=hashlib.sha256(b'bad').digest()
        self.assertEqual(self.call('verify',b'bad',r),(3,16,1))
    def test_concurrent(self):
        def worker(i):
            frame=encode(Document((i%53,25,48)))
            r=Receipt()
            return self.call('seal',frame,r,self.key,self.context),self.call('verify',frame,r,self.key,self.context)
        with ThreadPoolExecutor(max_workers=8) as pool:
            self.assertTrue(all(x==((0,0,0),(0,0,0)) for x in pool.map(worker,range(2048))))
