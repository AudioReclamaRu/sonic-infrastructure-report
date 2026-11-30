#!/usr/bin/env python3
"""Synthetic E5 paired descriptive summaries. No audio, human data or release."""
from __future__ import annotations

import argparse
import json
import re
from collections import Counter
from pathlib import Path
from statistics import mean

STATUSES = ("COMPLETE", "ERROR", "ACTION")
DEVICES = ("HEADPHONES", "SPEAKER")
ORDERS = ("AB", "BA")
POLICY = {
    "human_experiment": "NOT_EXECUTED",
    "actual_safety_verified": False,
    "accessibility_verified": False,
    "independent_review": False,
    "release_authorized": False,
}
ROOT_FIELDS = {"schema", "classification", "study", "participants"}
PERSON_FIELDS = {"id", "device", "order", "state", "blocks"}
BLOCK_FIELDS = {"condition", "trials", "comfort"}
TRIAL_FIELDS = {"expected", "response", "perceived_emergency", "latency_ms", "replays"}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def fields(obj, expected, message):
    require(isinstance(obj, dict) and set(obj) == expected, message)


def integer(value, low, high=None):
    return type(value) is int and value >= low and (high is None or value <= high)


def validate(data):
    fields(data, ROOT_FIELDS, "matrix fields")
    require(data["schema"] == "studio-psy/E5-synthetic/1"
            and data["classification"] == "SYNTHETIC_ONLY"
            and data["study"] == "E5", "synthetic E5 only")
    people = data["participants"]
    require(isinstance(people, list) and bool(people), "participants required")
    seen, assignments = set(), Counter()
    for person in people:
        fields(person, PERSON_FIELDS, "participant fields")
        pid = person["id"]
        require(isinstance(pid, str) and re.fullmatch(r"S[0-9]{4}", pid)
                and pid not in seen, "synthetic ID invalid or duplicate")
        seen.add(pid)
        require(person["device"] in DEVICES and person["order"] in ORDERS,
                "device/order invalid")
        require(person["state"] in ("COMPLETED", "STOPPED"), "participant state")
        assignments[person["device"], person["order"]] += 1
        blocks = person["blocks"]
        require(isinstance(blocks, list) and len(blocks) <= 2, "block count")
        finished = 0
        for position, block in enumerate(blocks):
            fields(block, BLOCK_FIELDS, "block fields")
            require(block["condition"] == person["order"][position],
                    "block order mismatch")
            trials = block["trials"]
            require(isinstance(trials, list) and 1 <= len(trials) <= len(STATUSES),
                    "trial count")
            statuses = set()
            for row in trials:
                fields(row, TRIAL_FIELDS, "trial fields")
                expected = row["expected"]
                require(expected in STATUSES and expected not in statuses,
                        "duplicate or invalid expected status")
                statuses.add(expected)
                require(row["response"] in (*STATUSES, "UNKNOWN"), "invalid response")
                require(type(row["perceived_emergency"]) is bool, "emergency response required")
                require(integer(row["latency_ms"], 1), "latency must be positive milliseconds")
                require(integer(row["replays"], 0), "replay count invalid")
            full = len(statuses) == len(STATUSES)
            comfort = block["comfort"]
            # Stopping after the last trial but before the block rating is allowed.
            complete = full and integer(comfort, 1, 7)
            require(comfort is None or (full and integer(comfort, 1, 7)), "comfort invalid")
            if complete:
                finished += 1
            else:
                require(position == len(blocks) - 1 and person["state"] == "STOPPED",
                        "partial block must be final and stopped")
        require((person["state"] == "COMPLETED") == (finished == 2),
                "completion state mismatch")
    for device in DEVICES:
        require(assignments[device, "AB"] > 0
                and assignments[device, "AB"] == assignments[device, "BA"],
                "planned AB/BA balance missing for " + device)
    return people


def block_for(person, condition):
    return next(b for b in person["blocks"] if b["condition"] == condition)


