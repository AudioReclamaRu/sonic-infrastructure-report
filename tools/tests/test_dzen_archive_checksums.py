"""Synthetic-only tests for the pinned public Dzen checksum verifier."""
from __future__ import annotations

import hashlib
import tempfile
import unittest
from pathlib import Path

from tools.verify_dzen_archive_checksums import verify_archive


class TestDzenArchiveChecksums(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        (self.root / "validation").mkdir()

    def tearDown(self):
        self.temp.cleanup()

    def write_manifest(self, rows):
        text = "".join(f"{digest}  {path}\n" for digest, path in rows)
        (self.root / "validation" / "SHA256SUMS").write_text(
            text, encoding="ascii"
        )

    @staticmethod
    def sha(data):
        return hashlib.sha256(data).hexdigest()

    def test_exact_hash_is_verified(self):
        path = self.root / "posts" / "one.md"
        path.parent.mkdir()
        path.write_bytes(b"article\n")
        self.write_manifest([(self.sha(b"article\n"), "posts/one.md")])

        result = verify_archive(self.root)

        self.assertTrue(result["ok"])
        self.assertEqual(result["exact"], 1)

    def test_git_line_ending_normalization_is_reported_separately(self):
        path = self.root / "links.csv"
        path.write_bytes(b"a,b\n1,2\n")
        self.write_manifest([(self.sha(b"a,b\r\n1,2\r\n"), "links.csv")])

        result = verify_archive(self.root)

        self.assertTrue(result["ok"])
        self.assertEqual(result["line_ending_normalized"], 1)
        self.assertEqual(result["exact"], 0)

    def test_content_mismatch_fails(self):
        (self.root / "publications.csv").write_bytes(b"actual\n")
        self.write_manifest(
            [(self.sha(b"different\n"), "publications.csv")]
        )

        result = verify_archive(self.root)

        self.assertFalse(result["ok"])
        self.assertEqual(result["mismatched"], ["publications.csv"])

    def test_missing_file_fails(self):
        self.write_manifest([(self.sha(b"expected"), "posts/missing.md")])

        result = verify_archive(self.root)

        self.assertFalse(result["ok"])
        self.assertEqual(result["missing"], ["posts/missing.md"])

    def test_unlisted_file_fails(self):
        (self.root / "README.md").write_bytes(b"not listed\n")
        self.write_manifest([])

        result = verify_archive(self.root)

        self.assertFalse(result["ok"])
        self.assertEqual(result["unlisted"], ["README.md"])

    def test_path_traversal_is_rejected(self):
        self.write_manifest([(self.sha(b"outside"), "../outside.txt")])

        result = verify_archive(self.root)

        self.assertFalse(result["ok"])
        self.assertTrue(any("unsafe path" in issue for issue in result["errors"]))

    def test_duplicate_path_is_rejected(self):
        data = b"same\n"
        path = self.root / "posts" / "one.md"
        path.parent.mkdir()
        path.write_bytes(data)
        digest = self.sha(data)
        self.write_manifest([(digest, "posts/one.md"), (digest, "posts/one.md")])

        result = verify_archive(self.root)

        self.assertFalse(result["ok"])
        self.assertTrue(any("duplicate path" in issue for issue in result["errors"]))


if __name__ == "__main__":
    unittest.main()
