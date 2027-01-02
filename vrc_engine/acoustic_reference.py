#!/usr/bin/env python3
"""Śrutisvara acoustic feature extraction, not a Sanskrit phone/svara recognizer.
Requires Python 3, NumPy, SciPy, FFmpeg and local authorized recordings.
Run: python -m vrc_engine.acoustic_reference --inputs FILE1 ... FILE6 --output PRIVATE_DIR
"""
import argparse, csv, hashlib, json, math, subprocess
from pathlib import Path
import numpy as np
from scipy.signal import correlate, butter, sosfiltfilt, find_peaks
from scipy.ndimage import gaussian_filter1d
from scipy.fft import dct
from scipy.linalg import solve_toeplitz

FS=16000; H=320; N=960; L=350
def digest(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1<<20),b''): h.update(b)
 return h.hexdigest()
def wav(p):
 if not p.is_file() or p.stat().st_size>128*1024*1024: raise ValueError('bounded local audio file required')
 # Bound decoding and reject rather than silently truncate.
 data=subprocess.check_output(['ffmpeg','-nostdin','-v','error','-i',str(p.resolve()),'-t','601','-ac','1','-ar',str(FS),'-f','f32le','-'],timeout=120)
 x=np.frombuffer(data,dtype='<f4').astype(float)
 if not N<=len(x)<=600*FS or not np.isfinite(x).all(): raise ValueError('invalid audio duration or samples')
 return x
def db(a):return 20*np.log10(max(float(a),1e-12))
def pitch(f):
 b=f[:N-L]; k=len(b)
 corr=correlate(f,b,mode='valid',method='fft')
 sums=np.r_[0,np.cumsum(f*f)]
 d=np.maximum(0,np.dot(b,b)+sums[k:k+L+1]-sums[:L+1]-2*corr)[1:]
 cm=d*np.arange(1,L+1)/np.maximum(np.cumsum(d),1e-12)
 lo=int(FS/500); hi=int(FS/65); j=lo-1
 while j<hi-1 and cm[j]>.15:j+=1
 if j>=hi-1:return np.nan,np.nan
 while j+1<hi and cm[j+1]<cm[j]:j+=1
 lag=j+1
 if 0<j<len(cm)-1:
  c=cm[j-1:j+2]; den=c[0]-2*c[1]+c[2]
  if den>0:lag+=.5*(c[0]-c[2])/den
 return (FS/lag,1-cm[j]) if 65 <= FS/lag <= 500 else (np.nan,np.nan)
def mel(m): return 2595*np.log10(1+m/700)
def hz(m): return 700*(10**(m/2595)-1)
FF=np.fft.rfftfreq(1024,1/FS)
MELS=hz(np.linspace(mel(80),mel(7600),28))
FB=np.maximum(0,np.minimum((FF[None,:]-MELS[:-2,None])/(MELS[1:-1,None]-MELS[:-2,None]),(MELS[2:,None]-FF[None,:])/(MELS[2:,None]-MELS[1:-1,None])))
W=np.hanning(N)
def acoustics(f):
 sp=np.abs(np.fft.rfft(f*W,n=1024))**2
 p=sp.sum()+1e-20; cent=(FF*sp).sum()/p
 band=lambda low,high: float(sp[(FF>=low)&(FF<high)].sum()/p)
 mfcc=dct(np.log(np.maximum(FB@sp,1e-20)),type=2,norm='ortho')[1:13]
 flat=float(np.exp(np.mean(np.log(sp+1e-20)))/(np.mean(sp)+1e-20))
 zcr=np.mean(np.diff(np.signbit(f))!=0)
 return cent,band(0,1000),band(1000,3000),band(3000,8000),flat,zcr,mfcc
def formants(f):
 # LPC resonance candidates; not validated phoneme/formant labels.
 a=np.r_[f[0],f[1:]-.97*f[:-1]]*W
 r=np.array([np.dot(a[:N-j],a[j:]) for j in range(17)])
 if r[0]<1e-10:return [np.nan]*3
 try: coef=np.r_[1.,-solve_toeplitz(r[:-1],r[1:])]
 except (np.linalg.LinAlgError,ValueError):return [np.nan]*3
 roots=np.roots(coef); roots=roots[np.imag(roots)>0]
 hz0=np.angle(roots)*FS/(2*np.pi); bw=-np.log(np.maximum(np.abs(roots),1e-12))*FS/np.pi
 vals=np.sort(hz0[(hz0>200)&(hz0<3800)&(bw>20)&(bw<450)])
 return list(vals[:3])+[np.nan]*max(0,3-len(vals))
