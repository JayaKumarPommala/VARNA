"""Bounded Prātiśākhya projections, never source edits or automatic recitation."""
from .diagnostics import event, traced
import logging
from dataclasses import dataclass
from reference.codec import CodecError, VOWELS
from .recitation import _document
from .accents import _accent

TP='Taittirīya Prātiśākhya X'
@dataclass(frozen=True)
class Join:
    profile: int
    left: tuple
    right: tuple
    projected: tuple
    rule: str
    accent: int | None
    accent_rule: str | None
    status: str = 'conditional-candidate'
    accent_subtype: int | None = None

# The short/long pairs whose same-quality merger is explicitly scoped here.
FAMILIES = {25:26,26:26,27:28,28:28,29:30,30:30}
A = (25,26)
# X.7 verified in Whitney 1871 p.227 (supplied scan PDF p.196).
# No 10.8–9 contextual r rule or general non-vowel substitutions.
def _tp_vowel(a,b):
    if a in FAMILIES and b in FAMILIES and FAMILIES[a]==FAMILIES[b]:
        return FAMILIES[a], TP+'.2'
    if a in A and b in (27,28):
        return 35, TP+'.3–4'
    if a in A and b in (29,30):
        return 37, TP+'.5'
    if a in A and b in (35,36):
        return 36, TP+'.6'
    if a in A and b in (37,38):
        return 38, TP+'.7'
    return None

@traced
def project_join(left, right, *, eligibility='unknown', accent_basis='unresolved'):
    """Accept two single-pada RC2 frames; return an overlay, not a new frame.

    eligibility='attested-clear' is a caller assertion that the particular
    boundary is a permitted merger, including absence of lexical exceptions,
    pragṛhya, avasāna and other blocking conditions. It is NOT inferred here.
    The result remains conditional even when the gate is asserted.
    """
    return _project_documents(_document(left),_document(right),eligibility,accent_basis)

def _project_documents(x,y,eligibility,accent_basis):
    if accent_basis not in ('lexical','unresolved','rigvedic-bars'):
        raise ValueError('unknown accent basis')
    if not x.profile or x.profile==128 or x.profile!=y.profile:
        raise CodecError(14,11,'same asserted śākhā required')
    if x.profile!=4:
        raise CodecError(14,11,'no executable segment merger registered for this śākhā')
    if eligibility!='attested-clear':
        raise CodecError(19,12,'boundary eligibility and exceptions not established')
    if not x.tokens or not y.tokens or any(t>52 for t in x.tokens+y.tokens):
        raise CodecError(11,9,'two nonempty single padas required')
    match=_tp_vowel(x.tokens[-1],y.tokens[0])
    if not match:
        raise CodecError(14,11,'boundary not in scoped TP merger table')
    # For now never discard duration, nasalization, contour, kampa, origin,
    # or any unknown attachment at the merged nuclei.
    for doc,i in ((x,len(x.tokens)-1),(y,0)):
        for f in doc.features:
            if f.index==i and (any(k!=0 for k,v in f.fields) or
                               any(t.type!=15 for t in f.tlvs)):
                raise CodecError(19,12,'merger has additional phonetic features')
    a,b=(_accent(len(x.tokens)-1,next((f for f in reversed(x.features) if f.index==len(x.tokens)-1),None)),
         _accent(0,next((f for f in y.features if f.index==0),None)))
    out=None; accent_rule=None; subtype=None
    if accent_basis=='lexical' and a.mark not in (1,2) and b.mark not in (1,2) and not a.recitation and not b.recitation:
        if (a.svara,b.svara) in ((1,1),(1,2),(2,1)):
            out=1; accent_rule=TP+'.10'
        # X.12 commentary (Whitney p.231, supplied PDF p.198) restricts
        # svarita to nitya/independent. Do not infer it from a surface mark.
        elif ((a.svara,a.subtype,b.svara,b.subtype) in ((3,1,2,0),(2,0,3,1))):
            out=3; subtype=1; accent_rule=TP+'.12'
        # Deliberately no blanket dependent-svarita, pracaya or unmarked mapping.
    v,rule=match
    event('join_candidate',profile=x.profile,rule=rule,accent_rule=accent_rule,accent_subtype=subtype)
    return Join(x.profile,x.tokens,y.tokens,x.tokens[:-1]+(v,)+y.tokens[1:],rule,out,accent_rule,accent_subtype=subtype)

@traced
def project_sakala_ekibhava(left_svara,right_svara,*,eligibility='unknown',basis='unresolved'):
    """Only accent relation, not a segment operation. RP III and Uvaṭa 8.54–57.

    Caller must already establish eligible ekībhāva and absence of exceptions
    (e.g. Śākalya's i+i). Return None for unresolved lexical values, or
    refuse unverified context. Never use this on bars.
    """
    if any(type(x) is not int or x not in range(4) for x in (left_svara,right_svara)):
        raise ValueError('svara class must be integer 0–3')
    if eligibility!='attested-clear' or basis!='lexical':
        raise CodecError(19,12,'explicit eligible lexical ekībhāva required')
    if (left_svara,right_svara) in ((1,1),(1,2),(2,1)):
        return 1
    return None

@traced
def compare_join_witness(join, witness):
    """Segment-level check against a separately supplied school witness.

    This is not accent, source orthography, or whole-recitation certification.
    """
    d=_document(witness)
    if d.profile!=join.profile:
        raise CodecError(14,11,'matching witness śākhā required')
    match=d.tokens==join.projected
    event('join_witness_match' if match else 'join_witness_mismatch',logging.DEBUG if match else logging.WARNING,profile=d.profile)
    return match
