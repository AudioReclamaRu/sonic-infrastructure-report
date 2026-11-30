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


if __name__ == "__main__":
    unittest.main()