def runs(mask,min_frames=1):
 starts=np.flatnonzero(np.diff(np.r_[False,mask,False].astype(int))==1)
 ends=np.flatnonzero(np.diff(np.r_[False,mask,False].astype(int))==-1)
 return [(int(a),int(b)) for a,b in zip(starts,ends) if b-a>=min_frames]
def pct(z,qs):
 z=np.asarray(z);z=z[np.isfinite(z)]
 return [float(v) for v in np.percentile(z,qs)] if len(z) else [None]*len(qs)
def nullable(z):
 return None if not np.isfinite(z) else float(z)
def extract(p,out,idx):
 x=wav(p)
 filt=sosfiltfilt(butter(4,1000,fs=FS,output='sos'),x)
 t=[]; rms=[]; rawf=[]; filtf=[]; c1=[];c2=[]; acoustic=[];foam=[]
 for i in range(0,len(x)-N+1,H):
  f=x[i:i+N].copy();f-=f.mean()
  f2=filt[i:i+N].copy();f2-=f2.mean()
  a=np.sqrt(np.mean(f*f)); rms.append(a); t.append((i+N/2)/FS)
  if a<.003:
   rawf.append(np.nan);filtf.append(np.nan);c1.append(np.nan);c2.append(np.nan)
  else:
   v,k=pitch(f);w,h=pitch(f2);rawf.append(v);filtf.append(w);c1.append(k);c2.append(h)
  acoustic.append(acoustics(f))
  foam.append(formants(f) if a>.004 else [np.nan]*3)
 t=np.array(t); rms=np.array(rms); a=np.array(rawf); b=np.array(filtf); c1=np.array(c1); c2=np.array(c2); fo=np.array(foam)
 agree=np.isfinite(a)&np.isfinite(b)&(np.abs(12*np.log2(a/b))<=.6)
 # A conservative consensus profile. Agreement is not proof of exact f0.
 f0=np.where(agree,np.sqrt(a*b),np.nan); median=float(np.nanmedian(f0))
 if not np.isfinite(median):raise ValueError(f'no consensus pitch {p}')
 sem=12*np.log2(f0/median); audible=rms>=max(.003,np.percentile(rms,90)*.10)
 pause=runs(~audible,10)
 # candidate voiced runs are observations, not syllables/vowels.
 vr=runs(agree,3)
 # robust pitch peak histogram, not lexical Vedic svara identification.
 h,edges=np.histogram(sem[np.isfinite(sem)],bins=np.arange(-20,20.25,.25))
 sm=gaussian_filter1d(h.astype(float),1.4)
 pk,_=find_peaks(sm,prominence=max(sm)*.08,distance=4)
 peaks=sorted(pk,key=lambda j:sm[j],reverse=True)[:5]
 with (out/f'ref{idx:02d}_frames.csv').open('w',newline='') as fh:
  wr=csv.writer(fh);wr.writerow(['time_s','rms_dbfs','active_energy','f0_raw_hz','f0_lowpass_hz','confidence_raw','confidence_lowpass','f0_consensus_hz','relative_semitones','f0_agreement','spectral_centroid_hz','energy_fraction_0_1khz','energy_fraction_1_3khz','energy_fraction_3_8khz','spectral_flatness','zero_crossing_rate','lpc_resonance_1_hz','lpc_resonance_2_hz','lpc_resonance_3_hz']+[f'mfcc_{i}' for i in range(1,13)])
  for i in range(len(t)):
   z=acoustic[i]; row=[t[i],db(rms[i]),int(audible[i]),a[i],b[i],c1[i],c2[i],f0[i],sem[i],int(agree[i]),*z[:6],*fo[i],*z[6]]
   wr.writerow([f'{v:.6f}' if np.isfinite(v) else '' for v in row])
 with (out/f'ref{idx:02d}_segments.csv').open('w',newline='') as fh:
  w=csv.writer(fh);w.writerow(['category','start_seconds','end_seconds','duration_seconds','median_consensus_pitch_hz'])
  for cat,rr in [('low_energy_pause_candidate',pause),('voiced_run_candidate',vr)]:
   for start,end in rr:
    med=pct(f0[start:end],[50])[0]
    w.writerow([cat,round(max(0,t[start]-.01),4),round(t[end-1]+.01,4),round((end-start)*H/FS,4),med])
 ac=np.array([v[:6] for v in acoustic]); mf=np.array([v[6] for v in acoustic])
 vdur=[(b-a)*H/FS for a,b in vr]
 pq=pct(f0,[10,25,50,75,90])
 record=dict(id=f'ref{idx:02d}',source_name=p.name,source_sha256=digest(p),analyzed_duration_s=round(len(x)/FS,6),analysis_sample_rate=FS,frame_duration_ms=N/FS*1000,hop_ms=H/FS*1000,frames=len(t),pitch=dict(median_hz=median,p10_p25_p50_p75_p90_hz=pq,raw_median_hz=pct(a,[50])[0],lowpass_median_hz=pct(b,[50])[0],pitch_agreement_fraction=float(agree.mean()),both_estimates_fraction=float((np.isfinite(a)&np.isfinite(b)).mean()),histogram_peak_candidates=[dict(hz=median*2**(((edges[j]+edges[j+1])/2)/12),semitones=(edges[j]+edges[j+1])/2) for j in peaks],reference_status='consensus median, not a verified udātta/tonic'),vocal=dict(rms_dbfs=db(np.sqrt(np.mean(x*x))),peak_dbfs=db(np.max(np.abs(x))),near_fullscale_fraction=float(np.mean(np.abs(x)>=.999)),spectral_centroid_hz_median=pct(ac[agree,0],[50])[0],energy_band_fraction_medians=[pct(ac[agree,i],[50])[0] for i in [1,2,3]],spectral_flatness_median=pct(ac[agree,4],[50])[0],lpc_resonance_candidate_medians_hz=[pct(fo[agree,i],[50])[0] for i in range(3)],mfcc_medians=[pct(mf[agree,i],[50])[0] for i in range(12)]),rhythm=dict(low_energy_pause_candidates=len(pause),total_low_energy_pause_s=sum((b-a)*H/FS for a,b in pause),voiced_run_candidates=len(vr),median_voiced_run_duration_s=pct(vdur,[50])[0],voiced_run_p10_p90_s=pct(vdur,[10,90])),linguistic=dict(phoneme_labels='UNALIGNED',lexical_svara_labels='UNALIGNED',matra_lengths='UNALIGNED',sakha='UNKNOWN',status='Acoustic features only; no claim of transcript, phone segmentation, or correct recitation.'))
 return record
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--inputs',nargs='+',required=True);ap.add_argument('--output',required=True);args=ap.parse_args();out=Path(args.output);out.mkdir(parents=True,exist_ok=False)
 if len(args.inputs)>20: raise ValueError('at most 20 local recordings per private analysis')
 records=[]
 for k,p in enumerate(args.inputs,1):
  r=extract(Path(p),out,k);records.append(r); print(r['source_name'],round(r['pitch']['median_hz'],2),r['pitch']['pitch_agreement_fraction'],flush=True)
 (out/'profiles.json').write_text(json.dumps({'format':'VRC acoustic profile v0.1','records':records},indent=2,ensure_ascii=False,allow_nan=False),encoding='utf-8')
 with (out/'summary.csv').open('w',newline='') as f:
  w=csv.writer(f);w.writerow(['id','filename','duration_s','consensus_median_hz','consensus_p25_hz','consensus_p75_hz','f0_agreement_fraction','median_centroid_hz','rms_dbfs','peak_dbfs','pause_candidates','pause_seconds','voiced_run_candidates','median_voiced_run_s','phonetic_status'])
  for r in records:
   p=r['pitch'];v=r['vocal'];rh=r['rhythm']
   w.writerow([r['id'],r['source_name'],r['analyzed_duration_s'],p['median_hz'],p['p10_p25_p50_p75_p90_hz'][1],p['p10_p25_p50_p75_p90_hz'][3],p['pitch_agreement_fraction'],v['spectral_centroid_hz_median'],v['rms_dbfs'],v['peak_dbfs'],rh['low_energy_pause_candidates'],rh['total_low_energy_pause_s'],rh['voiced_run_candidates'],rh['median_voiced_run_duration_s'],'UNALIGNED'])
if __name__=='__main__':main()
