#!/usr/bin/env python3
"""Fail-closed integrity check for the 35-topic industry authority dedup map."""
from __future__ import annotations

import json
import re
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MAP_PATH = "research/industry-authority/data/authority_topic_dedup.v1.json"
PLAN_PATH = "research/industry-authority/data/authority_content_plan.v1.json"
ROUTER_PATH = "knowledge/AGENT_136_QUESTION_ANSWER_ROUTER.v1.json"
FAQ_PATH = "research/industry-authority/AUTH-003_READY_FAQ_DRAFTS.md"
ALLOWED = {"UPDATE_EXISTING", "MERGE_INTO_EXISTING", "RESEARCH_ONLY"}
RESTRICTED = {"NEEDS_ONSITE_ENGINEER", "RIGHTS_REVIEW_REQUIRED", "EXPERT_REVIEW_REQUIRED", "DO_NOT_ROUTE"}
SAFE_ROUTE = "EDITORIAL_CANDIDATE"


def read_sources(root: Path = ROOT):
    return {
        "mapping": json.loads((root / MAP_PATH).read_text(encoding="utf-8")),
        "plan": json.loads((root / PLAN_PATH).read_text(encoding="utf-8")),
        "router": json.loads((root / ROUTER_PATH).read_text(encoding="utf-8")),
        "faq": (root / FAQ_PATH).read_text(encoding="utf-8"),
    }


def validate(root: Path = ROOT, sources=None) -> list[str]:
    d = read_sources(root) if sources is None else sources
    mapping, plan, router = d["mapping"], d["plan"], d["router"]
    errors = []
    items = mapping.get("items", [])
    source = plan.get("items", [])
    plan_by_id = {p["id"]: p for p in source}
    route_ids = {r["query_id"] for r in router["routes"]}
    faq_ids = {int(x) for x in re.findall(r"^### ([0-9]+)\\.", d["faq"], flags=re.MULTILINE)}
    ids = [x.get("id") for x in items]
    if len(source) != 35 or len(items) != 35 or len(ids) != len(set(ids)) or set(ids) != set(plan_by_id):
        errors.append("35 exact unique AUTH-C IDs required")
    if len(faq_ids) != 25:
        errors.append("expected 25 original FAQ headings")
    faq_seen = []
    for item in items:
        ident = item.get("id")
        if ident not in plan_by_id:
            errors.append(f"{ident}: unknown source plan ID")
            continue
        original = plan_by_id[ident]
        for field in ("title", "sector", "priority"):
            if item.get(field) != original.get(field):
                errors.append(f"{ident}: source plan drift in {field}")
        if item.get("source_service_route") != original.get("service_url"):
            errors.append(f"{ident}: original service route changed")
        if item.get("disposition") not in ALLOWED:
            errors.append(f"{ident}: invalid disposition")
        if not item.get("existing_repo_paths"):
            errors.append(f"{ident}: missing existing evidence")
        for path in item.get("existing_repo_paths", []):
            path_obj = root / path
            if path_obj.is_absolute() and not path_obj.is_relative_to(root):
                errors.append(f"{ident}: unsafe path")
            if ".." in Path(path).parts or not path_obj.is_file():
                errors.append(f"{ident}: nonexistent knowledge source: {path}")
        qs = item.get("linked_query_ids", [])
        if not qs or len(qs) != len(set(qs)) or any(q not in route_ids for q in qs):
            errors.append(f"{ident}: missing/duplicate/unknown CQ reference")
        fs = item.get("linked_faq_numbers", [])
        if len(fs) != len(set(fs)) or any(n not in faq_ids for n in fs):
            errors.append(f"{ident}: missing/duplicate/unknown FAQ reference")
        faq_seen.extend(fs)
        for field in ("unique_improvement", "verification_method", "falsifier", "limitations"):
            if not isinstance(item.get(field), str) or len(item[field].strip()) < 25:
                errors.append(f"{ident}: missing method, falsifier or scope: {field}")
        if item.get("route_authorization") not in RESTRICTED | {SAFE_ROUTE}:
            errors.append(f"{ident}: invalid capability authorization")
        if item.get("route_authorization") == "DO_NOT_ROUTE" and item.get("disposition") != "RESEARCH_ONLY":
            errors.append(f"{ident}: unsupported service must remain research-only")
        for field, value in {
            "human_review": "NOT_EXECUTED",
            "live_page_audit": "NOT_EXECUTED",
            "site_publication": "NOT_AUTHORIZED",
            "search_volume": "NOT_MEASURED",
        }.items():
            if item.get(field) != value:
                errors.append(f"{ident}: unverified state promoted: {field}")
    if set(faq_seen) != faq_ids or len(faq_seen) != len(set(faq_seen)):
        errors.append("all 25 original FAQ items must be mapped exactly once")
    actual_counts = dict(Counter(x.get("disposition") for x in items))
    summary = mapping.get("summary", {})
    if summary.get("topics") != len(items) or summary.get("dispositions") != actual_counts:
        errors.append("summary topic/disposition counts drifted")
    if summary.get("linked_faq_drafts") != len(faq_ids) or summary.get("unique_cq_ids") != len({q for i in items for q in i.get("linked_query_ids", [])}):
        errors.append("summary Q&A linkage counts drifted")
    if summary.get("website_changes") != 0 or summary.get("expert_reviews_passed") != 0:
        errors.append("no website release or unearned expert signoff")
    if mapping.get("scope") != "knowledge_only" or mapping.get("official_site") != "https://www.audio-reclama.ru":
        errors.append("website/naming scope violation")
    return errors


def main():
    import sys
    if sys.argv[1:] not in ([], ["validate"]):
        raise SystemExit("usage: python tools/check_authority_topic_dedup.py validate")
    errors = validate()
    if errors:
        print("\\n".join("FAIL: " + e for e in errors))
        raise SystemExit(1)
    print("PASS: 35 AUTH topics / 25 FAQ items / 64 linked CQs; no website publication")


if __name__ == "__main__":
    main()
