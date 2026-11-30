import copy
import json
import unittest

from tools.pcm_window_compare import compare, demo, digest, unique_keys
from tools.pcm_wave_inspect import InputError, inspect_wave, parse_wave
from tools.tests.test_pcm_wave_inspect import wav


class PCMWindowCompareTests(unittest.TestCase):
    def setUp(self):
        self.a, self.b, self.plan = demo()

    def result(self):
        return compare(self.a, self.b, self.plan)

    def bind(self):
        self.plan["sha256_A"] = digest(self.a)
        self.plan["sha256_B"] = digest(self.b)

    def error(self, pattern):
        with self.assertRaisesRegex(InputError, pattern):
            self.result()

    def test_synthetic_counterexample(self):
        r = self.result()
        self.assertLess(r["whole_file"][0]["rms_change_B_minus_A_db"], 0)
        speech, tail, background = [w["channels"][0] for w in r["windows"]]
        self.assertEqual(speech["changed_samples"], 0)
        self.assertTrue(tail["nonzero_to_all_zero"])
        self.assertIsNone(tail["B"]["rms_dbfs_unweighted"])
        self.assertIsNone(tail["rms_change_B_minus_A_db"])
        self.assertAlmostEqual(background["rms_change_B_minus_A_db"], -6.0206, places=5)
        self.assertEqual(r["annotated_frames"], 8)
        self.assertEqual(r["unannotated_frames"], 0)

    def test_whole_file_agrees_with_existing_inspector(self):
        c = self.result()["whole_file"][0]
        for raw, arm in [(self.a, "A"), (self.b, "B")]:
            x = inspect_wave(raw)["per_channel"][0]
            self.assertEqual(x["sample_peak_dbfs"], c[arm]["sample_peak_dbfs"])
            self.assertEqual(x["rms_dbfs_unweighted_including_dc_and_silence"],
                             c[arm]["rms_dbfs_unweighted"])
            self.assertEqual(x["negative_rail_samples"] + x["positive_rail_samples"],
                             c[arm]["rail_samples"])

    def test_parser_refactor_preserves_validated_data(self):
        audio, ch, rate, bits, _ = parse_wave(self.a)
        self.assertEqual((ch, rate, bits, len(audio)), (1, 48000, 16, 16))

    def test_hash_binding_detects_replaced_bytes(self):
        self.b = self.a
        self.error("input hash mismatch")

    def test_swapping_files_requires_new_plan(self):
        self.a, self.b = self.b, self.a
        self.error("input hash mismatch")

    def test_identical_files_are_not_quality_approval(self):
        self.b = self.a
        self.bind()
        r = self.result()
        c = r["whole_file"][0]
        self.assertIsNone(c["difference_rms_dbfs_unweighted"])
        self.assertEqual(c["changed_fraction"], 0)
        self.assertEqual(c["rms_change_B_minus_A_db"], 0)
        self.assertEqual(r["policy"]["production_release"], "NOT_AUTHORIZED")
        self.assertFalse(r["policy"]["actual_alignment_verified"])

    def test_no_invented_floor_for_all_zero(self):
        self.a = self.b = wav([0]*8)
        self.bind()
        c = self.result()["whole_file"][0]
        self.assertIsNone(c["rms_change_B_minus_A_db"])
        self.assertFalse(c["nonzero_to_all_zero"])
        self.assertIsNone(c["A"]["sample_peak_dbfs"])
        json.dumps(self.result(), allow_nan=False)

    def test_mismatch_rate(self):
        self.b = wav([0]*8, rate=44100)
        self.bind()
        self.error("identical PCM format")

    def test_mismatch_bits(self):
        self.b = wav([0]*8, bits=24)
        self.bind()
        self.error("identical PCM format")

    def test_mismatch_channels(self):
        self.b = wav([0]*16, channels=2)
        self.bind()
        self.error("identical PCM format")

    def test_mismatch_frames(self):
        self.b = wav([0]*7)
        self.bind()
        self.error("identical PCM format")

    def test_malformed_file_rejected(self):
        self.b = self.b[:-1]
        self.bind()
        self.error("RIFF size")

    def test_stereo_channels_independent_24bit(self):
        self.a = wav([2000, -4000]*8, channels=2, bits=24)
        self.b = wav([2000, -2000]*8, channels=2, bits=24)
        self.bind()
        l, r = self.result()["whole_file"]
        self.assertEqual(l["changed_samples"], 0)
        self.assertEqual(r["changed_samples"], 8)
        self.assertAlmostEqual(r["rms_change_B_minus_A_db"], -6.0206, places=5)

    def test_local_rail_increase(self):
        self.b = wav([0,0,0,0,-32768,32767,0,0])
        self.bind()
        c = self.result()["windows"][1]["channels"][0]
        self.assertTrue(c["rail_count_increase"])
        self.assertEqual(c["B"]["rail_samples"], 2)

    def test_opposite_polarity_difference_can_exceed_full_scale(self):
        self.a = wav([-32768]*8)
        self.b = wav([32767]*8)
        self.bind()
        c = self.result()["whole_file"][0]
        self.assertGreater(c["difference_rms_dbfs_unweighted"], 0)

    def test_partial_annotation_reported(self):
        self.plan["windows"].pop()
        r = self.result()
        self.assertEqual(r["annotated_frames"], 6)
        self.assertEqual(r["unannotated_frames"], 2)

    def test_overlap_and_order_rejected(self):
        self.plan["windows"][1]["start_frame"] = 3
        self.error("overlapping or unordered")

    def test_bad_interval_and_boolean(self):
        for v in (9, -1, True, 4):
            with self.subTest(v=v):
                self.plan["windows"][1]["end_frame"] = v
                self.error("invalid frame interval")

    def test_duplicate_window_id(self):
        self.plan["windows"][1]["id"] = self.plan["windows"][0]["id"]
        self.error("duplicate window ID")

    def test_unknown_window_kind(self):
        self.plan["windows"][1]["kind"] = "AUTO_DETECTED_SPEECH"
        self.error("unknown window kind")

    def test_empty_windows(self):
        self.plan["windows"] = []
        self.error("window count")

    def test_no_unverified_alignment_promotion(self):
        self.plan["alignment"] = "VERIFIED"
        self.error("scope or alignment")

    def test_local_authorization_is_declaration_only(self):
        self.plan["classification"] = "AUTHORIZED_LOCAL"
        self.assertFalse(self.result()["policy"]["authorization_verified"])

    def test_release_field_rejected(self):
        self.plan["production_release"] = "PASS"
        self.error("plan fields")

    def test_plan_revision_digest_changes(self):
        x = self.result()["plan_sha256"]
        self.plan["windows"][0]["id"] = "changed"
        self.assertNotEqual(x, self.result()["plan_sha256"])

    def test_no_mutation_and_deterministic(self):
        before = copy.deepcopy(self.plan)
        self.assertEqual(self.result(), self.result())
        self.assertEqual(before, self.plan)

    def test_duplicate_json_key(self):
        with self.assertRaisesRegex(InputError, "duplicate JSON key"):
            json.loads('{"alignment":"DECLARED","alignment":"VERIFIED"}', object_pairs_hook=unique_keys)

    def test_policy_limits(self):
        p = self.result()["policy"]
        self.assertEqual(p["lufs"], "NOT_MEASURED")
        self.assertEqual(p["true_peak"], "NOT_MEASURED")
        self.assertEqual(p["snr"], "NOT_MEASURED")
        self.assertEqual(p["perceptual_quality"], "NOT_EVALUATED")
        self.assertEqual(p["clipping_history"], "NOT_ESTABLISHED")


if __name__ == "__main__":
    unittest.main()
