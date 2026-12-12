#!/usr/bin/env python3
"""Check exact unity-gain additivity of two local PCM components and a mix.

This is not source separation, a DAW reconstruction or a master release gate.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import struct
from pathlib import Path

if __package__:
    from .pcm_wave_inspect import MAX_BYTES, InputError, parse_wave
else:
    from pcm_wave_inspect import MAX_BYTES, InputError, parse_wave


def samples(data, width):
    for i in range(0, len(data), width):
        yield int.from_bytes(data[i:i+width], "little", signed=True)


def check(mix_raw, dialogue_raw, background_raw):
    parsed = [parse_wave(raw) for raw in (mix_raw, dialogue_raw, background_raw)]
    mix, channels, rate, bits, _ = parsed[0]
    for audio, ch, hz, depth, _ in parsed[1:]:
        if (ch, hz, depth, len(audio)) != (channels, rate, bits, len(mix)):
            raise InputError("component rate, bit depth, channel count or frame count differs")
    width = bits // 8
    scale = 1 << (bits - 1)
    frames = len(mix) // (width * channels)
    rows = [{"channel_index": c+1, "mismatch_samples": 0,
             "first_mismatch_frame_zero_based": None,
             "max_abs_residual_codes": 0, "residual_sum_squares_codes": 0,
             "unclipped_sum_out_of_range_samples": 0}
            for c in range(channels)]
    mismatch_frames = 0
    any_mismatch = False
    streams = [samples(p[0], width) for p in parsed]
    for i, (m, d, b) in enumerate(zip(*streams)):
        c = i % channels
        if c == 0:
            any_mismatch = False
        row = rows[c]
        expected = d + b
        residual = m - expected
        if not -scale <= expected < scale:
            row["unclipped_sum_out_of_range_samples"] += 1
        if residual:
            row["mismatch_samples"] += 1
            if row["first_mismatch_frame_zero_based"] is None:
                row["first_mismatch_frame_zero_based"] = i // channels
            row["max_abs_residual_codes"] = max(row["max_abs_residual_codes"], abs(residual))
            row["residual_sum_squares_codes"] += residual * residual
            any_mismatch = True
        if c == channels - 1:
            mismatch_frames += any_mismatch
    return {
        "schema": "studio-pcm-stem-sum/1",
        "status": "EXACT_ADDITIVITY" if not mismatch_frames else "SUM_DIFFERS",
        "assumption": "SAME_ORIGIN_ORDER_AND_GAIN_UNITY_LINEAR_SUM_NO_PROCESSING",
        "sha256": {name: hashlib.sha256(raw).hexdigest()
                   for name, raw in zip(("mix", "dialogue_candidate", "background_candidate"),
                                        (mix_raw, dialogue_raw, background_raw))},
        "channels": channels, "sample_rate_hz": rate, "bits": bits, "frames": frames,
        "mismatch_frames": mismatch_frames, "per_channel": rows,
        "source_identity_verified": False,
        "actual_alignment_verified": False,
        "cause_of_residual_established": False,
        "perceptual_quality": "NOT_EVALUATED",
        "rights_verified": False, "production_release": "NOT_AUTHORIZED",
    }


def demo():
    """Two incompatible component histories of identical valid WAVE bytes."""
    def wav(values):
        payload = struct.pack("<" + "h"*len(values), *values)
        fmt = struct.pack("<HHIIHH", 1, 1, 48000, 96000, 2, 16)
        body = b"WAVEfmt " + struct.pack("<I", len(fmt)) + fmt
        body += b"data" + struct.pack("<I", len(payload)) + payload
        return b"RIFF" + struct.pack("<I", len(body)) + body

    d = [1000, -1000, 500, -500]
    b = [400, 400, -400, -400]
    h = [300, -300, -200, 200]
    a2 = [x+y for x, y in zip(d, h)]
    b2 = [x-y for x, y in zip(b, h)]
    m1 = wav([x+y for x, y in zip(d, b)])
    m2 = wav([x+y for x, y in zip(a2, b2)])
    if m1 != m2 or wav(d) == wav(a2) or wav(b) == wav(b2):
        raise AssertionError("counterexample construction failed")
    one = check(m1, wav(d), wav(b))
    two = check(m2, wav(a2), wav(b2))
    if one["status"] != "EXACT_ADDITIVITY" or two["status"] != "EXACT_ADDITIVITY":
        raise AssertionError("counterexample additivity failed")
    return {
        "receipt_schema": "sc-044-pcm-stem-counterexample/1",
        "source_kind": "SYNTHETIC_INTEGER_PCM",
        "channels": 1, "sample_rate_hz": 48000, "bits": 16, "frames": 4,
        "construction": "dialogue_2 = dialogue_1 + h; background_2 = background_1 - h",
        "perturbation_codes": h,
        "identical_mix_bytes": m1 == m2,
        "different_dialogue_bytes": wav(d) != wav(a2),
        "different_background_bytes": wav(b) != wav(b2),
        "dialogue_1_codes": d, "dialogue_2_codes": a2,
        "background_1_codes": b, "background_2_codes": b2,
        "mix_codes": [x+y for x, y in zip(d, b)],
        "history_1": one, "history_2": two,
    }


def read_local(path):
    with path.open("rb") as file:
        return file.read(MAX_BYTES + 1)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--demo", action="store_true")
    parser.add_argument("files", nargs="*", type=Path, metavar="WAV")
    args = parser.parse_args(argv)
    if args.demo and not args.files:
        print(json.dumps(demo(), indent=2, allow_nan=False))
        return 0
    if args.demo or len(args.files) != 3:
        parser.error("use --demo or MIX.wav DIALOGUE.wav BACKGROUND.wav")
    try:
        result = check(*(read_local(p) for p in args.files))
    except (OSError, InputError) as exc:
        print(json.dumps({"status": "HOLD_UNSUPPORTED_OR_INVALID_INPUT",
                          "reason": str(exc) if isinstance(exc, InputError) else "cannot read local input",
                          "production_release": "NOT_AUTHORIZED"}))
        return 2
    print(json.dumps(result, indent=2, allow_nan=False))
    return 0 if result["status"] == "EXACT_ADDITIVITY" else 1


if __name__ == "__main__":
    raise SystemExit(main())
