#!/usr/bin/env python3
"""Translation/localization KB structural, provenance and anti-overclaim contract.

A passing result is NOT approval of original client evidence, archived rights,
current prices, live media, human translations or published site changes.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parents[1]
P = "knowledge/"
FILES = {
    "sources": P + "TRANSLATION_LOCALIZATION_SOURCE_LEDGER.v2.json",
    "cases": P + "TRANSLATION_LOCALIZATION_CASE_ATLAS.v2.json",
    "dzen": P + "TRANSLATION_LOCALIZATION_DZEN_INVENTORY.v2.json",
    "qa": P + "TRANSLATION_LOCALIZATION_QUALITY_GATES.v2.json",
    "intents": P + "TRANSLATION_LOCALIZATION_INTENT_ROUTER.v1.json",
    "bridge": P + "DZEN_20261126_V2_SOURCE_BRIDGE.v1.json",
    "atlas": P + "STUDIO_COMPETENCE_ATLAS.v1.json",
    "routes": "ops/ai-discoverability/SERVICE_ROUTE_REGISTRY.json",
}
DOCS = (
    P + "TRANSLATION_LOCALIZATION_KNOWLEDGE_BASE_2026-11-30.md",
    P + "TRANSLATION_LOCALIZATION_CASEBOOK_2026-11-30.md",
    P + "TRANSLATION_LOCALIZATION_PRODUCTION_PLAYBOOK_2026-11-30.md",
)
SHA = "730d9616a62719ad6ca23fb84e21bb9cc9cb3ba8"
BRAND = "Аудио-Реклама•ru"
SITE = "https://www.audio-reclama.ru"
NO_CLIENTS = {
    "TL-C013": "EDUCATIONAL_ANALYSIS_NOT_CLIENT_CASE",
    "TL-C014": "ILLUSTRATIVE_TEXT_REWRITE_NOT_CONFIRMED_CLIENT",
    "TL-C015": "INSTITUTIONAL_EDUCATION_NOT_CLIENT_CASE",
}
NO_OWN_TRANSLATION = {
    "TL-C004": "MULTILINGUAL_VOICE_RECORDING_TRANSLATION_AUTHORSHIP_NOT_DOCUMENTED",
    "TL-C007": "FOREIGN_LANGUAGE_VOICE_NO_SOURCE_TRANSLATION_EVIDENCE",
    "TL-C008": "FOREIGN_LANGUAGE_VOICE_TRANSLATION_ROLE_NOT_DOCUMENTED",
    "TL-C009": "RUSSIAN_VOICE_TARGET_SOURCE_LANGUAGE_UNKNOWN",
    "TL-C011": "FOREIGN_LANGUAGE_OR_TRANSLATION_UNPROVEN_FOR_INDIVIDUAL_DEMOS",
    "TL-C012": "VOICE_NARRATION_DOCUMENTED_TRANSLATION_NOT_PROVEN",
}
SCHEMAS = {
    "sources": "studio/translation-localization-source-ledger/2",
    "cases": "studio/translation-localization-case-atlas/2",
    "dzen": "studio/translation-localization-dzen-inventory/2",
    "qa": "studio/translation-localization-quality-matrix/2",
    "intents": "studio/translation-localization-intent-router/1",
}
EVIDENCE_DOMAINS = {
    "www.audio-reclama.ru", "dzen.ru", "legacy.lunn.ru", "lunn.ru",
    "www.iso.org", "www.rfc-editor.org", "www.unicode.org",
    "www.w3.org",
}


def load(root: Path, rel: str, issues: list[str]) -> dict:
    try:
        data = json.loads((root / rel).read_text(encoding="utf-8"))
        if not isinstance(data, dict):
            raise ValueError("JSON root must be object")
        return data
    except (OSError, UnicodeError, ValueError) as e:
        issues.append(rel + ": unreadable: " + str(e))
        return {}


def unique_ids(items: list, rx: str, label: str, issues: list[str]) -> dict:
    seen: dict = {}
    if not isinstance(items, list):
        issues.append(label + " must be list")
        return seen
    for item in items:
        if not isinstance(item, dict):
            issues.append(label + " includes nonobject")
            continue
        key = item.get("id")
        if not isinstance(key, str) or re.fullmatch(rx, key) is None:
            issues.append(label + " invalid ID: " + str(key))
        elif key in seen:
            issues.append(label + " duplicate ID: " + key)
        seen[key] = item
    return seen


def validate(root: Path = ROOT, overrides: dict | None = None) -> list[str]:
    issues: list[str] = []
    data = {}
    for key, rel in FILES.items():
        data[key] = (
            overrides[key] if overrides is not None and key in overrides
            else load(root, rel, issues)
        )
    for key, schema in SCHEMAS.items():
        item = data[key]
        if item.get("schema") != schema:
            issues.append(key + ": schema changed")
        if item.get("brand") != BRAND:
            issues.append(key + ": studio name changed")
        if item.get("date") != "2026-11-30":
            issues.append(key + ": snapshot date changed without a new edition")
        if item.get("scope") != "knowledge_only" and not (
            key == "sources" and item.get("scope") == "GITHUB_KNOWLEDGE_ONLY"
        ):
            issues.append(key + ": release scope promoted")
    if data["sources"].get("official_site") != SITE:
        issues.append("sources: canonical site changed")
    if any(v != FILES["sources"] for v in (
        data["cases"].get("source_ledger"),
        data["qa"].get("source_ledger"),
        data["intents"].get("source_ledger"),
    )):
        issues.append("source graph ledger mismatch")
    if data["intents"].get("case_ledger") != FILES["cases"]:
        issues.append("intent case graph ledger mismatch")

    sm = unique_ids(data["sources"].get("sources", []), r"TL-S\d{3}", "sources", issues)
    cm = unique_ids(data["cases"].get("entries", []), r"TL-C\d{3}", "cases", issues)
    if len(sm) != 55:
        issues.append("55-source provenance baseline regressed")
    if len(cm) != 18:
        issues.append("18-case scope-aware baseline regressed")
    if set(sm) != {f"TL-S{i:03}" for i in range(1,56)}:
        issues.append("source ID coverage incomplete")
    if set(cm) != {f"TL-C{i:03}" for i in range(1,19)}:
        issues.append("case ID coverage incomplete")

    atlas_caps = {x.get("id") for x in data["atlas"].get("competencies", []) if isinstance(x, dict)}
    all_routes = {x.get("id"): x for x in data["routes"].get("routes", []) if isinstance(x, dict)}
    stage_set = {f"T{i}" for i in range(0,11)}
    if "CAP-017" not in atlas_caps:
        issues.append("prevoice translation competence CAP-017 missing")

    for id_, source in sm.items():
        kind, url = source.get("grade"), source.get("url")
        if url is not None:
            if not isinstance(url, str):
                issues.append(id_ + ": source URL invalid")
            else:
                u = urlparse(url)
                if (u.scheme, u.hostname) not in {("https", host) for host in EVIDENCE_DOMAINS}:
                    issues.append(id_ + ": source host not approved")
        elif kind not in {"INTERNAL_PROCESS_DRAFT", "INTERNAL_SOURCE_INDEX",
                          "INTERNAL_CASE_ATLAS", "OWNER_DIRECT_TESTIMONY",
                          "INTERNAL_PROVENANCE"}:
            issues.append(id_ + ": external source unexpectedly has no URL")
        if kind == "PINNED_FIRST_PARTY_DZEN_ARTICLE":
            if (source.get("source_repo"), source.get("immutable_commit")) != (
                "AudioReclamaRu/prime-lad-planetary-digital-twin", SHA
            ):
                issues.append(id_ + ": Dzen snapshot SHA or repo mutated")
            post = source.get("post_id")
            if not source.get("source_path", "").endswith("/" + str(post) + ".md"):
                issues.append(id_ + ": pinned article path invalid")
            if source.get("text_scope") != "ARCHIVED_ARTICLE_BODY":
                issues.append(id_ + ": article falsely claims some other text scope")
        if kind.startswith("INTERNAL") and not isinstance(source.get("repo_path"), str):
            issues.append(id_ + ": internal source path missing")
        if kind.startswith("INTERNAL") and not (root / source.get("repo_path","")).is_file():
            issues.append(id_ + ": internal source file missing")
        for attr in ("scope", "limit"):
            if not isinstance(source.get(attr), str) or not source[attr]:
                issues.append(id_ + ": source claim/scope missing " + attr)

    for id_, case in cm.items():
        for sid in case.get("source_ids", []):
            if sid not in sm:
                issues.append(id_ + ": untraceable source " + str(sid))
        for cap in case.get("related_cap_ids", []):
            if cap not in atlas_caps:
                issues.append(id_ + ": unknown competence " + str(cap))
        if not case.get("related_qa_stage_ids") or any(st not in stage_set for st in case["related_qa_stage_ids"]):
            issues.append(id_ + ": invalid QA stage association")
        if (case.get("project_body_or_audio_assets_verified"),
            case.get("actual_stages_independently_verified"),
            case.get("contract_or_client_corrob")) != ("NOT_EXECUTED", "NOT_EXECUTED", "NOT_EXECUTED"):
            issues.append(id_ + ": historical project verification invented")
        if case.get("rights_for_republication") != "NOT_CHECKED" or case.get("site_release") != "NOT_AUTHORIZED":
            issues.append(id_ + ": site/media rights falsely released")
        if case.get("recent_client_relationship") != "NOT_CLAIMED":
            issues.append(id_ + ": historical client falsely promoted as current")
        if id_ in NO_CLIENTS and case.get("classification") != NO_CLIENTS[id_]:
            issues.append(id_ + ": academic material promoted to client case")
        if id_ in NO_OWN_TRANSLATION and case.get("translation_proof") != NO_OWN_TRANSLATION[id_]:
            issues.append(id_ + ": voice sample falsely promoted to own written translation")
        if id_ == "TL-C010" and case.get("source_ids") != ["TL-S007","TL-S049"]:
            issues.append("multilingual audioguide owner testimony/portfolio provenance lost")
        if id_ == "TL-C005" and (case.get("source_locale"), case.get("target_locale")) != ("ru", ["ru","en"]):
            issues.append("Русское богатство bilingual studio story lost")
        if id_ == "TL-C006" and "TL-S014" not in case.get("source_ids", []):
            issues.append("anonymous Amharic record lost")
        if id_ == "TL-C003" and "ro-MD" in case.get("target_locale", []):
            issues.append("Moldovan official locale artificially inferred")
        if not isinstance(case.get("limits"), str) or not case["limits"]:
            issues.append(id_ + ": no limitation")

    qa = data["qa"]
    qa_rows = unique_ids(qa.get("checks", []), r"TL-QA-\d{3}", "QA checks", issues)
    if qa.get("check_total") != 55 or len(qa_rows) != 55:
        issues.append("55 quality checks were lost or count not synchronized")
    if set(qa_rows) != {f"TL-QA-{i:03}" for i in range(1,56)}:
        issues.append("QA IDs are incomplete")
    if qa.get("stage_count") != 11 or {x.get("stage") for x in qa_rows.values()} != stage_set:
        issues.append("QA T0..T10 coverage incomplete")
    if qa.get("status") != "PROPOSED_GATES_NO_RECORDED_REAL_EXECUTION":
        issues.append("QA executed-test claim falsely promoted")
    for item in qa_rows.values():
        if item.get("state") != "PROPOSED_NOT_EXECUTED" or item.get("automatic_approval") is not False:
            issues.append(item["id"] + ": fake executed quality check")
        if item.get("pass_claims_from_existing_studio_cases") is not False:
            issues.append(item["id"] + ": legacy project counted as executed QA")
        if any(s not in sm for s in item.get("source_ids", [])):
            issues.append(item["id"] + ": unverifiable QA source")

    idx = data["dzen"]
    if (idx.get("source_repository"), idx.get("source_commit")) != (
        "AudioReclamaRu/prime-lad-planetary-digital-twin", SHA
    ):
        issues.append("Dzen archive pin lost")
    if idx.get("source_bridge") != FILES["bridge"]:
        issues.append("Dzen bridge link lost")
    if idx.get("counts") != {"article": 153, "video": 172, "short": 30}:
        issues.append("Dzen 153/172/30 scope counts changed")
    posts = idx.get("entries", [])
    bridge = data["bridge"].get("posts", [])
    if not isinstance(posts, list) or not isinstance(bridge, list) or len(posts) != 355 or len(bridge) != 355:
        issues.append("Dzen complete 355-item inventory missing")
    else:
        bridge_map = {p["post_id"]: p for p in bridge}
        post_ids = [x.get("post_id") for x in posts]
        if len(set(post_ids)) != 355 or set(post_ids) != set(bridge_map):
            issues.append("Dzen ID census incomplete")
        for p in posts:
            original = bridge_map.get(p.get("post_id"), {})
            if p.get("source_blob_sha") != original.get("archived_blob_sha") or p.get("archived_markdown_path") != original.get("archived_markdown_path"):
                issues.append(str(p.get("post_id")) + ": Dzen archive record changed")
            if p.get("type") == "article":
                if p.get("archive_content_status") != "ARTICLE_BODY_PRESENT_RETRIEVED_IN_THIS_CYCLE":
                    issues.append(str(p.get("post_id")) + ": article body status false")
            elif p.get("archive_content_status") != "TITLE_DESCRIPTION_ONLY_NO_TRANSCRIPT":
                issues.append(str(p.get("post_id")) + ": video/short transcript invented")
            if p.get("post_id") in idx.get("deep_read_article_ids", []) and p.get("type") != "article":
                issues.append("deep-read source is not article")
    for p in idx.get("deep_read_article_ids", []):
        if p not in {"aJi_cLOUSC_OwHVH","aL2AII5851n4tuoU","aMajflt5JBk27TN2","W2APupb5uQCo8mD6"}:
            issues.append("unverified detailed read promoted: " + str(p))
    if idx.get("focus",{}).get("title_description_only_video_and_short") != 202:
        issues.append("missing 202 video metadata-only guarantee")
    if qa.get("stage_count") != 11:
        issues.append("QA stage declared count invalid")

    routes = data["intents"]
    ir = unique_ids(routes.get("answers", []), r"TL-I\d{3}", "buyer intents", issues)
    if len(ir) != 24 or set(ir) != {f"TL-I{i:03}" for i in range(1,25)}:
        issues.append("24 answer routes incomplete")
    if routes.get("reviewer_signoff") != "NOT_EXECUTED" or routes.get("site_ready_answer_count") != 0:
        issues.append("buyer answers falsely approved for site")
    for id_, item in ir.items():
        if item.get("service_route_id") not in all_routes:
            issues.append(id_ + ": unknown professional buyer route")
        if any(x not in cm for x in item.get("case_ids", [])):
            issues.append(id_ + ": case evidence missing")
        if any(x not in sm for x in item.get("source_ids", [])):
            issues.append(id_ + ": source evidence missing")
        if any(x not in atlas_caps for x in item.get("capability_ids", [])):
            issues.append(id_ + ": original competence link missing")
        if any(x not in stage_set for x in item.get("required_stage_ids", [])):
            issues.append(id_ + ": invalid stage")
        if (item.get("status"),item.get("site_publication"),item.get("demand_measurement")) != (
            "EDITORIAL_DRAFT_NOT_EXPERT_REVIEWED","NOT_AUTHORIZED","NOT_MEASURED"
        ):
            issues.append(id_ + ": buyer answer falsely approved or demand invented")
        if not isinstance(item.get("question"), str) or not isinstance(item.get("answer"), str):
            issues.append(id_ + ": question or answer absent")

    for doc in DOCS:
        if not (root / doc).is_file():
            issues.append(doc + ": missing reader-facing document")
        else:
            body = (root / doc).read_text(encoding="utf-8")
            if not body.startswith("---\n") or "Аудио-Реклама•ru" not in body:
                issues.append(doc + ": missing frontmatter or canonical brand")
    if (root / DOCS[0]).is_file():
        intro = (root / DOCS[0]).read_text(encoding="utf-8")
        for required in ("Русское богатство","Калинин","Promethean","355","55","24","NOT"):
            if required not in intro:
                issues.append("reader entrypoint lost " + required)
    return issues


def main(args: list[str]) -> int:
    if args not in ([], ["validate"]):
        print("Usage: python tools/check_translation_localization_kb.py validate", file=sys.stderr)
        return 2
    problems = validate()
    for p in problems:
        print("FAIL:", p)
    if problems:
        return 1
    print("PASS: 55 sources / 18 scoped examples / 355 pinned Dzen records / 55 proposed QA checks / 24 buyer answers")
    print("PASS: prevents false client attribution, invented translations, fabricated media transcripts and site release")
    print("NOT EXECUTED: legal/contract review, client confirmation, independent live media checks and full site rollout")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
