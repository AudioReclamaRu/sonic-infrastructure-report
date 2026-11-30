"""Negative regression checks for honest studio recording and psychoacoustics."""
from __future__ import annotations

import copy
import json
import unittest

from tools.check_voice_masking import ROOT, PACK, GUIDE, QUESTIONS, check


class TestVoiceMaskingKnowledge(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        rd=lambda p: json.loads((ROOT / p).read_text(encoding="utf-8"))
        cls.good=rd(PACK)
        cls.questions=rd(QUESTIONS)
        cls.guide=(ROOT / GUIDE).read_text(encoding="utf-8")

    def setUp(self):
        self.data=copy.deepcopy(self.good)
        self.markdown=self.guide

    def issues(self):
        return check(self.data,self.markdown,self.questions)

    def test_baseline(self):
        self.assertEqual(self.issues(),[])

    def test_all_sixteen(self):
        self.assertEqual(len(self.data["answers"]),16)

    def test_duplicates_denied(self):
        self.data["answers"][1]["query_id"]=self.data["answers"][0]["query_id"]
        self.assertTrue(any("duplicate answer" in e for e in self.issues()))

    def test_missing_answer_denied(self):
        self.data["answers"].pop()
        self.assertTrue(any("16 answers" in e for e in self.issues()))

    def test_fake_scientific_validation_denied(self):
        self.data["answers"][0]["experiment"]="PASS"
        self.assertTrue(any("experimental status" in e for e in self.issues()))

    def test_unreviewed_published_denied(self):
        self.data["answers"][0]["publication"]="PUBLISHED"
        self.assertTrue(any("site publication/claim authority" in e for e in self.issues()))

    def test_historical_blog_as_primary_denied(self):
        self.data["answers"][8]["live_blog_as_scientific_evidence"]=True
        self.assertTrue(any("historical blog treated as science" in e for e in self.issues()))

    def test_fake_source_url_denied(self):
        x=next(s for s in self.data["sources"] if s["id"]=="P-ISO226")
        x["url"]="https://example.net/fake"
        self.assertTrue(any("unverified primary source" in e for e in self.issues()))

    def test_primary_whisper_paper_required(self):
        a=next(x for x in self.data["answers"] if x["query_id"]=="CQ-037")
        a["source_refs"]=["FAKE"]
        self.assertTrue(any("unresolved evidence" in e for e in self.issues()))

    def test_internal_source_missing_denied(self):
        x=next(s for s in self.data["sources"] if s["id"]=="M-PSY")
        x["path"]="../missing.md"
        self.assertTrue(any("missing internal proposed source" in e for e in self.issues()))

    def test_wrong_question_denied(self):
        self.data["answers"][0]["question"]="What about the weather?"
        self.assertTrue(any("original question or service route changed" in e for e in self.issues()))

    def test_missing_limitation_denied(self):
        self.data["answers"][0]["limits"]=""
        self.assertTrue(any("missing limits" in e for e in self.issues()))

    def test_missing_markdown_section_denied(self):
        self.markdown=self.markdown.replace("### VMK-CQ-025.","### REMOVED.")
        self.assertTrue(any("markdown and JSON" in e for e in self.issues()))

    def test_human_experiments_not_performed(self):
        self.data["qa"]["executed_human_experiments"]=1
        self.assertTrue(any("human tests were falsely claimed" in e for e in self.issues()))


if __name__=="__main__":
    unittest.main()
