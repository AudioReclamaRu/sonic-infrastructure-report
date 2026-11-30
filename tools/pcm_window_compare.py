#!/usr/bin/env python3
"""Compare annotated windows of two local integer PCM files, never approve audio."""
import argparse
import hashlib
import json
import math
import re
import struct
from pathlib import Path

if __package__:
    from .pcm_wave_inspect import MAX_BYTES, InputError, dbfs, parse_wave
else:
    from pcm_wave_inspect import MAX_BYTES, InputError, dbfs, parse_wave

SCHEMA = "studio-pcm-window-comparison/1"
KINDS = ("SPEECH", "ROOM_TONE", "TRANSITION")
POLICY = {
    "actual_alignment_verified": False, "window_labels_verified": False,
    "authorization_verified": False, "processing_cause_verified": False,
    "speech_content_verified": False, "perceptual_quality": "NOT_EVALUATED",
    "clipping_history": "NOT_ESTABLISHED", "lufs": "NOT_MEASURED",
    "true_peak": "NOT_MEASURED", "acoustic_spl": "NOT_MEASURED",
    "snr": "NOT_MEASURED", "recipient_compliance": "NOT_ESTABLISHED",
    "production_release": "NOT_AUTHORIZED",
}


def require(ok, message):
    if not ok:
        raise InputError(message)


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def exact(obj, fields, label):
    require(isinstance(obj, dict) and set(obj) == set(fields), label)


def validate_plan(plan, sha_a, sha_b, frames):
    exact(plan, ("schema", "classification", "alignment", "sha256_A",
                 "sha256_B", "windows"), "plan fields")
    require(plan["schema"] == SCHEMA and
            plan["classification"] in ("SYNTHETIC", "AUTHORIZED_LOCAL") and
            plan["alignment"] == "DECLARED_SAME_SOURCE_SAMPLE_ALIGNED",
            "unsupported plan scope or alignment")
    require(plan["sha256_A"] == sha_a and plan["sha256_B"] == sha_b,
            "input hash mismatch")
    windows = plan["windows"]
    require(isinstance(windows, list) and 1 <= len(windows) <= 256, "window count")
    ids, previous_end = set(), 0
    for w in windows:
        exact(w, ("id", "kind", "start_frame", "end_frame"), "window fields")
        ident, start, end = w["id"], w["start_frame"], w["end_frame"]
        require(isinstance(ident, str) and re.fullmatch(r"[A-Za-z0-9_-]{1,64}", ident)
                and ident not in ids, "invalid or duplicate window ID")
        require(w["kind"] in KINDS, "unknown window kind")
        require(type(start) is int and type(end) is int and 0 <= start < end <= frames,
                "invalid frame interval")
        require(start >= previous_end, "overlapping or unordered windows")
        previous_end = end
        ids.add(ident)
    return windows


def measure_pair(audio_a, audio_b, channels, bits, start, end):
    width, scale = bits // 8, 1 << (bits - 1)
    align, n = channels * width, end - start
    out = []
    for c in range(channels):
        sa = sb = sd = pa = pb = changed = rail_a = rail_b = 0
        for offset in range(start * align + c * width, end * align, align):
            x = int.from_bytes(audio_a[offset:offset+width], "little", signed=True)
            y = int.from_bytes(audio_b[offset:offset+width], "little", signed=True)
            sa += x*x
            sb += y*y
            sd += (y-x)**2
            pa, pb = max(pa, abs(x)), max(pb, abs(y))
            changed += x != y
            rail_a += x in (-scale, scale-1)
            rail_b += y in (-scale, scale-1)
        def rms_dbfs(s):
            return dbfs(math.sqrt(s / n) / scale)
        delta = round(10 * math.log10(sb / sa), 6) if sa and sb else None
        out.append({
            "channel_index": c+1,
            "A": {"sample_peak_dbfs": dbfs(pa / scale),
                  "rms_dbfs_unweighted": rms_dbfs(sa), "rail_samples": rail_a,
                  "all_zero": sa == 0},
            "B": {"sample_peak_dbfs": dbfs(pb / scale),
                  "rms_dbfs_unweighted": rms_dbfs(sb), "rail_samples": rail_b,
                  "all_zero": sb == 0},
            "rms_change_B_minus_A_db": delta,
            "difference_rms_dbfs_unweighted": rms_dbfs(sd),
            "changed_samples": changed, "changed_fraction": changed / n,
            "nonzero_to_all_zero": sa != 0 and sb == 0,
            "rail_count_increase": rail_b > rail_a,
        })
    return out


