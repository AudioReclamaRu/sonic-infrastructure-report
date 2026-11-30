#!/usr/bin/env python3
"""Check preservation and cross-cycle coherence of the studio knowledge graph.

Checks shape, provenance flags, stable identities, and prior-cycle retention.
A passing result is NOT a scientific, commercial, copyright or web release approval.
"""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path, PurePosixPath
import subprocess
import sys
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parents[1]
BASELINE_FILE = "knowledge/CYCLE_BASELINE.v1.json"
REQUIRED_SCHEMA = "studio-kb/intercycle-baseline/1"
SOURCE_DOCS = {
    "domains": "knowledge/KBN_DOMAINS.v1.json",
    "primary_claims": "knowledge/CORE_PRIMARY_SOURCE_CLAIMS.v1.json",
    "dzen_archive": "knowledge/DZEN_40_ARCHIVE_MAP.v1.json",
    "editorial_lineage": "knowledge/EDITORIAL_LINEAGE.v1.json",
    "expert_queries": "research/authority/EXPERT_QUERY_COVERAGE_2026-11-30.json",
    "expert_clusters": "research/authority/EXPERT_QUERY_COVERAGE_2026-11-30.json",
    "expert_answers": "research/authority/EXPERT_ANSWER_ANCHORS_2026-11-30.json",
    "reputation": "research/authority/reputation_evidence_2026-11-30.json",
    "industry_topics": "research/industry-authority/data/authority_content_plan.v1.json",
    "psycho_claims": "research/psychoacoustics/data/psychoacoustics_claims.v1.json",
    "observed_faq": "knowledge/faq/faq.json",
    "historical_price_ids": "knowledge/pricing/prices.json",
}


def read(root: Path, rel: str, issues: list[str]) -> dict:
    try:
        obj = json.loads((root / rel).read_text(encoding="utf-8"))
        if not isinstance(obj, dict):
            raise ValueError("expected JSON object")
        return obj
    except (OSError, UnicodeError, ValueError) as exc:
        issues.append(f"{rel}: cannot load: {exc}")
        return {}


def safe_path(root: Path, rel: object) -> bool:
    if not isinstance(rel, str) or not rel or "\\" in rel:
        return False
    p = PurePosixPath(rel)
    if p.is_absolute() or any(x in (".", "..") for x in p.parts):
        return False
    return (root / rel).is_file()


def valid_url(value: object, host: str | None = None) -> bool:
    if not isinstance(value, str):
        return False
    parsed = urlparse(value)
    return (
        parsed.scheme == "https"
        and bool(parsed.hostname)
        and (host is None or parsed.hostname == host)
        and not parsed.username
        and not parsed.password
    )


def keyed_records(items: object, label: str, issues: list[str]) -> dict:
    if not isinstance(items, list):
        issues.append(f"{label}: expected a list")
        return {}
    seen: dict = {}
    for entry in items:
        if not isinstance(entry, dict) or not isinstance(entry.get("id"), str) or not entry["id"]:
            issues.append(f"{label}: missing id")
            continue
        if entry["id"] in seen:
            issues.append(f"{label}: duplicate id {entry['id']}")
        seen[entry["id"]] = entry
    return seen


def check_previous(previous: dict | None, current: dict, issues: list[str]) -> None:
    """A baseline update may ADD IDs, never silently DROP or reassign old IDs."""
    if previous is None:
        return
    old_c = {x.get("name"): x for x in previous.get("collections", []) if isinstance(x, dict)}
    new_c = {x.get("name"): x for x in current.get("collections", []) if isinstance(x, dict)}
    for name, old in old_c.items():
        new = new_c.get(name)
        if not new:
            issues.append(f"previous baseline collection removed: {name}")
            continue
        old_ids = keyed_records(old.get("protected_records"), f"prior:{name}", issues)
        new_ids = keyed_records(new.get("protected_records"), f"current:{name}", issues)
        for id_, entry in old_ids.items():
            if id_ not in new_ids:
                issues.append(f"intercycle regression: {name}/{id_} disappeared from baseline")
                continue
            for key, value in entry.items():
                if new_ids[id_].get(key) != value:
                    issues.append(f"intercycle identity drift: {name}/{id_}/{key}")
    if current.get("schema") != previous.get("schema"):
        issues.append("intercycle schema unexpectedly changed")


