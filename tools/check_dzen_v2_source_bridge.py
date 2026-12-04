#!/usr/bin/env python3
"""Offline integrity guard for the pinned OpenCode Dzen corpus bridge.

Checks archive-to-catalog consistency and safe evidence labels. It does NOT
claim independent verification of live Dzen contents, media transcripts or
academic/medical facts contained in old articles.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parents[1]
BRIDGE = ROOT / "knowledge/DZEN_20261126_V2_SOURCE_BRIDGE.v1.json"
OCTOBER = ROOT / "knowledge/DZEN_116_ARTICLES_172_VIDEOS_DISCOVERY.v1.json"
FORTY = ROOT / "knowledge/DZEN_40_ARCHIVE_MAP.v1.json"
SOURCE_COMMIT = "730d9616a62719ad6ca23fb84e21bb9cc9cb3ba8"
SOURCE_REPO = "AudioReclamaRu/prime-lad-planetary-digital-twin"
SOURCE_ROOT = "research/dzen-content-archive-20261126-v2"
ID_PATTERN = re.compile(r"[A-Za-z0-9_-]+$")
HEX40 = re.compile(r"[0-9a-f]{40}$")


def issues(bridge: dict, october: dict, previous: dict) -> list[str]:
    errors: list[str] = []
    if bridge.get("schema") != "studio-canonical-kb/dzen-20261126-v2-source-bridge/1":
        errors.append("invalid schema")
    if bridge.get("brand") != "Аудио-Реклама•ru" or bridge.get("studio_website") != "https://www.audio-reclama.ru":
        errors.append("invalid company identity")
    if bridge.get("source_repository") != SOURCE_REPO or bridge.get("source_commit_sha") != SOURCE_COMMIT:
        errors.append("source origin must remain immutable")
    if bridge.get("source_root") != SOURCE_ROOT or bridge.get("source_report_completeness") != "PARTIAL":
        errors.append("archive source or completeness was falsely promoted")
    records = bridge.get("posts")
    old_items, articles, videos = previous.get("items"), october.get("articles"), october.get("videos")
    if not all(isinstance(x, list) for x in (records, old_items, articles, videos)):
        return errors + ["missing records in source or legacy maps"]
    if len(records) != 355 or bridge.get("archive_post_count") != len(records):
        errors.append("355 source posts required")
    old_map = {x.get("article_url"): x.get("id") for x in old_items if isinstance(x, dict)}
    oct_map = {x.get("url"): x.get("id") for x in articles + videos if isinstance(x, dict)}
    if len(old_map) != 40 or len(oct_map) != 288:
        errors.append("historical map sizes drifted")
    known_ids: set[str] = set()
    known_urls: set[str] = set()
    matched_old = matched_oct = 0
    by_type = {"article": 0, "video": 0, "short": 0}
    for pos, row in enumerate(records, 1):
        if not isinstance(row, dict):
            errors.append(f"row {pos}: invalid")
            continue
        pid, typ, url = row.get("post_id"), row.get("type"), row.get("url")
        if not isinstance(pid, str) or not ID_PATTERN.fullmatch(pid):
            errors.append(f"row {pos}: bad post_id")
            continue
        if pid in known_ids:
            errors.append(f"{pid}: duplicate id")
        known_ids.add(pid)
        if typ not in by_type:
            errors.append(f"{pid}: unknown type")
            continue
        by_type[typ] += 1
        tail = f"/a/{pid}" if typ == "article" else (f"/shorts/{pid}" if typ == "short" else f"/video/watch/{pid}")
        if url != "https://dzen.ru" + tail:
            errors.append(f"{pid}: unexpected original URL")
        if url in known_urls:
            errors.append(f"{pid}: duplicate URL")
        known_urls.add(url)
        if row.get("archived_markdown_path") != f"{SOURCE_ROOT}/posts/{pid}.md":
            errors.append(f"{pid}: invalid source file path")
        if not isinstance(row.get("archived_blob_sha"), str) or not HEX40.fullmatch(row["archived_blob_sha"]):
            errors.append(f"{pid}: invalid source Git blob digest")
        expected_scope = "article_body" if typ == "article" else "video_title_description_no_public_transcript"
        expected_available = "ARCHIVED_ARTICLE_BODY_PRESENT" if typ == "article" else "PUBLIC_TITLE_AND_DESCRIPTION_ONLY_NO_TRANSCRIPT"
        if row.get("text_scope") != expected_scope or row.get("text_available") != expected_available:
            errors.append(f"{pid}: promoted media or article text scope")
        if row.get("comparison_with_live_version") != "NOT_EXECUTED":
            errors.append(f"{pid}: live source comparison not executed")
        if row.get("source_report_state") != "FULL":
            errors.append(f"{pid}: archived exporter state mismatch")
        if not isinstance(row.get("archive_text_characters"), int) or row["archive_text_characters"] < 0:
            errors.append(f"{pid}: invalid character count")
        if not isinstance(row.get("title_normalized"), str) or not row["title_normalized"].strip():
            errors.append(f"{pid}: missing display title")
        if row.get("old_october_listing_id") != oct_map.get(url):
            errors.append(f"{pid}: October crosswalk drift")
        if row.get("prior_40_audit_id") != old_map.get(url):
            errors.append(f"{pid}: old 40-audit crosswalk drift")
        matched_oct += int(url in oct_map)
        matched_old += int(url in old_map)
    if by_type != {"article": 153, "video": 172, "short": 30} or bridge.get("source_report_by_type") != by_type:
        errors.append("publication type counts changed")
    if matched_oct != 288 or matched_old != 40:
        errors.append("crosswalk incomplete")
    cross = bridge.get("crosswalk") or {}
    if cross.get("old_october_archive_matched") != matched_oct or cross.get("old_40_audit_matched") != matched_old:
        errors.append("published crosswalk totals disagree")
    if bridge.get("independently_verified_in_this_cycle", {}).get("article_bodies_compared_to_live_dzen") != "NOT_EXECUTED":
        errors.append("false live content verification")
    return errors


def main() -> int:
    if sys.argv[1:] not in ([], ["validate"]):
        print("Usage: python tools/check_dzen_v2_source_bridge.py validate", file=sys.stderr)
        return 2
    try:
        index = json.loads(BRIDGE.read_text(encoding="utf-8"))
        october = json.loads(OCTOBER.read_text(encoding="utf-8"))
        previous = json.loads(FORTY.read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        print("FAIL: unable to load archive bridge:", e)
        return 1
    errors = issues(index, october, previous)
    for e in errors:
        print("FAIL:", e)
    if errors:
        print("Dzen v2 bridge FAIL:", len(errors))
        return 1
    print("Dzen v2 immutable source bridge PASS: 153 article bodies, 172 videos and 30 shorts.")
    print("Crosswalk PASS: 288 October records, 40 prior audit records. Live Dzen not compared.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
