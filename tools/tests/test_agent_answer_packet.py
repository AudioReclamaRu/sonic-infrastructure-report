"""Positive and adversarial tests of read-only evidence packets, not science approval."""
from __future__ import annotations

import contextlib
import copy
import io
import json
import unittest

from tools.agent_answer_packet import (
    BRIDGE, CLAIMS, CROSSWALK, PRIORITY_AUDIT, ROUTER,
    PacketError, check_graph, load_sources, main, make_packet,
)


from tools.professional_query_context import CONTEXT, PROFESSIONAL, ARCHIVE
from tools.dzen_professional_lineage import LEDGER as EDITORIAL_LEDGER
from tools.answer_source_resolver import (
    PACKS, STUDIO_SOURCES, STUDIO_CASES, PROJECT_PAGE_OBSERVATIONS,
    ATLAS, MUSEUM, PUBLIC_REVIEW,
)


class TestAgentAnswerPacket(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.base = load_sources()

    def setUp(self):
        self.data = copy.deepcopy(self.base)

    def packet(self, qid="CQ-036"):
        return make_packet(qid, self.data)

    def test_all_136_and_16_psy_join(self):
        self.assertEqual(check_graph(self.data), (136, 16))

    def test_first_question_exact_draft(self):
        p = self.packet("CQ-001")
        self.assertEqual(p["draft_answer"]["source_answer_id"], "BRS-CQ-001")
        self.assertEqual(p["draft_answer"]["status"], "DRAFT_NEEDS_HUMAN_REVIEW")
        self.assertFalse(p["release_gate"]["ready_to_publish"])

    def test_last_question_available_not_released(self):
        p = self.packet("CQ-136")
        self.assertEqual(p["query_id"], "CQ-136")
        self.assertEqual(p["release_gate"]["site_publication"], "NOT_AUTHORIZED")

    def test_science_not_present_does_not_mean_no_evidence(self):
        p = self.packet("CQ-001")
        self.assertEqual(p["psychoacoustic_source_boundary"]["status"],
                         "NO_ADDITIONAL_PSY_BRIDGE_NOT_EVIDENCE_ABSENCE")

    def test_conference_review_not_peer_review(self):
        p = self.packet("CQ-036")
        row = p["psychoacoustic_source_boundary"]
        self.assertEqual(row["support_type"], "MYTH_CORRECTION_ONLY")
        self.assertEqual(row["reviewed_claims"][0]["internal_evidence_grade_not_formal_grade"], "C")
        self.assertEqual(row["reviewed_claims"][0]["verification_access"],
                         "ORIGINAL_CONFERENCE_LAY_TEXT_READ")
        self.assertFalse(row["publication_allowed"])

    def test_clinical_alarms_not_proof_of_retail(self):
        p = self.packet("CQ-122")
        science = p["psychoacoustic_source_boundary"]
        self.assertEqual(science["support_type"], "ANALOGY_NO_TRANSFER")
        self.assertIn("клинического", science["prohibited_inference"])

    def test_original_and_proposed_routes_are_distinct(self):
        p = self.packet("CQ-001")
        self.assertEqual(p["live_site"]["source_router_service_url"],
                         "https://www.audio-reclama.ru/audio/radioroliki-zakaz.html")
        self.assertEqual(p["relevant_studio_context"]["curated_candidate_service_url"],
                         "https://www.audio-reclama.ru/zakaz-scenariya.html")
        self.assertEqual(p["live_site"]["live_page_and_indexing_verified"], "NOT_EXECUTED")

    def test_presentation_route_uses_specialist_service_not_generic_video(self):
        p = self.packet("CQ-089")
        ctx = p["relevant_studio_context"]
        self.assertEqual(ctx["service_route_id"], "presentation_voiceover_production")
        self.assertEqual(ctx["curated_candidate_service_url"],
                         "https://www.audio-reclama.ru/audio/ozvuchivanie-prezentatsii.html")
        self.assertEqual(p["live_site"]["source_router_service_url"],
                         "https://www.audio-reclama.ru")
        self.assertIn("CAP-072", ctx["capability_reference_ids"])
        self.assertIn("SRC-008", ctx["contextual_source_reference_ids"])
        self.assertTrue({"CASE-031", "CASE-032", "CASE-033", "CASE-034"}.issubset(
            ctx["illustrative_case_reference_ids"]))
        self.assertEqual(ctx["actual_client_outcome"], "NOT_MEASURED")
        self.assertFalse(p["release_gate"]["ready_to_publish"])

    def test_case_is_not_performance_proof(self):
        p = self.packet("CQ-001")
        self.assertEqual(p["relevant_studio_context"]["actual_client_outcome"], "NOT_MEASURED")
        self.assertEqual(p["relevant_studio_context"]["provenance"],
                         "CURATED_ASSOCIATIONS_ARE_NOT_INDEPENDENT_PROOF")

    def test_corporate_ivr_returns_large_actual_project_claims(self):
        for qid, expected in (("CQ-065", {"CASE-007": 500, "CASE-010": 1500}),
                              ("CQ-071", {"CASE-007": 500, "CASE-010": 1500, "CASE-014": 13000})):
            c = self.packet(qid)["resolved_reference_context"]["studio_sources"]["illustrative_cases"]
            by_id = {row["id"]: row for row in c}
            for cid, value in expected.items():
                p = by_id[cid]["pinned_project_evidence"]
                self.assertEqual(p["quantity"], {"unit": "audio_files", "relation": "greater_than", "value": value})
                self.assertFalse(p["independent_client_acceptance_verified"])
        self.assertFalse(self.packet("CQ-071")["release_gate"]["ready_to_publish"])

    def test_direct_project_page_anchors_flow_only_with_mapped_cases(self):
        expected = {
            "CQ-001": {"CASE-001"},
            "CQ-017": {"CASE-002", "CASE-004"},
            "CQ-082": {"CASE-008"},
            "CQ-090": {"CASE-011"},
        }
        for query_id, case_ids in expected.items():
            cases = self.packet(query_id)["resolved_reference_context"]["studio_sources"]["illustrative_cases"]
            by_id = {row["id"]: row for row in cases}
            for case_id in case_ids:
                observation, = by_id[case_id]["official_page_observations"]
                self.assertEqual(observation["case_id"], case_id)
                self.assertEqual(observation["response"]["status_code"], 200)
                self.assertEqual(observation["source_class"], "FIRST_PARTY_PROJECT_PAGE_CONTENT")
                self.assertFalse(observation["independent_claim_verification"])
                self.assertFalse(observation["client_acceptance_verified"])
                self.assertFalse(observation["current_contract_verified"])
                self.assertFalse(observation["rights_verified"])
                self.assertFalse(observation["media_playback_verified"])
                self.assertEqual(observation["site_publication"], "NOT_AUTHORIZED")

        selected = {"CASE-001", "CASE-002", "CASE-004", "CASE-008", "CASE-011"}
        untouched_query = next(
            row["query_id"] for row in self.data[CROSSWALK]["links"]
            if not selected.intersection(row["contextual_case_ids"])
        )
        untouched_cases = self.packet(untouched_query)["resolved_reference_context"]["studio_sources"]["illustrative_cases"]
        self.assertTrue(all(not row["official_page_observations"] for row in untouched_cases))

        covered_queries = {
            row["query_id"] for row in self.data[CROSSWALK]["links"]
            if selected.intersection(row["contextual_case_ids"])
        }
        self.assertEqual(len(covered_queries), 56)

    def test_project_page_observation_cannot_change_source_or_be_promoted(self):
        records = self.data[PROJECT_PAGE_OBSERVATIONS]["records"]
        records[0]["source_id"] = "SRC-018"
        with self.assertRaises(PacketError):
            self.packet("CQ-001")

        self.data = copy.deepcopy(self.base)
        record = next(row for row in self.data[PROJECT_PAGE_OBSERVATIONS]["records"]
                      if row["case_id"] == "CASE-001")
        record["independent_claim_verification"] = True
        with self.assertRaises(PacketError):
            self.packet("CQ-001")

    def test_project_page_quote_and_title_stay_short(self):
        record = next(row for row in self.data[PROJECT_PAGE_OBSERVATIONS]["records"]
                      if row["case_id"] == "CASE-002")
        record["response"]["page_title"] = " ".join(["phrase"] * 12)
        with self.assertRaisesRegex(PacketError, "quotation exceeds"):
            self.packet("CQ-017")

    def test_localization_packet_recovers_braun_full_language_work(self):
        cases = self.packet("CQ-078")["resolved_reference_context"]["studio_sources"]["illustrative_cases"]
        p = next(x["pinned_project_evidence"] for x in cases if x["id"] == "CASE-003")
        self.assertEqual(p["target_languages"], ["hu", "sk", "pl", "am", "lv", "lt"])
        self.assertIn("language_monitoring", p["production_stages"])
        self.assertFalse(p["rights_for_republication_verified"])

    def test_missing_query_raises(self):
        with self.assertRaises(PacketError):
            self.packet("CQ-999")

    def test_path_traversal_query_rejected(self):
        for s in ("../../secrets", "CQ-036/../../", "CQ-036\n", "", "PSY-P19"):
            with self.subTest(value=s), self.assertRaises(PacketError):
                self.packet(s)

    def test_duplicate_router_id_fails(self):
        self.data[ROUTER]["routes"][1]["query_id"] = "CQ-001"
        with self.assertRaisesRegex(PacketError, "duplicate"):
            check_graph(self.data)

    def test_missing_crosswalk_id_fails(self):
        self.data[CROSSWALK]["links"].pop()
        with self.assertRaisesRegex(PacketError, "136 records"):
            self.packet("CQ-001")

    def test_drifted_answer_link_fails(self):
        self.data[CROSSWALK]["links"][0]["answer_id"] = "HALLUCINATED"
        with self.assertRaisesRegex(PacketError, "crosswalk answer_id"):
            self.packet("CQ-001")

    def test_drifted_service_url_rejected(self):
        self.data[CROSSWALK]["links"][0]["service_url"] = "https://audio.plus/"
        with self.assertRaisesRegex(PacketError, "invalid canonical"):
            self.packet("CQ-001")

    def test_false_site_publication_fails(self):
        self.data[ROUTER]["routes"][0]["site_publication"] = "PUBLIC"
        with self.assertRaisesRegex(PacketError, "improperly promoted"):
            self.packet("CQ-001")

    def test_false_human_review_fails(self):
        self.data[ROUTER]["routes"][0]["human_review"] = "PASSED"
        with self.assertRaisesRegex(PacketError, "improperly promoted"):
            self.packet("CQ-001")

    def test_false_query_demand_fails(self):
        self.data[ROUTER]["routes"][0]["query_volume"] = "HIGH"
        with self.assertRaisesRegex(PacketError, "improperly promoted"):
            self.packet("CQ-001")

    def test_scientific_evidence_grade_drift_fails(self):
        bridge = next(x for x in self.data[BRIDGE]["routes"] if x["query_id"] == "CQ-036")
        bridge["claim_refs"][0]["evidence_grade"] = "A"
        with self.assertRaisesRegex(PacketError, "claim or science-grade drift"):
            self.packet("CQ-036")

    def test_claim_source_url_swap_fails(self):
        bridge = next(x for x in self.data[BRIDGE]["routes"] if x["query_id"] == "CQ-036")
        bridge["claim_refs"][0]["primary_source_url"] = "https://example.invalid"
        with self.assertRaisesRegex(PacketError, "claim or science-grade drift"):
            self.packet("CQ-036")

    def test_fake_full_text_access_fails(self):
        bridge = next(x for x in self.data[BRIDGE]["routes"] if x["query_id"] == "CQ-036")
        bridge["claim_refs"][0]["source_type"] = "INDEPENDENT_PEER_REVIEWED"
        with self.assertRaisesRegex(PacketError, "falsely promoted"):
            self.packet("CQ-036")

    def test_unsafe_priming_never_routed(self):
        bridge = next(x for x in self.data[BRIDGE]["routes"] if x["query_id"] == "CQ-040")
        bridge["claim_refs"].append({
            "claim_id": "PSY-P23", "evidence_grade": "D",
            "primary_source_url": self.data[CLAIMS]["claims"][22]["sources"][0],
            "safety_policy": "BLOCK_COVERT_MANIPULATION",
            "source_type": "PUBLISHER_ABSTRACT_RESTRICTED_ARTICLE",
        })
        with self.assertRaisesRegex(PacketError, "prohibited scientific claim"):
            self.packet("CQ-040")

    def test_unsafe_exposure_policy_removed_fails(self):
        self.data[BRIDGE]["blocked_claim_ids_for_public_buyer_routing"].remove("PSY-P19")
        with self.assertRaisesRegex(PacketError, "unsafe psychoacoustic evidence policy"):
            self.packet("CQ-036")

    def test_priority_audit_scope_cannot_be_faked(self):
        priority = next(x for x in self.data[PRIORITY_AUDIT]["records"]
                        if x["claim_id"] == "PSY-P06")
        priority["access_level"] = "INDEPENDENT_COMPLETE_META_ANALYSIS"
        with self.assertRaisesRegex(PacketError, "falsely promoted"):
            self.packet("CQ-036")

    def test_cli_json_machine_consumable_and_deterministic(self):
        buf1, buf2 = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(buf1):
            code1 = main(["--query-id", "CQ-040"])
        with contextlib.redirect_stdout(buf2):
            code2 = main(["--query-id", "CQ-040"])
        self.assertEqual((code1, code2), (0, 0))
        self.assertEqual(buf1.getvalue(), buf2.getvalue())
        payload = json.loads(buf1.getvalue())
        self.assertEqual(payload["query_id"], "CQ-040")
        self.assertFalse(payload["release_gate"]["automatic_client_reply_permitted"])

    def test_cli_unknown_id_fail_closed(self):
        with contextlib.redirect_stdout(io.StringIO()):
            status = main(["--query-id", "CQ-000"])
        self.assertEqual(status, 1)

    def test_professional_context_all_routes(self):
        mapped = []
        for row in self.data[ROUTER]["routes"]:
            ctx = self.packet(row["query_id"])["professional_source_context"]
            if ctx["credits"]:
                mapped.append(row["query_id"])
            self.assertFalse(ctx["automatic_client_reply_permitted"])
            self.assertFalse(ctx["rights_verified"])
        self.assertEqual(mapped, ["CQ-015", "CQ-017", "CQ-018", "CQ-019", "CQ-023",
                                  "CQ-057", "CQ-058", "CQ-060", "CQ-061", "CQ-063",
                                  "CQ-064", "CQ-071", "CQ-076", "CQ-077", "CQ-078"])

    def test_professional_context_keeps_author_and_project_roles_distinct(self):
        author = self.packet("CQ-076")["professional_source_context"]
        self.assertEqual({x["role"] for x in author["credits"]}, {"AUTHOR"})
        self.assertEqual(len(author["credits"]), 2)
        self.assertTrue(all(x["source_blob_sha"] for x in author["credits"]))
        bilingual = self.packet("CQ-061")["professional_source_context"]
        self.assertEqual({x["role"] for x in bilingual["credits"]}, {"VOICE_PERFORMER"})
        self.assertEqual(len(bilingual["credits"]), 2)
        self.assertEqual(len({x["source_url"] for x in bilingual["credits"]}), 1)

    def test_timbre_author_context_does_not_validate_science(self):
        p = self.packet("CQ-017")
        h = p["professional_source_context"]
        self.assertEqual(len(h["credits"]), 1)
        c = h["credits"][0]
        self.assertEqual(c["reference"], "PCC-024")
        self.assertEqual(c["role"], "AUTHOR")
        self.assertEqual(c["professional_name_label"], "Ольга Дадишкилиани")
        self.assertTrue(c["not_proof_of_answer_claims"])
        self.assertIn("не обещать эффект рекламы", h["limits"])
        self.assertFalse(p["release_gate"]["ready_to_publish"])

    def test_timbre_byline_does_not_replace_casting_credits(self):
        h = self.packet("CQ-019")["professional_source_context"]
        self.assertEqual(len(h["credits"]), 9)
        self.assertEqual(sum(c["role"] == "AUTHOR" for c in h["credits"]), 1)
        self.assertTrue(any(c["registry"] == "AUTH-009" for c in h["credits"]))

    def test_professional_context_university_access_not_promoted(self):
        ctx = self.packet("CQ-077")["professional_source_context"]
        academic = next(x for x in ctx["credits"] if x["role"] == "WORKSHOP_INSTRUCTOR")
        self.assertEqual(academic["source_access"], "INDEXED_PAGE_TEXT_DIRECT_CACHE_MISS")
        self.assertTrue(academic["not_proof_of_answer_claims"])

    def test_professional_missing_context_is_not_absence(self):
        ctx = self.packet("CQ-136")["professional_source_context"]
        self.assertEqual(ctx["status"], "NO_MAPPED_PROFESSIONAL_CONTEXT_NOT_EVIDENCE_ABSENCE")
        self.assertEqual(ctx["credits"], [])

    def test_professional_role_drift_blocks(self):
        self.data[CONTEXT]["routes"][0]["refs"][0]["role"] = "AUTHOR"
        with self.assertRaisesRegex(PacketError, "role or evidence drift"):
            self.packet("CQ-018")

    def test_professional_candidate_not_promoted(self):
        route = next(x for x in self.data[CONTEXT]["routes"] if x["query_id"] == "CQ-019")
        route["refs"].append({"registry": "AUTH-009", "post_id": "XkmXwLtKbTaLjYMR",
                              "person_id": "AP-001", "work": "DOCUMENTARY",
                              "role": "UNSPECIFIED_CREDIT", "evidence": "CANDIDATE"})
        with self.assertRaisesRegex(PacketError, "ambiguous archive credit"):
            self.packet("CQ-019")

    def test_professional_orphan_query_blocks(self):
        self.data[CONTEXT]["routes"][0]["query_id"] = "CQ-999"
        with self.assertRaisesRegex(PacketError, "orphan professional query"):
            self.packet("CQ-001")

    def test_professional_duplicate_reference_blocks(self):
        r = self.data[CONTEXT]["routes"][0]
        r["refs"].append(copy.deepcopy(r["refs"][0]))
        with self.assertRaisesRegex(PacketError, "duplicate professional route credit"):
            self.packet("CQ-018")

    def test_professional_policy_promotion_blocks(self):
        self.data[CONTEXT]["policy"]["rights_verified"] = True
        with self.assertRaisesRegex(PacketError, "professional context policy changed"):
            self.packet("CQ-018")

    def test_editorial_coverage_exact(self):
        matches = [self.packet(row["query_id"])["editorial_source_context"]["matches"]
                   for row in self.data[ROUTER]["routes"]]
        self.assertEqual(sum(bool(x) for x in matches), 85)
        self.assertEqual(sum(len(x) for x in matches), 175)
        self.assertEqual(len({m["unit"]["id"] for ms in matches for m in ms}), 62)
        self.assertEqual(len({m["post_id"] for ms in matches for m in ms}), 31)

    def test_editorial_and_science_are_separate(self):
        packet = self.packet("CQ-033")
        h = packet["editorial_source_context"]
        self.assertEqual(h["status"], "HISTORICAL_EDITORIAL_CONTEXT_NOT_ANSWER_PROOF")
        self.assertFalse(h["independent_proof_of_answer"])
        self.assertFalse(h["publication_allowed"])
        m = h["matches"][0]
        self.assertEqual(m["unit"]["id"], "EDK-008")
        self.assertIn("не доказана", m["unit"]["prohibited_transfer"])
        self.assertEqual(m["unit"]["method_status"], "PROPOSED_NOT_EXECUTED")
        self.assertTrue(m["source_url"].startswith("https://dzen.ru/a/"))
        self.assertEqual(len(m["source_blob"]), 40)
        self.assertNotIn("pinned_source_url", m)
        self.assertTrue(packet["psychoacoustic_source_boundary"]["reviewed_claims"])

    def test_new_editorial_localization_context_keeps_claims_separate(self):
        p = self.packet("CQ-074")
        h = p["editorial_source_context"]
        self.assertEqual({m["unit"]["id"] for m in h["matches"]}, {"EDK-019", "EDK-044", "EDK-049"})
        self.assertIn("гражданства", h["matches"][0]["unit"]["prohibited_transfer"])
        self.assertFalse(h["independent_proof_of_answer"])
        self.assertFalse(p["release_gate"]["ready_to_publish"])

    def test_new_editorial_ivr_music_is_not_a_requirement(self):
        h = self.packet("CQ-064")["editorial_source_context"]
        self.assertEqual({m["unit"]["id"] for m in h["matches"]}, {"EDK-026"})
        self.assertIn("Не считать музыку обязательной", h["matches"][0]["unit"]["prohibited_transfer"])

    def test_new_editorial_source_defect_preserved(self):
        h = self.packet("CQ-121")["editorial_source_context"]
        m = next(x for x in h["matches"] if x["unit"]["id"] == "EDK-023")
        self.assertIn("редакционный хвост", m["unit"]["source_locator"])
        self.assertIn("не восстанавливать догадкой", m["unit"]["prohibited_transfer"])

    def test_music_license_history_does_not_grant_rights(self):
        p = self.packet("CQ-052")
        h = p["editorial_source_context"]
        self.assertEqual({m["unit"]["id"] for m in h["matches"]}, {"EDK-027"})
        self.assertIn("не доказывает автоматического перехода всех прав", h["matches"][0]["unit"]["prohibited_transfer"])
        self.assertFalse(h["independent_proof_of_answer"])
        self.assertFalse(h["publication_allowed"])

    def test_brand_voice_history_not_recognition_result(self):
        p = self.packet("CQ-048")
        m = p["editorial_source_context"]["matches"][0]
        self.assertEqual(m["unit"]["id"], "EDK-030")
        self.assertIn("не валидирует идентичность голоса", m["unit"]["prohibited_transfer"])
        self.assertEqual(m["unit"]["method_status"], "PROPOSED_NOT_EXECUTED")

    def test_script_history_preserves_material_terms(self):
        h = self.packet("CQ-009")["editorial_source_context"]
        m = next(x for x in h["matches"] if x["unit"]["id"] == "EDK-032")
        self.assertIn("Не скрывать существенные условия", m["unit"]["prohibited_transfer"])
        self.assertEqual(m["unit"]["independent_evidence"], "NOT_ESTABLISHED_BY_ARTICLE")

    def test_breathing_context_not_medical_advice(self):
        p = self.packet("CQ-032")
        h = p["editorial_source_context"]
        self.assertEqual({m["unit"]["id"] for m in h["matches"]}, {"EDK-037", "EDK-038", "EDK-052"})
        self.assertTrue(all(m["unit"]["method_status"] == "PROPOSED_NOT_EXECUTED" for m in h["matches"]))
        self.assertTrue(all("Не" in m["unit"]["prohibited_transfer"] for m in h["matches"]))
        self.assertFalse(h["independent_proof_of_answer"])
        self.assertFalse(h["publication_allowed"])

    def test_directed_voice_context_keeps_versions_and_limits(self):
        h = self.packet("CQ-030")["editorial_source_context"]
        self.assertEqual({m["unit"]["id"] for m in h["matches"]}, {"EDK-035", "EDK-036", "EDK-037", "EDK-051"})
        m = next(x for x in h["matches"] if x["unit"]["id"] == "EDK-036")
        self.assertIn("версии дублей", m["unit"]["proposed_production_check"])
        self.assertIn("медицинский эффект", m["unit"]["prohibited_transfer"])

    def test_reviewed_breathing_limits_cannot_be_weakened(self):
        m = next(u for a in self.data[EDITORIAL_LEDGER]["articles"]
                 for u in a["units"] if u["id"] == "EDK-038")
        m["prohibited_transfer"] = "Проверять применимость перед записью."
        with self.assertRaisesRegex(PacketError, "reviewed safety boundary changed"):
            self.packet("CQ-136")

    def test_infrastructure_editorial_context_is_not_deployment(self):
        p = self.packet("CQ-083")
        h = p["editorial_source_context"]
        self.assertEqual({m["unit"]["id"] for m in h["matches"]}, {"EDK-040"})
        self.assertIn("Не заявлять существующий CI/CD", h["matches"][0]["unit"]["prohibited_transfer"])
        self.assertFalse(h["independent_proof_of_answer"])
        self.assertFalse(p["release_gate"]["ready_to_publish"])

    def test_indoor_context_is_not_sales_evidence(self):
        p = self.packet("CQ-122")
        h = p["editorial_source_context"]
        self.assertEqual({m["unit"]["id"] for m in h["matches"]}, {"EDK-061"})
        self.assertIn("Не переносить старые проценты роста продаж", h["matches"][0]["unit"]["prohibited_transfer"])
        self.assertEqual(p["psychoacoustic_source_boundary"]["support_type"], "ANALOGY_NO_TRANSFER")

    def test_ivr_author_and_repeat_credit_keep_source_identity(self):
        h = self.packet("CQ-057")["professional_source_context"]
        by_id = {c["reference"]: c for c in h["credits"] if c["registry"] == "AUTH-008"}
        self.assertEqual(by_id["PCC-025"]["professional_name_label"], "Андрей Алексеев")
        self.assertEqual(by_id["PCC-025"]["role"], "AUTHOR")
        self.assertEqual(by_id["PCC-026"]["professional_name_label"], "Александр Головчанский")
        self.assertEqual(by_id["PCC-026"]["role"], "VOICE_PERFORMER")
        self.assertEqual(by_id["PCC-013"]["professional_name_label"], by_id["PCC-027"]["professional_name_label"])
        self.assertNotEqual(by_id["PCC-013"]["source_url"], by_id["PCC-027"]["source_url"])
        self.assertTrue(all(c["not_proof_of_answer_claims"] for c in by_id.values()))
        self.assertFalse(h["rights_verified"])

    def test_professional_context_exact_link_count(self):
        all_credits = [c for row in self.data[ROUTER]["routes"]
                       for c in self.packet(row["query_id"])["professional_source_context"]["credits"]]
        self.assertEqual(len(all_credits), 46)
        self.assertEqual(len({(c["registry"], str(c["reference"])) for c in all_credits}), 28)

    def test_editorial_no_mapping_not_absence(self):
        h = self.packet("CQ-136")["editorial_source_context"]
        self.assertEqual(h["status"], "NO_MAPPED_EDITORIAL_CONTEXT_NOT_EVIDENCE_ABSENCE")
        self.assertEqual(h["matches"], [])

    def test_editorial_source_swap_blocks_all_packets(self):
        self.data[EDITORIAL_LEDGER]["articles"][0]["source_url"] = "https://example.invalid"
        with self.assertRaisesRegex(PacketError, "source locator drift"):
            self.packet("CQ-136")

    def test_editorial_proposed_test_not_promoted(self):
        self.data[EDITORIAL_LEDGER]["articles"][0]["units"][0]["method_status"] = "PASS"
        with self.assertRaisesRegex(PacketError, "unit evidence falsely promoted"):
            self.packet("CQ-017")

    def test_editorial_unknown_question_blocks(self):
        self.data[EDITORIAL_LEDGER]["articles"][0]["units"][0]["cq_ids"].append("CQ-999")
        with self.assertRaisesRegex(PacketError, "unknown or duplicate cq_ids"):
            self.packet("CQ-017")

    def test_editorial_unsafe_asset_blocks(self):
        self.data[EDITORIAL_LEDGER]["articles"][0]["units"][0]["method_asset"] = "../secret"
        with self.assertRaisesRegex(PacketError, "missing or unsafe method asset"):
            self.packet("CQ-017")

    def test_editorial_missing_limit_blocks(self):
        self.data[EDITORIAL_LEDGER]["articles"][0]["units"][0]["prohibited_transfer"] = ""
        with self.assertRaisesRegex(PacketError, "missing observation, check or limitation"):
            self.packet("CQ-017")

    def test_resolved_direct_references_match_original_answers(self):
        for row in self.data[ROUTER]["routes"]:
            ctx = self.packet(row["query_id"])["resolved_reference_context"]["answer_sources"]
            self.assertEqual(ctx["original_answer_id"], row["answer_id"])
            self.assertEqual([r["reference_id"] for r in ctx["direct_references"]], row["evidence_refs"])
            self.assertFalse(ctx["publication_allowed"])
            self.assertFalse(ctx["independent_proof_of_answer"])
            self.assertTrue(all(not r["live_rechecked"] for r in ctx["direct_references"]))

    def test_loudness_standard_is_resolved_without_delivery_claim(self):
        ctx = self.packet("CQ-101")["resolved_reference_context"]["answer_sources"]
        by_id = {r["reference_id"]: r for r in ctx["direct_references"]}
        self.assertIn("P-BS1770", by_id)
        self.assertEqual(by_id["P-BS1770"]["source_url"], "https://www.itu.int/rec/R-REC-BS.1770/en")
        self.assertFalse(by_id["P-BS1770"]["independent_outcome_proof"])

    def test_ivr_pack_background_not_automatically_answer_evidence(self):
        ctx = self.packet("CQ-067")["resolved_reference_context"]["answer_sources"]
        self.assertTrue(ctx["direct_references"])
        self.assertTrue(ctx["pack_background_not_answer_proof"])
        self.assertTrue(all(r["relationship"] == "PACK_LEVEL_NOT_ASSIGNED_TO_INDIVIDUAL_ANSWER"
                            for r in ctx["pack_background_not_answer_proof"]))
        self.assertEqual(ctx["explicit_external_references"], [])

    def test_museum_samples_and_owner_attestation_not_merged(self):
        ctx = self.packet("CQ-115")["resolved_reference_context"]
        museum = ctx["answer_sources"]["museum_evidence_context"]
        claims = {r["id"]: r for r in museum["assertions"]}
        src = {r["id"]: r for r in museum["sources"]}
        self.assertEqual(claims["MUS-CLAIM-004"]["status"], "NOT_ESTABLISHED_DO_NOT_INFER")
        self.assertEqual(claims["MUS-CLAIM-005"]["evidence"], [])
        self.assertIsNone(src["MUS-SRC-003"]["url"])
        self.assertFalse(src["MUS-SRC-003"]["public_citation_candidate"])
        cases = {r["id"]: r for r in ctx["studio_sources"]["illustrative_translation_cases"]}
        self.assertEqual(cases["TL-C010"]["recorded_target_locales"], [])
        self.assertEqual(cases["TL-C011"]["recorded_target_locales"], [])
        self.assertNotEqual(cases["TL-C010"]["recorded_translation_proof"],
                            cases["TL-C011"]["recorded_translation_proof"])
        self.assertTrue(all(not r["independent_client_confirmed"] for r in cases.values()))

    def test_external_reference_exact_rfc_alias(self):
        ctx = self.packet("CQ-127")["resolved_reference_context"]["answer_sources"]
        self.assertEqual(len(ctx["explicit_external_references"]), 1)
        ref = ctx["explicit_external_references"][0]
        self.assertEqual(ref["source_url"], "https://www.rfc-editor.org/rfc/rfc5646")
        self.assertEqual(ref["registered_url"], "https://www.rfc-editor.org/rfc/rfc5646.html")
        self.assertFalse(ref["live_rechecked"])

    def test_original_answer_drift_blocks(self):
        self.data[PACKS[0]]["answers"][0]["answer"] += " Изменение без синхронизации."
        with self.assertRaisesRegex(PacketError, "original answer or source reference drift"):
            self.packet(self.data[PACKS[0]]["answers"][0]["query_id"])

    def test_missing_direct_source_blocks(self):
        self.data[PACKS[0]]["sources"] = [s for s in self.data[PACKS[0]]["sources"]
                                           if s["id"] != "S-PRODUCTION"]
        with self.assertRaisesRegex(PacketError, "unresolved source or context reference"):
            self.packet("CQ-001")

    def test_source_asset_path_traversal_blocks(self):
        row = next(s for s in self.data[PACKS[0]]["sources"] if s["id"] == "S-PRODUCTION")
        row["local_paths"] = ["knowledge/../../private.md"]
        with self.assertRaisesRegex(PacketError, "unsafe local source"):
            self.packet("CQ-001")

    def test_case_rights_promotion_blocks(self):
        c = next(r for r in self.data[STUDIO_CASES]["projects"] if r["id"] == "CASE-015")
        c["rights_for_republication"] = "VERIFIED"
        with self.assertRaisesRegex(PacketError, "case verification promoted"):
            self.packet("CQ-115")

    def test_unresolved_crosswalk_reference_blocks(self):
        row = next(r for r in self.data[CROSSWALK]["links"] if r["query_id"] == "CQ-115")
        row["source_ids"].append("SRC-999")
        with self.assertRaisesRegex(PacketError, "unresolved source or context reference"):
            self.packet("CQ-115")

    def test_owner_attestation_not_given_public_url(self):
        s = next(r for r in self.data[STUDIO_SOURCES]["sources"] if r["id"] == "SRC-028")
        s["url"] = "https://example.invalid"
        with self.assertRaisesRegex(PacketError, "owner attestation falsely made public"):
            self.packet("CQ-115")

    def test_unsupported_museum_claim_promotion_blocks(self):
        row = next(r for r in self.data[MUSEUM]["assertions"] if r["id"] == "MUS-CLAIM-004")
        row["status"] = "FIRST_PARTY_PUBLIC_DOCUMENTED"
        with self.assertRaisesRegex(PacketError, "museum unsupported claim promoted"):
            self.packet("CQ-115")

    def test_public_review_coverage_and_no_release(self):
        contexts = [self.packet(row["query_id"])["resolved_reference_context"]["public_source_review"]
                    for row in self.data[ROUTER]["routes"]]
        self.assertEqual(sum(bool(c["sources"]) for c in contexts), 42)
        self.assertEqual(sum(len(c["sources"]) for c in contexts), 72)
        self.assertEqual(len({s["id"] for c in contexts for s in c["sources"]}), 27)
        self.assertTrue(all(not c["publication_allowed"] and not c["independent_proof_of_answer"]
                            and not c["live_http_revalidated"] for c in contexts))

    def test_historical_platform_guidance_not_current_delivery_standard(self):
        c = self.packet("CQ-101")["resolved_reference_context"]["public_source_review"]
        s = next(s for s in c["sources"] if s["id"] == "PSR-003")
        self.assertEqual(s["kind"], "HISTORICAL_PLATFORM_GUIDANCE")
        self.assertEqual(s["edition"], "2015-10-22")
        self.assertIn("не универсальная цель", c["limits"])

    def test_public_museum_example_not_studio_work(self):
        c = self.packet("CQ-113")["resolved_reference_context"]["public_source_review"]
        s = next(s for s in c["sources"] if s["id"] == "PSR-009")
        self.assertEqual(s["kind"], "INSTITUTIONAL_PUBLIC_EXAMPLE")
        self.assertIn("не работа студии", s["limit"])
        self.assertIn("Не присваивать внешний тур студии", c["limits"])

    def test_publisher_abstract_not_full_standard(self):
        c = self.packet("CQ-117")["resolved_reference_context"]["public_source_review"]
        s = next(s for s in c["sources"] if s["id"] == "PSR-016")
        self.assertEqual(s["kind"], "PUBLISHER_ABSTRACT")
        self.assertIn("не платный полный стандарт", s["limit"])
        self.assertIn("Нет измерений зала", c["limits"])

    def test_voice_provenance_not_legal_clearance(self):
        c = self.packet("CQ-132")["resolved_reference_context"]["public_source_review"]
        self.assertEqual(c["current_legal_review"], "NOT_EXECUTED")
        self.assertFalse(c["rights_verified"])
        self.assertIn("не является актуальным законом", c["limits"])
        self.assertTrue(all(s["kind"] != "TREATY_TEXT_SELECTED_ARTICLES" for s in c["sources"]))

    def test_public_review_no_mapping_not_absence(self):
        c = self.packet("CQ-001")["resolved_reference_context"]["public_source_review"]
        self.assertEqual(c["status"], "NO_MAPPED_PUBLIC_REVIEW_NOT_EVIDENCE_ABSENCE")
        self.assertEqual(c["sources"], [])

    def test_closing_platform_specs_not_universal_timing(self):
        c = self.packet("CQ-002")["resolved_reference_context"]["public_source_review"]
        self.assertEqual(c["relationship"], "PLATFORM_SPECIFIC_CONTEXT")
        self.assertEqual([s["id"] for s in c["sources"]], ["PSR-018", "PSR-019"])
        self.assertIn("не является универсальным", c["limits"])

    def test_closing_historical_legal_guidance_not_russian_law(self):
        c = self.packet("CQ-011")["resolved_reference_context"]["public_source_review"]
        self.assertEqual(c["sources"][0]["kind"], "HISTORICAL_JURISDICTION_SPECIFIC_GUIDANCE")
        self.assertIn("российским законом", c["limits"])
        self.assertEqual(c["current_legal_review"], "NOT_EXECUTED")
        self.assertFalse(c["rights_verified"])

    def test_closing_ssml_analogy_not_human_performance_proof(self):
        c = self.packet("CQ-013")["resolved_reference_context"]["public_source_review"]
        self.assertEqual(c["relationship"], "TECHNICAL_ANALOGY_AND_CREATIVE_CONTEXT")
        self.assertIn("синтезу", c["limits"])
        self.assertFalse(c["independent_proof_of_answer"])

    def test_closing_bpm_not_experiment(self):
        c = self.packet("CQ-051")["resolved_reference_context"]["public_source_review"]
        self.assertIn("не содержат проверки оптимального BPM", c["limits"])
        self.assertFalse(c["independent_proof_of_answer"])

    def test_closing_concatenative_research_not_pa_acceptance(self):
        c = self.packet("CQ-084")["resolved_reference_context"]["public_source_review"]
        self.assertEqual(c["relationship"], "RESEARCH_ANALOGY_AND_PROJECT_CONTEXT")
        self.assertEqual(c["sources"][0]["kind"], "RESEARCH_ABSTRACT_ONLY")
        self.assertIn("не является испытанием", c["limits"])
        self.assertFalse(c["independent_proof_of_answer"])

    def test_closing_source_relationship_cannot_drift(self):
        row = next(r for r in self.data[PUBLIC_REVIEW]["routes"] if r["query_id"] == "CQ-084")
        row["relationship"] = "TECHNICAL_REFERENCE"
        with self.assertRaisesRegex(PacketError, "closing public review relationship drift"):
            self.packet("CQ-084")

    def test_closing_lms_and_opening_hours_not_automatic_integration(self):
        for qid, expected in (("CQ-059", "PSR-024"), ("CQ-110", "PSR-027")):
            with self.subTest(qid=qid):
                c = self.packet(qid)["resolved_reference_context"]["public_source_review"]
                self.assertEqual(c["sources"][0]["id"], expected)
                self.assertFalse(c["publication_allowed"])
                self.assertFalse(c["independent_proof_of_answer"])

    def test_public_source_identity_swap_blocks(self):
        self.data[PUBLIC_REVIEW]["sources"][0]["url"] = "https://example.invalid"
        with self.assertRaisesRegex(PacketError, "public reviewed source identity drift"):
            self.packet("CQ-006")

    def test_public_abstract_access_promotion_blocks(self):
        self.data[PUBLIC_REVIEW]["sources"][0]["access"] = "FULL_TEXT_VERIFIED"
        with self.assertRaisesRegex(PacketError, "public source access or evidence promoted"):
            self.packet("CQ-006")

    def test_public_review_rights_promotion_blocks(self):
        self.data[PUBLIC_REVIEW]["policy"]["rights_verified"] = True
        with self.assertRaisesRegex(PacketError, "public source review policy changed"):
            self.packet("CQ-132")

    def test_public_review_wrong_answer_or_unknown_source_blocks(self):
        for key, value, message in (
                ("answer_id", "UNKNOWN", "public review answer identity drift"),
                ("source_ids", ["PSR-999"], "unresolved source or context reference"),
                ("limit", "", "public review application or boundary missing")):
            with self.subTest(key=key):
                data = copy.deepcopy(self.data)
                data[PUBLIC_REVIEW]["routes"][0][key] = value
                with self.assertRaisesRegex(PacketError, message):
                    make_packet("CQ-006", data)

    def test_no_web_or_live_site_release_in_packets(self):
        for row in self.data[ROUTER]["routes"]:
            p = self.packet(row["query_id"])
            self.assertEqual(p["live_site"]["website_release"], "HOLD")
            self.assertEqual(p["release_gate"]["independent_scientific_review"], "NOT_EXECUTED")
            self.assertEqual(p["release_gate"]["real_customer_outcomes"], "NOT_MEASURED")


    def test_priority_citation_context_coverage(self):
        contexts = [self.packet(row["query_id"])["resolved_reference_context"]["priority_citation_context"]
                    for row in self.data[ROUTER]["routes"]]
        self.assertEqual(sum(bool(x["claims"]) for x in contexts), 11)
        self.assertEqual(sum(len(x["claims"]) for x in contexts), 20)
        self.assertTrue(all(not x["publication_allowed"] and not x["independent_proof_of_answer"]
                            and x["current_ai_citation_rate"] is None for x in contexts))

    def test_vnukovo_letter_does_not_confirm_quantity(self):
        claims = self.packet("CQ-081")["resolved_reference_context"]["priority_citation_context"]["claims"]
        by_id = {c["id"]: c for c in claims}
        self.assertEqual(by_id["CHAIN-VNU-01"]["grade"], "CLIENT_ATTRIBUTED_TESTIMONY_STUDIO_HOST")
        self.assertEqual(by_id["CHAIN-VNU-02"]["grade"], "FIRST_PARTY_PROJECT_QUANTITY")
        self.assertTrue(all(a["kind"] == "PINNED_GITLAB_LITERAL" for a in by_id["CHAIN-VNU-02"]["anchors"]))

    def test_priority_claim_numeric_promotion_blocks(self):
        self.data["knowledge/STUDIO_PRIORITY_CITATION_CHAINS.v1.json"]["claims"][0]["independent_numeric_outcome_verified"] = True
        with self.assertRaisesRegex(PacketError, "priority citation evidence promoted"):
            self.packet("CQ-081")

    def test_priority_unobserved_citation_cannot_be_zero(self):
        self.data["knowledge/STUDIO_PRIORITY_CITATION_CHAINS.v1.json"]["probe_suite"][0]["citation_rate"] = 0
        with self.assertRaisesRegex(PacketError, "priority citation measurements fabricated or mixed"):
            self.packet("CQ-081")

    def test_priority_letter_hash_drift_blocks(self):
        self.data["knowledge/STUDIO_PRIORITY_CITATION_CHAINS.v1.json"]["claims"][0]["anchors"][0]["sha256"] = "0" * 64
        with self.assertRaisesRegex(PacketError, "priority client letter identity or scope drift"):
            self.packet("CQ-081")


    def test_direct_partner_credit_context_reaches_only_scoped_query(self):
        qid, ids = "CQ-090", ["EXT-001", "EXT-002"]
        c = self.packet(qid)["resolved_reference_context"]["partner_production_context"]
        self.assertEqual([r["id"] for r in c["records"]], ids)
        self.assertEqual(c["distinct_origin_groups"], 1)
        self.assertFalse(c["independent_proof_of_answer"])
        self.assertFalse(c["publication_allowed"])
        self.assertTrue(all(not r["translation_delivery_verified"] and
                            r["verified_individual_voiceover_count"] is None and
                            r["query_scope"] == "HISTORICAL_CONTEXT_ONLY_NOT_ANSWER_PROOF"
                            and r["competence_ids"] == ["CAP-031"]
                            and r["canonical_case_ids"] == [] for r in c["records"]))
        for qid in ("CQ-019", "CQ-078", "CQ-091"):
            c = self.packet(qid)["resolved_reference_context"]["partner_production_context"]
            self.assertEqual(c["records"], [])
            self.assertEqual(c["status"], "NO_MAPPED_PARTNER_CREDIT_CONTEXT")
        self.assertEqual(self.packet("CQ-081")["resolved_reference_context"]["partner_production_context"]["records"], [])

    def test_partner_credit_does_not_become_two_independent_origins(self):
        self.data["knowledge/STUDIO_PARTNER_CREDIT_DIRECT_RECHECK.v1.json"]["records"][1]["origin_group"] = "SECOND_ORIGIN"
        with self.assertRaisesRegex(PacketError, "partner credit identity or origin drift"):
            self.packet("CQ-090")

    def test_partner_credit_does_not_verify_translation(self):
        self.data["knowledge/STUDIO_PARTNER_CREDIT_DIRECT_RECHECK.v1.json"]["records"][0]["translation_delivery_verified"] = True
        with self.assertRaisesRegex(PacketError, "partner credit scope promoted"):
            self.packet("CQ-078")

    def test_screen_method_context_reaches_only_mapped_cqs(self):
        for qid, ids in (("CQ-073", ["SCREEN-AVT","SCREEN-SERIAL"]),
                         ("CQ-078", ["SCREEN-AVT"]), ("CQ-089", ["SCREEN-AVT"]),
                         ("CQ-093", ["SCREEN-AVT","SCREEN-SERIAL"]), ("CQ-081", [])):
            ctx = self.packet(qid)["resolved_reference_context"]["screen_production_context"]
            self.assertEqual([x["id"] for x in ctx["records"]], ids)
            self.assertFalse(ctx["independent_proof_of_answer"])
            self.assertFalse(ctx["publication_allowed"])
            self.assertTrue(all(not x["rights_verified"] for x in ctx["records"]))

    def test_serial_author_cannot_be_invented(self):
        self.data["knowledge/STUDIO_SCREEN_PRODUCTION_CONTEXT.v1.json"]["records"][0]["author_name"] = "Кирилл Калинин"
        with self.assertRaisesRegex(PacketError, "serial historical scope promoted"):
            self.packet("CQ-073")


    def test_engineering_context_retrieval_and_boundaries(self):
        for qid, expected in (("CQ-025", [("RECORDING", 12)]),
                              ("CQ-032", [("RECORDING", 12), ("EDITING", 12), ("PROCESSING", 11)]),
                              ("CQ-035", [("PROCESSING", 11)]),
                              ("CQ-050", [("LICENSED_MUSIC", 2)]),
                              ("CQ-040", [])):
            ctx = self.packet(qid)["resolved_reference_context"]["engineering_production_context"]
            self.assertEqual([(x["id"], x["matched_case_count"]) for x in ctx["groups"]], expected)
            self.assertIsNone(ctx["measured_quality"])
            self.assertFalse(ctx["independent_proof_of_answer"])
            self.assertFalse(ctx["publication_allowed"])

    def test_measured_music_only_relevant_cqs(self):
        for qid,n in (("CQ-042",4),("CQ-043",4),("CQ-053",4),("CQ-045",0),("CQ-048",0),("CQ-056",0)):
            ctx=self.packet(qid)["resolved_reference_context"]["measured_music_context"]
            self.assertEqual(len(ctx["records"]),n)
            self.assertFalse(ctx["independent_proof_of_answer"])
            self.assertFalse(ctx["brand_recognition_measured"])
            self.assertFalse(ctx["musical_structure_verified"])


    def test_structure_context_not_recognition_or_legal_proof(self):
        for qid,include in (("CQ-042",True),("CQ-043",True),("CQ-053",True),
                            ("CQ-044",False),("CQ-045",False),("CQ-048",False),("CQ-056",False)):
            ctx=self.packet(qid)["resolved_reference_context"]["measured_music_structure_context"]
            self.assertEqual(ctx["observation"] is not None,include)
            self.assertIsNone(ctx["lead_melody_relation"])
            self.assertFalse(ctx["independent_proof_of_answer"])
            self.assertFalse(ctx["brand_recognition_measured"])


    def test_spatial_observation_is_not_melody_or_recognition_proof(self):
        for qid,include in (("CQ-042",True),("CQ-043",True),("CQ-053",True),
                            ("CQ-044",False),("CQ-045",False),("CQ-048",False),("CQ-056",False)):
            ctx=self.packet(qid)["resolved_reference_context"]["measured_music_spatial_context"]
            self.assertEqual(ctx["observation"] is not None,include)
            self.assertIsNone(ctx["lead_melody_relation"])
            self.assertFalse(ctx["source_separation_verified"])
            self.assertFalse(ctx["publication_allowed"])


    def test_register_diagnostic_is_not_identity_or_recognition_proof(self):
        for qid,include in (("CQ-042",True),("CQ-043",True),("CQ-053",True),
                            ("CQ-044",False),("CQ-045",False),("CQ-048",False),("CQ-056",False)):
            ctx=self.packet(qid)["resolved_reference_context"]["measured_music_register_context"]
            self.assertEqual(ctx["observation"] is not None,include)
            self.assertIsNone(ctx["lead_melody_relation"])
            self.assertFalse(ctx["common_accompaniment_verified"])
            self.assertFalse(ctx["independent_proof_of_answer"])


    def test_temporal_context_matches_existing_caas_query_boundary(self):
        for qid,n in (("CQ-042",4),("CQ-043",4),("CQ-053",4),("CQ-044",0),
                      ("CQ-045",0),("CQ-048",0),("CQ-056",0)):
            ctx=self.packet(qid)["resolved_reference_context"]["measured_music_temporal_context"]
            self.assertEqual(len(ctx["records"]),n)
            self.assertIsNone(ctx["verified_tempo"])
            self.assertFalse(ctx["artistic_sections_verified"])
            self.assertFalse(ctx["independent_proof_of_answer"])
            self.assertFalse(ctx["publication_allowed"])


    def test_recurrence_context_preserves_caas_insufficient_support(self):
        for qid,n in (("CQ-042",4),("CQ-043",4),("CQ-053",4),("CQ-044",0),
                      ("CQ-045",0),("CQ-048",0),("CQ-056",0)):
            ctx=self.packet(qid)["resolved_reference_context"]["measured_music_recurrence_context"]
            self.assertEqual(len(ctx["records"]),n)
            self.assertTrue(all(x["status"]=="INSUFFICIENT_ELIGIBLE_WINDOWS" for x in ctx["records"]))
            self.assertIsNone(ctx["descriptive_candidate_chain"])
            self.assertFalse(ctx["musical_sections_verified"])
            self.assertFalse(ctx["independent_proof_of_answer"])


    def test_selected_song_waveform_not_routed_as_caas_evidence(self):
        for qid in ("CQ-042","CQ-043","CQ-053","CQ-044","CQ-045","CQ-048","CQ-056"):
            ctx=self.packet(qid)["resolved_reference_context"]["measured_music_recurrence_context"]["selected_waveform_followup"]
            self.assertEqual(ctx["records"],[])
            self.assertIsNone(ctx["source"])
            self.assertFalse(ctx["different_recording_verified"])


if __name__ == "__main__":
    unittest.main()
