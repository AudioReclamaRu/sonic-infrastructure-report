#!/usr/bin/env python3
"""Structural integrity of PUB-128; never certifies research or publication."""
import json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PLAN = "research/industry-authority/data/authority_content_plan.v2.json"
OLD = "research/industry-authority/data/authority_content_plan.v1.json"
DEDUP = "research/industry-authority/data/authority_topic_dedup.v1.json"
ATLAS = "knowledge/STUDIO_COMPETENCE_ATLAS.v1.json"
GATES = {"SYNTHESIS", "GUIDE", "CALCULATION", "DEMO", "CASE", "LISTENING", "FIELD", "USABILITY"}


def load(root, p):
    return json.loads((root / p).read_text(encoding="utf-8"))


def validate(root=ROOT, plan=None):
    p = load(root, PLAN) if plan is None else plan
    old = load(root, OLD)
    dedup = {x["id"]: x for x in load(root, DEDUP)["items"]}
    caps = {x["id"] for x in load(root, ATLAS)["competencies"]}
    errors = []
    items = p["items"]
    expected = ["SC-%03d" % n for n in range(1, 129)]
    if [x["id"] for x in items] != expected:
        errors.append("128 ordered unique SC IDs required")
    if p.get("schema") != "studio/source-criterion-publication-plan/2" or p.get("supersedes_for_planning") != OLD or p.get("preserve_dedup") != DEDUP or p.get("canonical_execution_queue") != "ops/ai-discoverability/WORK_QUEUE.json":
        errors.append("canonical plan/queue linkage")
    if Counter(x["product"] for x in items) != {"STUDIO": 112, "AUDIO_PLUS": 16}:
        errors.append("product distribution")
    if Counter(x["cycle"] for x in items) != {i: 8 for i in range(1, 17)}:
        errors.append("cycle distribution")
    if Counter(x["legacy_id"] for x in items if x["legacy_id"]) != Counter(x["id"] for x in old["items"]):
        errors.append("legacy mapping")
    if {c for x in items for c in x["capability_ids"]} != caps:
        errors.append("capability coverage")
    if len({x["title"] for x in items}) != 128:
        errors.append("duplicate title")
    ids = set(expected)
    trace = p["source_coverage"]
    dids = {"D%02d" % n for n in range(1, 22)}
    if len(trace) != 21 or {d["id"] for d in trace} != dids:
        errors.append("source coverage baseline")
    coverage = {}
    for d in trace:
        if not d["publication_ids"] or len(set(d["publication_ids"])) != len(d["publication_ids"]) or set(d["publication_ids"]) - ids or not d["decision"].strip():
            errors.append("invalid source trace " + d["id"])
        coverage[d["id"]] = set(d["publication_ids"])
    by_id = {x["id"]: x for x in items}
    for n, x in enumerate(items, 1):
        ident = x["id"]
        if x["cycle"] != (n - 1) // 8 + 1 or x["product"] != ("AUDIO_PLUS" if n % 8 == 0 else "STUDIO"):
            errors.append("cycle/product slot " + ident)
        if x["planning_state"] != "PLANNED_NOT_RELEASE_ATTESTATION" or x["gate"] not in GATES:
            errors.append("planning/gate state " + ident)
        if not all(x[k].strip() for k in ("title", "deliverable", "world_reference_targets", "preferred_surface")) or not x["capability_ids"] or not x["existing_refs"]:
            errors.append("empty work specification " + ident)
        for ref in x["existing_refs"]:
            path = Path(ref)
            if path.is_absolute() or ".." in path.parts or not (root / path).is_file():
                errors.append("missing/unsafe ref " + ident + ": " + ref)
        if set(x["dependencies"]) - ids or ident in x["dependencies"]:
            errors.append("invalid dependency " + ident)
        if set(x["research_trace"]) != {d for d, linked in coverage.items() if ident in linked}:
            errors.append("source trace reciprocity " + ident)
        legacy = x["legacy_id"]
        if legacy:
            old_d = dedup.get(legacy)
            if old_d is None or x["legacy_disposition"] != old_d["disposition"] or x["legacy_route_authorization"] != old_d["route_authorization"] or not set(old_d["existing_repo_paths"]).issubset(x["existing_refs"]):
                errors.append("legacy restriction lost " + ident)
        elif x["legacy_disposition"] is not None or x["legacy_route_authorization"] is not None:
            errors.append("invented legacy mapping " + ident)
    active, done = set(), set()

    def visit(i):
        if i in active:
            errors.append("dependency cycle " + i)
            return
        if i in done or i not in by_id:
            return
        active.add(i)
        for j in by_id[i]["dependencies"]:
            visit(j)
        active.remove(i)
        done.add(i)

    for i in by_id:
        visit(i)
    for path in (p["contract"], p["canonical_execution_queue"]):
        if not (root / path).is_file():
            errors.append("missing contract/queue " + path)
    return errors


if __name__ == "__main__":
    errors = validate()
    for e in errors:
        print(e)
    print("PUB-128 structural integrity:", "FAIL" if errors else "PASS; research and publication NOT VERIFIED")
    raise SystemExit(bool(errors))
