"""Synthetic-only E3 engineering bench: no real speech or human results."""
from __future__ import annotations

import copy
import hashlib
import json
import struct
import tempfile
import unittest
import wave
from pathlib import Path

from tools.psy_masking_ab_lab import (
    N_SAMPLES, OUTPUT_FILES, PEAK_LIMIT, SAMPLE_RATE, _read_wav,
    generate, validate,
)


class TestPsyMaskingABLab(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.manifest = generate(self.root, seed=715)

    def save(self):
        (self.root / "manifest.json").write_text(json.dumps(self.manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    def test_baseline(self):
        self.assertEqual(validate(self.root), [])

    def test_exact_five_audio_files(self):
        self.assertEqual({f.name for f in self.root.glob("*.wav")}, set(OUTPUT_FILES))

    def test_pcm_is_valid_low_level_and_nonzero(self):
        for name in OUTPUT_FILES:
            pcm = _read_wav(self.root / name)
            self.assertEqual(len(pcm), N_SAMPLES)
            self.assertTrue(any(x != 0 for x in pcm))
            self.assertLess(max(abs(v) for v in pcm) / 32768, PEAK_LIMIT)

    def test_reproducibility_same_seed_byte_exact(self):
        with tempfile.TemporaryDirectory() as d:
            other = generate(Path(d), seed=715)
            self.assertEqual(self.manifest, other)
            for filename in OUTPUT_FILES:
                self.assertEqual((self.root / filename).read_bytes(), (Path(d) / filename).read_bytes())

    def test_different_seed_changes_masker(self):
        with tempfile.TemporaryDirectory() as d:
            other = generate(Path(d), seed=716)
            self.assertNotEqual(self.manifest["files"]["masker_reference.wav"], other["files"]["masker_reference.wav"])

    def test_blind_order_does_not_change_pair_semantics(self):
        self.assertEqual({x["condition"] for x in self.manifest["stimuli"]}, {"A", "B"})
        self.assertEqual({x["filename"] for x in self.manifest["stimuli"]}, set(self.manifest["blinded_sequence"]))

    def test_only_masker_stem_changes(self):
        by = {x["condition"]: x for x in self.manifest["stimuli"]}
        self.assertEqual(by["A"]["target_stem_sha256"], by["B"]["target_stem_sha256"])
        self.assertNotEqual(by["A"]["masker_stem_sha256"], by["B"]["masker_stem_sha256"])
        for condition, background in [("A", "masker_reference.wav"), ("B", "masker_ducked.wav")]:
            mixed = _read_wav(self.root / by[condition]["filename"])
            proxy = _read_wav(self.root / "target_proxy.wav")
            masker = _read_wav(self.root / background)
            self.assertLessEqual(max(abs(m - t - b) for m, t, b in zip(mixed, proxy, masker)), 2)

    def test_loudness_is_not_fabricated(self):
        for row in self.manifest["stimuli"]:
            self.assertIsNone(row["lufs"])
            self.assertIsNone(row["true_peak_dbfs"])
            self.assertEqual(row["loudness_measurement_status"], "NOT_EXECUTED_BS1770")

    def test_no_human_or_real_speech_claim(self):
        self.assertEqual(self.manifest["human_trial_status"], "NOT_EXECUTED")
        self.assertEqual(self.manifest["offer_recall"], "NOT_MEASURABLE_NONVERBAL")
        self.assertEqual(self.manifest["kind"], "SYNTHETIC_ENGINEERING_FIXTURE_NOT_SPEECH")

    def test_invalid_fabricated_recognition_fails(self):
        self.manifest["offer_recall"] = "94_PERCENT_CORRECT"
        self.save()
        self.assertTrue(any("offer_recall" in x for x in validate(self.root)))

    def test_invalid_human_signoff_fails(self):
        self.manifest["human_trial_status"] = "PASS"
        self.save()
        self.assertTrue(any("human_trial_status" in x for x in validate(self.root)))

    def test_invalid_true_peak_measurement_fails(self):
        self.manifest["stimuli"][0]["true_peak_dbfs"] = -15.0
        self.save()
        self.assertTrue(any("fabricated LUFS" in x for x in validate(self.root)))

    def test_unlicensed_audio_source_fails(self):
        self.manifest["stimuli"][0]["source"] = "CLIENT_VOICE_UNAPPROVED"
        self.save()
        self.assertTrue(any("unlicensed source" in x for x in validate(self.root)))

    def test_undocumented_eq_fails(self):
        self.manifest["stimuli"][1]["eq_bands"] = [{"hz": 2400, "gain_db": 6}]
        self.save()
        self.assertTrue(any("undocumented" in x for x in validate(self.root)))

    def test_undocumented_voice_change_fails_with_rehashed_file(self):
        row = self.manifest["stimuli"][0]
        filename = row["filename"]
        path = self.root / filename
        pcm = _read_wav(path)
        # A permitted-level change to the TARGET alone must still be detected.
        pcm[5000] += 18
        with wave.open(str(path), "wb") as w:
            w.setnchannels(1)
            w.setsampwidth(2)
            w.setframerate(SAMPLE_RATE)
            w.writeframes(struct.pack("<" + "h" * len(pcm), *pcm))
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        row["sha256"] = digest
        self.manifest["files"][filename] = digest
        # The statistics must be recomputed so failure is due to the signal invariant.
        from tools.psy_masking_ab_lab import _levels
        row.update(_levels(pcm))
        self.save()
        self.assertTrue(any("non-masker signal changed" in x for x in validate(self.root)))

    def test_missing_file_fails(self):
        (self.root / "clip_01.wav").unlink()
        self.assertTrue(any("missing or SHA mismatch" in x for x in validate(self.root)))

    def test_tampered_file_hash_fails(self):
        self.manifest["files"]["clip_02.wav"] = "0" * 64
        self.save()
        self.assertTrue(any("missing or SHA mismatch" in x for x in validate(self.root)))

    def test_overclaimed_publication_fails(self):
        self.manifest["website_publication"] = "PUBLISHED"
        self.save()
        self.assertTrue(any("website_publication" in x for x in validate(self.root)))

    def test_autoplay_disallowed(self):
        self.manifest["playback_policy"] = "AUTO_PLAY"
        self.save()
        self.assertTrue(any("playback_policy" in x for x in validate(self.root)))

    def test_studio_review_not_claimed(self):
        self.manifest["independent_review"] = "PASS"
        self.save()
        self.assertTrue(any("independent_review" in x for x in validate(self.root)))


if __name__ == "__main__":
    unittest.main()
