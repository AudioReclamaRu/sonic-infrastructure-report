"""Negative regression checks for sonic/musical/legal knowledge scope."""
from __future__ import annotations

import copy
import json
import unittest

from tools.check_sonic_music_rights import ROOT, PACK, GUIDE, QUESTIONS, check


class TestSonicMusicRights(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        rd=lambda p: json.loads((ROOT / p).read_text(encoding="utf-8"))
        cls.base=rd(PACK)
        cls.questions=rd(QUESTIONS)
        cls.guide=(ROOT / GUIDE).read_text(encoding="utf-8")

    def setUp(self):
        self.data=copy.deepcopy(self.base)
        self.doc=self.guide

    def issues(self):
        return check(self.data,self.doc,self.questions)

    def test_baseline(self):
        self.assertEqual(self.issues(),[])

    def test_24_answers(self):
        self.assertEqual(len(self.data["answers"]),24)

    def test_duplicate_question_denied(self):
        self.data["answers"][1]["query_id"]=self.data["answers"][0]["query_id"]
        self.assertTrue(any("duplicate answer" in e for e in self.issues()))

    def test_unmapped_query_denied(self):
        self.data["answers"][0]["query_id"]="CQ-999"
        self.assertTrue(any("unexpected" in e for e in self.issues()))

    def test_fake_talent_rights_denied(self):
        self.data["answers"][0]["public_rights_cleared"]="YES"
        self.assertTrue(any("improper rights" in e for e in self.issues()))

    def test_fake_legal_signoff_denied(self):
        self.data["qa"]["legal_signoffs"]=1
        self.assertTrue(any("unsupported experimental/legal outcome" in e for e in self.issues()))

    def test_fictitious_study_denied(self):
        self.data["answers"][0]["controlled_study"]="SUCCESS"
        self.assertTrue(any("scientific/legal approval fictitious" in e for e in self.issues()))

    def test_public_site_unauthorized_denied(self):
        self.data["answers"][0]["publication"]="PUBLISHED"
        self.assertTrue(any("improper rights" in e for e in self.issues()))

    def test_missing_source_denied(self):
        self.data["answers"][0]["source_refs"]=["FAKE"]
        self.assertTrue(any("source reference broken" in e for e in self.issues()))

    def test_fake_wipo_url_denied(self):
        src=next(s for s in self.data["sources"] if s["id"]=="P-WIPO-MUSIC")
        src["url"]="https://example.net/trademark"
        self.assertTrue(any("invalid institutional primary URL" in e for e in self.issues()))

    def test_legal_secondary_cannot_be_primary(self):
        src=next(s for s in self.data["sources"] if s["id"]=="P-RU-1317")
        src["kind"]="OFFICIAL_WIPO_GUIDANCE"
        self.assertTrue(any("invalid institutional primary URL" in e for e in self.issues()))

    def test_legal_scope_cannot_hide_third_party(self):
        src=next(s for s in self.data["sources"] if s["id"]=="P-RU-1317")
        src["scope"]="Validated official Russian government original"
        self.assertTrue(any("wrong legal republication provenance" in e for e in self.issues()))

    def test_missing_internal_copyright_path_denied(self):
        src=next(s for s in self.data["sources"] if s["id"]=="S-VOICE-RIGHTS")
        src["path"]="../secret.md"
        self.assertTrue(any("missing internal source" in e for e in self.issues()))

    def test_unsupported_legal_advice_denied(self):
        self.data["answers"][-1]["legal_advice"]="APPROVED"
        self.assertTrue(any("scientific/legal approval fictitious" in e for e in self.issues()))

    def test_wrong_service_route_denied(self):
        self.data["answers"][-1]["service_url"]="https://audio.plus/"
        self.assertTrue(any("question/cluster/service route mismatch" in e for e in self.issues()))

    def test_markdown_record_removed_denied(self):
        self.doc=self.doc.replace("### SMR-CQ-041.","### REMOVED.")
        self.assertTrue(any("markdown and JSON" in e for e in self.issues()))


if __name__=="__main__":
    unittest.main()
