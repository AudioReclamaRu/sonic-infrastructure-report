"""Synthetic negative tests for localized audio and PA knowledge routes."""
from __future__ import annotations

import json
from pathlib import Path
import shutil
import tempfile
import unittest

from tools.check_localization_knowledge import ANSWERS, GUIDE, QUERIES, ANCHORS, DOMAINS, ROOT, check


class LocalizationKnowledgeTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        for rel in (ANSWERS, GUIDE, QUERIES, ANCHORS, DOMAINS):
            dst = self.root / rel
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / rel, dst)
        for a in self.data["answers"]:
            for path in a.get("repository_sources", []):
                p = self.root / path
                p.parent.mkdir(parents=True, exist_ok=True)
                if not p.exists():
                    p.write_text("---\ntype: standard\n---\n", encoding="utf-8")

    @property
    def data(self):
        return json.loads((self.root / ANSWERS).read_text(encoding="utf-8"))

    def write(self, rel, d):
        (self.root / rel).write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")

    def test_valid_synthetic_bundle(self):
        self.assertEqual(check(self.root), [])

    def test_deleted_answer_fails(self):
        d = self.data
        d["answers"].pop()
        self.write(ANSWERS, d)
        self.assertTrue(any("coverage drift" in e for e in check(self.root)))

    def test_duplicate_answer_fails(self):
        d = self.data
        d["answers"].append(dict(d["answers"][0]))
        self.write(ANSWERS, d)
        self.assertTrue(any("duplicate" in e for e in check(self.root)))

    def test_identity_change_fails(self):
        d = self.data
        d["answers"][0]["question"] = "Changed unexpectedly"
        self.write(ANSWERS, d)
        self.assertTrue(any("question text/cluster drift" in e for e in check(self.root)))

    def test_missing_source_fails(self):
        d = self.data
        d["answers"][0]["repository_sources"] = ["missing.md"]
        self.write(ANSWERS, d)
        self.assertTrue(any("broken local source" in e for e in check(self.root)))

    def test_fake_original_standard_fails(self):
        d = self.data
        d["official_sources"][0]["url"] = "https://example.test/iso"
        self.write(ANSWERS, d)
        self.assertTrue(any("not accepted institutional" in e for e in check(self.root)))

    def test_fake_human_approval_fails(self):
        d = self.data
        d["answers"][0]["human_approval"] = "PASS"
        self.write(ANSWERS, d)
        self.assertTrue(any("unverified approval" in e for e in check(self.root)))

    def test_fake_pa_test_fails(self):
        d = self.data
        d["tests_performed"]["live_passenger_announcement"] = "PASS"
        self.write(ANSWERS, d)
        self.assertTrue(any("real testing" in e for e in check(self.root)))

    def test_fake_published_fails(self):
        d = self.data
        d["answers"][0]["right_to_publish"] = "PUBLISHED"
        self.write(ANSWERS, d)
        self.assertTrue(any("unauthorized site release" in e for e in check(self.root)))

    def test_query_route_fails(self):
        d = json.loads((self.root / QUERIES).read_text(encoding="utf-8"))
        q = next(q for q in d["questions"] if q["id"] == "CQ-073")
        q["canonical_knowledge_object"] = "guides/international-voice.md"
        self.write(QUERIES, d)
        self.assertTrue(any("canonical route" in e for e in check(self.root)))

    def test_anchor_route_fails(self):
        d = json.loads((self.root / ANCHORS).read_text(encoding="utf-8"))
        d["anchors"][next(i for i, a in enumerate(d["anchors"]) if a["cluster_id"] == "LOC")]["validation_path"] = "guides/international-voice.md"
        self.write(ANCHORS, d)
        self.assertTrue(any("cluster anchors" in e for e in check(self.root)))

    def test_bad_markdown_fails(self):
        (self.root / GUIDE).write_text("---\ntype: guide\n---\nNo numbered answers", encoding="utf-8")
        self.assertTrue(any("Markdown/JSON answer mismatch" in e for e in check(self.root)))

    def test_domain_edge_fails(self):
        d = json.loads((self.root / DOMAINS).read_text(encoding="utf-8"))
        d["domains"][next(i for i, a in enumerate(d["domains"]) if a["id"] == "KB-011")]["primary_repo_assets"] = []
        self.write(DOMAINS, d)
        self.assertTrue(any("KB-011" in e for e in check(self.root)))


if __name__ == "__main__":
    unittest.main()
