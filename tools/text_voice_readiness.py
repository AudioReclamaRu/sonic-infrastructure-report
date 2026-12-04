#!/usr/bin/env python3
"""Validate declared pre-recording review coverage and version links.

This does not translate, measure audio, inspect evidence, authorize recording,
or issue a professional certification. Client files must stay local.
"""
import argparse
import json
from pathlib import Path

STAGES = tuple(f"T{i}" for i in range(7))
STATUSES = {"REVIEWED_OK", "BLOCKED", "NOT_REVIEWED"}

def require(ok, message):
    if not ok:
        raise ValueError(message)

def nonblank(value):
    return isinstance(value, str) and bool(value.strip()) and value == value.strip()

def exact(value, fields, label):
    require(isinstance(value, dict) and set(value) == set(fields.split()), label + ": unexpected fields")

def evaluate(data):
    exact(data, "schema data_origin project_id source_revision source_locale targets", "passport")
    require(data["schema"] == "text-to-voice-readiness/1", "unsupported schema")
    require(data["data_origin"] in ("SYNTHETIC", "USER_REPORTED"), "invalid data_origin")
    for key in ("project_id", "source_revision", "source_locale"):
        require(nonblank(data[key]), "missing " + key)
    require(isinstance(data["targets"], list) and bool(data["targets"]), "no target locales")
    seen = set()
    results = []
    for target in data["targets"]:
        exact(target, "locale spoken_revision checks", "target")
        locale = target["locale"]
        require(nonblank(locale) and locale.casefold() not in seen, "missing or duplicate locale")
        seen.add(locale.casefold())
        require(nonblank(target["spoken_revision"]), "missing spoken revision")
        require(isinstance(target["checks"], list), "checks must be a list")
        rows = {}
        for check in target["checks"]:
            exact(check, "stage source_revision spoken_revision status reviewer_role evidence_refs next_action", "check")
            stage = check["stage"]
            require(stage in STAGES and stage not in rows, "unknown or duplicate stage")
            require(check["source_revision"] == data["source_revision"]
                    and check["spoken_revision"] == target["spoken_revision"], "stale review revision")
            require(check["status"] in STATUSES, "unknown review status")
            refs = check["evidence_refs"]
            require(isinstance(refs, list) and all(nonblank(x) for x in refs)
                    and len(refs) == len(set(refs)), "invalid evidence refs")
            require(check["reviewer_role"] is None or nonblank(check["reviewer_role"]), "invalid reviewer role")
            require(check["next_action"] is None or nonblank(check["next_action"]), "invalid next action")
            if check["status"] == "REVIEWED_OK":
                require(nonblank(check["reviewer_role"]) and bool(refs), "reviewed stage requires reviewer and evidence")
                require(check["next_action"] is None, "reviewed stage cannot have open action")
            else:
                require(nonblank(check["next_action"]), "open stage requires next action")
            rows[stage] = check
        require(set(rows) == set(STAGES), "missing pre-recording stage")
        open_stages = [{"stage": s, "status": rows[s]["status"], "next_action": rows[s]["next_action"]}
                       for s in STAGES if rows[s]["status"] != "REVIEWED_OK"]
        results.append({"locale": locale, "spoken_revision": target["spoken_revision"],
                        "open_stages": open_stages, "reviewed_stages": len(STAGES) - len(open_stages)})
    unresolved = any(row["open_stages"] for row in results)
    status = "HOLD_UNRESOLVED" if unresolved else (
        "DEMO_ONLY" if data["data_origin"] == "SYNTHETIC" else "DECLARED_REVIEW_COMPLETE")
    return {"schema": "text-to-voice-readiness-result/1", "data_origin": data["data_origin"],
            "project_id": data["project_id"], "source_revision": data["source_revision"],
            "status": status, "locales": results, "evidence_inspected": False,
            "linguistic_review_performed": False, "actual_timing_measured": False,
            "recording_release": "NOT_AUTHORIZED", "production_release": "NOT_AUTHORIZED"}

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, required=True)
    args = parser.parse_args()
    try:
        result = evaluate(json.loads(args.input.read_text(encoding="utf-8")))
    except (OSError, ValueError, UnicodeError, TypeError) as exc:
        print(json.dumps({"status": "HOLD_INVALID_INPUT", "error": str(exc),
                          "recording_release": "NOT_AUTHORIZED", "production_release": "NOT_AUTHORIZED"},
                         ensure_ascii=False))
        return 2
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
