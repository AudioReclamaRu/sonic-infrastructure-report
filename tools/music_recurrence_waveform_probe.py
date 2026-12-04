"""Fixed selected windows: fit one stereo lag, test disjoint holdout samples.
No claim of shared stems, melody identity, musical sections, or authorship."""
import json
import os
import subprocess
import time
from pathlib import Path
from tempfile import TemporaryDirectory
import numpy as np
from tools import music_rhythm_probe as p

RATE=8000
CHUNK=2*RATE
FIT_LAG=400
MIN_RMS=.0032
THRESHOLD=.95
MIN_MARGIN=.15
CONTROL_LAGS=(-8000,-4000,-2000,2000,4000,8000)
SELECTION=json.loads(r'''[{"id":"SRCMEDIA-001","expected_sha256":"c42b21c17d21f40d450265aed1bc39ca5ed1400f7cc2403d4321e8a5c1f2a269","pairs":[[64,144],[80,160],[56,136],[72,152],[48,128]]},{"id":"SRCMEDIA-002","expected_sha256":"32150d4a6ea31ca57bd4477b2eeccfeb44af29862c803f6cb67aefa4789f79e7","pairs":[[56,128],[64,136],[216,248],[136,232],[48,120]]}]''')
PARAMETERS={"source_run":46869403688,"source_ledger_blob":"b7ea24c8045197931af00be4c3af3420bea4e3c0",
    "sample_rate_hz":RATE,"chunk_seconds":2,"fit_lag_samples":FIT_LAG,
    "holdout_chunks":3,"minimum_channel_rms":MIN_RMS,"minimum_positive_correlation":THRESHOLD,
    "minimum_margin_over_control_max":MIN_MARGIN,"control_lag_samples_relative_to_fit":list(CONTROL_LAGS),
    "fit_on_first_chunk_only":True,"post_selection_exploratory":True}

def num(x): return round(float(x),6)

def correlation(x,y):
    if x.shape!=y.shape or x.shape!=(CHUNK,2):
        return None
    x=x-x.mean(axis=0); y=y-y.mean(axis=0)
    a=np.sum(x*x,axis=0); b=np.sum(y*y,axis=0)
    if np.min(a)<CHUNK*MIN_RMS**2 or np.min(b)<CHUNK*MIN_RMS**2:
        return None
    return np.clip(np.sum(x*y,axis=0)/np.sqrt(a*b),-1,1)

def fit(x,y):
    # y contains the two-second reference interval plus +/-400 samples.
    if x.shape!=(CHUNK,2) or y.shape!=(CHUNK+2*FIT_LAG,2):
        return None
    x=x-x.mean(axis=0)
    a=np.sum(x*x,axis=0)
    if np.min(a)<CHUNK*MIN_RMS**2: return None
    cs=np.vstack([np.zeros((1,2)),np.cumsum(y,axis=0)])
    sq=np.vstack([np.zeros((1,2)),np.cumsum(y*y,axis=0)])
    sums=cs[CHUNK:]-cs[:-CHUNK]
    b=np.maximum(0,sq[CHUNK:]-sq[:-CHUNK]-sums*sums/CHUNK)
    valid=np.min(b,axis=1)>=CHUNK*MIN_RMS**2
    if not valid.any(): return None
    nfft=1<<(len(y)+CHUNK-2).bit_length()
    dots=np.fft.irfft(np.fft.rfft(y,nfft,axis=0)*np.conj(np.fft.rfft(x,nfft,axis=0)),nfft,axis=0)[:len(b)]
    c=np.full(b.shape,-np.inf)
    c[valid]=np.clip(dots[valid]/np.sqrt(a*b[valid]),-1,1)
    j=int(np.argmax(np.min(c,axis=1)))
    return j-FIT_LAG,[num(v) for v in c[j]]

