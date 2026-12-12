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



JOINT_SCHEMA = "voice-casting-joint-intent/1"
JOINT_FIELDS = tuple(f for f in FIELDS if f != "question_id") + ("message_id",)


def marginal_joint_bounds(n, columns):
    """Sharp count bounds when only per-unit margins for the SAME cohort exist.

    A column contains counts of correct, incorrect and missing responses.
    Missing values can be either correct or incorrect. No independence assumed.
    This is finite-cohort arithmetic, not a population confidence interval.
    """
    if type(n) is not int or n <= 0 or type(columns) is not list or not columns:
        raise InputError("positive assigned count and nonempty margins required")
    possible_failures = []
    known_failures = []
    for c in columns:
        if type(c) is not dict or set(c) != {"correct", "incorrect", "missing"}:
            raise InputError("margin: exact counts required")
        if any(type(x) is not int or x < 0 for x in c.values()) or sum(c.values()) != n:
            raise InputError("margin: nonnegative integer counts must sum to assigned")
        known_failures.append(c["incorrect"])
        possible_failures.append(c["incorrect"] + c["missing"])
    return [max(0, n - sum(possible_failures)), n - max(known_failures)]


def summarize_joint(data):
    """Score all predeclared mandatory units after one exposure per listener.

    A complete success requires every mandatory answer to be observed correct.
    Any observed incorrect answer rules out complete success for that listener.
    Other incomplete rows are unresolved. Marginal bounds deliberately discard
    the pairing to expose the information lost by aggregating question scores.
    """
    data = obj(data, "joint input")
    if set(data) != {"schema", "data_origin", "design", "profile",
                     "required_unit_ids", "assignments", "responses"}:
        raise InputError("joint input: exact fields required")
    if data["schema"] != JOINT_SCHEMA:
        raise InputError("unsupported joint schema")
    origin = data["data_origin"]
    if origin not in ("SYNTHETIC", "USER_REPORTED"):
        raise InputError("invalid joint data origin")
    if data["design"] != "DECLARED_RANDOMIZED_ONE_EXPOSURE_PER_LISTENER":
        raise InputError("joint design: declared one exposure only")
    profile = obj(data["profile"], "joint profile")
    if set(profile) != set(JOINT_FIELDS):
        raise InputError("joint profile: exact fields required")
    for field in JOINT_FIELDS:
        code(profile[field], field)
    units = [code(u, "required unit") for u in rows(data["required_unit_ids"], "required units")]
    if not units or len(units) != len(set(units)):
        raise InputError("nonempty unique mandatory units required")
    unit_set = set(units)
    assigned = {}
    groups = {a: [] for a in ARMS}
    for r in rows(data["assignments"], "assignments"):
        r = obj(r, "assignment")
        if set(r) != {"listener_code", "arm"}:
            raise InputError("assignment: exact fields required")
        p = code(r["listener_code"], "listener_code")
        arm = r["arm"]
        if arm not in ARMS or p in assigned:
            raise InputError("invalid arm or duplicate listener assignment")
        assigned[p] = arm
        groups[arm].append(p)
    if any(not groups[a] for a in ARMS):
        raise InputError("both arms must contain assignments")
    seen = {p: {} for p in assigned}
    for r in rows(data["responses"], "responses"):
        r = obj(r, "response")
        if set(r) != {"listener_code", "arm", "unit_id", "exposure_count", "correct"}:
            raise InputError("joint response: exact fields required")
        p = code(r["listener_code"], "listener_code")
        u = code(r["unit_id"], "unit_id")
        if p not in assigned or assigned[p] != r["arm"] or u not in unit_set or u in seen[p]:
            raise InputError("unknown, mismatched or duplicate joint response")
        if type(r["exposure_count"]) is not int or r["exposure_count"] != 1:
            raise InputError("response must be from declared first exposure")
        if type(r["correct"]) is not bool:
            raise InputError("correct must be boolean; absent response is missing")
        seen[p][u] = r["correct"]

    result = {}
    for arm, participants in groups.items():
        n = len(participants)
        per_unit = {u: {"correct": 0, "incorrect": 0, "missing": n} for u in units}
        complete, failed = 0, 0
        for p in participants:
            values = seen[p]
            if any(v is False for v in values.values()):
                failed += 1
            elif len(values) == len(units):
                complete += 1
            for u, v in values.items():
                per_unit[u]["correct" if v else "incorrect"] += 1
                per_unit[u]["missing"] -= 1
        columns = list(per_unit.values())
        result[arm] = {
            "assigned": n,
            "mandatory_units": len(units),
            "correct_unit_answers": sum(c["correct"] for c in columns),
            "incorrect_unit_answers": sum(c["incorrect"] for c in columns),
            "missing_unit_answers": sum(c["missing"] for c in columns),
            "assigned_unit_answers": n * len(units),
            "per_unit": per_unit,
            "all_required_units_observed_correct": complete,
            "at_least_one_observed_incorrect": failed,
            "unresolved": n - complete - failed,
            "all_required_units_correct_possible_count": [complete, n - failed],
            "marginals_only_possible_count": marginal_joint_bounds(n, columns),
        }

    a, b = result["A"], result["B"]
    an, bn = a["assigned"], b["assigned"]
    al, ah = a["all_required_units_correct_possible_count"]
    bl, bh = b["all_required_units_correct_possible_count"]
    lo, hi = al * bn - bh * an, ah * bn - bl * an
    if lo > 0:
        status = "DESCRIPTIVE_A_ABOVE_B"
    elif hi < 0:
        status = "DESCRIPTIVE_B_ABOVE_A"
    elif lo == hi == 0:
        status = "DESCRIPTIVE_TIE"
    else:
        status = "HOLD_DIRECTION_NOT_FIXED"
    return {
        "schema": "voice-casting-joint-intent-result/1",
        "study_id": profile["study_id"],
        "message_id": profile["message_id"],
        "data_origin": origin,
        "arms": result,
        "difference_A_minus_B_possible": {
            "numerator_bounds": [lo, hi], "common_denominator": an * bn
        },
        "status": status,
        "randomization_verified": False,
        "actual_first_exposure_verified": False,
        "mandatory_unit_coverage_verified": False,
        "scoring_and_consent_verified": False,
        "raw_media_verified": False,
        "population_inference": "NOT_ESTABLISHED",
        "commercial_effect": "NOT_MEASURED",
        "casting_decision": "NOT_AUTHORIZED",
        "production_release": "NOT_AUTHORIZED",
    }


