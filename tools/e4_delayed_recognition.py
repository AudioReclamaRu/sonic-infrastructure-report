#!/usr/bin/env python3
"""Synthetic delayed recognition bound to a symbolic E4 plan. No audio or people."""
import argparse
import hashlib
import json
import re
from collections import Counter
from fractions import Fraction
from pathlib import Path

from tools.e4_motif_plan import plan as motif_plan

SCHEMA = "studio-psy/E4-delayed/1"
POLICY = {
    "human_experiment": "NOT_EXECUTED",
    "real_assignment_verified": False,
    "actual_exposure_verified": False,
    "actual_delay_verified": False,
    "prior_familiarity_verified": False,
    "brand_response_coding_verified": False,
    "audio_verified": False,
    "rights_verified": False,
    "independent_review": False,
    "commercial_effect": "NOT_MEASURED",
    "release_authorized": False,
}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def exact(value, fields, message):
    require(isinstance(value, dict) and set(value) == set(fields), message)


def integer(value, low, high):
    return type(value) is int and low <= value <= high


def canonical_digest(value):
    raw = json.dumps(value, sort_keys=True, ensure_ascii=False,
                     separators=(",", ":"), allow_nan=False).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def validate(data):
    exact(data, ("schema", "classification", "plan", "outcomes"), "root fields")
    require(data["schema"] == SCHEMA and data["classification"] == "SYNTHETIC_ONLY",
            "synthetic E4 only")
    p = data["plan"]
    exact(p, ("primary_metric", "design", "stimuli", "brand_codes", "cohorts"), "plan fields")
    require(p["primary_metric"] == "balanced_accuracy" and
            p["design"] == "INDEPENDENT_DELAY_COHORTS", "design drift")
    cells = motif_plan(p["stimuli"])["cells"]
    family_ids = {probe["id"] for probe in cells[0]["probes"]}
    brands = p["brand_codes"]
    exact(brands, family_ids, "brand mapping must cover every family")
    require(all(isinstance(x, str) and re.fullmatch(r"B[0-9]{2,4}", x)
                for x in brands.values()) and len(set(brands.values())) == len(brands),
            "synthetic brand codes must be distinct")
    cohorts = p["cohorts"]
    require(isinstance(cohorts, list) and 2 <= len(cohorts) <= 16, "cohort count")
    ids, assigned, previous_end = set(), {}, -1
    for cohort in cohorts:
        exact(cohort, ("id", "delay_min_s", "delay_max_s", "assignments"), "cohort fields")
        cid, low, high = (cohort[k] for k in ("id", "delay_min_s", "delay_max_s"))
        require(isinstance(cid, str) and re.fullmatch(r"[a-z0-9_-]{1,32}", cid)
                and cid not in ids, "invalid or duplicate cohort")
        ids.add(cid)
        require(integer(low, 0, 31536000) and integer(high, low, 31536000)
                and low > previous_end, "delay windows must be ordered and nonoverlapping")
        previous_end = high
        rows = cohort["assignments"]
        require(isinstance(rows, list) and bool(rows), "assignments required")
        counts = Counter()
        for row in rows:
            exact(row, ("id", "cell"), "assignment fields")
            pid, cell = row["id"], row["cell"]
            require(isinstance(pid, str) and re.fullmatch(r"S[0-9]{4,8}", pid)
                    and pid not in assigned, "invalid or reused participant ID")
            require(integer(cell, 0, len(cells)-1), "invalid cell")
            assigned[pid] = (cid, low, high, cell)
            counts[cell] += 1
        require(len(counts) == len(cells) and len(set(counts.values())) == 1,
                "every cohort requires equal assignments to all cells")
    require(isinstance(data["outcomes"], list), "outcomes array")
    observed = {}
    for row in data["outcomes"]:
        exact(row, ("id", "prior_tests", "trials"), "outcome fields")
        pid = row["id"]
        require(isinstance(pid, str) and pid in assigned and pid not in observed,
                "unknown or duplicate outcome")
        require(type(row["prior_tests"]) is int and row["prior_tests"] == 0,
                "prior recognition tests not permitted")
        _, low, high, cell = assigned[pid]
        expected = cells[cell]["probes"]
        learned = {brands[f] for f in cells[cell]["study_order"]}
        trials = row["trials"]
        require(isinstance(trials, list) and len(trials) == len(expected),
                "all planned probes require explicit rows")
        results, previous_delay = [], -1
        for t, e in zip(trials, expected):
            exact(t, ("family", "state", "presentations", "delay_s",
                      "recognition", "brand"), "trial fields")
            require(t["family"] == e["id"], "probe identity or order mismatch")
            n, delay = t["presentations"], t["delay_s"]
            require(n is None or integer(n, 0, 1), "probe replay or invalid exposure count")
            if n == 1:
                require(integer(delay, low, high) and delay > previous_delay,
                        "probe delay outside window or order")
                previous_delay = delay
            else:
                require(delay is None, "unconfirmed exposure cannot have timing")
            state, recognition, brand = (t[k] for k in ("state", "recognition", "brand"))
            if state == "MISSING":
                require(recognition is None and brand is None, "missing response must be empty")
                results.append((e["expected"], None))
            else:
                require(state == "KNOWN" and n == 1 and recognition in ("OLD", "NEW"),
                        "known response requires one presentation and binary recognition")
                require(isinstance(brand, str) and brand in learned | {"OTHER", "NONE"},
                        "invalid open-response brand code")
                old = e["expected"] == "old"
                hit = recognition == "OLD"
                correct_brand = old and brand == brands[e["id"]]
                results.append((e["expected"], {
                    "recognized_old": hit,
                    "correct_brand": correct_brand,
                    "recognized_and_correct_brand": hit and correct_brand,
                    "attributed_to_learned_brand": brand in learned,
                }))
        observed[pid] = results
    require(set(observed) == set(assigned), "every assigned participant requires an outcome row")
    return assigned, observed


