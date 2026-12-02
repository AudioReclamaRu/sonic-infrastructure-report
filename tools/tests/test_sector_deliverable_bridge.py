"""Offline sector evidence and anti-overclaim regressions."""
import copy
import unittest

from tools.portfolio_semantic_catalog import load as load_catalog
from tools.sector_deliverable_bridge import ROOT, BRIDGE, REFS, Bridge, load, read

class SectorBridgeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = read(ROOT, BRIDGE)
        cls.catalog = load_catalog(ROOT)
        cls.refs = [read(ROOT, REFS[k]) for k in
                    ("atlas", "cases", "questions", "tasks", "routes", "authority_dedup")]
        cls.historical = (ROOT / REFS["historical_sector_atlas"]).read_text(encoding="utf-8")
        cls.b = load()

    def modified(self, data):
        return Bridge(data, self.catalog, *self.refs, self.historical)

    def test_exact_sector_and_lane_coverage(self):
        self.assertEqual(len(self.b.sectors), 18)
        self.assertEqual(len(self.b.lanes), 36)
        for ident in self.b.sectors:
            result = self.b.sector(ident)
            self.assertIsNone(result["route"])
            self.assertTrue(result["lanes"])
        self.assertEqual(self.b.data["totals"]["assigned_sector_filter_objects"], 58)

    def test_finance_deliverables_are_distinct(self):
        ids = {x["id"] for x in self.b.sector("finance")["lanes"]}
        self.assertEqual(ids, {"bank_ivr", "finance_ads", "finance_explainer"})
        packets = [self.b.lane(x) for x in ids]
        self.assertEqual(len({p["route"]["url"] for p in packets}), 3)

    def test_transport_reference_not_order(self):
        airport = self.b.lane("airport_announcements")
        self.assertIsNone(airport["route"])
        self.assertTrue(airport["proof_reference"]["not_an_order_route"])
        self.assertIsNone(self.b.lane("rail_messages")["route"])
        for ident, task_id in (("airport_announcements", "airport_announcements"),
                               ("rail_messages", "rail_announcements")):
            packet = self.b.lane(ident)
            brief = packet["brief_intake"]
            self.assertEqual(brief["task_id"], task_id)
            self.assertEqual(brief["id"], "general_voice_order_intake")
            self.assertEqual(brief["url"], "https://www.audio-reclama.ru/online-zakaz.html")
            self.assertTrue(brief["not_dedicated_checkout"])
            self.assertFalse(brief["live_verified"])
            self.assertFalse(packet["policy"]["ready_to_publish"])
        self.assertIsNone(self.b.lane("smb_separate_product")["brief_intake"])
        self.assertIsNone(self.b.lane("bank_ivr")["brief_intake"])
        self.assertIsNone(self.b.lane("unknown")["brief_intake"])
        self.assertNotIn("brief_intake", self.b.sector("airport"))

    def test_brief_intake_wrong_or_missing_link_rejected(self):
        for lane, task_id in (("airport_announcements", "rail_announcements"),
                              ("airport_announcements", None),
                              ("bank_ivr", "airport_announcements"),
                              ("smb_separate_product", "airport_announcements")):
            data = copy.deepcopy(self.data)
            next(a for a in data["lanes"] if a["id"] == lane)["brief_intake_task_id"] = task_id
            with self.subTest(lane=lane, task=task_id):
                with self.assertRaisesRegex(ValueError, "brief intake link drift"):
                    self.modified(data)

    def test_brief_intake_cannot_be_redirected_to_product(self):
        refs = copy.deepcopy(self.refs)
        route = next(r for r in refs[4]["routes"] if r["id"] == "general_voice_order_intake")
        route["destination_url"] = "https://audio.plus/"
        with self.assertRaisesRegex(ValueError, "unsafe brief intake"):
            Bridge(self.data, self.catalog, *refs, self.historical)

    def test_pharma_translation_not_proven_by_ads(self):
        self.assertEqual(len(self.b.lane("pharma_ad")["objects"]), 4)
        translated = self.b.lane("pharma_translation")
        self.assertEqual(translated["objects"], [])
        self.assertEqual(translated["cases"], [])
        self.assertEqual(translated["lane"]["evidence_class"], "METHOD_OR_SERVICE_ONLY")

    def test_game_voice_not_text_translation(self):
        voice = self.b.lane("game_voices")
        self.assertEqual([x["id"] for x in voice["cases"]], ["CASE-022"])
        self.assertEqual(self.b.lane("game_text")["cases"], [])
        self.assertEqual(self.b.lane("game_text")["objects"], [])

    def test_product_hold(self):
        out = self.b.lane("smb_separate_product")
        self.assertEqual(len(out["objects"]), 8)
        self.assertIsNone(out["route"])
        self.assertIsNone(out["proof_reference"])
        self.assertTrue(all(x["topic_id"] == "audio_plus_sample" for x in out["objects"]))

    def test_unknown_never_guesses(self):
        for value in ("", "finance+games", "unknown", "bank_ivr and rail_messages"):
            self.assertIsNone(self.b.lane(value)["route"])
            self.assertEqual(self.b.lane(value)["objects"], [])
            self.assertIsNone(self.b.sector(value)["route"])

    def test_promoted_lane_rejected(self):
        d = copy.deepcopy(self.data)
        d["lanes"][0]["ready_to_publish"] = True
        with self.assertRaisesRegex(ValueError, "promoted"):
            self.modified(d)

    def test_wrong_sector_rejected(self):
        d = copy.deepcopy(self.data)
        next(a for a in d["lanes"] if a["id"] == "finance_ads")["object_ids"] = ["MEDIA-SRCMEDIA-057"]
        with self.assertRaisesRegex(ValueError, "literal sector"):
            self.modified(d)

    def test_unrelated_case_rejected(self):
        d = copy.deepcopy(self.data)
        next(a for a in d["lanes"] if a["id"] == "pharma_ad")["case_ids"] = ["CASE-002"]
        with self.assertRaisesRegex(ValueError, "unrelated case"):
            self.modified(d)

    def test_product_crossing_rejected(self):
        d = copy.deepcopy(self.data)
        next(a for a in d["lanes"] if a["id"] == "finance_ads")["object_ids"] = ["MEDIA-SRCMEDIA-111"]
        with self.assertRaisesRegex(ValueError, "unrelated object"):
            self.modified(d)

    def test_authority_drift_rejected(self):
        d = copy.deepcopy(self.data)
        d["lanes"][0]["authority_topic_ids"] = []
        with self.assertRaisesRegex(ValueError, "authority reuse"):
            self.modified(d)

    def test_sector_filter_coverage_drift_rejected(self):
        d = copy.deepcopy(self.data)
        d["unassigned_literal_sector_objects"].pop()
        with self.assertRaisesRegex(ValueError, "literal sector coverage"):
            self.modified(d)

    def test_bad_aggregate_rejected(self):
        d = copy.deepcopy(self.data)
        d["totals"]["distinct_case_ids"] += 1
        with self.assertRaisesRegex(ValueError, "totals"):
            self.modified(d)

if __name__ == "__main__":
    unittest.main()
