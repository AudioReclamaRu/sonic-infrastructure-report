import json
import unittest
from tools.archive_credit_scan import ROOT, BRIDGE, blob_sha, scan_one

class ArchiveProfessionalGraphTests(unittest.TestCase):
    def test_pinned_coverage_and_roles(self):
        bridge = json.loads(BRIDGE.read_text(encoding="utf-8"))
        ledger = json.loads((ROOT / "research/industry-authority/data/archive_professional_graph.v1.json").read_text(encoding="utf-8"))
        posts = {p["post_id"]: p for p in bridge["posts"] if p["type"] == "article"}
        self.assertEqual(len(posts), 153)
        self.assertEqual(ledger["source_commit"], bridge["source_commit_sha"])
        sources = {p["post_id"]: p for p in ledger["sources"]}
        self.assertEqual(len(sources), len(ledger["sources"]))
        self.assertEqual(len(sources), ledger["coverage"]["reviewed_in_this_batch"])
        self.assertEqual(len(sources), 22)
        self.assertFalse(ledger["coverage"]["full_archive_audit"])
        for k, v in sources.items():
            self.assertEqual(v["blob_sha"], posts[k]["archived_blob_sha"])
            self.assertEqual(v["url"], posts[k]["url"])
            self.assertFalse(v["live_verified"])
        people = {p["id"] for p in ledger["persons"]}
        self.assertEqual(len(people), 8)
        self.assertEqual(sum(c["confidence"] == "EXPLICIT" for c in ledger["credits"]), 12)
        self.assertEqual(sum(c["confidence"] == "CANDIDATE" for c in ledger["credits"]), 2)
        keys = set()
        for c in ledger["credits"]:
            key = (c["post_id"], c["person_id"], c["work"])
            self.assertNotIn(key, keys)
            keys.add(key)
            self.assertIn(c["post_id"], sources)
            self.assertIn(c["person_id"], people)
            self.assertGreaterEqual(c["line_start"], 1)
            self.assertLessEqual(c["line_start"], c["line_end"])
            self.assertEqual(c["role"], "VOICE" if c["confidence"] == "EXPLICIT" else "UNSPECIFIED_CREDIT")
            self.assertFalse(c["rights_verified"])
            self.assertFalse(c["current_availability_verified"])
        self.assertEqual(ledger["policy"]["production"], "HOLD")
        self.assertFalse(ledger["policy"]["site_modified"])

    def test_scan_skips_private_frontmatter_and_emits_only_locators(self):
        data = "---\nauthor: Private metadata\n---\nАвтор статьи: Имя\n© Цитата\n![автор: картинка](x)\n".encode()
        out = scan_one(data, blob_sha(data))
        self.assertEqual({x["line"] for x in out}, {4, 5})
        self.assertTrue(all(set(x) == {"line", "kind"} for x in out))

    def test_mismatch_blocks(self):
        with self.assertRaisesRegex(ValueError, "blob mismatch"):
            scan_one(b"changed", "0" * 40)

    def test_malformed_frontmatter_blocks(self):
        data = b"---\nauthor: broken"
        with self.assertRaisesRegex(ValueError, "unclosed"):
            scan_one(data, blob_sha(data))

if __name__ == "__main__":
    unittest.main()