def compare(raw_a, raw_b, plan):
    audio_a, ca, ra, ba, _ = parse_wave(raw_a)
    audio_b, cb, rb, bb, _ = parse_wave(raw_b)
    require((ca, ra, ba, len(audio_a)) == (cb, rb, bb, len(audio_b)),
            "comparison requires identical PCM format and frame count")
    frames = len(audio_a) // (ca * (ba // 8))
    sha_a, sha_b = digest(raw_a), digest(raw_b)
    windows = validate_plan(plan, sha_a, sha_b, frames)
    total = sum(w["end_frame"] - w["start_frame"] for w in windows)
    plan_sha = digest(json.dumps(plan, sort_keys=True, ensure_ascii=False,
                                separators=(",", ":"), allow_nan=False).encode("utf-8"))
    return {
        "status": "PCM_WINDOW_MEASUREMENTS_ONLY",
        "classification": plan["classification"], "plan_sha256": plan_sha,
        "sha256_A": sha_a, "sha256_B": sha_b, "frames": frames,
        "sample_rate_hz": ra, "sample_bits": ba, "channel_count": ca,
        "annotated_frames": total, "unannotated_frames": frames-total,
        "whole_file": measure_pair(audio_a, audio_b, ca, ba, 0, frames),
        "windows": [{**w, "channels": measure_pair(
            audio_a, audio_b, ca, ba, w["start_frame"], w["end_frame"])}
                    for w in windows],
        "policy": dict(POLICY), "decision": "NO_AUTOMATIC_QUALITY_OR_RELEASE_CONCLUSION",
    }


def demo():
    def wav(values):
        payload = struct.pack("<" + "h"*len(values), *values)
        fmt = struct.pack("<HHIIHH", 1, 1, 48000, 96000, 2, 16)
        body = b"WAVEfmt " + struct.pack("<I", len(fmt)) + fmt
        body += b"data" + struct.pack("<I", len(payload)) + payload
        return b"RIFF" + struct.pack("<I", len(body)) + body
    a = wav([12000, -12000, 12000, -12000, 4000, -4000, 1000, -1000])
    b = wav([12000, -12000, 12000, -12000, 0, 0, 500, -500])
    plan = {"schema": SCHEMA, "classification": "SYNTHETIC",
            "alignment": "DECLARED_SAME_SOURCE_SAMPLE_ALIGNED",
            "sha256_A": digest(a), "sha256_B": digest(b),
            "windows": [
                {"id": "speech", "kind": "SPEECH", "start_frame": 0, "end_frame": 4},
                {"id": "tail", "kind": "TRANSITION", "start_frame": 4, "end_frame": 6},
                {"id": "background", "kind": "ROOM_TONE", "start_frame": 6, "end_frame": 8},
            ]}
    return a, b, plan


def read_limited(path, size):
    with path.open("rb") as f:
        data = f.read(size+1)
    require(len(data) <= size, "input exceeds local size cap")
    return data


def unique_keys(pairs):
    out = {}
    for k, v in pairs:
        require(k not in out, "duplicate JSON key")
        out[k] = v
    return out


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--demo", action="store_true")
    mode.add_argument("--compare", nargs=2, type=Path, metavar=("A", "B"))
    parser.add_argument("--plan", type=Path)
    args = parser.parse_args()
    try:
        if args.demo:
            require(args.plan is None, "demo does not accept a plan")
            a, b, plan = demo()
        else:
            require(args.plan is not None, "comparison plan required")
            plan = json.loads(read_limited(args.plan, 256*1024).decode("utf-8"),
                              object_pairs_hook=unique_keys)
            a, b = [read_limited(p, MAX_BYTES) for p in args.compare]
        print(json.dumps(compare(a, b, plan), indent=2, ensure_ascii=False, allow_nan=False))
        return 0
    except (OSError, UnicodeError, json.JSONDecodeError):
        print(json.dumps({"status": "HOLD_INVALID_INPUT", "reason": "cannot read local inputs",
                          "production_release": "NOT_AUTHORIZED"}))
    except (InputError, TypeError, KeyError) as exc:
        # Never echo arbitrary identifiers, paths, or raw input content.
        print(json.dumps({"status": "HOLD_INVALID_INPUT",
                          "reason": str(exc) if isinstance(exc, InputError) else "invalid input fields",
                          "production_release": "NOT_AUTHORIZED"}))
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
