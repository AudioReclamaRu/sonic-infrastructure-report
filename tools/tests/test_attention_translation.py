"""Negative regression tests for evidence-led demand and translation/source provenance."""
from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from tools.check_attention_translation import ROOT, FILE_GSC, FILE_QUEUE, FILE_PROV, validate


class TestAttentionTranslation(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.files = {}
        for rel in (FILE_GSC, FILE_QUEUE, FILE_PROV):
            source = ROOT / rel
            self.files[str(rel)] = json.loads(source.read_text(encoding="utf-8"))
        self.persist()
        for rel in [
            "knowledge/TEXT_TRANSLATION_BEFORE_DURING_AFTER_VOICE.v1.json",
            "knowledge/TEXT_TRANSLATION_BUYER_FAQ_2026-11-30.md",
        ]:
            f = self.root / rel
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_bytes((ROOT / rel).read_bytes())
        q = self.files[str(FILE_QUEUE)]
        a = self.files[str(FILE_PROV)]
        assets = [a["study_reference"], a["expert"]["local_entity"]]
        for x in q["groups"]:
            assets.extend(x["answer_assets"])
        for x in a["dzen_mapped_articles"]:
            assets.append(x["research_link"])
        for path in set(assets):
            f = self.root / path
            f.parent.mkdir(parents=True, exist_ok=True)
            if not f.exists():
                f.write_text("test fixture", encoding="utf-8")

    def tearDown(self):
        self.temp.cleanup()

    def persist(self):
        for path, obj in self.files.items():
            f = self.root / path
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_text(json.dumps(obj, ensure_ascii=False), encoding="utf-8")

    def test_baseline_passes(self):
        self.assertEqual(validate(self.root), [])

    def test_false_claim_about_ai_visibility_rejected(self):
        self.files[str(FILE_QUEUE)]["decision_model"]["ai_visibility"] = "MEASURED"
        self.persist()
        self.assertTrue(any("AI visibility falsely" in e for e in validate(self.root)))

    def test_false_claim_about_conversions_rejected(self):
        self.files[str(FILE_QUEUE)]["decision_model"]["conversions"] = "MEASURED"
        self.persist()
        self.assertTrue(any("falsely claimed as conversions" in e for e in validate(self.root)))

    def test_dzen_authorship_fabrication_rejected(self):
        self.files[str(FILE_PROV)]["dzen_mapped_articles"][0]["named_author"] = "Калинин Кирилл Евгеньевич"
        self.persist()
        self.assertTrue(any("invented Dzen authorship" in e for e in validate(self.root)))

    def test_dzen_full_text_fabrication_rejected(self):
        self.files[str(FILE_PROV)]["dzen_mapped_articles"][0]["verification"] = "VERIFIED_FULL_TEXT"
        self.persist()
        self.assertTrue(any("false original-text import" in e for e in validate(self.root)))

    def test_missing_answer_asset_rejected(self):
        self.files[str(FILE_QUEUE)]["groups"][0]["answer_assets"].append("knowledge/MISSING.md")
        self.persist()
        self.assertTrue(any("missing/unsafe knowledge path" in e for e in validate(self.root)))

    def test_ctr_inflation_rejected(self):
        self.files[str(FILE_GSC)]["page_metrics"][0]["ctr"] = 0.8
        self.persist()
        self.assertTrue(any("CTR disagrees" in e for e in validate(self.root)))

    def test_page_route_orphan_rejected(self):
        self.files[str(FILE_QUEUE)]["groups"][0]["route_id"] = "MISSING"
        self.persist()
        self.assertTrue(any("routes and GSC page routes differ" in e for e in validate(self.root)))

    def test_noncanonical_site_rejected(self):
        self.files[str(FILE_GSC)]["page_metrics"][0]["observed_url"] = "https://not-our-site.example/a"
        self.persist()
        self.assertTrue(any("noncanonical service URL" in e for e in validate(self.root)))

    def test_university_proof_required(self):
        self.files[str(FILE_PROV)]["expert"]["academic_primary"] = "https://example.com/name"
        self.persist()
        self.assertTrue(any("university primary references" in e for e in validate(self.root)))


if __name__ == "__main__":
    unittest.main()
