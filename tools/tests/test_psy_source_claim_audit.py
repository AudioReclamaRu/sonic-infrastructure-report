"""Negative regressions for bounded psychoacoustic claim-to-source documentary review."""
from __future__ import annotations

import copy
import unittest

from tools.check_psy_source_claim_audit import ROOT, read_sources, validate


class TestPsySourceClaimAudit(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.base = read_sources(ROOT)

    def setUp(self):
        self.items = copy.deepcopy(self.base)

    def errors(self):
        return validate(ROOT, self.items)

    def test_baseline(self):
        self.assertEqual(self.errors(), [])

    def test_drop_source_fails(self):
        self.items["audit"]["bibliography"].pop()
        self.assertTrue(any("exact 34" in x for x in self.errors()))

    def test_source_id_duplicate_fails(self):
        self.items["audit"]["bibliography"][0]["id"] = "S02"
        self.assertTrue(any("exact 34" in x for x in self.errors()))

    def test_source_link_swap_fails(self):
        self.items["audit"]["bibliography"][0]["url"] = "https://example.invalid"
        self.assertTrue(any("bibliography URL" in x for x in self.errors()))

    def test_fake_full_text_signoff_fails(self):
        self.items["audit"]["bibliography"][1]["full_text_verification"] = "PASS"
        self.assertTrue(any("unsupported source verification" in x for x in self.errors()))

    def test_fake_expert_review_fails(self):
        self.items["audit"]["claims"][0]["human_expert_review"] = "PASS"
        self.assertTrue(any("simulated completed validation" in x for x in self.errors()))

    def test_missing_claim_fails(self):
        self.items["audit"]["claims"].pop()
        self.assertTrue(any("exact 24" in x for x in self.errors()))

    def test_unknown_claim_source_fails(self):
        self.items["audit"]["claims"][0]["source_ids"] = ["S99"]
        self.assertTrue(any("invalid source" in x for x in self.errors()))

    def test_grade_drift_fails(self):
        self.items["audit"]["claims"][0]["evidence_grade_after_review"] = "B"
        self.assertTrue(any("grade diverges" in x for x in self.errors()))

    def test_conference_improperly_upgraded_fails(self):
        self.items["claims"]["claims"][5]["evidence"] = "B"
        self.assertTrue(any("cannot be B evidence" in x for x in self.errors()))

    def test_attention_review_improperly_upgraded_fails(self):
        self.items["claims"]["claims"][8]["evidence"] = "B"
        self.assertTrue(any("cannot be B evidence" in x for x in self.errors()))

    def test_unverified_unsafe_permission_fails(self):
        item = next(x for x in self.items["audit"]["claims"] if x["claim_id"] == "PSY-P23")
        item["commercial_policy"] = "ALLOW_NARROW_TECHNICAL_DESCRIPTION"
        self.assertTrue(any("mandatory safety" in x for x in self.errors()))

    def test_dangerous_exposure_permission_fails(self):
        item = next(x for x in self.items["audit"]["claims"] if x["claim_id"] == "PSY-P21")
        item["commercial_policy"] = "ALLOW_NARROW_TECHNICAL_DESCRIPTION"
        self.assertTrue(any("mandatory safety" in x for x in self.errors()))

    def test_clinical_alarm_tradeoff_must_remain(self):
        next(x for x in self.items["claims"]["claims"] if x["id"] == "PSY-P11")["statement"] = "Мягкие сигналы улучшают все метрики"
        self.assertTrue(any("essential null/tradeoff" in x for x in self.errors()))

    def test_vocal_averageness_null_must_remain(self):
        next(x for x in self.items["claims"]["claims"] if x["id"] == "PSY-P13")["statement"] = "Все голоса становятся привлекательнее"
        self.assertTrue(any("essential null/tradeoff" in x for x in self.errors()))

    def test_visual_size_negative_effect_must_remain(self):
        next(x for x in self.items["claims"]["claims"] if x["id"] == "PSY-P24")["statement"] = "Любой визуальный признак влияет"
        self.assertTrue(any("essential null/tradeoff" in x for x in self.errors()))

    def test_bibliography_access_block_cannot_disappear(self):
        next(x for x in self.items["audit"]["bibliography"] if x["id"] == "S21")["access_scope"] = "PUBLISHER_ABSTRACT_OR_LISTING"
        self.assertTrue(any("S21 inaccessible" in x for x in self.errors()))

    def test_no_fabricated_publication(self):
        self.items["audit"]["publication_gate"]["website"] = "PUBLISHED"
        self.assertTrue(any("website publication" in x for x in self.errors()))

    def test_source_type_change_rejected(self):
        next(x for x in self.items["audit"]["bibliography"] if x["id"] == "S12")["source_kind"] = "RESEARCH_PUBLICATION"
        self.assertTrue(any("conference lay summary" in x for x in self.errors()))

    def test_unperformed_study_must_remain_unperformed(self):
        next(x for x in self.items["audit"]["claims"] if x["claim_id"] == "PSY-P19")["studio_study"] = "DONE"
        self.assertTrue(any("simulated completed validation" in x for x in self.errors()))


if __name__ == "__main__":
    unittest.main()
