"""Negative regression checks for 28 high-attention expert decision cards."""
from __future__ import annotations

import copy
import json
import unittest

from tools.check_high_attention_deep import ROOT, PACK, GUIDE, GSC, check


class TestHighAttentionDeep(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        rd=lambda p: json.loads((ROOT / p).read_text(encoding="utf-8"))
        cls.pack=rd(PACK)
        cls.gsc=rd(GSC)
        cls.guide=(ROOT / GUIDE).read_text(encoding="utf-8")

    def setUp(self):
        self.data=copy.deepcopy(self.pack)
        self.markdown=self.guide

    def issues(self):
        return check(self.data,self.markdown,self.gsc)

    def test_baseline_passes(self):
        self.assertEqual(self.issues(),[])

    def test_exact_card_count(self):
        self.assertEqual(len(self.data["records"]),28)

    def test_missing_card_rejected(self):
        self.data["records"].pop()
        self.assertTrue(any("28 decision cards" in e for e in self.issues()))

    def test_duplicate_question_rejected(self):
        self.data["records"][1]["question"]=self.data["records"][0]["question"]
        self.assertTrue(any("duplicate question" in e for e in self.issues()))

    def test_primary_unsupported_host_rejected(self):
        src=next(s for s in self.data["sources"] if s["id"]=="P-WEBVTT")
        src["url"]="https://example.com/fake-webvtt"
        self.assertTrue(any("primary source provenance invalid" in e for e in self.issues()))

    def test_missing_internal_source_rejected(self):
        src=next(s for s in self.data["sources"] if s["id"]=="M-AVT")
        src["repo_path"]="../private.md"
        self.assertTrue(any("local knowledge provenance invalid" in e for e in self.issues()))

    def test_false_standard_promotion_rejected(self):
        self.markdown=self.markdown.replace("Candidate Recommendation Draft","World Standard")
        self.assertTrue(any("technical status" in e for e in self.issues()))

    def test_premature_publication_rejected(self):
        self.data["records"][0]["public_site"]="LIVE_DEPLOYED"
        self.assertTrue(any("publication or claim authority inflated" in e for e in self.issues()))

    def test_false_experiment_rejected(self):
        self.data["records"][0]["experiment"]="SUCCESS"
        self.assertTrue(any("studies/review falsely declared" in e for e in self.issues()))

    def test_false_query_volume_rejected(self):
        self.data["records"][0]["query_volume"]="100000"
        self.assertTrue(any("measured demand/case misrepresented" in e for e in self.issues()))

    def test_removed_source_reference_rejected(self):
        self.data["records"][0]["source_refs"]=["NO_SOURCE"]
        self.assertTrue(any("missing evidence references" in e for e in self.issues()))

    def test_orphaned_cluster_rejected(self):
        self.data["records"][0]["cluster_id"]="FAKE"
        self.assertTrue(any("orphaned cluster" in e for e in self.issues()))

    def test_wrong_knowledge_route_rejected(self):
        self.data["records"][0]["agent_route"]="missing.md"
        self.assertTrue(any("route drift" in e for e in self.issues()))

    def test_missing_markdown_section_rejected(self):
        self.markdown=self.markdown.replace("### HTK-001.","### REMOVED.")
        self.assertTrue(any("markdown decision cards" in e for e in self.issues()))

    def test_disappearing_source_page_attention_rejected(self):
        self.markdown=self.markdown.replace("82 817","сорок тысяч")
        self.assertTrue(any("GSC page attention" in e for e in self.issues()))


if __name__=="__main__":
    unittest.main()
