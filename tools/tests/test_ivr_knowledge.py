"""Synthetic negative regression suite for the IVR expert answer chain."""
from __future__ import annotations

import json
from pathlib import Path
import shutil
import tempfile
import unittest

from tools.check_ivr_knowledge import ANSWERS, GUIDE, QUERIES, ANCHORS, DOMAINS, ROOT, check


class IVRKnowledgeTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.required = (ANSWERS, GUIDE, QUERIES, ANCHORS, DOMAINS)
        for rel in self.required:
            src, dst = ROOT / rel, self.root / rel
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(src, dst)
        for item in self.data["answers"]:
            for path in item.get("local_evidence_paths", []):
                dest = self.root / path
                dest.parent.mkdir(parents=True, exist_ok=True)
                if not dest.exists():
                    dest.write_text("---\ntype: standard\n---\n", encoding="utf-8")

    @property
    def data(self):
        return json.loads((self.root / ANSWERS).read_text(encoding="utf-8"))

    def write(self, rel, obj):
        (self.root / rel).write_text(json.dumps(obj, ensure_ascii=False), encoding="utf-8")

    def test_complete_real_fixture_passes(self):
        self.assertEqual(check(self.root), [])

    def test_missing_answer_rejected(self):
        d = self.data
        d["answers"].pop()
        self.write(ANSWERS, d)
        self.assertTrue(any("coverage drift" in e for e in check(self.root)))

    def test_duplicate_answer_rejected(self):
        d = self.data
        d["answers"].append(dict(d["answers"][0]))
        self.write(ANSWERS, d)
        self.assertTrue(any("duplicate" in e for e in check(self.root)))

    def test_mismatch_question_rejected(self):
        d = self.data
        d["answers"][0]["question"] = "Silently altered"
        self.write(ANSWERS, d)
        self.assertTrue(any("exact question" in e for e in check(self.root)))

    def test_missing_local_evidence_rejected(self):
        d = self.data
        d["answers"][0]["local_evidence_paths"] = ["missing.md"]
        self.write(ANSWERS, d)
        self.assertTrue(any("missing evidence path" in e for e in check(self.root)))

    def test_bad_technical_source_rejected(self):
        d = self.data
        d["primary_sources"][0]["url"] = "https://example.net/fake"
        self.write(ANSWERS, d)
        self.assertTrue(any("official RFC/ITU" in e for e in check(self.root)))

    def test_fake_pbx_success_rejected(self):
        d = self.data
        d["answers"][0]["real_pbx_verification"] = "PASS"
        self.write(ANSWERS, d)
        self.assertTrue(any("live PBX" in e for e in check(self.root)))

    def test_fake_listening_result_rejected(self):
        d = self.data
        d["tests_performed"]["listener_test"] = "PASS"
        self.write(ANSWERS, d)
        self.assertTrue(any("represented as completed" in e for e in check(self.root)))

    def test_website_publishing_flag_rejected(self):
        d = self.data
        d["answers"][0]["site_publication"] = "PUBLISHED"
        self.write(ANSWERS, d)
        self.assertTrue(any("unauthorized website" in e for e in check(self.root)))

    def test_route_changed_to_unrelated_page_rejected(self):
        d = json.loads((self.root / QUERIES).read_text(encoding="utf-8"))
        q = next(q for q in d["questions"] if q["id"] == "CQ-057")
        q["canonical_knowledge_object"] = "guides/README.md"
        self.write(QUERIES, d)
        self.assertTrue(any("not routed" in e for e in check(self.root)))

    def test_anchor_route_drift_rejected(self):
        d = json.loads((self.root / ANCHORS).read_text(encoding="utf-8"))
        a = next(a for a in d["anchors"] if a["cluster_id"] == "IVR")
        a["validation_path"] = "guides/README.md"
        self.write(ANCHORS, d)
        self.assertTrue(any("cluster anchors" in e for e in check(self.root)))

    def test_domain_link_loss_rejected(self):
        d = json.loads((self.root / DOMAINS).read_text(encoding="utf-8"))
        item = next(x for x in d["domains"] if x["id"] == "KB-009")
        item["primary_repo_assets"] = []
        self.write(DOMAINS, d)
        self.assertTrue(any("KB-009" in e for e in check(self.root)))

    def test_markdown_contract_drift_rejected(self):
        p = self.root / GUIDE
        p.write_text("---\ntype: guide\n---\n# No answers\n", encoding="utf-8")
        self.assertTrue(any("Markdown sections" in e for e in check(self.root)))

    def test_new_question_requires_new_answer(self):
        d = json.loads((self.root / QUERIES).read_text(encoding="utf-8"))
        d["questions"].append({
            "id": "CQ-900", "cluster_id": "IVR", "question": "New IVR question"
        })
        self.write(QUERIES, d)
        self.assertTrue(any("coverage drift" in e for e in check(self.root)))

    def test_unqualified_origin_label_rejected(self):
        d = self.data
        d["answers"][0]["origin_kind"] = "PROVEN_BY_EXPERIMENT"
        self.write(ANSWERS, d)
        self.assertTrue(any("unacceptable origin" in e for e in check(self.root)))


if __name__ == "__main__":
    unittest.main()
