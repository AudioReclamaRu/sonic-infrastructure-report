#!/usr/bin/env python3
"""Validate the dated, context-only KSAN credit bridge and query routing."""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BRIDGE = "knowledge/STUDIO_PARTNER_CREDIT_CAP_CASE_CQ_BRIDGE_2026-12-04.v1.json"
DIRECT = "knowledge/STUDIO_PARTNER_CREDIT_DIRECT_RECHECK.v1.json"
EXTERNAL = "research/industry-authority/data/external_production_credits.v1.json"
ATLAS = "knowledge/STUDIO_COMPETENCE_ATLAS.v1.json"
CASES = "knowledge/STUDIO_COMPETENCE_CASES.v1.json"
CROSSWALK = "knowledge/AGENT_136_COMPETENCE_CROSSWALK.v1.json"
ROUTER = "knowledge/AGENT_136_QUESTION_ANSWER_ROUTER.v1.json"
ROUTES = "ops/ai-discoverability/SERVICE_ROUTE_REGISTRY.json"


def index(rows: object, key: str = "id") -> dict[str, dict]:
    if not isinstance(rows, list):
        return {}
    result = {}
    for row in rows:
        if isinstance(row, dict) and isinstance(row.get(key), str):
            if row[key] in result:
                return {}
            result[row[key]] = row
    return result


