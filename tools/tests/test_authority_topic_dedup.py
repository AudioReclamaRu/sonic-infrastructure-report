"""Negative regression tests for industry-authority topic route provenance."""
import copy
import unittest

from tools.check_authority_topic_dedup import ROOT, read_sources, validate


class TestAuthorityTopicDedup(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.base = read_sources(ROOT)

    def setUp(self):
        self.data = copy.deepcopy(self.base)

    def errors(self):
        return validate(ROOT, self.data)

    def test_baseline(self):
        self.assertEqual(self.errors(), [])

    def test_duplicate_topic_rejected(self):
        self.data["mapping"]["items"][1]["id"] = "AUTH-C01"
        self.assertTrue(self.errors())

    def test_missing_topic_rejected(self):
        self.data["mapping"]["items"].pop()
        self.assertTrue(any("35 exact" in x for x in self.errors()))

    def test_nonexistent_source_rejected(self):
        self.data["mapping"]["items"][0]["existing_repo_paths"] = ["knowledge/NO_SUCH_FILE.md"]
        self.assertTrue(any("nonexistent" in x for x in self.errors()))

    def test_unknown_question_rejected(self):
        self.data["mapping"]["items"][0]["linked_query_ids"] = ["CQ-999"]
        self.assertTrue(any("unknown CQ" in x for x in self.errors()))

    def test_unmapped_faq_rejected(self):
        self.data["mapping"]["items"][0]["linked_faq_numbers"] = []
        self.assertTrue(any("all 25" in x for x in self.errors()))

    def test_same_faq_used_twice_rejected(self):
        n = self.data["mapping"]["items"][0]["linked_faq_numbers"][0]
        self.data["mapping"]["items"][1]["linked_faq_numbers"].append(n)
        self.assertTrue(any("all 25" in x for x in self.errors()))

    def test_service_url_not_rewritten(self):
        self.data["mapping"]["items"][0]["source_service_route"] = "https://example.invalid"
        self.assertTrue(any("original service route changed" in x for x in self.errors()))

    def test_claimed_website_publication_rejected(self):
        self.data["mapping"]["items"][0]["site_publication"] = "PUBLISHED"
        self.assertTrue(any("unverified state promoted" in x for x in self.errors()))

    def test_fake_expert_review_rejected(self):
        self.data["mapping"]["items"][0]["human_review"] = "PASS"
        self.assertTrue(any("unverified state promoted" in x for x in self.errors()))

    def test_fake_search_demand_rejected(self):
        self.data["mapping"]["items"][0]["search_volume"] = "HIGH"
        self.assertTrue(any("unverified state promoted" in x for x in self.errors()))

    def test_unsupported_service_route_rejected(self):
        item = next(x for x in self.data["mapping"]["items"] if x["id"] == "AUTH-C24")
        item["disposition"] = "UPDATE_EXISTING"
        self.assertTrue(any("unsupported service" in x for x in self.errors()))

    def test_summary_drift_rejected(self):
        self.data["mapping"]["summary"]["unique_cq_ids"] = 100
        self.assertTrue(any("summary Q&A" in x for x in self.errors()))

    def test_empty_verification_rejected(self):
        self.data["mapping"]["items"][3]["verification_method"] = ""
        self.assertTrue(any("missing method" in x for x in self.errors()))


if __name__ == "__main__":
    unittest.main()
