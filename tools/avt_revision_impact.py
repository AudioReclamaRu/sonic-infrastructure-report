#!/usr/bin/env python3
"""Compare two existing AVT cue sheets; plan review, never approve production.

Local metadata only. No media, rights, translation or performer verification.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

try:
    from .avt_cue_sheet_lint import validate
except ImportError:
    from avt_cue_sheet_lint import validate


class InputError(ValueError):
    pass


TOP_FIELDS = {"schema", "project_id", "video_revision", "locale",
              "script_revision", "video_duration_ms", "cues"}
CUE_FIELDS = {"cue_id", "source_text", "target_text", "speaker_id",
              "start_ms", "end_ms", "approval_status", "approved_script_revision"}
CONTENT_FIELDS = {"source_text", "target_text", "speaker_id"}


def checked(data, label):
    try:
        errors = validate(data)
    except (TypeError, AttributeError, KeyError) as exc:
        raise InputError(f"{label}: malformed cue sheet") from exc
    if errors:
        raise InputError(f"{label}: {len(errors)} structural error(s); run existing cue-sheet linter locally")
    return data


def extra(data, fields):
    return {k: v for k, v in data.items() if k not in fields}


def compare(old, new):
    old, new = checked(old, "old"), checked(new, "new")
    for field in ("project_id", "locale"):
        if old[field] != new[field]:
            raise InputError(f"{field} differs; compare the same project and locale")
    picture_changed = old["video_revision"] != new["video_revision"]
    duration_changed = old["video_duration_ms"] != new["video_duration_ms"]
    script_changed = old["script_revision"] != new["script_revision"]
    top_extra_changed = extra(old, TOP_FIELDS) != extra(new, TOP_FIELDS)
    previous = {c["cue_id"]: c for c in old["cues"]}
    current = {c["cue_id"]: c for c in new["cues"]}
    conflicts = []
    if duration_changed and not picture_changed:
        conflicts.append("DURATION_CHANGED_WITH_SAME_PICTURE_REVISION")
    if set(previous) != set(current) and not script_changed:
        conflicts.append("CUE_SET_CHANGED_WITH_SAME_SCRIPT_REVISION")

    result_rows = []
    for cid in sorted(set(previous) | set(current)):
        a, b = previous.get(cid), current.get(cid)
        reasons, checks = set(), set()
        direct = []
        if a is None:
            reasons.add("ADDED")
            checks.update(("LANGUAGE", "CASTING_RECORDING", "TIMING", "MIX_EXPORT"))
        elif b is None:
            reasons.add("REMOVED")
            checks.update(("REMOVAL_REVIEW", "MIX_EXPORT"))
        else:
            direct = sorted(k for k in CUE_FIELDS - {"cue_id"} if a.get(k) != b.get(k))
            if CONTENT_FIELDS.intersection(direct) and not script_changed:
                conflicts.append(f"{cid}:CONTENT_CHANGED_WITH_SAME_SCRIPT_REVISION")
            if "source_text" in direct:
                reasons.add("SOURCE_CHANGED")
                checks.update(("LANGUAGE", "SPOKEN_TEXT", "ASSESS_RERECORD", "MIX_EXPORT"))
            if "target_text" in direct:
                reasons.add("TARGET_CHANGED")
                checks.update(("LANGUAGE", "SPOKEN_TEXT", "ASSESS_RERECORD", "MIX_EXPORT"))
            if "speaker_id" in direct:
                reasons.add("SPEAKER_CHANGED")
                checks.update(("CASTING_RECORDING", "LANGUAGE", "MIX_EXPORT"))
            if {"start_ms", "end_ms"}.intersection(direct):
                reasons.add("TIMING_CHANGED")
                checks.update(("TIMING", "ASSESS_RERECORD", "MIX_EXPORT"))
            if {"approval_status", "approved_script_revision"}.intersection(direct):
                reasons.add("APPROVAL_METADATA_CHANGED")
                checks.add("APPROVAL_EVIDENCE")
            if extra(a, CUE_FIELDS) != extra(b, CUE_FIELDS):
                reasons.add("UNMODELED_CUE_METADATA_CHANGED")
                checks.update(("CONTEXT_REVIEW", "MIX_EXPORT"))

        if b is not None:
            # Even identical text can require a new performance after a new cut.
            if picture_changed or duration_changed:
                reasons.add("PICTURE_CONTEXT_CHANGED")
                checks.update(("TIMING", "VISUAL_CONTEXT", "ASSESS_RERECORD", "MIX_EXPORT"))
            if script_changed:
                reasons.add("SCRIPT_REVISION_CHANGED")
                checks.add("APPROVAL_EVIDENCE")
            if top_extra_changed:
                reasons.add("UNMODELED_PROJECT_METADATA_CHANGED")
                checks.update(("CONTEXT_REVIEW", "MIX_EXPORT"))
            if b["approval_status"] != "APPROVED":
                reasons.add("DECLARED_TEXT_NOT_APPROVED")
                checks.add("APPROVAL_EVIDENCE")
        result_rows.append({"cue_id": cid, "direct_fields_changed": direct,
                            "reasons": sorted(reasons), "required_reviews": sorted(checks),
                            "recording_reuse_verified": False})

    return {
        "schema": "studio-avt/revision-impact/1",
        "project_id": new["project_id"],
        "locale": new["locale"],
        "old_picture_revision": old["video_revision"],
        "new_picture_revision": new["video_revision"],
        "old_script_revision": old["script_revision"],
        "new_script_revision": new["script_revision"],
        "status": ("HOLD_REVISION_CONFLICT" if conflicts else
                   "REVIEW_REQUIRED" if any(r["required_reviews"] for r in result_rows)
                   else "NO_MODELED_CHANGES"),
        "conflicts": sorted(conflicts),
        "old_cue_count": len(previous), "new_cue_count": len(current),
        "union_cue_count": len(result_rows),
        "cues_requiring_review": sum(bool(r["required_reviews"]) for r in result_rows),
        "rows": result_rows,
        "media_verified": False,
        "translation_verified": False,
        "approval_evidence_verified": False,
        "rights_verified": False,
        "production_release": "NOT_AUTHORIZED",
    }


def unique_keys(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise InputError("duplicate JSON object key")
        result[key] = value
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("old", type=Path)
    parser.add_argument("new", type=Path)
    args = parser.parse_args()
    try:
        old, new = (json.loads(p.read_text(encoding="utf-8"), object_pairs_hook=unique_keys)
                    for p in (args.old, args.new))
        result = compare(old, new)
    except (InputError, OSError, UnicodeError, json.JSONDecodeError):
        print(json.dumps({"status": "HOLD_INVALID_INPUT",
                          "production_release": "NOT_AUTHORIZED"}))
        return 2
    print(json.dumps(result, indent=2, ensure_ascii=False))
    return 2 if result["status"] == "HOLD_REVISION_CONFLICT" else 0


if __name__ == "__main__":
    raise SystemExit(main())
