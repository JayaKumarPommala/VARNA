"""Śrutisvara: source-scoped phonetic realization plans over immutable VARṆA.

No waveform synthesis, new native IDs, lexical reconstruction or implied oral
certification. An event is a sidecar instruction, not a replacement RC2 token.
"""
from dataclasses import dataclass
from fractions import Fraction as Q
from hashlib import sha256
from math import isfinite
from .recitation import _document, SHORT, METHODS
from .accents import _accent
from .diagnostics import event, traced
from reference.codec import CodecError, VOWELS

NAME = 'Śrutisvara (श्रुतिस्वर)'
PLACES = ('velar', 'palatal', 'retroflex', 'dental', 'labial')
SPIRANTS = frozenset((43,44,45,46))
FIRST_MUTES = frozenset((0,5,10,15,20))
PAUSES = {'rg': Q(3), 'pada': Q(2), 'vivrtti': Q(1), 'same-pada-vivrtti': Q(1,2)}
# Source category, not a numerical acoustic target. TP II.4–11, 32–44.
@dataclass(frozen=True)
class Articulation:
    place: str
    manner: str
    voiced: bool | None
    aspirated: bool | None
    nasal: bool
    breathy: bool | None

def articulation(t):
    if type(t) is not int or not 0<=t<=52:
        raise ValueError('native sound ID 0–52 required')
    if t<25:
        row, col = divmod(t,5)
        return Articulation(PLACES[row], 'nasal' if col==4 else 'stop',
                            col>=2, col in (1,3) if col!=4 else None,
                            col==4, col==3 if col!=4 else None)
    if t in VOWELS:
        places=('central','central','front','front','back-rounded','back-rounded',
                'vocalic-r','vocalic-r','vocalic-l','vocalic-l','front-mid',
                'diphthong-ai','back-mid-rounded','diphthong-au')
        return Articulation(places[t-25],'vowel',True,None,False,None)
    if t in (39,40,41,42,51,52):
        return Articulation({39:'palatal',40:'retroflex/alveolar',41:'dental',
            42:'labiodental',51:'retroflex',52:'retroflex'}[t],
            'liquid' if t in (40,41,51,52) else 'glide',True,
            True if t==52 else None,False,True if t==52 else None)
    if t==47: return Articulation('context-dependent','anusvara',None,None,True,None)
    return Articulation({43:'palatal',44:'retroflex',45:'dental',46:'glottal',
        48:'context-dependent',49:'velar',50:'bilabial'}[t],
        'fricative' if t!=48 else 'visarga', True if t==46 else None if t==48 else False,
        None,False,True if t==46 else None)

@dataclass(frozen=True)
class Segment:
    index: int
    native_id: int
    articulation: Articulation
    matra: Q | None
    accent: str
    realization: str
    source: str

@dataclass(frozen=True)
class SurfaceEvent:
    index: int                    # anchor in original RC2
    kind: str
    value: str
    matra: Q | None                # None = quantitatively unresolved
    source: str
    status: str                   # structural or conditional; never certified

@dataclass(frozen=True)
class Realization:
    name: str
    profile: str
    patha: str
    source_sha256: str
    segments: tuple
    events: tuple
    unresolved: tuple
    base_matra_ms: float | None
    certified: bool = False

    @property
    def timing_complete(self):
        return not self.unresolved and all(s.matra is not None for s in self.segments) and all(
            e.matra is not None for e in self.events if e.kind in ('pause','svarabhakti','extension'))
    @property
    def nominal_matra(self):
        # Nominal quantities, NOT a contiguous acoustic timeline: fractional
        # additions may overlap and are never arbitrarily stolen from a cluster.
        if not self.timing_complete:
            return None
        return sum((s.matra for s in self.segments), Q()) + sum(
            (e.matra for e in self.events if e.kind=='pause'),Q())

def _duration(t, fields):
    if t in VOWELS: return Q(fields.get(1,1 if t in SHORT else 2))
    return Q(1) if t==47 else Q(1,2)

def _label(a):
    if a.mark in (1,2): return 'unknown'
    if a.svara==1: return 'udatta'
    if a.svara==2: return 'anudatta'
    if a.svara==3: return {1:'independent-svarita',2:'dependent-svarita'}.get(a.subtype,'svarita')
    return 'unknown'

