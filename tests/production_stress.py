"""Build and run optimized or ASan+UBSan native stress, using actual RC2 seeds."""
import argparse
import os
from pathlib import Path
import subprocess
import tempfile
from reference.codec import Document, encode
from tests.test_codec import fixtures

def main():
    p=argparse.ArgumentParser()
    p.add_argument('--sanitize',action='store_true')
    p.add_argument('--no-leak-check',action='store_true',help='only for ptrace-restricted runners')
    args=p.parse_args()
    with tempfile.TemporaryDirectory() as d:
        d=Path(d)
        seeds=[encode(Document(())),encode(Document(tuple(range(53)))),encode(Document((25,)*100))]
        seeds.extend(raw for raw,_,_ in fixtures()[0].values())
        for i,raw in enumerate(seeds): (d/f'{i}.bin').write_bytes(raw)
        flags=['-O1','-g','-fsanitize=address,undefined','-fno-sanitize-recover=all','-fno-omit-frame-pointer','-no-pie'] if args.sanitize else ['-O3']
        subprocess.run([os.getenv('CXX','g++'),'-std=c++17',*flags,'-pthread','compiled/codec.cpp','compiled/integrity.cpp','compiled/stress.cpp','-lcrypto','-o',str(d/'stress')],check=True)
        env=dict(os.environ,ASAN_OPTIONS='detect_leaks='+('0' if args.no_leak_check else '1')+':halt_on_error=1',UBSAN_OPTIONS='halt_on_error=1')
        subprocess.run([str(d/'stress'),*map(str,sorted(d.glob('*.bin')))],env=env,check=True,timeout=240)
if __name__=='__main__':main()
