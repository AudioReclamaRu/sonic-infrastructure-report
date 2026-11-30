"""Negative regression checks for casting/video answers and attention routing."""
from __future__ import annotations

import copy
import json
import unittest

from tools.check_casting_video import ROOT, ANSWERS, GUIDE, ROUTES, SNAPSHOT, QUERIES, check


class TestCastingVideo(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        rd=lambda p: json.loads((ROOT / p).read_text(encoding="utf-8"))
        cls.base=rd(ANSWERS)
        cls.routes=rd(ROUTES)
        cls.snapshot=rd(SNAPSHOT)
        cls.queries=rd(QUERIES)
        cls.guide=(ROOT / GUIDE).read_text(encoding="utf-8")

    def setUp(self):
        self.data=copy.deepcopy(self.base)
        self.bridge=copy.deepcopy(self.routes)
        self.guide_text=self.guide

    def errors(self):
        return check(self.data,self.guide_text,self.bridge,self.snapshot,self.queries)

    def test_baseline(self):
        self.assertEqual(self.errors(),[])

    def test_six_high_attention_routes(self):
        self.assertEqual(len(self.bridge["records"]),6)

    def test_duplicate_answer_rejected(self):
        self.data["answers"][1]["query_id"]=self.data["answers"][0]["query_id"]
        self.assertTrue(any("duplicate query ID" in s for s in self.errors()))

    def test_fictitious_actor_availability_rejected(self):
        self.data["answers"][0]["current_availability"]="CONFIRMED"
        self.assertTrue(any("fabricated evidence" in s for s in self.errors()))

    def test_false_rights_clearance_rejected(self):
        self.data["answers"][0]["performer_rights"]="UNIVERSAL"
        self.assertTrue(any("rights inflation" in s for s in self.errors()))

    def test_unapproved_publication_rejected(self):
        self.data["answers"][0]["site_publication"]="PUBLISHED"
        self.assertTrue(any("site publication/rights inflation" in s for s in self.errors()))

    def test_wrong_service_route_rejected(self):
        self.data["answers"][0]["public_service_url"]="https://audio.plus/"
        self.assertTrue(any("service/question route drift" in s for s in self.errors()))

    def test_unknown_primary_source_rejected(self):
        self.data["answers"][0]["source_refs"]=["NO_SOURCE"]
        self.assertTrue(any("unknown evidence reference" in s for s in self.errors()))

    def test_missing_local_evidence_rejected(self):
        self.data["sources"][0]["local_paths"]=["../missing.md"]
        self.assertTrue(any("invalid internal evidence" in s for s in self.errors()))

    def test_fake_w3c_source_rejected(self):
        target=next(x for x in self.data["sources"] if x["kind"]=="PRIMARY_PUBLIC_STANDARD")
        target["url"]="https://example.net/certified"
        self.assertTrue(any("invalid official source" in s for s in self.errors()))

    def test_GSC_metric_drift_rejected(self):
        self.bridge["records"][0]["observed_impressions"]+=1
        self.assertTrue(any("GSC metric/source mismatch" in s for s in self.errors()))

    def test_demand_not_confused_with_sales(self):
        self.bridge["records"][0]["commercial_outcome"]="SUCCESS"
        self.assertTrue(any("commercial measurement falsely promoted" in s for s in self.errors()))

    def test_site_changes_must_be_deferred(self):
        self.bridge["records"][0]["implementation"]="LIVE_SITE_EDITED"
        self.assertTrue(any("unsafe site change" in s for s in self.errors()))

    def test_route_duplicate_rejected(self):
        self.bridge["records"][1]["route_id"]=self.bridge["records"][0]["route_id"]
        self.assertTrue(any("duplicate or unsupported attention route" in s for s in self.errors()))

    def test_missing_markdown_section_rejected(self):
        self.guide_text=self.guide_text.replace("### CVA-CQ-017 ·","### MISSING ·")
        self.assertTrue(any("guide/answer registry drift" in s for s in self.errors()))


if __name__=="__main__":
    unittest.main()
