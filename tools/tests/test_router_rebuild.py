"""Rebuild semantics are deterministic, read-only unless --write is explicit."""
from __future__ import annotations

import copy
import json
import unittest

from tools.check_agent_answer_router import ROOT, ROUTER, QUERY, ANCHORS, PACKS, check
from tools.rebuild_agent_answer_router import construct


class TestRouterRebuild(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        rd=lambda p: json.loads((ROOT / p).read_text(encoding="utf-8"))
        cls.router=rd(ROUTER)
        cls.questions=rd(QUERY)
        cls.anchors=rd(ANCHORS)
        cls.packs={p:rd(p) for p,_,_,_,_ in PACKS}

    def setUp(self):
        self.data=copy.deepcopy(self.router)
        self.sources=copy.deepcopy(self.packs)

    def regenerate(self):
        return construct(self.data,self.questions,self.anchors,self.sources)

    def test_exact_idempotence(self):
        self.assertEqual(self.data,self.regenerate())

    def test_damaged_route_reconstructed_from_source(self):
        self.data["routes"][0]["answer_text"]="FAKE"
        built=self.regenerate()
        self.assertNotEqual(built["routes"][0]["answer_text"],"FAKE")
        self.assertEqual(check(built,self.questions,self.anchors,self.sources),[])

    def test_source_answer_changed_requires_reviewed_rebuild(self):
        source=PACKS[0][0]
        self.sources[source]["answers"][0]["answer"]="A NEW proposed text needing review"
        built=self.regenerate()
        self.assertNotEqual(built,self.data)
        self.assertEqual(check(built,self.questions,self.anchors,self.sources),[])

    def test_unapproved_source_fails_regen(self):
        source=PACKS[0][0]
        self.sources[source]["answers"][0]["site_publication"]="PUBLISHED"
        with self.assertRaises(ValueError):
            self.regenerate()

    def test_cluster_coverage_after_regeneration(self):
        result=self.regenerate()
        self.assertEqual(result["statistics"]["query_count"],136)
        self.assertEqual(result["statistics"]["specific_draft_count"],112)
        self.assertEqual(result["statistics"]["anchor_only_count"],24)

    def test_no_site_ready_after_regen(self):
        self.assertTrue(all(x["site_publication"]=="NOT_AUTHORIZED" for x in self.regenerate()["routes"]))


if __name__=="__main__":
    unittest.main()
