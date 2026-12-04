"""Read-only partner credits; distinguish production attribution from delivery proof."""
import re

PARTNER = "knowledge/STUDIO_PARTNER_CREDIT_DIRECT_RECHECK.v1.json"
EXTERNAL = "research/industry-authority/data/external_production_credits.v1.json"
BRIDGE = "knowledge/STUDIO_PARTNER_CREDIT_CAP_CASE_CQ_BRIDGE_2026-12-04.v1.json"
FILES = (PARTNER, EXTERNAL, BRIDGE)
EXPECTED = {
    "EXT-001": ("APEC_EY_VOICEOVER", "https://ksan.ru/cases/621/all", 14,
                ["CQ-019", "CQ-078", "CQ-090", "CQ-091"]),
    "EXT-002": ("APEC_PWC_VOICEOVER", "https://ksan.ru/cases/620/all", 2,
                ["CQ-090", "CQ-091"]),
}
TASKS = {
    "international_business_video_voiceover": ("APEC_BUSINESS_VIDEO", ("EXT-001", "EXT-002")),
    "regional_english_voiceover": ("APEC_EY_REGIONAL_ENGLISH", ("EXT-001",)),
}

def require(ok, message):
    if not ok:
        raise ValueError(message)

def validate(partner, external, bridge):
    rows = partner["records"]
    prior = {x["id"]: x for x in external["records"]}
    bridge_rows = {x["external_credit_id"]: x for x in bridge["records"]}
    require(len(rows) == 2 and {x["id"] for x in rows} == set(EXPECTED),
            "partner credit identity drift")
    require(partner["release"] == "KNOWLEDGE_ONLY_NO_SITE_PUBLICATION",
            "partner credit release promoted")
    require(bridge["schema"] == "studio-kb/partner-credit-cap-case-cq-bridge/1"
            and bridge["date"] == "2026-12-04"
            and bridge["status"] == "SUPPLEMENTAL_CONTEXT_ONLY_NO_CANONICAL_CASE_OR_CROSSWALK_CHANGE"
            and bridge["release"] == "KNOWLEDGE_ONLY_NO_SITE_PUBLICATION"
            and len(bridge_rows) == 2,
            "partner credit CAP/CASE/CQ bridge identity or release drift")
    output, ids = {}, []
    for row in rows:
        ident = row["id"]
        claim, url, count, cqs = EXPECTED[ident]
        old = prior[ident]
        scoped = bridge_rows.get(ident)
        require(scoped is not None, "partner credit context bridge missing")
        query_ids = [x["query_id"] for x in scoped["contextual_query_links"]]
        require(row["claim_group"] == old["claim_group"] == claim
                and row["url"] == old["url"] == url
                and row["origin_group"] == old["origin_group"] == "KSAN_APEC_2012"
                and old["cq"] == cqs and old["routes"] == ["video_voiceover_production"]
                and row["publisher"] == old["publisher"] == "КСАН"
                and row["read_state"] == "DIRECT_TEXT_AND_IFRAME_LINKS_RETRIEVED"
                and row["evidence_class"] == "PARTICIPATING_AGENCY_EXPLICIT_HISTORICAL_CREDIT"
                and row["credit_locator"] == "Команда проекта / Озвучка роликов"
                and row["canonical_credit_display"] == "Студия Аудио-Реклама•ru"
                and row["credit_literal_tokens"] == ["Студия ", "audio", "-", "reclama", ".", "ru"],
                "partner credit identity or origin drift")
        require(scoped["id"] == ("PCX-001" if ident == "EXT-001" else "PCX-002")
                and scoped["claim_group"] == claim and scoped["url"] == url
                and scoped["origin_group"] == row["origin_group"]
                and scoped["competence_ids"] == ["CAP-031"]
                and scoped["canonical_case_ids"] == []
                and scoped["case_record_decision"] == "NOT_ADDED_TO_CANONICAL_CASE_LEDGER"
                and scoped["source_anchor"]["locator"] == row["credit_locator"]
                and scoped["source_anchor"]["credit_literal_tokens"] == row["credit_literal_tokens"]
                and scoped["source_anchor"]["normalized_display"] == row["canonical_credit_display"]
                and scoped["supersedes_legacy_query_ids_for_runtime_context"] == cqs
                and query_ids == ["CQ-090"]
                and scoped["excluded_query_ids"] == (["CQ-019", "CQ-078", "CQ-091"]
                    if ident == "EXT-001" else ["CQ-091"]),
                "partner credit bridge relation or exact scope drift")
        require(row["verified_individual_voiceover_count"] is None
                and row["embedded_video_count"] == count
                and len(row["embedded_video_ids"]) == count
                and all(re.fullmatch(r"[A-Za-z0-9_-]{11}", x) for x in row["embedded_video_ids"])
                and all(row[x] is False for x in ("client_acceptance_verified",
                    "direct_client_contract_verified", "rights_verified",
                    "translation_delivery_verified", "media_playback_verified")),
                "partner credit scope promoted")
        ids.extend(row["embedded_video_ids"])
        output[ident] = {
            "id": ident, "origin_group": row["origin_group"], "claim_group": claim,
            "source_url": url, "publisher": row["publisher"], "publication_date": row["publication_date"],
            "credit": row["canonical_credit_display"], "credit_locator": row["credit_locator"],
            "recorded_project_context": row["project_context"], "evidence_class": row["evidence_class"],
            "access_extent": row["read_state"], "historical_limit": old["limit"],
            "embedded_video_locator_count": count, "verified_individual_voiceover_count": None,
            "supplemental_context_id": scoped["id"],
            "competence_ids": scoped["competence_ids"],
            "canonical_case_ids": scoped["canonical_case_ids"],
            "source_anchor_locator": scoped["source_anchor"]["locator"],
            "contextual_query_ids": query_ids,
            "query_scope": "HISTORICAL_CONTEXT_ONLY_NOT_ANSWER_PROOF",
            "reported_spoken_language": "en" if ident == "EXT-001" else None,
            "reported_accent_country_context": ["RU", "US", "NZ", "CN", "JP", "AU"] if ident == "EXT-001" else None,
            "verified_native_speaker_count": None, "translation_delivery_verified": False,
            "direct_client_contract_verified": False, "client_acceptance_verified": False,
            "rights_verified": False, "media_playback_verified": False, "current_relationship_verified": False,
            "ready_to_publish": False, "ledger": PARTNER,
        }
    require(len(ids) == len(set(ids)) == 16 and partner["counts"] == {
        "agency_credit_claim_groups": 2, "agency_credit_origin_groups": 1, "embedded_video_ids": 16,
        "verified_playback_count": 0, "new_independent_end_customer_acceptances": 0},
        "partner origin or locator count drift")
    return output

def for_task(task, records):
    mapping = TASKS.get(task["id"])
    selector = task.get("partner_credit_context")
    require((mapping is None and selector is None and task["evidence_mode"] != "PARTNER_CREDIT_NAMED_SUPPLEMENT")
            or (mapping is not None and selector == mapping[0]
                and task["evidence_mode"] == "PARTNER_CREDIT_NAMED_SUPPLEMENT"
                and task["route_id"] == "video_voiceover_production" and not task["case_ids"]),
            "unsafe partner credit selector")
    return [records[i] for i in mapping[1]] if mapping else []

def for_query(query_id, records):
    selected = [row for row in records.values() if query_id in row["contextual_query_ids"]]
    return {"status": "HISTORICAL_PARTNER_CREDIT_CONTEXT" if selected else "NO_MAPPED_PARTNER_CREDIT_CONTEXT",
            "records": selected, "distinct_origin_groups": len({r["origin_group"] for r in selected}),
            "relationship": "PRODUCTION_CONTEXT_NOT_PROOF_OF_TECHNICAL_ANSWER_OR_TRANSLATION",
            "independent_proof_of_answer": False, "publication_allowed": False,
            "current_ai_citation_rate": None}
