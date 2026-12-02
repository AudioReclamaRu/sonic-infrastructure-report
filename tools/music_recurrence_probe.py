"""Fixed-window recurrence and relative low-energy boundary observations.
Uses the accepted temporal probe's stereo features, not a second feature extractor.
No pitch/notes, artist identity, verified sections or significance inference.
"""
import json
import os
import subprocess
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory
import numpy as np
from tools import music_rhythm_probe as p

BIN_FRAMES=50
WINDOW_BINS=16
MIN_VARIATION_DB=.5
MIN_COSINE=.80
MIN_MARGIN=.15
LOW_ENERGY_DB=-30.
PARAMETERS={"source_temporal_run":46861802366,"feature_source":"tools/music_rhythm_probe.py",
    "bin_frames":BIN_FRAMES,"bin_seconds":.5,"window_bins":WINDOW_BINS,"window_seconds":8,
    "window_stride_seconds":8,"relative_reference_quantile":.75,"low_energy_db":LOW_ENERGY_DB,
    "min_variation_db":MIN_VARIATION_DB,"min_cosine_both":MIN_COSINE,"min_cyclic_margin_both":MIN_MARGIN,
    "cyclic_control_count":15,"control_quantile":.95,"max_reported_candidates":5,
    "alignment_search":False}

def num(x): return round(float(x),6)

def bin_features(x):
    power,band,_=p.frames(x)
    n=len(power)//BIN_FRAMES
    power=power[:n*BIN_FRAMES].reshape(n,BIN_FRAMES).mean(axis=1)
    b=band[:n*BIN_FRAMES].reshape(n,BIN_FRAMES,3).sum(axis=1)
    shape=np.full(b.shape,np.nan)
    ok=b.sum(axis=1)>0
    shape[ok]=10*np.log10(np.maximum(b[ok]/b[ok].sum(axis=1,keepdims=True),1e-10))
    return power,shape

def active_profile(power):
    power=np.asarray(power,dtype=float)
    if power.ndim!=1 or not np.isfinite(power).all() or np.any(power<0):
        raise ValueError("invalid energy support")
    n=len(power)
    ref=float(np.quantile(power,.75)) if n else 0.
    if ref<=0:
        return np.zeros(n,dtype=bool),np.full(n,np.nan),{
            "status":"NO_POSITIVE_REFERENCE","bins":n,"active_bins":None,"low_energy_bins":None,
            "leading_low_energy_s":None,"trailing_low_energy_s":None,
            "interior_low_energy_bins":None,"active_p90_minus_p10_db":None}
    active=(power>=ref*10**(LOW_ENERGY_DB/10))
    db=np.full(n,np.nan)
    db[active]=10*np.log10(power[active]/ref)
    inds=np.flatnonzero(active)
    if not len(inds): raise ValueError("reference without support")
    first,last=int(inds[0]),int(inds[-1])
    return active,db,{"status":"RELATIVE_ENERGY_SUPPORT_MEASURED","bins":n,
        "active_bins":int(active.sum()),"low_energy_bins":int((~active).sum()),
        "leading_low_energy_s":num(first*.5),"trailing_low_energy_s":num((n-1-last)*.5),
        "interior_low_energy_bins":int((~active[first:last+1]).sum()),
        "active_p90_minus_p10_db":num(np.quantile(db[active],.9)-np.quantile(db[active],.1))}

def centered(e,s):
    if e.shape!=(WINDOW_BINS,) or s.shape!=(WINDOW_BINS,3) or not np.isfinite(e).all() or not np.isfinite(s).all():
        return None
    e=e-e.mean()
    s=s-s.mean(axis=0)
    if np.sqrt(np.mean(e**2))<MIN_VARIATION_DB or np.sqrt(np.mean(s**2))<MIN_VARIATION_DB:
        return None
    return e/np.linalg.norm(e),s/np.linalg.norm(s)

def compare(a,b):
    if a is None or b is None: raise ValueError("ineligible trajectory")
    out={}
    scores=[]; margins=[]
    for label,x,y in (("energy",a[0],b[0]),("spectral_shape",a[1],b[1])):
        score=float(np.clip(np.sum(x*y),-1,1))
        controls=[float(np.clip(np.sum(x*np.roll(y,i,axis=0)),-1,1)) for i in range(1,WINDOW_BINS)]
        q=float(np.quantile(controls,.95))
        margin=score-q
        out[label]={"aligned_cosine":num(score),"cyclic_q95":num(q),"margin":num(margin)}
        scores.append(score); margins.append(margin)
    out["candidate"]=bool(min(scores)>=MIN_COSINE and min(margins)>=MIN_MARGIN)
    return out

