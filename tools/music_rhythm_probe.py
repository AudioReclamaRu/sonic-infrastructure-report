"""Hash-bound, read-only temporal measurements of the frozen public music corpus."""
import json
import os
import subprocess
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
from tools import public_music_probe as source
from tools import music_observation_snapshot as snapshot

SR = 16000
HOP = 160
N = 1024
HZ = SR / HOP
MIN_FRAMES = int(8 * HZ)
BANDS = {"low": (40,250), "mid": (250,2000), "high": (2000,8001)}
PARAMETERS = {"sample_rate_hz": SR, "hop_samples": HOP, "frame_samples": N,
              "bands_hz_half_open": BANDS, "pulse_lag_frames": [30,100],
              "pulse_min_score": 0.20, "pulse_min_duration_s": 8,
              "window_seconds": 20, "max_reported_candidates": 3,
              "energy_segments": 10, "source_run": snapshot.RUN}

def number(x):
    return round(float(x),6)

def pulse(envelope):
    a = np.asarray(envelope,dtype=float)
    if a.ndim != 1 or len(a) < MIN_FRAMES or not np.isfinite(a).all():
        return {"status":"INSUFFICIENT_SUPPORT","candidates":[]}
    # Require variation and distributed positive changes, rather than a single transient.
    if np.max(a) <= 1e-8 or np.count_nonzero(a > np.max(a)*0.05) < 8:
        return {"status":"INSUFFICIENT_SUPPORT","candidates":[]}
    a = a - np.mean(a)
    if np.dot(a,a) <= 1e-12:
        return {"status":"INSUFFICIENT_SUPPORT","candidates":[]}
    scores = {}
    for lag in range(29,102):
        x,y = a[:-lag],a[lag:]
        den = np.sqrt(np.dot(x,x)*np.dot(y,y))
        scores[lag] = float(np.dot(x,y)/den) if den>1e-12 else 0.
    peaks = [(lag,scores[lag]) for lag in range(30,101)
             if scores[lag]>=0.20 and scores[lag]>scores[lag-1] and scores[lag]>=scores[lag+1]]
    peaks.sort(key=lambda t:(-t[1],t[0]))
    return {"status":"PERIODICITY_CANDIDATES" if peaks else "NO_CANDIDATE_AT_SCREEN",
            "candidates":[{"lag_s":number(l/HZ),"bpm_equivalent":number(60*HZ/l),
                           "normalized_autocorrelation":number(s)} for l,s in peaks[:3]],
            "eligible_peak_count":len(peaks)}

def frames(x):
    x=np.asarray(x,dtype=np.float32)
    if x.ndim!=2 or x.shape[1]!=2 or not (N<=len(x)<=SR*600) or not np.isfinite(x).all():
        raise ValueError("invalid bounded stereo PCM")
    view=np.lib.stride_tricks.sliding_window_view(x,N,axis=0)[::HOP]
    win=np.hanning(N)
    freq=np.fft.rfftfreq(N,1/SR)
    masks={k:(freq>=lo)&(freq<hi) for k,(lo,hi) in BANDS.items()}
    power=[]; shares=[]; flux=[]; prev=None
    for start in range(0,len(view),256):
        block=view[start:start+256]
        power.extend(np.mean(block.astype(float)**2,axis=(1,2)))
        spec=np.mean(np.abs(np.fft.rfft(block*win,axis=-1))**2,axis=1)
        band=np.stack([np.sum(spec[:,m],axis=1) for m in masks.values()],axis=1)
        shares.extend(band)
        log=np.log1p(100*np.sqrt(spec)/np.sum(win))
        before=np.vstack([log[0] if prev is None else prev,log[:-1]])
        delta=np.maximum(0,log-before)
        flux.extend(np.stack([np.mean(delta[:,m],axis=1) for m in masks.values()],axis=1))
        prev=log[-1]
    return np.asarray(power),np.asarray(shares),np.asarray(flux)

