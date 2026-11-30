"""Negative regressions for the source-bound second-pass review of psychoacoustics."""
from __future__ import annotations

import copy
import unittest

from tools.check_psy_priority_source_review import ROOT, read_sources, validate


class TestPrioritySourceReview(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.base = read_sources(ROOT)

    def setUp(self):
        self.items = copy.deepcopy(self.base)

    def errors(self):
        return validate(ROOT, self.items)

    def record(self, ident):
        return next(x for x in self.items["priority"]["records"] if x["claim_id"] == ident)

    def test_baseline(self):
        self.assertEqual(self.errors(), [])

    def test_drop_review_rejected(self):
        self.items["priority"]["records"].pop()
        self.assertTrue(any("seven exact" in x for x in self.errors()))

    def test_duplicate_review_rejected(self):
        self.items["priority"]["records"][1]["claim_id"] = "PSY-P06"
        self.assertTrue(any("seven exact" in x for x in self.errors()))

    def test_unrelated_source_rejected(self):
        self.record("PSY-P11")["source_id"] = "S20"
        self.assertTrue(any("source/access/policy" in x for x in self.errors()))

    def test_unverified_source_redirect_rejected(self):
        self.record("PSY-P19")["source_url"] = "https://example.invalid"
        self.assertTrue(any("ungrounded primary" in x for x in self.errors()))

    def test_fabricated_full_text_access_rejected(self):
        self.record("PSY-P23")["access_level"] = "OPEN_ACCESS_ORIGINAL_METHODS_RESULTS_DISCUSSION_INSPECTED"
        self.assertTrue(any("source/access/policy" in x for x in self.errors()))

    def test_fabricated_peer_review_rejected(self):
        self.record("PSY-P24")["scientific_status"] = "INDEPENDENT_APPROVED"
        self.assertTrue(any("unsupported scientific certification" in x for x in self.errors()))

    def test_clinical_low_alarm_numbers_locked(self):
        self.record("PSY-P11")["measurements"]["recognition_percentage"]["low"]["refined"] = 99
        self.assertTrue(any("P11 source recognition" in x for x in self.errors()))

    def test_high_priority_improvement_locked(self):
        self.record("PSY-P11")["measurements"]["recognition_percentage"]["high"]["refined"] = 80
        self.assertTrue(any("P11 source recognition" in x for x in self.errors()))

    def test_sound_appeal_ci_locked(self):
        self.record("PSY-P11")["measurements"]["appeal_ci95"] = [0.2, 0.7]
        self.assertTrue(any("P11 source numbers" in x for x in self.errors()))

    def test_visual_size_null_result_locked(self):
        self.record("PSY-P24")["measurements"]["p_value_size_replication_2"] = 0.001
        self.assertTrue(any("P24 primary-source p-value" in x for x in self.errors()))

    def test_voice_averaging_null_locked(self):
        self.record("PSY-P13")["negative_or_null_finding"] = "No distinct result was obtained for auditory samples"
        self.assertTrue(any("mandatory negative-result disclosure" in x for x in self.errors()))

    def test_infrasound_rct_limit_locked(self):
        self.record("PSY-P19")["method_scope"] = "A large conclusive clinical experiment repeated with no problems."
        self.assertTrue(any("required counter-evidence" in x for x in self.errors()))

    def test_masked_priming_no_commercial_permission(self):
        self.record("PSY-P23")["marketing_policy"] = "ALLOW_NARROW_TECHNICAL_DESCRIPTION"
        self.assertTrue(any("source/access/policy" in x for x in self.errors()))

    def test_human_study_not_done(self):
        self.items["priority"]["gates"]["original_studio_study"] = "PASS"
        self.assertTrue(any("false site/scientific" in x for x in self.errors()))

    def test_site_not_published(self):
        self.items["priority"]["gates"]["site_publication"] = "PUBLISHED"
        self.assertTrue(any("false site/scientific" in x for x in self.errors()))

    def test_no_fake_expert_count(self):
        self.items["priority"]["counts"]["independent_expert_reviews"] = 7
        self.assertTrue(any("unsupported document" in x for x in self.errors()))

    def test_blocked_unethical_application(self):
        self.items["priority"]["gates"]["covert_priming"] = "APPROVED"
        self.assertTrue(any("unsafe client" in x for x in self.errors()))


if __name__ == "__main__":
    unittest.main()
