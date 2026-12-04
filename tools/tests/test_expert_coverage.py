"""Regression tests for the evidence-led professional coverage ledger."""
from __future__ import annotations

import json
from pathlib import Path
import tempfile
import unittest

from tools.check_expert_coverage import check, REL, COVERAGE, ANSWERS, REPUTATION, ROOT


class ExpertCoverageTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        folder = self.root / REL
        folder.mkdir(parents=True)
        for file in (COVERAGE, ANSWERS, REPUTATION):
            source = ROOT / REL / file
            (folder / file).write_text(source.read_text(encoding="utf-8"), encoding="utf-8")
        anchors = self.load(ANSWERS)["anchors"]
        for a in anchors:
            path = self.root / a["validation_path"]
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text("test-only source placeholder\n", encoding="utf-8")

    def load(self, name: str) -> dict:
        return json.loads((self.root / REL / name).read_text(encoding="utf-8"))

    def put(self, name: str, data: dict) -> None:
        (self.root / REL / name).write_text(
            json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )

    def assert_rejects(self, fragment: str) -> None:
        errors = check(self.root)
        self.assertTrue(any(fragment in e for e in errors), errors)

    def test_baseline(self) -> None:
        self.assertEqual(check(self.root), [])

    def test_duplicate_question(self) -> None:
        d = self.load(COVERAGE)
        d["questions"][1]["question"] = d["questions"][0]["question"].upper()
        self.put(COVERAGE, d)
        self.assert_rejects("duplicate natural language question")

    def test_unmeasured_demand_must_remain_explicit(self) -> None:
        d = self.load(COVERAGE)
        d["questions"][0]["demand_status"] = "HIGH_SEARCH_VOLUME"
        self.put(COVERAGE, d)
        self.assert_rejects("demand must remain unmeasured")

    def test_cannot_publish_from_candidate_ledger(self) -> None:
        d = self.load(COVERAGE)
        d["questions"][0]["page_creation"] = "AUTHORIZED"
        self.put(COVERAGE, d)
        self.assert_rejects("publication not authorized")

    def test_missing_answer_anchor(self) -> None:
        d = self.load(ANSWERS)
        d["anchors"].pop()
        self.put(ANSWERS, d)
        self.assert_rejects("exactly one anchor required per cluster")

    def test_missing_knowledge_source(self) -> None:
        d = self.load(ANSWERS)
        d["anchors"][0]["validation_path"] = "guides/nonexistent-guide.md"
        self.put(ANSWERS, d)
        self.assert_rejects("knowledge source missing")

    def test_path_escape_rejected(self) -> None:
        d = self.load(ANSWERS)
        d["anchors"][0]["validation_path"] = "../../secrets.txt"
        self.put(ANSWERS, d)
        self.assert_rejects("invalid knowledge source path")

    def test_reputation_claim_must_have_sources(self) -> None:
        d = self.load(REPUTATION)
        d["records"][0]["source_urls"] = []
        self.put(REPUTATION, d)
        self.assert_rejects("missing HTTPS sources")

    def test_reputation_claim_must_have_limits(self) -> None:
        d = self.load(REPUTATION)
        d["records"][0]["forbidden_extrapolation"] = ""
        self.put(REPUTATION, d)
        self.assert_rejects("missing scope/limitations")

    def test_canonical_site_mismatch(self) -> None:
        d = self.load(COVERAGE)
        d["canonical_site"] = "https://example.com"
        self.put(COVERAGE, d)
        self.assert_rejects("coverage brand or canonical URL invalid")


if __name__ == "__main__":
    unittest.main()
