"""Regression tests: page-level search evidence is not demand for 136 editorial CQs."""
from __future__ import annotations

import contextlib
import copy
import io
import json
import unittest

from tools.check_cq_search_evidence import (
    SNAPSHOT, PacketError, check_graph, load_sources, main,
    make_search_evidence, page_summary, _clean_urls,
)


class TestCQSearchEvidence(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.base = load_sources()

    def setUp(self):
        self.data = copy.deepcopy(self.base)

    def errors(self):
        try:
            _clean_urls(self.data)
        except PacketError as exc:
            return str(exc)
        return ""

    def test_baseline_covers_136_answers_but_only_10_pages(self):
        self.assertEqual(check_graph(self.data), (136, 106, 10))

    def test_presentation_route_uses_exact_observed_page_without_claiming_cq_traffic(self):
        summary = page_summary(self.data)
        membership = {p["route_id"]: p["linked_question_ids"] for p in summary["pages"]}
        self.assertEqual(sum(bool(ids) for ids in membership.values()), 8)
        self.assertEqual(membership["presentation_voiceover_production"], ["CQ-089"])
        self.assertNotIn("CQ-089", membership["video_voiceover_production"])
        q = make_search_evidence("CQ-089", self.data)
        pages = q["organic_search"]["observed_page_associations"]
        self.assertEqual([p["route_id"] for p in pages], ["presentation_voiceover_production"])
        self.assertIsNone(q["organic_search"]["question_specific_impressions"])
        self.assertIsNone(q["organic_search"]["question_specific_clicks"])

    def test_presentation_route_regression_is_rejected(self):
        crosswalk = "knowledge/AGENT_136_COMPETENCE_CROSSWALK.v1.json"
        row = next(r for r in self.data["answers"][crosswalk]["links"] if r["query_id"] == "CQ-089")
        row["service_route_id"] = "video_voiceover_production"
        row["service_url"] = "https://www.audio-reclama.ru/audio/ozvuchka-video.html"
        with self.assertRaisesRegex(PacketError, "evidence page/CQ overlap"):
            check_graph(self.data)

    def test_exact_page_aggregate_uses_only_distinct_urls(self):
        page = page_summary(self.data)
        self.assertEqual(page["selected_page_level_totals"]["clicks"], 46)
        self.assertEqual(page["selected_page_level_totals"]["impressions"], 1221)
        self.assertEqual(page["joined_cqs"], 106)
        self.assertEqual(page["unjoined_cqs"], 30)
        self.assertEqual(sum(r["observed_clicks"] for r in page["pages"]), 46)

    def test_27_day_old_snapshot_must_not_be_treated_as_trend(self):
        self.assertEqual(self.data["snapshot"]["scope"]["old_snapshot_direct_trend"],
                         "NOT_COMPARABLE_DATES")
        self.assertEqual(page_summary(self.data)["cross_period_comparison"], "NOT_CALCULATED")

    def test_raw_query_rows_not_same_denominator_as_page_rows(self):
        s = self.data["snapshot"]["statistics"]
        self.assertEqual((s["page_query_rows_returned"], s["page_query_rows_clicks_visible"],
                          s["page_query_rows_impressions_visible"]), (121, 41, 660))
        self.assertEqual((s["clicks"], s["impressions"]), (46, 1221))

    def test_audio_book_page_is_related_not_query_traffic(self):
        q = make_search_evidence("CQ-104", self.data)
        self.assertIn(q["organic_search"]["status"],
                      {"EXACT_DESTINATION_PAGE_ASSOCIATION_FOUND",
                       "NO_EXACT_MATCH_IN_SELECTED_10_PAGE_SNAPSHOT"})
        self.assertIsNone(q["organic_search"]["question_specific_clicks"])
        self.assertEqual(q["organic_search"]["question_specific_search_volume"], "NOT_MEASURED")

    def test_ivr_reuses_page_metrics_without_summing_per_cq(self):
        q = make_search_evidence("CQ-063", self.data)
        linked = q["organic_search"]["observed_page_associations"]
        self.assertTrue(any(x["route_id"] == "ivr_voice_production" for x in linked))
        self.assertTrue(any(x["scope"] == "PAGE_METRICS_NOT_ATTRIBUTABLE_TO_THIS_CQ" for x in linked))
        self.assertIsNone(q["organic_search"]["question_specific_impressions"])

    def test_unmatched_cq_is_unknown_not_zero_visibility(self):
        report = page_summary(self.data)
        linked = {qid for p in report["pages"] for qid in p["linked_question_ids"]}
        unlinked = next(f"CQ-{i:03d}" for i in range(1, 137)
                        if f"CQ-{i:03d}" not in linked)
        q = make_search_evidence(unlinked, self.data)
        self.assertEqual(q["organic_search"]["status"], "NO_EXACT_MATCH_IN_SELECTED_10_PAGE_SNAPSHOT")
        self.assertIsNone(q["organic_search"]["question_specific_clicks"])

    def test_open_seo_unconfigured_is_not_failed_brand_visibility(self):
        q = make_search_evidence("CQ-033", self.data)
        self.assertFalse(q["ai_answers"]["tracked"])
        self.assertEqual(q["ai_answers"]["baseline"], "NOT_COLLECTED")
        self.assertIsNone(q["ai_answers"]["brand_mention_rate"])
        self.assertEqual(q["ai_answers"]["ai_competitor_gap"], "UNKNOWN")

    def test_normalize_different_role_same_url_once(self):
        q = make_search_evidence("CQ-063", self.data)
        urls = [x["url"] for x in q["organic_search"]["observed_page_associations"]]
        self.assertEqual(len(urls), len(set(urls)))

    def test_reference_to_10_pages_does_not_change_live_release(self):
        q = make_search_evidence("CQ-001", self.data)
        self.assertEqual(q["safety"]["website_release"], "HOLD")
        self.assertFalse(q["safety"]["automatic_client_reply_permitted"])

    def test_outside_property_url_rejected(self):
        self.data["snapshot"]["pages"][0]["url"] = "https://other.example.invalid"
        self.assertIn("selected page set", self.errors())

    def test_duplicate_selected_page_rejected(self):
        self.data["snapshot"]["pages"][1]["url"] = self.data["snapshot"]["pages"][0]["url"]
        self.assertIn("duplicate page", self.errors())

    def test_changed_route_identity_rejected(self):
        self.data["snapshot"]["pages"][0]["route_id"] = "NOT-A-REAL-ROUTE"
        self.assertIn("route identity changed", self.errors())

    def test_clicked_more_than_shown_rejected(self):
        self.data["snapshot"]["pages"][0]["google_search_clicks"] = 1000000
        self.assertIn("impossible search count", self.errors())

    def test_ctr_lift_fabrication_rejected(self):
        self.data["snapshot"]["pages"][0]["google_search_ctr"] = 0.90
        self.assertIn("CTR does not agree", self.errors())

    def test_avg_rank_fabrication_rejected(self):
        self.data["snapshot"]["pages"][0]["google_search_average_position"] = 0
        self.assertIn("invalid average", self.errors())

    def test_unsafe_local_ru_market_classification_rejected(self):
        self.data["snapshot"]["scope"]["market"] = "RUSSIA_ONLY"
        self.assertIn("invalid scope", self.errors())

    def test_fake_per_cq_volume_rejected(self):
        self.data["snapshot"]["scope"]["query_to_cq_attribution"] = "OBSERVED_DIRECT"
        self.assertIn("invalid scope", self.errors())

    def test_ai_rate_can_not_be_invented(self):
        self.data["snapshot"]["ai_visibility"]["mention_rate"] = 0.87
        self.assertIn("AI visibility data fabricated", self.errors())

    def test_fabricated_ai_run_can_not_be_assigned(self):
        self.data["snapshot"]["ai_visibility"]["latest_run_id"] = "new-paid-run"
        self.assertIn("AI visibility data fabricated", self.errors())

    def test_premature_site_release_rejected(self):
        self.data["snapshot"]["release"]["website"] = "LIVE"
        self.assertIn("unapproved website", self.errors())

    def test_examples_are_not_cq_queries(self):
        self.data["snapshot"]["selected_query_examples"][0]["scope"] = "CQ_DEMAND_CONFIRMED"
        self.assertIn("cannot be converted into CQ-specific volume", self.errors())

    def test_query_page_mismatch_rejected(self):
        self.data["snapshot"]["selected_query_examples"][0]["page"] = "https://example.invalid"
        self.assertIn("without exact measured page", self.errors())

    def test_page_query_denominator_fabrication_rejected(self):
        self.data["snapshot"]["statistics"]["page_query_rows_clicks_visible"] = 46
        self.assertIn("query-page sample evidence", self.errors())

    def test_question_with_no_matching_record_not_guessed(self):
        with self.assertRaises(PacketError):
            make_search_evidence("CQ-999", self.data)

    def test_cli_summary_and_cq_json_deterministic(self):
        for command in (["--pages"], ["--query-id", "CQ-040"]):
            a, b = io.StringIO(), io.StringIO()
            with contextlib.redirect_stdout(a):
                s1 = main(command)
            with contextlib.redirect_stdout(b):
                s2 = main(command)
            self.assertEqual((s1, s2), (0, 0))
            self.assertEqual(a.getvalue(), b.getvalue())
            self.assertIsInstance(json.loads(a.getvalue()), dict)

    def test_missing_page_record_cannot_pass(self):
        self.data["snapshot"]["pages"].pop()
        self.assertIn("exact 10", self.errors())

    def test_invalid_claims_do_not_affect_page_source_or_greenwash(self):
        q = make_search_evidence("CQ-122", self.data)
        self.assertFalse(q["safety"]["automatic_client_reply_permitted"])
        self.assertEqual(q["conversions"]["orders"], "NOT_MEASURED")
        self.assertEqual(q["ai_answers"]["consumer_ui_ru"], "NOT_EXECUTED")


if __name__ == "__main__":
    unittest.main()
