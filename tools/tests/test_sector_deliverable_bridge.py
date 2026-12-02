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
                    ("atlas", "cases", "questions", "tasks", "routes", "authority_dedup",
                   "case_sources", "client_letters")]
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

    def test_all_case_citations_resolve_public_source_records(self):
        self.assertEqual(self.b.citation_coverage, {
            "case_ids": 27,
            "source_records": 14,
            "distinct_public_urls": 13,
            "case_source_links": 32,
            "case_context_lanes": 19,
            "case_linked_client_letters": 1,
        })
        source_records = {s["id"]: s for s in self.refs[6]["sources"]}
        for lane in self.b.lanes.values():
            packet = self.b.lane(lane["id"])
            self.assertEqual([c["id"] for c in packet["cases"]], lane["case_ids"])
            for c in packet["cases"]:
                self.assertEqual([s["id"] for s in c["citation_sources"]], c["source_ids"])
                self.assertFalse(c["publication_allowed"])
                self.assertFalse(c["current_contract_verified"])
                for s in c["citation_sources"]:
                    self.assertEqual(s["url"], source_records[s["id"]]["url"])
                    self.assertEqual(s["limitation"], source_records[s["id"]]["limitation"])
                    self.assertFalse(s["live_verified"])
                    self.assertFalse(s["independent_outcome_proof"])

    def test_transport_letter_is_separate_from_studio_quantity(self):
        c = self.b.lane("airport_announcements")["cases"][0]
        self.assertEqual(c["id"], "CASE-004")
        self.assertEqual(c["citation_sources"][0]["url"],
                         "https://www.audio-reclama.ru/project/vnukovo.html")
        letter, = c["client_attributed_testimony"]
        self.assertEqual(letter["id"], "LETTER-001")
        self.assertEqual(letter["document_date"], "2020-01-24")
        self.assertEqual(letter["public_page"], "https://www.audio-reclama.ru/feedbacks.html")
        self.assertFalse(letter["quantitative_outcome_verified"])
        self.assertFalse(letter["contract_acceptance_verified"])
        self.assertEqual(letter["issuer_authentication"], "NOT_INDEPENDENTLY_AUTHENTICATED")
        for ident in self.b.lanes:
            for case in self.b.lane(ident)["cases"]:
                if case["id"] != "CASE-004":
                    self.assertEqual(case["client_attributed_testimony"], [])
        self.assertEqual(self.b.lane("smb_separate_product")["cases"], [])

    def test_case_source_and_letter_mutations_rejected(self):
        for field, value in (("url", "https://audio.plus/"),
                             ("url", "https://www.audio-reclama.ru/audioplus/order/123"),
                             ("url", "https://www.audio-reclama.ru/project/vnukovo.html?x=1"),
                             ("limitation", ""), ("observation", "LIVE_VERIFIED")):
            refs = copy.deepcopy(self.refs)
            next(s for s in refs[6]["sources"] if s["id"] == "SRC-015")[field] = value
            with self.subTest(field=field, value=value):
                with self.assertRaisesRegex(ValueError, "unsafe case citation source"):
                    Bridge(self.data, self.catalog, *refs, self.historical)
        refs = copy.deepcopy(self.refs)
        next(c for c in refs[1]["projects"] if c["id"] == "CASE-004")["source_ids"] = ["MISSING"]
        with self.assertRaisesRegex(ValueError, "missing case citation source"):
            Bridge(self.data, self.catalog, *refs, self.historical)
        for letter_id, field, value in (
                ("LETTER-001", "quantitative_outcome_verified", True),
                ("LETTER-001", "issuer_authentication", "AUTHENTICATED"),
                ("LETTER-004", "case_context_ids", ["CASE-008"]),
                ("LETTER-001", "case_context_ids", [])):
            refs = copy.deepcopy(self.refs)
            next(l for l in refs[7]["records"] if l["id"] == letter_id)[field] = value
            with self.subTest(letter=letter_id, field=field):
                with self.assertRaisesRegex(ValueError, "client letter scope drift"):
                    Bridge(self.data, self.catalog, *refs, self.historical)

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