def check(root: Path = ROOT, previous: dict | None = None) -> list[str]:
    issues: list[str] = []
    baseline = read(root, BASELINE_FILE, issues)
    if baseline.get("schema") != REQUIRED_SCHEMA:
        issues.append("baseline: invalid schema")
    if baseline.get("release_policy") != "KNOWLEDGE_ONLY_NO_SITE_OR_PAGES_DEPLOY":
        issues.append("baseline: site release boundary missing")
    collections = baseline.get("collections")
    if not isinstance(collections, list):
        issues.append("baseline: collections must be a list")
        collections = []

    names = [c.get("name") for c in collections if isinstance(c, dict)]
    if len(set(names)) != len(names) or set(names) != set(SOURCE_DOCS):
        issues.append("baseline: missing, duplicate or unrecognized collection")
    cache: dict[str, dict] = {}
    actual_by_name: dict[str, dict] = {}
    for c in collections:
        if not isinstance(c, dict):
            issues.append("baseline: invalid collection object")
            continue
        name, path, key = c.get("name"), c.get("path"), c.get("array_key")
        if path != SOURCE_DOCS.get(name) or not safe_path(root, path):
            issues.append(f"{name}: wrong/missing path {path!r}")
            continue
        if path not in cache:
            cache[path] = read(root, path, issues)
        src = cache[path]
        entries = keyed_records(src.get(key), f"current:{name}", issues)
        expected = keyed_records(c.get("protected_records"), f"baseline:{name}", issues)
        actual_by_name[name] = entries
        if not isinstance(c.get("count_at_baseline"), int) or len(expected) != c["count_at_baseline"]:
            issues.append(f"{name}: inconsistent baseline count")
        if len(entries) < len(expected):
            issues.append(f"{name}: records shrunk below baseline ({len(entries)} < {len(expected)})")
        fields = c.get("stable_fields")
        if not isinstance(fields, list) or "id" not in fields:
            issues.append(f"{name}: missing stable identity fields")
            continue
        for id_, frozen in expected.items():
            live = entries.get(id_)
            if live is None:
                issues.append(f"{name}/{id_}: protected record missing")
                continue
            for field in fields:
                if field not in frozen or live.get(field) != frozen[field]:
                    issues.append(f"{name}/{id_}: frozen identity {field} changed")
        if not isinstance(c.get("origin_blob_sha"), str) or len(c["origin_blob_sha"]) != 40:
            issues.append(f"{name}: baseline source provenance SHA missing")

    # Explicit graph edges. These are additional checks beyond counts and file presence.
    domains = actual_by_name.get("domains", {})
    claims = actual_by_name.get("primary_claims", {})
    archive = actual_by_name.get("dzen_archive", {})
    lineage = actual_by_name.get("editorial_lineage", {})
    questions = actual_by_name.get("expert_queries", {})
    clusters = actual_by_name.get("expert_clusters", {})
    answers = actual_by_name.get("expert_answers", {})
    for id_, c in claims.items():
        if not valid_url(c.get("source")):
            issues.append(f"{id_}: no HTTPS primary source")
        if not isinstance(c.get("limit"), str) or not c["limit"].strip():
            issues.append(f"{id_}: limitation absent")
        for d in c.get("applies_to", []):
            if d not in domains:
                issues.append(f"{id_}: lost domain edge {d}")

    archive_urls = {x.get("article_url") for x in archive.values()}
    if len(archive_urls) != len(archive):
        issues.append("dzen archive: duplicate article URLs")
    for id_, item in lineage.items():
        if item.get("publication_url") not in archive_urls:
            issues.append(f"{id_}: editorial link missing from 40-article archive")
        refs = item.get("linked_repo_assets")
        if not isinstance(refs, list) or not refs:
            issues.append(f"{id_}: no repo asset provenance")
        else:
            for ref in refs:
                if not safe_path(root, ref):
                    issues.append(f"{id_}: missing linked editorial asset: {ref}")
    for id_, q in questions.items():
        if q.get("cluster_id") not in clusters:
            issues.append(f"{id_}: question orphaned from cluster")
        p = q.get("canonical_knowledge_object")
        if not safe_path(root, p):
            issues.append(f"{id_}: dangling knowledge route {p!r}")
        if q.get("page_creation") != "NOT_AUTHORIZED":
            issues.append(f"{id_}: unauthorized site-page creation")
        if q.get("demand_status") != "NOT_MEASURED":
            issues.append(f"{id_}: unproven query demand")
    cluster_ids = set(clusters)
    answer_clusters = {v.get("cluster_id") for v in answers.values()}
    if answer_clusters != cluster_ids:
        issues.append("answer anchor cluster set does not equal question cluster set")

    # Fail closed on false claims that historical editorial material is fully imported.
    archive_root = cache.get(SOURCE_DOCS["dzen_archive"], {})
    editorial_root = cache.get(SOURCE_DOCS["editorial_lineage"], {})
    if archive_root.get("archive_complete_text_export_status") != "NOT_VERIFIED":
        issues.append("archive: export status upgraded without separately reviewed import contract")
    if archive_root.get("verified_original_texts_imported_into_this_file") != 0:
        issues.append("archive: map cannot be relabeled as imported fulltext")
    if editorial_root.get("fulltext_corpus_imported") is not False:
        issues.append("editorial lineage: import status upgraded without evidence")
    if any(v.get("full_original_text_in_this_record") is not False for v in archive.values()):
        issues.append("archive: record implies copied fulltext into map")

    check_previous(previous, baseline, issues)
    return issues


