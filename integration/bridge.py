"""Native-ID integration. The legacy Sanskrit engine alphabet is a projection only."""
from dataclasses import dataclass
from hashlib import sha256
from types import MappingProxyType
import sqlite3

from reference.codec import CodecError, Reader, decode, pack_tokens
from reference.adapters import roman

MASKS = MappingProxyType({
    'ac':0x0000007AAA000000, 'hal':0x00007F8001FFFFFF,
    'al':0x00007FFAABFFFFFF, 'haś':0x0000478001CE739C,
    'khar':0x0000380000318C63, 'śal':0x0000780000000000,
    'yaṇ':0x0000078000000000, 'jaś':0x0000000000421084,
    'jhaṣ':0x0000000000842108,
})
# Pinned khagola-panini/sanskrit-engine input_adapter.py and text_index.py.
LEGACY_SYMBOLS = 'aiufxeoEOAIUFX' + 'kKgGNcCjJYwWqQRtTdDnpPbBmyrlvSzshL' + 'MH~'
LEGACY_GRAMMAR = frozenset(range(34)) | frozenset(range(35,49)) | {51}

@dataclass(frozen=True)
class Frame:
    raw: bytes
    def __post_init__(self):
        object.__setattr__(self,'raw',bytes(self.raw))
        decode(self.raw,require_unique=False)
    def document(self, *, unique=True):
        return decode(self.raw,require_unique=unique)
    def tokens(self):
        """Strict semantic token view; source and all features remain in raw."""
        d=self.document()
        if 57 in d.tokens:
            raise CodecError(19,12,'opaque source has no unique phonetic projection')
        return d.tokens
    def packed(self):
        """Explicit count plus packed native bytes; not a complete VARṆA frame."""
        t=self.tokens()
        return len(t),pack_tokens(t)
    def mask(self, name):
        return tuple(i for i,t in enumerate(self.tokens()) if MASKS[name] & (1<<t))
    def panini(self, *, base_only=False):
        """Explicit grammar token tuple. No parsing through joined Roman text."""
        d=self.document(); t=self.tokens()
        if any(x not in LEGACY_GRAMMAR for x in t) or (d.features and not base_only):
            raise CodecError(15,12,'legacy grammar cannot represent the complete frame')
        return tuple(roman['iast'][x] for x in t)
    def legacy_search_ids(self, *, base_only=False):
        """Explicit remap to the legacy Sanskrit IR; never reinterpret native IDs."""
        d=self.document(); t=self.tokens()
        if d.features and not base_only:
            raise CodecError(15,12,'legacy index cannot carry the complete feature set')
        symbols=[roman['slp1'].get(x) for x in t]
        if any(s is None or s not in LEGACY_SYMBOLS for s in symbols):
            raise CodecError(15,12,'legacy search alphabet cannot represent token')
        return tuple(LEGACY_SYMBOLS.index(s) for s in symbols)
    def recover(self):
        return self.document(unique=False).source

class SearchIndex:
    """Persistent token-aligned index. Original complete frame is stored per locator."""
    def __init__(self, path=':memory:'):
        self.db=sqlite3.connect(path)
        self.db.execute('PRAGMA foreign_keys=ON')
        self.db.executescript("""
        CREATE TABLE IF NOT EXISTS varna_source(
          id INTEGER PRIMARY KEY, locator TEXT NOT NULL, digest TEXT NOT NULL,
          frame BLOB NOT NULL, searchable INTEGER NOT NULL,
          UNIQUE(locator,digest));
        CREATE TABLE IF NOT EXISTS varna_token(
          source_id INTEGER NOT NULL REFERENCES varna_source(id),
          pos INTEGER NOT NULL, token INTEGER NOT NULL,
          PRIMARY KEY(source_id,pos));
        CREATE INDEX IF NOT EXISTS varna_posting ON varna_token(token,source_id,pos);
        """)
    def close(self): self.db.close()
    def add(self, locator, raw):
        frame=Frame(raw)
        digest=sha256(frame.raw).hexdigest()
        d=frame.document(unique=False)
        # Index only explicit, unambiguous positions; opaque and ambiguity spans
        # are barriers and retain their ordinal coordinates (never collapse gaps).
        blocked={i for i,t in enumerate(d.tokens) if t==57}
        for f in d.features:
            for tlv in f.tlvs:
                if tlv.type==5:
                    r=Reader(tlv.payload); r.byte(); span=r.var()
                    blocked.update(range(f.index,f.index+span))
        tokens=tuple((i,t) for i,t in enumerate(d.tokens) if i not in blocked)
        searchable=0 if not tokens else (2 if blocked else 1)
        with self.db:
            cur=self.db.execute('INSERT OR IGNORE INTO varna_source(locator,digest,frame,searchable) VALUES(?,?,?,?)',
                (locator,digest,frame.raw,searchable))
            sid=self.db.execute('SELECT id FROM varna_source WHERE locator=? AND digest=?',(locator,digest)).fetchone()[0]
            if cur.rowcount and tokens:
                self.db.executemany('INSERT INTO varna_token VALUES(?,?,?)',((sid,i,t) for i,t in tokens))
        return sid
    def frame(self,sid):
        row=self.db.execute('SELECT frame,digest FROM varna_source WHERE id=?',(sid,)).fetchone()
        if row is None: raise KeyError(sid)
        if sha256(row[0]).hexdigest()!=row[1]: raise ValueError('stored frame digest mismatch')
        return Frame(row[0])
    def find(self, query, *, exact_features=False):
        """Return (source ID, start, end) in token coordinates, never padding bits.
        Default explicitly means base-token matching; feature-exact compares annotations.
        """
        q=Frame(query); t=q.tokens(); d=q.document()
        if not t: raise ValueError('empty query')
        if any(x.type==5 for f in d.features for x in f.tlvs):
            raise CodecError(19,12,'query contains unresolved analysis')
        if d.features and not exact_features:
            raise CodecError(15,12,'annotated query requires exact_features=True')
        for sid,start in self.db.execute('SELECT source_id,pos FROM varna_token WHERE token=? ORDER BY source_id,pos',(t[0],)):
            rows=self.db.execute('SELECT token FROM varna_token WHERE source_id=? AND pos>=? AND pos<? ORDER BY pos',(sid,start,start+len(t)))
            if tuple(x[0] for x in rows)!=t: continue
            if exact_features:
                from dataclasses import replace
                f=self.frame(sid).document(unique=False).features
                if tuple(replace(x,index=x.index-start) for x in f if start<=x.index<start+len(t))!=d.features: continue
            yield sid,start,start+len(t)

def khagola_call(label, request, engine, *, expected_label):
    """Route one exact Sanskrit label to an existing caller-supplied transport.
    Neither request nor response is decoded, repacked, or modified.
    """
    f=Frame(label); match=Frame(expected_label)
    if f.document().features or match.document().features:
        raise CodecError(15,12,'astronomical command labels must be plain phonemes')
    if f.tokens()!=match.tokens(): raise ValueError('unrecognized astronomical command')
    if not isinstance(request,bytes): raise TypeError('Khagola payload must be bytes')
    result=engine(request)
    if not isinstance(result,bytes): raise TypeError('Khagola transport must return bytes')
    return result
