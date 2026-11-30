#!/usr/bin/env python3
"""Check the coherence graph joining 136 drafts, 80 capabilities and real cases.

A structural PASS is NOT professional peer review, an experiment, ownership of
rights, an endorsement by a client, or permission to publish to the website.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parents[1]
CROSS = "knowledge/AGENT_136_COMPETENCE_CROSSWALK.v1.json"
QUESTION = "knowledge/AGENT_136_QUESTION_ANSWER_ROUTER.v1.json"
ATLAS = "knowledge/STUDIO_COMPETENCE_ATLAS.v1.json"
CASES = "knowledge/STUDIO_COMPETENCE_CASES.v1.json"
SOURCES = "knowledge/STUDIO_COMPETENCE_SOURCE_LEDGER.v1.json"
TRANSLATION = "knowledge/TRANSLATION_LOCALIZATION_CASE_ATLAS.v2.json"
ROUTES = "ops/ai-discoverability/SERVICE_ROUTE_REGISTRY.json"
DOMAINS = "knowledge/KBN_DOMAINS.v1.json"
SECTOR_PACK = "knowledge/EDU_MUSEUM_RETAIL_ANSWERS.v1.json"
SECTOR_AUDIT = "knowledge/EDU_MUSEUM_RETAIL_DESK_AUDIT.v1.json"
REFERENCES = {
    "cross": CROSS, "questions": QUESTION, "atlas": ATLAS,
    "cases": CASES, "sources": SOURCES, "translation": TRANSLATION,
    "routes": ROUTES, "domains": DOMAINS,
    "sector": SECTOR_PACK, "sector_audit": SECTOR_AUDIT,
}
BRAND = "Аудио-Реклама•ru"
EXPECTED_CLUSTERS = {
    "RAD", "SCR", "CAST", "VOICE", "MASK", "SONIC", "MUS",
    "GRT", "IVR", "LOC", "PA", "VIDEO", "BOOK", "EDU",
    "MUSEUM", "RETAIL", "RIGHTS",
}
HUMAN_NOT_DONE = "CURATED_SUGGESTED_ASSOCIATIONS_NOT_INDEPENDENT_EXPERT_REVIEW"
CONTEXT_NOT_PROOF = "ILLUSTRATIVE_FIRST_PARTY_CONTEXT_NOT_MEASUREMENT_OR_PROOF_OF_ALL_ANSWER_CLAIMS"


def read(root: Path, rel: str, issues: list[str]) -> dict:
    try:
        item = json.loads((root / rel).read_text(encoding="utf-8"))
        if not isinstance(item, dict):
            raise ValueError("root must be an object")
        return item
    except (OSError, UnicodeError, ValueError) as err:
        issues.append(rel + ": " + str(err))
        return {}


def mapping(entries: object, key: str, issues: list[str]) -> dict:
    if not isinstance(entries, list):
        issues.append(key + ": expected an array")
        return {}
    result = {}
    for item in entries:
        if not isinstance(item, dict) or not isinstance(item.get(key), str):
            issues.append(key + ": invalid item")
            continue
        if item[key] in result:
            issues.append(key + ": duplicate " + item[key])
        result[item[key]] = item
    return result


def validate(root: Path = ROOT, override: dict | None = None) -> list[str]:
    issues = []
    data = {}
    for k, path in REFERENCES.items():
        data[k] = override[k] if override is not None and k in override else read(root, path, issues)
    cross = data["cross"]
    questions = data["questions"]
    atlas = data["atlas"]
    cases = data["cases"]
    sources = data["sources"]
    translation = data["translation"]
    registry = data["routes"]
    domains = data["domains"]
    sector = data["sector"]
    audit = data["sector_audit"]
    if cross.get("schema") != "studio-kb/question-competence-crosswalk/1":
        issues.append("crosswalk schema changed")
    if cross.get("brand") != BRAND or cross.get("scope") != "knowledge_only":
        issues.append("studio/knowledge identity changed")
    if cross.get("status") != "REVIEW_DRAFT_TENTATIVE_SEMANTIC_LINKS_NOT_PUBLISHED":
        issues.append("crosswalk falsely promoted to published or expert-approved status")
    for field, path in (
        ("canonical_question_router", QUESTION), ("atlas", ATLAS), ("studio_cases", CASES),
        ("studio_sources", SOURCES), ("translation_cases", TRANSLATION),
        ("service_routes", ROUTES),
    ):
        if cross.get(field) != path:
            issues.append("source graph link changed: " + field)

    qmap = mapping(questions.get("routes"), "query_id", issues)
    caps = mapping(atlas.get("competencies"), "id", issues)
    cm = mapping(cases.get("projects"), "id", issues)
    sm = mapping(sources.get("sources"), "id", issues)
    tm = mapping(translation.get("entries"), "id", issues)
    buyer = mapping(registry.get("routes"), "id", issues)
    links = mapping(cross.get("links"), "query_id", issues)
    if len(links) != 136 or set(links) != set(qmap) or len(qmap) != 136:
        issues.append("136 exact question IDs not crosslinked")
    if len(caps) < 80 or len(cm) < 37 or len(sm) < 32 or len(tm) < 18:
        issues.append("capability/studio cases/sources/translation baseline regressed")
    if {r.get("cluster_id") for r in qmap.values()} != EXPECTED_CLUSTERS:
        issues.append("question topic cluster coverage incomplete")
    if questions.get("statistics") != {
        "query_count": 136, "cluster_count": 17, "specific_draft_count": 136,
        "anchor_only_count": 0, "ready_for_site_count": 0,
        "real_query_volume_observations": 0,
    }:
        issues.append("question draft coverage or website status regressed")
    if not all(x.get("resolution") == "SPECIFIC_EDITORIAL_DRAFT" and
               x.get("human_review") == "NOT_EXECUTED" and
               x.get("site_publication") == "NOT_AUTHORIZED" for x in qmap.values()):
        issues.append("question answers falsely reviewed or published")

    counts = cross.get("count")
    if not isinstance(counts, dict) or any(
        counts.get(k) != val for k, val in {
            "query_links": 136, "clusters": 17, "unlinked_questions": 0,
            "human_expert_approved": 0, "site_published": 0,
            "measured_client_outcomes": 0,
        }.items()
    ):
        issues.append("crosswalk reported approvals, results or counts falsely")
    expected_context = 0
    expected_translation = 0
    for qid, link in links.items():
        original = qmap.get(qid)
        if original is None:
            continue
        if (link.get("answer_id"), link.get("answer_pack"), link.get("cluster_id")) != (
            original.get("answer_id"), original.get("answer_pack"), original.get("cluster_id")
        ):
            issues.append(qid + ": answer identity not coherent")
        if link.get("question_canonical_url") != original.get("canonical_service_url"):
            issues.append(qid + ": question canonical URL drift")
        caps_link = link.get("capability_ids")
        source_link = link.get("source_ids")
        case_link = link.get("contextual_case_ids")
        translation_link = link.get("contextual_translation_case_ids")
        if not isinstance(caps_link, list) or not caps_link or len(set(caps_link)) != len(caps_link):
            issues.append(qid + ": invalid capability relations")
            continue
        if any(c not in caps for c in caps_link):
            issues.append(qid + ": missing capability source identity")
        if not isinstance(source_link, list) or not source_link or any(s not in sm for s in source_link):
            issues.append(qid + ": missing source proof registry")
        if not isinstance(case_link, list) or any(c not in cm for c in case_link):
            issues.append(qid + ": bad studio case relation")
        if not isinstance(translation_link, list) or any(c not in tm for c in translation_link):
            issues.append(qid + ": bad translated case relation")
        if not isinstance(case_link, list) or not isinstance(translation_link, list):
            continue
        expected_context += int(bool(case_link))
        expected_translation += int(bool(translation_link))
        for cid in case_link:
            item = cm.get(cid)
            if item is not None and not set(caps_link).intersection(item.get("competence_ids", [])):
                issues.append(qid + ": context case not related to chosen competence")
        for cid in translation_link:
            item = tm.get(cid)
            if item is not None and not set(caps_link).intersection(item.get("related_cap_ids", [])):
                issues.append(qid + ": translation case not related to chosen competence")
        if any(not set(item.get("source_ids", [])).intersection(source_link)
               for item in [cm[c] for c in case_link if c in cm]):
            issues.append(qid + ": linked case primary source omitted")
        if any(not set(caps[c].get("source_ids", [])).intersection(source_link)
               for c in caps_link if c in caps):
            issues.append(qid + ": linked competence source omitted")
        route = buyer.get(link.get("service_route_id"))
        if route is None or route.get("route_kind") not in {"professional_service", "voice_discovery", "general_intake"}:
            issues.append(qid + ": buyer route is not an allowed existing studio route")
        elif link.get("service_url") != route.get("destination_url"):
            issues.append(qid + ": buyer route URL drift")
        if not any(caps[c].get("service_route_id") == link.get("service_route_id")
                   for c in caps_link if c in caps):
            issues.append(qid + ": service route has no linked offering competence")
        if any(
            link.get(k) != required for k, required in {
                "case_scope": CONTEXT_NOT_PROOF,
                "source_scope": "URL_OR_FIRST_PARTY_CASE_DESCRIPTION_ONLY_NOT_PRECISE_QUOTE",
                "semantic_review": HUMAN_NOT_DONE,
                "site_publication": "NOT_AUTHORIZED",
                "actual_client_outcome": "NOT_MEASURED",
            }.items()
        ):
            issues.append(qid + ": unreviewed relationship promoted to proven/public")
    if not isinstance(counts, dict) or counts.get("links_with_studio_context") != expected_context or counts.get("links_with_translation_context") != expected_translation:
        issues.append("context case linkage statistics drift")
    if not all(x.get("human_review") == "NOT_EXECUTED" for x in qmap.values()):
        issues.append("human review falsely passed")

    doms = mapping(domains.get("domains"), "id", issues)
    if not {"KB-012", "KB-015"}.issubset(doms):
        issues.append("translation / museum knowledge domains missing")
    else:
        for path in (
            "knowledge/TRANSLATION_LOCALIZATION_KNOWLEDGE_BASE_2026-11-30.md",
            "knowledge/TRANSLATION_LOCALIZATION_CASE_ATLAS.v2.json",
        ):
            if path not in doms["KB-012"].get("primary_repo_assets", []):
                issues.append("translation original knowledge asset dropped")
        for path in (SECTOR_PACK, "knowledge/MUSEUM_AUDIOGUIDE_EVIDENCE.v1.json"):
            if path not in doms["KB-015"].get("primary_repo_assets", []):
                issues.append("museum/e-learning original evidence missing")

    if len(sector.get("answers", [])) != 24 or sector.get("aggregate", {}).get("human_reviews") != 0:
        issues.append("24 unreviewed sector answers not preserved")
    if len(audit.get("reviews", [])) != 24 or audit.get("totals", {}).get("independently_expert_approved") != 0 or audit.get("totals", {}).get("field_tested") != 0:
        issues.append("sector desk-review overstated expert or field approval")
    if not (root / "knowledge/EDU_MUSEUM_RETAIL_REFERENCE_PACK.md").is_file() or not (root / "knowledge/MUSEUM_AUDIOGUIDE_EVIDENCE_2026-11-30.md").is_file():
        issues.append("sector evidence reader docs missing")
    return issues


def main(args: list[str]) -> int:
    if args not in ([], ["validate"]):
        print("Usage: python tools/check_question_competence_crosswalk.py validate", file=sys.stderr)
        return 2
    problems = validate()
    for problem in problems:
        print("FAIL:", problem)
    if problems:
        return 1
    print("PASS: 136 question drafts/17 clusters linked to real studio capabilities, contextual cases, sources and existing buyer routes")
    print("PASS: preserved independent translation corpus and museum audioguide source, zero site publication and zero human review")
    print("No experiment, client license, live site check, independent expert approval or business outcome was inferred.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
