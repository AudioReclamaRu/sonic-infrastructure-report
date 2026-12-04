"""Synthetic negative tests for large-cycle knowledge preservation."""
from __future__ import annotations

import copy
import json
from pathlib import Path
import tempfile
import unittest

from tools.check_knowledge_intercycle import SOURCE_DOCS, check


class IntercycleTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.examples = {
            "domains": ("domains", {"id": "KB-001", "scope": "studio"}),
            "primary_claims": ("claims", {"id": "KBC-001", "source": "https://www.iso.org/standard/83117.html", "limit": "Pure tones", "applies_to": ["KB-001"]}),
            "dzen_archive": ("items", {"id": "DZ40-001", "article_url": "https://dzen.ru/a/a", "audit_sequence": 1, "full_original_text_in_this_record": False}),
            "editorial_lineage": ("items", {"id": "DZK-001", "publication_url": "https://dzen.ru/a/a", "linked_repo_assets": ["knowledge/README.md"]}),
            "expert_queries": ("questions", {"id": "CQ-001", "question": "Question", "cluster_id": "RAD", "canonical_knowledge_object": "knowledge/README.md", "page_creation": "NOT_AUTHORIZED", "demand_status": "NOT_MEASURED"}),
            "expert_clusters": ("clusters", {"id": "RAD"}),
            "expert_answers": ("anchors", {"id": "AUTH-ANS-RAD", "cluster_id": "RAD"}),
            "reputation": ("records", {"id": "REP-001"}),
            "industry_topics": ("items", {"id": "AUTH-C01"}),
            "psycho_claims": ("claims", {"id": "PSY-P01"}),
            "observed_faq": ("items", {"id": "F1"}),
            "historical_price_ids": ("entries", {"id": "P-AUDIOPLUS-ORDER"}),
        }
        self.sources: dict = {}
        self.baseline = {
            "schema": "studio-kb/intercycle-baseline/1",
            "release_policy": "KNOWLEDGE_ONLY_NO_SITE_OR_PAGES_DEPLOY",
            "collections": [],
        }
        for name, path in SOURCE_DOCS.items():
            key, example = self.examples[name]
            src = self.sources.setdefault(path, {})
            src[key] = [copy.deepcopy(example)]
            stable = ["id", "question"] if name == "expert_queries" else ["id"]
            self.baseline["collections"].append({
                "name": name, "path": path, "array_key": key,
                "origin_blob_sha": "0" * 40,
                "stable_fields": stable,
                "count_at_baseline": 1,
                "protected_records": [{k: example[k] for k in stable}],
            })
        self.sources[SOURCE_DOCS["dzen_archive"]].update({
            "archive_complete_text_export_status": "NOT_VERIFIED",
            "verified_original_texts_imported_into_this_file": 0,
        })
        self.sources[SOURCE_DOCS["editorial_lineage"]]["fulltext_corpus_imported"] = False
        for path, obj in self.sources.items():
            p = self.root / path
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(json.dumps(obj, ensure_ascii=False), encoding="utf-8")
        (self.root / "knowledge/README.md").write_text("---\ntype: index\n---\n", encoding="utf-8")
        self.save_baseline()

    def save_baseline(self):
        p = self.root / "knowledge/CYCLE_BASELINE.v1.json"
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(self.baseline, ensure_ascii=False), encoding="utf-8")

    def save_source(self, name):
        p = self.root / SOURCE_DOCS[name]
        p.write_text(json.dumps(self.sources[SOURCE_DOCS[name]], ensure_ascii=False), encoding="utf-8")

    def find_baseline(self, name):
        return next(x for x in self.baseline["collections"] if x["name"] == name)

    def test_baseline_passes(self):
        self.assertEqual(check(self.root), [])

    def test_missing_protected_record_rejected(self):
        self.sources[SOURCE_DOCS["primary_claims"]]["claims"] = []
        self.save_source("primary_claims")
        self.assertTrue(any("protected record missing" in x for x in check(self.root)))

    def test_duplicate_identity_rejected(self):
        data = self.sources[SOURCE_DOCS["expert_answers"]]["anchors"]
        data.append(copy.deepcopy(data[0]))
        self.save_source("expert_answers")
        self.assertTrue(any("duplicate id" in x for x in check(self.root)))

    def test_query_change_rejected(self):
        self.sources[SOURCE_DOCS["expert_queries"]]["questions"][0]["question"] = "Silently changed"
        self.save_source("expert_queries")
        self.assertTrue(any("frozen identity question changed" in x for x in check(self.root)))

    def test_dangling_knowledge_route_rejected(self):
        self.sources[SOURCE_DOCS["expert_queries"]]["questions"][0]["canonical_knowledge_object"] = "missing.md"
        self.save_source("expert_queries")
        self.assertTrue(any("dangling knowledge route" in x for x in check(self.root)))

    def test_unknown_domain_rejected(self):
        self.sources[SOURCE_DOCS["primary_claims"]]["claims"][0]["applies_to"] = ["KB-999"]
        self.save_source("primary_claims")
        self.assertTrue(any("lost domain edge" in x for x in check(self.root)))

    def test_dzen_lineage_broken_rejected(self):
        self.sources[SOURCE_DOCS["editorial_lineage"]]["items"][0]["publication_url"] = "https://dzen.ru/a/b"
        self.save_source("editorial_lineage")
        self.assertTrue(any("editorial link missing" in x for x in check(self.root)))

    def test_archive_cannot_claim_export_finished(self):
        self.sources[SOURCE_DOCS["dzen_archive"]]["archive_complete_text_export_status"] = "VERIFIED"
        self.save_source("dzen_archive")
        self.assertTrue(any("export status upgraded" in x for x in check(self.root)))

    def test_archive_cannot_claim_full_text(self):
        self.sources[SOURCE_DOCS["dzen_archive"]]["items"][0]["full_original_text_in_this_record"] = True
        self.save_source("dzen_archive")
        self.assertTrue(any("copied fulltext" in x for x in check(self.root)))

    def test_no_fake_query_demand(self):
        self.sources[SOURCE_DOCS["expert_queries"]]["questions"][0]["demand_status"] = "HIGH"
        self.save_source("expert_queries")
        self.assertTrue(any("unproven query demand" in x for x in check(self.root)))

    def test_no_unauthorized_page(self):
        self.sources[SOURCE_DOCS["expert_queries"]]["questions"][0]["page_creation"] = "DEPLOY_NOW"
        self.save_source("expert_queries")
        self.assertTrue(any("unauthorized site-page creation" in x for x in check(self.root)))

    def test_malformed_https_source(self):
        self.sources[SOURCE_DOCS["primary_claims"]]["claims"][0]["source"] = "http://example.test"
        self.save_source("primary_claims")
        self.assertTrue(any("no HTTPS primary source" in x for x in check(self.root)))

    def test_previous_baseline_cannot_lose_record(self):
        previous = copy.deepcopy(self.baseline)
        old = next(x for x in previous["collections"] if x["name"] == "expert_queries")
        old["protected_records"].append({"id": "CQ-OLD", "question": "Lost question"})
        self.assertTrue(any("disappeared from baseline" in x for x in check(self.root, previous)))

    def test_previous_baseline_cannot_reassign_identity(self):
        previous = copy.deepcopy(self.baseline)
        old = next(x for x in previous["collections"] if x["name"] == "expert_queries")
        old["protected_records"][0]["question"] = "Previously agreed question"
        self.assertTrue(any("intercycle identity drift" in x for x in check(self.root, previous)))

    def test_new_records_can_be_added(self):
        self.sources[SOURCE_DOCS["psycho_claims"]]["claims"].append({"id": "PSY-P02"})
        self.save_source("psycho_claims")
        self.assertEqual(check(self.root), [])


if __name__ == "__main__":
    unittest.main()
