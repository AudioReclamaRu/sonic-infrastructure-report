"""Negative tests for pinned editorial-to-expertise evidence trace."""
from __future__ import annotations

import copy
import json
import unittest

from tools.check_high_attention_editorial_lineage import ROOT, LINEAGE, GUIDE, BRIDGE, CARDS, check


class TestPinnedEditorialLineage(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        rd=lambda name: json.loads((ROOT / name).read_text(encoding="utf-8"))
        cls.good=rd(LINEAGE)
        cls.bridge=rd(BRIDGE)
        cls.cards=rd(CARDS)
        cls.doc=(ROOT / GUIDE).read_text(encoding="utf-8")

    def setUp(self):
        self.data=copy.deepcopy(self.good)

    def errors(self):
        return check(self.data,self.doc,self.bridge,self.cards)

    def test_baseline(self):
        self.assertEqual(self.errors(),[])

    def test_wrong_git_commit_fails(self):
        self.data["source"]["commit_sha"]="0"*40
        self.assertTrue(any("pinned archive origin drift" in e for e in self.errors()))

    def test_incomplete_corpus_fails(self):
        self.data["articles"].pop()
        self.assertTrue(any("three published archive links" in e for e in self.errors()))

    def test_fake_personal_author_fails(self):
        self.data["articles"][0]["author_status"]="KIRILL_KALININ_CONFIRMED"
        self.assertTrue(any("unverified personal authorship" in e for e in self.errors()))

    def test_fake_live_verification_fails(self):
        self.data["articles"][0]["live_version_compared"]=True
        self.assertTrue(any("promoted to science/live certainty" in e for e in self.errors()))

    def test_science_upgrade_fails(self):
        self.data["articles"][0]["used_as_scientific_evidence"]=True
        self.assertTrue(any("promoted to science/live certainty" in e for e in self.errors()))

    def test_archive_sha_drift_fails(self):
        self.data["articles"][0]["archive_blob_sha"]="f"*40
        self.assertTrue(any("changed archive archive_blob_sha" in e for e in self.errors()))

    def test_broken_card_ref_fails(self):
        self.data["articles"][0]["linked_decision_cards"]=["HTK-999"]
        self.assertTrue(any("broken expert card link" in e for e in self.errors()))

    def test_missing_historical_claim_quarantine_fails(self):
        self.data["articles"][0]["unsafe_historical_claims"]=[]
        self.assertTrue(any("historic claims not quarantined" in e for e in self.errors()))

    def test_unapproved_publication_fails(self):
        self.data["articles"][0]["site_publication"]="PUBLISHED"
        self.assertTrue(any("false normative/publication status" in e for e in self.errors()))

    def test_editorial_article_missing_from_document_fails(self):
        self.doc=self.doc.replace("KGL-AVT-001","REMOVED")
        self.assertTrue(any("documentation does not identify archival text" in e for e in self.errors()))


if __name__=="__main__":
    unittest.main()
