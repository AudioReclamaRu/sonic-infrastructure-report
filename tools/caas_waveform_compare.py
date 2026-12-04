"""Bounded local-waveform comparison, not a melody, work, or rights classifier.

Fixed comparison before observing the four CAAS versions. Raw files and derived
waveforms exist only temporarily; only metrics and offsets are emitted.
"""
import json
import os
import subprocess
from datetime import datetime, timezone
from itertools import combinations
from pathlib import Path
from tempfile import TemporaryDirectory
import numpy as np
from tools.public_music_probe import download
from tools.music_observation_snapshot import CAAS, load, RUN

RATE=8000
WINDOW=2*RATE
HOP=RATE//2
THRESHOLD=0.95
MIN_WINDOWS=3
OFFSET_TOLERANCE=4
MIN_RMS=0.0032
MAX_DURATION=40

def search(a,b):
    """Best local normalized zero-mean waveform correlation per reference window."""
    a,b=np.asarray(a,dtype=np.float64),np.asarray(b,dtype=np.float64)
    if a.ndim!=1 or b.ndim!=1 or not np.isfinite(a).all() or not np.isfinite(b).all():
        raise ValueError("invalid signal")
    if len(a)>MAX_DURATION*RATE or len(b)>MAX_DURATION*RATE:
        raise ValueError("comparison duration limit")
    if len(a)<WINDOW or len(b)<WINDOW:
        return {"status":"TOO_SHORT","tested_windows":0,"max_abs_correlation":None,
                "longest_candidate":None}
    nfft=1<<(len(b)+WINDOW-2).bit_length()
    fft_b=np.fft.rfft(b,nfft)
    cs=np.concatenate(([0.0],np.cumsum(b,dtype=np.float64)))
    sq=np.concatenate(([0.0],np.cumsum(b*b,dtype=np.float64)))
    sums=cs[WINDOW:]-cs[:-WINDOW]
    var=np.maximum(0,(sq[WINDOW:]-sq[:-WINDOW])-sums*sums/WINDOW)
    valid=var>=WINDOW*MIN_RMS**2
    best, count, hits, chain, longest=None,0,0,[],[]
    for start in range(0,len(a)-WINDOW+1,HOP):
        x=a[start:start+WINDOW]
        x=x-x.mean()
        energy=float(np.dot(x,x))
        if energy<WINDOW*MIN_RMS**2 or not valid.any():
            chain=[]
            continue
        count+=1
        dots=np.fft.irfft(fft_b*np.conj(np.fft.rfft(x,nfft)),nfft)[:len(var)]
        corr=np.zeros(len(var))
        corr[valid]=np.clip(dots[valid]/np.sqrt(energy*var[valid]),-1,1)
        j=int(np.argmax(np.abs(corr)))
        v=float(corr[j])
        best=abs(v) if best is None else max(best,abs(v))
        if abs(v)<THRESHOLD:
            chain=[]
            continue
        hits+=1
        sign=1 if v>=0 else -1
        if chain and (start-chain[-1][0]!=HOP
                      or abs((j-start)-(chain[0][1]-chain[0][0]))>OFFSET_TOLERANCE
                      or sign!=chain[0][3]):
            chain=[]
        chain.append((start,j,v,sign))
        if len(chain)>len(longest):
            longest=list(chain)
    candidate=None
    if len(longest)>=MIN_WINDOWS:
        start,j,_,sign=longest[0]
        span=(longest[-1][0]-start+WINDOW)/RATE
        candidate={"reference_start_seconds":start/RATE,"other_start_seconds":j/RATE,
                   "reference_span_seconds":span,"consistent_windows":len(longest),
                   "minimum_abs_correlation":round(min(abs(x[2]) for x in longest),6),
                   "polarity":"SAME" if sign==1 else "INVERTED"}
    return {"status":"ALIGNED_WAVEFORM_CANDIDATE" if candidate else
                     ("NO_CANDIDATE_IN_TESTED_WINDOWS" if count else "NO_ELIGIBLE_WINDOWS"),
            "tested_windows":count,"threshold_hits":hits,
            "max_abs_correlation":None if best is None else round(best,6),
            "longest_candidate":candidate}

