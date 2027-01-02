"""Regression tests for tools/add_frontmatter.py --check and --apply."""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

TOOL = Path(__file__).resolve().parents[1] / "add_frontmatter.py"


def _git(cwd, *args):
    subprocess.check_call(
        ["git", "-c", "user.email=test@example.com", "-c", "user.name=test",
         "-c", "commit.gpgsign=false", *args],
        cwd=cwd,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )


class AddFrontmatterCliTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        (self.root / "tools").mkdir()
        shutil.copy(TOOL, self.root / "tools" / "add_frontmatter.py")

    def tearDown(self):
        self.temp.cleanup()

    def write(self, rel, data):
        path = self.root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        if isinstance(data, str):
            data = data.encode("utf-8")
        path.write_bytes(data)
        return path

    def init_repo(self):
        _git(self.root, "init")
        _git(self.root, "add", ".")
        _git(self.root, "commit", "-m", "init")

    def run_tool(self, *args, env=None):
        return subprocess.run(
            [sys.executable, "tools/add_frontmatter.py", *args],
            cwd=self.root,
            capture_output=True,
            text=True,
            env=env,
        )

    def test_check_fails_when_git_cannot_list_files(self):
        self.write("note.md", "# Note\n")
        result = self.run_tool("--check")
        self.assertNotEqual(result.returncode, 0)
        combined = result.stdout + result.stderr
        self.assertIn("ERROR:", combined)
        self.assertIn("git", combined.lower())
        self.assertNotIn("OK: every hand-authored .md has frontmatter", combined)

    def test_check_fails_when_git_binary_is_missing(self):
        self.write("note.md", "---\ntype: doc\n---\n# Note\n")
        self.init_repo()
        env = os.environ.copy()
        env["PATH"] = str(self.root / "no-git-here")
        result = self.run_tool("--check", env=env)
        self.assertNotEqual(result.returncode, 0)
        combined = result.stdout + result.stderr
        self.assertIn("ERROR:", combined)
        self.assertNotIn("OK: every hand-authored .md has frontmatter", combined)

    def test_check_fails_on_legitimately_empty_markdown_list(self):
        # Vacuous success would hide a broken inventory. This corpus always
        # has hand-authored markdown, so --check treats an empty scan as error.
        self.write("readme.txt", "no markdown here\n")
        self.init_repo()
        result = self.run_tool("--check")
        self.assertNotEqual(result.returncode, 0)
        combined = result.stdout + result.stderr
        self.assertIn("ERROR:", combined)
        self.assertIn("no hand-authored .md files", combined)
        self.assertNotIn("OK: every hand-authored .md has frontmatter", combined)

    def test_check_ok_when_tracked_markdown_has_frontmatter(self):
        self.write("note.md", "---\ntype: doc\n---\n# Note\n")
        self.init_repo()
        result = self.run_tool("--check")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("OK: every hand-authored .md has frontmatter", result.stdout)

    def test_apply_preserves_crlf_bytes_and_only_prepends_frontmatter(self):
        original = b"# Hello\r\n\r\nWindows line endings.\r\n"
        path = self.write("note.md", original)
        self.init_repo()
        result = self.run_tool("--apply")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        after = path.read_bytes()
        self.assertTrue(after.endswith(original), after)
        prefix = after[: -len(original)]
        self.assertTrue(prefix.startswith(b"---\r\n"), prefix)
        self.assertTrue(prefix.endswith(b"---\r\n"), prefix)
        self.assertEqual(after.count(b"\n"), after.count(b"\r\n"))

    def test_apply_preserves_lf_bytes(self):
        original = b"# Hello\n\nUnix line endings.\n"
        path = self.write("note.md", original)
        self.init_repo()
        result = self.run_tool("--apply")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        after = path.read_bytes()
        self.assertTrue(after.endswith(original), after)
        prefix = after[: -len(original)]
        self.assertTrue(prefix.startswith(b"---\n"), prefix)
        self.assertNotIn(b"\r\n", after)


if __name__ == "__main__":
    unittest.main()
