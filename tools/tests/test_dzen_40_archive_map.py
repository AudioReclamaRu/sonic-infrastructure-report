"""Synthetic-only tests for the editorial archive provenance index."""
from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from tools.check_dzen_40_archive_map import AUDIT_PATH, MAP_PATH, git_blob_sha, validate


class TestArchiveMap(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        (self.root / "knowledge").mkdir()
        (self.root / "problem-solutions").mkdir()
        lines = []
        items = []
        for n in range(1, 41):
            title = f"Article {n}"
            url = f"https://dzen.ru/a/sample{n:02}"
            lines.append(f"| {n} | [{title}]({url}) | source | note |")
            items.append({
                "id": f"DZ40-{n:03}", "audit_sequence": n, "article_title": title,
                "article_url": url, "link_status": "DATED_AUDIT_MAP_ONLY",
                "full_original_text_in_this_record": False,
                "claim_proof_status": "MUST_CHECK_ORIGINAL_EVIDENCE",
                "copyright_status": "NO_REUSE_CLEARANCE_IMPLIED",
            })
        original = ("\n".join(lines) + "\n").encode("utf-8")
        (self.root / AUDIT_PATH).write_bytes(original)
        self.index = {
            "schema": "studio-canonical-kb/dzen-editorial-archive-map/1",
            "source_audit_path": AUDIT_PATH,
            "source_audit_blob_sha": git_blob_sha(original),
            "audited_article_count": 40,
            "archive_complete_text_export_status": "NOT_VERIFIED",
            "verified_original_texts_imported_into_this_file": 0,
            "items": items,
        }
        self.write()

    def tearDown(self):
        self.temp.cleanup()

    def write(self):
        (self.root / MAP_PATH).write_text(
            json.dumps(self.index, ensure_ascii=False), encoding="utf-8"
        )

    def test_valid(self):
        self.assertEqual(validate(self.root), [])

    def test_missing_article_detected(self):
        self.index["items"].pop()
        self.write()
        self.assertTrue(any("contain 40" in issue for issue in validate(self.root)))

    def test_title_mutation_detected(self):
        self.index["items"][0]["article_title"] = "Invented"
        self.write()
        self.assertTrue(any("diverges" in issue for issue in validate(self.root)))

    def test_claimed_full_corpus_detected(self):
        self.index["archive_complete_text_export_status"] = "COMPLETED"
        self.write()
        self.assertTrue(any("must not be marked imported" in issue for issue in validate(self.root)))

    def test_changed_source_audit_detected(self):
        (self.root / AUDIT_PATH).write_text("wrong", encoding="utf-8")
        self.assertTrue(any("source audit changed" in issue for issue in validate(self.root)))

    def test_invalid_claim_proof_detected(self):
        self.index["items"][10]["claim_proof_status"] = "VALIDATED_SCIENCE"
        self.write()
        self.assertTrue(any("scientific proof" in issue for issue in validate(self.root)))


if __name__ == "__main__":
    unittest.main()
