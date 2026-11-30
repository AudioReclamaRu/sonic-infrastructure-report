"""Negative regressions for the source-bound 136 question coherence graph."""
from __future__ import annotations

import copy
import json
import unittest

from tools.check_question_competence_crosswalk import ROOT, REFERENCES, validate


class TestQuestionCompetenceCrosswalk(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.baselines = {
            k: json.loads((ROOT / path).read_text(encoding="utf-8"))
            for k, path in REFERENCES.items()
        }

    def setUp(self):
        self.items = copy.deepcopy(self.baselines)

    def errors(self):
        return validate(ROOT, self.items)

    def link(self, qid):
        return next(x for x in self.items["cross"]["links"] if x["query_id"] == qid)

    def test_baseline(self):
        self.assertEqual(self.errors(), [])

    def test_every_question_has_a_capability_and_source(self):
        self.assertEqual(len(self.items["cross"]["links"]), 136)
        self.assertEqual(len({x["query_id"] for x in self.items["cross"]["links"]}), 136)
        self.assertTrue(all(x["capability_ids"] and x["source_ids"] for x in self.items["cross"]["links"]))

    def test_136_from_seven_packs_not_112(self):
        self.assertEqual(self.items["questions"]["statistics"]["specific_draft_count"], 136)
        self.assertEqual(self.items["questions"]["statistics"]["ready_for_site_count"], 0)

    def test_missing_question_rejected(self):
        self.items["cross"]["links"].pop()
        self.assertTrue(any("136 exact question IDs" in e for e in self.errors()))

    def test_renamed_question_rejected(self):
        self.link("CQ-105")["answer_id"] = "DRAFT-NONEXISTENT"
        self.assertTrue(any("answer identity not coherent" in e for e in self.errors()))

    def test_missing_museum_capability_rejected(self):
        self.link("CQ-115")["capability_ids"] = ["CAP-999"]
        self.assertTrue(any("missing capability source identity" in e for e in self.errors()))

    def test_audio_guide_evidence_not_replaced_by_museum_video(self):
        l = self.link("CQ-115")
        l["contextual_case_ids"] = ["CASE-011"]
        self.assertTrue(any("context case not related to chosen competence" in e for e in self.errors()))

    def test_client_case_without_capability_overlap_rejected(self):
        self.link("CQ-075")["contextual_case_ids"] = ["CASE-036"]
        self.assertTrue(any("context case not related to chosen competence" in e for e in self.errors()))

    def test_translation_method_case_without_topic_rejected(self):
        self.link("CQ-080")["contextual_translation_case_ids"] = ["TL-C012"]
        self.assertTrue(any("translation case not related to chosen competence" in e for e in self.errors()))

    def test_missing_case_primary_source_rejected(self):
        l = self.link("CQ-115")
        l["source_ids"] = ["SRC-030"]
        self.assertTrue(any("linked case primary source omitted" in e for e in self.errors()))

    def test_wrong_buyer_route_rejected(self):
        self.link("CQ-115")["service_route_id"] = "not-a-studio-service"
        self.assertTrue(any("buyer route is not an allowed existing studio route" in e for e in self.errors()))

    def test_website_release_claim_rejected(self):
        self.link("CQ-115")["site_publication"] = "PUBLISHED"
        self.assertTrue(any("unreviewed relationship promoted" in e for e in self.errors()))

    def test_human_review_claim_rejected(self):
        self.link("CQ-105")["semantic_review"] = "EXPERT_SIGNOFF_PASS"
        self.assertTrue(any("unreviewed relationship promoted" in e for e in self.errors()))

    def test_invented_client_outcome_rejected(self):
        self.link("CQ-075")["actual_client_outcome"] = "100_PERCENT_SALES"
        self.assertTrue(any("unreviewed relationship promoted" in e for e in self.errors()))

    def test_seven_sector_source_pack_link_preserved(self):
        self.items["domains"]["domains"] = [
            d for d in self.items["domains"]["domains"] if d.get("id") != "KB-015"
        ]
        self.assertTrue(any("knowledge domains missing" in e for e in self.errors()))

    def test_translation_kb_link_preserved(self):
        d = next(d for d in self.items["domains"]["domains"] if d["id"] == "KB-012")
        d["primary_repo_assets"] = []
        self.assertTrue(any("translation original knowledge asset dropped" in e for e in self.errors()))

    def test_sector_fake_expert_review_rejected(self):
        self.items["sector_audit"]["totals"]["independently_expert_approved"] = 24
        self.assertTrue(any("overstated expert or field approval" in e for e in self.errors()))

    def test_non_specific_answers_do_not_pass(self):
        self.items["questions"]["routes"][0]["resolution"] = "CLUSTER_ANCHOR_ONLY"
        self.assertTrue(any("question answers falsely reviewed or published" in e for e in self.errors()))


if __name__ == "__main__":
    unittest.main()
