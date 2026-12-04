#!/usr/bin/env python3
"""Read-only second-stage CAAS music probe v0.2. No playback, transcription or release.

Usage: python caas_music_structure_probe.py --local-dir DIR
       python caas_music_structure_probe.py --fetch
       python caas_music_structure_probe.py --synthetic
Requirements: Python 3.10+, numpy, scipy; ffmpeg for MP3s.
Only the four previously measured SHA-256-bound MP3 files are eligible.
The --fetch mode downloads in memory, directly from the fixed public URLs.
Outputs are aggregate signal features, not a reconstruction of music or lyrics.
"""
from __future__ import annotations

import argparse
import hashlib
import itertools
import json
import math
from pathlib import Path
import subprocess
import time
import os
from datetime import datetime, timezone
from urllib.request import build_opener, HTTPRedirectHandler, Request
from urllib.error import URLError, HTTPError
from http.client import HTTPException

import numpy as np
import scipy
from scipy import signal

ORIGIN = "https://www.audio-reclama.ru/playerOk/mp3/jingl/"
TARGETS = (
    ("SRCMEDIA-213", "kaas-1.mp3", "0c180d5e21729c86586e369ca7a20c08df8a2c1fb73dbc4cba02939e5b8f14c6", 13.270204),
    ("SRCMEDIA-215", "kaas-2.mp3", "19ebae0ff387b14f46b82eb904ea0ebff0c59b3c96f107d5568d589b26e3f443", 24.724694),
    ("SRCMEDIA-216", "kaas-3.mp3", "eb1dd606415f17e9515a7951401ac21018f4a32da9dfdedc0f92a475bd952135", 14.581224),
    ("SRCMEDIA-217", "kaas-4.mp3", "3d3f88e947197519dbfd16026009b7770a07ebdb91426b785dfebba34d1acb46", 12.045374),
)
SOURCE_RUN = 46770109932
WAVEFORM_RUN = 46774328861
MAX_BYTES = 2 * 1024 * 1024
RATE = 22050
FFT = 4096
HOP = 220
CHROMA_SECONDS = 0.25
WINDOW = 12
SCALES = (0.8, 1.0, 1.25)
MIN_SCORE = 0.90
MIN_BIN_SCORE = 0.80
MIN_MATCHED_BINS = 10
MIN_ABOVE_NULL = 0.10
NULL_DRAWS = 19
SEED = 26012026
MIN_RMS = 1e-4


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def fetch(name):
    if name not in {x[1] for x in TARGETS}:
        raise ValueError("unapproved target")
    request = Request(ORIGIN + name, headers={"User-Agent": "StudioMusicStructureProbe/1.0 (read-only)", "Accept-Encoding": "identity"})
    deadline = time.monotonic() + 30
    with build_opener(NoRedirect()).open(request, timeout=8) as response:
        if response.status != 200 or response.headers.get("Content-Encoding", "identity").lower() != "identity":
            raise ValueError("non-200 or encoded response")
        length = response.headers.get("Content-Length")
        if length is not None and not 0 <= int(length) <= MAX_BYTES:
            raise ValueError("size limit")
        chunks, size = [], 0
        while True:
            if time.monotonic() > deadline:
                raise TimeoutError("read deadline")
            block = response.read(min(65536, MAX_BYTES + 1 - size))
            if not block:
                break
            chunks.append(block)
            size += len(block)
            if size > MAX_BYTES:
                raise ValueError("size limit")
        if length is not None and size != int(length):
            raise ValueError("incomplete body")
        return b"".join(chunks)


def bind(raw, expected):
    return len(raw) > 0 and len(raw) <= MAX_BYTES and hashlib.sha256(raw).hexdigest() == expected


