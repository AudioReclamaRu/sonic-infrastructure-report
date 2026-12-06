#!/usr/bin/env python3
"""Offline G.711 A-law/DTMF IVR demonstration; never opens a network connection.
Requires Python 3.9+ and FFmpeg with Flite, or eSpeak for Russian. Reference receiver only:
no substitute for a PBX, DTMF conformance test or human listening test.
"""
import argparse
import hashlib
import json
import math
import shutil
import struct
import subprocess
import tempfile
import wave
from pathlib import Path

FS = 8000
LOW = (697, 770, 852, 941)
HIGH = (1209, 1336, 1477)
KEYS = ("123", "456", "789", "*0#")
TEXTS = {"ru": "Для отдела продаж нажмите один. Для службы поддержки нажмите два.",
         "en": "For sales, press one. For support, press two."}
EXPECTED = {"1": "sales", "2": "support", "3": "invalid_input", None: "repeat_menu"}


def ffmpeg(*args):
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", *map(str, args)], check=True)


def codec_roundtrip(source, encoded, decoded):
    ffmpeg("-i", source, "-ar", FS, "-ac", 1, "-c:a", "pcm_alaw", encoded)
    ffmpeg("-i", encoded, "-ar", FS, "-ac", 1, "-c:a", "pcm_s16le", decoded)
    if shutil.which("ffprobe"):
        codec = subprocess.check_output(["ffprobe", "-v", "error", "-select_streams", "a:0", "-show_entries",
                                         "stream=codec_name", "-of", "csv=p=0", str(encoded)], text=True).strip()
        if codec != "pcm_alaw":
            raise ValueError(f"Unexpected encoded codec: {codec}")


def pcm(path):
    with wave.open(str(path), "rb") as w:
        if (w.getframerate(), w.getnchannels(), w.getsampwidth()) != (FS, 1, 2):
            raise ValueError("Unexpected decoded WAV profile")
        data = w.readframes(w.getnframes())
    return struct.unpack("<" + "h" * (len(data) // 2), data)


def wav(path, samples):
    with wave.open(str(path), "wb") as w:
        w.setparams((1, 2, FS, 0, "NONE", "not compressed"))
        w.writeframes(struct.pack("<" + "h" * len(samples), *samples))


def tone(key, n=1600):
    if key is None:
        return [0] * n
    low, high = next((LOW[i], HIGH[j]) for i, row in enumerate(KEYS)
                     for j, k in enumerate(row) if k == key)
    return [int(6000 * (math.sin(2 * math.pi * low * x / FS)
                        + math.sin(2 * math.pi * high * x / FS))) for x in range(n)]


def receive(samples):
    if not samples or max(map(abs, samples)) < 1000:
        return None

    def power(f):
        c = sum(s * math.cos(2 * math.pi * f * i / FS) for i, s in enumerate(samples))
        d = sum(s * math.sin(2 * math.pi * f * i / FS) for i, s in enumerate(samples))
        return c*c + d*d

    def peak(group):
        p = sorted(((power(f), i) for i, f in enumerate(group)), reverse=True)
        return p[0][1] if p[0][0] > 4*p[1][0] else None

    i, j = peak(LOW), peak(HIGH)
    return KEYS[i][j] if i is not None and j is not None else None


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--lang", choices=("en", "ru"), default="en")
    args = parser.parse_args()
    out = args.out
    text = TEXTS[args.lang]
    out.mkdir(parents=True, exist_ok=True)
    speech = shutil.which("espeak-ng") or shutil.which("espeak")
    if not shutil.which("ffmpeg") or (args.lang == "ru" and not speech):
        parser.error("FFmpeg is required; Russian also requires eSpeak")
    with tempfile.TemporaryDirectory() as tmpname:
        tmp = Path(tmpname)
        source = tmp / "prompt.wav"
        if args.lang == "ru":
            subprocess.run([speech, "-v", "ru", "-s", "135", "-w", str(source), text], check=True)
        else:
            textfile = tmp / "prompt.txt"
            textfile.write_text(text, encoding="utf-8")
            ffmpeg("-f", "lavfi", "-i", f"flite=textfile={textfile}:voice=slt", source)
        encoded, decoded = out / "prompt-g711-alaw.wav", out / "prompt-decoded.wav"
        codec_roundtrip(source, encoded, decoded)
        prompt = list(pcm(decoded))
        cases = [
            ("correct_support", "2", "support", EXPECTED, "PASS"),
            ("misrouted_support", "2", "support", {**EXPECTED, "2": "sales"}, "FAIL_ROUTE"),
            ("wrong_digit", "1", "support", EXPECTED, "FAIL_INPUT"),
            ("invalid_input", "3", "invalid_input", EXPECTED, "PASS"),
            ("no_input", None, "repeat_menu", EXPECTED, "PASS"),
        ]
        rows = []
        for name, sent, expected, routes, anticipated in cases:
            source, wire, result = [tmp / (name + suffix) for suffix in ("-src.wav", "-wire.wav", "-dec.wav")]
            wav(source, tone(sent))
            codec_roundtrip(source, wire, result)
            key = receive(pcm(result))
            destination = routes.get(key, "invalid_input")
            expected_key = "2" if expected == "support" else sent
            verdict = "FAIL_INPUT" if key != expected_key else ("PASS" if destination == expected else "FAIL_ROUTE")
            rows.append(dict(id=name, input_sent=sent, receiver_key=key,
                             expected_destination=expected, actual_destination=destination,
                             expected_verdict=anticipated, verdict=verdict,
                             test_pass=(key == sent and verdict == anticipated)))
            if name in ("correct_support", "misrouted_support"):
                wav(out / (name + ".wav"), prompt + [0]*2000 + list(pcm(result)))
        artifacts = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(out.glob("*.wav"))}
        report = {"scope": "OFFLINE_SIMULATION_NOT_PBX", "speech": "synthetic eSpeak Russian" if args.lang == "ru" else "synthetic Flite English",
                  "prompt": text, "codec": "G.711 A-law", "decoded_rate_hz": FS,
                  "blinded_listening": "NOT_RUN", "pbx": "NOT_RUN",
                  "cases": rows, "artifacts_sha256": artifacts}
        (out / "receipt.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(json.dumps(report, ensure_ascii=False, indent=2))
        if not all(row["test_pass"] for row in rows):
            raise SystemExit(1)


if __name__ == "__main__":
    main()
