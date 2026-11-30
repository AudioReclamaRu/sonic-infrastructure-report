#!/usr/bin/env python3
"""Offline, bounded speech-timing estimates from reported rehearsal measurements.

No automatic text segmentation, media measurement, linguistic review or release approval.
"""
import argparse
import json
from fractions import Fraction
from pathlib import Path

SCHEMA = "speech-timing-budget/1"
BASIS = "elapsed_voice_block_including_internal_pauses"
PAUSES = "internal_in_samples_external_exclusive"
PROFILE_KEYS = ("locale", "voice_profile", "read_style", "unit_method", "timing_basis")


class InputError(ValueError):
    """Invalid or inconsistent input."""


def obj(x, label):
    if not isinstance(x, dict):
        raise InputError(f"{label}: expected object")
    return x


def nonblank(x, label):
    if not isinstance(x, str) or not x.strip() or x != x.strip():
        raise InputError(f"{label}: expected nonblank trimmed string")
    return x


def integer(x, label, minimum=1):
    if type(x) is not int or x < minimum:
        raise InputError(f"{label}: expected integer >= {minimum}")
    return x


def profile(x):
    x = obj(x, "profile")
    if set(x) != set(PROFILE_KEYS):
        raise InputError("profile: exact fields required")
    result = {k: nonblank(x[k], k) for k in PROFILE_KEYS}
    if result["timing_basis"] != BASIS:
        raise InputError("profile: use elapsed voice-block time including internal pauses")
    return result


def estimate(data):
    data = obj(data, "input")
    if data.get("schema") != SCHEMA:
        raise InputError("unsupported schema")
    origin = data.get("data_origin")
    if origin not in ("SYNTHETIC", "USER_REPORTED"):
        raise InputError("data_origin must be SYNTHETIC or USER_REPORTED")
    p = profile(data.get("profile"))
    seen_sample = set()
    seen_content = set()

    def rows(name, minimum):
        group = data.get(name)
        if not isinstance(group, list) or len(group) < minimum:
            raise InputError(f"{name}: require at least {minimum} distinct text samples")
        out = []
        for raw in group:
            r = obj(raw, name)
            sid = nonblank(r.get("sample_id"), "sample_id")
            cid = nonblank(r.get("content_id"), "content_id")
            nonblank(r.get("revision"), "revision")
            if sid in seen_sample or cid in seen_content:
                raise InputError("duplicate sample_id or content_id across partitions")
            seen_sample.add(sid)
            seen_content.add(cid)
            if profile(r.get("profile")) != p:
                raise InputError("mixed measurement profiles")
            u = integer(r.get("units"), "units")
            ms = integer(r.get("elapsed_ms"), "elapsed_ms")
            out.append((sid, u, Fraction(ms, u)))
        return out

    calibration = rows("calibration", 3)
    validation = rows("validation", 1)
    target = obj(data.get("target"), "target")
    cid = nonblank(target.get("content_id"), "target content_id")
    revision = nonblank(target.get("revision"), "target revision")
    if cid in seen_content:
        raise InputError("target must be distinct from calibration and validation texts")
    if profile(target.get("profile")) != p:
        raise InputError("target measurement profile differs")
    if target.get("pause_accounting") != PAUSES:
        raise InputError("pause accounting must explicitly exclude overlapping reserves")
    units = integer(target.get("units"), "target units")
    window = integer(target.get("window_ms"), "window_ms")
    reserve = integer(target.get("reserved_exclusive_ms"), "reserved_exclusive_ms", 0)
    if reserve > window:
        raise InputError("reserved time exceeds full window")
    lower = min(r[2] for r in calibration)
    upper = max(r[2] for r in calibration)
    min_u = min(r[1] for r in calibration)
    max_u = max(r[1] for r in calibration)
    outside = [r[0] for r in validation if not min_u <= r[1] <= max_u or not lower <= r[2] <= upper]
    result = {
        "schema": "speech-timing-budget-result/1",
        "data_origin": origin,
        "method": "observed_minmax_ms_per_unit",
        "target_content_id": cid,
        "target_revision": revision,
        "calibration_count": len(calibration),
        "validation_count": len(validation),
        "validation_outside_envelope": outside,
        "observed_unit_range": [min_u, max_u],
        "window_ms": window,
        "reserved_exclusive_ms": reserve,
        "estimated_total_ms": None,
        "raw_media_verified": False,
        "partition_independence_verified": False,
        "statistical_coverage": "NOT_ESTABLISHED",
        "production_release": "NOT_AUTHORIZED",
        "final_read_status": "NOT_VERIFIED",
    }
    if outside:
        result["status"] = "HOLD_VALIDATION_OUTSIDE_ENVELOPE"
        return result
    if not min_u <= units <= max_u:
        result["status"] = "HOLD_TARGET_OUTSIDE_SAMPLE_LENGTHS"
        return result
    # Round outward to 100 ms. The interval is an empirical scenario range,
    # not a confidence/prediction interval and not a guaranteed maximum.
    lo = int((lower * units + reserve) // 100) * 100
    hi = int(-(-(upper * units + reserve) // 100)) * 100
    result["estimated_total_ms"] = [lo, hi]
    if hi <= window:
        result["status"] = "ESTIMATE_WITHIN_WINDOW"
    elif lo > window:
        result["status"] = "ESTIMATE_OVER_WINDOW"
    else:
        result["status"] = "HOLD_RANGE_CROSSES_WINDOW"
    return result


def example():
    """Invented measurements for documentation and tests, never a rate preset."""
    p = {"locale": "ru-RU", "voice_profile": "DEMO_VOICE", "read_style": "DEMO_NEUTRAL",
         "unit_method": "manual_spoken_syllables/v1", "timing_basis": BASIS}

    def row(sid, u, ms):
        return {"sample_id": sid, "content_id": "text-" + sid, "revision": "demo-1",
                "profile": p.copy(), "units": u, "elapsed_ms": ms}

    return {"schema": SCHEMA, "data_origin": "SYNTHETIC", "profile": p.copy(),
            "calibration": [row("c1", 40, 8000), row("c2", 50, 11000), row("c3", 60, 14400)],
            "validation": [row("v1", 45, 9900)],
            "target": {"content_id": "target", "revision": "demo-1", "profile": p.copy(),
                       "units": 50, "window_ms": 13000, "reserved_exclusive_ms": 1000,
                       "pause_accounting": PAUSES}}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--example", action="store_true", help="print synthetic input JSON")
    group.add_argument("--input", type=Path, help="read local JSON")
    args = parser.parse_args()
    try:
        if args.example:
            print(json.dumps(example(), indent=2, ensure_ascii=False))
            return 0
        data = json.loads(args.input.read_text(encoding="utf-8"))
        print(json.dumps(estimate(data), indent=2, ensure_ascii=False))
        return 0
    except (OSError, ValueError, UnicodeError) as exc:
        print(json.dumps({"status": "HOLD_INVALID_INPUT", "error": str(exc),
                          "production_release": "NOT_AUTHORIZED"}, ensure_ascii=False))
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
