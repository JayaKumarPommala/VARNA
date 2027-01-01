"""Read-only pāṭha plans, chandas and accent audit over VARṆA RC2.

Plans are index groups, not certified recitation audio or newly sandhied text.
No change to the codec or source frames. See docs/VARNA_v0.2_Recitation.md.
"""
from .diagnostics import event, traced
import logging
from dataclasses import dataclass
from itertools import zip_longest
from reference.codec import CodecError, decode, pack_tokens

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

@traced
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
    event('plan_summary',method=method,words=n,groups=len(groups),positions=total,covered=len(covered))
    return Plan(method,tuple(groups),method in ('pada','mala','rekha'),covered,
                len(covered)==n,'complete windows only; no traditional ending asserted')

def _document(raw):
    d=decode(raw,require_unique=True)
    if any(t in (53,57,58,59,60,61,62,63) for t in d.tokens):
        raise CodecError(19,12,'unresolved or non-native position; no silent projection')
    if any(t.type==5 for f in d.features for t in f.tlvs):
        raise CodecError(19,12,'ambiguous source; no silent projection')
    return d

@traced
def word_spans(raw):
    """Only a counted, explicitly separated pada source, NOT automatic sandhi splitting."""
    return _word_spans(_document(raw))

def _word_spans(d):
    start=0; out=[]
    for i,t in enumerate(d.tokens):
        if t==56:
            raise ValueError('select one recitation unit without verse delimiters')
        if t==54:
            if i==start: raise ValueError('empty pada')
            out.append((start,i)); start=i+1
    if start==len(d.tokens): raise ValueError('empty final pada')
    out.append((start,len(d.tokens)))
    return tuple(out)

@traced
def plan_frame(raw, method, *, max_projected_tokens=MAX_POSITIONS, **kw):
    d=_document(raw); spans=_word_spans(d); plan=schedule(method,len(spans),**kw)
    if type(max_projected_tokens) is not int or max_projected_tokens<1:
        raise ValueError('positive projection budget required')
    total=sum(spans[i][1]-spans[i][0] for group in plan.groups for i in group)
    if total>min(max_projected_tokens,MAX_POSITIONS):
        raise CodecError(22,4,'projected token budget exceeded')
    # Store each source word once, retain global coordinates.
    words=tuple((span,d.tokens[slice(*span)]) for span in spans)
    event('projection_summary',projected_tokens=total)
    return plan,tuple(tuple(words[i] for i in g) for g in plan.groups)

@traced
def packed_word(raw, index):
    """BitEngine-compatible counted packed view, excludes feature metadata."""
    d=_document(raw); spans=_word_spans(d)
    if type(index) is not int or not 0<=index<len(spans):
        raise IndexError('word index outside zero-based spans')
    a,b=spans[index]
    return b-a,pack_tokens(d.tokens[a:b])

@traced
def verify_order(plan, observed):
    """Validate explicit position groups against a selected scheduler, without
    claiming recovery of every possible corruption or recognizing audio.
    """
    expected=plan.groups
    count=0
    for i, group in enumerate(observed):
        count=i+1
        if i>=len(expected):
            event('order_mismatch',logging.WARNING,group=i,reason='unexpected group')
            return (False,i,'unexpected group')
        sentinel=object()
        if any(type(x) is not int or x!=y for x,y in zip_longest(group,expected[i],fillvalue=sentinel)):
            event('order_mismatch',logging.WARNING,group=i,reason='position or group boundary mismatch')
            return (False,i,'position or group boundary mismatch')
    if count!=len(expected):
        event('order_mismatch',logging.WARNING,group=count,reason='missing group')
        return (False,count,'missing group')
    return (True,None,'exact scheduled order')