def bounds(rows, metric):
    n = len(rows)
    known = [r for r in rows if r is not None]
    y = sum(r[metric] for r in known)
    return {"positive": y, "known": len(known), "planned": n,
            "possible_rate": [str(Fraction(y, n)), str(Fraction(y+n-len(known), n))]}


def summarize(data):
    assigned, observed = validate(data)

    def group(pids):
        rows = [(role, row) for pid in pids for role, row in observed[pid]]
        old = [row for role, row in rows if role == "old"]
        new = [row for role, row in rows if role == "new"]
        h = bounds(old, "recognized_old")
        f = bounds(new, "recognized_old")
        h0, h1 = map(Fraction, h["possible_rate"])
        f0, f1 = map(Fraction, f["possible_rate"])
        return {
            "assigned": len(pids), "hit": h, "false_alarm": f,
            "balanced_accuracy_possible": [str((1+h0-f1)/2), str((1+h1-f0)/2)],
            "correct_brand": bounds(old, "correct_brand"),
            "recognition_and_correct_brand": bounds(old, "recognized_and_correct_brand"),
            "lure_attributed_to_learned_brand": bounds(new, "attributed_to_learned_brand"),
        }

    cohorts = []
    for c in data["plan"]["cohorts"]:
        pids = [pid for pid, row in assigned.items() if row[0] == c["id"]]
        cohorts.append({
            "id": c["id"], "delay_window_s": [c["delay_min_s"], c["delay_max_s"]],
            "overall": group(pids),
            "by_cell": {str(i): group([pid for pid in pids if assigned[pid][3] == i])
                        for i in range(4)},
        })
    return {
        "status": "SYNTHETIC_DESCRIPTIVE_ONLY",
        "primary_metric": "balanced_accuracy",
        "plan_sha256": canonical_digest(data["plan"]),
        "cohorts": cohorts, "policy": dict(POLICY),
        "decision": "NO_RETENTION_OR_BRAND_EFFECT_CONCLUSION",
    }


def example():
    def family(ident, pitches, onsets):
        return {"id": ident, "study": {"pitches": pitches, "onsets": onsets},
                "probe": {"pitches": [v+5 for v in pitches],
                          "onsets": [v*2+20 for v in onsets]}}
    stimuli = {"contrast": "pitch_intervals", "seed": 41, "pairs": [
        [family("m01", [61,65,63,63], [0,480,720,1440]),
         family("m02", [61,66,64,64], [0,480,720,1440])],
        [family("m03", [67,64,68,67], [0,120,480,720]),
         family("m04", [67,65,68,67], [0,120,480,720])],
    ]}
    cells = motif_plan(stimuli)["cells"]
    brands = {f"m{i:02d}": f"B{i:02d}" for i in range(1,5)}
    cohorts, outcomes = [], []
    seq = 0
    for name, low, high in (("short",600,1200), ("later",86400,93600)):
        c = {"id": name, "delay_min_s": low, "delay_max_s": high, "assignments": []}
        for i, cell in enumerate(cells):
            seq += 1
            pid = f"S{seq:04d}"
            c["assignments"].append({"id": pid, "cell": i})
            learned = [brands[f] for f in cell["study_order"]]
            trials, targets = [], 0
            for j, probe in enumerate(cell["probes"]):
                family_id = probe["id"]
                is_old = probe["expected"] == "old"
                if is_old:
                    targets += 1
                recognition = "OLD" if name == "short" or is_old and targets == 1 else "NEW"
                brand = (brands[family_id] if is_old and
                         (name == "short" and i == 0 or name == "later" and i < 2 and targets == 1)
                         else learned[0] if not is_old and name == "short" else "NONE")
                t = {"family": family_id, "state": "KNOWN", "presentations": 1,
                     "delay_s": low+j*5, "recognition": recognition, "brand": brand}
                if name == "later" and i == 3 and is_old and targets == 2:
                    t.update(state="MISSING", recognition=None, brand=None)
                trials.append(t)
            outcomes.append({"id": pid, "prior_tests": 0, "trials": trials})
        cohorts.append(c)
    return {"schema": SCHEMA, "classification": "SYNTHETIC_ONLY",
            "plan": {"primary_metric": "balanced_accuracy",
                     "design": "INDEPENDENT_DELAY_COHORTS",
                     "stimuli": stimuli, "brand_codes": brands, "cohorts": cohorts},
            "outcomes": outcomes}


def unique_keys(items):
    result = {}
    for k, v in items:
        require(k not in result, "duplicate JSON key")
        result[k] = v
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--demo", action="store_true")
    mode.add_argument("--example", action="store_true")
    mode.add_argument("--input", type=Path)
    args = parser.parse_args()
    try:
        if args.example:
            result = example()
        elif args.demo:
            result = summarize(example())
        else:
            with args.input.open("rb") as f:
                raw = f.read(4*1024*1024+1)
            require(len(raw) <= 4*1024*1024, "input exceeds local limit")
            result = summarize(json.loads(raw.decode("utf-8"), object_pairs_hook=unique_keys))
        print(json.dumps(result, indent=2, ensure_ascii=False, allow_nan=False))
        return 0
    except (OSError, ValueError, TypeError, KeyError) as exc:
        # Keep raw input and local paths out of failures.
        print(json.dumps({"status": "HOLD_INVALID_INPUT", "release_authorized": False}))
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
