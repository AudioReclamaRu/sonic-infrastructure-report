#!/usr/bin/env python3
"""Check evidence-led professional question coverage, routes and reputation scope.

This is a repository structure and provenance guard, NOT a factual, scientific,
copyright, search-volume, or publishing approval.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys


ROOT = Path(__file__).resolve().parents[1]
REL = "research/authority"
COVERAGE = "EXPERT_QUERY_COVERAGE_2026-11-30.json"
ANSWERS = "EXPERT_ANSWER_ANCHORS_2026-11-30.json"
REPUTATION = "reputation_evidence_2026-11-30.json"
BRAND = "Аудио-Реклама•ru"
SITE = "https://www.audio-reclama.ru"


def load_json(path: Path) -> dict:
    obj = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(obj, dict):
        raise ValueError(f"{path}: root must be object")
    return obj


def check(root: Path) -> list[str]:
    errors: list[str] = []
    folder = root / REL
    try:
        queries = load_json(folder / COVERAGE)
        anchors = load_json(folder / ANSWERS)
        reputation = load_json(folder / REPUTATION)
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        return [f"cannot load coverage bundle: {exc}"]

    if queries.get("brand") != BRAND or queries.get("canonical_site") != SITE:
        errors.append("coverage brand or canonical URL invalid")
    if anchors.get("brand") != BRAND:
        errors.append("answer anchor brand invalid")
    if reputation.get("entity") != BRAND or reputation.get("canonical_site") != SITE:
        errors.append("reputation brand or canonical URL invalid")

    clusters = queries.get("clusters", [])
    questions = queries.get("questions", [])
    answers = anchors.get("anchors", [])
    records = reputation.get("records", [])
    if not all(isinstance(a, list) for a in [clusters, questions, answers, records]):
        return ["one or more collection fields is not a list"]
    if not clusters or not questions or not answers or not records:
        errors.append("knowledge collections must not be empty")
        return errors
    for collection, name, key in [
        (clusters, "clusters", "id"),
        (questions, "questions", "id"),
        (answers, "answers", "id"),
        (records, "reputation", "id"),
    ]:
        if not all(isinstance(x, dict) for x in collection):
            errors.append(f"{name} must contain objects")
            return errors
        ids = [x.get(key) for x in collection]
        if len(set(map(str, ids))) != len(ids) or any(not x for x in ids):
            errors.append(f"{name}: missing or duplicate identifiers")

    cluster_map = {x["id"]: x for x in clusters}
    answer_map = {x["cluster_id"]: x for x in answers if x.get("cluster_id")}
    if len(answer_map) != len(answers) or set(answer_map) != set(cluster_map):
        errors.append("exactly one anchor required per cluster")
    q_ids = set()
    for q in questions:
        qtext = q.get("question", "").strip()
        if not qtext:
            errors.append(f"{q.get('id')}: empty user question")
        norm = qtext.casefold()
        if norm in q_ids:
            errors.append(f"{q.get('id')}: duplicate natural language question")
        q_ids.add(norm)
        if q.get("cluster_id") not in cluster_map:
            errors.append(f"{q.get('id')}: orphan cluster")
        if q.get("demand_status") != "NOT_MEASURED":
            errors.append(f"{q.get('id')}: demand must remain unmeasured unless separately supported")
        if q.get("page_creation") != "NOT_AUTHORIZED":
            errors.append(f"{q.get('id')}: publication not authorized")
        if q.get("company_capability") != "VERIFY_BEFORE_PUBLICATION":
            errors.append(f"{q.get('id')}: capability scope not explicitly conditional")
    for clid, item in cluster_map.items():
        total = sum(q.get("cluster_id") == clid for q in questions)
        if item.get("count") != total:
            errors.append(f"{clid}: cluster count does not match question entries")
        anchor = answer_map.get(clid)
        if not anchor:
            continue
        if anchor.get("question_count") != total:
            errors.append(f"{clid}: anchor question count does not match")
        if anchor.get("status") != "EDITORIAL_DRAFT_NOT_PUBLISHED":
            errors.append(f"{clid}: anchor status incorrectly presents publication")
        if anchor.get("public_service_url") != item.get("public_url"):
            errors.append(f"{clid}: public service route drift")
        path = anchor.get("validation_path", "")
        if not path or path.startswith("/") or ".." in Path(path).parts:
            errors.append(f"{clid}: invalid knowledge source path")
        elif not (root / path).is_file():
            errors.append(f"{clid}: knowledge source missing: {path}")
        for required in ("problem", "answer", "practical_check", "limitations"):
            if not str(anchor.get(required, "")).strip():
                errors.append(f"{clid}: missing {required}")

    if anchors.get("source_query_ledger") != f"{REL}/{COVERAGE}":
        errors.append("anchor lineage is not the query ledger")
    if queries.get("status") != "RESEARCH_ONLY_NO_WEBSITE_PUBLICATION":
        errors.append("query ledger must remain research-only")
    for r in records:
        id_ = r.get("id", "?")
        if not r.get("source_urls") or any(
            not isinstance(url, str) or not url.startswith("https://")
            for url in r.get("source_urls", [])
        ):
            errors.append(f"{id_}: missing HTTPS sources")
        if not r.get("forbidden_extrapolation") or not r.get("permitted_usage"):
            errors.append(f"{id_}: missing scope/limitations")
        if not r.get("grade") or not r.get("claim"):
            errors.append(f"{id_}: missing graded claim")
    return errors


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT)
    args = parser.parse_args()
    errors = check(args.root.resolve())
    if errors:
        print("EXPERT COVERAGE CHECK FAIL")
        for err in errors:
            print(" -", err)
        return 1
    print("EXPERT COVERAGE CHECK PASS: query/anchor/reputation bundles structurally aligned")
    print("This does not certify external sources, commercial impact or website publication.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
