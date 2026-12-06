#!/usr/bin/env python3
"""Generate two synthetic stereo masters and independently meter them with FFmpeg."""
import argparse
import hashlib
import json
import math
import re
import struct
import subprocess
import tempfile
import wave
from pathlib import Path

SAMPLE_RATE = 48000
SECONDS = 20

def step(z):
    return 0.5 - 0.5 * math.cos(math.pi * max(0, min(1, z)))

def synth(path, show_peak):
    gain = 0.04518222116366 if show_peak else 0.07075117851607
    raw = bytearray(SAMPLE_RATE * SECONDS * 6)
    for i in range(SAMPLE_RATE * SECONDS):
        t = i / SAMPLE_RATE
        env = step(t/.02) * step((SECONDS-t)/.02)
        if show_peak:
            env *= 1 + (math.sqrt(10)-1)*step((t-6)/.02)*step((9.20-t)/.02)
        x = round(8388607 * gain * env * math.sin(2*math.pi*1000*t))
        sample = struct.pack("<i", x)[:3]
        raw[6*i:6*i+6] = sample * 2
    with wave.open(str(path), "wb") as w:
        w.setparams((2, 3, SAMPLE_RATE, 0, "NONE", "not compressed"))
        w.writeframes(raw)
    return hashlib.sha256(path.read_bytes()).hexdigest()

def analyze(path):
    p = subprocess.run(["ffmpeg","-hide_banner","-loglevel","verbose","-nostats","-i",str(path),"-af","ebur128=peak=true","-f","null","-"], check=True, text=True, capture_output=True)
    stats, summary = p.stderr.rsplit("Summary:", 1)
    v = lambda expr: float(re.search(expr, summary).group(1))
    integrated = v(r"\bI:\s*(-?[\d.]+)\s+LUFS")
    true_peak = v(r"True peak:\s*Peak:\s*(-?[\d.]+)\s+dBFS")
    windows = [(float(t),float(s)) for t,s in re.findall(r"\bt:\s*([\d.]+).*?\bS:\s*(-?[\d.]+)\s+I:",stats) if float(t)>=3]
    assert len(windows) >= 160, len(windows)
    at, maxs = max(windows,key=lambda w:w[1])
    return {"I_LUFS":integrated,"max_S_LUFS":maxs,"window_end_s":round(at,2),"true_peak_dBTP":true_peak,
            "matches_three_measured_parameters": abs(integrated+23)<=.2 and maxs<=-18 and true_peak<=-1}

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--output-dir",type=Path,help="Optional: keep the two synthetic WAV files")
    args=ap.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        folder=args.output_dir or Path(tmp)
        folder.mkdir(parents=True,exist_ok=True)
        items={}
        for name, peak in (("A-steady",False),("B-peak-window",True)):
            path=folder/(name+".wav")
            h=synth(path,peak)
            items[name]=dict(analyze(path),sha256=h)
        a,b=items.values()
        assert a["I_LUFS"]==b["I_LUFS"]==-23.0, items
        assert a["matches_three_measured_parameters"] and not b["matches_three_measured_parameters"], items
        assert b["max_S_LUFS"]>-17.8 and b["true_peak_dBTP"]<=-1, items
        ver=subprocess.check_output(["ffmpeg","-version"],text=True).splitlines()[0]
        print(json.dumps({"meter":ver,"profile":"EBU R 128 s1 v3, linear short-form example","not_a_broadcaster_acceptance":True,"signals":items},indent=2))
if __name__=="__main__":
    main()
