#!/usr/bin/env python3
"""Synthetic voice direction review consistency; never analyze or approve audio."""
import argparse
import hashlib
import json
import re
from pathlib import Path

ARMS = ("A", "B")
CONTROL = ("performer_code", "locale", "script_revision",
           "context_revision", "capture_profile")
CRITICAL = ("semantic_accuracy", "pronunciation", "context_continuity")
RATINGS = ("naturalness", "expressive_fit")
TOKEN = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]{0,63}")
POLICY = {
    "actual_audio_verified": False,
    "actual_conditions_verified": False,
    "reviewer_authenticated": False,
    "human_listening_study": "NOT_EXECUTED",
    "rights_verified": False,
    "production_release": "NOT_AUTHORIZED",
    "automatic_selection_permitted": False,
}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def exact(value, fields, label):
    require(isinstance(value, dict) and set(value) == set(fields), label)


def token(value):
    return isinstance(value, str) and TOKEN.fullmatch(value) is not None


def binding(take, segment, rubric):
    declaration = {
        "take": {k: v for k, v in take.items() if k != "review"},
        "segment": segment, "rubric_revision": rubric,
    }
    raw = json.dumps(declaration, sort_keys=True, ensure_ascii=False,
                     separators=(",", ":"), allow_nan=False).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def validate(data):
    exact(data, ("schema", "classification", "plan", "takes"), "root fields")
    require(data["schema"] == "studio-voice-direction/1"
            and data["classification"] == "SYNTHETIC_ONLY", "synthetic only")
    plan = data["plan"]
    exact(plan, ("rubric_revision", "direction_revisions", "segments"), "plan fields")
    require(token(plan["rubric_revision"]), "rubric revision")
    directions = plan["direction_revisions"]
    exact(directions, ARMS, "two directions required")
    require(all(token(v) for v in directions.values())
            and directions["A"] != directions["B"], "distinct directions required")
    segments = {}
    require(isinstance(plan["segments"], list) and plan["segments"], "segments required")
    for s in plan["segments"]:
        exact(s, ("id", "focus_target", *CONTROL), "segment fields")
        require(all(token(v) for v in s.values()) and s["id"] not in segments
                and s["focus_target"] != "UNKNOWN", "invalid or duplicate segment")
        segments[s["id"]] = s
    takes, ids = {}, set()
    require(isinstance(data["takes"], list), "takes array required")
    for t in data["takes"]:
        exact(t, ("segment_id", "arm", "take_id", "revision",
                  "direction_revision", *CONTROL, "review"), "take fields")
        sid, arm = t["segment_id"], t["arm"]
        require(token(sid) and sid in segments and arm in ARMS,
                "unknown segment or arm")
        require(token(t["take_id"]) and token(t["revision"])
                and t["take_id"] not in ids and (sid, arm) not in takes,
                "duplicate take or segment arm")
        s = segments[sid]
        require(all(t[k] == s[k] for k in CONTROL), "comparison conditions differ")
        require(t["direction_revision"] == directions[arm], "direction revision mismatch")
        review = t["review"]
        if review is not None:
            exact(review, ("declaration_sha256", "focus_observed", *CRITICAL, *RATINGS),
                  "review fields")
            require(review["declaration_sha256"] == binding(t, s, plan["rubric_revision"]),
                    "stale review binding")
            require(all(review[k] in ("PASS", "FAIL", "HOLD") for k in CRITICAL),
                    "critical status invalid")
            focus = review["focus_observed"]
            require(focus is None or token(focus) and focus != "UNKNOWN",
                    "focus code invalid")
            for k in RATINGS:
                v = review[k]
                require(v is None or type(v) is int and 1 <= v <= 7,
                        "rating must be null or integer 1..7")
        takes[sid, arm] = t
        ids.add(t["take_id"])
    return segments, takes