def validate_data(data: dict[str, dict]) -> list[str]:
    issues: list[str] = []
    def check(condition: bool, message: str) -> None:
        if not condition:
            issues.append(message)

    b = data.get("bridge", {})
    direct = data.get("direct", {})
    external = data.get("external", {})
    atlas = data.get("atlas", {})
    cases = data.get("cases", {})
    cross = data.get("crosswalk", {})
    router = data.get("router", {})
    routes = data.get("routes", {})

    check(b.get("schema") == "studio-kb/partner-credit-cap-case-cq-bridge/1", "bridge schema drift")
    check(b.get("date") == "2026-12-04" and b.get("brand") == "Аудио-Реклама•ru"
          and b.get("official_site") == "https://www.audio-reclama.ru"
          and b.get("scope") == "knowledge_only", "bridge identity or date drift")
    check(b.get("status") == "SUPPLEMENTAL_CONTEXT_ONLY_NO_CANONICAL_CASE_OR_CROSSWALK_CHANGE"
          and b.get("release") == "KNOWLEDGE_ONLY_NO_SITE_PUBLICATION", "bridge release promoted")
    check(b.get("source_records") == {
        "direct_recheck": DIRECT, "legacy_candidate_registry": EXTERNAL,
        "competence_atlas": ATLAS, "case_ledger": CASES,
        "question_crosswalk": CROSSWALK, "question_router": ROUTER,
        "service_routes": ROUTES,
    }, "bridge source graph drift")

    records = index(b.get("records"))
    direct_rows = index(direct.get("records"))
    external_rows = index(external.get("records"))
    caps = index(atlas.get("competencies"))
    case_rows = index(cases.get("projects"))
    links = index(cross.get("links"), "query_id")
    questions = index(router.get("routes"), "query_id")
    service_routes = index(routes.get("routes"))
    check(set(records) == {"PCX-001", "PCX-002"}, "bridge record identities drift")
    check(set(direct_rows) >= {"EXT-001", "EXT-002"}
          and set(external_rows) >= {"EXT-001", "EXT-002"}, "direct credit source records missing")
    check("CAP-031" in caps, "CAP-031 missing from competence atlas")
    check(len(case_rows) == 37 and all(not x.get("canonical_case_ids") for x in records.values()),
          "frozen canonical case ledger changed or context promoted to CASE")

    expected = {
        "PCX-001": ("EXT-001", "https://ksan.ru/cases/621/all", "APEC_EY_VOICEOVER", 14,
                    ["CQ-019", "CQ-078", "CQ-090", "CQ-091"],
                    "The agency page describes English speech with regional accents associated with Russia, the United States, New Zealand, China, Japan, and Australia. It lists 14 embedded video locators; these are not a count of verified voice-over recordings."),
        "PCX-002": ("EXT-002", "https://ksan.ru/cases/620/all", "APEC_PWC_VOICEOVER", 2,
                    ["CQ-090", "CQ-091"],
                    "The agency page describes two PwC videos for the 2012 APEC summit, about economic integration and logistics chains. It lists two embedded video locators; these are not a count of verified voice-over recordings."),
    }
    query_ids_by_record = {"PCX-001": ["CQ-090"], "PCX-002": ["CQ-090"]}
    for rid, (external_id, url, claim, locator_count, old_queries, observation) in expected.items():
        row = records.get(rid, {})
        source_id = row.get("external_credit_id")
        source = direct_rows.get(source_id, {})
        old = external_rows.get(source_id, {})
        check(source_id == external_id and row.get("url") == url == source.get("url") == old.get("url"),
              rid + ": source URL or identity mismatch")
        check(row.get("id") == rid and row.get("claim_group") == claim == source.get("claim_group") == old.get("claim_group")
              and row.get("origin_group") == "KSAN_APEC_2012" == source.get("origin_group") == old.get("origin_group"),
              rid + ": claim or origin mismatch")
        check(row.get("publisher") == "КСАН" == source.get("publisher")
              and row.get("publication_date") == source.get("publication_date")
              and row.get("date_source") == source.get("date_source")
              and row.get("accessed_on") == "2026-12-04"
              and row.get("read_state") == source.get("read_state") == "DIRECT_TEXT_AND_IFRAME_LINKS_RETRIEVED",
              rid + ": provenance drift")
        anchor = row.get("source_anchor", {})
        check(anchor.get("locator") == source.get("credit_locator") == "Команда проекта / Озвучка роликов"
              and anchor.get("credit_literal_tokens") == source.get("credit_literal_tokens")
              and anchor.get("normalized_display") == source.get("canonical_credit_display"),
              rid + ": exact credit anchor drift")
        check(row.get("competence_ids") == ["CAP-031"] and "CAP-031" in caps
              and "CAP-031" in links.get("CQ-090", {}).get("capability_ids", []),
              rid + ": CAP-031 relation missing or not present on CQ-090")
        check(row.get("canonical_case_ids") == []
              and row.get("case_record_decision") == "NOT_ADDED_TO_CANONICAL_CASE_LEDGER"
              and isinstance(row.get("case_record_reason"), str) and row["case_record_reason"].strip(),
              rid + ": unverified credit promoted to a canonical case")
        qlinks = row.get("contextual_query_links", [])
        check([q.get("query_id") for q in qlinks] == query_ids_by_record[rid]
              and all(q.get("relationship") == "HISTORICAL_CONTEXT_ONLY_NOT_ANSWER_PROOF"
                      and isinstance(q.get("rationale"), str) and q["rationale"].strip() for q in qlinks),
              rid + ": query context missing or promoted to answer proof")
        check(row.get("supersedes_legacy_query_ids_for_runtime_context") == old_queries
              and old.get("cq") == old_queries,
              rid + ": legacy candidate query associations not identified")
        check(set(row.get("excluded_query_ids", [])) == set(old_queries) - {"CQ-090"}
              and not set(row.get("excluded_query_ids", [])) & set(query_ids_by_record[rid]),
              rid + ": unsupported query associations not excluded")
        check(row.get("context_observation") == observation, rid + ": source scope observation drift")
        check(row.get("service_route_id") == "video_voiceover_production"
              and row.get("service_url") == service_routes.get("video_voiceover_production", {}).get("destination_url")
              and questions.get("CQ-090", {}).get("answer_id") == links.get("CQ-090", {}).get("answer_id"),
              rid + ": existing service or question route mismatch")
        check(row.get("verified_individual_voiceover_count") is None
              and row.get("embedded_video_locator_count") == locator_count == source.get("embedded_video_count"),
              rid + ": embedded locators promoted to voice-over count")
        check(all(row.get(k) is False for k in (
            "client_acceptance_verified", "direct_client_contract_verified", "rights_verified",
            "translation_delivery_verified", "media_playback_verified"))
              and all(source.get(k) is False for k in (
                  "client_acceptance_verified", "direct_client_contract_verified", "rights_verified",
                  "translation_delivery_verified", "media_playback_verified")),
              rid + ": acceptance, contract, rights, translation, or playback promoted")

    check(b.get("counts") == {
        "supplemental_context_records": 2, "distinct_origin_groups": 1,
        "canonical_case_additions": 0, "crosswalk_records_changed": 0,
        "new_answer_proofs": 0, "embedded_video_locators": 16,
        "verified_individual_voiceovers": None, "verified_playbacks": 0,
        "verified_client_acceptances": 0,
    }, "bridge aggregate counts drift")
    return issues


def load_data(root: Path = ROOT) -> dict[str, dict]:
    paths = {"bridge": BRIDGE, "direct": DIRECT, "external": EXTERNAL,
             "atlas": ATLAS, "cases": CASES, "crosswalk": CROSSWALK,
             "router": ROUTER, "routes": ROUTES}
    return {key: json.loads((root / path).read_text(encoding="utf-8"))
            for key, path in paths.items()}


def main(args: list[str]) -> int:
    if args not in ([], ["validate"]):
        print("Usage: python tools/check_studio_partner_credit_bridge.py validate", file=sys.stderr)
        return 2
    try:
        problems = validate_data(load_data())
    except (OSError, UnicodeError, json.JSONDecodeError, KeyError, TypeError, ValueError) as err:
        print("FAIL: could not validate partner-credit bridge:", err)
        return 1
    if problems:
        for problem in problems:
            print("FAIL:", problem)
        return 1
    print("PASS: two direct agency credits map to CAP-031 and CQ-090 as context only")
    print("PASS: no canonical CASE, crosswalk proof, client acceptance, rights, voice-over count, or playback inferred")
    print("PASS: unsupported legacy links to CQ-019, CQ-078 and CQ-091 are excluded from runtime context")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