def decode(raw, duration):
    proc = subprocess.run(["ffmpeg", "-v", "error", "-nostdin", "-xerror", "-protocol_whitelist", "pipe", "-f", "mp3", "-i", "pipe:0", "-map", "0:a:0", "-af", "pan=mono|c0=0.5*c0+0.5*c1", "-ar", str(RATE), "-t", "41", "-c:a", "pcm_f32le", "-f", "f32le", "pipe:1"], input=raw, stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=True, timeout=30)
    x = np.frombuffer(proc.stdout, dtype="<f4").astype(np.float64)
    if not len(x) or len(x) > RATE*40 or not np.isfinite(x).all() or abs(len(x)/RATE-duration)>0.20:
        raise ValueError("decode duration or signal mismatch")
    return x


def tempo_candidates(flux, frame_hz):
    """Autocorrelation of positive spectral change; candidates, never a BPM assertion."""
    flux = np.asarray(flux, dtype=float)
    if len(flux) < 4*frame_hz or np.max(flux, initial=0) <= 1e-8:
        return []
    x = flux - np.mean(flux)
    ac = signal.correlate(x, x, mode="full", method="fft")[len(x)-1:]
    if ac[0] <= 0:
        return []
    ac /= ac[0]
    lo, hi = math.ceil(frame_hz*60/200), math.floor(frame_hz*60/60)
    peaks = signal.find_peaks(ac)[0]
    peaks = [int(p) for p in peaks if lo <= p <= hi and ac[p] >= 0.15]
    peaks.sort(key=lambda p: (-ac[p], p))
    return [{"bpm_candidate":round(60*frame_hz/p,2), "autocorrelation":round(float(ac[p]),6), "lag_frames":p} for p in peaks[:4]]


def extract(x):
    x = np.asarray(x, dtype=float)
    if x.ndim != 1 or not np.isfinite(x).all() or len(x)<FFT or len(x)>40*RATE:
        raise ValueError("invalid bounded mono signal")
    _, times, z = signal.stft(x, fs=RATE, nperseg=FFT, noverlap=FFT-HOP, boundary=None, padded=False)
    mag = abs(z)
    # Positive spectral flux with whole-record normalization and log compression.
    # Retain amplitude transients; normalization per frame would erase them.
    mag_norm = mag / max(float(np.max(mag)), 1e-12)
    flux = np.maximum(0, np.diff(np.log1p(100*mag_norm), axis=1)).mean(axis=0)
    # Suppress negligible amplitude frames; do not infer a key from noise or silence.
    rms = np.sqrt(np.mean(np.lib.stride_tricks.sliding_window_view(x, FFT)[::HOP]**2, axis=1))
    flux[(rms[1:]<MIN_RMS)&(rms[:-1]<MIN_RMS)] = 0
    candidates = tempo_candidates(flux, RATE/HOP)
    # Pitch-class projection of interpolated spectral maxima (polyphonic mixture).
    # Squared magnitude emphasizes prominent peaks, not necessarily a lead instrument.
    # Not melody extraction: partials and instruments can contribute to the profile.
    chroma = np.zeros((len(times),12), dtype=float)
    bin_lo, bin_hi = int(math.ceil(55*FFT/RATE)), int(math.floor(2500*FFT/RATE))
    for i in range(len(times)):
        if rms[i]<MIN_RMS:
            continue
        col=mag[:,i]
        idx=signal.find_peaks(col)[0]
        idx=idx[(idx>=bin_lo)&(idx<=bin_hi)&(col[idx]>=0.08*np.max(col))]
        if len(idx)==0:
            continue
        l,c,r=np.log(np.maximum(col[idx-1],1e-12)),np.log(np.maximum(col[idx],1e-12)),np.log(np.maximum(col[idx+1],1e-12))
        denom=l-2*c+r
        offset=np.divide(0.5*(l-r),denom,out=np.zeros_like(c),where=abs(denom)>1e-12)
        pitch=69+12*np.log2((idx+np.clip(offset,-0.5,0.5))*RATE/FFT/440)
        classes=np.rint(pitch).astype(int)%12
        np.add.at(chroma[i], classes, col[idx] ** 2)
    # Fixed quarter-second bins; retain only complete bins.
    bins=int(len(x)/RATE/CHROMA_SECONDS)
    pooled=np.zeros((bins,12))
    for i in range(bins):
        selected=(times>=i*CHROMA_SECONDS)&(times<(i+1)*CHROMA_SECONDS)
        if selected.any():
            pooled[i]=chroma[selected].sum(axis=0)
    sums=pooled.sum(axis=1,keepdims=True)
    pooled=np.divide(pooled,sums,out=np.zeros_like(pooled),where=sums>0)
    profile=pooled.sum(axis=0)
    total=profile.sum()
    entropy=None if total==0 else float(-np.sum((profile[profile>0]/total)*np.log2(profile[profile>0]/total))/math.log2(12))
    return pooled,{"duration_seconds":round(len(x)/RATE,6),"tempo_candidates":candidates,
        "pitch_class_bins":bins,"nonzero_pitch_class_bins":int(np.count_nonzero(sums)),
        "global_pitch_class_entropy_normalized":None if entropy is None else round(entropy,6),
        "melody_transcribed":False,"key_verified":False,"tempo_verified":False}


