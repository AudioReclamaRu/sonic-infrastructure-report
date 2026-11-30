"""Negative regressions for studio translation and localization source graph."""
from __future__ import annotations

import copy
import json
import unittest

from tools.check_translation_localization_kb import FILES, ROOT, validate


class TestTranslationLocalizationKb(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.originals = {
            k: json.loads((ROOT / path).read_text(encoding="utf-8"))
            for k, path in FILES.items()
        }

    def setUp(self):
        self.data = copy.deepcopy(self.originals)

    def errors(self):
        return validate(ROOT, self.data)

    def case(self, ident):
        return next(x for x in self.data["cases"]["entries"] if x["id"] == ident)

    def source(self, ident):
        return next(x for x in self.data["sources"]["sources"] if x["id"] == ident)

    def test_baseline(self):
        self.assertEqual(self.errors(), [])

    def test_complete_source_case_answer_inventory(self):
        self.assertEqual(len(self.data["sources"]["sources"]), 55)
        self.assertEqual(len(self.data["cases"]["entries"]), 18)
        self.assertEqual(len(self.data["qa"]["checks"]), 55)
        self.assertEqual(len(self.data["intents"]["answers"]), 24)

    def test_pinned_355_article_video_short_counts(self):
        self.assertEqual(self.data["dzen"]["counts"], {"article": 153, "video": 172, "short": 30})

    def test_missing_russian_wealth_case_fails(self):
        self.data["cases"]["entries"] = [c for c in self.data["cases"]["entries"] if c["id"] != "TL-C005"]
        self.assertTrue(any("18-case scope-aware baseline regressed" in e for e in self.errors()))

    def test_fake_russian_wealth_language_fails(self):
        self.case("TL-C005")["target_locale"] = ["ru", "de"]
        self.assertTrue(any("Русское богатство bilingual studio story lost" in e for e in self.errors()))

    def test_named_english_voice_not_auto_translated(self):
        self.case("TL-C007")["translation_proof"] = "COMPLETE_GERMAN_TO_ENGLISH_TRANSLATION_BY_STUDIO"
        self.assertTrue(any("voice sample falsely promoted" in e for e in self.errors()))

    def test_rzd_multilingual_voice_not_auto_translation(self):
        self.case("TL-C004")["translation_proof"] = "STUDIO_TRANSLATED_TO_ENGLISH"
        self.assertTrue(any("voice sample falsely promoted" in e for e in self.errors()))

    def test_promethean_not_paid_client(self):
        self.case("TL-C013")["classification"] = "CLIENT_CASE_FIRST_PARTY"
        self.assertTrue(any("academic material promoted to client case" in e for e in self.errors()))

    def test_kalinin_agriculture_illustration_not_client(self):
        self.case("TL-C014")["classification"] = "CLIENT_CASE_FIRST_PARTY"
        self.assertTrue(any("academic material promoted to client case" in e for e in self.errors()))

    def test_owner_audioguide_testimony_preserved(self):
        self.case("TL-C010")["source_ids"].remove("TL-S049")
        self.assertTrue(any("owner testimony" in e for e in self.errors()))

    def test_moldovan_locale_not_inferred(self):
        self.case("TL-C003")["target_locale"].append("ro-MD")
        self.assertTrue(any("Moldovan official locale artificially inferred" in e for e in self.errors()))

    def test_client_rights_not_assumed(self):
        self.case("TL-C001")["rights_for_republication"] = "GRANTED"
        self.assertTrue(any("rights falsely released" in e for e in self.errors()))

    def test_historical_project_not_current(self):
        self.case("TL-C002")["recent_client_relationship"] = "CURRENT"
        self.assertTrue(any("falsely promoted as current" in e for e in self.errors()))

    def test_fabricated_qa_run_fails(self):
        self.data["qa"]["checks"][0]["state"] = "PASS"
        self.assertTrue(any("fake executed quality check" in e for e in self.errors()))

    def test_qa_count_drift_fails(self):
        self.data["qa"]["checks"].pop()
        self.assertTrue(any("55 quality checks" in e for e in self.errors()))

    def test_buyer_answers_cannot_be_published(self):
        self.data["intents"]["answers"][0]["site_publication"] = "PUBLISHED"
        self.assertTrue(any("buyer answer falsely approved" in e for e in self.errors()))

    def test_source_disappearance_fails(self):
        self.data["sources"]["sources"] = [x for x in self.data["sources"]["sources"] if x["id"] != "TL-S022"]
        self.assertTrue(any("55-source provenance baseline regressed" in e for e in self.errors()))

    def test_dzen_archive_pin_must_not_move(self):
        self.data["dzen"]["source_commit"] = "fake-sha"
        self.assertTrue(any("Dzen archive pin lost" in e for e in self.errors()))

    def test_dzen_archive_individual_blob_must_not_move(self):
        self.data["dzen"]["entries"][0]["source_blob_sha"] = "not-real"
        self.assertTrue(any("Dzen archive record changed" in e for e in self.errors()))

    def test_no_fake_video_transcript(self):
        video = next(x for x in self.data["dzen"]["entries"] if x["type"] == "video")
        video["archive_content_status"] = "FULL_VIDEO_TRANSCRIPT"
        self.assertTrue(any("video/short transcript invented" in e for e in self.errors()))

    def test_authoritative_personal_signature_not_assumed(self):
        self.data["dzen"]["deep_read_article_ids"].append("XMKysxXfYACzwfEb")
        self.assertTrue(any("unverified detailed read promoted" in e for e in self.errors()))

    def test_unknown_professional_route_fails(self):
        self.data["intents"]["answers"][0]["service_route_id"] = "PROVIDER_NONE"
        self.assertTrue(any("unknown professional buyer route" in e for e in self.errors()))

    def test_buyer_answer_missing_case_fails(self):
        self.data["intents"]["answers"][0]["case_ids"] = ["TL-C888"]
        self.assertTrue(any("case evidence missing" in e for e in self.errors()))

    def test_unverified_source_domain_rejected(self):
        self.source("TL-S001")["url"] = "https://example.com/false-studio-case"
        self.assertTrue(any("source host not approved" in e for e in self.errors()))

    def test_dzen_article_scope_cannot_fake_video(self):
        x = self.source("TL-S019")
        x["text_scope"] = "ARCHIVED_VIDEO_TRANSCRIPT"
        self.assertTrue(any("article falsely claims some other text scope" in e for e in self.errors()))

    def test_unnumbered_new_qa_must_not_be_accepted(self):
        self.data["qa"]["checks"].append({
            "id": "TL-QA-001", "stage": "T0", "state": "PROPOSED_NOT_EXECUTED",
        })
        self.assertTrue(any("duplicate ID" in e for e in self.errors()))


if __name__ == "__main__":
    unittest.main()
