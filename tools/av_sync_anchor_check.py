#!/usr/bin/env python3
"""Exact arithmetic for explicitly paired AV event anchors; never a media release gate."""
from __future__ import annotations

import json
import sys
from fractions import Fraction
from pathlib import Path


def integer(value, name, minimum=None):
    if type(value) is not int or (minimum is not None and value < minimum):
        raise ValueError(f"{name}: invalid integer")
    return value


def label(value, name):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{name}: nonempty string required")
    return value


def timebase(value, name):
    if not isinstance(value, list) or len(value) != 2:
        raise ValueError(f"{name}: two positive integers required")
    return Fraction(integer(value[0], name, 1), integer(value[1], name, 1))


def pair(value):
    return [value.numerator, value.denominator]


def evaluate(data):
    """Intervals are inclusive. Positive residual means audio later than intended."""
    if not isinstance(data, dict) or data.get("schema") != "studio-avt/sync-anchors/1":
        raise ValueError("invalid schema")
    for field in ("picture_revision", "audio_revision", "origin_reference"):
        label(data.get(field), field)
    if data.get("source_kind") not in ("SYNTHETIC", "OBSERVED_ANCHORS"):
        raise ValueError("invalid source_kind")
    origin = data.get("common_origin_confirmed")
    if type(origin) is not bool:
        raise ValueError("common_origin_confirmed: boolean required")
    pb = timebase(data.get("picture_time_base"), "picture_time_base")
    ab = timebase(data.get("audio_time_base"), "audio_time_base")
    required = data.get("required_anchor_ids")
    if not isinstance(required, list) or len(required) < 3:
        raise ValueError("at least three required anchor IDs")
    for aid in required:
        label(aid, "anchor ID")
    if len(set(required)) != len(required):
        raise ValueError("duplicate required anchor ID")
    anchors = data.get("anchors")
    if not isinstance(anchors, list):
        raise ValueError("anchors: array required")
    seen = {}
    for a in anchors:
        if not isinstance(a, dict):
            raise ValueError("anchor: object required")
        aid = label(a.get("id"), "anchor ID")
        if aid not in required or aid in seen:
            raise ValueError("unexpected or duplicate anchor ID")
        pt = integer(a.get("picture_tick"), "picture_tick")
        at = integer(a.get("audio_tick"), "audio_tick")
        target = integer(a.get("expected_offset_us"), "expected_offset_us")
        early = integer(a.get("early_tolerance_us"), "early_tolerance_us", 0)
        late = integer(a.get("late_tolerance_us"), "late_tolerance_us", 0)
        u = integer(a.get("uncertainty_us"), "uncertainty_us", 0)
        residual = (at * ab - pt * pb) * 1000000 - target
        lo, hi = residual - u, residual + u
        if not origin:
            status = "HOLD_ORIGIN"
        elif hi < -early or lo > late:
            status = "OUTSIDE"
        elif lo >= -early and hi <= late:
            status = "WITHIN"
        else:
            status = "HOLD_UNCERTAINTY"
        seen[aid] = (pt, residual, u, {
            "id": aid, "status": status,
            "residual_us": pair(residual),
            "possible_residual_us": [pair(lo), pair(hi)],
            "allowed_us": [-early, late],
        })
    rows = []
    first = None
    last_pt = None
    for aid in required:
        if aid not in seen:
            rows.append({"id": aid, "status": "HOLD_MISSING"})
            continue
        pt, residual, u, row = seen[aid]
        if last_pt is not None and pt <= last_pt:
            raise ValueError("observed picture anchors must increase in required order")
        last_pt = pt
        if origin and aid == required[0]:
            first = (residual, u)
        if first is not None:
            change = residual - first[0]
            bound = 0 if aid == required[0] else u + first[1]
            row["change_from_first_us"] = pair(change)
            row["possible_change_from_first_us"] = [pair(change - bound), pair(change + bound)]
        if not origin:
            # Offsets from unrelated origins are not observations.
            row.pop("residual_us")
            row.pop("possible_residual_us")
        rows.append(row)
    states = {row["status"] for row in rows}
    verdict = ("OUTSIDE_LIMITS" if "OUTSIDE" in states else
               "ANCHORS_WITHIN_LIMITS" if states == {"WITHIN"} else "HOLD")
    return {
        "schema": "studio-avt/sync-anchor-result/1",
        "source_kind": data["source_kind"],
        "picture_revision": data["picture_revision"],
        "audio_revision": data["audio_revision"],
        "origin_reference": data["origin_reference"],
        "verdict": verdict,
        "rows": rows,
        "media_playback_verified": False,
        "release_authorized": False,
        "causal_diagnosis": "NOT_ESTABLISHED",
    }


def main(args=None):
    args = sys.argv[1:] if args is None else args
    if len(args) != 1:
        print("Usage: python tools/av_sync_anchor_check.py anchor_manifest.json", file=sys.stderr)
        return 2
    try:
        result = evaluate(json.loads(Path(args[0]).read_text(encoding="utf-8")))
    except (OSError, ValueError) as exc:
        print("INVALID:", exc, file=sys.stderr)
        return 2
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["verdict"] == "ANCHORS_WITHIN_LIMITS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