def normalized(chroma):
    if chroma.ndim!=2 or chroma.shape[1]!=12 or not np.isfinite(chroma).all() or (chroma<0).any():
        raise ValueError("invalid chroma")
    x=chroma-chroma.mean(axis=1,keepdims=True)
    d=np.linalg.norm(x,axis=1,keepdims=True)
    return np.divide(x,d,out=np.zeros_like(x),where=d>1e-8)


def windows(x, offsets):
    n=len(x)-int(offsets[-1])
    if n<=0:
        return np.empty((0,len(offsets),12)),np.array([],dtype=int)
    w=x[np.arange(n)[:,None]+offsets]
    # All selected bins must carry nonuniform pitch-class evidence; reject static patterns.
    eligible=(np.linalg.norm(w,axis=2)>0.99).all(axis=1)
    eligible &= np.mean(np.linalg.norm(np.diff(w,axis=1),axis=2),axis=1)>=0.20
    return w[eligible],np.flatnonzero(eligible)


def best_direction(a,b):
    raw_b=b
    a,b=normalized(a),normalized(b)
    wa,ia=windows(a,np.arange(WINDOW))
    if not len(wa):
        return None
    # Max over time offsets, 12 cyclic pitch-class rotations and 3 time ratios.
    best=None
    u=wa.reshape(len(wa),-1)
    for scale in SCALES:
        offsets=np.arange(WINDOW)*scale
        last=int(np.ceil(offsets[-1]))
        n=len(b)-last
        if n<=0:
            continue
        positions=np.arange(n)[:,None]+offsets
        lo=np.floor(positions).astype(int)
        hi=np.ceil(positions).astype(int)
        frac=(positions-lo)[...,None]
        interp=raw_b[lo]*(1-frac)+raw_b[hi]*frac
        w=normalized(interp.reshape(-1,12)).reshape(n,WINDOW,12)
        eligible=(np.linalg.norm(w,axis=2)>0.99).all(axis=1)
        eligible &= np.mean(np.linalg.norm(np.diff(w,axis=1),axis=2),axis=1)>=0.20
        wb,ib=w[eligible],np.flatnonzero(eligible)
        if not len(wb):
            continue
        for shift in range(12):
            v=np.roll(wb,shift,axis=2).reshape(len(wb),-1)
            sims=u@v.T/WINDOW
            i,j=np.unravel_index(np.argmax(sims),sims.shape)
            score=float(np.clip(sims[i,j],-1,1))
            if best is None or score>best["score"]:
                best={"score":score,"reference_start_seconds":float(ia[i]*CHROMA_SECONDS),
                      "other_start_seconds":float(ib[j]*CHROMA_SECONDS),"other_time_ratio":scale,
                      "pitch_class_rotation_other_to_reference":shift,
                      "reference_bins":WINDOW,"other_span_bins":int(np.ceil(offsets[-1])+1),
                      "bins_at_or_above_support_threshold":int(np.count_nonzero(np.sum(wa[i]*np.roll(wb[j],shift,axis=1),axis=1)>=MIN_BIN_SCORE))}
    return best