def take_status(t, segment):
    if t is None:
        return {"state": "HOLD_MISSING_TAKE", "defects": [], "pending": ["take"],
                "ratings": None}
    review = t["review"]
    if review is None:
        return {"state": "HOLD_INCOMPLETE", "defects": [], "pending": ["review"],
                "ratings": None}
    defects = [k for k in CRITICAL if review[k] == "FAIL"]
    pending = [k for k in CRITICAL if review[k] == "HOLD"]
    focus = review["focus_observed"]
    if focus is None:
        pending.append("focus")
    elif focus != segment["focus_target"]:
        defects.append("focus")
    ratings = {k: review[k] for k in RATINGS}
    pending.extend(k for k in RATINGS if ratings[k] is None)
    state = ("BLOCKED_DECLARED_DEFECT" if defects else "HOLD_INCOMPLETE" if pending
             else "ELIGIBLE_FOR_HUMAN_REVIEW_ONLY")
    return {"state": state, "defects": defects, "pending": pending, "ratings": ratings}


def summarize(data):
    segments, takes = validate(data)
    details = {}
    for sid, segment in segments.items():
        details[sid] = {arm: take_status(takes.get((sid, arm)), segment) for arm in ARMS}
    variants = {}
    for arm in ARMS:
        blocked = [sid for sid, row in details.items()
                   if row[arm]["state"] == "BLOCKED_DECLARED_DEFECT"]
        pending = [sid for sid, row in details.items() if row[arm]["pending"]]
        variants[arm] = {
            "state": ("BLOCKED_DECLARED_DEFECT" if blocked else
                      "HOLD_INCOMPLETE" if pending else "ELIGIBLE_FOR_HUMAN_REVIEW_ONLY"),
            "required_segments": len(segments), "blocked_segments": blocked,
            "pending_segments": pending,
        }
    return {
        "status": "SYNTHETIC_REVIEW_CONSISTENCY_ONLY", "variants": variants,
        "segments": details, "policy": dict(POLICY), "selected_variant": None,
        "decision": "NO_AUTOMATIC_SELECTION_OR_RELEASE",
    }


def example():
    plan = {
        "rubric_revision": "rubric-r1",
        "direction_revisions": {"A": "neutral-r1", "B": "expressive-r1"},
        "segments": [],
    }
    takes = []
    for i in (1, 2):
        s = {"id": f"segment-{i}", "focus_target": "essential-condition",
             "performer_code": "synthetic-performer", "locale": "ru-RU",
             "script_revision": f"text-{i}-r1", "context_revision": "scene-r1",
             "capture_profile": "profile-r1"}
        plan["segments"].append(s)
        for arm in ARMS:
            t = {"segment_id": s["id"], "arm": arm, "take_id": f"take-{i}-{arm}",
                 "revision": "r1", "direction_revision": plan["direction_revisions"][arm],
                 **{k: s[k] for k in CONTROL}}
            t["review"] = {
                "declaration_sha256": binding(t, s, plan["rubric_revision"]),
                "semantic_accuracy": "FAIL" if i == 2 and arm == "B" else "PASS",
                "pronunciation": "PASS", "context_continuity": "PASS",
                "focus_observed": "other-focus" if i == 2 and arm == "B" else s["focus_target"],
                "naturalness": 4 if arm == "A" else 7,
                "expressive_fit": 5 if arm == "A" else 7,
            }
            takes.append(t)
    return {"schema": "studio-voice-direction/1", "classification": "SYNTHETIC_ONLY",
            "plan": plan, "takes": takes}


def unique_keys(pairs):
    out = {}
    for k, v in pairs:
        require(k not in out, "duplicate JSON key")
        out[k] = v
    return out


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--example", action="store_true")
    mode.add_argument("--input", type=Path)
    args = parser.parse_args()
    try:
        if args.example:
            result = example()
        else:
            data = json.loads(args.input.read_text(encoding="utf-8"), object_pairs_hook=unique_keys)
            result = summarize(data)
        print(json.dumps(result, indent=2, ensure_ascii=False, allow_nan=False))
        return 0
    except (OSError, ValueError, TypeError, KeyError) as exc:
        print("FAIL:", exc)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
