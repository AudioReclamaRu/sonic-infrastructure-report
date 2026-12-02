"""Stereo spatial identifiability diagnostic; never a source or lead-melody separator."""
import argparse
import hashlib
import itertools
import json
import os
import subprocess
from datetime import datetime, timezone
from urllib.error import URLError
from http.client import HTTPException
import numpy as np
from scipy import signal
import caas_music_structure_probe as p

FFT=2048
HOP=512
CENTER_RATIO=0.90
MIN_VIEW_FRACTION=0.05
MAX_SECONDS=40
PARAMETERS={"stft_fft":FFT,"stft_hop":HOP,"center_energy_ratio":CENTER_RATIO,
            "minimum_view_energy_fraction":MIN_VIEW_FRACTION,"rate_hz":p.RATE,
            "views":["CENTER_DOMINANT_MASK","SIDE_DIFFERENCE"],
            "comparison":"UNCHANGED_V02_SCREEN_PER_VIEW_EXPLORATORY_NOT_JOINT_TEST"}

def energy(x):
    return float(np.sum(np.asarray(x,dtype=float)**2))

def spatial_views(stereo):
    x=np.asarray(stereo,dtype=float)
    if x.ndim!=2 or x.shape[1]!=2 or len(x)<FFT or len(x)>MAX_SECONDS*p.RATE or not np.isfinite(x).all():
        raise ValueError("invalid bounded stereo input")
    mid=(x[:,0]+x[:,1])/2
    side=(x[:,0]-x[:,1])/2
    _,_,m=signal.stft(mid,fs=p.RATE,nperseg=FFT,noverlap=FFT-HOP,boundary="zeros",padded=True)
    _,_,s=signal.stft(side,fs=p.RATE,nperseg=FFT,noverlap=FFT-HOP,boundary="zeros",padded=True)
    em,es=abs(m)**2,abs(s)**2
    ratio=np.divide(em,em+es,out=np.zeros_like(em),where=em+es>1e-24)
    mask=ratio>=CENTER_RATIO
    _,y=signal.istft(m*mask,fs=p.RATE,nperseg=FFT,noverlap=FFT-HOP,boundary=True)
    y=y[:len(x)]
    total=energy(mid)+energy(side)
    left,right=energy(x[:,0]),energy(x[:,1])
    corr=float(np.dot(x[:,0],x[:,1])/np.sqrt(left*right)) if left>0 and right>0 else None
    fractions={"MID_SUM":energy(mid)/total if total else None,
               "CENTER_DOMINANT_MASK":energy(y)/total if total else None,
               "SIDE_DIFFERENCE":energy(side)/total if total else None}
    # These are signal-energy fractions, not additive source fractions.
    metrics={"stereo_duration_seconds":round(len(x)/p.RATE,6),
             "mid_energy_fraction":None if fractions["MID_SUM"] is None else round(fractions["MID_SUM"],6),
             "center_mask_energy_fraction":None if fractions["CENTER_DOMINANT_MASK"] is None else round(fractions["CENTER_DOMINANT_MASK"],6),
             "side_energy_fraction":None if fractions["SIDE_DIFFERENCE"] is None else round(fractions["SIDE_DIFFERENCE"],6),
             "left_right_uncentered_correlation":None if corr is None else round(float(np.clip(corr,-1,1)),6),
             "view_energy_fractions_not_source_fractions":True,
             "source_identity_verified":False}
    return {"MID_SUM":mid,"CENTER_DOMINANT_MASK":y,"SIDE_DIFFERENCE":side},fractions,metrics

def view_features(stereo):
    views,fracs,metrics=spatial_views(stereo)
    selected,records={},{}
    for name in PARAMETERS["views"]:
        f=fracs[name]
        if f is None or f<MIN_VIEW_FRACTION:
            records[name]={"status":"INSUFFICIENT_VIEW_ENERGY","pitch_class_bins":None}
            continue
        z,summary=p.extract(views[name])
        selected[name]=z
        records[name]={"status":"MIXTURE_VIEW_FEATURES_MEASURED","pitch_class_bins":summary["pitch_class_bins"],
                       "nonzero_pitch_class_bins":summary["nonzero_pitch_class_bins"],
                       "global_pitch_class_entropy_normalized":summary["global_pitch_class_entropy_normalized"]}
    return selected,{"spatial":metrics,"views":records}

def decode_stereo(raw,duration):
    proc=subprocess.run(["ffmpeg","-v","error","-nostdin","-xerror","-protocol_whitelist","pipe",
        "-f","mp3","-i","pipe:0","-map","0:a:0","-ac","2","-ar",str(p.RATE),"-t","41",
        "-c:a","pcm_f32le","-f","f32le","pipe:1"],input=raw,stdout=subprocess.PIPE,stderr=subprocess.PIPE,check=True,timeout=30)
    a=np.frombuffer(proc.stdout,dtype="<f4")
    if len(a)%2: raise ValueError("stereo frame mismatch")
    x=a.reshape(-1,2).astype(float)
    if not len(x) or len(x)>MAX_SECONDS*p.RATE or not np.isfinite(x).all() or abs(len(x)/p.RATE-duration)>0.20:
        raise ValueError("duration or signal mismatch")
    return x

