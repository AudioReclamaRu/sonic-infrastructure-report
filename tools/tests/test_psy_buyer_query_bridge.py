"""Negative regressions for grounded psychoacoustic buyer-query links."""
from __future__ import annotations

import copy
import unittest

from tools.check_psy_buyer_query_bridge import ROOT, read_sources, validate


class TestPsyBuyerBridge(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.base = read_sources(ROOT)

    def setUp(self):
        self.items = copy.deepcopy(self.base)

    def errors(self):
        return validate(ROOT, self.items)

    def row(self, qid):
        return next(x for x in self.items["bridge"]["routes"] if x["query_id"] == qid)

    def test_baseline(self):
        self.assertEqual(self.errors(), [])

    def test_drop_question_rejected(self):
        self.items["bridge"]["routes"].pop()
        self.assertTrue(any("exact 16" in x for x in self.errors()))

    def test_duplicate_question_rejected(self):
        self.items["bridge"]["routes"][0]["query_id"] = "CQ-033"
        self.assertTrue(any("exact 16" in x for x in self.errors()))

    def test_wrong_canonical_answer_rejected(self):
        self.row("CQ-036")["existing_answer_id"] = "WRONG"
        self.assertTrue(any("original answer" in x for x in self.errors()))

    def test_missing_source_rejected(self):
        self.row("CQ-036")["claim_refs"][0]["claim_id"] = "PSY-P99"
        self.assertTrue(any("unknown psychoacoustic" in x for x in self.errors()))

    def test_invalid_grade_rejected(self):
        self.row("CQ-036")["claim_refs"][0]["evidence_grade"] = "A"
        self.assertTrue(any("source grade/link/scope" in x for x in self.errors()))

    def test_unverified_source_access_upgrade_rejected(self):
        self.row("CQ-036")["claim_refs"][0]["source_type"] = "PEER_REVIEWED_FULL_TEXT"
        self.assertTrue(any("source grade/link/scope" in x for x in self.errors()))

    def test_myth_promoted_to_scientific_proof_rejected(self):
        self.row("CQ-036")["support_type"] = "BACKGROUND_METHOD"
        self.assertTrue(any("restricted evidence" in x for x in self.errors()))

    def test_clinical_alarm_cannot_be_retail_proof(self):
        self.row("CQ-122")["support_type"] = "BACKGROUND_METHOD"
        self.assertTrue(any("restricted evidence" in x for x in self.errors()))

    def test_onsite_spl_conflated_with_studio_asset_rejected(self):
        self.row("CQ-121")["prohibited_inference"] = "Звук проверен в студии и сработает на любом устройстве."
        self.assertTrue(any("onsite acoustic" in x for x in self.errors()))

    def test_unsafe_priming_cannot_appear(self):
        row = self.row("CQ-040")
        row["claim_refs"].append({
            "claim_id": "PSY-P23",
            "evidence_grade": "D",
            "primary_source_url": self.items["claims"]["claims"][22]["sources"][0],
            "source_type": "PUBLISHER_ABSTRACT_RESTRICTED_ARTICLE",
            "safety_policy": "BLOCK_COVERT_MANIPULATION",
        })
        self.assertTrue(any("unsafe claim routed" in x for x in self.errors()))

    def test_blocked_id_drop_rejected(self):
        self.items["bridge"]["blocked_claim_ids_for_public_buyer_routing"].remove("PSY-P23")
        self.assertTrue(any("five unsafe" in x for x in self.errors()))

    def test_fake_site_publication_rejected(self):
        self.row("CQ-033")["site_publication"] = "PUBLISHED"
        self.assertTrue(any("unsafe publication" in x for x in self.errors()))

    def test_fake_expert_review_rejected(self):
        self.row("CQ-017")["human_review"] = "PASSED"
        self.assertTrue(any("unsafe publication" in x for x in self.errors()))

    def test_fake_search_volume_rejected(self):
        self.row("CQ-124")["query_volume"] = "HIGH"
        self.assertTrue(any("unsafe publication" in x for x in self.errors()))

    def test_missing_application_limits_rejected(self):
        self.row("CQ-035")["prohibited_inference"] = ""
        self.assertTrue(any("missing evidence" in x for x in self.errors()))

    def test_summary_drift_rejected(self):
        self.items["bridge"]["counts"]["linked_distinct_claims"] += 1
        self.assertTrue(any("coverage calculation" in x for x in self.errors()))


if __name__ == "__main__":
    unittest.main()
