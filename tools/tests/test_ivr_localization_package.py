from __future__ import annotations

import hashlib
import json
from pathlib import Path
import tempfile
import unittest

from tools.ivr_localization_package import PackageError, validate_manifest, verify_package


def manifest_for(root: Path) -> dict:
    payloads = {
        "audio/ru/a.wav": b"synthetic ru bytes",
        "audio/en/a.wav": b"synthetic en bytes",
        "audio/ru/b.wav": b"synthetic ru b",
        "audio/en/b.wav": b"synthetic en b",
    }
    assets = []
    for (prompt, locale), path in zip(
        [("P001", "ru-RU"), ("P001", "en-US"), ("P002", "ru-RU"), ("P002", "en-US")],
        payloads,
    ):
        target = root / path
        target.parent.mkdir(parents=True, exist_ok=True)
        data = payloads[path]
        target.write_bytes(data)
        assets.append({"prompt_id": prompt, "locale": locale, "text_revision": "TXT1",
                       "scenario_revision": "SCN1", "profile_id": "REC1", "path": path,
                       "size_bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()})
    return {"schema": "studio-kb/ivr-localization-audio-package/1", "classification": "SYNTHETIC",
            "package_id": "SYN1", "scenario_revision": "SCN1", "profile_id": "REC1",
            "required_locales": ["ru-RU", "en-US"],
            "prompts": [{"prompt_id": "P001", "text_revision": "TXT1"},
                        {"prompt_id": "P002", "text_revision": "TXT1"}], "assets": assets,
            "technical_profile": {"container": "NOT_APPLICABLE_SYNTHETIC_TEXT", "codec": "NOT_APPLICABLE", "sample_rate_hz": 8000,
                                   "channels": 1, "bit_depth": None, "profile_revision": "SYNTHETIC_ONLY"},
            "permissions": {"operator_approved_content": True, "recording_rights_checked": True,
                            "local_access_authorized": True, "site_publication": "NOT_AUTHORIZED"}}


class IvrLocalizationPackageTests(unittest.TestCase):
    def test_synthetic_complete_package_and_hashes_pass(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            m = manifest_for(root)
            (root / "manifest.json").write_text(json.dumps(m), encoding="utf-8")
            report = verify_package(root)
            self.assertEqual(report["expected_asset_count"], 4)
            self.assertEqual(report["byte_integrity"], "ALL_DECLARED_FILES_MATCH_SIZE_AND_SHA256")
            self.assertEqual(report["telephony_import_or_call_test"], "NOT_PERFORMED")

    def test_missing_prompt_locale_pair_fails_closed(self):
        with tempfile.TemporaryDirectory() as tmp:
            m = manifest_for(Path(tmp))
            m["assets"].pop()
            with self.assertRaisesRegex(PackageError, "INCOMPLETE_LOCALE_PROMPT_MATRIX"):
                validate_manifest(m)

    def test_duplicate_prompt_locale_pair_fails(self):
        with tempfile.TemporaryDirectory() as tmp:
            m = manifest_for(Path(tmp))
            m["assets"][-1] = dict(m["assets"][0])
            with self.assertRaisesRegex(PackageError, "ASSET_COVERAGE_OR_DUPLICATE"):
                validate_manifest(m)

    def test_stale_scenario_revision_fails(self):
        with tempfile.TemporaryDirectory() as tmp:
            m = manifest_for(Path(tmp))
            m["assets"][0]["scenario_revision"] = "SCN0"
            with self.assertRaisesRegex(PackageError, "STALE_SCENARIO_REVISION"):
                validate_manifest(m)

    def test_stale_profile_fails(self):
        with tempfile.TemporaryDirectory() as tmp:
            m = manifest_for(Path(tmp))
            m["assets"][0]["profile_id"] = "REC0"
            with self.assertRaisesRegex(PackageError, "STALE_RECEIVER_PROFILE"):
                validate_manifest(m)

    def test_unsafe_path_and_site_publication_fail(self):
        with tempfile.TemporaryDirectory() as tmp:
            m = manifest_for(Path(tmp))
            m["assets"][0]["path"] = "audio/../private.wav"
            with self.assertRaisesRegex(PackageError, "UNSAFE_AUDIO_PATH"):
                validate_manifest(m)
            m = manifest_for(Path(tmp))
            m["permissions"]["site_publication"] = "AUTHORIZED"
            with self.assertRaisesRegex(PackageError, "SITE_PUBLICATION_BOUNDARY"):
                validate_manifest(m)

    def test_changed_bytes_fail(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            m = manifest_for(root)
            (root / "manifest.json").write_text(json.dumps(m), encoding="utf-8")
            original = (root / "audio/ru/a.wav").read_bytes()
            (root / "audio/ru/a.wav").write_bytes(bytes([original[0] ^ 1]) + original[1:])
            with self.assertRaisesRegex(PackageError, "BYTE_HASH_MISMATCH"):
                verify_package(root)

    def test_rejects_symlink_audio_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            m = manifest_for(root)
            (root / "manifest.json").write_text(json.dumps(m), encoding="utf-8")
            original = root / "audio/ru/a.wav"
            copy = root / "audio/ru/copy.wav"
            copy.write_bytes(original.read_bytes())
            original.unlink()
            try:
                original.symlink_to(copy)
            except OSError:
                self.skipTest("symlinks are unavailable")
            with self.assertRaisesRegex(PackageError, "SYMLINK_REJECTED"):
                verify_package(root)


if __name__ == "__main__":
    unittest.main()
