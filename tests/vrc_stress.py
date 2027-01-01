"""Reproducible VRC stress audit (synthetic, not new textual attestations).

python -m tests.vrc_stress [--log /path/to/diagnostics.jsonl]
"""
import argparse
import collections
import json
import logging
import random
from pathlib import Path
from reference.codec import CodecError, Document, Feature, encode, decode
from reference.adapters import ingest
from vrc_engine import *
from vrc_engine.variants import WORDS, WITNESSES

SEED=20261231
def frame(t,p=4,f=()):
    return encode(Document(tuple(t),tuple(f),profile=p))

def oracle(method,n,tracks=2):
    """Independent 1-based definition, converted only at final comparison."""
    words=list(range(1,n+1)); out=[]
    def staff(xs):
        return [g for stop in range(2,len(xs)+1)
                for g in ([xs[j:j+2] for j in range(stop-1)]+[xs[:stop][::-1]])]
    if method=='samhita': out=[words]
    elif method=='pada': out=[[x] for x in words]
    elif method=='krama': out=[words[i:i+2] for i in range(n-1)]
    elif method in ('jata','mala','ghana','shikha'):
        size=2 if method in ('jata','mala') else 3
        for start in range(n-size+1):
            w=words[start:start+size]; pair=w[:2]
            out.extend([pair,pair[::-1],w])
            if method=='ghana': out.extend([w[::-1],w])
    elif method=='rekha':
        width=2; start=0
        while start+width<=n:
            w=words[start:start+width]; out.extend([w,w[::-1],w[:2]])
            start+=1; width+=1
    elif method=='dhvaja':
        pairs=[words[i:i+2] for i in range(n-1)]
        out=[p for a,b in zip(pairs,reversed(pairs)) for p in (a,b)]
    elif method=='danda': out=staff(words)
    elif method=='ratha':
        width=n//tracks
        parts=[staff(words[i:i+width]) for i in range(0,n,width)]
        out=[g for step in zip(*parts) for g in step]
    return tuple(tuple(i-1 for i in g) for g in out)

