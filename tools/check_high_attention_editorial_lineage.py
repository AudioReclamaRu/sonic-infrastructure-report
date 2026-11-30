#!/usr/bin/env python3
"""Verify archive provenance without turning editorial history into science."""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LINEAGE = "knowledge/HIGH_ATTENTION_EDITORIAL_LINEAGE.v1.json"
GUIDE = "knowledge/HIGH_ATTENTION_EDITORIAL_LINEAGE.md"
BRIDGE = "knowledge/DZEN_20261126_V2_SOURCE_BRIDGE.v1.json"
CARDS = "knowledge/HIGH_ATTENTION_FILM_TIMING_ANIMATION_SONIC.v1.json"
EXPECTED = {"aL2AII5851n4tuoU", "am3Qi0UQRRD5eJYl", "WoLOsOhqnrVPGeA-"}
SOURCE_REPO = "AudioReclamaRu/prime-lad-planetary-digital-twin"
SOURCE_SHA = "730d9616a62719ad6ca23fb84e21bb9cc9cb3ba8"


def check(data: dict, guide: str, bridge: dict, cards: dict) -> list[str]:
    errors: list[str] = []
    if data.get("schema") != "studio-kb/culture-of-voice-high-attention-lineage/1":
        errors.append("lineage schema mismatch")
    if data.get("brand") != "Аудио-Реклама•ru" or data.get("status") != "REVIEW_DRAFT_ARCHIVE_READ_NOT_LIVE_DZEN_VERIFIED":
        errors.append("canonical brand or review state mismatched")
    src = data.get("source", {})
    if src.get("repository") != SOURCE_REPO or src.get("commit_sha") != SOURCE_SHA or src.get("archive_bridge") != BRIDGE:
        errors.append("pinned archive origin drift")
    if src.get("live_dzen_fulltext_checked") != "NOT_EXECUTED":
        errors.append("false live version verification")
    if bridge.get("source_repository") != SOURCE_REPO or bridge.get("source_commit_sha") != SOURCE_SHA:
        errors.append("source bridge commit mismatch")
    posts = {p.get("post_id"): p for p in bridge.get("posts",[]) if isinstance(p,dict)}
    valid_cards = {p.get("id") for p in cards.get("records",[]) if isinstance(p,dict)}
    valid_groups = {p.get("id") for p in cards.get("groups",[]) if isinstance(p,dict)}
    articles = data.get("articles")
    if not isinstance(articles,list) or len(articles)!=3:
        return errors + ["three published archive links required"]
    ids=set()
    seen_cids=set()
    for a in articles:
        pid=a.get("post_id")
        if pid not in EXPECTED or pid in ids:
            errors.append("unexpected/duplicate article ID")
            continue
        ids.add(pid)
        old=posts.get(pid)
        if not old or old.get("source_report_state")!="FULL" or old.get("type")!="article":
            errors.append(f"{pid}: not a full archived article")
            continue
        for field,field2 in [("original_url","url"),("archive_path","archived_markdown_path"),("archive_blob_sha","archived_blob_sha")]:
            if a.get(field)!=old.get(field2):
                errors.append(f"{pid}: changed archive {field}")
        if a.get("archive_report_state")!="FULL" or a.get("full_archived_body_available") is not True:
            errors.append(f"{pid}: lost archived-body evidence")
        if a.get("live_version_compared") is not False or a.get("used_as_scientific_evidence") is not False:
            errors.append(f"{pid}: editorial source promoted to science/live certainty")
        if a.get("editorial_claim_status")!="FIRST_PARTY_ARCHIVED_POSITION_NOT_INDEPENDENT_NORM" or a.get("site_publication")!="NOT_AUTHORIZED":
            errors.append(f"{pid}: false normative/publication status")
        if a.get("author_status")!="ARCHIVE_FRONTMATTER_COMPANY_CHANNEL_NOT_PERSONAL_BYLINE_CONFIRMED":
            errors.append(f"{pid}: unverified personal authorship")
        linked=a.get("linked_decision_cards")
        if not isinstance(linked,list) or not linked or any(i not in valid_cards for i in linked):
            errors.append(f"{pid}: broken expert card link")
        else:
            seen_cids.update(linked)
        if any(c not in valid_groups for c in a.get("linked_clusters",[])):
            errors.append(f"{pid}: unrecognized topical cluster")
        if not isinstance(a.get("unsafe_historical_claims"),list) or not a["unsafe_historical_claims"]:
            errors.append(f"{pid}: dangerous historic claims not quarantined")
        if a.get("id") not in guide or a.get("archive_blob_sha") not in guide:
            errors.append(f"{pid}: documentation does not identify archival text")
    if ids != EXPECTED:
        errors.append("one or more pinned editorial articles missing")
    if len(seen_cids) < 7 or not guide.startswith("---\n"):
        errors.append("editorial card crosslinks or frontmatter incomplete")
    return errors


def main() -> int:
    if sys.argv[1:] not in ([],["validate"]):
        print("Usage: python tools/check_high_attention_editorial_lineage.py validate",file=sys.stderr)
        return 2
    try:
        read=lambda p: json.loads((ROOT / p).read_text(encoding="utf-8"))
        issues=check(read(LINEAGE), (ROOT / GUIDE).read_text(encoding="utf-8"), read(BRIDGE), read(CARDS))
    except (OSError,ValueError) as exc:
        print("FAIL: unable to inspect editorial lineage:",exc)
        return 1
    for issue in issues: print("FAIL:",issue)
    if issues: return 1
    print("Three pinned full-archive lineage links PASS; live Dzen/science remains unverified.")
    return 0


if __name__=="__main__":
    raise SystemExit(main())
