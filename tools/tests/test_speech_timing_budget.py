"""Synthetic tests; not validation of recorded speech or audience outcomes."""
import unittest
from tools.speech_timing_budget import InputError, estimate, example


class TimingBudgetTests(unittest.TestCase):
    def setUp(self):
        self.data = example()

    def test_exact_budget_boundary(self):
        r = estimate(self.data)
        self.assertEqual(r["estimated_total_ms"], [11000, 13000])
        self.assertEqual(r["status"], "ESTIMATE_WITHIN_WINDOW")

    def test_crosses_window(self):
        self.data["target"]["window_ms"] = 12000
        self.assertEqual(estimate(self.data)["status"], "HOLD_RANGE_CROSSES_WINDOW")

    def test_over_window(self):
        self.data["target"]["window_ms"] = 10000
        self.assertEqual(estimate(self.data)["status"], "ESTIMATE_OVER_WINDOW")

    def test_external_reserve_only_once(self):
        self.data["target"]["reserved_exclusive_ms"] = 0
        self.assertEqual(estimate(self.data)["estimated_total_ms"], [10000, 12000])

    def test_round_outward(self):
        self.data["target"]["reserved_exclusive_ms"] = 37
        self.assertEqual(estimate(self.data)["estimated_total_ms"], [10000, 12100])

    def test_heldout_failure_never_fits(self):
        self.data["validation"][0]["elapsed_ms"] = 12000
        r = estimate(self.data)
        self.assertEqual(r["status"], "HOLD_VALIDATION_OUTSIDE_ENVELOPE")
        self.assertIsNone(r["estimated_total_ms"])
        self.assertEqual(r["validation_outside_envelope"], ["v1"])

    def test_heldout_length_extrapolation(self):
        self.data["validation"][0].update(units=90, elapsed_ms=19800)
        self.assertEqual(estimate(self.data)["status"], "HOLD_VALIDATION_OUTSIDE_ENVELOPE")

    def test_target_length_extrapolation(self):
        self.data["target"]["units"] = 61
        r = estimate(self.data)
        self.assertEqual(r["status"], "HOLD_TARGET_OUTSIDE_SAMPLE_LENGTHS")
        self.assertIsNone(r["estimated_total_ms"])

    def test_shorter_target_extrapolation(self):
        self.data["target"]["units"] = 39
        self.assertEqual(estimate(self.data)["status"], "HOLD_TARGET_OUTSIDE_SAMPLE_LENGTHS")

    def test_fewer_than_three_calibration_texts(self):
        self.data["calibration"].pop()
        with self.assertRaises(InputError):
            estimate(self.data)

    def test_no_validation(self):
        self.data["validation"] = []
        with self.assertRaises(InputError):
            estimate(self.data)

    def test_duplicate_sample_across_partitions(self):
        self.data["validation"][0]["sample_id"] = "c1"
        with self.assertRaises(InputError):
            estimate(self.data)

    def test_duplicate_content_across_partitions(self):
        self.data["validation"][0]["content_id"] = "text-c1"
        with self.assertRaises(InputError):
            estimate(self.data)

    def test_target_in_training(self):
        self.data["target"]["content_id"] = "text-c2"
        with self.assertRaises(InputError):
            estimate(self.data)

    def test_locale_mismatch(self):
        self.data["validation"][0]["profile"]["locale"] = "en-US"
        with self.assertRaises(InputError):
            estimate(self.data)

    def test_read_style_mismatch(self):
        self.data["calibration"][0]["profile"]["read_style"] = "DRAMA"
        with self.assertRaises(InputError):
            estimate(self.data)

    def test_voice_mismatch(self):
        self.data["target"]["profile"]["voice_profile"] = "OTHER"
        with self.assertRaises(InputError):
            estimate(self.data)

    def test_unit_method_mismatch(self):
        self.data["calibration"][0]["profile"]["unit_method"] = "written_words"
        with self.assertRaises(InputError):
            estimate(self.data)

    def test_wrong_timing_basis(self):
        self.data["profile"]["timing_basis"] = "articulation_only"
        with self.assertRaises(InputError):
            estimate(self.data)

    def test_unknown_pause_accounting(self):
        self.data["target"]["pause_accounting"] = "includes_music_under_voice"
        with self.assertRaises(InputError):
            estimate(self.data)

    def test_reserved_exceeds_window(self):
        self.data["target"]["reserved_exclusive_ms"] = 13001
        with self.assertRaises(InputError):
            estimate(self.data)

    def test_zero_units_and_boolean_rejected(self):
        for value in (0, True, 2.5):
            with self.subTest(value=value):
                self.data["target"]["units"] = value
                with self.assertRaises(InputError):
                    estimate(self.data)

    def test_zero_duration_rejected(self):
        self.data["calibration"][0]["elapsed_ms"] = 0
        with self.assertRaises(InputError):
            estimate(self.data)

    def test_missing_revision_rejected(self):
        del self.data["target"]["revision"]
        with self.assertRaises(InputError):
            estimate(self.data)

    def test_unknown_origin_rejected(self):
        self.data["data_origin"] = "VERIFIED"
        with self.assertRaises(InputError):
            estimate(self.data)

    def test_synthetic_never_becomes_release(self):
        r = estimate(self.data)
        self.assertEqual(r["data_origin"], "SYNTHETIC")
        self.assertFalse(r["raw_media_verified"])
        self.assertFalse(r["partition_independence_verified"])
        self.assertEqual(r["statistical_coverage"], "NOT_ESTABLISHED")
        self.assertEqual(r["final_read_status"], "NOT_VERIFIED")
        self.assertEqual(r["production_release"], "NOT_AUTHORIZED")

    def test_reported_not_independently_verified(self):
        self.data["data_origin"] = "USER_REPORTED"
        r = estimate(self.data)
        self.assertEqual(r["data_origin"], "USER_REPORTED")
        self.assertFalse(r["raw_media_verified"])
        self.assertFalse(r["partition_independence_verified"])


if __name__ == "__main__":
    unittest.main()
