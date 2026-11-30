"""Negative regression tests for the 136-question agent answer router."""
from __future__ import annotations

import copy
import json
import unittest

from tools.check_agent_answer_router import ROOT, ROUTER, QUERY, ANCHORS, PACKS, SECTOR_PACK, SECTOR_AUDIT, MUSEUM_EVIDENCE, check, check_sector_review


class TestAgentAnswerRouter(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        rd=lambda path: json.loads((ROOT / path).read_text(encoding="utf-8"))
        cls.router=rd(ROUTER)
        cls.questions=rd(QUERY)
        cls.anchors=rd(ANCHORS)
        cls.packs={p:rd(p) for p,_,_,_,_ in PACKS}
        cls.sector_pack_original=rd(SECTOR_PACK)
        cls.sector_audit_original=rd(SECTOR_AUDIT)
        cls.museum_evidence_original=rd(MUSEUM_EVIDENCE)

    def setUp(self):
        self.data=copy.deepcopy(self.router)
        self.sources=copy.deepcopy(self.packs)
        self.sector_pack=copy.deepcopy(self.sector_pack_original)
        self.sector_audit=copy.deepcopy(self.sector_audit_original)
        self.museum_evidence=copy.deepcopy(self.museum_evidence_original)

    def errors(self):
        return check(self.data,self.questions,self.anchors,self.sources)

    def sector_errors(self):
        return check_sector_review(ROOT,self.data,self.sector_pack,self.sector_audit,self.museum_evidence)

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


    def test_sector_documentary_baseline(self):
        self.assertEqual(self.sector_errors(),[])
        self.assertEqual(len(self.sector_audit["reviews"]),24)
        self.assertEqual(self.sector_audit["totals"]["independently_expert_approved"],0)
        self.assertEqual(self.sector_audit["totals"]["field_tested"],0)

    def test_sector_falsely_approved_human_review_fails(self):
        self.sector_audit["reviews"][0]["independent_human_review"]="APPROVED"
        self.assertTrue(any("false approval claim" in e for e in self.sector_errors()))

    def test_sector_museum_service_overclaim_fails(self):
        self.sector_audit["sector_public_scope"]["MUSEUM"]["status"]="CONFIRMED_PA_MUSEUM_SERVICE"
        self.assertTrue(any("service scope overclaimed" in e for e in self.sector_errors()))

    def test_published_audioguide_samples_are_preserved(self):
        self.assertEqual(self.sector_errors(),[])
        self.assertEqual(len(self.museum_evidence["sources"][0]["observed_examples"]),3)

    def test_museum_samples_missing_fails(self):
        self.museum_evidence["sources"][0]["observed_examples"].pop()
        self.assertTrue(any("public sample evidence incomplete" in e for e in self.sector_errors()))

    def test_museum_multilingual_attestation_dropped_fails(self):
        self.museum_evidence["sources"][2]["attestation"]="Only Russian"
        self.assertTrue(any("multilingual owner attestation missing" in e for e in self.sector_errors()))

    def test_museum_unproven_language_claim_fails(self):
        a=next(x for x in self.sector_pack["answers"] if x["query_id"]=="CQ-115")
        a["multilingual_locales"]="en-US,fr-FR"
        self.assertTrue(any("invented archive audioguide localizations" in e for e in self.sector_errors()))

    def test_nghm_specific_audioguide_false_credit_fails(self):
        self.sector_audit["sector_public_scope"]["MUSEUM"]["museum_guides_for_NGHM"]="PRODUCED_BY_STUDIO"
        self.assertTrue(any("NGHM audioguide credit invented" in e for e in self.sector_errors()))

    def test_museum_room_acoustics_false_claim_fails(self):
        self.sector_audit["sector_public_scope"]["MUSEUM"]["onsite_acoustic_tests"]="PASS"
        self.assertTrue(any("museum acoustic tests invented" in e for e in self.sector_errors()))

    def test_museum_owner_client_linkage_fails(self):
        self.museum_evidence["sources"][2]["public_case_linkage"]="NGHM"
        self.assertTrue(any("multilingual audioguide client linkage invented" in e for e in self.sector_errors()))

    def test_museum_evidence_ref_missing_fails(self):
        a=next(x for x in self.sector_pack["answers"] if x["query_id"]=="CQ-118")
        a["source_refs"].remove("knowledge/MUSEUM_AUDIOGUIDE_EVIDENCE_2026-11-30.md")
        self.assertTrue(any("audioguide evidence not linked" in e for e in self.sector_errors()))

    def test_sector_one_question_missing_fails(self):
        self.sector_audit["reviews"].pop()
        self.assertTrue(any("sector review count" in e for e in self.sector_errors()))

    def test_sector_false_experiment_result_fails(self):
        self.sector_pack["answers"][0]["field_trial"]="PASS"
        self.assertTrue(any("false review" in e for e in self.sector_errors()))

    def test_sector_source_ref_missing_fails(self):
        self.sector_pack["answers"][0]["source_refs"]=["no/missing/file.md"]
        self.assertTrue(any("source refs missing" in e for e in self.sector_errors()))

    def test_sector_false_museum_site_approval_fails(self):
        museum=next(x for x in self.sector_audit["reviews"] if x["query_id"]=="CQ-120")
        museum["commercial_scope_approval"]="APPROVED"
        self.assertTrue(any("false approval claim" in e for e in self.sector_errors()))

    def test_sector_caption_primary_scope_required(self):
        captions=next(x for x in self.sector_pack["answers"] if x["query_id"]=="CQ-106")
        captions["primary_source_urls"]=[]
        self.assertTrue(any("missing W3C caption scope" in e for e in self.sector_errors()))

    def test_sector_route_source_cannot_silently_change(self):
        museum=next(x for x in self.sector_audit["reviews"] if x["query_id"]=="CQ-114")
        museum["official_page_checked"]="https://example.org"
        self.assertTrue(any("official page origin changed" in e for e in self.sector_errors()))

    def test_cluster_count_and_ids(self):
        self.assertEqual(len(self.data["cluster_coverage"]),17)
        self.assertEqual(len({x["query_id"] for x in self.data["routes"]}),136)


if __name__=="__main__":
    unittest.main()
