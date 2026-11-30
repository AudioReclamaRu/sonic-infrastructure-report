#!/usr/bin/env python3
"""Verify 16 studio voice/masking answers without certifying experiments."""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path, PurePosixPath
from urllib.parse import urlparse

ROOT=Path(__file__).resolve().parents[1]
PACK="knowledge/VOICE_MASKING_ANSWERS.v1.json"
GUIDE="knowledge/VOICE_MASKING_REFERENCE_PACK.md"
QUESTIONS="research/authority/EXPERT_QUERY_COVERAGE_2026-11-30.json"
EXPECTED={f"CQ-{i:03d}" for i in range(25,41)}
OFFICIAL={"www.iso.org","www.itu.int","www.who.int","pmc.ncbi.nlm.nih.gov"}


def safe_path(root: Path, value: object) -> bool:
    if not isinstance(value,str) or not value or "\\" in value: return False
    p=PurePosixPath(value)
    return not p.is_absolute() and ".." not in p.parts and (root / value).is_file()


def valid_url(url: object) -> bool:
    if not isinstance(url,str): return False
    p=urlparse(url)
    return p.scheme=="https" and p.hostname in OFFICIAL and not p.username and not p.password


def check(pack: dict, guide: str, queries: dict, root: Path=ROOT) -> list[str]:
    issues=[]
    if pack.get("schema")!="studio-kb/voice-masking/1" or pack.get("brand")!="Аудио-Реклама•ru":
        issues.append("invalid schema or canonical brand")
    if pack.get("status")!="REVIEW_DRAFT_NOT_PUBLISHED" or pack.get("release_gate")!="KNOWLEDGE_ONLY_NO_SITE_OR_PAGES_DEPLOY":
        issues.append("unsafe knowledge publication state")
    if pack.get("query_source")!=QUESTIONS:
        issues.append("question source provenance drift")
    src=pack.get("sources")
    if not isinstance(src,list) or not src:
        return issues + ["source records missing"]
    ids=[s.get("id") for s in src if isinstance(s,dict)]
    if len(ids)!=len(set(ids)) or len(ids)!=len(src):
        issues.append("duplicate source ID")
    smap={s["id"]:s for s in src if isinstance(s,dict) and isinstance(s.get("id"),str)}
    for sid,s in smap.items():
        kind=s.get("kind")
        if kind in {"INTERNAL_PROPOSED_METHOD","INTERNAL_EXPERIMENT_PLAN"}:
            if s.get("url") is not None or not safe_path(root,s.get("path")) or s.get("verification_extent")!="CURRENT_GITHUB_DOCUMENT":
                issues.append(f"{sid}: missing internal proposed source")
        elif kind in {"PRIMARY_OFFICIAL_STANDARD_ABSTRACT","PRIMARY_OFFICIAL_RECOMMENDATION","PRIMARY_OFFICIAL_HEARING_SAFETY","PRIMARY_RESEARCH_PAPER"}:
            if not valid_url(s.get("url")) or s.get("path") is not None:
                issues.append(f"{sid}: unverified primary source")
        else:
            issues.append(f"{sid}: unsupported evidence kind")
        if s.get("source_checked_on")!="2026-11-30" or not s.get("scope"):
            issues.append(f"{sid}: missing provenance/scope")
    qmap={q.get("id"):q for q in queries.get("questions",[]) if isinstance(q,dict)}
    rows=pack.get("answers")
    if not isinstance(rows,list) or len(rows)!=16:
        return issues + ["16 answers expected"]
    seen=set()
    for a in rows:
        qid=a.get("query_id")
        if qid not in EXPECTED or qid in seen:
            issues.append(f"{qid}: unexpected/duplicate answer")
            continue
        seen.add(qid)
        q=qmap.get(qid)
        if not q or q.get("cluster_id")!=a.get("cluster_id") or q.get("question")!=a.get("question") or q.get("public_service_url")!=a.get("entry_url"):
            issues.append(f"{qid}: original question or service route changed")
        if a.get("id")!="VMK-"+qid:
            issues.append(f"{qid}: answer ID changed")
        for field in ("answer","verification","limits"):
            if not isinstance(a.get(field),str) or len(a[field].strip())<35:
                issues.append(f"{qid}: missing {field}")
        refs=a.get("source_refs")
        if not isinstance(refs,list) or not refs or any(x not in smap for x in refs):
            issues.append(f"{qid}: unresolved evidence references")
        if a.get("human_review")!="NOT_EXECUTED" or a.get("experiment")!="NOT_EXECUTED":
            issues.append(f"{qid}: experimental status falsely promoted")
        if a.get("live_blog_as_scientific_evidence") is not False:
            issues.append(f"{qid}: historical blog treated as science")
        if a.get("publication")!="NOT_AUTHORIZED" or a.get("claim_kind")!="SOURCE_BOUNDED_PRODUCTION_EXPLANATION":
            issues.append(f"{qid}: site publication/claim authority inflated")
    if seen!=EXPECTED:
        issues.append("legacy CQ-025 to CQ-040 not completely covered")
    headings=re.findall(r"^### (VMK-CQ-\d{3})\.",guide,re.MULTILINE)
    if not guide.startswith("---\n") or headings!=[f"VMK-CQ-{i:03d}" for i in range(25,41)]:
        issues.append("markdown and JSON sections do not match")
    if pack.get("qa",{}).get("executed_human_experiments")!=0 or "NOT_EXECUTED" not in guide:
        issues.append("human tests were falsely claimed")
    return issues


def main() -> int:
    if sys.argv[1:] not in ([],["validate"]):
        print("Usage: python tools/check_voice_masking.py validate",file=sys.stderr)
        return 2
    try:
        read=lambda p: json.loads((ROOT / p).read_text(encoding="utf-8"))
        issues=check(read(PACK),(ROOT / GUIDE).read_text(encoding="utf-8"),read(QUESTIONS))
    except (OSError,ValueError) as e:
        print("FAIL: unable to load voice/masking knowledge:",e)
        return 1
    for i in issues: print("FAIL:",i)
    if issues: return 1
    print("Voice/masking PASS: 16 bounded answers, sources and no experiments claimed.")
    return 0


if __name__=="__main__":
    raise SystemExit(main())
