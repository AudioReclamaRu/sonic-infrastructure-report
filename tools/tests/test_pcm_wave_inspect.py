"""Actual synthetic PCM bytes, never client media or listening results."""
import hashlib
import json
import struct
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from tools.pcm_wave_inspect import InputError, inspect_path, inspect_wave


def chunk(tag, payload, pad=True):
    return tag + struct.pack("<I", len(payload)) + payload + (b"\x00" if pad and len(payload) % 2 else b"")


def riff(*chunks):
    body = b"WAVE" + b"".join(chunks)
    return b"RIFF" + struct.pack("<I", len(body)) + body


def fmt(channels=1, rate=48000, bits=16, tag=1, align=None, byte_rate=None, extra=b""):
    align = channels * (bits // 8) if align is None else align
    byte_rate = rate * align if byte_rate is None else byte_rate
    return chunk(b"fmt ", struct.pack("<HHIIHH", tag, channels, rate, byte_rate, align, bits) + extra)


def pcm(values, bits=16):
    return b"".join(x.to_bytes(bits // 8, "little", signed=True) for x in values)


def wav(values, channels=1, bits=16, rate=48000):
    return riff(fmt(channels, rate, bits), chunk(b"data", pcm(values, bits)))


class PCMInspectTests(unittest.TestCase):
    def test_exact_half_scale(self):
        r = inspect_wave(wav([16384, -16384]))
        c = r["per_channel"][0]
        self.assertEqual(r["frames"], 2)
        self.assertAlmostEqual(r["duration_seconds"], 2 / 48000)
        self.assertAlmostEqual(c["sample_peak_dbfs"], -6.0206, places=5)
        self.assertAlmostEqual(c["rms_dbfs_unweighted_including_dc_and_silence"], -6.0206, places=5)
        self.assertEqual(c["mean_normalized_signed"], 0)

    def test_silence_json_null_not_finite_floor(self):
        r = inspect_wave(wav([0, 0]))
        c = r["per_channel"][0]
        self.assertTrue(c["all_zero"])
        self.assertIsNone(c["sample_peak_dbfs"])
        self.assertIsNone(c["rms_dbfs_unweighted_including_dc_and_silence"])
        json.dumps(r, allow_nan=False)

    def test_signed_rails_are_independent(self):
        c = inspect_wave(wav([-32768, 32767, 32767, 0]))["per_channel"][0]
        self.assertEqual(c["negative_rail_samples"], 1)
        self.assertEqual(c["positive_rail_samples"], 2)
        self.assertEqual(c["sample_peak_dbfs"], 0)
        self.assertEqual(c["minimum_code"], -32768)
        self.assertEqual(c["maximum_code"], 32767)

    def test_positive_rail_slightly_below_zero_dbfs(self):
        c = inspect_wave(wav([32767]))["per_channel"][0]
        self.assertLess(c["sample_peak_dbfs"], 0)
        self.assertEqual(c["positive_rail_samples"], 1)

    def test_dc_kept_in_rms(self):
        c = inspect_wave(wav([8192, 8192]))["per_channel"][0]
        self.assertEqual(c["mean_normalized_signed"], 0.25)
        self.assertAlmostEqual(c["rms_dbfs_unweighted_including_dc_and_silence"], -12.0412, places=5)

    def test_same_samples_different_silence_changes_rms_not_peak(self):
        a = inspect_wave(wav([16384, -16384]))["per_channel"][0]
        b = inspect_wave(wav([16384, -16384, 0, 0]))["per_channel"][0]
        self.assertEqual(a["sample_peak_dbfs"], b["sample_peak_dbfs"])
        self.assertAlmostEqual(a["rms_dbfs_unweighted_including_dc_and_silence"] -
                               b["rms_dbfs_unweighted_including_dc_and_silence"], 3.0103, places=5)

    def test_stereo_channels_independent(self):
        r = inspect_wave(wav([16384, 0, -16384, 0], channels=2))
        self.assertFalse(r["per_channel"][0]["all_zero"])
        self.assertTrue(r["per_channel"][1]["all_zero"])
        self.assertEqual(r["frames"], 2)
        self.assertAlmostEqual(r["equal_weight_mono"]["rms_dbfs_unweighted"], -12.0412, places=5)

    def test_stereo_cancel_in_fixed_matrix(self):
        r = inspect_wave(wav([16384, -16384, -16384, 16384], channels=2))
        self.assertFalse(any(c["all_zero"] for c in r["per_channel"]))
        self.assertTrue(r["equal_weight_mono"]["all_zero"])
        self.assertIsNone(r["equal_weight_mono"]["rms_dbfs_unweighted"])

    def test_stereo_identical_preserves_rms(self):
        r = inspect_wave(wav([16384, 16384, -16384, -16384], channels=2))
        self.assertEqual(r["equal_weight_mono"]["rms_dbfs_unweighted"],
                         r["per_channel"][0]["rms_dbfs_unweighted_including_dc_and_silence"])

    def test_24_bit_signed_decode_and_odd_padding(self):
        r = inspect_wave(wav([-8388608, 8388607, -1], bits=24))
        self.assertEqual(r["data_bytes"], 9)
        self.assertEqual(r["frames"], 3)
        c = r["per_channel"][0]
        self.assertEqual(c["minimum_code"], -8388608)
        self.assertEqual(c["maximum_code"], 8388607)
        self.assertEqual(c["negative_rail_samples"], 1)
        self.assertEqual(c["positive_rail_samples"], 1)

    def test_24_bit_stereo_decode(self):
        r = inspect_wave(wav([4194304, -4194304], channels=2, bits=24))
        self.assertEqual(r["per_channel"][0]["mean_normalized_signed"], 0.5)
        self.assertEqual(r["per_channel"][1]["mean_normalized_signed"], -0.5)
        self.assertTrue(r["equal_weight_mono"]["all_zero"])

    def test_unknown_padded_chunk_skipped(self):
        r = inspect_wave(riff(chunk(b"JUNK", b"abc"), fmt(), chunk(b"data", pcm([1]))))
        self.assertEqual(r["skipped_chunks"], 1)
        self.assertEqual(r["frames"], 1)

    def test_pcm_18_byte_format_no_extension(self):
        self.assertEqual(inspect_wave(riff(fmt(extra=b"\0\0"), chunk(b"data", pcm([1]))))["frames"], 1)

    def test_file_hash_and_local_path(self):
        raw = wav([1, 2])
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "private.wav"
            p.write_bytes(raw)
            r = inspect_path(p)
            self.assertEqual(r["sha256"], hashlib.sha256(raw).hexdigest())
            self.assertNotIn(str(p), json.dumps(r))
            self.assertEqual(p.read_bytes(), raw)

    def test_truncated_riff(self):
        with self.assertRaises(InputError):
            inspect_wave(wav([1, 2])[:-1])

    def test_trailing_bytes_rejected(self):
        with self.assertRaises(InputError):
            inspect_wave(wav([1]) + b"extra")

    def test_missing_word_pad_rejected(self):
        with self.assertRaises(InputError):
            inspect_wave(riff(fmt(bits=24), chunk(b"data", pcm([1], 24), pad=False)))

    def test_incomplete_chunk_header(self):
        with self.assertRaises(InputError):
            inspect_wave(riff(fmt(), b"x"))

    def test_declared_chunk_exceeds_file(self):
        with self.assertRaises(InputError):
            inspect_wave(riff(fmt(), b"data" + struct.pack("<I", 12) + b"\x00\x00"))

    def test_partial_pcm_frame_rejected(self):
        with self.assertRaises(InputError):
            inspect_wave(riff(fmt(channels=2), chunk(b"data", pcm([1]))))

    def test_empty_data_rejected(self):
        with self.assertRaises(InputError):
            inspect_wave(wav([]))

    def test_wrong_byte_rate(self):
        with self.assertRaises(InputError):
            inspect_wave(riff(fmt(byte_rate=42), chunk(b"data", pcm([1]))))

    def test_wrong_block_align(self):
        with self.assertRaises(InputError):
            inspect_wave(riff(fmt(align=4), chunk(b"data", pcm([1]))))

    def test_zero_sample_rate(self):
        with self.assertRaises(InputError):
            inspect_wave(wav([1], rate=0))

    def test_float_or_extensible_not_guessed(self):
        for tag in (3, 65534):
            with self.subTest(tag=tag), self.assertRaises(InputError):
                inspect_wave(riff(fmt(tag=tag), chunk(b"data", pcm([1]))))

    def test_unsupported_channel_count_or_depth(self):
        for f in (fmt(channels=3), fmt(bits=8)):
            with self.subTest(f=f), self.assertRaises(InputError):
                inspect_wave(riff(f, chunk(b"data", pcm([1]))))

    def test_duplicate_format_or_data(self):
        d = chunk(b"data", pcm([1]))
        for raw in (riff(fmt(), fmt(), d), riff(fmt(), d, d)):
            with self.subTest(raw=raw), self.assertRaises(InputError):
                inspect_wave(raw)

    def test_missing_or_late_format(self):
        d = chunk(b"data", pcm([1]))
        for raw in (riff(d), riff(d, fmt()), riff(fmt())):
            with self.subTest(raw=raw), self.assertRaises(InputError):
                inspect_wave(raw)

    def test_size_cap(self):
        with patch("tools.pcm_wave_inspect.MAX_BYTES", 16):
            with self.assertRaises(InputError):
                inspect_wave(wav([1]))

    def test_never_claim_master_release_or_loudness(self):
        r = inspect_wave(wav([1, -1]))
        self.assertEqual(r["status"], "SUPPORTED_SUBSET_MEASURED")
        for key in ("true_peak", "integrated_loudness", "acoustic_spl"):
            self.assertEqual(r[key], "NOT_MEASURED")
        self.assertEqual(r["clipping_history"], "NOT_ESTABLISHED")
        self.assertEqual(r["perceptual_quality"], "NOT_EVALUATED")
        self.assertEqual(r["recipient_compliance"], "NOT_ESTABLISHED")
        self.assertEqual(r["production_release"], "NOT_AUTHORIZED")



class PCMStemSumTests(unittest.TestCase):
    def setUp(self):
        from tools.pcm_stem_sum_check import check, demo
        self.check = check
        self.demo = demo

    def test_exact_sum(self):
        r = self.check(wav([3, -4]), wav([1, -2]), wav([2, -2]))
        self.assertEqual(r["status"], "EXACT_ADDITIVITY")
        self.assertEqual(r["mismatch_frames"], 0)

    def test_one_code_mismatch(self):
        r = self.check(wav([3, -3]), wav([1, -2]), wav([2, -2]))
        c = r["per_channel"][0]
        self.assertEqual(r["status"], "SUM_DIFFERS")
        self.assertEqual(c["first_mismatch_frame_zero_based"], 1)
        self.assertEqual(c["max_abs_residual_codes"], 1)
        self.assertEqual(c["residual_sum_squares_codes"], 1)

    def test_stereo_channels_independent(self):
        r = self.check(wav([1, 2, 5, 6], channels=2),
                       wav([1, 1, 3, 3], channels=2),
                       wav([0, 0, 1, 2], channels=2))
        self.assertEqual(r["mismatch_frames"], 2)
        self.assertEqual([x["mismatch_samples"] for x in r["per_channel"]], [1, 2])
        self.assertEqual([x["first_mismatch_frame_zero_based"] for x in r["per_channel"]], [1, 0])

    def test_unclipped_sum_not_saturated(self):
        r = self.check(wav([32767, -32768]), wav([20000, -20000]), wav([20000, -20000]))
        c = r["per_channel"][0]
        self.assertEqual(r["status"], "SUM_DIFFERS")
        self.assertEqual(c["unclipped_sum_out_of_range_samples"], 2)
        self.assertEqual(c["max_abs_residual_codes"], 7233)

    def test_24_bit_exact(self):
        r = self.check(wav([7000000, -8000000, 0], bits=24),
                       wav([3000000, -4000000, 10], bits=24),
                       wav([4000000, -4000000, -10], bits=24))
        self.assertEqual(r["status"], "EXACT_ADDITIVITY")

    def test_same_mix_distinct_sources(self):
        d = self.demo()
        self.assertEqual(d["receipt_schema"], "sc-044-pcm-stem-counterexample/1")
        self.assertEqual((d["channels"], d["sample_rate_hz"], d["bits"], d["frames"]),
                         (1, 48000, 16, 4))
        self.assertEqual(d["dialogue_1_codes"], [1000, -1000, 500, -500])
        self.assertEqual(d["dialogue_2_codes"], [1300, -1300, 300, -300])
        self.assertEqual(d["background_1_codes"], [400, 400, -400, -400])
        self.assertEqual(d["background_2_codes"], [100, 700, -200, -600])
        self.assertEqual(d["mix_codes"], [1400, -600, 100, -900])
        self.assertTrue(d["identical_mix_bytes"])
        self.assertTrue(d["different_dialogue_bytes"])
        self.assertTrue(d["different_background_bytes"])
        a, b = d["history_1"], d["history_2"]
        self.assertEqual(a["sha256"]["mix"], b["sha256"]["mix"])
        self.assertNotEqual(a["sha256"]["dialogue_candidate"], b["sha256"]["dialogue_candidate"])
        self.assertNotEqual(a["sha256"]["background_candidate"], b["sha256"]["background_candidate"])
        for history in (a, b):
            self.assertEqual(history["status"], "EXACT_ADDITIVITY")
            self.assertEqual(history["mismatch_frames"], 0)
            self.assertFalse(history["source_identity_verified"])
            self.assertFalse(history["actual_alignment_verified"])
            self.assertEqual(history["production_release"], "NOT_AUTHORIZED")

    def test_checked_in_sc044_receipt_matches_reproduction(self):
        receipt_path = Path(__file__).resolve().parents[2] / "research/sc-044-pcm-stem-counterexample.receipt.json"
        receipt = json.loads(receipt_path.read_text(encoding="utf-8"))
        self.assertEqual(receipt, self.demo())

    def test_sc044_card_marks_review_and_release_status(self):
        card_path = Path(__file__).resolve().parents[2] / "evidence/E-2026-090.md"
        card = card_path.read_text(encoding="utf-8")
        self.assertIn("independent_professional_review=NOT_EXECUTED", card)
        self.assertIn("editorial_release=HOLD", card)
        self.assertIn("perceptual_quality=NOT_EVALUATED", card)
        self.assertIn("rights=NOT_VERIFIED", card)

    def test_rate_mismatch(self):
        with self.assertRaises(InputError):
            self.check(wav([1]), wav([1], rate=44100), wav([0]))

    def test_bit_depth_mismatch(self):
        with self.assertRaises(InputError):
            self.check(wav([1]), wav([1], bits=24), wav([0]))

    def test_channel_mismatch(self):
        with self.assertRaises(InputError):
            self.check(wav([1, 1], channels=2), wav([1, 1]), wav([0, 0], channels=2))

    def test_length_mismatch(self):
        with self.assertRaises(InputError):
            self.check(wav([1, 1]), wav([1]), wav([0, 0]))

    def test_invalid_riff(self):
        with self.assertRaises(InputError):
            self.check(wav([1]), wav([1])[:-1], wav([0]))

    def test_exact_sum_never_confirms_sources(self):
        r = self.check(wav([1]), wav([1]), wav([0]))
        self.assertFalse(r["source_identity_verified"])
        self.assertFalse(r["actual_alignment_verified"])
        self.assertFalse(r["rights_verified"])
        self.assertEqual(r["production_release"], "NOT_AUTHORIZED")
        self.assertEqual(r["perceptual_quality"], "NOT_EVALUATED")

    def test_cli_local_files_and_exit_codes(self):
        from contextlib import redirect_stdout
        from io import StringIO
        from tools.pcm_stem_sum_check import main
        with tempfile.TemporaryDirectory() as d:
            ps = [Path(d) / n for n in ("mix.wav", "voice.wav", "background.wav")]
            for p, values in zip(ps, ([3], [1], [2])):
                p.write_bytes(wav(values))
            args = [str(p) for p in ps]
            with redirect_stdout(StringIO()) as out:
                self.assertEqual(main(args), 0)
            self.assertNotIn(d, out.getvalue())
            self.assertEqual(json.loads(out.getvalue())["status"], "EXACT_ADDITIVITY")
            self.assertEqual(ps[0].read_bytes(), wav([3]))
            ps[0].write_bytes(wav([4]))
            with redirect_stdout(StringIO()):
                self.assertEqual(main(args), 1)
            ps[0].unlink()
            with redirect_stdout(StringIO()):
                self.assertEqual(main(args), 2)



if __name__ == "__main__":
    unittest.main()
