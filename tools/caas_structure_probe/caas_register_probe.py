"""Fixed-window register diagnostic of the already selected CAAS 1/3 candidate.

No pitch sequences, audio, inferred notes, lyrics, or isolated stems are exported.
Absolute-register features cannot identify a lead instrument or prove melody identity.
No search over alignment, transposition, register boundaries or time scaling.
"""
import argparse
import hashlib
import json
import os
import subprocess
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.error import URLError, HTTPError
from http.client import HTTPException
import numpy as np
from scipy import signal
import caas_music_structure_probe as p
from caas_spatial_probe import spatial_views, decode_stereo

ROOT=Path(__file__).resolve().parents[2]
LEDGER=ROOT/"knowledge/STUDIO_CAAS_SPATIAL_OBSERVATION.v1.json"
TARGET_IDS=("SRCMEDIA-213","SRCMEDIA-216")
ALIGN={"a_start":9.25,"b_start":8.0,"b_time_ratio":0.8,"b_pitch_shift":-1,"bins":12}
VIEWS=("MID_SUM","CENTER_DOMINANT_MASK","SIDE_DIFFERENCE")
BANDS={"LOW_REGISTER":(36,59),"MID_REGISTER":(60,83),"HIGH_REGISTER":(84,95)}
MIN_PITCH=35
MAX_PITCH=97
FRAME=4096
FFT=8192
HOP=220
BIN_SECONDS=.25
MIN_BAND_FRACTION=.03
MIN_POOLED_ENERGY=1e-12
PARAMETERS={"alignment":ALIGN,"views":VIEWS,"bands_midi_indices":BANDS,
            "frame_samples":FRAME,"fft_samples":FFT,"hop_samples":HOP,
            "pitch_min":MIN_PITCH,"pitch_max":MAX_PITCH,"bin_seconds":BIN_SECONDS,
            "min_band_fraction":MIN_BAND_FRACTION,"score":"FIXED_ALIGNED_PER_BIN_CENTERED_COSINE",
            "null":"ELEVEN_CYCLIC_SHIFTS_OF_ALIGNED_12_BIN_OTHER_SEQUENCE_DESCRIPTIVE_ONLY",
            "alignment_search":False,"threshold_candidate":None}

def bind_candidate(doc):
    if doc["existing_case_id"]!="CASE-025" or doc["source"]["workflow_run_id"]!=46855157197:
        raise ValueError("candidate provenance drift")
    c=[x for x in doc["report"]["pairs"] if x["status"]=="ORDERED_CHROMA_SIMILARITY_CANDIDATE"]
    if len(c)!=1 or (c[0]["reference"],c[0]["other"],c[0]["view"])!=(*TARGET_IDS,"CENTER_DOMINANT_MASK"):
        raise ValueError("candidate scope drift")
    b=c[0]["best"]
    if (b["reference_start_seconds"],b["other_start_seconds"],b["other_time_ratio"],
        b["pitch_class_rotation_other_to_reference"],b["reference_bins"],b["score"])!=(9.25,8.,.8,11,12,.912307):
        raise ValueError("candidate alignment drift")
    return c[0]

