#!/usr/bin/env python3
"""Minimal AV translation cue-sheet structural validator (no audio playback).

Purposefully NOT a WebVTT, TTML, SMPTE or ISO conformance checker. Time values
are integer milliseconds; overlapping cues may be legitimate. This tool is for
versioned translation-to-recording handoff, not automatic production approval.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ALLOWED_STATUS = {"DRAFT", "APPROVED", "NEEDS_REVIEW"}
ALLOWED_VERSION = re.compile(r"^[A-Za-z0-9._-]{1,48}$")
ID_PATTERN = re.compile(r"^[A-Za-z][A-Za-z0-9_-]{1,63}$")


def validate(data: dict) -> list[str]:
    errors: list[str] = []
    if not isinstance(data, dict):
        return ["Cue sheet must be a JSON object"]
    if data.get("schema") != "studio-avt/cue-sheet/1":
        errors.append("invalid schema")
    for field in ("project_id", "video_revision", "locale", "script_revision"):
        value = data.get(field)
        if not isinstance(value, str) or not ALLOWED_VERSION.fullmatch(value):
            errors.append(f"{field}: missing or unsafe version/identity")
    video_ms = data.get("video_duration_ms")
    if type(video_ms) is not int or video_ms <= 0:
        errors.append("video_duration_ms: positive integer required")
        video_ms = 0
    cues = data.get("cues")
    if not isinstance(cues, list) or not cues:
        return errors + ["cues: nonempty array required"]
    seen: set[str] = set()
    last_start = -1
    for i, cue in enumerate(cues, 1):
        pfx = f"cue[{i}]"
        if not isinstance(cue, dict):
            errors.append(f"{pfx}: object required")
            continue
        cid = cue.get("cue_id")
        if not isinstance(cid, str) or not ID_PATTERN.fullmatch(cid):
            errors.append(f"{pfx}: invalid cue_id")
        elif cid in seen:
            errors.append(f"{pfx}: duplicate cue_id")
        else:
            seen.add(cid)
        start, end = cue.get("start_ms"), cue.get("end_ms")
        if type(start) is not int or type(end) is not int or start < 0 or end <= start:
            errors.append(f"{pfx}: invalid time interval")
        else:
            if start < last_start:
                errors.append(f"{pfx}: starts must be nondecreasing")
            last_start = start
            if end > video_ms:
                errors.append(f"{pfx}: cue ends after video")
        for field in ("speaker_id", "source_text", "target_text"):
            value = cue.get(field)
            if not isinstance(value, str) or not value.strip():
                errors.append(f"{pfx}: missing {field}")
        state = cue.get("approval_status")
        if state not in ALLOWED_STATUS:
            errors.append(f"{pfx}: invalid approval_status")
        if state == "APPROVED" and cue.get("approved_script_revision") != data.get("script_revision"):
            errors.append(f"{pfx}: approved text revision does not match script")
        if state != "APPROVED" and cue.get("approved_script_revision") is not None:
            errors.append(f"{pfx}: unapproved cue falsely references approval")
    return errors


def main(args: list[str] | None = None) -> int:
    args = sys.argv[1:] if args is None else args
    if len(args) != 1:
        print("Usage: python tools/avt_cue_sheet_lint.py path/to/cue_sheet.json",file=sys.stderr)
        return 2
    try:
        data=json.loads(Path(args[0]).read_text(encoding="utf-8"))
    except (OSError,ValueError) as exc:
        print("FAIL: unable to read JSON cue sheet:",exc,file=sys.stderr)
        return 1
    errors=validate(data)
    for error in errors: print("FAIL:",error)
    if errors: return 1
    print(f"Cue sheet PASS: {len(data['cues'])} structural cues, versioned script and video.")
    print("NO playback, timing quality, translation accuracy or performer rights verified.")
    return 0


if __name__=="__main__":
    raise SystemExit(main())
