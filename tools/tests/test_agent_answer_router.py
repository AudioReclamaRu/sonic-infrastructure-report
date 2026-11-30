"""Negative regression tests for the 136-question agent answer router."""
from __future__ import annotations

import copy
import json
import unittest

from tools.check_agent_answer_router import ROOT, ROUTER, QUERY, ANCHORS, PACKS, check


class TestAgentAnswerRouter(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        rd=lambda path: json.loads((ROOT / path).read_text(encoding="utf-8"))
        cls.router=rd(ROUTER)
        cls.questions=rd(QUERY)
        cls.anchors=rd(ANCHORS)
        cls.packs={p:rd(p) for p,_,_,_,_ in PACKS}

    def setUp(self):
        self.data=copy.deepcopy(self.router)
        self.sources=copy.deepcopy(self.packs)

    def errors(self):
        return check(self.data,self.questions,self.anchors,self.sources)

    def test_baseline(self):
        self.assertEqual(self.errors(),[])

    def test_exact_coverage(self):
        self.assertEqual(self.data["statistics"]["specific_draft_count"],136)
        self.assertEqual(self.data["statistics"]["anchor_only_count"],0)

    def test_premature_site_publication_fails(self):
        self.data["status"]="PUBLIC_SITE_DEPLOYED"
        self.assertTrue(any("public release status" in e for e in self.errors()))

    def test_missing_cq_fails(self):
        self.data["routes"].pop()
        self.assertTrue(any("exact 136" in e for e in self.errors()))

    def test_duplicate_cq_fails(self):
        self.data["routes"][0]["query_id"]=self.data["routes"][1]["query_id"]
        self.assertTrue(any("route ID duplicates" in e for e in self.errors()))

    def test_answer_text_drift_fails(self):
        self.data["routes"][0]["answer_text"]="An invented claim"
        self.assertTrue(any("route content drift" in e for e in self.errors()))

    def test_limit_removed_fails(self):
        self.data["routes"][0]["limits"]=""
        self.assertTrue(any("route content drift" in e for e in self.errors()))

    def test_demand_inflation_fails(self):
        self.data["routes"][0]["query_volume"]="100000"
        self.assertTrue(any("route content drift" in e for e in self.errors()))

    def test_missing_education_answer_fails(self):
        path="knowledge/EDU_MUSEUM_RETAIL_ANSWERS.v1.json"
        self.sources[path]["answers"].pop()
        self.assertTrue(any("route content drift" in e for e in self.errors()))

    def test_price_or_legal_source_publishing_fails(self):
        path=next(p for p,_,_,_,_ in PACKS if "BUYER_" in p)
        self.sources[path]["answers"][0]["site_publication"]="PUBLISHED"
        self.assertTrue(any("source pack publication state" in e for e in self.errors()))

    def test_wrong_cluster_coverage_fails(self):
        self.data["cluster_coverage"][0]["specific"]+=1
        self.assertTrue(any("cluster coverage report drift" in e for e in self.errors()))

    def test_missing_supplement_fails(self):
        self.data["extra_independent_knowledge_packs"].pop()
        self.assertTrue(any("supplementary knowledge asset" in e for e in self.errors()))

    def test_new_drafts_must_not_appear_ready_for_site(self):
        self.data["routes"][-1]["site_publication"]="READY"
        self.assertTrue(any("route content drift" in e for e in self.errors()))

    def test_all_136_questions_have_specific_unreviewed_drafts(self):
        self.assertTrue(all(x["resolution"]=="SPECIFIC_EDITORIAL_DRAFT" for x in self.data["routes"]))
        self.assertTrue(all(x["human_review"]=="NOT_EXECUTED" for x in self.data["routes"]))

    def test_source_pack_reader_contract_fails(self):
        self.data["source_answer_packs"][1]["reader_key"]="query_id"
        self.assertTrue(any("source pack schema/reader descriptors drift" in e for e in self.errors()))

    def test_source_answer_mutation_detected(self):
        p=PACKS[0][0]
        self.sources[p]["answers"][0]["answer"]="changed without regenerating index"
        self.assertTrue(any("route content drift" in e for e in self.errors()))

    def test_cluster_count_and_ids(self):
        self.assertEqual(len(self.data["cluster_coverage"]),17)
        self.assertEqual(len({x["query_id"] for x in self.data["routes"]}),136)


if __name__=="__main__":
    unittest.main()
