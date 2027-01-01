"""Aligned accent comparison; no acoustic or lexical inference."""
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

def accent_inventory(raw):
    """Structural validation via RC2, no automatic promotion of unmarked vowels."""
    d=_document(raw); fm={f.index:f for f in d.features}; out=[]
    for i,t in enumerate(d.tokens):
        if t not in VOWELS: continue
        f=fm.get(i); fields=dict(f.fields) if f else {}; sva=fields.get(0,0)
        mark=0; rec=0; contour=()
        for x in f.tlvs if f else ():
            if x.type==15: mark,rec=x.payload
            elif x.type==7: contour+= (x.payload,)
        out.append(Accent(i,sva&3,sva>>2,mark,rec,contour))
    return tuple(out)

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
    for x,y in zip(accent_inventory(raw),accent_inventory(witness)):
        sx,sy=state(x),state(y)
        # Witness supplies only stored information, not missing pitch hypotheses.
        status='unresolved' if 'unknown' in (sx,sy) else (
            'match' if (x.svara,x.subtype,x.recitation,x.contour,sx)==
                       (y.svara,y.subtype,y.recitation,y.contour,sy) else 'mismatch')
        rows.append((x.index,status))
    return tuple(rows)

def compare_bundles(left, right):
    """Require the adapter notation basis to be explicit and identical."""
    if left.notation != right.notation or left.notation == 'unresolved':
        raise CodecError(19,12,'explicit matching notation basis required')
    return compare_accents(left.wire, right.wire)
