"""Offline semantic catalog coverage and evidence-boundary regressions."""
import copy
import unittest

from tools.portfolio_semantic_catalog import ROOT, FILES, Catalog, load, read

class PortfolioSemanticTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.inputs = [read(ROOT, p) for p in FILES]
        cls.c = load()

    def mutated(self):
        return copy.deepcopy(self.inputs)

    def test_complete_source_coverage(self):
        self.assertEqual(len(self.c.objects), 236)
        self.assertEqual(sum(len(x["occurrence_ids"]) for x in self.c.objects.values()), 242)
        self.assertEqual(len(self.c.topics), 43)
        self.assertEqual(len(self.c.select_object("MEDIA-SRCMEDIA-037")["objects"][0]["occurrence_ids"]), 4)

    def test_product_and_stop_task_boundaries(self):
        self.assertEqual(len(self.c.select_topic("audio_plus_sample")["objects"]), 8)
        self.assertTrue(all(x["professional_context_route_id"] is None for x in self.c.select_topic("audio_plus_sample")["objects"]))
        for ident in ["product_terms", "pbx_integration", "unknown", ""]:
            self.assertEqual(self.c.select_task(ident)["objects"], [])

    def test_radio_only_professional_context(self):
        result = self.c.select_task("radio_spot")
        self.assertEqual(len(result["objects"]), 98)
        self.assertTrue(all(x["topic_id"] != "audio_plus_sample" and not x["ready_to_publish"] for x in result["objects"]))

    def test_language_scope(self):
        a = self.c.select_topic("language_demo")["objects"]
        self.assertEqual(len(a), 6)
        self.assertEqual({x["declared_language"] for x in a}, {"Английский", "Испанский", "Французский", "Фарси", "Китайский", "Хинди"})
        self.assertTrue(all(not x["case_context_ids"] and not x["translation_context_ids"] for x in a))
        f = self.c.select_object("MEDIA-SRCMEDIA-240")["objects"][0]
        self.assertIn("LANGUAGE_CASE_LIST_DIFFERS", f["review_flags"])
        self.assertEqual(f["declared_duration_attribute"], 74)

    def test_voiceover_not_full_production(self):
        self.assertNotIn("MEDIA-SRCMEDIA-193", {x["id"] for x in self.c.select_task("full_video")["objects"]})
        self.assertIn("MEDIA-SRCMEDIA-193", {x["id"] for x in self.c.select_task("picture_voiceover")["objects"]})
        self.assertEqual(len(self.c.select_task("game_character_voice")["objects"]), 1)
        self.assertEqual(len(self.c.select_task("documentary_soundtrack")["objects"]), 1)

    def test_bank_does_not_prove_multilingual(self):
        self.assertEqual(len(self.c.select_task("multilingual_ivr")["objects"]), 6)
        self.assertTrue(all(x["topic_id"] == "multilingual_ivr" for x in self.c.select_task("multilingual_ivr")["objects"]))

    def test_unknown_video_no_route(self):
        a = self.c.select_object("MEDIA-SRCMEDIA-232")["objects"][0]
        self.assertEqual(a["label_evidence"], "UNRESOLVED")
        self.assertIsNone(a["professional_context_route_id"])
        self.assertEqual(a["case_context_ids"], [])

    def test_missing_occurrence_fails(self):
        a = self.mutated()
        a[0]["objects"].pop()
        with self.assertRaisesRegex(ValueError, "coverage"):
            Catalog(*a)

    def test_duplicate_occurrence_fails(self):
        a = self.mutated()
        a[0]["objects"][0]["occurrence_ids"].append(a[0]["objects"][0]["occurrence_ids"][0])
        with self.assertRaisesRegex(ValueError, "occurrence"):
            Catalog(*a)

    def test_evidence_promotion_fails(self):
        a = self.mutated()
        a[0]["objects"][0]["rights_verified"] = True
        with self.assertRaisesRegex(ValueError, "promotion"):
            Catalog(*a)

    def test_bad_case_link_fails(self):
        a = self.mutated()
        a[0]["objects"][0]["case_context_ids"] = ["CASE-002"]
        with self.assertRaisesRegex(ValueError, "unrelated canonical case"):
            Catalog(*a)

    def test_bad_translation_link_fails(self):
        a = self.mutated()
        next(x for x in a[0]["objects"] if x["id"] == "MEDIA-SRCMEDIA-240")["translation_context_ids"] = ["TL-C003"]
        with self.assertRaisesRegex(ValueError, "language sample promoted|unrelated translation"):
            Catalog(*a)

    def test_bad_series_count_fails(self):
        a = self.mutated()
        a[0]["series"][0]["object_count"] += 1
        with self.assertRaisesRegex(ValueError, "series"):
            Catalog(*a)

    def test_duration_cannot_be_measured(self):
        a = self.mutated()
        next(x for x in a[0]["objects"] if x["id"] == "MEDIA-SRCMEDIA-240")["metadata_evidence"]["status"] = "MEASURED"
        with self.assertRaisesRegex(ValueError, "duration"):
            Catalog(*a)

    def test_bad_aggregate_fails(self):
        a = self.mutated()
        a[0]["totals"]["semantic_objects"] += 1
        with self.assertRaisesRegex(ValueError, "aggregate"):
            Catalog(*a)

if __name__ == "__main__":
    unittest.main()