def observe():
    inputs,features=[],{}
    for ident,name,digest,duration in p.TARGETS:
        row={"id":ident,"source_url":p.ORIGIN+name,"expected_sha256":digest,"observed_sha256":None,
             "status":"INPUT_UNAVAILABLE","measurements":None}
        try:
            raw=p.fetch(name)
            row["observed_sha256"]=hashlib.sha256(raw).hexdigest()
            row["status"]="HASH_OR_SIZE_MISMATCH"
            if p.bind(raw,digest):
                row["status"]="DECODE_OR_FEATURE_FAILURE"
                x=decode_stereo(raw,duration)
                features[ident],row["measurements"]=view_features(x)
                row["status"]="HASH_BOUND_STEREO_MEASURED"
        except (ValueError,OSError,URLError,HTTPException,subprocess.SubprocessError) as e:
            row["error_type"]=type(e).__name__
        inputs.append(row)
    pairs=[]
    for a,b in itertools.combinations([t[0] for t in p.TARGETS],2):
        for view in PARAMETERS["views"]:
            result={"status":"INPUT_OR_VIEW_NOT_ELIGIBLE","best":None}
            if view in features.get(a,{}) and view in features.get(b,{}):
                result=p.compare(features[a][view],features[b][view])
            pairs.append({"reference":a,"other":b,"view":view,**result})
    count=sum(x["status"]=="HASH_BOUND_STEREO_MEASURED" for x in inputs)
    return {"schema":"studio-caas-spatial-diagnostic/1","scope":"HISTORICAL_EXPLORATORY_STEREO_VIEWS",
            "parameters":PARAMETERS,"source_run_id":p.SOURCE_RUN,"prior_structure_run_id":46853070205,
            "run_id":os.environ.get("GITHUB_RUN_ID"),"checkout_sha":subprocess.check_output(["git","rev-parse","HEAD"],text=True).strip(),
            "observed_utc":datetime.now(timezone.utc).isoformat(),"hash_bound_inputs":count,
            "inputs":inputs,"pairs":pairs,"policy":{"source_separation_verified":False,"lead_melody_relation":None,
            "lead_position_verified":False,"recognition_measured":False,"human_listening":False,
            "rights_verified":False,"quality_approved":False,"audio_exported":False,"publication_allowed":False}}

def synth_stems(notes,backing_root_shift=0):
    # Independent known signals; not a model of real studio instrumentation.
    lead=p.synthetic_tones(notes)*0.25
    n=round(p.CHROMA_SECONDS*p.RATE)
    t=np.arange(n)/p.RATE
    fade=np.minimum(1,np.minimum(t/.012,(n/p.RATE-t)/.018)).clip(0,1)
    backing=[]
    for i in range(len(notes)):
        root=[40,45,47,40][(i//6)%4]+backing_root_shift
        backing.append(.32*fade*sum(np.sin(2*np.pi*440*2**((root+k-69)/12)*t) for k in (0,4,7))/3)
    return lead,np.concatenate(backing)

def mix(lead,backing,geometry):
    if geometry=="CENTER_LEAD_PANNED_BACKING":
        return np.column_stack((lead+backing,lead))
    if geometry=="COLOCATED_CENTER":
        return np.column_stack((lead+backing,lead+backing))
    if geometry=="PANNED_LEAD_CENTER_BACKING":
        return np.column_stack((lead+backing,backing))
    raise ValueError("unknown geometry")

def benchmark():
    from benchmark_structure import melody
    rows=[]
    for seed in (7103, 8129, 9151, 10133):
        a=melody(seed)
        b=melody(seed+7777)
        for geom in ("CENTER_LEAD_PANNED_BACKING","COLOCATED_CENTER","PANNED_LEAD_CENTER_BACKING"):
            for relation,other,rootshift in (("SAME_LEAD_CHANGED_BACKING",a,5),("DIFFERENT_LEAD_SHARED_BACKING",b,0)):
                ax=mix(*synth_stems(a),geom)
                bx=mix(*synth_stems(other,rootshift),geom)
                av,af,_=spatial_views(ax)
                bv,bf,_=spatial_views(bx)
                for name in ("MID_SUM","CENTER_DOMINANT_MASK"):
                    pred=None
                    score=None
                    if af[name] is not None and bf[name] is not None and min(af[name],bf[name])>=MIN_VIEW_FRACTION:
                        result=p.compare(p.extract(av[name])[0],p.extract(bv[name])[0])
                        pred=result["status"]=="ORDERED_CHROMA_SIMILARITY_CANDIDATE"
                        score=None if result["best"] is None else result["best"]["score"]
                    rows.append({"seed":seed,"geometry":geom,"relation_by_construction":relation,
                        "view":name,"candidate":pred,"score":score})
    groups=[]
    for geom in sorted({x["geometry"] for x in rows}):
        for relation in sorted({x["relation_by_construction"] for x in rows}):
            for view in ("MID_SUM","CENTER_DOMINANT_MASK"):
                q=[x for x in rows if (x["geometry"],x["relation_by_construction"],x["view"])==(geom,relation,view)]
                groups.append({"geometry":geom,"relation_by_construction":relation,"view":view,"n":len(q),
                               "candidates":sum(x["candidate"] is True for x in q),"ineligible":sum(x["candidate"] is None for x in q)})
    return {"scope":"SYNTHETIC_KNOWN_STEMS_NOT_CAAS","fixed_seeds":[7103,8129,9151,10133],
            "groups":groups,"rows":rows,"real_world_accuracy_verified":False,
            "lead_separation_verified":False}

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--benchmark",action="store_true")
    args=parser.parse_args()
    if args.benchmark:
        out=benchmark()
        print("SPATIAL_BENCHMARK "+json.dumps(out,allow_nan=False,sort_keys=True),flush=True)
    else:
        out=observe()
        print("CAAS_SPATIAL "+json.dumps(out,allow_nan=False,sort_keys=True),flush=True)
        if out["hash_bound_inputs"]!=4: raise SystemExit(2)