def joint_example():
    """Invented paired matrices with identical margins but different joint success."""
    units = ["U%02d" % (j + 1) for j in range(20)]
    return {
        "schema": JOINT_SCHEMA,
        "data_origin": "SYNTHETIC",
        "design": "DECLARED_RANDOMIZED_ONE_EXPOSURE_PER_LISTENER",
        "profile": dict(study_id="DEMO-JOINT", material_revision="text-v1",
                        locale="ru-RU", channel="DEMO_PHONE", audience_group="DEMO",
                        criterion_revision="v1", message_id="SYNTHETIC_MESSAGE"),
        "required_unit_ids": units,
        "assignments": [{"listener_code": a + str(i), "arm": a}
                        for a in ARMS for i in range(20)],
        "responses": [
            {"listener_code": a + str(i), "arm": a, "unit_id": u,
             "exposure_count": 1, "correct": (i != 0 if a == "A" else i != j)}
            for a in ARMS for i in range(20) for j, u in enumerate(units)
        ],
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
    group.add_argument("--joint-example", action="store_true")
    group.add_argument("--input", type=Path)
    args = parser.parse_args()
    try:
        if args.example:
            print(json.dumps(example(), indent=2))
        elif args.joint_example:
            print(json.dumps(joint_example(), indent=2))
        else:
            data = json.loads(args.input.read_text(encoding="utf-8"), object_pairs_hook=unique_keys)
            scorer = summarize_joint if isinstance(data, dict) and data.get("schema") == JOINT_SCHEMA else summarize
            print(json.dumps(scorer(data), indent=2))
        return 0
    except (OSError, ValueError, UnicodeError, TypeError):
        print(json.dumps({"status": "HOLD_INVALID_INPUT", "production_release": "NOT_AUTHORIZED"}))
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