def run():
    rng=random.Random(SEED); counts=collections.Counter(); outcomes=collections.Counter()
    def check(condition,category):
        if not condition: raise AssertionError((category,counts[category]))
        counts[category]+=1
    def expected_rejection(call,status,category):
        try: call()
        except CodecError as e:
            check(int(e.status)==status,category); outcomes[str(int(e.status))]+=1
        else: raise AssertionError((category,'accepted blocked input'))
    # Compare complete schedules against independent numeric implementation.
    for n in range(1,129):
        for m in METHODS:
            for tracks in ((2,3,4) if m=='ratha' else (2,)):
                if m=='ratha' and (n%tracks or n//tracks<2): continue
                got=schedule(m,n,tracks=tracks); want=oracle(m,n,tracks)
                check(got.groups==want,'schedule_oracle')
    # Corrupt every event in representative group schedules, one at a time.
    for m in METHODS:
        plan=schedule(m,12)
        for i,g in enumerate(plan.groups):
            for replacement in (g+(999,),g[:-1],(999,)+g[1:]):
                check(not verify_order(plan,plan.groups[:i]+(replacement,)+plan.groups[i+1:])[0],'order_mutations')
        check(verify_order(plan,plan.groups)[0],'order_controls')
    # Exhaust all native IDs (0..52) at both sides under profile 4.
    # Independent literal answer table, not the engine's _tp_vowel.
    answers={(a,b):out for vowels,out in (((25,26),26),((27,28),28),((29,30),30))
             for a in vowels for b in vowels}
    for a in (25,26):
        answers.update({(a,b):v for b,v in ((27,35),(28,35),(29,37),(30,37),(35,36),(36,36),(37,38),(38,38))})
    frames={i:frame([i]) for i in range(53)}
    for a in frames:
        for b in frames:
            if (a,b) in answers:
                got=project_join(frames[a],frames[b],eligibility='attested-clear')
                check(got.projected==(answers[a,b],) and got.accent is None,'sandhi_positive')
            else:
                expected_rejection(lambda:project_join(frames[a],frames[b],eligibility='attested-clear'),14,'sandhi_blocked')
    for p in (0,1,2,3,5,6,7,8,9,10,11,12,128):
        # Archive-only profile IDs are encoded in Archive mode.
        def pf(i): return encode(Document((i,),mode=1,profile=p,source=b'x')) if p in (5,6,7,8,9,10,12,128) else frame([i],p)
        for a,b in answers:
            expected_rejection(lambda:project_join(pf(a),pf(b),eligibility='attested-clear'),14,'school_isolation')
    # Lexical class combinations; no promotion of unknown or surface notation.
    for a in range(4):
        for b in range(4):
            x=frame([25],f=(Feature(0,((0,a),)),) if a else ())
            y=frame([27],f=(Feature(0,((0,b),)),) if b else ())
            for basis in ('lexical','rigvedic-bars','unresolved'):
                got=project_join(x,y,eligibility='attested-clear',accent_basis=basis)
                want=1 if basis=='lexical' and (a,b) in ((1,1),(1,2),(2,1)) else None
                check(got.accent==want,'accent_matrix')
    # Independent metrical oracle over generated legal syllable shapes.
    for _ in range(1000):
        tokens=[]; weights=[]; durations=[]
        for i in range(rng.randrange(1,20)):
            v=rng.randrange(25,39); c=rng.randrange(0,3)
            tokens.append(v); tokens.extend([0]*c)
            weights.append('G' if v not in (25,27,29,31,33) or c>=2 else 'L')
            durations.append(1 if v in (25,27,29,31,33) else 2)
        if tokens[-1]==0: weights[-1]='G'
        scan=scan_pada(frame(tokens)); check(tuple(x.weight for x in scan)==tuple(weights) and tuple(x.duration for x in scan)==tuple(durations),'metrical_oracle')
    # Corrupt real and synthetic frames by truncation and individual bit changes.
    # Some changes are valid frames: count them, do NOT mislabel undetectable payload
    # changes as rejected corruption (RC2 CRC covers the header).
    samples=[frame([25,54,27]),frame([25],f=(Feature(0,((0,1),(3,1),(5,2))),)),
             ingest('तत्स॑वि॒तुर्वरे॑ण्यं','devanagari',notation='rigvedic-bars',profile=1).wire,
             ingest(' '.join(WORDS),'devanagari',profile=1).wire]
    for raw in samples:
        receipt=seal_frame(raw)
        check(verify_frame(raw,receipt)==raw,'integrity_positive')
        variants=[raw[:n] for n in range(len(raw))]
        variants += [raw[:i]+bytes([raw[i]^(1<<bit)])+raw[i+1:] for i in range(len(raw)) for bit in range(8)]
        for v in variants:
            try: verify_frame(v,receipt)
            except IntegrityError: check(True,'integrity_rejected_mutations')
            else: raise AssertionError('altered frame passed trusted receipt')
            try: d=decode(v,require_unique=True)
            except CodecError as e:
                expected_rejection(lambda:accent_inventory(v),int(e.status),'codec_fault_propagation')
            else:
                if any(t in (53,57,58,59,60,61,62,63) for t in d.tokens) or any(t.type==5 for f in d.features for t in f.tlvs):
                    expected_rejection(lambda:accent_inventory(v),19,'vrc_blocked_valid_frames')
                else:
                    check(tuple(x.index for x in accent_inventory(v))==tuple(i for i,t in enumerate(d.tokens) if 25<=t<=38),'valid_mutations')
                    check(True,'valid_mutations_caught_by_receipt')
        check(raw==bytes(raw),'immutable_inputs')
    # Typed witness corruption, not phonetic or acoustic validation.
    raw=ingest(' '.join(WORDS),'devanagari',profile=1).wire
    for name in WITNESSES:
        plan=witness_plan(raw,name)
        for i in range(len(plan.events)):
            check(not verify_events(plan,plan.events[:i]+plan.events[i+1:]),'witness_event_deletions')
    return {'seed':SEED,'checks':sum(counts.values()),'categories':dict(sorted(counts.items())),
            'expected_rejection_statuses':dict(sorted(outcomes.items())),'failures':0}

def main():
    parser=argparse.ArgumentParser(description=__doc__); parser.add_argument('--log',type=Path)
    args=parser.parse_args()
    handler=None
    if args.log:
        handler=logging.FileHandler(args.log,mode='w',encoding='utf-8')
        handler.setFormatter(JSONFormatter()); LOGGER.addHandler(handler); LOGGER.setLevel(logging.DEBUG)
    try: print(json.dumps(run(),indent=2))
    finally:
        if handler: LOGGER.removeHandler(handler); handler.close()
if __name__=='__main__': main()