def analyze(x):
    power,band,flux=frames(x)
    mean=float(np.mean(power))
    combined=np.mean(flux,axis=1)
    windows=[]
    for start in range(0,len(combined),int(20*HZ)):
        a=combined[start:start+int(20*HZ)]
        if len(a)>=MIN_FRAMES:
            windows.append({"start_s":number(start/HZ),"support_s":number(len(a)/HZ),**pulse(a)})
    deciles=[]
    for inds in np.array_split(np.arange(len(power)),10):
        p=float(np.mean(power[inds])) if len(inds) else 0.
        b=np.sum(band[inds],axis=0)
        deciles.append({"relative_mean_square_db":number(10*np.log10(p/mean)) if p>0 and mean>0 else None,
                        "mean_positive_spectral_flux":number(np.mean(combined[inds])) if len(inds) else None,
                        "band_energy_fractions":dict(zip(BANDS,[number(v) for v in b/np.sum(b)])) if np.sum(b)>0 else None})
    levels=[d["relative_mean_square_db"] for d in deciles if d["relative_mean_square_db"] is not None]
    return {"decoded_seconds_resampled":number(len(x)/SR),"analysis_frames":len(power),
            "whole_track_periodicity":{k:pulse(flux[:,i]) for i,k in enumerate(BANDS)}|{"combined":pulse(combined)},
            "independent_nonoverlap_windows":windows,"equal_duration_deciles":deciles,
            "finite_decile_energy_span_db":number(max(levels)-min(levels)) if levels else None,
            "pulse_is_not_verified_tempo":True,"energy_is_not_artistic_dramaturgy":True}

def hash_bound(observed, expected):
    return observed["body_status"]=="COMPLETE_READ" and observed["http_status"]==200 and observed["sha256"]==expected

def observe(row):
    with TemporaryDirectory(prefix="studio-temporal-") as directory:
        path=Path(directory)/"source.mp3"
        attempts=[]
        for i in range(2):
            d=source.download(row["path"],path)
            attempts.append({k:d[k] for k in ("http_status","body_status","sha256")})
            if d["body_status"]=="COMPLETE_READ" or d["http_status"] not in (None,200,408,429,500,502,503,504):
                break
            if i==0: time.sleep(2)
        out={"id":row["id"],"expected_sha256":row["sha256"],"attempts":attempts,"metrics":None}
        if not hash_bound(d,row["sha256"]):
            return dict(out,status="HASH_MISMATCH" if d["body_status"]=="COMPLETE_READ" else "SOURCE_UNAVAILABLE")
        try:
            raw=subprocess.run(["ffmpeg","-v","error","-nostdin","-i",str(path),"-map","0:a:0","-vn",
                "-ar",str(SR),"-ac","2","-t","601","-f","f32le","-acodec","pcm_f32le","-"],
                check=True,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=60).stdout
            if len(raw)%8: raise ValueError("unaligned PCM")
            x=np.frombuffer(raw,dtype="<f4").reshape(-1,2)
            if abs(len(x)/SR-row["signal"]["decoded_seconds"])>0.1: raise ValueError("duration drift")
            return dict(out,status="MEASURED",metrics=analyze(x))
        except (ValueError,OSError,subprocess.SubprocessError) as e:
            return dict(out,status="ANALYSIS_FAILED",error_type=type(e).__name__)

def main():
    rows=list(snapshot.load().values())
    if len(rows)!=16: raise ValueError("frozen corpus drift")
    with ThreadPoolExecutor(max_workers=2) as pool:
        results=list(pool.map(observe,rows))
    for row in results:
        print("TEMPORAL_ROW "+json.dumps(row,sort_keys=True,allow_nan=False),flush=True)
    measured=sum(r["status"]=="MEASURED" for r in results)
    print("TEMPORAL_SUMMARY "+json.dumps({"schema":"studio-music-temporal-observation/1",
        "checkout_sha":subprocess.check_output(["git","rev-parse","HEAD"],text=True).strip(),
        "workflow_run_id":os.environ.get("GITHUB_RUN_ID"),"parameters":PARAMETERS,
        "targets":len(rows),"hash_bound_measured":measured,"missing":len(rows)-measured,
        "raw_audio_retained":False,"verified_bpm":False,"human_listening":False,
        "artistic_sections_verified":False,"rights_verified":False,"quality_approved":False,
        "site_publication":"NOT_AUTHORIZED"},sort_keys=True,allow_nan=False),flush=True)
    return 0 if measured==len(rows) else 2

if __name__=="__main__":
    raise SystemExit(main())