def best_match(a,b):
    # Inspect both directions. The null control uses precisely the same search.
    # Always report A/B coordinates and B-to-A pitch rotation.
    forward=best_direction(a,b)
    reverse=best_direction(b,a)
    if forward is not None and (reverse is None or forward["score"]>=reverse["score"]):
        return dict(forward, window_origin="REFERENCE")
    if reverse is None:
        return None
    return dict(reverse, window_origin="OTHER",
        reference_start_seconds=reverse["other_start_seconds"],
        other_start_seconds=reverse["reference_start_seconds"],
        other_time_ratio=round(1/reverse["other_time_ratio"],10),
        pitch_class_rotation_other_to_reference=(-reverse["pitch_class_rotation_other_to_reference"])%12,
        reference_bins=reverse["other_span_bins"], other_span_bins=reverse["reference_bins"])


def compare(a,b):
    best=best_match(a,b)
    if best is None:
        return {"status":"NO_ELIGIBLE_CHROMA_WINDOW","best":None,"shuffled_max_q95":None}
    # Descriptive controls preserve the global profile but disrupt temporal order.
    # No p-value: temporal dependence and selection make this an exploratory contrast.
    rng=np.random.default_rng(SEED)
    null=[]
    for _ in range(NULL_DRAWS):
        v=best_match(a,b[rng.permutation(len(b))])
        if v is not None:
            null.append(v["score"])
    q=float(np.quantile(null,0.95)) if len(null)==NULL_DRAWS else None
    score=best["score"]
    best["score"]=round(score,6)
    return {"status":("INSUFFICIENT_SHUFFLED_CONTROLS" if q is None else
                       "ORDERED_CHROMA_SIMILARITY_CANDIDATE" if score>=MIN_SCORE and score-q>=MIN_ABOVE_NULL and best["bins_at_or_above_support_threshold"]>=MIN_MATCHED_BINS
                       else "NO_CANDIDATE_UNDER_FIXED_SCREEN"),
            "best":best,"shuffled_max_q95":None if q is None else round(q,6),
            "score_minus_shuffled_q95":None if q is None else round(score-q,6),"shuffle_controls":len(null),"melody_identity_established":False}


def synthetic_tones(notes):
    chunks=[]
    n=round(CHROMA_SECONDS*RATE)
    t=np.arange(n)/RATE
    for p in notes:
        x=0.4*np.sin(2*np.pi*440*2**((p-69)/12)*t)
        # Smooth boundaries, preventing broad spectral leakage.
        fade=int(0.008*RATE)
        x[:fade]*=np.linspace(0,1,fade)
        x[-fade:]*=np.linspace(1,0,fade)
        chunks.append(x)
    return np.concatenate(chunks)


def synthetic():
    notes=[60,64,67,62,69,65,71,63,68,61,66,70]*2
    a,summary=extract(synthetic_tones(notes))
    b,_=extract(synthetic_tones([x+3 for x in notes]))
    c,_=extract(synthetic_tones(np.random.default_rng(42).permutation(notes)))
    return {"scope":"SYNTHETIC_ONLY_NOT_STUDIO_AUDIO","feature_summary":summary,
            "transposition_control":compare(a,b),"reordered_control":compare(a,c)}


