"""Aligned accent comparison; no acoustic or lexical inference."""
from .diagnostics import event, traced
import logging
from dataclasses import dataclass
from reference.codec import CodecError, VOWELS
from .recitation import _document

@dataclass(frozen=True)
class Accent:
    index: int
    svara: int
    subtype: int
    mark: int
    recitation: int
    contour: tuple=()
    kampa: int | None=None
    simple_pitch: int | None=None

@traced
def accent_inventory(raw):
    """Structural validation via RC2, no automatic promotion of unmarked vowels."""
    return _inventory(_document(raw))

def _accent(i, f):
    fields=dict(f.fields) if f else {}; sva=fields.get(0,0)
    mark=0; rec=0; contour=()
    for x in f.tlvs if f else ():
        if x.type==15: mark,rec=x.payload
        elif x.type==7: contour+=(x.payload,)
    return Accent(i,sva&3,sva>>2,mark,rec,contour,fields.get(3),fields.get(5))

def _inventory(d):
    fm={f.index:f for f in d.features}
    return tuple(_accent(i,fm.get(i)) for i,t in enumerate(d.tokens) if t in VOWELS)

@traced
def compare_accents(raw, witness):
    """Compare aligned, explicitly asserted witness; not acoustic validation.

    No match on unspecified/missing/undecoded lexical accents. Explicit
    unmarked states can match each other as notation, not as known pitch.
    Identical tokens and asserted school are required; no inferred alignment.
    """
    a,b=_document(raw),_document(witness)
    if a.tokens!=b.tokens: raise CodecError(19,12,'accent comparison requires identical aligned native tokens')
    if not a.profile or a.profile==128 or a.profile!=b.profile:
        raise CodecError(14,11,'matching asserted śākhā required')
    def state(x):
        if x.mark in (1,2): return 'unknown'
        if x.svara: return 'lexical'
        if x.mark==3: return 'unmarked'
        return 'unknown'
    rows=[]
    for x,y in zip(_inventory(a),_inventory(b)):
        sx,sy=state(x),state(y)
        # Witness supplies only stored information, not missing pitch hypotheses.
        status='unresolved' if 'unknown' in (sx,sy) else (
            'match' if (x.svara,x.subtype,x.recitation,x.contour,x.kampa,x.simple_pitch,sx)==
                       (y.svara,y.subtype,y.recitation,y.contour,y.kampa,y.simple_pitch,sy) else 'mismatch')
        if status!='match': event('accent_'+status,logging.WARNING if status=='mismatch' else logging.DEBUG,index=x.index)
        rows.append((x.index,status))
    event('accent_summary',matches=sum(s=='match' for _,s in rows),mismatches=sum(s=='mismatch' for _,s in rows),unresolved=sum(s=='unresolved' for _,s in rows))
    return tuple(rows)

@traced
def compare_bundles(left, right):
    """Require the adapter notation basis to be explicit and identical."""
    from reference.adapters import Bundle
    if not all(isinstance(bundle,Bundle) for bundle in (left,right)):
        raise ValueError('adapter Bundle required')
    if left.notation != right.notation or left.notation not in ('lexical','rigvedic-bars'):
        raise CodecError(19,12,'explicit matching notation basis required')
    for bundle in (left,right):
        # Validate the pinned envelope (including source parse) before trusting its label.
        Bundle.from_bytes(bundle.to_bytes())
    return compare_accents(left.wire, right.wire)
