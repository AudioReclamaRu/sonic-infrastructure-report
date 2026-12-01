"""Reject editorial evidence inflation, stale source locators and graph drift."""
import copy
import unittest
from tools.dzen_professional_lineage import load, validate, retrieve


class DzenProfessionalLineageTests(unittest.TestCase):
    def setUp(self):
        self.data = load()

    def unit(self):
        return self.data[0]["articles"][0]["units"][0]

    def error(self, pattern):
        with self.assertRaisesRegex(ValueError, pattern):
            validate(*self.data)

    def test_baseline(self):
        self.assertEqual(validate(*self.data), (31, 62, 85))

    def test_cq_retrieval(self):
        p = retrieve(*self.data, cq="CQ-063")
        self.assertEqual(p["status"], "EDITORIAL_CONTEXT_ONLY")
        self.assertEqual({x["post_id"] for x in p["matches"]}, {"WoLLiKhnMWD3x4nn", "WoK6jhaKke-vlT7k", "WoLUy_Axc_DnPTsE"})
        self.assertFalse(p["policy"]["automatic_client_reply_permitted"])

    def test_article_retrieval_pinned_not_live(self):
        p = retrieve(*self.data, article="WoLL01eQaoZ9_k7f")
        self.assertEqual(len(p["matches"]), 2)
        for row in p["matches"]:
            self.assertIn("730d9616a62719ad6ca23fb84e21bb9cc9cb3ba8", row["pinned_source_url"])
            self.assertEqual(row["live_comparison"], "NOT_EXECUTED")

    def test_acoustics_domain_returns_historical_limits(self):
        p = retrieve(*self.data, domain="KB-002")
        self.assertTrue(any("50/80%" in x["unit"]["prohibited_transfer"] for x in p["matches"]))
        self.assertFalse(p["policy"]["independent_expert_review"])

    def test_new_archive_units_are_pinned_and_nonpublished(self):
        for row in self.data[0]["articles"][9:]:
            p = retrieve(*self.data, article=row["post_id"])
            self.assertEqual(len(p["matches"]), 2)
            for match in p["matches"]:
                self.assertEqual(match["live_comparison"], "NOT_EXECUTED")
                self.assertEqual(match["unit"]["site_publication"], "NOT_AUTHORIZED")
                self.assertEqual(match["unit"]["method_status"], "PROPOSED_NOT_EXECUTED")

    def test_music_rights_context_keeps_historical_limits(self):
        p = retrieve(*self.data, cq="CQ-049")
        self.assertEqual({m["unit"]["id"] for m in p["matches"]}, {"EDK-027", "EDK-028"})
        self.assertTrue(all(m["unit"]["site_publication"] == "NOT_AUTHORIZED" for m in p["matches"]))
        self.assertFalse(p["policy"]["rights_for_republication_verified"])

    def test_breathing_source_retains_reviewed_safety_limit(self):
        row = next(a for a in self.data[0]["articles"] if a["post_id"] == "Wrj4XkvxYTasbZn0")
        row["units"][0]["prohibited_transfer"] = "Не обещать гарантированный результат."
        self.error("reviewed safety boundary changed")

    def test_infrastructure_and_indoor_safety_limits_cannot_be_weakened(self):
        for unit_id in ("EDK-039", "EDK-040", "EDK-046", "EDK-053",
                        "EDK-055", "EDK-056", "EDK-061", "EDK-062"):
            with self.subTest(unit_id=unit_id):
                data = copy.deepcopy(self.data)
                unit = next(u for a in data[0]["articles"] for u in a["units"] if u["id"] == unit_id)
                unit["prohibited_transfer"] = "Ограничение снято без проверки."
                with self.assertRaisesRegex(ValueError, "reviewed safety boundary changed"):
                    validate(*data)

    def test_no_match_does_not_infer(self):
        self.assertEqual(retrieve(*self.data, cq="CQ-136")["status"], "NO_LINK_IN_THIS_PACK")

    def test_unknown_query(self):
        with self.assertRaisesRegex(ValueError, "unknown CQ"):
            retrieve(*self.data, cq="CQ-999")

    def test_wrong_blob(self):
        self.data[0]["articles"][0]["archived_blob_sha"] = "0" * 40
        self.error("source locator drift")

    def test_wrong_source_url(self):
        self.data[0]["articles"][0]["source_url"] = "https://example.invalid"
        self.error("source locator drift")

    def test_wrong_origin(self):
        self.data[0]["source_commit"] = "main"
        self.error("immutable archive")

    def test_duplicate_article(self):
        self.data[0]["articles"].append(copy.deepcopy(self.data[0]["articles"][0]))
        self.error("duplicate source identity")

    def test_video_cannot_be_read_article(self):
        p = next(x for x in self.data[1]["posts"] if x["post_id"] == self.data[0]["articles"][0]["post_id"])
        p["text_scope"] = "video_title_description_no_public_transcript"
        self.error("invalid article scope")

    def test_live_verification_not_inferred(self):
        self.data[0]["articles"][0]["live_comparison"] = "PASS"
        self.error("article evidence falsely promoted")

    def test_author_not_inferred(self):
        self.data[0]["articles"][0]["attribution"] = "PERSONAL_AUTHOR_VERIFIED"
        self.error("article evidence falsely promoted")

    def test_scientific_evidence_not_inferred(self):
        self.unit()["independent_evidence"] = "PROVEN"
        self.error("unit evidence falsely promoted")

    def test_method_not_run(self):
        self.unit()["method_status"] = "EXECUTED"
        self.error("unit evidence falsely promoted")

    def test_limit_required(self):
        self.unit()["prohibited_transfer"] = ""
        self.error("missing observation")

    def test_unmapped_query(self):
        self.unit()["cq_ids"] = ["CQ-999"]
        self.error("unknown or duplicate cq_ids")

    def test_unmapped_domain(self):
        self.unit()["domain_ids"] = ["KB-999"]
        self.error("unknown or duplicate domain_ids")

    def test_missing_asset(self):
        self.unit()["method_asset"] = "knowledge/NOT_FOUND.md"
        self.error("missing or unsafe")

    def test_traversal_asset(self):
        self.unit()["method_asset"] = "../outside.md"
        self.error("missing or unsafe")

    def test_no_full_text_copied(self):
        self.data[0]["policy"]["original_text_copied"] = True
        self.error("unsafe editorial release")

    def test_website_release_not_authorized(self):
        self.data[0]["policy"]["website_release"] = "LIVE"
        self.error("unsafe editorial release")

    def test_count_inflation(self):
        self.data[0]["counts"]["articles_reviewed_in_this_pack"] = 153
        self.error("count or scope inflation")

    def test_old_claims_not_silently_removed(self):
        self.data[0]["articles"][2]["units"].pop()
        self.error("article units incomplete")


if __name__ == "__main__":
    unittest.main()
