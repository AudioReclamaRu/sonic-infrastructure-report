"""Regression tests for the studio knowledge-base contract (synthetic only)."""
from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from tools.knowledge_base_contract import validate


class TestStudioKnowledgeBaseContract(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        for f in [
            "knowledge/README.md",
            "knowledge/SOURCE_AND_EDITORIAL_PROVENANCE.md",
            "knowledge/INGESTION_AND_RELEASE_PLAYBOOK.md",
            "knowledge/CORE_PRIMARY_SOURCE_ANSWERS.md",
        ]:
            p = self.root / f
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text("---\ntype: doc\n---\n", encoding="utf-8")
        (self.root / "guides").mkdir()
        (self.root / "guides/fixture.md").write_text("---\ntype: guide\n---\n", encoding="utf-8")
        self.domains = {
            "schema": "studio-canonical-kb/index/1",
            "brand": "Аудио-Реклама•ru",
            "official_site": "https://www.audio-reclama.ru",
            "completion": "PARTIAL_CURATED_INDEX_NOT_FULL_KNOWLEDGE_BASE",
            "domains": [{
                "id": "KB-001", "scope": "studio",
                "topic": "Fixture", "coverage_type": "method",
                "open_gap": "No human data", "factual_validation": "REVIEW_REQUIRED",
                "coverage_status": "INDEXED_NOT_CERTIFIED_COMPLETE",
                "publication_status": "KNOWLEDGE_ONLY",
                "primary_repo_assets": ["guides/fixture.md"],
            }],
        }
        self.claims = {
            "schema": "studio-canonical-kb/primary-source-claims/1",
            "full_text_of_standards_copied": False,
            "claims": [{
                "id": "KBC-001", "question": "Question?", "answer": "Answer.",
                "source": "https://www.iso.org/standard/83117.html",
                "source_name": "ISO 226", "locator": "Abstract",
                "source_date": "2023", "limit": "Pure tones only",
                "verification": "Check conditions", "status": "PRIMARY_SUMMARY_CHECKED",
                "applies_to": ["KB-001"],
            }],
        }
        (self.root / "knowledge/CORE_PRIMARY_SOURCE_ANSWERS.md").write_text(
            "---\ntype: doc\n---\n## KBC-001. Question?\n", encoding="utf-8"
        )
        self.write_fixtures()

    def tearDown(self):
        self.temp.cleanup()

    def write_fixtures(self):
        for name, value in [
            ("knowledge/KBN_DOMAINS.v1.json", self.domains),
            ("knowledge/CORE_PRIMARY_SOURCE_CLAIMS.v1.json", self.claims),
        ]:
            (self.root / name).write_text(
                json.dumps(value, ensure_ascii=False), encoding="utf-8"
            )

    def test_valid_fixture_passes(self):
        self.assertEqual(validate(self.root), [])

    def test_duplicate_domain_rejected(self):
        self.domains["domains"].append(dict(self.domains["domains"][0]))
        self.write_fixtures()
        self.assertTrue(any("duplicate id" in e for e in validate(self.root)))

    def test_missing_local_evidence_rejected(self):
        self.domains["domains"][0]["primary_repo_assets"] = ["missing.md"]
        self.write_fixtures()
        self.assertTrue(any("repo reference" in e for e in validate(self.root)))

    def test_path_traversal_rejected(self):
        self.domains["domains"][0]["primary_repo_assets"] = ["../outside.md"]
        self.write_fixtures()
        self.assertTrue(any("repo reference" in e for e in validate(self.root)))

    def test_unknown_topic_rejected(self):
        self.claims["claims"][0]["applies_to"] = ["KB-999"]
        self.write_fixtures()
        self.assertTrue(any("unknown domain" in e for e in validate(self.root)))

    def test_unapproved_source_host_rejected(self):
        self.claims["claims"][0]["source"] = "https://example.net/fake-iso"
        self.write_fixtures()
        self.assertTrue(any("approved primary institution" in e for e in validate(self.root)))

    def test_unreviewed_claim_cannot_be_marked_verified(self):
        self.claims["claims"][0]["status"] = "CLAIM_PROVEN_WITHOUT_EVIDENCE"
        self.write_fixtures()
        self.assertTrue(any("invalid evidence state" in e for e in validate(self.root)))

    def test_markdown_and_registry_must_match(self):
        p = self.root / "knowledge/CORE_PRIMARY_SOURCE_ANSWERS.md"
        p.write_text("---\ntype: doc\n---\n## KBC-002. Wrong\n", encoding="utf-8")
        self.assertTrue(any("do not match" in e for e in validate(self.root)))

    def test_missing_frontmatter_rejected(self):
        (self.root / "knowledge/README.md").write_text("# No header", encoding="utf-8")
        self.assertTrue(any("frontmatter" in e for e in validate(self.root)))


if __name__ == "__main__":
    unittest.main()
