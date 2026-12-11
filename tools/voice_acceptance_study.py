#!/usr/bin/env python3
"""Descriptive, integer-only accounting for a declared paired-item study.

No audio processing, identity/ground-truth authentication, hypothesis test,
causal inference, or production approval. Raw research records stay local.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
from collections import Counter
from pathlib import Path

SCHEMA = "studio/voice-acceptance-study/1"
ARMS = ("BASELINE", "TRACE")
REFERENCE = ("CRITICAL", "CLEAN", "OTHER", "UNRESOLVED")
DECISIONS = ("PASS", "BLOCK", "HOLD", "MISSING")
PRIMARY = ("CRITICAL", "CLEAN")
MAX_BYTES = 32 * 1024 * 1024


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def fields(obj, names, label):
    require(type(obj) is dict and set(obj) == set(names.split()), label + "_FIELDS")


def token(value):
    return type(value) is str and bool(re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,95}", value))


def digest(value, sizes):
    return type(value) is str and len(value) in sizes and bool(re.fullmatch(r"[a-f0-9]+", value))


def ids(values):
    return type(values) is list and all(token(x) for x in values) and len(values) == len(set(values))


def validate(data):
    fields(data, "schema classification study_id block_id protocol_commit benchmark_sha256 registration_sha256 cases reviews", "STUDY")
    require(data["schema"] == SCHEMA, "SCHEMA")
    require(data["classification"] in ("SYNTHETIC_ILLUSTRATION", "PRIVATE_OBSERVATIONS_DECLARED"), "CLASSIFICATION")
    require(token(data["study_id"]) and token(data["block_id"]), "STUDY_ID")
    require(digest(data["protocol_commit"], (40, 64)), "PROTOCOL_COMMIT")
    require(digest(data["benchmark_sha256"], (64,)) and digest(data["registration_sha256"], (64,)), "PIN_FORMAT")
    cases = data["cases"]
    reviews = data["reviews"]
    require(type(cases) is list and 0 < len(cases) <= 50000, "CASE_COUNT")
    require(type(reviews) is list and len(reviews) == 2 * len(cases), "ASSIGNMENT_COUNT")
    by_case = {}
    for case in cases:
        fields(case, "case_id source_group_id locale reference_state reference_record_id critical_defect_ids", "CASE")
        ident = case["case_id"]
        require(token(ident) and ident not in by_case and token(case["source_group_id"]) and token(case["locale"]) and token(case["reference_record_id"]), "CASE_ID")
        state = case["reference_state"]
        require(state in REFERENCE and ids(case["critical_defect_ids"]), "REFERENCE")
        require(bool(case["critical_defect_ids"]) == (state == "CRITICAL"), "REFERENCE_CRITICAL_CONFLICT")
        by_case[ident] = case
    assigned = {}
    reviewer_arm = {}
    raw_ids = set()
    for review in reviews:
        fields(review, "case_id arm reviewer_id decision elapsed_ms matched_critical_ids raw_record_id adjudication_id missing_reason", "REVIEW")
        ident, arm, reviewer = review["case_id"], review["arm"], review["reviewer_id"]
        require(token(ident) and ident in by_case and arm in ARMS and token(reviewer), "ASSIGNMENT")
        key = (ident, arm)
        require(key not in assigned, "DUPLICATE_ASSIGNMENT")
        require(reviewer_arm.setdefault(reviewer, arm) == arm, "REVIEWER_CROSSES_ARMS")
        require(review["decision"] in DECISIONS and ids(review["matched_critical_ids"]), "DECISION")
        require(set(review["matched_critical_ids"]).issubset(by_case[ident]["critical_defect_ids"]), "UNKNOWN_DEFECT_MATCH")
        if review["decision"] == "MISSING":
            require(review["elapsed_ms"] is None and not review["matched_critical_ids"]
                    and review["raw_record_id"] is None and review["adjudication_id"] is None
                    and review["missing_reason"] in ("NOT_COMPLETED", "WITHDRAWN", "ACCESS_FAILED", "RECORD_LOST"), "MISSING_IS_NOT_A_DECISION")
        else:
            require(type(review["elapsed_ms"]) is int and review["elapsed_ms"] >= 0
                    and review["missing_reason"] is None, "ELAPSED_TIME")
            raw_id = review["raw_record_id"]
            require(token(raw_id) and raw_id not in raw_ids and token(review["adjudication_id"]), "RAW_RECORD")
            raw_ids.add(raw_id)
        assigned[key] = review
    require(set(assigned) == {(ident, arm) for ident in by_case for arm in ARMS}, "ASSIGNMENT_COVERAGE")
    return by_case, assigned


def summarize(case_ids, arm, cases, assigned):
    result = dict(assigned_cases=len(case_ids), observed_cases=0, missing_cases=0,
                  critical_cases=0, critical_false_pass=0, critical_block=0, critical_hold=0,
                  critical_defects=0, critical_defects_matched=0, critical_defects_unmatched=0,
                  clean_cases=0, clean_pass=0, clean_false_block=0, clean_hold=0,
                  clean_nonpass=0, elapsed_ms_sum=0)
    reviewers, groups = set(), set()
    missing_by_reference = Counter()
    for ident in case_ids:
        case, review = cases[ident], assigned[(ident, arm)]
        state, decision = case["reference_state"], review["decision"]
        if decision == "MISSING":
            result["missing_cases"] += 1
            missing_by_reference[state] += 1
            continue
        reviewers.add(review["reviewer_id"])
        groups.add(case["source_group_id"])
        result["observed_cases"] += 1
        result["elapsed_ms_sum"] += review["elapsed_ms"]
        if state == "CRITICAL":
            result["critical_cases"] += 1
            result[{"PASS": "critical_false_pass", "BLOCK": "critical_block", "HOLD": "critical_hold"}[decision]] += 1
            total, matched = len(case["critical_defect_ids"]), len(review["matched_critical_ids"])
            result["critical_defects"] += total
            result["critical_defects_matched"] += matched
            result["critical_defects_unmatched"] += total - matched
        elif state == "CLEAN":
            result["clean_cases"] += 1
            result[{"PASS": "clean_pass", "BLOCK": "clean_false_block", "HOLD": "clean_hold"}[decision]] += 1
            result["clean_nonpass"] += decision != "PASS"
    result["observed_reviewer_ids_count"] = len(reviewers)
    result["observed_source_groups_count"] = len(groups)
    result["missing_by_reference"] = {state: missing_by_reference[state] for state in PRIMARY}
    return result


def score(data):
    cases, assigned = validate(data)
    primary = [i for i, c in cases.items() if c["reference_state"] in PRIMARY]
    paired = [i for i in primary if all(assigned[(i, a)]["decision"] != "MISSING" for a in ARMS)]
    refs = Counter(c["reference_state"] for c in cases.values())
    pairs = Counter(cases[i]["reference_state"] for i in paired)
    status = ("NO_PAIRED_PRIMARY" if not paired else
              "INCOMPLETE_PRIMARY" if len(paired) != len(primary) else
              "PRIMARY_DECLARED_COMPLETE")
    return {
        "schema": "studio/voice-acceptance-study-counts/1",
        "classification": data["classification"],
        "status": status,
        "reference_counts": {s: refs[s] for s in REFERENCE},
        "paired_reference_counts": {s: pairs[s] for s in PRIMARY},
        "all_primary_by_arm": {a: summarize(primary, a, cases, assigned) for a in ARMS},
        "paired_primary_by_arm": {a: summarize(paired, a, cases, assigned) for a in ARMS},
        "excluded_nonprimary_decisions_by_arm": {
            a: {s: {d: sum(c["reference_state"] == s and assigned[(i, a)]["decision"] == d
                            for i, c in cases.items()) for d in DECISIONS}
                for s in ("OTHER", "UNRESOLVED")} for a in ARMS},
        "ground_truth_verified": False, "reviewer_independence_verified": False,
        "preregistration_verified": False, "input_audio_verified": False,
        "statistical_inference": "NOT_PERFORMED",
        "efficacy": "NOT_ESTABLISHED_BY_COUNTS",
        "production_release": "NOT_AUTHORIZED",
    }


def demo_data():
    """Invented score rows only, not a listening experiment."""
    cases = [
        {"case_id": ident, "source_group_id": group, "locale": loc,
         "reference_state": state, "reference_record_id": "REF-" + ident,
         "critical_defect_ids": defects}
        for ident, group, loc, state, defects in (
            ("SYN-E01", "G1", "de-DE", "CRITICAL", ["NUMBER", "UNIT"]),
            ("SYN-E02", "G2", "en-US", "CRITICAL", ["DATE"]),
            ("SYN-C01", "G1", "de-DE", "CLEAN", []),
            ("SYN-C02", "G3", "fr-FR", "CLEAN", []),
            ("SYN-U01", "G4", "ru-RU", "UNRESOLVED", []),
        )
    ]
    baseline = [("PASS", 1000, []), ("BLOCK", 2000, ["DATE"]),
                ("PASS", 1000, []), ("PASS", 1000, []), ("HOLD", 500, [])]
    trace = [("BLOCK", 2500, ["NUMBER"]), ("HOLD", 2000, []),
             ("HOLD", 2000, []), ("BLOCK", 2000, []), ("HOLD", 800, [])]
    reviews = []
    for arm, decisions in zip(ARMS, (baseline, trace)):
        for case, (decision, elapsed, matched) in zip(cases, decisions):
            ident = case["case_id"]
            reviews.append({"case_id": ident, "arm": arm, "reviewer_id": "R-" + arm,
                            "decision": decision, "elapsed_ms": elapsed,
                            "matched_critical_ids": matched, "raw_record_id": "RAW-" + arm + "-" + ident,
                            "adjudication_id": "MATCH-" + arm + "-" + ident,
                            "missing_reason": None})
    return {"schema": SCHEMA, "classification": "SYNTHETIC_ILLUSTRATION",
            "study_id": "SYN-ACCOUNTING", "block_id": "B1",
            "protocol_commit": "0"*40, "benchmark_sha256": "0"*64,
            "registration_sha256": "0"*64, "cases": cases, "reviews": reviews}


def unique_keys(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, "DUPLICATE_JSON_KEY")
        result[key] = value
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", nargs="?", type=Path)
    parser.add_argument("--demo", action="store_true")
    parser.add_argument("--private-local", action="store_true")
    args = parser.parse_args()
    if args.demo == (args.input is not None):
        parser.error("choose --demo or an input JSON")
    try:
        if args.demo:
            data = demo_data()
            raw = json.dumps(data, sort_keys=True, ensure_ascii=False).encode("utf-8")
        else:
            with args.input.open("rb") as file:
                raw = file.read(MAX_BYTES + 1)
            require(len(raw) <= MAX_BYTES, "INPUT_SIZE")
            data = json.loads(raw.decode("utf-8"), object_pairs_hook=unique_keys)
        result = score(data)
        require(data["classification"] != "PRIVATE_OBSERVATIONS_DECLARED" or args.private_local,
                "PRIVATE_LOCAL_REQUIRES_FLAG")
        result["input_sha256"] = hashlib.sha256(raw).hexdigest()
        print(json.dumps(result, indent=2, allow_nan=False))
        return 0
    except (OSError, ValueError, TypeError, KeyError) as exc:
        # Do not echo arbitrary malformed private JSON values or paths.
        print(json.dumps({"status": "HOLD_INVALID_INPUT", "production_release": "NOT_AUTHORIZED"}))
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