def extract_registers(x):
    x=np.asarray(x,dtype=float)
    if x.ndim!=1 or len(x)<FRAME or len(x)>40*p.RATE or not np.isfinite(x).all():
        raise ValueError("invalid bounded mono")
    _,times,z=signal.stft(x,fs=p.RATE,nperseg=FRAME,nfft=FFT,noverlap=FRAME-HOP,boundary=None,padded=False)
    m=abs(z)
    out=np.zeros((len(times),MAX_PITCH-MIN_PITCH+1))
    # Parabolic interpolation in log magnitude; only resolved spectral maxima.
    # This measures spectral components, including harmonics, not note fundamentals.
    lo=int(np.floor(55*FFT/p.RATE))
    hi=int(np.ceil(4300*FFT/p.RATE))
    for k in range(len(times)):
        col=m[:,k]
        top=float(col.max())
        if top<1e-6: continue
        idx=signal.find_peaks(col)[0]
        idx=idx[(idx>=lo)&(idx<=hi)&(col[idx]>=.03*top)]
        if not len(idx): continue
        left,center,right=[np.log(np.maximum(col[j],1e-15)) for j in (idx-1,idx,idx+1)]
        denom=left-2*center+right
        delta=np.divide(.5*(left-right),denom,out=np.zeros_like(center),where=abs(denom)>1e-10)
        midi=69+12*np.log2((idx+np.clip(delta,-.5,.5))*p.RATE/FFT/440)
        pitch=np.rint(midi).astype(int)
        keep=(pitch>=MIN_PITCH)&(pitch<=MAX_PITCH)
        np.add.at(out[k],pitch[keep]-MIN_PITCH,col[idx[keep]]**2)
    bins=int(len(x)/p.RATE/BIN_SECONDS)
    pooled=np.zeros((bins,out.shape[1]))
    for k in range(bins):
        selected=(times>=k*BIN_SECONDS)&(times<(k+1)*BIN_SECONDS)
        if selected.any(): pooled[k]=out[selected].sum(axis=0)
    return pooled

def shifted(x,delta):
    y=np.zeros_like(x)
    if not isinstance(delta,int) or abs(delta)>=x.shape[1]:
        raise ValueError("pitch shift outside support")
    if delta>0: y[:,delta:]=x[:,:-delta]
    elif delta<0: y[:,:delta]=x[:,-delta:]
    else: y[:]=x
    return y

def align(a,b,params):
    a,b=np.asarray(a,dtype=float),np.asarray(b,dtype=float)
    if any(v.ndim!=2 or v.shape[1]!=MAX_PITCH-MIN_PITCH+1 or
           not np.isfinite(v).all() or (v<0).any() for v in (a,b)):
        raise ValueError("invalid pitch evidence")
    n=params["bins"]
    ai=round(params["a_start"]/BIN_SECONDS)+np.arange(n)
    pos=params["b_start"]/BIN_SECONDS+params["b_time_ratio"]*np.arange(n)
    low=np.floor(pos).astype(int)
    high=np.ceil(pos).astype(int)
    if min(ai)<0 or min(low)<0 or max(ai)>=len(a) or max(high)>=len(b):
        raise ValueError("alignment outside complete bins")
    f=(pos-low)[:,None]
    return a[ai],shifted((1-f)*b[low]+f*b[high],params["b_pitch_shift"])

def score(a,b,fa,fb):
    av,bv=a-a.mean(axis=1,keepdims=True),b-b.mean(axis=1,keepdims=True)
    norms=np.linalg.norm(av,axis=1)*np.linalg.norm(bv,axis=1)
    valid=(fa>=MIN_BAND_FRACTION)&(fb>=MIN_BAND_FRACTION)&(norms>MIN_POOLED_ENERGY)
    s=np.divide(np.sum(av*bv,axis=1),norms,out=np.zeros_like(norms),where=norms>MIN_POOLED_ENERGY)
    s=np.clip(s[valid],-1,1)
    return s

def fractions(q,total):
    return np.divide(q.sum(axis=1),total,out=np.zeros(len(q)),where=total>MIN_POOLED_ENERGY)

def band_report(a,b):
    total_a,total_b=a.sum(axis=1),b.sum(axis=1)
    rows=[]
    for name,(lo,hi) in BANDS.items():
        av,bv=a[:,lo-MIN_PITCH:hi-MIN_PITCH+1],b[:,lo-MIN_PITCH:hi-MIN_PITCH+1]
        fa,fb=fractions(av,total_a),fractions(bv,total_b)
        real=score(av,bv,fa,fb)
        controls=[]
        for k in range(1,len(a)):
            null=score(av,np.roll(bv,k,axis=0),fa,np.roll(fb,k))
            if len(null)==len(real) and len(null)>=6: controls.append(float(null.mean()))
        ma=float(real.mean()) if len(real)>=6 else None
        q=float(np.quantile(controls,.95)) if len(controls)>=6 else None
        rows.append({"band":name,"eligible_bins":len(real),
            "mean_band_energy_fraction_a":round(float(fa.mean()),6),
            "mean_band_energy_fraction_b":round(float(fb.mean()),6),
            "mean_centered_cosine":None if ma is None else round(ma,6),
            "support_bins_ge_0_8":int(np.count_nonzero(real>=.8)) if ma is not None else None,
            "cyclic_control_count":len(controls),
            "cyclic_q95":None if q is None else round(q,6),
            "score_minus_cyclic_q95":None if ma is None or q is None else round(ma-q,6),
            "status":"REGISTER_SIMILARITY_MEASURED" if ma is not None else "INSUFFICIENT_REGISTER_SUPPORT"})
    return rows

