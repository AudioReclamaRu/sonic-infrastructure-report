#!/usr/bin/env python3
"""Check high-attention film/timing/animation/sonic expertise references.

This detects structural integrity and unsanctioned claims. It does NOT certify
scientific truth, talent availability, copyright, user testing or website deploy.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path, PurePosixPath
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parents[1]
PACK = "knowledge/HIGH_ATTENTION_FILM_TIMING_ANIMATION_SONIC.v1.json"
GUIDE = "knowledge/HIGH_ATTENTION_FILM_TIMING_ANIMATION_SONIC.md"
GSC = "research/attention/GSC_ATTENTION_SNAPSHOT_2026-11-30.json"
EXPECTED_GROUPS = {"FILM": "AUD-01", "TIME": "AUD-02", "ANIM": "AUD-04", "SONIC": "R&D"}
PRIMARY_HOSTS = {"www.w3.org", "www.uspto.gov", "www.itu.int"}


def safe_local(root: Path, value: object) -> bool:
    if not isinstance(value, str) or not value or "\\" in value:
        return False
    p = PurePosixPath(value)
    return not p.is_absolute() and ".." not in p.parts and (root / value).is_file()


def valid_primary(value: object) -> bool:
    if not isinstance(value, str):
        return False
    u = urlparse(value)
    return u.scheme == "https" and u.hostname in PRIMARY_HOSTS and not u.username and not u.password


def check(pack: dict, guide: str, gsc: dict, root: Path = ROOT) -> list[str]:
    errors: list[str] = []
    if pack.get("schema") != "studio-kb/high-attention-deep-expert/1":
        errors.append("invalid knowledge schema")
    if pack.get("brand") != "Аудио-Реклама•ru" or pack.get("scope") != "knowledge_only":
        errors.append("canonical brand/scope mismatch")
    if pack.get("status") != "REVIEW_DRAFT_NO_WEBSITE_PUBLISH" or pack.get("site_deployment") != "HOLD_UNTIL_FULL_RELEASE_AND_EXTERNAL_COMPARATOR":
        errors.append("site release status illegally promoted")
    if pack.get("source_context") != GSC:
        errors.append("GSC source path inconsistent")
    if pack.get("editorial_lineage_manifest") != "knowledge/HIGH_ATTENTION_EDITORIAL_LINEAGE.v1.json" or not safe_local(root, pack.get("editorial_lineage_manifest")):
        errors.append("first-party editorial lineage manifest absent")
    if not isinstance(pack.get("known_open_gaps"), list) or not pack["known_open_gaps"]:
        errors.append("unknown limitations not recorded")
    groups = pack.get("groups")
    if not isinstance(groups, list) or len(groups) != 4:
        return errors + ["expected four topical groups"]
    group_ids = [g.get("id") for g in groups]
    if set(group_ids) != set(EXPECTED_GROUPS) or len(set(group_ids)) != 4:
        errors.append("group identity drift")
    groupmap = {g["id"]:g for g in groups if isinstance(g,dict) and isinstance(g.get("id"),str)}
    for g in groups:
        gid = g.get("id")
        if g.get("priority") != EXPECTED_GROUPS.get(gid):
            errors.append(f"{gid}: search-priority mapping changed")
        if not safe_local(root, g.get("knowledge")):
            errors.append(f"{gid}: missing existing knowledge object")
        if g.get("count") != 7:
            errors.append(f"{gid}: seven decision cards required")
        expected_editorial = {"FILM": 2, "TIME": 1, "ANIM": 2, "SONIC": 1}
        posts = g.get("pinned_editorial_post_ids")
        if not isinstance(posts, list) or len(posts) != expected_editorial.get(gid) or len(posts) != len(set(posts)):
            errors.append(f"{gid}: editorial crosslink list invalid")
    sources = pack.get("sources")
    if not isinstance(sources, list):
        return errors + ["sources missing"]
    sids = [s.get("id") for s in sources if isinstance(s,dict)]
    if len(sids) != len(sources) or len(sids) != len(set(sids)):
        errors.append("duplicate source IDs")
    smap = {s["id"]:s for s in sources if isinstance(s,dict) and isinstance(s.get("id"),str)}
    for sid, s in smap.items():
        kind = s.get("kind")
        if kind in {"LOCAL_DRAFT_METHOD", "OWNER_SUPPLIED_ROUTE_AUDIT"}:
            if s.get("url") is not None or not safe_local(root, s.get("repo_path")):
                errors.append(f"{sid}: local knowledge provenance invalid")
        elif kind in {"OFFICIAL_W3C_DRAFT", "OFFICIAL_W3C_RECOMMENDATION", "OFFICIAL_W3C_GUIDANCE", "OFFICIAL_US_USPTO_GUIDANCE", "OFFICIAL_ITU_RECOMMENDATION"}:
            if not valid_primary(s.get("url")) or s.get("repo_path") is not None:
                errors.append(f"{sid}: primary source provenance invalid")
        else:
            errors.append(f"{sid}: unrecognized source evidence kind")
        if not isinstance(s.get("extent"), str) or not s["extent"]:
            errors.append(f"{sid}: empty source scope")
    records = pack.get("records")
    if not isinstance(records, list) or len(records) != 28:
        return errors + ["28 decision cards required"]
    seen = set()
    questions = set()
    for i, card in enumerate(records, 1):
        cid = f"HTK-{i:03d}"
        if not isinstance(card,dict) or card.get("id") != cid:
            errors.append(f"{cid}: missing/order changed")
            continue
        if cid in seen:
            errors.append(f"{cid}: duplicated")
        seen.add(cid)
        gid = card.get("cluster_id")
        if gid not in groupmap:
            errors.append(f"{cid}: orphaned cluster")
        else:
            if card.get("agent_route") != groupmap[gid].get("knowledge") or card.get("corresponding_studio_site") != groupmap[gid].get("studio_site"):
                errors.append(f"{cid}: primary knowledge/site route drift")
        question = card.get("question")
        if not isinstance(question,str) or len(question.strip()) < 15:
            errors.append(f"{cid}: question missing")
        elif question.casefold() in questions:
            errors.append(f"{cid}: duplicate question")
        else:
            questions.add(question.casefold())
        for field in ("answer", "verification", "failure_condition"):
            if not isinstance(card.get(field),str) or len(card[field].strip()) < 35:
                errors.append(f"{cid}: insufficient {field}")
        refs=card.get("source_refs")
        if not isinstance(refs,list) or not refs or any(x not in smap for x in refs):
            errors.append(f"{cid}: missing evidence references")
        if card.get("query_volume") != "NOT_MEASURED_FOR_THIS_QUESTION" or card.get("production_case") != "NOT_ASSERTED":
            errors.append(f"{cid}: measured demand/case misrepresented")
        if card.get("human_review") != "NOT_EXECUTED" or card.get("experiment") != "NOT_EXECUTED":
            errors.append(f"{cid}: studies/review falsely declared")
        if card.get("public_site") != "NOT_AUTHORIZED" or card.get("claim_type") != "SOURCE_BOUNDED_EXPERT_EDITORIAL_METHOD":
            errors.append(f"{cid}: publication or claim authority inflated")
    if not guide.startswith("---\n"):
        errors.append("markdown lacks frontmatter")
    md_ids = re.findall(r"^### (HTK-\d{3})\.", guide, flags=re.MULTILINE)
    if md_ids != [f"HTK-{i:03d}" for i in range(1,29)]:
        errors.append("markdown decision cards do not match registry")
    pages={p.get("route_id"):p for p in gsc.get("page_metrics",[]) if isinstance(p,dict)}
    for route in ["FILM-EDITORIAL","CHRONOMER","CARTOON-EXPERT"]:
        p=pages.get(route)
        if not p or not isinstance(p.get("impressions"),int) or str(p["impressions"])[:2] not in guide.replace(" ",""):
            errors.append(f"{route}: source GSC page attention not traceable")
    if "Candidate Recommendation Draft" not in guide or "HOLD" not in guide:
        errors.append("technical status or deployment release boundary omitted")
    return errors


def main() -> int:
    if sys.argv[1:] not in ([],["validate"]):
        print("Usage: python tools/check_high_attention_deep.py validate", file=sys.stderr)
        return 2
    try:
        read=lambda rel: json.loads((ROOT / rel).read_text(encoding="utf-8"))
        issues=check(read(PACK), (ROOT / GUIDE).read_text(encoding="utf-8"), read(GSC))
    except (OSError,ValueError) as exc:
        print("FAIL: unable to load high-attention expert pack",exc)
        return 1
    for issue in issues: print("FAIL:",issue)
    if issues: return 1
    print("High-attention 28-card knowledge structure PASS: source references, topics, releases.")
    print("Scientific, legal, actual traffic/lead and listener outcomes NOT validated.")
    return 0


if __name__=="__main__":
    raise SystemExit(main())
