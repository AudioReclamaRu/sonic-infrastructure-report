#!/usr/bin/env python3
"""Synthetic unaided E3 recall scoring; no audio, human data, or release."""
import argparse
import hashlib
import json
import re
from collections import Counter
from fractions import Fraction
from pathlib import Path

ARMS = ("A", "B", "C")
DEVICES = ("HEADPHONES", "SPEAKER")
FIELDS = ("product", "offer", "condition", "brand", "action", "story")
CORE = ("product", "offer", "condition")
LABELS = ("CORRECT", "WRONG", "OMITTED")
METRICS = ("offer_recall", "brand_correct", "offer_and_brand",
           "action_correct", "story_correct", "wrong_brand", "condition_wrong")
POLICY = {
    "human_experiment": "NOT_EXECUTED",
    "semantic_scoring_verified": False, "blinding_verified": False,
    "assignment_verified": False, "preregistration_verified": False,
    "actual_audio_verified": False, "commercial_effect": "NOT_MEASURED",
    "release_authorized": False,
}
TOKEN = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]{0,63}")


def require(ok, message):
    if not ok:
        raise ValueError(message)


def exact(obj, names, message):
    require(isinstance(obj, dict) and set(obj) == set(names), message)


def token(value):
    return isinstance(value, str) and TOKEN.fullmatch(value) is not None


def canonical_digest(value):
    raw = json.dumps(value, sort_keys=True, ensure_ascii=False,
                     separators=(",", ":"), allow_nan=False).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def score(row):
    ratings = row["ratings"]
    exact(ratings, ("R1", "R2"), "two coder records required")
    for record in ratings.values():
        exact(record, FIELDS, "coder field coverage")
        require(all(v in LABELS for v in record.values()), "invalid coder label")
    first, second = ratings["R1"], ratings["R2"]
    disagreements = {k for k in FIELDS if first[k] != second[k]}
    arb = row["adjudication"]
    exact(arb, disagreements, "adjudication must cover exactly disagreements")
    require(all(v in LABELS for v in arb.values()), "invalid adjudication label")
    final = {k: arb[k] if k in disagreements else first[k] for k in FIELDS}
    offer = all(final[k] == "CORRECT" for k in CORE)
    brand = final["brand"] == "CORRECT"
    return {
        "offer_recall": offer, "brand_correct": brand,
        "offer_and_brand": offer and brand,
        "action_correct": final["action"] == "CORRECT",
        "story_correct": final["story"] == "CORRECT",
        "wrong_brand": final["brand"] == "WRONG",
        "condition_wrong": final["condition"] == "WRONG",
    }, len(disagreements)


