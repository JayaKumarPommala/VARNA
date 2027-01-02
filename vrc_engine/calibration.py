"""Acoustic/linguistic validation is deliberately separate from phonetic rules.

Unaligned recording features cannot certify varṇa, svara or mātrā. An explicitly
reviewed, time-aligned annotation is required for measurements against a plan.
"""
from dataclasses import dataclass
from math import isfinite, log2
from statistics import median
from .srutisvara import Realization
from reference.codec import VOWELS
from .diagnostics import traced, event

@dataclass(frozen=True)
class Observation:
    index: int
    native_id: int
    start_ms: float
    end_ms: float
    f0_hz: float | None = None
    # Optional manually reviewed identification; not an inferred acoustic label.
    place: str | None = None
    voiced: bool | None = None
    aspirated: bool | None = None
    nasal: bool | None = None

def _finite(x):
    return type(x) in (int,float) and isfinite(x)

@traced
def compare_aligned(plan, observations, *, source_sha256, duration_ms, witness,
                    recording_sha256, pause_observations=None):
    """Compare a human-reviewed alignment to a realization plan.

    The witness identifies the annotation, not automatic evidence of its truth.
    Returns diagnostics; never certifies a reciter or silently fills missing IDs.
    The duration model uses the median of observed short/long vowel unit times;
    leave-one-out prediction errors avoid evaluating a sample against itself.
    """
    if not isinstance(plan,Realization) or plan.source_sha256!=source_sha256:
        raise ValueError('alignment must refer to the exact RC2 source')
    if not isinstance(witness,str) or not witness.strip() or len(witness)>4096:
        raise ValueError('explicit alignment witness required')
    if not isinstance(recording_sha256,str) or len(recording_sha256)!=64 or any(
        c not in '0123456789abcdef' for c in recording_sha256):
        raise ValueError('recording digest required')
    if not _finite(duration_ms) or not 0<duration_ms<=600_000: raise ValueError('invalid duration')
    lookup={s.index:s for s in plan.segments}; rows={}; last=0
    for no,o in enumerate(observations):
        if no>=len(lookup) or not isinstance(o,Observation): raise ValueError('invalid alignment row count/type')
        if type(o.index) is not int or type(o.native_id) is not int or o.index not in lookup or o.index in rows:
            raise ValueError('invalid or repeated source index')
        if rows and o.index<=next(reversed(rows)): raise ValueError('alignment source order contradicted')
        s=lookup[o.index]
        if o.native_id!=s.native_id: raise ValueError('alignment native ID mismatch')
        if not all(_finite(x) for x in (o.start_ms,o.end_ms)) or not last<=o.start_ms<o.end_ms<=duration_ms:
            raise ValueError('alignment overlapping/out of time range')
        if o.f0_hz is not None and (not _finite(o.f0_hz) or not 20<=o.f0_hz<=2000): raise ValueError('invalid F0')
        if any(x is not None and type(x) is not bool for x in (o.voiced,o.aspirated,o.nasal)):
            raise ValueError('non-boolean articulatory annotation')
        if o.place is not None and not isinstance(o.place,str): raise ValueError('invalid place')
        rows[o.index]=o; last=o.end_ms
    units={}
    for i,o in rows.items():
        s=lookup[i]
        if s.native_id in VOWELS and s.matra in (1,2):
            units[i]=(o.end_ms-o.start_ms)/float(s.matra)
    # O(n log n) median leave-one-out; avoids quadratic independent fits.
    ordered=sorted((value,i) for i,value in units.items())
    rank={i:k for k,(_,i) in enumerate(ordered)}
    def loo(i):
        n=len(ordered)-1
        if not n: return None
        def kth(k): return ordered[k+(k>=rank[i])][0]
        return kth(n//2) if n%2 else (kth(n//2-1)+kth(n//2))/2
    loo_errors=[abs(units[i]/f-1) for i in units if (f:=loo(i)) is not None]
    tempo=median(units.values()) if units else None
    pitch={}; varna=[]; bala=[]
    for i,o in rows.items():
        s=lookup[i]; a=s.articulation
        if s.realization=='native' and o.place is not None: varna.append(o.place==a.place)
        if s.realization=='native':
            for key in ('voiced','aspirated','nasal'):
                expected=getattr(a,key); actual=getattr(o,key)
                if expected is not None and actual is not None: bala.append(expected==actual)
        if o.f0_hz is not None and s.accent not in ('unknown','not-applicable','not-vedic'):
            pitch.setdefault(s.accent,[]).append(o.f0_hz)
    pitch_med={k:median(v) for k,v in pitch.items()}
    pitch_contrast=None
    if 'udatta' in pitch_med and 'anudatta' in pitch_med:
        pitch_contrast=12*log2(pitch_med['udatta']/pitch_med['anudatta'])
    # Annotated silence is only compared to an explicitly classified pause.
    pmap={e.index:e for e in plan.events if e.kind=='pause'}
    measured=[]
    if pause_observations is None: pause_observations={}
    if not isinstance(pause_observations,dict) or len(pause_observations)>len(pmap): raise ValueError('invalid pause observations')
    for i,length in pause_observations.items():
        if type(i) is not int or i not in pmap or not _finite(length) or not 0<length<=duration_ms:
            raise ValueError('unclassified or invalid observed pause')
        if tempo is not None: measured.append((i,length/tempo,float(pmap[i].matra)))
    report={'source_sha256':source_sha256,'recording_sha256':recording_sha256,
      'aligned_segments':len(rows),'total_segments':len(lookup),
      'varna_place_comparisons':len(varna),'varna_place_matches':sum(varna),
      'bala_feature_comparisons':len(bala),'bala_feature_matches':sum(bala),
      'svara_median_hz_by_label':pitch_med,'udatta_minus_anudatta_semitones':pitch_contrast,
      'matra_estimate_ms':tempo,'matra_calibration_nuclei':len(units),
      'sama_loo_relative_errors_count':len(loo_errors),
      'sama_median_absolute_relative_error':median(loo_errors) if loo_errors else None,
      'santana_pause_matra_comparisons':measured,
      'unresolved_plan_events':len(plan.unresolved),'certified':False}
    event('srutisvara_alignment_summary',aligned=len(rows),total=len(lookup),
          duration_samples=len(units),pause_samples=len(measured))
    return report
