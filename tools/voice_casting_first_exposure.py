#!/usr/bin/env python3
"""Descriptive first-exposure voice comparison, not a population inference.

Run locally on anonymous coded rows or synthetic data; never upload listener data.
No audio playback, randomization service, clinical or production approval.
"""
import argparse
import json
import re
from fractions import Fraction
from pathlib import Path

SCHEMA = "voice-casting-first-exposure/1"
ARMS = ("A", "B")
FIELDS = ("study_id", "material_revision", "locale", "channel",
          "audience_group", "criterion_revision", "question_id")
CODE = re.compile(r"[A-Za-z0-9_-]{1,64}")


class InputError(ValueError):
    pass


def obj(x, label):
    if not isinstance(x, dict):
        raise InputError(f"{label}: expected object")
    return x


def code(x, label):
    if not isinstance(x, str) or not CODE.fullmatch(x):
        raise InputError(f"{label}: expected coded identifier")
    return x


def rows(x, label):
    if not isinstance(x, list):
        raise InputError(f"{label}: expected array")
    return x


def ratio(x, n):
    return str(Fraction(x, n)) if n else None


def summarize(data):
    data = obj(data, "input")
    if data.get("schema") != SCHEMA:
        raise InputError("unsupported schema")
    origin = data.get("data_origin")
    if origin not in ("SYNTHETIC", "USER_REPORTED"):
        raise InputError("data_origin: SYNTHETIC or USER_REPORTED")
    profile = obj(data.get("profile"), "profile")
    if set(profile) != set(FIELDS):
        raise InputError("profile: exact fields required")
    for field in FIELDS:
        code(profile[field], field)
    if data.get("design") != "DECLARED_RANDOMIZED_ONE_EXPOSURE_PER_LISTENER":
        raise InputError("design: declared randomized one-exposure comparison only")
    assigned = {}
    counts = {a: {"assigned": 0, "correct": 0, "incorrect": 0} for a in ARMS}
    for raw in rows(data.get("assignments"), "assignments"):
        r = obj(raw, "assignment")
        if set(r) != {"listener_code", "arm"}:
            raise InputError("assignment: exact fields required")
        p = code(r["listener_code"], "listener_code")
        arm = r["arm"]
        if arm not in ARMS or p in assigned:
            raise InputError("invalid arm or duplicate listener assignment")
        assigned[p] = arm
        counts[arm]["assigned"] += 1
    if any(not c["assigned"] for c in counts.values()):
        raise InputError("both arms must contain assignments")
    seen = set()
    for raw in rows(data.get("responses"), "responses"):
        r = obj(raw, "response")
        if set(r) != {"listener_code", "arm", "exposure_count", "correct"}:
            raise InputError("response: exact fields required")
        p = code(r["listener_code"], "listener_code")
        arm = r["arm"]
        if p not in assigned or assigned[p] != arm or p in seen:
            raise InputError("unknown, mismatched or duplicate listener response")
        if type(r["exposure_count"]) is not int or r["exposure_count"] != 1:
            raise InputError("response must be from declared first exposure")
        if type(r["correct"]) is not bool:
            raise InputError("correct must be boolean; absent response is missing")
        seen.add(p)
        counts[arm]["correct" if r["correct"] else "incorrect"] += 1

    bounds = {}
    for arm, c in counts.items():
        n, yes, no = c["assigned"], c["correct"], c["incorrect"]
        answered = yes + no
        missing = n - answered
        lo, hi = Fraction(yes, n), Fraction(yes + missing, n)
        bounds[arm] = (lo, hi)
        c.update(answered=answered, missing=missing,
                 complete_case_rate=ratio(yes, answered),
                 all_assigned_possible_rate=[str(lo), str(hi)])
    a, b = bounds["A"], bounds["B"]
    lo, hi = a[0] - b[1], a[1] - b[0]
    if lo > 0:
        status = "DESCRIPTIVE_A_ABOVE_B"
    elif hi < 0:
        status = "DESCRIPTIVE_B_ABOVE_A"
    elif lo == hi == 0:
        status = "DESCRIPTIVE_TIE"
    else:
        status = "HOLD_DIRECTION_NOT_FIXED"
    return {
        "schema": "voice-casting-first-exposure-result/1",
        "study_id": profile["study_id"],
        "data_origin": origin,
        "arms": counts,
        "difference_A_minus_B_possible": [str(lo), str(hi)],
        "status": status,
        "randomization_verified": False,
        "actual_first_exposure_verified": False,
        "scoring_and_consent_verified": False,
        "raw_media_verified": False,
        "population_inference": "NOT_ESTABLISHED",
        "commercial_effect": "NOT_MEASURED",
        "casting_decision": "NOT_AUTHORIZED",
        "production_release": "NOT_AUTHORIZED",
    }


def example():
    """Invented comparison: complete-case direction can reverse."""
    return {
        "schema": SCHEMA, "data_origin": "SYNTHETIC",
        "design": "DECLARED_RANDOMIZED_ONE_EXPOSURE_PER_LISTENER",
        "profile": dict(study_id="DEMO", material_revision="text-v1", locale="ru-RU",
                        channel="DEMO_PHONE", audience_group="DEMO", criterion_revision="v1",
                        question_id="NEXT_ACTION"),
        "assignments": [{"listener_code": a + str(i), "arm": a}
                        for a in ARMS for i in range(10)],
        "responses": [{"listener_code": a + str(i), "arm": a,
                       "exposure_count": 1, "correct": i < (5 if a == "A" else 8)}
                      for a in ARMS for i in range(5 if a == "A" else 10)],
    }


def unique_keys(pairs):
    out = {}
    for key, value in pairs:
        if key in out:
            raise InputError("duplicate JSON object key")
        out[key] = value
    return out


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--example", action="store_true")
    group.add_argument("--input", type=Path)
    args = parser.parse_args()
    try:
        if args.example:
            print(json.dumps(example(), indent=2))
        else:
            data = json.loads(args.input.read_text(encoding="utf-8"), object_pairs_hook=unique_keys)
            print(json.dumps(summarize(data), indent=2))
        return 0
    except (OSError, ValueError, UnicodeError, TypeError):
        print(json.dumps({"status": "HOLD_INVALID_INPUT", "production_release": "NOT_AUTHORIZED"}))
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
