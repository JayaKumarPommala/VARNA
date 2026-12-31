"""Numeric command-line reference; no transliteration adapter."""
import argparse
import json
from pathlib import Path
from .codec import Document, CodecError, Limits, encode, decode

def main():
    p=argparse.ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest='command',required=True)
    e=sub.add_parser('encode',help='encode decimal native IDs')
    e.add_argument('output',type=Path); e.add_argument('ids',type=int,nargs='*')
    for name in ('validate','decode'):
        v=sub.add_parser(name)
        v.add_argument('input',type=Path)
        v.add_argument('--preserve-ambiguity',action='store_true')
        v.add_argument('--base-only',action='store_true',help='test target feature representability')
    a=p.parse_args()
    try:
        if a.command=='encode':
            raw=encode(Document(tuple(a.ids))); a.output.write_bytes(raw)
            print(json.dumps({'status':0,'bytes':len(raw)}))
        else:
            if a.input.stat().st_size>Limits().bytes:
                raise CodecError(22,4,'file exceeds reference limit')
            doc=decode(a.input.read_bytes(),require_unique=False if a.preserve_ambiguity else None,
                       target_features=set() if a.base_only else None)
            out={'status':0}
            if a.command=='decode':
                out.update(tokens=doc.tokens,mode=doc.mode,profile=doc.profile,
                           features=[{'index':f.index,'fields':f.fields,'tlvs':[{'type':t.type,'payload_hex':t.payload.hex()} for t in f.tlvs]} for f in doc.features],
                           source_hex=None if doc.source is None else doc.source.hex(),source_map=doc.source_map)
            print(json.dumps(out))
        return 0
    except CodecError as e:
        print(json.dumps({'status':int(e.status),'name':'ERR_'+e.status.name,'level':e.level,'detail':e.detail,'offset':e.offset,'index':e.index}))
        return int(e.status)
    except OSError as e:
        p.exit(2,f'File I/O error: {e}\n')
if __name__=='__main__':
    raise SystemExit(main())