def rate(numerator, denominator):
    return numerator / denominator if denominator else None


def metrics(rows):
    n = len(rows)
    correct = sum(row["response"] == row["expected"] for row in rows)
    emergency = sum(row["perceived_emergency"] for row in rows)
    return {"trials": n, "correct": correct, "correct_rate": rate(correct, n),
            "false_emergency": emergency, "false_emergency_rate": rate(emergency, n),
            "unknown": sum(row["response"] == "UNKNOWN" for row in rows),
            "mean_latency_ms": mean(row["latency_ms"] for row in rows) if n else None,
            "mean_replays": mean(row["replays"] for row in rows) if n else None}


def delta(a, b):
    return None if a is None or b is None else b - a


def paired_summary(people):
    complete = [p for p in people if p["state"] == "COMPLETED"]
    result = {"assigned": len(people), "complete_pairs": len(complete),
              "stopped": len(people) - len(complete), "conditions": {}}
    for condition in ("A", "B"):
        blocks = [block_for(p, condition) for p in complete]
        rows = [row for b in blocks for row in b["trials"]]
        result["conditions"][condition] = {
            **metrics(rows),
            "mean_participant_correct_rate": mean(
                sum(t["response"] == t["expected"] for t in b["trials"]) / len(STATUSES)
                for b in blocks) if blocks else None,
            "mean_comfort": mean(b["comfort"] for b in blocks) if blocks else None,
            "by_status": {status: metrics([t for t in rows if t["expected"] == status])
                          for status in STATUSES},
        }
    a, b = (result["conditions"][c] for c in ("A", "B"))
    result["delta_B_minus_A"] = {
        key: delta(a[key], b[key]) for key in
        ("mean_participant_correct_rate", "false_emergency_rate",
         "mean_comfort", "mean_latency_ms", "mean_replays")
    }
    result["status_correct_rate_deltas"] = {
        s: delta(a["by_status"][s]["correct_rate"], b["by_status"][s]["correct_rate"])
        for s in STATUSES
    }
    return result


def summarize(data):
    people = validate(data)
    overall = paired_summary(people)
    observed = [row for p in people for block in p["blocks"] for row in block["trials"]]
    incomplete = [row for p in people if p["state"] == "STOPPED"
                  for block in p["blocks"] for row in block["trials"]]
    return {
        "status": "SYNTHETIC_DESCRIPTIVE_ONLY",
        "primary_metric": "paired_participant_status_correct_rate",
        "observed_trials_all": len(observed),
        "observed_trials_stopped": len(incomplete),
        "overall": overall,
        "by_device": {d: paired_summary([p for p in people if p["device"] == d])
                      for d in DEVICES},
        "by_order": {o: paired_summary([p for p in people if p["order"] == o])
                     for o in ORDERS},
        "by_device_and_order": {
            d: {o: paired_summary([p for p in people if p["device"] == d and p["order"] == o])
                for o in ORDERS} for d in DEVICES},
        "missingness_warning": overall["stopped"] > 0,
        "status_regressions": [s for s, d in overall["status_correct_rate_deltas"].items()
                               if d is not None and d < 0],
        "false_emergency_increase": (overall["delta_B_minus_A"]["false_emergency_rate"] is not None
                                     and overall["delta_B_minus_A"]["false_emergency_rate"] > 0),
        "policy": dict(POLICY),
        "decision": "NO_PRODUCT_OR_HUMAN_EFFECT_CONCLUSION",
    }


def unique_keys(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, "duplicate JSON key")
        result[key] = value
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("matrix", type=Path)
    args = parser.parse_args()
    try:
        data = json.loads(args.matrix.read_text(encoding="utf-8"), object_pairs_hook=unique_keys)
        print(json.dumps(summarize(data), ensure_ascii=False, indent=2, allow_nan=False))
        return 0
    except (OSError, ValueError, TypeError, KeyError) as exc:
        print("FAIL:", exc)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
