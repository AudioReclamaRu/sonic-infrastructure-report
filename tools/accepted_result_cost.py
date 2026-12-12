#!/usr/bin/env python3
"""Finite-cohort cost of accepted deliverables; no inference or release approval.

Declared accounting intervals, not a quotation, invoice, or verified cost ledger.
Run locally on coded data. No network, external libraries, or customer data.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
from collections import Counter
from pathlib import Path

SCHEMA = "studio/accepted-result-cost/1"
ARMS = ("A", "B")
CATEGORIES = ("PRODUCTION", "PREVENTION", "APPRAISAL",
              "INTERNAL_FAILURE", "EXTERNAL_FAILURE")
OUTCOMES = ("ACCEPTED", "NOT_ACCEPTED", "UNRESOLVED")
MAX_BYTES = 16 * 1024 * 1024
MAX_TARGETS = 50000


def require(ok, label):
    if not ok:
        raise ValueError(label)


def fields(obj, names, label):
    require(type(obj) is dict and set(obj) == set(names.split()), label + "_FIELDS")


def token(x):
    return type(x) is str and bool(re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,95}", x))


def digest(x):
    return type(x) is str and bool(re.fullmatch(r"[a-f0-9]{64}", x))


def nonnegative(x):
    return type(x) is int and x >= 0


def ratio(numerator, denominator):
    return [numerator, denominator] if numerator is not None and denominator > 0 else None


def cost_bounds(lower, upper, accepted, unresolved):
    """Conservative bounds over all allowed cost/outcome completions.

    A pair [amount, count] is an exact ratio in minor currency units per asset.
    Null is unknown/undefined, never zero. No independence assumption.
    """
    require(nonnegative(lower) and (upper is None or
            (nonnegative(upper) and upper >= lower)), "COST_INTERVAL")
    require(nonnegative(accepted) and nonnegative(unresolved), "OUTCOME_COUNTS")
    possible = accepted + unresolved
    if possible == 0:
        state = "NO_ACCEPTED_POSSIBLE"
    elif accepted == 0:
        state = "HOLD_ZERO_DENOMINATOR_POSSIBLE"
    elif upper is None:
        state = "HOLD_COST_UPPER_UNKNOWN"
    else:
        state = "BOUNDED"
    return {
        "lower": ratio(lower, possible),
        "upper": ratio(upper, accepted),
        "state": state,
    }


def _lt(a, b):
    return a[0] * b[1] < b[0] * a[1]


def _eq(a, b):
    return a[0] * b[1] == b[0] * a[1]


def compare_cost(a, b):
    if not a["accepted"] or not b["accepted"]:
        return "HOLD_ZERO_DENOMINATOR_POSSIBLE"
    x, y = a["cost_per_accepted"], b["cost_per_accepted"]
    if x["upper"] is not None and _lt(x["upper"], y["lower"]):
        return "DESCRIPTIVE_A_COST_STRICTLY_LOWER"
    if y["upper"] is not None and _lt(y["upper"], x["lower"]):
        return "DESCRIPTIVE_B_COST_STRICTLY_LOWER"
    if (x["upper"] is not None and y["upper"] is not None
            and _eq(x["lower"], x["upper"]) and _eq(y["lower"], y["upper"])
            and _eq(x["lower"], y["lower"])):
        return "DESCRIPTIVE_EXACT_COST_TIE"
    return "HOLD_COST_ORDER_NOT_FIXED"


def summarize(data):
    fields(data, "schema classification profile targets arms", "STUDY")
    require(data["schema"] == SCHEMA, "SCHEMA")
    require(data["classification"] in ("SYNTHETIC_ILLUSTRATION",
            "PRIVATE_OBSERVATIONS_DECLARED"), "CLASSIFICATION")
    p = data["profile"]
    fields(p, "study_id product_scope output_class currency_code minor_units_per_currency "
           "cost_basis acceptance_deadline_ms observation_horizon_ms "
           "acceptance_spec_sha256 accounting_boundary_sha256 target_plan_sha256", "PROFILE")
    require(token(p["study_id"]) and token(p["output_class"]), "PROFILE_ID")
    require(p["product_scope"] in ("STUDIO", "AUDIO_PLUS", "INDEPENDENT_RESEARCH"), "PRODUCT_SCOPE")
    require(type(p["currency_code"]) is str and
            bool(re.fullmatch(r"[A-Z]{3}", p["currency_code"])), "CURRENCY_CODE")
    require(type(p["minor_units_per_currency"]) is int and
            p["minor_units_per_currency"] > 0, "CURRENCY_SCALE")
    require(p["cost_basis"] in ("DIRECT_RESOURCE_COST", "FULL_ALLOCATED_COST"), "COST_BASIS")
    for key in ("acceptance_deadline_ms", "observation_horizon_ms"):
        require(type(p[key]) is int and p[key] > 0, "HORIZON")
    require(p["observation_horizon_ms"] >= p["acceptance_deadline_ms"], "HORIZON_ORDER")
    require(all(digest(p[k]) for k in ("acceptance_spec_sha256",
                "accounting_boundary_sha256", "target_plan_sha256")), "PIN_FORMAT")
    targets = data["targets"]
    require(type(targets) is list and 0 < len(targets) <= MAX_TARGETS and
            all(token(t) for t in targets) and len(targets) == len(set(targets)), "TARGETS")
    target_set = set(targets)
    n = len(targets)
    fields(data["arms"], "A B", "ARMS")
    raw_refs = set()

    def register_ref(ref):
        require(token(ref) and ref not in raw_refs, "RECORD_REF")
        raw_refs.add(ref)

    result = {}
    for arm in ARMS:
        obj = data["arms"][arm]
        fields(obj, "outcomes costs", "ARM")
        require(type(obj["outcomes"]) is list and len(obj["outcomes"]) == n, "OUTCOME_COUNT")
        seen = set()
        counts = Counter()
        for row in obj["outcomes"]:
            fields(row, "target_id outcome record_ref", "OUTCOME")
            t = row["target_id"]
            require(token(t) and t in target_set and t not in seen, "TARGET_ASSIGNMENT")
            require(row["outcome"] in OUTCOMES, "OUTCOME")
            register_ref(row["record_ref"])
            seen.add(t)
            counts[row["outcome"]] += 1
        require(seen == target_set, "TARGET_COVERAGE")
        require(type(obj["costs"]) is list and len(obj["costs"]) == len(CATEGORIES), "COST_COUNT")
        parts = {}
        for row in obj["costs"]:
            fields(row, "category lower_minor upper_minor record_ref", "COST")
            k, lo, hi = row["category"], row["lower_minor"], row["upper_minor"]
            require(k in CATEGORIES and k not in parts, "COST_CATEGORY")
            require(nonnegative(lo) and (hi is None or
                    (nonnegative(hi) and hi >= lo)), "COST_INTERVAL")
            register_ref(row["record_ref"])
            parts[k] = {"lower_minor": lo, "upper_minor": hi}
        require(set(parts) == set(CATEGORIES), "COST_COVERAGE")
        lo = sum(row["lower_minor"] for row in parts.values())
        hi = None if any(row["upper_minor"] is None for row in parts.values()) else sum(
            row["upper_minor"] for row in parts.values())
        accepted, failed, unresolved = (counts[k] for k in OUTCOMES)
        result[arm] = {
            "assigned_targets": n,
            "accepted": accepted,
            "not_accepted": failed,
            "unresolved": unresolved,
            "acceptance_count_bounds": [accepted, accepted + unresolved],
            "costs_by_category": parts,
            "total_cost_minor_bounds": [lo, hi],
            "cost_per_assigned": {"lower": ratio(lo, n), "upper": ratio(hi, n)},
            "cost_per_accepted": cost_bounds(lo, hi, accepted, unresolved),
        }

    return {
        "schema": "studio/accepted-result-cost-result/1",
        "classification": data["classification"],
        "profile": p,
        "arms": result,
        "cost_order": compare_cost(result["A"], result["B"]),
        "outcome_records_verified": False,
        "cost_completeness_verified": False,
        "allocation_and_scope_verified": False,
        "acceptance_spec_verified": False,
        "rights_and_critical_quality_verified": False,
        "causal_or_population_inference": "NOT_ESTABLISHED",
        "commercial_effect": "NOT_MEASURED",
        "production_decision": "NOT_AUTHORIZED",
        "production_release": "NOT_AUTHORIZED",
    }


def example():
    # Entirely invented: XTS is used only as a testing currency code here.
    targets = ["T%03d" % i for i in range(1, 101)]
    data = {
        "schema": SCHEMA, "classification": "SYNTHETIC_ILLUSTRATION",
        "profile": dict(study_id="DEMO-ACCEPTED-COST", product_scope="INDEPENDENT_RESEARCH",
                        output_class="HOMOGENEOUS_DEMO_ASSET", currency_code="XTS",
                        minor_units_per_currency=1, cost_basis="DIRECT_RESOURCE_COST",
                        acceptance_deadline_ms=86400000, observation_horizon_ms=604800000,
                        acceptance_spec_sha256="1"*64, accounting_boundary_sha256="2"*64,
                        target_plan_sha256="3"*64),
        "targets": targets,
        "arms": {},
    }
    for arm, accepted, costs in (("A", 40, (10000, 1000, 3000, 4000, 2000)),
                                 ("B", 80, (16000, 2000, 3000, 2000, 1000))):
        data["arms"][arm] = {
            "outcomes": [{"target_id": t,
                          "outcome": "ACCEPTED" if i < accepted else "NOT_ACCEPTED",
                          "record_ref": arm + "-OUT-" + t} for i, t in enumerate(targets)],
            "costs": [{"category": k, "lower_minor": v, "upper_minor": v,
                       "record_ref": arm + "-COST-" + k} for k, v in zip(CATEGORIES, costs)],
        }
    return data


def unique_keys(pairs):
    out = {}
    for k, v in pairs:
        require(k not in out, "DUPLICATE_JSON_KEY")
        out[k] = v
    return out


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--demo", action="store_true")
    mode.add_argument("--example", action="store_true")
    mode.add_argument("--input", type=Path)
    parser.add_argument("--private-local", action="store_true")
    args = parser.parse_args()
    try:
        if args.example:
            print(json.dumps(example(), indent=2))
            return 0
        if args.demo:
            print(json.dumps(summarize(example()), indent=2))
            return 0
        with args.input.open("rb") as f:
            raw = f.read(MAX_BYTES + 1)
        require(len(raw) <= MAX_BYTES, "INPUT_SIZE")
        data = json.loads(raw.decode("utf-8"), object_pairs_hook=unique_keys)
        require(type(data) is dict and
                (data.get("classification") != "PRIVATE_OBSERVATIONS_DECLARED"
                 or args.private_local), "PRIVATE_LOCAL_REQUIRED")
        report = summarize(data)
        report["input_sha256"] = hashlib.sha256(raw).hexdigest()
        print(json.dumps(report, indent=2))
        return 0
    except (OSError, ValueError, UnicodeError, TypeError):
        print(json.dumps({"status": "HOLD_INVALID_INPUT", "production_release": "NOT_AUTHORIZED"}))
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
