#!/usr/bin/env python3
"""Descriptive two-arm comparison on aggregate, predeclared strata.

No inference, ad attribution, identity tracking, or spend authorization.
The input is synthetic or user-reported; no real outcome validation is implied.
"""
import argparse
import json
import re
from fractions import Fraction
from pathlib import Path

SCHEMA = "audio-ad-stratified-outcomes/1"
ARMS = ("A", "B")
CODE = re.compile(r"[A-Za-z0-9_-]{1,64}")
PROFILE = {"study_id", "creative_a_revision", "creative_b_revision",
           "channel", "outcome_revision", "window_revision", "assignment_unit",
           "weight_plan_revision", "comparison"}
ARM_FIELDS = {"assigned", "known_outcomes", "positive_outcomes", "delivery_units"}


class InputError(ValueError):
    pass


def check_fields(value, fields, label):
    if not isinstance(value, dict) or set(value) != fields:
        raise InputError(label + ": exact fields required")


def code(value):
    if not isinstance(value, str) or not CODE.fullmatch(value):
        raise InputError("invalid coded identifier")
    return value


def count(value):
    if type(value) is not int or value < 0:
        raise InputError("counts must be nonnegative integers")
    return value


def bounds(a):
    n, known, yes = (a[k] for k in ("assigned", "known_outcomes", "positive_outcomes"))
    return Fraction(yes, n), Fraction(yes + n - known, n)


def direction(lo, hi):
    if lo > 0:
        return "DESCRIPTIVE_A_ABOVE_B"
    if hi < 0:
        return "DESCRIPTIVE_B_ABOVE_A"
    if lo == hi == 0:
        return "DESCRIPTIVE_TIE"
    return "HOLD_DIRECTION_NOT_FIXED"


def summarize(data):
    check_fields(data, {"schema", "origin", "design", "profile", "strata"}, "input")
    if data["schema"] != SCHEMA or data["origin"] not in ("SYNTHETIC", "USER_REPORTED"):
        raise InputError("unsupported schema or origin")
    if data["design"] != "DECLARED_PREPLANNED_STRATIFIED_ASSIGNMENT":
        raise InputError("unsupported design")
    p = data["profile"]
    check_fields(p, PROFILE, "profile")
    for v in p.values():
        code(v)
    if p["assignment_unit"] != "PERSON":
        raise InputError("only person-level assignment; clustered or geo experiments need different analysis")
    if p["comparison"] not in ("CREATIVE_A_VS_B", "AD_A_VS_NO_AD_B"):
        raise InputError("unknown comparison")
    if p["creative_a_revision"] == p["creative_b_revision"]:
        raise InputError("distinct treatment revisions required")
    if p["comparison"] == "AD_A_VS_NO_AD_B" and p["creative_b_revision"] != "NO_AD":
        raise InputError("no-ad control must be explicit")
    if p["creative_a_revision"] == "NO_AD" or (
            p["comparison"] == "CREATIVE_A_VS_B" and p["creative_b_revision"] == "NO_AD"):
        raise InputError("creative comparison requires two creative revisions")
    strata = data["strata"]
    if not isinstance(strata, list) or not strata:
        raise InputError("nonempty declared strata required")
    ids = set()
    total_weight = 0
    standardized = {a: [Fraction(0), Fraction(0)] for a in ARMS}
    totals = {a: {k: 0 for k in ARM_FIELDS - {"delivery_units"}} for a in ARMS}
    details = []
    for row in strata:
        check_fields(row, {"stratum_id", "target_weight_units", "A", "B"}, "stratum")
        sid = code(row["stratum_id"])
        if sid in ids:
            raise InputError("duplicate stratum")
        ids.add(sid)
        w = count(row["target_weight_units"])
        if not w:
            raise InputError("weights must be positive, declared before outcomes")
        total_weight += w
        arm_bounds = {}
        for arm in ARMS:
            a = row[arm]
            check_fields(a, ARM_FIELDS, arm)
            n, known, yes = (count(a[k]) for k in ("assigned", "known_outcomes", "positive_outcomes"))
            if not 0 <= yes <= known <= n or n == 0:
                raise InputError("invalid outcome counts or empty comparison arm")
            delivered = a["delivery_units"]
            if delivered is not None and count(delivered) > n:
                raise InputError("delivery units must count unique assigned persons, not impressions")
            arm_bounds[arm] = bounds(a)
            for k in totals[arm]:
                totals[arm][k] += a[k]
            for i, v in enumerate(arm_bounds[arm]):
                standardized[arm][i] += w * v
        lo = arm_bounds["A"][0] - arm_bounds["B"][1]
        hi = arm_bounds["A"][1] - arm_bounds["B"][0]
        details.append({"stratum_id": sid, "target_weight_units": w,
                        "difference_A_minus_B_possible": [str(lo), str(hi)]})
    for arm in ARMS:
        standardized[arm] = [v / total_weight for v in standardized[arm]]
    crude = {a: bounds(totals[a]) for a in ARMS}
    def diff(x):
        return x["A"][0] - x["B"][1], x["A"][1] - x["B"][0]
    clo, chi = diff(crude)
    slo, shi = diff(standardized)
    cd, sd = direction(clo, chi), direction(slo, shi)
    return {
        "schema": "audio-ad-stratified-outcomes-result/1",
        "study_id": p["study_id"], "origin": data["origin"], "comparison": p["comparison"],
        "assigned_totals": totals, "strata": details,
        "crude_difference_A_minus_B_possible": [str(clo), str(chi)],
        "standardized_difference_A_minus_B_possible": [str(slo), str(shi)],
        "crude_direction": cd, "standardized_direction": sd,
        "direction_reversal": {cd, sd} == {"DESCRIPTIVE_A_ABOVE_B", "DESCRIPTIVE_B_ABOVE_A"},
        "delivery_conditioning_used": False,
        "randomization_verified": False, "weight_plan_verified": False,
        "unique_person_assignment_verified": False, "outcome_tracking_verified": False,
        "population_inference": "NOT_ESTABLISHED",
        "causal_incrementality": "NOT_ESTABLISHED",
        "commercial_effect": "NOT_MEASURED_BY_TOOL",
        "production_release": "NOT_AUTHORIZED", "spend_decision": "NOT_AUTHORIZED",
    }


def example():
    def arm(n, yes):
        return {"assigned": n, "known_outcomes": n, "positive_outcomes": yes, "delivery_units": None}
    return {
        "schema": SCHEMA, "origin": "SYNTHETIC",
        "design": "DECLARED_PREPLANNED_STRATIFIED_ASSIGNMENT",
        "profile": dict(study_id="DEMO", creative_a_revision="script-a-v1",
                        creative_b_revision="script-b-v1", channel="DEMO_AUDIO",
                        outcome_revision="v1", window_revision="v1", assignment_unit="PERSON",
                        weight_plan_revision="equal-v1", comparison="CREATIVE_A_VS_B"),
        "strata": [
            {"stratum_id": "S1", "target_weight_units": 1, "A": arm(10, 9), "B": arm(90, 72)},
            {"stratum_id": "S2", "target_weight_units": 1, "A": arm(90, 18), "B": arm(10, 1)},
        ],
    }


def unique_keys(pairs):
    out = {}
    for k, v in pairs:
        if k in out:
            raise InputError("duplicate JSON key")
        out[k] = v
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
        print(json.dumps({"status": "HOLD_INVALID_INPUT", "production_release": "NOT_AUTHORIZED",
                          "spend_decision": "NOT_AUTHORIZED"}))
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