def previous_baseline(root: Path) -> tuple[dict | None, str | None]:
    """Compare with PR base or first parent of a main-branch push, where available."""
    if os.getenv("GITHUB_ACTIONS") != "true":
        return None, None
    event = os.getenv("GITHUB_EVENT_NAME")
    if event == "pull_request":
        base_ref = os.getenv("GITHUB_BASE_REF")
        if not base_ref:
            return None, "GITHUB_BASE_REF missing in pull request"
        ref = f"origin/{base_ref}:{BASELINE_FILE}"
    elif event == "push":
        ref = f"HEAD^:{BASELINE_FILE}"
    else:
        return None, None
    run = subprocess.run(["git", "show", ref], cwd=root, text=True, capture_output=True)
    if run.returncode != 0:
        # The very first introduction of a baseline has no historical baseline.
        if "exists on disk, but not in" in run.stderr or "does not exist in" in run.stderr:
            return None, None
        return None, f"could not inspect prior baseline: {run.stderr.strip()[:300]}"
    try:
        data = json.loads(run.stdout)
        if not isinstance(data, dict):
            raise ValueError("prior root is not object")
        return data, None
    except ValueError as exc:
        return None, f"prior baseline invalid: {exc}"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", nargs="?", choices=["validate"], default="validate")
    parser.add_argument("--root", type=Path, default=ROOT)
    args = parser.parse_args()
    root = args.root.resolve()
    previous, base_issue = previous_baseline(root)
    issues = check(root, previous)
    if base_issue:
        issues.append(base_issue)
    if issues:
        print("INTERCYCLE KNOWLEDGE CHECK FAIL")
        for issue in issues:
            print(" -", issue)
        return 1
    print("INTERCYCLE KNOWLEDGE CHECK PASS — 12 protected registries, identities and links.")
    print("Scope: structural and lineage continuity only. Not a scientific proof or site release.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
