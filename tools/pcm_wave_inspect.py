#!/usr/bin/env python3
"""Read-only inspection of a deliberately narrow integer PCM RIFF/WAVE subset.

No resampling, loudness metering, true-peak estimation, listening or release decision.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import struct
from pathlib import Path

MAX_BYTES = 64 * 1024 * 1024


class InputError(ValueError):
    pass


def dbfs(amplitude):
    # JSON null represents zero amplitude, not a measured finite floor.
    return None if amplitude == 0 else round(20 * math.log10(amplitude), 6)


def parse_wave(raw: bytes):
    """Return validated PCM data and format, with the original strict subset."""
    if len(raw) > MAX_BYTES:
        raise InputError("file exceeds local inspection size cap")
    if len(raw) < 12 or raw[:4] != b"RIFF" or raw[8:12] != b"WAVE":
        raise InputError("expected little-endian RIFF/WAVE")
    if struct.unpack_from("<I", raw, 4)[0] + 8 != len(raw):
        raise InputError("RIFF size does not match actual byte count")

    fmt, audio = None, None
    pos = 12
    skipped_chunks = 0
    while pos < len(raw):
        if len(raw) - pos < 8:
            raise InputError("incomplete chunk header")
        tag, size = struct.unpack_from("<4sI", raw, pos)
        start = pos + 8
        end = start + size
        next_pos = end + (size & 1)
        if next_pos > len(raw):
            raise InputError("truncated chunk or missing word-boundary padding")
        if tag == b"fmt ":
            if fmt is not None or audio is not None:
                raise InputError("duplicate or late format chunk")
            if size not in (16, 18):
                raise InputError("only simple PCM format chunks are supported")
            fmt = struct.unpack_from("<HHIIHH", raw, start)
            if size == 18 and struct.unpack_from("<H", raw, start + 16)[0] != 0:
                raise InputError("unsupported format extension")
        elif tag == b"data":
            if fmt is None or audio is not None:
                raise InputError("missing preceding format or duplicate data chunk")
            audio = memoryview(raw)[start:end]
        else:
            skipped_chunks += 1
        pos = next_pos

    if fmt is None or audio is None:
        raise InputError("missing format or data chunk")
    format_tag, channels, rate, byte_rate, align, bits = fmt
    if format_tag != 1 or channels not in (1, 2) or bits not in (16, 24):
        raise InputError("supported subset: format tag 1, mono/stereo, 16/24-bit integer PCM")
    width = bits // 8
    if rate <= 0 or align != channels * width or byte_rate != rate * align:
        raise InputError("inconsistent sample rate, block alignment or byte rate")
    if not len(audio) or len(audio) % align:
        raise InputError("empty or incomplete PCM frame data")

    return audio, channels, rate, bits, skipped_chunks


def inspect_wave(raw: bytes) -> dict:
    audio, channels, rate, bits, skipped_chunks = parse_wave(raw)
    width = bits // 8
    align = channels * width
    frames = len(audio) // align
    scale = 1 << (bits - 1)
    minima = [scale] * channels
    maxima = [-scale] * channels
    sums = [0] * channels
    sums_sq = [0] * channels
    low_rail = [0] * channels
    high_rail = [0] * channels
    mono_sum_sq = 0
    for offset in range(0, len(audio), align):
        frame = []
        for c in range(channels):
            i = offset + c * width
            value = int.from_bytes(audio[i:i+width], "little", signed=True)
            frame.append(value)
            minima[c] = min(minima[c], value)
            maxima[c] = max(maxima[c], value)
            sums[c] += value
            sums_sq[c] += value * value
            low_rail[c] += value == -scale
            high_rail[c] += value == scale - 1
        if channels == 2:
            mono_sum_sq += (frame[0] + frame[1]) ** 2

    per_channel = []
    for c in range(channels):
        peak = max(abs(minima[c]), abs(maxima[c])) / scale
        rms = math.sqrt(sums_sq[c] / frames) / scale
        per_channel.append({
            "channel_index": c + 1,
            "minimum_code": minima[c],
            "maximum_code": maxima[c],
            "sample_peak_dbfs": dbfs(peak),
            "rms_dbfs_unweighted_including_dc_and_silence": dbfs(rms),
            "mean_normalized_signed": sums[c] / (frames * scale),
            "negative_rail_samples": low_rail[c],
            "positive_rail_samples": high_rail[c],
            "all_zero": sums_sq[c] == 0,
        })
    mono = None
    if channels == 2:
        # Fixed arithmetic matrix, not a prediction of a device's downmix.
        mono = {
            "matrix": "(L+R)/2",
            "rms_dbfs_unweighted": dbfs(math.sqrt(mono_sum_sq / frames) / (2 * scale)),
            "all_zero": mono_sum_sq == 0,
        }
    return {
        "schema": "pcm-wave-inspection/1",
        "status": "SUPPORTED_SUBSET_MEASURED",
        "sha256": hashlib.sha256(raw).hexdigest(),
        "file_bytes": len(raw),
        "data_bytes": len(audio),
        "frames": frames,
        "duration_seconds": frames / rate,
        "sample_rate_hz": rate,
        "sample_bits": bits,
        "channel_count": channels,
        "skipped_chunks": skipped_chunks,
        "per_channel": per_channel,
        "equal_weight_mono": mono,
        "true_peak": "NOT_MEASURED",
        "integrated_loudness": "NOT_MEASURED",
        "acoustic_spl": "NOT_MEASURED",
        "clipping_history": "NOT_ESTABLISHED",
        "perceptual_quality": "NOT_EVALUATED",
        "recipient_compliance": "NOT_ESTABLISHED",
        "production_release": "NOT_AUTHORIZED",
    }


def inspect_path(path: Path) -> dict:
    with path.open("rb") as f:
        return inspect_wave(f.read(MAX_BYTES + 1))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    args = parser.parse_args()
    try:
        result = inspect_path(args.input)
    except (OSError, InputError) as exc:
        # Avoid printing the input filename or private filesystem location.
        message = str(exc) if isinstance(exc, InputError) else "cannot read local input"
        print(json.dumps({"status": "HOLD_UNSUPPORTED_OR_INVALID_INPUT",
                          "reason": message, "production_release": "NOT_AUTHORIZED"}))
        return 2
    print(json.dumps(result, indent=2, allow_nan=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