def compare(audio,a_s,b_s):
    x=np.asarray(audio,dtype=float)
    if x.ndim!=2 or x.shape[1]!=2 or not np.isfinite(x).all():
        raise ValueError("invalid stereo signal")
    a,b=int(a_s*RATE),int(b_s*RATE)
    if b-a<4*CHUNK or a<0 or b-FIT_LAG<0 or b+4*CHUNK+FIT_LAG>len(x):
        return {"status":"INSUFFICIENT_BOUNDARY_SUPPORT","fit":None,"holdouts":[],"candidate":None}
    result=fit(x[a:a+CHUNK],x[b-FIT_LAG:b+CHUNK+FIT_LAG])
    if result is None:
        return {"status":"INSUFFICIENT_FIT_SUPPORT","fit":None,"holdouts":[],"candidate":None}
    lag,score=result
    holdouts=[]
    for i in range(1,4):
        start=a+i*CHUNK; target=b+i*CHUNK+lag
        ref=x[start:start+CHUNK]
        v=correlation(ref,x[target:target+CHUNK])
        controls=[]
        for shift in CONTROL_LAGS:
            t=target+shift
            c=correlation(ref,x[t:t+CHUNK]) if t>=0 and t+CHUNK<=len(x) else None
            if c is not None: controls.append(float(np.min(c)))
        max_control=max(controls) if controls else None
        minimum=float(np.min(v)) if v is not None else None
        margin=minimum-max_control if minimum is not None and max_control is not None else None
        eligible=minimum is not None and len(controls)==len(CONTROL_LAGS)
        hit=bool(minimum>=THRESHOLD and margin>=MIN_MARGIN) if eligible else None
        holdouts.append({"chunk":i,"left_right_corr":[num(z) for z in v] if v is not None else None,
            "control_count":len(controls),"max_control_min_channel_corr":num(max_control) if max_control is not None else None,
            "margin":num(margin) if margin is not None else None,"hit":hit})
    # Positive signal resemblance only; no source or component identity claim.
    candidate=all(z["hit"] is True for z in holdouts) if all(z["hit"] is not None for z in holdouts) else None
    return {"status":"HOLDOUT_WAVEFORM_CANDIDATE" if candidate else
        ("NO_CANDIDATE_AT_SCREEN" if candidate is False else "INSUFFICIENT_HOLDOUT_SUPPORT"),
        "fit":{"lag_samples":lag,"left_right_corr":score},"holdouts":holdouts,"candidate":candidate}

def observe(selection,rows):
    row=rows[selection["id"]]
    if row["sha256"]!=selection["expected_sha256"]: raise ValueError("selection hash drift")
    with TemporaryDirectory(prefix="studio-repeat-waveform-") as directory:
        path=Path(directory)/"source.mp3"
        attempts=[]
        for i in range(2):
            d=p.source.download(row["path"],path)
            attempts.append({k:d[k] for k in ("http_status","body_status","sha256")})
            if d["body_status"]=="COMPLETE_READ" or d["http_status"] not in (None,200,408,429,500,502,503,504): break
            if i==0: time.sleep(2)
        out={"id":row["id"],"expected_sha256":row["sha256"],"attempts":attempts,"pairs":[]}
        if not p.hash_bound(d,row["sha256"]):
            return dict(out,status="INPUT_NOT_BOUND")
        try:
            raw=subprocess.run(["ffmpeg","-v","error","-nostdin","-xerror","-protocol_whitelist","file,pipe",
                "-f","mp3","-i",str(path),"-map","0:a:0","-vn","-ar",str(RATE),"-ac","2","-t","601",
                "-f","f32le","-acodec","pcm_f32le","pipe:1"],check=True,stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,timeout=60).stdout
            if len(raw)%8: raise ValueError("unaligned PCM")
            x=np.frombuffer(raw,dtype="<f4").reshape(-1,2)
            if abs(len(x)/RATE-row["signal"]["decoded_seconds"])>.1: raise ValueError("duration drift")
            return dict(out,status="MEASURED",pairs=[{"a_start_s":a,"b_start_s":b,**compare(x,a,b)} for a,b in selection["pairs"]])
        except (ValueError,OSError,subprocess.SubprocessError) as e:
            return dict(out,status="ANALYSIS_FAILED",error_type=type(e).__name__)

def main():
    rows=p.snapshot.load()
    observed=[observe(s,rows) for s in SELECTION]
    for x in observed:
        print("WAVEFORM_REPEAT_ROW "+json.dumps(x,sort_keys=True,allow_nan=False),flush=True)
    good=sum(x["status"]=="MEASURED" for x in observed)
    print("WAVEFORM_REPEAT_SUMMARY "+json.dumps({"schema":"studio-selected-recurrence-waveform/1",
        "checkout_sha":subprocess.check_output(["git","rev-parse","HEAD"],text=True).strip(),
        "workflow_run_id":os.environ.get("GITHUB_RUN_ID"),"parameters":PARAMETERS,
        "targets":2,"hash_bound_measured":good,"selected_pairs":10,
        "raw_audio_retained":False,"stem_identity_verified":False,"melody_identity_established":False,
        "musical_sections_verified":False,"statistical_significance_established":False,
        "human_listening":False,"rights_verified":False,"quality_approved":False,"site_publication":"NOT_AUTHORIZED"},
        sort_keys=True,allow_nan=False),flush=True)
    return 0 if good==2 else 2

if __name__=="__main__":
    raise SystemExit(main())
