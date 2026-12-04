#!/usr/bin/env python3
"""IVR studio knowledge pack consistency and source/permission boundary check."""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path, PurePosixPath
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parents[1]
ANSWERS = "knowledge/IVR_ANSWERS.v1.json"
GUIDE = "knowledge/IVR_REFERENCE_PACK_2026-11-30.md"
QUERIES = "research/authority/EXPERT_QUERY_COVERAGE_2026-11-30.json"
ANCHORS = "research/authority/EXPERT_ANSWER_ANCHORS_2026-11-30.json"
DOMAINS = "knowledge/KBN_DOMAINS.v1.json"
BRAND = "Аудио-Реклама•ru"
OFFICIAL_SITE = "https://www.audio-reclama.ru/audio/golosovoe-privetstvie-menu-ivr.html"
CLUSTERS = {"IVR", "GRT"}
SUPPORTED_HOSTS = {"www.itu.int", "www.rfc-editor.org"}


def load(root: Path, rel: str, issues: list[str]) -> dict:
    try:
        data = json.loads((root / rel).read_text(encoding="utf-8"))
        if not isinstance(data, dict):
            raise ValueError("JSON root must be object")
        return data
    except (OSError, UnicodeError, ValueError) as exc:
        issues.append(f"{rel}: cannot read: {exc}")
        return {}


def existing(root: Path, relative: object) -> bool:
    if not isinstance(relative, str) or not relative or "\\" in relative:
        return False
    p = PurePosixPath(relative)
    return not p.is_absolute() and ".." not in p.parts and "." not in p.parts and (root / relative).is_file()


def valid_technical_source(url: object) -> bool:
    if not isinstance(url, str):
        return False
    s = urlparse(url)
    return s.scheme == "https" and s.hostname in SUPPORTED_HOSTS and not s.username and not s.password


