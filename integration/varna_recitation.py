"""Read-only pāṭha plans, chandas and accent audit over VARṆA RC2.

Plans are index groups, not certified recitation audio or newly sandhied text.
No change to the codec or source frames. See docs/VARNA_v0.2_Recitation.md.
"""
from dataclasses import dataclass
from fractions import Fraction
from reference.codec import CodecError, Reader, VOWELS, decode, pack_tokens

METHODS = ('samhita','pada','krama','jata','mala','shikha','rekha','dhvaja','danda','ratha','ghana')
MAX_GROUPS = 100_000
MAX_POSITIONS = 1_000_000
SHORT = frozenset((25,27,29,31,33))
# Regular metrical shapes, not an exhaustive classification of Vedic variants.
METRES = {
    'gayatri': (8,8,8), 'usnih': (8,8,12), 'anustubh': (8,8,8,8),
    'brhati': (8,8,12,8), 'pankti': (8,8,8,8,8),
    'tristubh': (11,11,11,11), 'jagati': (12,12,12,12),
}

@dataclass(frozen=True)
class Plan:
    method: str
    groups: tuple
    # Group boundaries are structural. Only explicitly paused methods assert pause.
    pause_between_groups: bool
    covered: tuple
    complete_coverage: bool
    tail_policy: str
    certified: bool = False

def schedule(method, n, *, tracks=2, max_positions=MAX_POSITIONS):
    """Zero-based positions into a single explicitly selected pada-pāṭha unit.

    Educational prefix convention: only complete windows; no invented closing
    sequence. Ratha takes 2–4 explicitly equal contiguous tracks. Dhvaja scans
    both ends with internally forward pairs; Mālā is paused jaṭā, not dhvaja.
    """
    if method not in METHODS:
        raise ValueError('unknown pāṭha')
    if type(n) is not int or n < 1 or type(max_positions) is not int or max_positions < 1:
        raise ValueError('positive word count and budget required')
    if n > max_positions or n > MAX_POSITIONS:
        raise CodecError(22,4,'word count exceeds research plan budget')
    groups=[]; total=0
    def add(seq):
        nonlocal total
        seq=tuple(seq)
        if total+len(seq)>min(max_positions,MAX_POSITIONS) or len(groups)>=MAX_GROUPS:
            raise CodecError(22,4,'recitation expansion exceeds budget')
        if seq:
            groups.append(seq); total+=len(seq)
    def staff(m):
        for i in range(1,m):
            for j in range(i):
                yield (j,j+1)
            yield tuple(range(i,-1,-1))
    if method=='samhita':
        add(range(n))
    elif method=='pada':
        for i in range(n): add((i,))
    elif method=='krama':
        for i in range(n-1): add((i,i+1))
    elif method in ('jata','mala','shikha','ghana'):
        width=3 if method in ('shikha','ghana') else 2
        for i in range(n-width+1):
            a,b=i,i+1
            add((a,b)); add((b,a))
            if width==2: add((a,b))
            else:
                c=i+2; add((a,b,c))
                if method=='ghana': add((c,b,a)); add((a,b,c))
    elif method=='rekha':
        # Window width grows 2,3,4... and start advances one position.
        # Return pass is reversed; final reiteration is just the first pair.
        for i in range(n-1):
            end=2*i+2
            if end>n: break
            add(range(i,end)); add(range(end-1,i-1,-1)); add((i,i+1))
    elif method=='dhvaja':
        for i in range(n-1):
            add((i,i+1)); add((n-2-i,n-1-i))
    elif method=='danda':
        for seq in staff(n): add(seq)
    elif method=='ratha':
        if type(tracks) is not int or tracks not in (2,3,4) or n%tracks or n//tracks<2:
            raise ValueError('ratha requires 2, 3 or 4 equal tracks, at least two words each')
        width=n//tracks
        for seq in staff(width):
            for j in range(tracks): add(i+j*width for i in seq)
    covered=tuple(sorted({i for group in groups for i in group}))
    return Plan(method,tuple(groups),method in ('pada','mala','rekha'),covered,
                len(covered)==n,'complete windows only; no traditional ending asserted')

def _document(raw):
    d=decode(raw,require_unique=True)
    if any(t in (53,57,58,59,60,61,62,63) for t in d.tokens):
        raise CodecError(19,12,'unresolved or non-native position; no silent projection')
    if any(t.type==5 for f in d.features for t in f.tlvs):
        raise CodecError(19,12,'ambiguous source; no silent projection')
    return d

def word_spans(raw):
    """Only a counted, explicitly separated pada source, NOT automatic sandhi splitting."""
    d=_document(raw); start=0; out=[]
    for i,t in enumerate(d.tokens):
        if t==56:
            raise ValueError('select one recitation unit without verse delimiters')
        if t==54:
            if i==start: raise ValueError('empty pada')
            out.append((start,i)); start=i+1
    if start==len(d.tokens): raise ValueError('empty final pada')
    out.append((start,len(d.tokens)))
    return tuple(out)

def plan_frame(raw, method, **kw):
    d=_document(raw); spans=word_spans(raw); plan=schedule(method,len(spans),**kw)
    # Source spans retain global feature coordinates. No sandhi or accents recomputed.
    return plan,tuple(tuple((spans[i],d.tokens[slice(*spans[i])]) for i in g) for g in plan.groups)

@dataclass(frozen=True)
class Syllable:
    index: int
    vowel: int
    weight: str
    duration: Fraction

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

def assess_metre(frames, metre):
    if metre not in METRES: raise ValueError('unknown regular metre')
    scans=tuple(scan_pada(f) for f in frames)
    actual=tuple(len(s) for s in scans); expected=METRES[metre]
    return {'actual':actual,'expected':expected,'delta':sum(actual)-sum(expected),
            'shape_matches':actual==expected,
            'count_variant':('nicrt' if sum(actual)==sum(expected)-1 else
                             'bhurij' if sum(actual)==sum(expected)+1 else None)
                            if len(actual)==len(expected) else None,
            'weights':tuple(''.join(x.weight for x in s) for s in scans)}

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

def packed_word(raw, index):
    """BitEngine-compatible counted packed view, excludes feature metadata."""
    d=_document(raw); a,b=word_spans(raw)[index]
    return b-a,pack_tokens(d.tokens[a:b])

def verify_order(plan, observed):
    """Validate explicit position groups against a selected scheduler, without
    claiming recovery of every possible corruption or recognizing audio.
    """
    expected=plan.groups
    count=0
    for i, group in enumerate(observed):
        count=i+1
        if i>=len(expected):
            return (False,i,'unexpected group')
        if tuple(group)!=expected[i]:
            return (False,i,'position or group boundary mismatch')
    if count!=len(expected):
        return (False,count,'missing group')
    return (True,None,'exact scheduled order')