def _lexical_surfaces(labels, terminal_known=False):
    """TP XIV.29–31, XXI.10–11 restricted to explicitly joined lexical sequences.
    Unknowns reset context; do not promote unmarked vowels or guess kampa.
    """
    out=list(labels)
    for i,label in enumerate(labels):
        if label!='anudatta': continue
        nxt=labels[i+1] if i+1<len(labels) else None
        if (nxt is None and not terminal_known) or nxt in ('udatta','independent-svarita','svarita','dependent-svarita','unknown'):
            continue  # a following accent or unknown blocks the derived label
        if i and labels[i-1]=='udatta': out[i]='dependent-svarita'
        elif i and out[i-1] in ('independent-svarita','svarita','dependent-svarita','pracaya'):
            out[i]='pracaya'
    return out

@traced
def realize(raw, *, profile, patha='samhita', accent_basis='unresolved',
            connected_words=(), pause_at=None, base_matra_ms=None,
            nasal_glides='unresolved', vedavms=False, visarga_clear=()):
    """Read an already-surface RC2 frame; no automatic lexical sandhi.

    profile: 'taittiriya' requires asserted native profile 4; 'classical'
    requires compute profile 0 or archive profile 128 (no Vedic school asserted). Other Vedic profiles remain explicitly unsupported.
    connected_words: indices of ID54 boundaries with independently established
    continuity. pause_at: explicit position BEFORE a token, or len(tokens),
    with a verified TP22.13 category. Spaces/dandas do not imply categories.
    nasal_glides: 'assimilation' or 'retain' chooses TP5.30 teacher alternative.
    vedavms: opt-in to pedagogical gm/gg and l-svarabhakti proposals.
    visarga_clear: explicit anchors where TP 9.2 eligibility and teacher
    exceptions are established by a witness (conditional overlay only).
    """
    if type(raw) is not bytes or len(raw)>16_000_000: raise ValueError('bounded immutable RC2 frame required')
    if profile not in ('taittiriya','classical'): raise CodecError(14,11,'realization profile not established')
    if patha not in METHODS: raise ValueError('unknown patha')
    if profile=='classical' and patha!='samhita': raise ValueError('classical connected verse only')
    if accent_basis not in ('lexical','surface','unresolved'): raise ValueError('unknown accent basis')
    if nasal_glides not in ('unresolved','assimilation','retain') or type(vedavms) is not bool:
        raise ValueError('invalid teacher convention')
    if profile!='taittiriya' and (vedavms or nasal_glides!='unresolved'):
        raise ValueError('Taittiriya-specific option in classical mode')
    if base_matra_ms is not None and (type(base_matra_ms) not in (int,float) or
          not isfinite(base_matra_ms) or not 0<base_matra_ms<=10000): raise ValueError('finite positive tempo required')
    d=_document(raw); ts=d.tokens; n=len(ts)
    if n>100_000: raise CodecError(22,4,'realization token budget exceeded')
    if d.profile not in ((4,) if profile=='taittiriya' else (0,128)): raise CodecError(14,11,'profile mismatch')
    if not n: raise ValueError('empty frame')
    connected=set()
    for k,i in enumerate(connected_words):
        if k>=n or type(i) is not int or not 0<i<n-1 or ts[i]!=54 or ts[i-1]>52 or ts[i+1]>52:
            raise ValueError('invalid explicit connected word boundary')
        connected.add(i)
    if pause_at is None: pause_at={}
    if not isinstance(pause_at,dict) or len(pause_at)>n+1: raise ValueError('pause map required')
    for i,kind in pause_at.items():
        if type(i) is not int or not 0<=i<=n or kind not in PAUSES or profile!='taittiriya':
            raise ValueError('explicit TP pause requires valid Taittiriya position and category')
        if i in connected or i-1 in connected: raise ValueError('pause conflicts with continuity')
        if kind in ('rg','pada') and 0<i<n and ts[i]<53 and ts[i-1]<53:
            raise ValueError('verse/pada pause requires a structural or terminal boundary')
        if kind in ('vivrtti','same-pada-vivrtti'):
            a=i-1
            b=i
            if kind=='vivrtti':
                if a>=0 and ts[a]==54: a-=1
                if b<n and ts[b]==54: b+=1
            if a<0 or b>=n or ts[a] not in VOWELS or ts[b] not in VOWELS:
                raise ValueError('hiatus pause requires adjacent vowel nuclei')
    if patha=='pada' and connected: raise ValueError('pada does not join word boundaries')
    clear=set()
    for count,i in enumerate(visarga_clear):
        if count>=n or type(i) is not int or not 0<=i<n or ts[i]!=48 or profile!='taittiriya':
            raise ValueError('invalid explicit visarga eligibility anchor')
        clear.add(i)
    features={f.index:f for f in d.features}
    events=[]; unresolved=[]; segments=[]
    def issue(i, msg): unresolved.append((i,msg))
    def add(i,kind,value,source,matra=None,status='conditional'):
        events.append(SurfaceEvent(i,kind,value,matra,source,status))
    def next_sound(i):
        j=i+1
        while j<n:
            if j in pause_at: return None
            if ts[j]<=52: return j
            if ts[j]==54 and j in connected: j+=1; continue
            return None
        return None
    # Explicit surface inventory stays separate from lexical derivation.
    accents={}
    blocks=[]; block=[]
    for i,t in enumerate(ts):
        if i in pause_at or (t>=53 and i not in connected):
            if block: blocks.append(block); block=[]
        if t in VOWELS:
            a=_accent(i,features.get(i))
            label=_label(a)
            if profile=='classical':
                accents[i]='not-vedic'
                if a.svara or a.recitation or a.contour or a.kampa: issue(i,'Vedic/pitch annotation in classical profile')
            elif accent_basis=='lexical' and not a.recitation and not a.contour and not a.kampa:
                accents[i]=label
                block.append(i)
                if label in ('unknown','svarita','dependent-svarita'): issue(i,'lexical accent unresolved or non-independent')
            elif accent_basis=='surface' and a.svara and not a.kampa and not a.contour:
                accents[i]='surface-'+label
            else:
                accents[i]='unknown'; issue(i,'accent realization not established')
    if block: blocks.append(block)
    if profile=='taittiriya' and accent_basis=='lexical' and patha=='samhita':
        for b in blocks:
            for i,v in zip(b,_lexical_surfaces([accents[i] for i in b], terminal_known=(b[-1]==n-1 and n in pause_at))):
                if v!=accents[i]: add(i,'svara',v,'TP 14.29–31; 21.10–11')
                accents[i]=v
    elif profile=='taittiriya' and accent_basis=='lexical':
        issue(0,'lexical-to-surface derivation outside saṃhitā not established')
    for i,t in enumerate(ts):
        if i in pause_at: add(i,'pause',pause_at[i],'TP 22.13',PAUSES[pause_at[i]],'structural')
        if t>=53:
            if t in (54,56) and i not in pause_at and i+1 not in pause_at and i not in connected:
                issue(i,'boundary duration/continuity unclassified')
            if t==55: issue(i,'avagraha pronunciation requires lexical witness')
            continue
        f=features.get(i); fields=dict(f.fields) if f else {}
        if f and (4 in fields or 5 in fields or any(x.type not in (15,) for x in f.tlvs)):
            issue(i,'additional RC2 phonetic attachment must be interpreted by its source-specific handler')
        dur=_duration(t,fields)
        if f and any(x.type==3 for x in f.tlvs): dur=None
        if fields.get(1,0)>3 and profile=='taittiriya': issue(i,'pluta beyond TP 1.36 needs explicit witness')
        if 2 in fields: add(i,'nasality','explicit-nasalization','RC2 feature 2',status='structural')
        form='native'
        j=next_sound(i); right=ts[j] if j is not None else None
        if profile=='taittiriya':
            if t==24 and j is not None and j>i+1 and right<25:
                form='homorganic-nasal'; add(i,'nasal',str((right//5)*5+4),'TP 5.27')
            elif t==24 and j is not None and j>i+1 and right in (39,41,42):
                if right==41 or nasal_glides=='assimilation':
                    form='nasalized-glide'; add(i,'nasal',str(right),'TP 5.28–30')
                elif nasal_glides=='unresolved': issue(i,'TP 5.30 y/v teacher alternative unresolved')
            # TP 5.27 directly addresses m, not written anusvara. VedaVMS
            # pedagogical projection stays distinct and requires explicit opt-in.
            elif t==47 and right is not None:
                if right<25 and vedavms:
                    form='homorganic-nasal'; add(i,'nasal',str((right//5)*5+4),'VedaVMS 2.3')
                    dur=None; issue(i,'surface nasal acoustic quantity not established')
                elif right in SPIRANTS or right==40:
                    if vedavms:
                        k=next_sound(j)
                        form='gg' if right in SPIRANTS and k is not None and ts[k] in (*range(25),*range(39,47),51,52) else 'gm'
                        add(i,'nasal',form,'VedaVMS 4.1, 4.4 — candidate; not literal consonants')
                        dur=None; issue(i,'gm/gg length, accent and exceptions need witness')
                    else: issue(i,'school-specific anusvara realization unresolved')
            if t==40 and right in SPIRANTS:
                k=next_sound(j)
                if patha=='krama' and k is None:
                    issue(i,'TP 21.16 krama lookahead missing')
                elif patha=='krama' and ts[k] in FIRST_MUTES:
                    add(i,'exception','no-svarabhakti','TP 21.16',status='structural')
                else:
                    add(i,'svarabhakti','r-vocalic-transition','TP 21.15'); issue(i,'svarabhakti duration/accent unresolved')
            if t==41 and right in (43,46) and vedavms:
                add(i,'svarabhakti','l-vocalic-transition','VedaVMS 5.2 — candidate')
                issue(i,'l-svarabhakti lexical exceptions/duration unresolved')
        # Keep explicit jihvamuliya / upadhmaniya. Never replace visarga by a
        # literal extra vowel, and do not infer a teacher's variant from context.
        if t==48 and profile=='taittiriya':
            if right in (0,1,5,6,10,11,15,16,20,21,43,44,45):
                k=next_sound(j)
                if right==0 and k is not None and ts[k]==44:
                    add(i,'exception','retain-visarga-before-kṣ','TP 9.3',status='structural')
                elif i in clear:
                    target={0:49,1:49,5:43,6:43,10:44,11:44,15:45,16:45,
                            20:50,21:50,43:43,44:44,45:45}[right]
                    form='homorganic-fricative'
                    add(i,'visarga',str(target),'TP 9.2–6; explicit eligibility')
                else:
                    add(i,'visarga','contextual-fricative-candidate','TP 9.1–6; VedaVMS 6.6')
                    issue(i,'visarga substitution requires school/lexical witness')
            elif right is None:
                add(i,'visarga','terminal-coloring-candidate','VedaVMS 5.4')
                issue(i,'terminal visarga coloration/duration not inferred')
        a=articulation(t)
        if fields.get(2): a=Articulation(a.place,a.manner,a.voiced,a.aspirated,True,a.breathy)
        source='TP 1.31–37; 2.4–48' if profile=='taittiriya' else 'classical engineering quantity convention'
        segments.append(Segment(i,t,a,dur,accents.get(i,'not-applicable'),form,source))
    if n in pause_at: add(n,'pause',pause_at[n],'TP 22.13',PAUSES[pause_at[n]],'structural')
    event('srutisvara_summary',profile=profile,patha=patha,segments=len(segments),events=len(events),unresolved=len(unresolved))
    return Realization(NAME,profile,patha,sha256(raw).hexdigest(),tuple(segments),tuple(events),tuple(unresolved),base_matra_ms)

@traced
def realize_bundle(bundle, *, profile, **options):
    """Use a validated adapter envelope and retain its asserted notation basis."""
    from reference.adapters import Bundle
    if not isinstance(bundle, Bundle): raise TypeError('adapter Bundle required')
    checked=Bundle.from_bytes(bundle.to_bytes())
    inferred={'lexical':'lexical','rigvedic-bars':'surface'}.get(checked.notation,'unresolved')
    if 'accent_basis' in options and options['accent_basis']!=inferred:
        raise ValueError('adapter notation basis mismatch')
    options['accent_basis']=inferred
    return realize(checked.wire,profile=profile,**options)