def validate(data):
    exact(data, ("schema", "classification", "plan", "outcomes"), "root fields")
    require(data["schema"] == "studio-psy/E3-recall/1"
            and data["classification"] == "SYNTHETIC_ONLY", "synthetic E3 only")
    plan = data["plan"]
    exact(plan, ("study", "design", "primary_metric", "primary_contrast",
                 "rubric_revision", "window_revision", "strata"), "plan fields")
    require(plan["study"] == "E3" and plan["design"] == "PARALLEL_SINGLE_EXPOSURE"
            and plan["primary_metric"] == "offer_recall"
            and plan["primary_contrast"] == "B_MINUS_A", "study design drift")
    require(token(plan["rubric_revision"]) and token(plan["window_revision"]),
            "invalid plan revisions")
    strata = plan["strata"]
    require(isinstance(strata, list) and bool(strata), "strata required")
    assigned, seen_strata, scenario_revisions = {}, set(), {}
    seen_cells = set()
    for stratum in strata:
        exact(stratum, ("id", "scenario", "device", "stimuli", "assignments"), "stratum fields")
        sid, scenario, device = (stratum[k] for k in ("id", "scenario", "device"))
        require(token(sid) and sid not in seen_strata and token(scenario) and device in DEVICES,
                "invalid or duplicate stratum")
        require((scenario, device) not in seen_cells, "duplicate scenario/device cell")
        seen_strata.add(sid)
        seen_cells.add((scenario, device))
        stimuli = stratum["stimuli"]
        exact(stimuli, ARMS, "three stimulus revisions required")
        require(all(token(v) for v in stimuli.values()) and len(set(stimuli.values())) == 3,
                "distinct stimulus revisions required")
        if scenario in scenario_revisions:
            require(scenario_revisions[scenario] == stimuli, "scenario stimulus revision drift")
        scenario_revisions[scenario] = stimuli
        rows = stratum["assignments"]
        require(isinstance(rows, list) and bool(rows), "assignments required")
        counts = Counter()
        for row in rows:
            exact(row, ("id", "arm"), "assignment fields")
            pid, arm = row["id"], row["arm"]
            require(isinstance(pid, str) and re.fullmatch(r"S[0-9]{4}", pid)
                    and pid not in assigned and arm in ARMS, "invalid or duplicate assignment")
            assigned[pid] = (sid, scenario, device, arm, stimuli[arm])
            counts[arm] += 1
        require(counts["A"] > 0 and counts["A"] == counts["B"] == counts["C"],
                "planned stratum arm imbalance")
    outcomes = data["outcomes"]
    require(isinstance(outcomes, list), "outcomes array required")
    observed = {}
    for row in outcomes:
        exact(row, ("id", "state", "phase", "exposure_count", "rubric_revision",
                    "window_revision", "stimulus_revision", "ratings", "adjudication"),
              "outcome fields")
        pid = row["id"]
        require(isinstance(pid, str) and pid in assigned and pid not in observed,
                "unknown or duplicate outcome identity")
        require(row["rubric_revision"] == plan["rubric_revision"]
                and row["window_revision"] == plan["window_revision"]
                and row["stimulus_revision"] == assigned[pid][4], "outcome revision mismatch")
        n = row["exposure_count"]
        require(n is None or (type(n) is int and n in (0, 1)), "exposure count invalid")
        state = row["state"]
        if state == "MISSING":
            require(row["phase"] is None and row["ratings"] is None
                    and row["adjudication"] is None, "missing outcome must not contain scores")
            observed[pid] = (None, 0)
        else:
            require(state == "KNOWN" and row["phase"] == "FREE_UNAIDED" and n == 1,
                    "known outcome requires one unaided exposure")
            observed[pid] = score(row)
    require(set(observed) == set(assigned), "every assignment requires explicit outcome or missing row")
    return assigned, observed


def bounds(positive, known, assigned):
    return Fraction(positive, assigned), Fraction(positive + assigned - known, assigned)


def summarize(data):
    assigned, observed = validate(data)

    def group(ids):
        out = {}
        for arm in ARMS:
            people = [pid for pid in ids if assigned[pid][3] == arm]
            known = [observed[pid][0] for pid in people if observed[pid][0] is not None]
            n, k = len(people), len(known)
            values = {}
            for metric in METRICS:
                y = sum(row[metric] for row in known)
                values[metric] = {
                    "positive": y, "known": k, "assigned": n,
                    "possible_rate": [str(v) for v in bounds(y, k, n)],
                }
            out[arm] = {"assigned": n, "known": k, "missing": n-k,
                        "coder_field_disagreements": sum(observed[pid][1] for pid in people),
                        "metrics": values}
        contrasts = {}
        for left, right in (("B", "A"), ("C", "A"), ("B", "C")):
            contrasts[left + "_MINUS_" + right] = {}
            for metric in METRICS:
                x = out[left]["metrics"][metric]["possible_rate"]
                y = out[right]["metrics"][metric]["possible_rate"]
                lo, hi = Fraction(x[0])-Fraction(y[1]), Fraction(x[1])-Fraction(y[0])
                contrasts[left + "_MINUS_" + right][metric] = [str(lo), str(hi)]
        return {"arms": out, "possible_differences": contrasts}

    all_ids = list(assigned)
    total = group(all_ids)
    primary = total["possible_differences"]["B_MINUS_A"]
    return {
        "status": "SYNTHETIC_DESCRIPTIVE_ONLY",
        "plan_sha256": canonical_digest(data["plan"]),
        "primary_metric": "offer_recall", "primary_contrast": "B_MINUS_A",
        "overall": total,
        "by_stratum": {s: group([p for p in all_ids if assigned[p][0] == s])
                       for s in dict.fromkeys(v[0] for v in assigned.values())},
        "offer_gain_joint_loss_counterexample": (
            Fraction(primary["offer_recall"][0]) > 0
            and Fraction(primary["offer_and_brand"][1]) < 0),
        "policy": dict(POLICY),
        "decision": "NO_PRODUCT_OR_HUMAN_EFFECT_CONCLUSION",
    }


def unique_keys(pairs):
    out = {}
    for k, v in pairs:
        require(k not in out, "duplicate JSON key")
        out[k] = v
    return out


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
