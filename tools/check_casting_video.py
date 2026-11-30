#!/usr/bin/env python3
"""Check casting/video buyer answers and high-attention route decisions.

Structural/provenance checks; no proof of talent availability, ad effectiveness,
rights to use recordings, source science, or completed website deployment.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path, PurePosixPath
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parents[1]
ANSWERS = "knowledge/CASTING_VIDEO_ANSWERS.v1.json"
GUIDE = "knowledge/CASTING_VIDEO_REFERENCE_PACK.md"
ROUTES = "research/attention/ATTENTION_TO_EXPERTISE_BRIDGES.v1.json"
SNAPSHOT = "research/attention/GSC_ATTENTION_SNAPSHOT_2026-11-30.json"
QUERIES = "research/authority/EXPERT_QUERY_COVERAGE_2026-11-30.json"
EXPECTED = {f"CQ-{i:03d}" for i in list(range(17,25)) + list(range(89,97))}
ROUTE_IDS = {
    "FILM-EDITORIAL", "CHRONOMER", "VIDEO-HOWTO",
    "CARTOON-EXPERT", "CAST-FAMOUS", "VOICES-CATALOG",
}


def safe_local(root: Path, s: object) -> bool:
    if not isinstance(s, str) or not s or "\\" in s:
        return False
    p = PurePosixPath(s)
    if p.is_absolute() or any(v in (".", "..") for v in p.parts):
        return False
    return (root / s).is_file()


def valid_url(s: object, official: bool = False) -> bool:
    if not isinstance(s, str):
        return False
    p = urlparse(s)
    if p.scheme != "https" or not p.hostname or p.username or p.password:
        return False
    return not official or p.hostname in {"www.itu.int", "www.w3.org"}


def check(pack: dict, guide: str, routes: dict, snapshot: dict, queries: dict, root: Path = ROOT) -> list[str]:
    errors: list[str] = []
    if pack.get("schema") != "studio-kb/casting-video/1" or pack.get("brand") != "Аудио-Реклама•ru":
        errors.append("invalid casting/video schema or studio identity")
    if pack.get("status") != "REVIEW_DRAFT_NOT_PUBLISHED" or pack.get("release_gate") != "KNOWLEDGE_ONLY_NO_SITE_OR_PAGES_DEPLOY":
        errors.append("unsafe knowledge release state")
    ss = pack.get("sources")
    if not isinstance(ss, list) or not ss:
        return errors + ["sources missing"]
    source_ids = [s.get("id") for s in ss if isinstance(s, dict)]
    if len(source_ids) != len(ss) or len(set(source_ids)) != len(ss):
        errors.append("duplicate source IDs")
    srcmap = {s["id"]: s for s in ss if isinstance(s, dict) and isinstance(s.get("id"),str)}
    for sid, source in srcmap.items():
        kind = source.get("kind")
        if kind == "INTERNAL_PROPOSED_METHOD":
            if source.get("verification_extent") != "GITHUB_REPOSITORY_DOC" or source.get("url") is not None or not source.get("local_paths") or any(not safe_local(root, p) for p in source.get("local_paths",[])):
                errors.append(f"{sid}: invalid internal evidence")
        elif kind == "PRIMARY_PUBLIC_STANDARD":
            if source.get("verification_extent") != "OFFICIAL_PUBLIC_PAGE_AND_SUMMARY" or not valid_url(source.get("url"), True):
                errors.append(f"{sid}: invalid official source")
        else:
            errors.append(f"{sid}: unknown source kind")
    qlist = queries.get("questions")
    if not isinstance(qlist, list):
        return errors + ["source question list missing"]
    qmap = {q.get("id"):q for q in qlist if isinstance(q,dict)}
    seen = set()
    for a in pack.get("answers",[]):
        qid = a.get("query_id")
        if qid not in EXPECTED or qid in seen:
            errors.append(f"{qid}: unexpected or duplicate query ID")
            continue
        seen.add(qid)
        q = qmap.get(qid)
        if not q or q.get("cluster_id") != a.get("cluster_id") or q.get("cluster_id") not in {"CAST","VIDEO"}:
            errors.append(f"{qid}: source query cluster mismatch")
        if q and (a.get("source_query") != q.get("question") or a.get("public_service_url") != q.get("public_service_url")):
            errors.append(f"{qid}: service/question route drift")
        if a.get("id") != f"CVA-{qid}":
            errors.append(f"{qid}: ID drift")
        if any(not isinstance(a.get(k),str) or len(a[k]) < 15 for k in ("question","answer","verification","limits")):
            errors.append(f"{qid}: incomplete answer record")
        if not a.get("source_refs") or any(s not in srcmap for s in a.get("source_refs",[])):
            errors.append(f"{qid}: unknown evidence reference")
        if a.get("human_review") != "NOT_EXECUTED" or a.get("experiment") != "NOT_EXECUTED" or a.get("current_availability") != "NOT_VERIFIED":
            errors.append(f"{qid}: fabricated evidence or availability")
        if a.get("site_publication") != "NOT_AUTHORIZED" or a.get("performer_rights") != "VERIFY_FOR_PROJECT":
            errors.append(f"{qid}: site publication/rights inflation")
    if seen != EXPECTED or len(pack.get("answers",[])) != 16:
        errors.append("16 expected query IDs not completely mapped")
    titles=re.findall(r"^### (CVA-CQ-\d{3}) ·", guide, re.MULTILINE)
    if not guide.startswith("---\n") or len(titles) != 16 or set(titles) != {f"CVA-{x}" for x in EXPECTED}:
        errors.append("guide/answer registry drift")
    if routes.get("schema") != "studio-kb/attention-to-expertise-bridges/1" or routes.get("source_snapshot") != SNAPSHOT:
        errors.append("attention bridge source drift")
    if routes.get("status") != "REVIEW_DRAFT_NOT_DEPLOYED" or routes.get("release_gate") != "HOLD_SITE_COMPARATOR":
        errors.append("attention bridge unsafe publication state")
    pages={p.get("route_id"):p for p in snapshot.get("page_metrics",[]) if isinstance(p,dict)}
    records=routes.get("records")
    if not isinstance(records,list):
        return errors + ["attention routes missing"]
    route_seen=set()
    for r in records:
        rid=r.get("route_id")
        if rid not in ROUTE_IDS or rid in route_seen:
            errors.append(f"{rid}: duplicate or unsupported attention route")
            continue
        route_seen.add(rid)
        source=pages.get(rid)
        if not source or r.get("source_page") != source.get("observed_url") or r.get("observed_impressions") != source.get("impressions") or r.get("observed_clicks") != source.get("clicks"):
            errors.append(f"{rid}: GSC metric/source mismatch")
        if r.get("search_period") != snapshot.get("window") or r.get("commercial_outcome") != "NOT_MEASURED":
            errors.append(f"{rid}: commercial measurement falsely promoted")
        if r.get("implementation") != "GITHUB_KNOWLEDGE_ONLY_PENDING_SITE_RELEASE" or r.get("page_creation") != "NOT_AUTHORIZED":
            errors.append(f"{rid}: unsafe site change")
        if not safe_local(root, r.get("existing_knowledge_object")):
            errors.append(f"{rid}: missing expert knowledge source")
        if not valid_url(r.get("related_service_url")) or not r.get("limits"):
            errors.append(f"{rid}: invalid route limit/service URL")
    if route_seen != ROUTE_IDS or len(records) != len(ROUTE_IDS):
        errors.append("six attention routes incomplete")
    return errors


def main() -> int:
    if sys.argv[1:] not in ([],["validate"]):
        print("Usage: python tools/check_casting_video.py validate", file=sys.stderr)
        return 2
    try:
        read=lambda rel: json.loads((ROOT / rel).read_text(encoding="utf-8"))
        issues=check(read(ANSWERS), (ROOT / GUIDE).read_text(encoding="utf-8"), read(ROUTES), read(SNAPSHOT), read(QUERIES))
    except (OSError,ValueError) as e:
        print("FAIL: unable to read casting/video pack",e)
        return 1
    for issue in issues: print("FAIL:",issue)
    if issues: return 1
    print("CAST/VIDEO knowledge PASS: 16 answer-to-question references and 6 exact GSC routes.")
    print("Not a clearance of performer rights, real audio/video tests, or publication.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
