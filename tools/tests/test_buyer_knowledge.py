"""Negative regression checks for buyer-intent audiobook, radio and script knowledge."""
from __future__ import annotations

import copy
import json
import unittest

from tools.check_buyer_knowledge import ROOT, PACK, QUERY, DOCUMENT, check


class TestBuyerKnowledge(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.good = json.loads((ROOT / PACK).read_text(encoding="utf-8"))
        cls.queries = json.loads((ROOT / QUERY).read_text(encoding="utf-8"))
        cls.md = (ROOT / DOCUMENT).read_text(encoding="utf-8")

    def setUp(self):
        self.data = copy.deepcopy(self.good)
        self.questions = copy.deepcopy(self.queries)
        self.markdown = self.md

    def errors(self):
        return check(self.data, self.questions, self.markdown)

    def test_baseline_valid(self):
        self.assertEqual(self.errors(), [])

    def test_all_24_expected_queries(self):
        self.assertEqual(len(self.data["answers"]), 24)

    def test_duplicate_query_denied(self):
        self.data["answers"][1]["query_id"] = self.data["answers"][0]["query_id"]
        self.assertTrue(any("duplicate query ID" in s for s in self.errors()))

    def test_missing_query_denied(self):
        self.data["answers"].pop()
        self.assertTrue(any("exact 24 legacy query IDs" in s for s in self.errors()))

    def test_wrong_cluster_denied(self):
        self.data["answers"][0]["cluster_id"] = "IVR"
        self.assertTrue(any("cluster link" in s for s in self.errors()))

    def test_unverified_new_query_not_allowed(self):
        self.data["answers"][0]["query_id"] = "CQ-999"
        self.assertTrue(any("bad or duplicate query ID" in s for s in self.errors()))

    def test_fake_current_price_denied(self):
        self.data["answers"][0]["current_price_claim"] = True
        self.assertTrue(any("unauthorized publication or price" in s for s in self.errors()))

    def test_fake_study_denied(self):
        self.data["answers"][0]["experiment"] = "PASS"
        self.assertTrue(any("scientific/review status inflated" in s for s in self.errors()))

    def test_unsanctioned_site_publication_denied(self):
        self.data["answers"][0]["site_publication"] = "PUBLISHED"
        self.assertTrue(any("unauthorized publication" in s for s in self.errors()))

    def test_primary_source_domain_drift_denied(self):
        self.data["sources"][-1]["url"] = "https://example.net/fake-ebu"
        self.assertTrue(any("primary standard provenance invalid" in s for s in self.errors()))

    def test_unresolvable_source_reference_denied(self):
        self.data["answers"][0]["source_refs"] = ["MISSING"]
        self.assertTrue(any("unresolved source references" in s for s in self.errors()))

    def test_missing_internal_source_denied(self):
        self.data["sources"][0]["local_paths"] = ["../private-source.md"]
        self.assertTrue(any("missing internal repo source" in s for s in self.errors()))

    def test_silent_legal_scope_change_denied(self):
        self.data["legal_claims"] = "STUDIO_APPROVED_LEGAL_OPINION"
        self.assertTrue(any("legal scope" in s for s in self.errors()))

    def test_wrong_canonical_service_route_denied(self):
        self.data["answers"][0]["public_service_url"] = "https://audio.plus/"
        self.assertTrue(any("canonical service URL drift" in s for s in self.errors()))

    def test_markdown_record_lost_denied(self):
        self.markdown = self.markdown.replace("### BRS-CQ-097 ·", "### REMOVED-CQ-097 ·")
        self.assertTrue(any("markdown and JSON" in s for s in self.errors()))

    def test_renamed_brand_denied(self):
        self.data["brand"] = "generic studio"
        self.assertTrue(any("canonical studio identity mismatch" in s for s in self.errors()))

    def test_fictitious_empirical_claim_denied(self):
        self.data["answers"][0]["claim_kind"] = "INDEPENDENT_RANDOMIZED_TRIAL"
        self.assertTrue(any("fabricated empirical claim" in s for s in self.errors()))


if __name__ == "__main__":
    unittest.main()
