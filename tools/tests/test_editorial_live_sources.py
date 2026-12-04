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

    def test_n52_owner_confirmed_channel_cannot_change(self):
        self.data["editorial_units"][1]["verified_public_primary"] = "https://t.me/random_n52"
        self.assertTrue(any("owner-confirmed channel identity drift" in e for e in self.errors()))

    def test_n52_permalink_template_cannot_change(self):
        self.data["editorial_units"][1]["permalink_template"] = "https://t.me/random/{message_id}"
        self.assertTrue(any("N52 permalink pattern drift" in e for e in self.errors()))

    def test_cannot_pretend_n52_posts_verified(self):
        self.data["editorial_units"][1]["baseline_status"] = "NEW_POSTS_VERIFIED"
        self.assertTrue(any("post verification was promoted" in e for e in self.errors()))

    def test_n52_no_fabricated_cursor(self):
        self.data["editorial_units"][1]["baseline_last_seen_message_id"] = 1
        self.assertTrue(any("invent a message cursor" in e for e in self.errors()))

    def test_n52_no_fabricated_post_ids(self):
        self.data["editorial_units"][1]["observed_public_permalink_ids"] = [1]
        self.assertTrue(any("invent a message cursor" in e for e in self.errors()))

    def test_owner_confirmation_is_required(self):
        self.data["editorial_units"][1]["owner_confirmation"] = "INFERRED"
        self.assertTrue(any("owner confirmation missing" in e for e in self.errors()))

    def test_no_fake_public_display_name(self):
        self.data["editorial_units"][1]["public_displayed_title"] = "Первоисточник(52)"
        self.assertTrue(any("public display name drift" in e for e in self.errors()))

    def test_cannot_pretend_public_posts_read(self):
        self.data["editorial_units"][1]["primary_access"] = "PUBLIC_POSTS_FULLY_VERIFIED"
        self.assertTrue(any("channel access status is unsupported" in e for e in self.errors()))

    def test_dzen_timeout_is_not_publication_absence(self):
        self.data["editorial_units"][0]["secondary_mirrors"][0]["access"] = "VERIFIED_FULL"
        self.assertTrue(any("Dzen mirror unavailable" in e for e in self.errors()))


if __name__ == "__main__":
    unittest.main()
