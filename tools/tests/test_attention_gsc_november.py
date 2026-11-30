"""Negative regressions for November GSC and no-fabricated-AI visibility."""
from __future__ import annotations

import copy
import json
import unittest

from tools.check_attention_gsc_november import ROOT, SNAPSHOT, GUIDE, check


class AttentionGateTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.baseline = json.loads((ROOT / SNAPSHOT).read_text(encoding="utf-8"))
        cls.report = (ROOT / GUIDE).read_text(encoding="utf-8")

    def setUp(self):
        self.data = copy.deepcopy(self.baseline)
        self.text = self.report

    def issues(self):
        return check(ROOT, self.data, self.text)

    def test_baseline(self):
        self.assertEqual(self.issues(), [])

    def test_organic_counts(self):
        self.assertEqual(self.data["source"]["page_rows_clicks_sum"], 1787)
        self.assertEqual(self.data["source"]["query_rows_clicks_sum"], 540)

    def test_scope_and_property(self):
        self.data["source"]["property"] = "https://audio.plus/"
        self.assertTrue(any("canonical property" in x for x in self.issues()))

    def test_fraudulent_ai_attribution(self):
        self.data["pages"][0]["ai_mentions"] = "SEEN_IN_CHATGPT"
        self.assertTrue(any("fabricated AI" in x for x in self.issues()))

    def test_orders_not_inferred(self):
        self.data["pages"][0]["buyer_actions_or_orders"] = 100
        self.assertTrue(any("customer orders" in x for x in self.issues()))

    def test_no_paid_tracker(self):
        self.data["open_seo"]["configured_ai_visibility_tracker"] = True
        self.assertTrue(any("paid AI tracking" in x for x in self.issues()))

    def test_no_website_green(self):
        self.data["site_status"] = "LIVE"
        self.assertTrue(any("production release" in x for x in self.issues()))

    def test_no_fake_php_pipeline(self):
        self.data["current_source_candidate"]["pipeline"] = "SUCCESS"
        self.assertTrue(any("patch invented" in x for x in self.issues()))

    def test_page_ctr_consistency(self):
        self.data["pages"][0]["ctr"] = 0.99
        self.assertTrue(any("percentage inconsistent" in x for x in self.issues()))

    def test_query_cannot_be_ai_prompt(self):
        self.data["queries"][0]["ai_response_prompt_executed"] = True
        self.assertTrue(any("fabricated as AI answer" in x for x in self.issues()))

    def test_cannot_assume_zero_traffic_from_missing_ga4(self):
        self.data["secondary_source_checks"]["google_analytics_4"]["interpretation"] = "ZERO_TRAFFIC"
        self.assertTrue(any("GA4 connector gap" in x for x in self.issues()))

    def test_no_fake_attention_all_green(self):
        self.data["attention_all_green_gates"][2]["status"] = "PASS"
        self.assertTrue(any("unapproved ALL GREEN gate" in x or "blocked gates falsely marked green" in x for x in self.issues()))

    def test_missing_top8_evidence_fails(self):
        self.data["pages"][0]["clicks"] = 0
        self.assertTrue(any("primary GSC evidence mutated" in x for x in self.issues()))


if __name__ == "__main__":
    unittest.main()
