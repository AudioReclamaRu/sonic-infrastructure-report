#!/usr/bin/env python3
"""Check that the 40-article index is faithful to the existing dated audit.

An index is not a full-text archive. No network access or publication is used.
"""
from __future__ import annotations

import hashlib
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MAP_PATH = "knowledge/DZEN_40_ARCHIVE_MAP.v1.json"
AUDIT_PATH = "problem-solutions/DZEN_TO_GIT_KNOWLEDGE_MAP_2026-11-14.md"
ROW_RE = re.compile(r"^\|\s*(\d{1,2})\s*\|\s*\[([^\]]+)\]\((https://dzen\.ru/a/[^)]+)\)")
COUNT = 40


def git_blob_sha(data: bytes) -> str:
    return hashlib.sha1(b"blob " + str(len(data)).encode("ascii") + b"\0" + data).hexdigest()


def validate(root: Path = ROOT) -> list[str]:
    issues = []
    try:
        index = json.loads((root / MAP_PATH).read_text(encoding="utf-8"))
        raw_audit = (root / AUDIT_PATH).read_bytes()
        audit = raw_audit.decode("utf-8")
    except (OSError, ValueError, UnicodeError) as exc:
        return [f"cannot load index or audit: {exc}"]
    if index.get("schema") != "studio-canonical-kb/dzen-editorial-archive-map/1":
        issues.append("invalid schema")
    if index.get("source_audit_path") != AUDIT_PATH:
        issues.append("wrong source audit path")
    if index.get("source_audit_blob_sha") != git_blob_sha(raw_audit):
        issues.append("source audit changed; regenerate and review the map")
    if index.get("audited_article_count") != COUNT:
        issues.append("audit count must stay exactly 40 until a new explicit audit")
    if index.get("archive_complete_text_export_status") != "NOT_VERIFIED":
        issues.append("unverified corpus must not be marked imported")
    if index.get("verified_original_texts_imported_into_this_file") != 0:
        issues.append("no full original texts may be claimed embedded in this mapping")
    expected = {}
    for line in audit.splitlines():
        match = ROW_RE.match(line)
        if match:
            n, title, url = match.groups()
            n = int(n)
            if n in expected:
                issues.append(f"duplicate article number in dated audit: {n}")
            expected[n] = (title, url)
    if sorted(expected) != list(range(1, COUNT + 1)):
        issues.append("dated audit does not contain exactly article numbers 1 to 40")
    items = index.get("items")
    if not isinstance(items, list):
        return issues + ["index items must be a list"]
    if len(items) != COUNT:
        issues.append(f"machine index must contain {COUNT} articles; got {len(items)}")
    seen_urls = set()
    seen_numbers = set()
    for entry in items:
        if not isinstance(entry, dict):
            issues.append("invalid article entry")
            continue
        n = entry.get("audit_sequence")
        if not isinstance(n, int) or n not in expected:
            issues.append(f"unknown article sequence {n!r}")
            continue
        if n in seen_numbers:
            issues.append(f"duplicate item sequence {n}")
        seen_numbers.add(n)
        if entry.get("id") != f"DZ40-{n:03}":
            issues.append(f"bad article id {n}")
        title, url = expected[n]
        if entry.get("article_title") != title or entry.get("article_url") != url:
            issues.append(f"article #{n}: title or url diverges from dated audit")
        if url in seen_urls:
            issues.append(f"duplicate article URL {url}")
        seen_urls.add(url)
        if entry.get("link_status") != "DATED_AUDIT_MAP_ONLY":
            issues.append(f"article #{n}: incorrect provenance status")
        if entry.get("full_original_text_in_this_record") is not False:
            issues.append(f"article #{n}: full text is not in this map")
        if entry.get("claim_proof_status") != "MUST_CHECK_ORIGINAL_EVIDENCE":
            issues.append(f"article #{n}: editorial link cannot be used as scientific proof")
        if entry.get("copyright_status") != "NO_REUSE_CLEARANCE_IMPLIED":
            issues.append(f"article #{n}: unsupported clearance")
    return issues


def main() -> int:
    if len(sys.argv) > 2 or (len(sys.argv) == 2 and sys.argv[1] != "validate"):
        print("Usage: python tools/check_dzen_40_archive_map.py validate", file=sys.stderr)
        return 2
    issues = validate()
    for e in issues:
        print("FAIL:", e)
    if issues:
        print(f"Editorial archive index FAILED: {len(issues)} issues")
        return 1
    print("PASS: 40/40 article mappings match the dated audit; no full corpus import claimed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
