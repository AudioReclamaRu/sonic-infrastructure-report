import copy
import unittest

from tools.professional_contribution import ROOT, LEDGER, BRIDGE, read, validate, packet


class ProfessionalContributionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.base = read(ROOT, LEDGER)
        cls.bridge = read(ROOT, BRIDGE)
        cls.domains = read(ROOT, "knowledge/KBN_DOMAINS.v1.json")

    def setUp(self):
        self.data = copy.deepcopy(self.base)

    def verify(self):
        return validate(self.data, self.bridge, self.domains)

    def rejects(self, match):
        with self.assertRaisesRegex(ValueError, match):
            self.verify()

    def test_baseline(self):
        people, sources, credits = self.verify()
        self.assertEqual((len(people), len(sources), len(credits)), (17,16,27))

    def test_author_packet(self):
        p = packet(self.data, self.bridge, self.domains, "PCP-001")
        self.assertEqual(sum(c["role"] == "AUTHOR" for c in p["credits"]),5)
        self.assertFalse(p["indirect_author_candidate"]["direct_byline"])
        self.assertEqual(p["person"]["current_availability"],"NOT_ESTABLISHED")

    def test_new_author_packet_is_bounded(self):
        p = packet(self.data, self.bridge, self.domains, "PCP-015")
        self.assertEqual(p["person"]["name"], "Ольга Дадишкилиани")
        self.assertEqual(len(p["credits"]), 1)
        c = p["credits"][0]
        self.assertEqual(c["role"], "AUTHOR")
        self.assertEqual(c["source"]["post_id"], "aOZFOGFxXWhWoyTX")
        self.assertIn("Markdown line 111", c["locator"])
        self.assertIsNone(p["indirect_author_candidate"])
        self.assertEqual(p["person"]["current_studio_employment"], "NOT_ESTABLISHED")
        self.assertFalse(p["person"]["endorsement_of_new_materials"])
        self.assertFalse(c["ready_to_publish"])

    def test_new_author_locator_cannot_drift(self):
        next(c for c in self.data["credits"] if c["id"] == "PCC-024")["locator"] = "Unverified biography"
        self.rejects("new author locator mismatch")

    def test_ivr_author_and_performer_source_scope(self):
        a = packet(self.data, self.bridge, self.domains, "PCP-016")
        b = packet(self.data, self.bridge, self.domains, "PCP-017")
        self.assertEqual([x["role"] for x in a["credits"]], ["AUTHOR"])
        self.assertEqual([x["role"] for x in b["credits"]], ["VOICE_PERFORMER"])
        self.assertEqual(a["credits"][0]["source"]["post_id"], "XjlABqjSwTogZqS3")
        self.assertEqual(b["credits"][0]["source"]["post_id"], "XjlABqjSwTogZqS3")
        self.assertFalse(a["person"]["endorsement_of_new_materials"])
        self.assertFalse(b["credits"][0]["rights_verified"])

    def test_repeated_project_is_not_new_case(self):
        p = packet(self.data, self.bridge, self.domains, "PCP-010")
        refs = {c["id"]: c for c in p["credits"]}
        self.assertIn("не новый проект", refs["PCC-027"]["claim"])
        self.assertNotEqual(refs["PCC-013"]["source_id"], refs["PCC-027"]["source_id"])
        next(c for c in self.data["credits"] if c["id"] == "PCC-027")["claim"] = "Новый независимый проект."
        self.rejects("repeated project credit inflated")

    def test_engineer_packet(self):
        p = packet(self.data,self.bridge,self.domains,"PCP-002")
        self.assertEqual(len(p["credits"]),3)
        self.assertEqual({x["source"]["kind"] for x in p["credits"]},
                         {"PINNED_DZEN_ARTICLE","UNIVERSITY_EVENT"})

    def test_unsigned_article_not_direct(self):
        self.data["indirect_author_candidate"]["direct_byline"] = True
        self.rejects("indirect authorship promoted")

    def test_indirect_sources_not_independent(self):
        self.data["indirect_author_candidate"]["independent_corroboration"] = True
        self.rejects("indirect authorship promoted")

    def test_missing_crossreference(self):
        self.data["indirect_author_candidate"]["support_source_ids"].pop()
        self.rejects("indirect authorship promoted")

    def test_stale_archive_blob(self):
        self.data["sources"][0]["blob_sha"] = "0"*40
        self.rejects("archive article identity")

    def test_false_employment(self):
        self.data["persons"][0]["current_studio_employment"] = "EMPLOYEE"
        self.rejects("person scope")

    def test_private_person_fields(self):
        self.data["persons"][0]["private_contact"] = "not-allowed"
        self.rejects("person scope")

    def test_subtitle_credit_not_translation(self):
        next(c for c in self.data["credits"] if c["role"]=="SUBTITLE_CREDIT")["role"]="TRANSLATOR"
        self.rejects("credit identity")

    def test_false_publication(self):
        self.data["credits"][0]["ready_to_publish"] = True
        self.rejects("credit promoted")

    def test_false_live_verification(self):
        self.data["sources"][11]["live_verified"] = True
        self.rejects("live verification")

    def test_wrong_credit_person(self):
        self.data["credits"][0]["person_id"] = "PCP-002"
        self.rejects("credit identity")

    def test_release_flag(self):
        self.data["policy"]["production"] = "RELEASE"
        self.rejects("release or verification boundary")

    def test_unknown_person_fails(self):
        with self.assertRaisesRegex(ValueError,"unknown person"):
            packet(self.data,self.bridge,self.domains,"PCP-999")


if __name__ == "__main__":
    unittest.main()