def analyze_bins(power,shape):
    active,db,support=active_profile(power)
    shape=np.asarray(shape,dtype=float)
    if shape.shape!=(len(power),3): raise ValueError("spectral bin shape")
    eligible=[]
    windows=len(power)//WINDOW_BINS
    low_support=0
    flat=0
    for start in range(0,windows*WINDOW_BINS,WINDOW_BINS):
        stop=start+WINDOW_BINS
        if not active[start:stop].all():
            low_support+=1; continue
        w=centered(db[start:stop],shape[start:stop])
        if w is None:
            flat+=1; continue
        eligible.append((start,w))
    pairs=[]
    for i,(start,a) in enumerate(eligible):
        for other,b in eligible[i+1:]:
            pairs.append({"a_start_s":num(start*.5),"b_start_s":num(other*.5),**compare(a,b)})
    def rank(row):
        return (min(row["energy"]["aligned_cosine"],row["spectral_shape"]["aligned_cosine"]),
            min(row["energy"]["margin"],row["spectral_shape"]["margin"]))
    ordered=sorted(pairs,key=rank,reverse=True)
    candidates=[x for x in ordered if x["candidate"]]
    return {"relative_energy_support":support,"fixed_windows":windows,"eligible_windows":len(eligible),
        "low_support_windows":low_support,"insufficient_variation_windows":flat,
        "tested_nonoverlap_pairs":len(pairs),"candidate_count":len(candidates),
        "status":"INSUFFICIENT_ELIGIBLE_WINDOWS" if len(eligible)<2 else
            ("RECURRENCE_CANDIDATES" if candidates else "NO_CANDIDATE_AT_SCREEN"),
        "best_joint_score_pair":ordered[0] if ordered else None,"candidates":candidates[:5],
        "relative_low_energy_is_not_verified_silence":True,
        "recurrence_is_not_verified_musical_section_identity":True}

def analyze(x):
    power,shape=bin_features(x)
    return analyze_bins(power,shape)

def observe(row):
    with TemporaryDirectory(prefix="studio-recurrence-") as directory:
        path=Path(directory)/"source.mp3"
        attempts=[]
        for i in range(2):
            d=p.source.download(row["path"],path)
            attempts.append({k:d[k] for k in ("http_status","body_status","sha256")})
            if d["body_status"]=="COMPLETE_READ" or d["http_status"] not in (None,200,408,429,500,502,503,504):
                break
            if i==0: time.sleep(2)
        out={"id":row["id"],"expected_sha256":row["sha256"],"attempts":attempts,"metrics":None}
        if not p.hash_bound(d,row["sha256"]):
            return dict(out,status="HASH_MISMATCH" if d["body_status"]=="COMPLETE_READ" else "SOURCE_UNAVAILABLE")
        try:
            raw=subprocess.run(["ffmpeg","-v","error","-nostdin","-i",str(path),"-map","0:a:0","-vn",
                "-ar",str(p.SR),"-ac","2","-t","601","-f","f32le","-acodec","pcm_f32le","-"],
                check=True,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=60).stdout
            if len(raw)%8: raise ValueError("unaligned PCM")
            x=np.frombuffer(raw,dtype="<f4").reshape(-1,2)
            if abs(len(x)/p.SR-row["signal"]["decoded_seconds"])>.1: raise ValueError("duration drift")
            return dict(out,status="MEASURED",metrics=analyze(x))
        except (ValueError,OSError,subprocess.SubprocessError) as e:
            return dict(out,status="ANALYSIS_FAILED",error_type=type(e).__name__)

def main():
    rows=list(p.snapshot.load().values())
    if len(rows)!=16: raise ValueError("frozen corpus drift")
    with ThreadPoolExecutor(max_workers=2) as pool:
        results=list(pool.map(observe,rows))
    for row in results:
        print("RECURRENCE_ROW "+json.dumps(row,sort_keys=True,allow_nan=False),flush=True)
    measured=sum(r["status"]=="MEASURED" for r in results)
    print("RECURRENCE_SUMMARY "+json.dumps({"schema":"studio-music-recurrence-observation/1",
        "checkout_sha":subprocess.check_output(["git","rev-parse","HEAD"],text=True).strip(),
        "workflow_run_id":os.environ.get("GITHUB_RUN_ID"),"parameters":PARAMETERS,
        "targets":len(rows),"hash_bound_measured":measured,"missing":len(rows)-measured,
        "raw_audio_retained":False,"musical_sections_verified":False,"verified_silence":False,
        "significance_established":False,"melody_identity_established":False,"human_listening":False,
        "rights_verified":False,"quality_approved":False,"site_publication":"NOT_AUTHORIZED"},
        sort_keys=True,allow_nan=False),flush=True)
    return 0 if measured==len(rows) else 2

if __name__=="__main__":
    raise SystemExit(main())