def compare(a,b,params=ALIGN):
    x,y=align(a,b,params)
    return band_report(x,y)

def fetch_retry(name):
    for attempt in range(2):
        try: return p.fetch(name),attempt+1
        except HTTPError: raise
        except (URLError,TimeoutError) as e:
            if attempt or not isinstance(getattr(e,"reason",e),TimeoutError): raise
            time.sleep(2)

def observe():
    doc=json.loads(LEDGER.read_text(encoding="utf-8"))
    candidate=bind_candidate(doc)
    inputs,features=[],{}
    for ident,name,digest,duration in p.TARGETS:
        if ident not in TARGET_IDS: continue
        row={"id":ident,"source_url":p.ORIGIN+name,"expected_sha256":digest,"observed_sha256":None,"status":"INPUT_UNAVAILABLE"}
        try:
            raw,attempts=fetch_retry(name)
            row["fetch_attempts"]=attempts
            row["observed_sha256"]=hashlib.sha256(raw).hexdigest()
            row["status"]="HASH_OR_SIZE_MISMATCH"
            if p.bind(raw,digest):
                row["status"]="DECODE_OR_FEATURE_FAILURE"
                x=decode_stereo(raw,duration)
                v,f,m=spatial_views(x)
                features[ident]={name:extract_registers(v[name]) for name in VIEWS if f[name] is not None and f[name]>=.05}
                row["status"]="HASH_BOUND_REGISTER_FEATURES_MEASURED"
                row["eligible_views"]=list(features[ident])
        except (ValueError,OSError,URLError,HTTPException,subprocess.SubprocessError) as e:
            row["error_type"]=type(e).__name__
        inputs.append(row)
    results=[]
    for v in VIEWS:
        eligible=all(v in features.get(i,{}) for i in TARGET_IDS)
        results.append({"view":v,"status":"FIXED_WINDOW_DIAGNOSTIC" if eligible else "INPUT_OR_VIEW_NOT_ELIGIBLE",
                        "bands":compare(*(features[i][v] for i in TARGET_IDS)) if eligible else []})
    return {"schema":"studio-caas-fixed-register-diagnostic/1","scope":"POST_SELECTION_EXPLORATORY_NOT_CONFIRMATORY",
            "source_spatial_run_id":doc["source"]["workflow_run_id"],"source_candidate":candidate,
            "parameters":PARAMETERS,"run_id":os.environ.get("GITHUB_RUN_ID"),
            "checkout_sha":subprocess.check_output(["git","rev-parse","HEAD"],text=True).strip(),
            "observed_utc":datetime.now(timezone.utc).isoformat(),
            "inputs":inputs,"views":results,"policy":{"lead_melody_relation":None,"source_identity_verified":False,
            "musical_structure_confirmed":False,"statistical_significance_established":False,
            "notes_or_audio_exported":False,"rights_verified":False,"quality_approved":False,"publication_allowed":False}}

if __name__=="__main__":
    d=observe()
    print("CAAS_REGISTER "+json.dumps(d,allow_nan=False,sort_keys=True),flush=True)
    if sum(x["status"]=="HASH_BOUND_REGISTER_FEATURES_MEASURED" for x in d["inputs"])!=2:
        raise SystemExit(2)