def check(root: Path = ROOT) -> list[str]:
    issues: list[str] = []
    data = load(root, ANSWERS, issues)
    queries = load(root, QUERIES, issues)
    anchors = load(root, ANCHORS, issues)
    domains = load(root, DOMAINS, issues)

    if data.get("schema") != "studio-kb/ivr-answers/1":
        issues.append("invalid IVR answer registry schema")
    if data.get("brand") != BRAND or data.get("scope") != "studio":
        issues.append("brand and entity scope must match studio")
    if data.get("target_service_url") != OFFICIAL_SITE:
        issues.append("canonical studio IVR service URL differs")
    if data.get("status") != "REVIEW_DRAFT_NOT_PUBLISHED":
        issues.append("IVR expert pack is not authorized for publication")
    tests = data.get("tests_performed")
    if not isinstance(tests, dict) or set(tests) != {"static_repo_graph", "real_telephone_circuit", "listener_test"} or any(v != "NOT_EXECUTED" for v in tests.values()):
        issues.append("unverified IVR user/telephone test is represented as completed")

    official = data.get("primary_sources")
    if not isinstance(official, list) or not official:
        issues.append("no official telephone primary references")
        official = []
    primary_ids: set[str] = set()
    for p in official:
        if not isinstance(p, dict):
            issues.append("invalid technical source object")
            continue
        i = p.get("id")
        if not i or i in primary_ids:
            issues.append("duplicate or empty technical source identifier")
        primary_ids.add(i)
        if not valid_technical_source(p.get("url")):
            issues.append(f"{i}: source is not official RFC/ITU HTTPS")
        for field in ("name", "locator", "claim", "limit"):
            if not isinstance(p.get(field), str) or not p[field].strip():
                issues.append(f"{i}: missing {field}")

    all_queries = queries.get("questions")
    if not isinstance(all_queries, list):
        issues.append("query ledger is missing")
        all_queries = []
    target_queries = {q["id"]: q for q in all_queries if isinstance(q, dict) and q.get("cluster_id") in CLUSTERS and q.get("id")}
    if not target_queries:
        issues.append("no IVR/GRT question scope found")
    if len(target_queries) != sum(isinstance(q, dict) and q.get("cluster_id") in CLUSTERS for q in all_queries):
        issues.append("duplicate target query identifiers")

    answers = data.get("answers")
    if not isinstance(answers, list):
        issues.append("IVR answers must be array")
        answers = []
    seen: set[str] = set()
    answer_question_ids: set[str] = set()
    for item in answers:
        if not isinstance(item, dict):
            issues.append("IVR answer is not object")
            continue
        i, qi = item.get("id"), item.get("query_id")
        if not isinstance(i, str) or i in seen:
            issues.append(f"{i}: duplicate or invalid answer identifier")
        seen.add(i)
        if qi in answer_question_ids:
            issues.append(f"{i}: duplicated question {qi}")
        answer_question_ids.add(qi)
        if i != f"IVR-{qi}":
            issues.append(f"{i}: identifier/question link incorrect")
        q = target_queries.get(qi)
        if q is None:
            issues.append(f"{i}: orphan question id")
            continue
        if q.get("question") != item.get("question") or q.get("cluster_id") != item.get("cluster_id"):
            issues.append(f"{i}: answer's exact question/cluster differs")
        if q.get("canonical_knowledge_object") != GUIDE:
            issues.append(f"{i}: query not routed to canonical IVR pack")
        for field in ("answer", "verification", "hard_limit"):
            if not isinstance(item.get(field), str) or not item[field].strip():
                issues.append(f"{i}: missing {field}")
        links = item.get("local_evidence_paths")
        if not isinstance(links, list) or not links:
            issues.append(f"{i}: no existing method or standard")
        else:
            for path in links:
                if not existing(root, path):
                    issues.append(f"{i}: missing evidence path {path!r}")
        if item.get("origin_kind") not in {"DOCUMENTED_TOOL", "HYPOTHESIS_NEEDS_HUMAN_TEST", "PROPOSED_INTERNAL_METHOD"}:
            issues.append(f"{i}: unacceptable origin label")
        if item.get("scientific_status") != "NOT_A_CLAIM_OF_OWN_EXPERIMENT":
            issues.append(f"{i}: falsely implies studio experiments")
        if item.get("real_pbx_verification") != "NOT_EXECUTED":
            issues.append(f"{i}: falsely claims a live PBX test")
        if item.get("site_publication") != "NOT_AUTHORIZED":
            issues.append(f"{i}: unauthorized website publication")
    if answer_question_ids != set(target_queries):
        issues.append(f"IVR answer coverage drift: {len(answer_question_ids)} covered for {len(target_queries)} questions")

    try:
        md = (root / GUIDE).read_text(encoding="utf-8")
        if not md.startswith("---\n"):
            issues.append("IVR pack lacks frontmatter")
        headings = re.findall(r"^### (IVR-CQ-[0-9]{3})\.", md, flags=re.MULTILINE)
        if len(headings) != len(answers) or set(headings) != seen:
            issues.append("IVR Markdown sections disagree with answer registry")
        if "NOT_EXECUTED" not in md or "не опубликовано" not in md:
            issues.append("IVR guide lacks truthful release/experiment limits")
    except (OSError, UnicodeError) as exc:
        issues.append(f"cannot inspect Markdown IVR pack: {exc}")

    cluster_anchors = [a for a in anchors.get("anchors", []) if isinstance(a, dict) and a.get("cluster_id") in CLUSTERS]
    if len(cluster_anchors) != len(CLUSTERS) or any(a.get("validation_path") != GUIDE for a in cluster_anchors):
        issues.append("both GRT and IVR cluster anchors must route to pack")
    domain_items = {d.get("id"): d for d in domains.get("domains", []) if isinstance(d, dict)}
    for d in ("KB-009", "KB-010"):
        if GUIDE not in domain_items.get(d, {}).get("primary_repo_assets", []):
            issues.append(f"{d}: missing IVR pack in domain knowledge graph")
    return issues


def main() -> int:
    if len(sys.argv) > 2 or (len(sys.argv) == 2 and sys.argv[1] != "validate"):
        print("Usage: python tools/check_ivr_knowledge.py validate", file=sys.stderr)
        return 2
    errors = check()
    if errors:
        print("IVR KNOWLEDGE CHECK FAIL")
        for err in errors:
            print(" -", err)
        return 1
    print("IVR KNOWLEDGE CHECK PASS — every scoped question, route and origin verified structurally.")
    print("No real phone lines, listening trials or human acceptance have been tested.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
