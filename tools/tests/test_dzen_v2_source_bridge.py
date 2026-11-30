"""Negative regression tests for the pinned Dzen OpenCode source bridge."""
from __future__ import annotations

import copy
import json
import unittest

from tools.check_dzen_v2_source_bridge import BRIDGE, OCTOBER, FORTY, issues


class TestDzenV2Bridge(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.snapshot = json.loads(BRIDGE.read_text(encoding="utf-8"))
        cls.october = json.loads(OCTOBER.read_text(encoding="utf-8"))
        cls.previous = json.loads(FORTY.read_text(encoding="utf-8"))

    def setUp(self):
        self.data = copy.deepcopy(self.snapshot)

    def errors(self):
        return issues(self.data, self.october, self.previous)

    def test_baseline_passes(self):
        self.assertEqual(self.errors(), [])

    def test_counts_are_153_172_30(self):
        self.assertEqual(
            self.data["source_report_by_type"], {"article": 153, "video": 172, "short": 30}
        )

    def test_commit_cannot_drift_to_main(self):
        self.data["source_commit_sha"] = "main"
        self.assertTrue(any("immutable" in e for e in self.errors()))

    def test_duplicate_post_id_rejected(self):
        self.data["posts"][1]["post_id"] = self.data["posts"][0]["post_id"]
        self.assertTrue(any("duplicate id" in e for e in self.errors()))

    def test_missing_post_path_rejected(self):
        self.data["posts"][0]["archived_markdown_path"] = "missing.md"
        self.assertTrue(any("source file path" in e for e in self.errors()))

    def test_corrupt_blob_sha_rejected(self):
        self.data["posts"][0]["archived_blob_sha"] = "invalid"
        self.assertTrue(any("blob digest" in e for e in self.errors()))

    def test_legacy_october_crosswalk_rejected_when_changed(self):
        row = next(x for x in self.data["posts"] if x["old_october_listing_id"])
        row["old_october_listing_id"] = "DZA-999"
        self.assertTrue(any("October crosswalk" in e for e in self.errors()))

    def test_40_audit_crosswalk_rejected_when_changed(self):
        row = next(x for x in self.data["posts"] if x["prior_40_audit_id"])
        row["prior_40_audit_id"] = "DZ40-999"
        self.assertTrue(any("old 40-audit crosswalk" in e for e in self.errors()))

    def test_fake_video_transcript_rejected(self):
        row = next(x for x in self.data["posts"] if x["type"] == "video")
        row["text_available"] = "VIDEO_TRANSCRIPT_VERIFIED"
        self.assertTrue(any("promoted media" in e for e in self.errors()))

    def test_live_version_false_positive_rejected(self):
        self.data["posts"][0]["comparison_with_live_version"] = "VERIFIED"
        self.assertTrue(any("live source comparison" in e for e in self.errors()))

    def test_wrong_short_permalink_rejected(self):
        row = next(x for x in self.data["posts"] if x["type"] == "short")
        row["url"] = row["url"].replace("/shorts/", "/video/watch/")
        self.assertTrue(any("unexpected original URL" in e for e in self.errors()))

    def test_missing_prior_audit_row_detected(self):
        broken_prior = copy.deepcopy(self.previous)
        broken_prior["items"].pop()
        self.assertTrue(any("historical map sizes" in e for e in issues(self.data, self.october, broken_prior)))


if __name__ == "__main__":
    unittest.main()
