#!/usr/bin/env python3
"""Fail-closed contract for sonic identity, music and voice-rights knowledge.

Passing CI verifies provenance structure and that scope is not inflated.
No legal determination, soundmark registration or listener experiment is done.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path, PurePosixPath
from urllib.parse import urlparse

ROOT=Path(__file__).resolve().parents[1]
PACK="knowledge/SONIC_MUSIC_RIGHTS_ANSWERS.v1.json"
GUIDE="knowledge/SONIC_MUSIC_RIGHTS_REFERENCE_PACK.md"
QUESTIONS="research/authority/EXPERT_QUERY_COVERAGE_2026-11-30.json"
EXPECTED={f"CQ-{i:03d}" for i in list(range(41,57))+list(range(129,137))}
PRIMARY_HOSTS={"www.wipo.int","creativecommons.org","www.uspto.gov"}
LEGAL_REPUBLICATION={"www.consultant.ru"}


def safe_path(root: Path, rel: object) -> bool:
    if not isinstance(rel,str) or not rel or "\\" in rel:
        return False
    p=PurePosixPath(rel)
    return not p.is_absolute() and ".." not in p.parts and (root / rel).is_file()


def valid_url(url: object, hosts: set[str]) -> bool:
    if not isinstance(url,str): return False
    u=urlparse(url)
    return u.scheme=="https" and u.hostname in hosts and not u.username and not u.password


def check(pack: dict, guide: str, questions: dict, root: Path=ROOT) -> list[str]:
    errors=[]
    if pack.get("schema")!="studio-kb/sonic-music-rights/1" or pack.get("brand")!="Аудио-Реклама•ru":
        errors.append("invalid schema or canonical brand")
    if pack.get("scope")!="studio" or pack.get("status")!="REVIEW_DRAFT_NOT_PUBLISHED" or pack.get("release_gate")!="KNOWLEDGE_ONLY_NO_SITE_OR_PAGES_DEPLOY":
        errors.append("unsafe source/site publication status")
    if pack.get("query_source")!=QUESTIONS:
        errors.append("source query ledger reference changed")
    sr=pack.get("sources")
    if not isinstance(sr,list) or not sr:
        return errors+["sources missing"]
    sids=[s.get("id") for s in sr if isinstance(s,dict)]
    if len(sids)!=len(sr) or len(sids)!=len(set(sids)):
        errors.append("duplicate source ID")
    smap={s["id"]:s for s in sr if isinstance(s,dict) and isinstance(s.get("id"),str)}
    for sid,s in smap.items():
        kind=s.get("kind")
        if kind in {"INTERNAL_PROPOSED_METHOD","INTERNAL_EXPERIMENT_NOT_EXECUTED","INTERNAL_PRODUCTION_GUIDE"}:
            if s.get("url") is not None or not safe_path(root,s.get("path")) or s.get("verification_extent")!="REPO_PROPOSED_METHOD_NOT_CERTIFIED":
                errors.append(f"{sid}: missing internal source or inflated status")
        elif kind in {"OFFICIAL_WIPO_GUIDANCE","OFFICIAL_CC_LICENSE_GUIDANCE","OFFICIAL_US_TRADEMARK_EXAMPLES"}:
            if s.get("path") is not None or not valid_url(s.get("url"),PRIMARY_HOSTS):
                errors.append(f"{sid}: invalid institutional primary URL")
        elif kind=="SECONDARY_LEGAL_TEXT_COPY":
            if s.get("path") is not None or not valid_url(s.get("url"),LEGAL_REPUBLICATION) or "third-party" not in s.get("scope",""):
                errors.append(f"{sid}: wrong legal republication provenance")
        else:
            errors.append(f"{sid}: unsupported evidence class")
        if s.get("source_checked_on")!="2026-11-30" or not s.get("scope"):
            errors.append(f"{sid}: missing source provenance")
    qmap={x.get("id"):x for x in questions.get("questions",[]) if isinstance(x,dict)}
    rows=pack.get("answers")
    if not isinstance(rows,list) or len(rows)!=24:
        return errors+["24 answers required"]
    seen=set()
    for a in rows:
        qid=a.get("query_id")
        if qid not in EXPECTED or qid in seen:
            errors.append(f"{qid}: unexpected or duplicate answer")
            continue
        seen.add(qid)
        q=qmap.get(qid)
        if not q or a.get("cluster_id")!=q.get("cluster_id") or q.get("cluster_id") not in {"SONIC","MUS","RIGHTS"} or a.get("question")!=q.get("question") or a.get("service_url")!=q.get("public_service_url"):
            errors.append(f"{qid}: question/cluster/service route mismatch")
        if a.get("id")!="SMR-"+qid:
            errors.append(f"{qid}: answer ID inconsistent")
        for field in ("answer","verification","limits"):
            if not isinstance(a.get(field),str) or len(a[field].strip())<35:
                errors.append(f"{qid}: missing {field}")
        refs=a.get("source_refs")
        if not isinstance(refs,list) or not refs or any(x not in smap for x in refs):
            errors.append(f"{qid}: source reference broken")
        if a.get("legal_advice")!="NOT_PROVIDED" or a.get("human_review")!="NOT_EXECUTED" or a.get("controlled_study")!="NOT_EXECUTED":
            errors.append(f"{qid}: scientific/legal approval fictitious")
        if a.get("publication")!="NOT_AUTHORIZED" or a.get("public_rights_cleared")!="NOT_ASSERTED" or a.get("claim_kind")!="SOURCE_BOUNDED_STUDIO_EDUCATION":
            errors.append(f"{qid}: improper rights or public release status")
    if seen!=EXPECTED:
        errors.append("legacy CQ-041…056 and CQ-129…136 not fully covered")
    ids=re.findall(r"^### (SMR-CQ-\d{3})\.",guide,re.MULTILINE)
    expect_md=[f"SMR-CQ-{n:03d}" for n in list(range(41,57))+list(range(129,137))]
    if not guide.startswith("---\n") or ids!=expect_md:
        errors.append("markdown and JSON answer sections mismatch")
    qa=pack.get("qa",{})
    if qa.get("expected_answers")!=24 or qa.get("independently_executed_experiments")!=0 or qa.get("legal_signoffs")!=0:
        errors.append("unsupported experimental/legal outcome")
    return errors


def main() -> int:
    if sys.argv[1:] not in ([],["validate"]):
        print("Usage: python tools/check_sonic_music_rights.py validate",file=sys.stderr)
        return 2
    try:
        read=lambda p: json.loads((ROOT / p).read_text(encoding="utf-8"))
        issues=check(read(PACK),(ROOT / GUIDE).read_text(encoding="utf-8"),read(QUESTIONS))
    except (OSError,ValueError) as e:
        print("FAIL: unable to inspect rights/music knowledge:",e)
        return 1
    for issue in issues: print("FAIL:",issue)
    if issues: return 1
    print("Sonic/music/rights PASS: 24 source-bounded answers, no invented licenses or studies.")
    print("Site publication, legal advice and real experiments remain NOT_EXECUTED/NOT_AUTHORIZED.")
    return 0


if __name__=="__main__":
    raise SystemExit(main())
