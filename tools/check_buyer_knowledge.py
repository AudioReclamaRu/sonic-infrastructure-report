#!/usr/bin/env python3
"""Fail-closed structural and evidence-boundary checks for buyer audio knowledge.

Pass validates machine-readable links and statuses, not marketing results, legal
rights, science as read in full, or production/site readiness.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path, PurePosixPath
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parents[1]
PACK = "knowledge/BUYER_AUDIOBOOK_RADIO_SCRIPT.v1.json"
QUERY = "research/authority/EXPERT_QUERY_COVERAGE_2026-11-30.json"
DOCUMENT = "knowledge/BUYER_AUDIOBOOK_RADIO_SCRIPT_REFERENCE_PACK.md"
EXPECTED_IDS = {f"CQ-{i:03d}" for i in list(range(1,17)) + list(range(97,105))}
CLUSTERS = {"RAD", "SCR", "BOOK"}
OFFICIAL_HOSTS = {"www.w3.org", "www.itu.int", "tech.ebu.ch"}


def safe_local(root: Path, value: object) -> bool:
    if not isinstance(value, str) or not value or "\\" in value:
        return False
    p = PurePosixPath(value)
    if p.is_absolute() or any(v in (".", "..") for v in p.parts):
        return False
    return (root / value).is_file()


def official_url(value: object) -> bool:
    if not isinstance(value, str):
        return False
    u = urlparse(value)
    return u.scheme == "https" and u.hostname in OFFICIAL_HOSTS and not u.username and not u.password


def check(pack: dict, query_ledger: dict, markdown: str, root: Path = ROOT) -> list[str]:
    errors: list[str] = []
    if pack.get("schema") != "studio-kb/buyer-audiobook-radio-script/1":
        errors.append("invalid schema")
    if pack.get("brand") != "Аудио-Реклама•ru" or pack.get("scope") != "studio":
        errors.append("canonical studio identity mismatch")
    if pack.get("status") != "REVIEW_DRAFT_NOT_PUBLISHED":
        errors.append("false published status")
    if pack.get("release_gate") != "KNOWLEDGE_ONLY_NO_SITE_OR_PAGES_DEPLOY":
        errors.append("unsafe release gate")
    if pack.get("pricing") != "NO_FIXED_PRICE_2026_CLAIM" or pack.get("legal_claims") != "NO_LEGAL_ADVICE":
        errors.append("price or legal scope is overstated")
    if pack.get("query_source") != QUERY or pack.get("priority_source") != "research/attention/ATTENTION_PRIORITY_QUEUE_2026-11-30.json":
        errors.append("source route drift")
    if query_ledger.get("schema") != "studio/expert-query-coverage/1":
        errors.append("invalid question source schema")
    qlist = query_ledger.get("questions")
    if not isinstance(qlist, list):
        return errors + ["no source questions"]
    qmap = {q.get("id"): q for q in qlist if isinstance(q, dict)}
    if len(qmap) != len(qlist):
        errors.append("duplicate source query IDs")
    sources = pack.get("sources")
    if not isinstance(sources, list) or not sources:
        return errors + ["sources missing"]
    sids = [s.get("id") for s in sources if isinstance(s, dict)]
    if len(sids) != len(sources) or len(sids) != len(set(sids)):
        errors.append("duplicate or invalid source IDs")
    source_map = {s["id"]: s for s in sources if isinstance(s, dict) and isinstance(s.get("id"),str)}
    for sid, source in source_map.items():
        kind = source.get("kind")
        if kind == "PRIMARY_PUBLIC_STANDARD":
            if source.get("check_extent") != "OFFICIAL_PUBLIC_PAGE_AND_SUMMARY" or not official_url(source.get("url")):
                errors.append(f"{sid}: primary standard provenance invalid")
            if source.get("local_paths") != []:
                errors.append(f"{sid}: unexpected local paths")
        elif kind == "INTERNAL_PROPOSED_METHOD":
            if source.get("check_extent") != "GITHUB_REPOSITORY_DOC" or source.get("url") is not None:
                errors.append(f"{sid}: internal method misrepresented")
            paths = source.get("local_paths")
            if not isinstance(paths, list) or not paths or any(not safe_local(root,p) for p in paths):
                errors.append(f"{sid}: missing internal repo source")
        else:
            errors.append(f"{sid}: unknown source kind")
        if source.get("source_checked_on") != "2026-11-30" or not source.get("scope") or not source.get("locator"):
            errors.append(f"{sid}: source record incomplete")
    answers = pack.get("answers")
    if not isinstance(answers, list):
        return errors + ["answers missing"]
    seen: set[str] = set()
    for a in answers:
        if not isinstance(a, dict):
            errors.append("invalid answer item")
            continue
        qid = a.get("query_id")
        if not isinstance(qid, str) or qid not in EXPECTED_IDS or qid in seen:
            errors.append(f"bad or duplicate query ID: {qid!r}")
            continue
        seen.add(qid)
        q = qmap.get(qid)
        if q is None or a.get("cluster_id") != q.get("cluster_id") or q.get("cluster_id") not in CLUSTERS:
            errors.append(f"{qid}: cluster link missing or wrong")
        if q is not None and (a.get("source_query") != q.get("question") or a.get("public_service_url") != q.get("public_service_url")):
            errors.append(f"{qid}: question or canonical service URL drift")
        if a.get("id") != f"BRS-{qid}":
            errors.append(f"{qid}: answer ID inconsistent")
        for fld in ("question", "answer", "verification", "limits"):
            if not isinstance(a.get(fld), str) or len(a[fld].strip()) < 15:
                errors.append(f"{qid}: incomplete {fld}")
        refs = a.get("source_refs")
        if not isinstance(refs, list) or not refs or any(s not in source_map for s in refs):
            errors.append(f"{qid}: unresolved source references")
        if a.get("human_review") != "NOT_EXECUTED" or a.get("experiment") != "NOT_EXECUTED":
            errors.append(f"{qid}: scientific/review status inflated")
        if a.get("site_publication") != "NOT_AUTHORIZED" or a.get("current_price_claim") is not False:
            errors.append(f"{qid}: unauthorized publication or price")
        if a.get("claim_kind") != "EDITORIAL_PRODUCTION_METHOD":
            errors.append(f"{qid}: fabricated empirical claim")
    if seen != EXPECTED_IDS or len(answers) != len(EXPECTED_IDS):
        errors.append("exact 24 legacy query IDs not mapped")
    if not markdown.startswith("---\n"):
        errors.append("reference pack missing frontmatter")
    md_ids = re.findall(r"^### (BRS-CQ-\d{3}) ·", markdown, re.MULTILINE)
    if len(md_ids) != 24 or set(md_ids) != {f"BRS-{qid}" for qid in EXPECTED_IDS}:
        errors.append("markdown and JSON answer IDs diverge")
    if "HOLD" not in markdown or "NOT_AUTHORIZED" not in json.dumps(pack):
        errors.append("website publication safeguard missing")
    return errors


def main() -> int:
    if sys.argv[1:] not in ([], ["validate"]):
        print("Usage: python tools/check_buyer_knowledge.py validate", file=sys.stderr)
        return 2
    try:
        pack = json.loads((ROOT / PACK).read_text(encoding="utf-8"))
        questions = json.loads((ROOT / QUERY).read_text(encoding="utf-8"))
        md = (ROOT / DOCUMENT).read_text(encoding="utf-8")
    except (OSError, ValueError) as exc:
        print("FAIL: unable to read buyer answer pack", exc)
        return 1
    errors = check(pack, questions, md)
    for err in errors:
        print("FAIL:", err)
    if errors:
        print(f"Buyer knowledge pack FAILED: {len(errors)} issues")
        return 1
    print("Buyer audiobook / radio / script knowledge PASS: 24 legacy questions, source links, statuses")
    print("This is not legal, scientific, pricing or website release approval.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
