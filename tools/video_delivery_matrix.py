#!/usr/bin/env python3
"""Compare declared video output requirements, versions and review references.

No media probing, file identity, license, reviewer authentication or release.
SHA-256 binds JSON declarations only, never actual video bytes.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
from pathlib import Path

TOKEN = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,63}\Z")
VERSIONS = {"picture", "script", "audio", "graphics", "captions", "rights"}
SHARED = {"id", "locale", "profile_revision", "width", "height",
          "caption_mode", "revisions"}
ROOT_KEYS = {"schema", "classification", "scope", "requirements", "deliveries"}
REQ_KEYS = SHARED | {"duration_min_ms", "duration_max_ms"}
OUT_KEYS = SHARED | {"duration_ms", "artifact_id", "caption_asset_id", "review"}
MODES = {"NONE", "BURNED", "SEPARATE"}


def token(value):
    return isinstance(value, str) and TOKEN.fullmatch(value) is not None


def positive(value):
    return type(value) is int and value > 0


def declaration_sha256(delivery):
    declaration = {k: v for k, v in delivery.items() if k != "review"}
    encoded = json.dumps(declaration, ensure_ascii=False, sort_keys=True,
                         separators=(",", ":"), allow_nan=False).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def common(row, keys, label, issues):
    if not isinstance(row, dict) or set(row) != keys:
        issues.append(label + ": field set")
        return False
    if not all(token(row[k]) for k in ("id", "locale", "profile_revision")):
        issues.append(label + ": invalid identity")
        return False
    if not positive(row["width"]) or not positive(row["height"]):
        issues.append(label + ": invalid dimensions")
        return False
    if row["caption_mode"] not in MODES:
        issues.append(label + ": caption mode")
        return False
    rev = row["revisions"]
    if not isinstance(rev, dict) or set(rev) != VERSIONS or not all(token(v) for v in rev.values()):
        issues.append(label + ": revision set")
        return False
    if any(rev[k] == "NONE" for k in ("picture", "rights")):
        issues.append(label + ": picture and rights record required")
        return False
    if (rev["captions"] == "NONE") != (row["caption_mode"] == "NONE"):
        issues.append(label + ": caption revision inconsistent")
        return False
    return True


def validate(data):
    issues = []
    if (not isinstance(data, dict) or set(data) != ROOT_KEYS
            or data.get("schema") != "studio-video/delivery-matrix/1"
            or data.get("classification") not in {"SYNTHETIC", "AUTHORIZED_LOCAL"}
            or data.get("scope") != "DECLARATIONS_ONLY"):
        return ["invalid matrix or release scope"]
    required, delivered = data["requirements"], data["deliveries"]
    if not isinstance(required, list) or not required or not isinstance(delivered, list):
        return ["requirements must be nonempty and deliveries must be an array"]
    req, outputs, videos, sidecars = {}, {}, set(), {}
    for i, row in enumerate(required):
        label = f"requirement[{i}]"
        if not common(row, REQ_KEYS, label, issues):
            continue
        if row["id"] in req:
            issues.append(label + ": duplicate requirement")
            continue
        if (not positive(row["duration_min_ms"]) or not positive(row["duration_max_ms"])
                or row["duration_min_ms"] > row["duration_max_ms"]):
            issues.append(label + ": invalid duration window")
            continue
        req[row["id"]] = row
    for i, row in enumerate(delivered):
        label = f"delivery[{i}]"
        if not common(row, OUT_KEYS, label, issues):
            continue
        ident = row["id"]
        if ident in outputs:
            issues.append(label + ": duplicate delivery")
            continue
        outputs[ident] = row
        artifact = row["artifact_id"]
        if not token(artifact) or artifact in videos:
            issues.append(label + ": invalid or duplicate video artifact")
            continue
        videos.add(artifact)
        if not positive(row["duration_ms"]):
            issues.append(label + ": invalid duration")
            continue
        wanted = req.get(ident)
        if wanted is not None:
            for field in sorted(SHARED - {"id"}):
                if row[field] != wanted[field]:
                    issues.append(label + ": differs from requirement: " + field)
            if not wanted["duration_min_ms"] <= row["duration_ms"] <= wanted["duration_max_ms"]:
                issues.append(label + ": outside duration window")
        cap = row["caption_asset_id"]
        if row["caption_mode"] == "SEPARATE":
            if not token(cap):
                issues.append(label + ": missing separate caption asset")
            else:
                context = (row["locale"], row["revisions"]["picture"],
                           row["revisions"]["captions"], row["duration_ms"])
                if cap in sidecars and sidecars[cap] != context:
                    issues.append(label + ": reused caption ID has incompatible context")
                sidecars[cap] = context
        elif cap is not None:
            issues.append(label + ": unexpected separate caption asset")
        review = row["review"]
        if review is not None:
            if (not isinstance(review, dict)
                    or set(review) != {"record_id", "declaration_sha256"}
                    or not token(review["record_id"])
                    or review["declaration_sha256"] != declaration_sha256(row)):
                issues.append(label + ": stale or invalid review reference")
    for ident in sorted(req.keys() - outputs.keys()):
        issues.append("missing delivery: " + ident)
    for ident in sorted(outputs.keys() - req.keys()):
        issues.append("unrequested delivery: " + ident)
    if videos.intersection(sidecars):
        issues.append("video and caption artifact identity collision")
    return issues


def report(data):
    errors = validate(data)
    valid = not errors
    rows = data["deliveries"] if valid else []
    return {
        "status": "PASS_DECLARED_MATRIX_ONLY" if valid else "FAIL_DECLARED_MATRIX",
        "errors": errors,
        "declared_deliveries": len(rows),
        "review_references": sum(row["review"] is not None for row in rows),
        "pending_review_references": sum(row["review"] is None for row in rows),
        "media_bytes_verified": False,
        "rights_verified": False,
        "reviewer_authenticated": False,
        "release_authorized": False,
    }


def unique_keys(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate JSON key: " + key)
        result[key] = value
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("matrix", type=Path)
    args = parser.parse_args()
    try:
        data = json.loads(args.matrix.read_text(encoding="utf-8"),
                          object_pairs_hook=unique_keys)
        result = report(data)
        print(json.dumps(result, indent=2, ensure_ascii=False))
        return 0 if not result["errors"] else 1
    except (OSError, ValueError, TypeError, KeyError) as exc:
        print("FAIL: " + str(exc))
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
