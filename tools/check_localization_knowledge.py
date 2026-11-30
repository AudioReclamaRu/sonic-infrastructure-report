#!/usr/bin/env python3
"""Localization and passenger-announcement knowledge graph validation.

This is a structural and provenance guard, NOT a translation quality certificate,
STI measurement, real PA playback, copyright permission or website release.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path, PurePosixPath
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parents[1]
ANSWERS = "knowledge/LOCALIZATION_PA_ANSWERS.v1.json"
GUIDE = "knowledge/LOCALIZATION_PA_REFERENCE_PACK.md"
QUERIES = "research/authority/EXPERT_QUERY_COVERAGE_2026-11-30.json"
ANCHORS = "research/authority/EXPERT_ANSWER_ANCHORS_2026-11-30.json"
DOMAINS = "knowledge/KBN_DOMAINS.v1.json"
CLUSTERS = {"LOC", "PA"}
OFFICIAL_HOSTS = {"www.iso.org", "www.rfc-editor.org", "webstore.iec.ch"}


def load(root: Path, rel: str, issues: list[str]) -> dict:
    try:
        o = json.loads((root / rel).read_text(encoding="utf-8"))
        if not isinstance(o, dict):
            raise ValueError("JSON root must be object")
        return o
    except (OSError, UnicodeError, ValueError) as exc:
        issues.append(f"{rel}: {exc}")
        return {}


def existing(root: Path, value: object) -> bool:
    if not isinstance(value, str) or not value or "\\" in value:
        return False
    p = PurePosixPath(value)
    return not p.is_absolute() and ".." not in p.parts and "." not in p.parts and (root / value).is_file()


def valid_source(value: object) -> bool:
    if not isinstance(value, str):
        return False
    u = urlparse(value)
    return u.scheme == "https" and u.hostname in OFFICIAL_HOSTS and not u.username and not u.password


def check(root: Path = ROOT) -> list[str]:
    issues: list[str] = []
    data = load(root, ANSWERS, issues)
    queries = load(root, QUERIES, issues)
    anchors = load(root, ANCHORS, issues)
    domains = load(root, DOMAINS, issues)

    if data.get("schema") != "studio-kb/localization-pa/1":
        issues.append("invalid locale/PA schema")
    if data.get("brand") != "Аудио-Реклама•ru" or data.get("scope") != "studio":
        issues.append("incorrect company or product scope")
    if data.get("status") != "REVIEW_DRAFT_NOT_PUBLISHED" or data.get("publication_gate") != "HOLD_FOR_COMBINED_SITE_RELEASE_AND_EXTERNAL_COMPARATOR":
        issues.append("publication not authorized")
    flags = data.get("tests_performed")
    if not isinstance(flags, dict) or set(flags) != {"actual_multilingual_recording", "live_passenger_announcement", "user_listening_test"} or any(v != "NOT_EXECUTED" for v in flags.values()):
        issues.append("real testing must remain NOT_EXECUTED")

    sources = data.get("official_sources")
    if not isinstance(sources, list) or not sources:
        issues.append("missing official sources")
        sources = []
    unique_sources: set[str] = set()
    for source in sources:
        if not isinstance(source, dict):
            issues.append("invalid source item")
            continue
        i = source.get("id")
        if not isinstance(i, str) or not i or i in unique_sources:
            issues.append("duplicate source ID")
        unique_sources.add(i)
        if not valid_source(source.get("url")):
            issues.append(f"{i}: source URL is not accepted institutional primary source")
        for field in ("title", "locator", "supported_claim", "limit"):
            if not isinstance(source.get(field), str) or not source[field].strip():
                issues.append(f"{i}: missing {field}")

    qlist = queries.get("questions")
    if not isinstance(qlist, list):
        issues.append("query ledger missing")
        qlist = []
    target = {q["id"]: q for q in qlist if isinstance(q, dict) and q.get("cluster_id") in CLUSTERS and q.get("id")}
    if len(target) != sum(isinstance(q, dict) and q.get("cluster_id") in CLUSTERS for q in qlist):
        issues.append("duplicate query IDs")
    if not target:
        issues.append("no locale/PA queries found")

    answers = data.get("answers")
    if not isinstance(answers, list):
        issues.append("answers should be array")
        answers = []
    seen: set[str] = set()
    covered: set[str] = set()
    for a in answers:
        if not isinstance(a, dict):
            issues.append("answer object missing")
            continue
        i, qi = a.get("id"), a.get("question_id")
        if i in seen or not isinstance(i, str):
            issues.append("duplicate/invalid answer ID")
        seen.add(i)
        if qi in covered:
            issues.append(f"{qi}: duplicate question")
        covered.add(qi)
        if i != f"LPA-{qi}":
            issues.append(f"{i}: answer ID does not match question")
        q = target.get(qi)
        if not q:
            issues.append(f"{i}: orphan question")
            continue
        if a.get("question") != q.get("question") or a.get("cluster_id") != q.get("cluster_id"):
            issues.append(f"{i}: question text/cluster drift")
        if q.get("canonical_knowledge_object") != GUIDE:
            issues.append(f"{i}: canonical route not linked to pack")
        for f in ("answer", "verification", "scope_limit"):
            if not isinstance(a.get(f), str) or not a[f].strip():
                issues.append(f"{i}: missing field {f}")
        refs = a.get("repository_sources")
        if not isinstance(refs, list) or not refs:
            issues.append(f"{i}: missing repository provenance")
        else:
            for path in refs:
                if not existing(root, path):
                    issues.append(f"{i}: broken local source {path!r}")
        if a.get("source_kind") not in {"OFFICIAL_METHOD_WITH_LIMITS", "INTERNAL_PROPOSED_METHOD"}:
            issues.append(f"{i}: unsupported scientific/operational origin")
        if a.get("human_approval") != "NOT_EXECUTED" or a.get("right_to_publish") != "NOT_AUTHORIZED":
            issues.append(f"{i}: unverified approval or unauthorized site release")
    if covered != set(target):
        issues.append(f"coverage drift: {len(covered)} answers, {len(target)} scoped questions")

    try:
        md = (root / GUIDE).read_text(encoding="utf-8")
        ids = re.findall(r"^### (LPA-CQ-[0-9]{3})\.", md, flags=re.MULTILINE)
        if not md.startswith("---\n") or len(ids) != len(answers) or set(ids) != seen:
            issues.append("Markdown/JSON answer mismatch")
        if "NOT_EXECUTED" not in md and "не доказательство завершённых экспериментов" not in md:
            issues.append("Markdown lacks truthful testing caveat")
    except (OSError, UnicodeError):
        issues.append("pack Markdown missing")
    a_list = [a for a in anchors.get("anchors", []) if isinstance(a, dict) and a.get("cluster_id") in CLUSTERS]
    if len(a_list) != len(CLUSTERS) or any(a.get("validation_path") != GUIDE for a in a_list):
        issues.append("both cluster anchors must route to locale/PA pack")
    d = {x.get("id"): x for x in domains.get("domains", []) if isinstance(x, dict)}
    for id_ in ("KB-011", "KB-012"):
        if GUIDE not in d.get(id_, {}).get("primary_repo_assets", []):
            issues.append(f"{id_}: lost domain edge")
    return issues


def main() -> int:
    if len(sys.argv) > 2 or (len(sys.argv) == 2 and sys.argv[1] != "validate"):
        print("Usage: python tools/check_localization_knowledge.py validate", file=sys.stderr)
        return 2
    errors = check()
    for e in errors:
        print("FAIL:", e)
    if errors:
        return 1
    print("LOCALIZATION/PA KNOWLEDGE PASS — 16 scoped routes, source and status structure.")
    print("Not a legal review, translation QC, PA certification, live audio test or site deployment.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
