#!/usr/bin/env python3
"""Fail-closed structural validator for the canonical studio knowledge-base layer.

This checks references/identifiers/source provenance fields, not scientific truth,
content rights, current offer validity, or site release readiness.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parents[1]
DOMAIN_FILE = "knowledge/KBN_DOMAINS.v1.json"
CLAIMS_FILE = "knowledge/CORE_PRIMARY_SOURCE_CLAIMS.v1.json"
ANSWERS_FILE = "knowledge/CORE_PRIMARY_SOURCE_ANSWERS.md"
EDITORIAL_FILE = "knowledge/EDITORIAL_LINEAGE.v1.json"
REQUIRED_DOCS = [
    "knowledge/README.md",
    "knowledge/SOURCE_AND_EDITORIAL_PROVENANCE.md",
    "knowledge/INGESTION_AND_RELEASE_PLAYBOOK.md",
]
APPROVED_SOURCE_HOSTS = {
    "www.iso.org",
    "www.itu.int",
    "tech.ebu.ch",
    "webstore.iec.ch",
    "www.w3.org",
    "www.who.int",
}
ALLOWED_STATUS = {"PRIMARY_SUMMARY_CHECKED", "FULL_TEXT_VERIFIED"}
CANONICAL_BRAND = "Аудио-Реклама•ru"
CANONICAL_SITE = "https://www.audio-reclama.ru"


def read_json(root: Path, rel: str, issues: list[str]) -> dict:
    try:
        data = json.loads((root / rel).read_text(encoding="utf-8"))
        if not isinstance(data, dict):
            raise ValueError("JSON root is not an object")
        return data
    except (OSError, ValueError, UnicodeError) as exc:
        issues.append(f"{rel}: cannot read JSON: {exc}")
        return {}


def valid_local_path(root: Path, path: object) -> bool:
    if not isinstance(path, str) or not path or "\\" in path:
        return False
    p = Path(path)
    if p.is_absolute() or ".." in p.parts or "." in p.parts:
        return False
    return (root / p).is_file()


def valid_source_url(url: object) -> bool:
    if not isinstance(url, str):
        return False
    u = urlparse(url)
    return (
        u.scheme == "https"
        and u.hostname in APPROVED_SOURCE_HOSTS
        and not u.username
        and not u.password
        and not u.fragment
    )


def validate(root: Path = ROOT) -> list[str]:
    issues: list[str] = []
    for path in REQUIRED_DOCS:
        try:
            content = (root / path).read_text(encoding="utf-8")
            if not content.startswith("---\n"):
                issues.append(f"{path}: missing YAML frontmatter")
        except OSError:
            issues.append(f"{path}: missing file")
    domains = read_json(root, DOMAIN_FILE, issues)
    claims = read_json(root, CLAIMS_FILE, issues)
    if domains.get("schema") != "studio-canonical-kb/index/1":
        issues.append("domain index: invalid schema")
    if domains.get("brand") != CANONICAL_BRAND or domains.get("official_site") != CANONICAL_SITE:
        issues.append("domain index: incorrect canonical identity")
    if domains.get("completion") != "PARTIAL_CURATED_INDEX_NOT_FULL_KNOWLEDGE_BASE":
        issues.append("domain index: may not claim completeness")
    units = domains.get("domains")
    if not isinstance(units, list) or not units:
        issues.append("domain index: no domains")
        units = []
    ids: set[str] = set()
    for unit in units:
        if not isinstance(unit, dict):
            issues.append("domain index: invalid domain entry")
            continue
        i = unit.get("id")
        if not isinstance(i, str) or not re.fullmatch(r"KB-[0-9]{3}", i):
            issues.append(f"domain index: invalid id {i!r}")
            continue
        if i in ids:
            issues.append(f"domain index: duplicate id {i}")
        ids.add(i)
        if unit.get("coverage_status") != "INDEXED_NOT_CERTIFIED_COMPLETE":
            issues.append(f"{i}: misleading coverage status")
        if unit.get("publication_status") != "KNOWLEDGE_ONLY":
            issues.append(f"{i}: unsafe publication status")
        if unit.get("scope") != ("audio_plus_deferred" if i == "KB-026" else "studio"):
            issues.append(f"{i}: studio/product scope confusion")
        refs = unit.get("primary_repo_assets")
        if not isinstance(refs, list) or not refs:
            issues.append(f"{i}: no linked repo assets")
        else:
            for ref in refs:
                if not valid_local_path(root, ref):
                    issues.append(f"{i}: missing or unsafe repo reference: {ref}")
        for field in ("topic", "coverage_type", "open_gap", "factual_validation"):
            if not isinstance(unit.get(field), str) or not unit[field].strip():
                issues.append(f"{i}: empty {field}")
    if claims.get("schema") != "studio-canonical-kb/primary-source-claims/1":
        issues.append("primary claims: invalid schema")
    if claims.get("full_text_of_standards_copied") is not False:
        issues.append("primary claims: unsupported copied-full-text claim")
    records = claims.get("claims")
    if not isinstance(records, list) or not records:
        issues.append("primary claims: no records")
        records = []
    claim_ids: set[str] = set()
    for item in records:
        if not isinstance(item, dict):
            issues.append("primary claims: invalid item")
            continue
        i = item.get("id")
        if not isinstance(i, str) or not re.fullmatch(r"KBC-[0-9]{3}", i):
            issues.append(f"primary claims: invalid id {i!r}")
            continue
        if i in claim_ids:
            issues.append(f"primary claims: duplicate id {i}")
        claim_ids.add(i)
        if item.get("status") not in ALLOWED_STATUS:
            issues.append(f"{i}: invalid evidence state")
        if not valid_source_url(item.get("source")):
            issues.append(f"{i}: source URL must point to an approved primary institution")
        for field in ("question", "answer", "source_name", "locator", "source_date", "limit", "verification"):
            if not isinstance(item.get(field), str) or not item[field].strip():
                issues.append(f"{i}: missing field {field}")
        links = item.get("applies_to")
        if not isinstance(links, list) or not links:
            issues.append(f"{i}: no domains")
        else:
            for link in links:
                if link not in ids:
                    issues.append(f"{i}: unknown domain {link}")
    editorial = read_json(root, EDITORIAL_FILE, issues)
    if editorial.get("schema") != "studio-canonical-kb/editorial-lineage/1":
        issues.append("editorial lineage: invalid schema")
    if editorial.get("fulltext_corpus_imported") is not False:
        issues.append("editorial lineage: archive must not be claimed imported")
    if not valid_local_path(root, editorial.get("source_audit")):
        issues.append("editorial lineage: missing dated source audit")
    entries = editorial.get("items")
    if not isinstance(entries, list) or not entries:
        issues.append("editorial lineage: no mapped entries")
        entries = []
    editorial_ids: set[str] = set()
    for entry in entries:
        if not isinstance(entry, dict):
            issues.append("editorial lineage: invalid item")
            continue
        i = entry.get("id")
        if not isinstance(i, str) or not re.fullmatch(r"DZK-[0-9]{3}", i):
            issues.append(f"editorial lineage: bad id {i!r}")
            continue
        if i in editorial_ids:
            issues.append(f"editorial lineage: duplicate id {i}")
        editorial_ids.add(i)
        if entry.get("fulltext_import_status") != "MAPPED_ONLY":
            issues.append(f"{i}: no verified full-text import")
        if entry.get("rights_status") != "NOT_RECHECKED_FOR_REUSE":
            issues.append(f"{i}: unsupported copyright clearance")
        u = urlparse(entry.get("publication_url", ""))
        if u.scheme != "https" or u.hostname != "dzen.ru" or not u.path.startswith("/a/"):
            issues.append(f"{i}: not a dated corporate archive article URL")
        refs = entry.get("linked_repo_assets")
        if not isinstance(refs, list) or not refs:
            issues.append(f"{i}: no linked knowledge")
        else:
            for ref in refs:
                if not valid_local_path(root, ref):
                    issues.append(f"{i}: missing editorial link {ref}")
    try:
        markdown = (root / ANSWERS_FILE).read_text(encoding="utf-8")
        if not markdown.startswith("---\n"):
            issues.append(f"{ANSWERS_FILE}: missing YAML header")
        md_ids = re.findall(r"^## (KBC-[0-9]{3})\.", markdown, flags=re.MULTILINE)
        if len(md_ids) != len(records) or set(md_ids) != claim_ids:
            issues.append("answer markdown: claim sections do not match primary-source registry")
    except OSError:
        issues.append(f"{ANSWERS_FILE}: missing file")
    return issues


def main() -> int:
    if len(sys.argv) > 2 or (len(sys.argv) == 2 and sys.argv[1] != "validate"):
        print("Usage: python tools/knowledge_base_contract.py validate", file=sys.stderr)
        return 2
    issues = validate()
    for issue in issues:
        print("FAIL:", issue)
    if issues:
        print(f"Knowledge-base validation FAILED: {len(issues)} issues.")
        return 1
    print("Knowledge-base structure PASS: existing domain references, primary-source registry and answer links.")
    print("Scientific validity, rights, web publication and client-specific claims remain outside this check.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
