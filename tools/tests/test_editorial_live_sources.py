"""Negative regression tests for two distinct editorial publisher identities."""
from __future__ import annotations

import copy
import json
import unittest

from tools.check_editorial_live_sources import INDEX, check


class TestLiveSources(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.good = json.loads(INDEX.read_text(encoding="utf-8"))

    def setUp(self):
        self.data = copy.deepcopy(self.good)

    def errors(self):
        return check(self.data)

    def test_baseline_passes(self):
        self.assertEqual(self.errors(), [])

    def test_no_auto_publishing(self):
        self.data["auto_publishing"] = True
        self.assertTrue(any("read-only" in e for e in self.errors()))

    def test_no_website_deploy(self):
        self.data["web_deploy"] = True
        self.assertTrue(any("read-only" in e for e in self.errors()))

    def test_not_one_editorial_namespace(self):
        self.data["editorial_units"].pop()
        self.assertTrue(any("two distinct" in e for e in self.errors()))

    def test_culture_telegram_identity_must_not_change_silently(self):
        self.data["editorial_units"][0]["verified_public_primary"] = "https://t.me/s/audioreclamaru"
        self.assertTrue(any("primary identity drift" in e for e in self.errors()))

    def test_telegram_permalink_must_match(self):
        self.data["editorial_units"][0]["permalink_template"] = "https://t.me/other/{message_id}"
        self.assertTrue(any("permalink template" in e for e in self.errors()))

    def test_first_sample_must_have_no_duplicates(self):
        self.data["editorial_units"][0]["observed_public_permalink_ids"][1] = 87
        self.assertTrue(any("sample invalid" in e for e in self.errors()))

    def test_first_sample_cursor_consistency(self):
        self.data["editorial_units"][0]["baseline_last_seen_message_id"] = 120
        self.assertTrue(any("checkpoint inconsistent" in e for e in self.errors()))

    def test_cannot_invent_n52_channel(self):
        self.data["editorial_units"][1]["verified_public_primary"] = "https://t.me/s/random_n52"
        self.assertTrue(any("N52 identity cannot" in e for e in self.errors()))

    def test_cannot_pretend_n52_verified(self):
        self.data["editorial_units"][1]["primary_access"] = "PUBLIC_PREVIEW_VERIFIED"
        self.assertTrue(any("N52 source verification" in e for e in self.errors()))

    def test_dzen_timeout_is_not_publication_absence(self):
        self.data["editorial_units"][0]["secondary_mirrors"][0]["access"] = "VERIFIED_FULL"
        self.assertTrue(any("Dzen mirror unavailable" in e for e in self.errors()))


if __name__ == "__main__":
    unittest.main()
