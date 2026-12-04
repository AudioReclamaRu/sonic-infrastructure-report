"""Negative regression tests for the owner-supplied Dzen discovery catalogue."""
from __future__ import annotations

import copy
import json
import unittest
from pathlib import Path

from tools.check_dzen_discovery_index import ROOT, CURRENT, PRIOR, check


class TestDzenOwnerArchive(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.good = json.loads((ROOT / CURRENT).read_text(encoding="utf-8"))
        cls.prior = json.loads((ROOT / PRIOR).read_text(encoding="utf-8"))

    def setUp(self):
        self.data = copy.deepcopy(self.good)

    def errors(self):
        return check(self.data, self.prior)

    def test_baseline_passes(self):
        self.assertEqual(self.errors(), [])

    def test_source_has_116_articles_172_videos(self):
        self.assertEqual((len(self.data["articles"]), len(self.data["videos"])), (116, 172))

    def test_duplicate_article_rejected(self):
        self.data["articles"][1]["url"] = self.data["articles"][0]["url"]
        self.assertTrue(any("duplicate article URL" in e for e in self.errors()))

    def test_duplicate_video_rejected(self):
        self.data["videos"][1]["url"] = self.data["videos"][0]["url"]
        self.assertTrue(any("duplicate video URL" in e for e in self.errors()))

    def test_wrong_article_scheme_rejected(self):
        self.data["articles"][0]["url"] = "http://dzen.ru/a/unsafe"
        self.assertTrue(any("invalid article URL" in e for e in self.errors()))

    def test_inflated_full_text_rejected(self):
        self.data["articles"][0]["full_text_verified"] = True
        self.assertTrue(any("full-text status" in e for e in self.errors()))

    def test_inflated_video_review_rejected(self):
        self.data["videos"][0]["full_media_reviewed"] = True
        self.assertTrue(any("false video review" in e for e in self.errors()))

    def test_changed_40_audit_crosswalk_rejected(self):
        self.data["articles"][0]["old_40_audit_id"] = "DZ40-999"
        self.assertTrue(any("crosswalk drift" in e for e in self.errors()))

    def test_unmatched_audit_urls_cannot_disappear(self):
        self.data["old_40_unmatched_urls"].pop()
        self.assertTrue(any("unmatched prior-audit URLs drift" in e for e in self.errors()))

    def test_fake_import_count_rejected(self):
        self.data["article_body_imported_count"] = 116
        self.assertTrue(any("importing full article bodies" in e for e in self.errors()))

    def test_bad_topic_label_rejected(self):
        self.data["articles"][0]["topic_labels_from_title_only"].append("SCIENTIFICALLY_VERIFIED")
        self.assertTrue(any("invalid topic tags" in e for e in self.errors()))

    def test_bad_intro_evidence_rejected(self):
        self.data["articles"][0]["read_state"] = "FULL_READ"
        self.assertTrue(any("false excerpt status" in e for e in self.errors()))

    def test_private_export_is_not_claimed_public(self):
        self.data["source_location"] = "public GitHub dump of owner dashboard"
        self.assertTrue(any("source provenance missing" in e for e in self.errors()))

    def test_previous_audit_is_not_rewritten(self):
        prior = copy.deepcopy(self.prior)
        prior["items"].pop()
        self.assertTrue(any("requires 40 records" in e for e in check(self.data, prior)))


if __name__ == "__main__":
    unittest.main()
