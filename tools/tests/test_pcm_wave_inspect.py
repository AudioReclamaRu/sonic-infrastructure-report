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


if __name__ == "__main__":
    unittest.main()