def observe(args):
    data,results={},[]
    for ident,name,digest,duration in TARGETS:
        row={"id":ident,"source_url":ORIGIN+name,"expected_sha256":digest,"observed_sha256":None,
             "status":"INPUT_UNAVAILABLE","features":None}
        try:
            if args.fetch:
                raw=fetch(name)
            else:
                with (args.local_dir/name).open("rb") as f:
                    raw=f.read(MAX_BYTES+1)
            row["observed_sha256"]=hashlib.sha256(raw).hexdigest()
            row["status"]="HASH_OR_SIZE_MISMATCH"
            if bind(raw,digest):
                row["status"]="DECODE_OR_FEATURE_FAILURE"
                x=decode(raw,duration)
                data[ident],row["features"]=extract(x)
                row["status"]="HASH_BOUND_FEATURES_MEASURED"
        except (ValueError,OSError,URLError,HTTPException,subprocess.SubprocessError) as e:
            row["error_type"]=type(e).__name__
            if isinstance(e, HTTPError):
                row["http_status"]=e.code
            elif isinstance(e, URLError):
                row["transport_error_type"]=type(e.reason).__name__
        results.append(row)
    pairs=[]
    for a,b in itertools.combinations([t[0] for t in TARGETS],2):
        pairs.append({"reference":a,"other":b,**(compare(data[a],data[b]) if a in data and b in data else {"status":"INPUT_NOT_BOUND","best":None,"shuffled_max_q95":None})})
    complete=sum(x["status"]=="HASH_BOUND_FEATURES_MEASURED" for x in results)
    return {"scope":"HASH_BOUND_PUBLIC_SAMPLE_EXPLORATORY_MEASUREMENT","source_run_id":SOURCE_RUN,"waveform_run_id":WAVEFORM_RUN,
            "observed_utc":datetime.now(timezone.utc).isoformat(),
            "workflow_run_id":os.environ.get("GITHUB_RUN_ID"),"workflow_sha":os.environ.get("GITHUB_SHA"),
            "hash_bound_input_count":complete,"status":"ALL_INPUTS_BOUND" if complete==len(TARGETS) else "INPUTS_INCOMPLETE",
            "inputs":results,"pairs":pairs}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    group=p.add_mutually_exclusive_group(required=True)
    group.add_argument("--fetch",action="store_true")
    group.add_argument("--local-dir",type=Path)
    group.add_argument("--synthetic",action="store_true")
    p.add_argument("--require-originals",action="store_true",help="Exit nonzero if any of the four originals is not hash-bound and measured.")
    args=p.parse_args()
    if args.synthetic and args.require_originals:
        p.error("--require-originals is not compatible with --synthetic")
    out=synthetic() if args.synthetic else observe(args)
    out.update(schema="studio-caas-structure-probe/2",numpy_version=np.__version__,scipy_version=scipy.__version__,
        parameters={"rate_hz":RATE,"fft_samples":FFT,"hop_samples":HOP,"chroma_bin_seconds":CHROMA_SECONDS,
                    "reference_window_bins":WINDOW,"time_ratios":SCALES,"min_score":MIN_SCORE,"min_above_shuffle_q95":MIN_ABOVE_NULL,
                    "min_bin_score":MIN_BIN_SCORE,"min_matched_bins":MIN_MATCHED_BINS,
                    "shuffle_draws":NULL_DRAWS,"shuffle_seed":SEED,
                    "reference_direction":"BIDIRECTIONAL_MAX_CANONICAL_COORDINATES", "chroma_pitch_range_hz":[55,2500],"chroma_peak_weight":"SQUARED_MAGNITUDE","time_interpolation":"LINEAR_CHROMA_BEFORE_NORMALIZATION",
                    "rhythm_search_bpm":[60,200], "rhythm_min_autocorrelation":0.15},
        policy={"melody_identity_established":False,"lead_melody_separated":False,"harmonic_labels_verified":False,"tempo_verified":False,
                "human_listening_performed":False,"authorship_verified":False,"rights_verified":False,
                "brand_recognition_measured":False,"quality_approved":False,"raw_media_exported":False,"site_publication":"NOT_AUTHORIZED"})
    print(json.dumps(out,ensure_ascii=False,allow_nan=False,indent=2))
    if args.require_originals and out.get("status")!="ALL_INPUTS_BOUND":
        raise SystemExit(2)

if __name__=="__main__":
    main()
