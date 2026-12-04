"""Negative regressions for the source-backed studio capability atlas."""
from __future__ import annotations

import copy
import json
import unittest

from tools.check_studio_competence_atlas import (
    ROOT, ATLAS, SOURCES, CASES, ROUTES, DOC, validate,
)


class TestStudioCompetenceAtlas(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        rd = lambda p: json.loads((ROOT / p).read_text(encoding="utf-8"))
        cls.a0 = rd(ATLAS)
        cls.s0 = rd(SOURCES)
        cls.c0 = rd(CASES)
        cls.r0 = rd(ROUTES)
        cls.d0 = (ROOT / DOC).read_text(encoding="utf-8")

    def setUp(self):
        self.a = copy.deepcopy(self.a0)
        self.s = copy.deepcopy(self.s0)
        self.c = copy.deepcopy(self.c0)
        self.r = copy.deepcopy(self.r0)
        self.d = self.d0

    def issues(self):
        return validate(ROOT, self.a, self.s, self.c, self.r, self.d)

    def test_baseline(self):
        self.assertEqual(self.issues(), [])

    def test_80_competencies_37_cases_32_sources(self):
        self.assertEqual(len(self.a["competencies"]), 80)
        self.assertEqual(len(self.c["projects"]), 37)
        self.assertEqual(len(self.s["sources"]), 32)

    def test_ten_commercial_routes(self):
        self.assertEqual(self.a["public_service_route_coverage"]["matched"], 10)

    def test_missing_audioguide_case_rejected(self):
        self.c["projects"] = [c for c in self.c["projects"] if c["id"] != "CASE-015"]
        self.assertTrue(any("audioguide demos disappeared" in s or "named critical project disappeared" in s for s in self.issues()))

    def test_multilingual_audioguide_requires_owner_attestation(self):
        c = next(c for c in self.a["competencies"] if c["id"] == "CAP-046")
        c["source_ids"].remove("SRC-028")
        self.assertTrue(any("multilingual audioguide testimony" in s for s in self.issues()))

    def test_museum_video_not_turned_into_museum_audio_guides(self):
        c = next(x for x in self.c["projects"] if x["id"] == "CASE-011")
        c["competence_ids"].append("CAP-045")
        self.assertTrue(any("NGHM video case was falsely promoted" in s for s in self.issues()))

    def test_education_examples_required(self):
        self.c["projects"] = [c for c in self.c["projects"] if c["id"] != "CASE-018"]
        self.assertTrue(any("named critical project disappeared" in s for s in self.issues()))

    def test_missing_game_voice_case_rejected(self):
        self.c["projects"] = [c for c in self.c["projects"] if c["id"] != "CASE-022"]
        self.assertTrue(any("named critical project disappeared" in s for s in self.issues()))

    def test_pre_brand_game_credit_cannot_be_promoted(self):
        c = next(x for x in self.c["projects"] if x["id"] == "CASE-022")
        c["historical_attribution"]["legal_successor_verified"] = True
        self.assertTrue(any("historical attribution uncertainty lost" in s for s in self.issues()))

    def test_beltion_owner_contribution_cannot_disappear(self):
        c = next(x for x in self.c["projects"] if x["id"] == "CASE-022")
        c["production_evidence_followup"].pop("owner_attestation")
        self.assertTrue(any("Beltion first-party scope" in s for s in self.issues()))

    def test_beltion_unofficial_count_not_verified_character_count(self):
        c = next(x for x in self.c["projects"] if x["id"] == "CASE-022")
        c["production_evidence_followup"]["limits"]["verified_character_count"] = 26
        self.assertTrue(any("Beltion first-party scope" in s for s in self.issues()))

    def test_beltion_scope_not_independently_verified(self):
        c = next(x for x in self.c["projects"] if x["id"] == "CASE-022")
        c["production_evidence_followup"]["limits"]["all_character_scope_independently_verified"] = True
        self.assertTrue(any("Beltion first-party scope" in s for s in self.issues()))

    def test_beltion_voiceover_not_game_development(self):
        c = next(x for x in self.c["projects"] if x["id"] == "CASE-022")
        c["production_evidence_followup"]["limits"]["full_game_development"] = True
        self.assertTrue(any("Beltion first-party scope" in s for s in self.issues()))

    def test_beltion_no_invented_actor_role_count(self):
        c = next(x for x in self.c["projects"] if x["id"] == "CASE-022")
        c["production_evidence_followup"]["owner_attestation"]["role_count"] = 20
        self.assertTrue(any("Beltion first-party scope" in s for s in self.issues()))

    def test_all_named_project_templates_and_stage_anchors(self):
        p = [x["pinned_project_evidence"] for x in self.c["projects"] if "pinned_project_evidence" in x]
        self.assertEqual(len(p), 14)
        self.assertEqual(sum(len(x["stage_anchors"]) for x in p), 71)
        self.assertEqual(sum(len(x["excluded_template_literals"]) for x in p), 5)

    def test_commented_quantity_cannot_be_promoted(self):
        p = next(x["pinned_project_evidence"] for x in self.c["projects"] if x["id"] == "CASE-009")
        p["quantity"] = {"unit": "audio_files", "relation": "greater_than", "value": 7000}
        self.assertTrue(any("pinned project scope" in s for s in self.issues()))

    def test_hidden_broadcast_region_not_evidence(self):
        p = next(x["pinned_project_evidence"] for x in self.c["projects"] if x["id"] == "CASE-011")
        p["excluded_template_literals"][0]["classification"] = "VERIFIED_PROJECT_EVIDENCE"
        self.assertTrue(any("commented project placeholders promoted" in s for s in self.issues()))

    def test_abbby_translation_targets_are_not_all_recorded_languages(self):
        p = next(x["pinned_project_evidence"] for x in self.c["projects"] if x["id"] == "CASE-002")
        p["explicit_translation_targets"].append("fr")
        self.assertTrue(any("pinned production source boundary" in s for s in self.issues()))

    def test_identity_medium_remains_unknown(self):
        p = next(x["pinned_project_evidence"] for x in self.c["projects"] if x["id"] == "CASE-013")
        p["identity_design_medium"] = "visual"
        self.assertTrue(any("pinned production source boundary" in s for s in self.issues()))

    def test_music_adaptation_permission_cannot_be_inferred(self):
        p = next(x["pinned_service_evidence"] for x in self.a["competencies"] if x["id"] == "CAP-051")
        p["adaptation_rights_verified"] = True
        self.assertTrue(any("pinned music production scope" in s for s in self.issues()))

    def test_pinned_project_quantities_not_invented(self):
        c = next(x for x in self.c["projects"] if x["id"] == "CASE-014")
        c["pinned_project_evidence"]["quantity"]["relation"] = "exact_reported"
        self.assertTrue(any("pinned project scope" in s for s in self.issues()))

    def test_pinned_source_does_not_prove_customer_acceptance(self):
        c = next(x for x in self.c["projects"] if x["id"] == "CASE-010")
        c["pinned_project_evidence"]["independent_client_acceptance_verified"] = True
        self.assertTrue(any("pinned project scope" in s for s in self.issues()))

    def test_braun_translation_stage_not_silently_removed(self):
        c = next(x for x in self.c["projects"] if x["id"] == "CASE-003")
        c["pinned_project_evidence"]["production_stages"].remove("translation")
        self.assertTrue(any("Braun language production scope" in s for s in self.issues()))

    def test_historical_scope_cannot_be_dropped(self):
        c = next(x for x in self.c["projects"] if x["id"] == "CASE-022")
        c["scope_limit"] = "Example"
        self.assertTrue(any("historical attribution uncertainty lost" in s for s in self.issues()))

    def test_historical_capability_caveat_required(self):
        c = next(x for x in self.a["competencies"] if x["id"] == "CAP-069")
        c["limitation"] = "Example"
        self.assertTrue(any("historical attribution caveat lost" in s for s in self.issues()))

    def test_archive_ledger_keeps_candidates_out_of_case_registry(self):
        p = ROOT / "research/industry-authority/data/historical_portfolio_evidence.v1.json"
        data = json.loads(p.read_text(encoding="utf-8"))
        self.assertEqual(len(data["sources"]), 10)
        self.assertEqual(len({x["url"] for x in data["sources"]}), 10)
        self.assertEqual(len(data["records"]), 5)
        candidates = [x for x in data["records"] if x["state"].startswith("ARCHIVE_CANDIDATE_")]
        self.assertEqual(len(candidates), 3)
        for c in candidates:
            self.assertEqual(c["case_ids"], [])
            self.assertFalse(c["contract_verified"])
            self.assertFalse(c["media_reviewed"])
            self.assertFalse(c["rights_verified"])
            self.assertFalse(c["ready_to_publish"])
        self.assertEqual(data["policy"]["production"], "HOLD")
        self.assertEqual(len(self.c["projects"]), 37)

    def test_retail_corporate_radio_case_required(self):
        self.c["projects"] = [c for c in self.c["projects"] if c["id"] != "CASE-026"]
        self.assertTrue(any("named critical project disappeared" in s for s in self.issues()))

    def test_client_project_must_not_be_marked_current(self):
        self.c["projects"][0]["claims_current_relationship"] = True
        self.assertTrue(any("falsely promoted as current partner" in s for s in self.issues()))

    def test_public_audio_rights_not_assumed(self):
        self.c["projects"][0]["rights_for_republication"] = "GRANTED"
        self.assertTrue(any("rights / client approvals invented" in s for s in self.issues()))

    def test_wrong_web_root_rejected(self):
        self.a["official_site"] = self.a["official_site"].replace("www.", "")
        self.assertTrue(any("site URL identity changed" in s for s in self.issues()))

    def test_live_crawl_not_implied(self):
        self.s["method"]["full_site_crawl_completed"] = True
        self.assertTrue(any("falsely claims executed verification" in s for s in self.issues()))

    def test_human_review_not_falsified(self):
        self.a["governance"]["human_expert_review_completed"] = True
        self.assertTrue(any("knowledge release boundary falsely promoted" in s for s in self.issues()))

    def test_unproven_pa_installation_remains_excluded(self):
        self.a["excluded_unsupported_claims"].pop()
        self.assertTrue(any("exclusion registry incomplete" in s for s in self.issues()))

    def test_voice_count_conflict_not_erased(self):
        self.a["unresolved_source_conflicts"].pop()
        self.assertTrue(any("source conflicts suppressed" in s for s in self.issues()))

    def test_missing_professional_service_route_rejected(self):
        self.r["routes"] = [r for r in self.r["routes"] if r["id"] != "jingle_production"]
        self.assertTrue(any("existing ten professional service routes regressed" in s for s in self.issues()))

    def test_route_missing_source_rejected(self):
        self.s["sources"] = [s for s in self.s["sources"] if s["id"] != "SRC-009"]
        self.assertTrue(any("professional service has no official source" in s for s in self.issues()))

    def test_case_id_must_point_to_real_competence(self):
        self.c["projects"][0]["competence_ids"].append("CAP-999")
        self.assertTrue(any("case competence linkage invalid" in s for s in self.issues()))

    def test_fraudulent_scientific_validation_rejected(self):
        self.a["governance"]["scientific_experiments_executed"] = True
        self.assertTrue(any("knowledge release boundary falsely promoted" in s for s in self.issues()))

    def test_reader_facing_map_cannot_drop_critical_direction(self):
        self.d = self.d.replace("## Что остаётся незакрытым", "## Всё готово")
        self.assertTrue(any("reader-facing report lost key evidence" in s for s in self.issues()))


    def test_pinned_engineering_stage_relations_complete(self):
        from tools import engineering_stage_context as eng
        groups = eng.validate(self.a, self.c)
        self.assertEqual({k: len(v) for k, v in groups.items()},
                         {"RECORDING": 12, "EDITING": 12, "PROCESSING": 11,
                          "RECIPIENT_FILES": 6, "LICENSED_MUSIC": 2})
        self.assertIn("CASE-012", [x["case_id"] for x in groups["EDITING"]])
        self.assertNotIn("CASE-012", [x["case_id"] for x in groups["PROCESSING"]])

    def test_engineering_bidirectional_deletion_is_detected(self):
        a = next(x for x in self.a["competencies"] if x["id"] == "CAP-027")
        c = next(x for x in self.c["projects"] if x["id"] == "CASE-003")
        a["related_case_ids"].remove(c["id"])
        c["competence_ids"].remove(a["id"])
        self.assertTrue(any("engineering capability relation drift" in x for x in self.issues()))

    def test_engineering_processing_literal_cannot_be_promoted(self):
        c = next(x for x in self.c["projects"] if x["id"] == "CASE-012")
        anchor = c["pinned_project_evidence"]["stage_anchors"][-1]
        anchor["stages"] = ["editing_and_processing"]
        self.assertTrue(any("engineering processing literal drift" in x for x in self.issues()))

if __name__ == "__main__":
    unittest.main()
