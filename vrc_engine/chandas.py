"""Read-only metrical scans over native VARṆA tokens."""
from .diagnostics import event, traced
import logging
from dataclasses import dataclass
from fractions import Fraction
from reference.codec import CodecError, VOWELS
from .recitation import _document, SHORT, METRES

@dataclass(frozen=True)
class Syllable:
    index: int
    vowel: int
    weight: str
    duration: Fraction

@traced
def scan_pada(raw):
    """Regular syllable count, syllable weight and vowel duration, separately.

    54 (word boundary) does not stop weight analysis; 56 (verse/pāda boundary)
    must be split by caller. Syllabic vowels are one nucleus each; a pluta is
    one nucleus, not 3 syllables. Short final syllables remain L; optional
    metrical final anceps is a separate interpretive decision.
    """
    d=_document(raw)
    if 56 in d.tokens: raise ValueError('supply a single metrical pāda')
    fm={f.index:f for f in d.features}; vs=[i for i,t in enumerate(d.tokens) if t in VOWELS]
    if not vs: raise ValueError('no vowel nucleus in pāda')
    if any(t.type==3 for f in d.features for t in f.tlvs) or any(4 in dict(f.fields) for f in d.features):
        raise CodecError(19,12,'fractional or epenthetic timing requires separate metrical interpretation')
    out=[]
    for k,i in enumerate(vs):
        v=d.tokens[i]; fields=dict(fm[i].fields) if i in fm else {}
        nxt=vs[k+1] if k+1<len(vs) else len(d.tokens)
        gap=[t for t in d.tokens[i+1:nxt] if t not in (54,55)]
        mora=fields.get(1,1 if v in SHORT else 2)
        # Anusvāra/visarga, their variants, cluster or final consonant close syllable.
        closed=any(t in (47,48,49,50) for t in gap) or len(gap)>=2 or (k+1==len(vs) and bool(gap))
        out.append(Syllable(i,v,'P' if mora>=3 else ('G' if mora==2 or closed else 'L'),Fraction(mora)))
    return tuple(out)

@traced
def assess_metre(frames, metre):
    if metre not in METRES: raise ValueError('unknown regular metre')
    scans=tuple(scan_pada(f) for f in frames)
    actual=tuple(len(s) for s in scans); expected=METRES[metre]
    event('metre_summary',metre=metre,actual=actual,expected=expected,delta=sum(actual)-sum(expected),shape_matches=actual==expected)
    return {'actual':actual,'expected':expected,'delta':sum(actual)-sum(expected),
            'shape_matches':actual==expected,
            'count_variant':('nicrt' if sum(actual)==sum(expected)-1 else
                             'bhurij' if sum(actual)==sum(expected)+1 else None)
                            if len(actual)==len(expected) else None,
            'weights':tuple(''.join(x.weight for x in s) for s in scans)}

