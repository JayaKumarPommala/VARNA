"""Validate private recording artifacts without interpreting Sanskrit labels.
Run: python -m vrc_engine.reference_validation PROFILE_DIR --inputs FILES...
"""
import argparse
import csv
import hashlib
import json
from math import isfinite, log2, sqrt
from pathlib import Path
from statistics import median

def validate_directory(directory, inputs):
    root=Path(directory)
    metadata=json.loads((root/'profiles.json').read_text(encoding='utf-8'))
    records=metadata['records']
    if not 1<=len(records)<=20 or len(records)!=len(inputs):
        raise ValueError('profile/input count mismatch')
    frames=accepted=0
    durations=[]
    for k,(r,p) in enumerate(zip(records,inputs),1):
        fid=f'ref{k:02}'
        p=Path(p)
        with p.open('rb') as f: digest=hashlib.file_digest(f,'sha256').hexdigest()
        if r['id']!=fid or r['source_sha256']!=digest:
            raise ValueError('source digest or record ordering mismatch')
        if any(r['linguistic'][key]!='UNALIGNED' for key in
                ('phoneme_labels','lexical_svara_labels','matra_lengths')):
            raise ValueError('unaligned data must not assert linguistic labels')
        last=-1.0; pitches=[]; n=0; duration=r['analyzed_duration_s']
        if not isinstance(duration,(int,float)) or not isfinite(duration) or not 0<duration<=600:
            raise ValueError('invalid decoded duration')
        with (root/f'{fid}_frames.csv').open(newline='') as f:
            for row in csv.DictReader(f):
                n+=1
                if n>30_001: raise ValueError('frame budget exceeded')
                t=float(row['time_s'])
                if not last<t<=duration or (last>=0 and abs(t-last-0.02)>1e-5):
                    raise ValueError('frame timing invalid')
                last=t
                flag=float(row['f0_agreement'])
                if flag not in (0,1): raise ValueError('invalid agreement flag')
                if flag==1:
                    a,b,c=(float(row[key]) for key in ('f0_raw_hz','f0_lowpass_hz','f0_consensus_hz'))
                    if not all(isfinite(v) and 65<=v<=500 for v in (a,b,c)):
                        raise ValueError('F0 outside analysis bounds')
                    if abs(12*log2(a/b))>0.600001 or abs(c-sqrt(a*b))>2e-6:
                        raise ValueError('pitch consensus contradicted')
                    pitches.append(c)
                elif row['f0_consensus_hz']!='': raise ValueError('unsupported F0 emitted')
        if n!=r['frames'] or not pitches:
            raise ValueError('frame count mismatch or no accepted pitch')
        if abs(median(pitches)-r['pitch']['median_hz'])>1e-5 or abs(len(pitches)/n-r['pitch']['pitch_agreement_fraction'])>1e-9:
            raise ValueError('profile aggregate differs from frame data')
        with (root/f'{fid}_segments.csv').open(newline='') as f:
            for row in csv.DictReader(f):
                start,end,length=(float(row[q]) for q in ('start_seconds','end_seconds','duration_seconds'))
                if not all(map(isfinite,(start,end,length))) or not 0<=start<end<=duration or abs(end-start-length)>1e-4:
                    raise ValueError('candidate segment interval invalid')
                if row['category'] not in ('low_energy_pause_candidate','voiced_run_candidate'):
                    raise ValueError('unexpected or linguistically unverified segment label')
        frames+=n; accepted+=len(pitches); durations.append(duration)
    return {'recordings':len(records),'duration_s':round(sum(durations),6),'frames':frames,
            'accepted_pitch_frames':accepted,'source_digests_verified':len(records),
            'phoneme_alignment':'UNALIGNED','svara_alignment':'UNALIGNED','certified':False}

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory',type=Path)
    parser.add_argument('--inputs',nargs='+',required=True,type=Path)
    args=parser.parse_args()
    print(json.dumps(validate_directory(args.directory,args.inputs),indent=2))
if __name__=='__main__':
    main()