def decode(path):
    # Explicit average L/R, not arbitrary automatic channel selection.
    p=subprocess.run(["ffmpeg","-v","error","-nostdin","-xerror",
                      "-protocol_whitelist","file,pipe","-f","mp3","-i",str(path),
                      "-map","0:a:0","-af","pan=mono|c0=0.5*c0+0.5*c1",
                      "-ar",str(RATE),"-c:a","pcm_f32le","-t",str(MAX_DURATION+1),
                      "-f","f32le","pipe:1"],stdout=subprocess.PIPE,stderr=subprocess.PIPE,
                     check=True,timeout=30)
    a=np.frombuffer(p.stdout,dtype="<f4")
    if len(a)>MAX_DURATION*RATE or not len(a) or not np.isfinite(a).all():
        raise ValueError("invalid bounded decode")
    return a

def observe():
    rows=load()
    signals,observations={},[]
    with TemporaryDirectory(prefix="studio-caas-") as tmp:
        for ident in CAAS:
            expected=rows[ident]
            path=Path(tmp)/(ident+".mp3")
            result=download(expected["path"],path,max_bytes=2*1024*1024)
            status="INPUT_UNAVAILABLE"
            if result["body_status"]=="COMPLETE_READ":
                status="HASH_CHANGED"
                if result["sha256"]==expected["sha256"]:
                    status="DECODE_FAILED"
                    try:
                        a=decode(path)
                        if abs(len(a)/RATE-expected["signal"]["decoded_seconds"])>0.15:
                            status="DURATION_MISMATCH"
                        else:
                            signals[ident]=a
                            status="HASH_BOUND_DECODED"
                    except (ValueError,OSError,subprocess.SubprocessError):
                        pass
            observations.append({"id":ident,"input_status":status,"http_status":result["http_status"],
                                 "observed_sha256":result["sha256"],"expected_sha256":expected["sha256"],
                                 "decoded_seconds":len(signals[ident])/RATE if ident in signals else None})
            path.unlink(missing_ok=True)
        pairs=[]
        for i,j in combinations(CAAS,2):
            if i not in signals or j not in signals:
                p={"status":"INPUT_NOT_BOUND","longest_candidate":None}
            else:
                p=search(signals[i],signals[j])
            pairs.append({"reference":i,"other":j,**p})
    return {"schema":"studio-caas-waveform-comparison/1","source_observation_run_id":RUN,
            "checkout_sha":subprocess.check_output(["git","rev-parse","HEAD"],text=True).strip(),
            "run_id":os.environ.get("GITHUB_RUN_ID"),"observed_utc":datetime.now(timezone.utc).isoformat(),
            "numpy_version":np.__version__,"parameters":{"rate_hz":RATE,"window_samples":WINDOW,
            "hop_samples":HOP,"min_abs_correlation":THRESHOLD,"minimum_consistent_windows":MIN_WINDOWS,
            "lag_tolerance_samples":OFFSET_TOLERANCE,"minimum_rms":MIN_RMS,"reference_direction":"FIXED_ID_ORDER",
            "method":"MONO_RESAMPLED_ZERO_MEAN_NORMALIZED_WAVEFORM_CORRELATION"},
            "inputs":observations,"pairs":pairs,"raw_media_retained":False,
            "musical_identity_established":False,"melody_or_lyrics_transcribed":False,
            "rights_verified":False,"human_listening":False,"site_publication":"NOT_AUTHORIZED"}

if __name__=="__main__":
    print("CAAS_COMPARISON "+json.dumps(observe(),ensure_ascii=False,allow_nan=False,sort_keys=True),flush=True)
