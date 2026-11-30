#!/usr/bin/env python3
"""Check that buyer Q&A claims never overrun psychoacoustic evidence boundaries.

No web publication or independent scientific expert sign-off is implied.
"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BRIDGE = "knowledge/PSYCHOACOUSTICS_BUYER_QUERY_SAFETY_BRIDGE.v1.json"
QUESTION_ROUTER = "knowledge/AGENT_136_QUESTION_ANSWER_ROUTER.v1.json"
CLAIMS = "research/psychoacoustics/data/psychoacoustics_claims.v1.json"
AUDIT = "research/psychoacoustics/data/psychoacoustics_source_claim_audit.v1.json"
PRIORITY = "research/psychoacoustics/data/psychoacoustics_priority_source_review.v1.json"
EXPECTED_CQ = {
    "CQ-017", "CQ-033", "CQ-034", "CQ-035", "CQ-036", "CQ-037", "CQ-038", "CQ-039",
    "CQ-040", "CQ-044", "CQ-047", "CQ-048", "CQ-082", "CQ-121", "CQ-122", "CQ-124",
}
BLOCKED = {"PSY-P18", "PSY-P19", "PSY-P20", "PSY-P21", "PSY-P23"}
REQUIRED_CAUTION = {
    "CQ-036": "MYTH_CORRECTION_ONLY",
    "CQ-037": "MYTH_CORRECTION_ONLY",
    "CQ-039": "MYTH_CORRECTION_ONLY",
    "CQ-040": "MYTH_CORRECTION_ONLY",
    "CQ-047": "ANALOGY_NO_TRANSFER",
    "CQ-122": "ANALOGY_NO_TRANSFER",
}
TYPES = {"BACKGROUND_METHOD", "QUOTED_SCOPE_ONLY", "MYTH_CORRECTION_ONLY", "ANALOGY_NO_TRANSFER"}


def read_sources(root: Path = ROOT):
    return {
        "bridge": json.loads((root / BRIDGE).read_text(encoding="utf-8")),
        "router": json.loads((root / QUESTION_ROUTER).read_text(encoding="utf-8")),
        "claims": json.loads((root / CLAIMS).read_text(encoding="utf-8")),
        "audit": json.loads((root / AUDIT).read_text(encoding="utf-8")),
        "priority": json.loads((root / PRIORITY).read_text(encoding="utf-8")),
    }


def validate(root: Path = ROOT, sources=None) -> list[str]:
    d = read_sources(root) if sources is None else sources
    bridge, original, claims, audit, priority = (
        d["bridge"], d["router"], d["claims"], d["audit"], d["priority"]
    )
    issues = []
    original_routes = {r["query_id"]: r for r in original.get("routes", [])}
    original_claims = {c["id"]: c for c in claims.get("claims", [])}
    audit_claims = {c["claim_id"]: c for c in audit.get("claims", [])}
    review_claims = {c["claim_id"]: c for c in priority.get("records", [])}
    items = bridge.get("routes", [])
    ids = [r.get("query_id") for r in items]
    if len(original_routes) != 136 or original.get("statistics", {}).get("specific_draft_count") != 136:
        issues.append("136 canonical source answers must be present")
    if len(items) != 16 or len(set(ids)) != 16 or set(ids) != EXPECTED_CQ:
        issues.append("exact 16 distinct source-matched psychoacoustic CQ routes required")
    if set(bridge.get("blocked_claim_ids_for_public_buyer_routing", [])) != BLOCKED:
        issues.append("five unsafe/manipulative claim IDs must remain blocked")
    used_claims = set()
    seen_clusters = {}
    for item in items:
        qid = item.get("query_id")
        if qid not in original_routes:
            issues.append(f"{qid}: unknown original question")
            continue
        original_item = original_routes[qid]
        for field, expected in {
            "cluster_id": original_item.get("cluster_id"),
            "buyer_question": original_item.get("question"),
            "existing_answer_id": original_item.get("answer_id"),
            "existing_answer_pack": original_item.get("answer_pack"),
            "existing_service_route": original_item.get("canonical_service_url"),
        }.items():
            if item.get(field) != expected:
                issues.append(f"{qid}: original answer, service or question drift: {field}")
        support = item.get("support_type")
        if support not in TYPES or (qid in REQUIRED_CAUTION and support != REQUIRED_CAUTION[qid]):
            issues.append(f"{qid}: restricted evidence must not be presented as direct proof")
        if item.get("editorial_status") != "RESEARCH_DRAFT" or item.get("human_review") != "NOT_EXECUTED" or item.get("site_publication") != "NOT_AUTHORIZED" or item.get("query_volume") != "NOT_MEASURED":
            issues.append(f"{qid}: unsafe publication/review/search frequency promotion")
        for field in ("allowed_answer_boundary", "prohibited_inference", "additional_verification_needed"):
            if not isinstance(item.get(field), str) or len(item[field]) < 60:
                issues.append(f"{qid}: missing evidence/application boundary: {field}")
        references = item.get("claim_refs", [])
        claim_ids = [x.get("claim_id") for x in references]
        if not claim_ids or len(claim_ids) != len(set(claim_ids)):
            issues.append(f"{qid}: empty or duplicate claim references")
        seen_clusters[qid] = item.get("cluster_id")
        for ref in references:
            key = ref.get("claim_id")
            if key not in original_claims or key not in audit_claims:
                issues.append(f"{qid}: unknown psychoacoustic claim reference {key}")
                continue
            used_claims.add(key)
            source = original_claims[key]
            audited = audit_claims[key]
            expected_access = review_claims[key]["access_level"] if key in review_claims else "SOURCE_LEDGER_METADATA_ONLY"
            for field, expected in {
                "evidence_grade": source.get("evidence"),
                "primary_source_url": source.get("sources", [None])[0],
                "source_type": expected_access,
                "safety_policy": audited.get("commercial_policy"),
            }.items():
                if ref.get(field) != expected:
                    issues.append(f"{qid}/{key}: source grade/link/scope drift: {field}")
            if key in BLOCKED:
                issues.append(f"{qid}/{key}: unsafe claim routed to buyer answer")
        if qid in {"CQ-047", "CQ-122"}:
            combined = (item.get("allowed_answer_boundary", "") + item.get("prohibited_inference", "")).lower()
            if "клинич" not in combined or "нельзя" not in combined:
                issues.append(f"{qid}: medical alarm study must remain non-transferable analogy")
        if qid == "CQ-121":
            combined = item.get("prohibited_inference", "").lower()
            if "spl" not in combined and "sti" not in combined:
                issues.append("CQ-121: onsite acoustic vs studio file guard dropped")
    summary = bridge.get("counts", {})
    by_cluster = {}
    for cluster in seen_clusters.values():
        by_cluster[cluster] = by_cluster.get(cluster, 0) + 1
    if summary.get("router_questions_total") != 136 or summary.get("psy_relevant_buyer_queries") != 16:
        issues.append("false scope for number of supported buyer routes")
    if summary.get("linked_distinct_claims") != len(used_claims) or summary.get("linked_clusters") != by_cluster:
        issues.append("scientific coverage calculation differs from routes")
    if summary.get("standalone_new_web_pages") != 0 or summary.get("expert_reviewer_signoffs") != 0:
        issues.append("cannot invent a published web page or expert approval")
    if bridge.get("scope") != "knowledge_only_no_new_seo_pages" or bridge.get("official_site") != "https://www.audio-reclama.ru":
        issues.append("website/naming rule violated")
    return issues


def main():
    import sys
    if sys.argv[1:] not in ([], ["validate"]):
        raise SystemExit("usage: python tools/check_psy_buyer_query_bridge.py validate")
    issues = validate()
    if issues:
        print("\n".join(f"FAIL: {issue}" for issue in issues))
        raise SystemExit(1)
    print("PASS 16 buyer routes across 5 clusters, bounded psychoacoustic claims and 5 prohibited client application themes")


if __name__ == "__main__":
    main()
