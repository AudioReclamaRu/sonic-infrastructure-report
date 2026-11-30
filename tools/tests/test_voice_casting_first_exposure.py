"""Synthetic arithmetic, validation and evidence-boundary tests."""
import json
import unittest
from tools.voice_casting_first_exposure import InputError, example, summarize, unique_keys


class FirstExposureTests(unittest.TestCase):
    def setUp(self):
        self.data = example()

    def full(self):
        self.data["responses"] = [
            {"listener_code": r["listener_code"], "arm": r["arm"],
             "exposure_count": 1, "correct": r["arm"] == "A"}
            for r in self.data["assignments"]
        ]

    def test_complete_case_reversal(self):
        r = summarize(self.data)
        self.assertEqual(r["arms"]["A"]["complete_case_rate"], "1")
        self.assertEqual(r["arms"]["B"]["complete_case_rate"], "4/5")
        self.assertEqual(r["difference_A_minus_B_possible"], ["-3/10", "1/5"])
        self.assertEqual(r["status"], "HOLD_DIRECTION_NOT_FIXED")

    def test_assigned_denominators_preserved(self):
        r = summarize(self.data)
        self.assertEqual(r["arms"]["A"]["assigned"], 10)
        self.assertEqual(r["arms"]["A"]["missing"], 5)
        self.assertEqual(r["arms"]["A"]["answered"], 5)
        self.assertEqual(r["arms"]["B"]["missing"], 0)

    def test_all_correct_a_all_wrong_b(self):
        self.full()
        r = summarize(self.data)
        self.assertEqual(r["difference_A_minus_B_possible"], ["1", "1"])
        self.assertEqual(r["status"], "DESCRIPTIVE_A_ABOVE_B")

    def test_reverse_direction(self):
        self.full()
        for row in self.data["responses"]:
            row["correct"] = not row["correct"]
        self.assertEqual(summarize(self.data)["status"], "DESCRIPTIVE_B_ABOVE_A")

    def test_complete_tie(self):
        self.full()
        for row in self.data["responses"]:
            row["correct"] = True
        self.assertEqual(summarize(self.data)["status"], "DESCRIPTIVE_TIE")

    def test_missing_all(self):
        self.data["responses"] = []
        r = summarize(self.data)
        self.assertIsNone(r["arms"]["A"]["complete_case_rate"])
        self.assertEqual(r["difference_A_minus_B_possible"], ["-1", "1"])
        self.assertEqual(r["status"], "HOLD_DIRECTION_NOT_FIXED")

    def test_bound_touching_zero_not_direction(self):
        self.full()
        self.data["responses"] = [r for r in self.data["responses"] if r["arm"] == "A"]
        r = summarize(self.data)
        self.assertEqual(r["difference_A_minus_B_possible"], ["0", "1"])
        self.assertEqual(r["status"], "HOLD_DIRECTION_NOT_FIXED")

    def test_positive_even_if_missing(self):
        self.full()
        self.data["responses"].pop(0)
        self.assertEqual(summarize(self.data)["difference_A_minus_B_possible"], ["9/10", "1"])

    def test_duplicate_assignment(self):
        self.data["assignments"].append(dict(self.data["assignments"][0]))
        with self.assertRaises(InputError):
            summarize(self.data)

    def test_same_listener_in_both_arms(self):
        self.data["assignments"].append({"listener_code": "A0", "arm": "B"})
        with self.assertRaises(InputError):
            summarize(self.data)

    def test_duplicate_response(self):
        self.data["responses"].append(dict(self.data["responses"][0]))
        with self.assertRaises(InputError):
            summarize(self.data)

    def test_unknown_listener(self):
        self.data["responses"][0]["listener_code"] = "UNKNOWN"
        with self.assertRaises(InputError):
            summarize(self.data)

    def test_mismatched_arm(self):
        self.data["responses"][0]["arm"] = "B"
        with self.assertRaises(InputError):
            summarize(self.data)

    def test_empty_arm(self):
        self.data["assignments"] = [r for r in self.data["assignments"] if r["arm"] == "A"]
        with self.assertRaises(InputError):
            summarize(self.data)

    def test_unknown_arm(self):
        self.data["assignments"][0]["arm"] = "C"
        with self.assertRaises(InputError):
            summarize(self.data)

    def test_repeat_exposure(self):
        self.data["responses"][0]["exposure_count"] = 2
        with self.assertRaises(InputError):
            summarize(self.data)

    def test_boolean_exposure_count(self):
        self.data["responses"][0]["exposure_count"] = True
        with self.assertRaises(InputError):
            summarize(self.data)

    def test_null_not_incorrect(self):
        self.data["responses"][0]["correct"] = None
        with self.assertRaises(InputError):
            summarize(self.data)

    def test_integer_not_boolean(self):
        self.data["responses"][0]["correct"] = 1
        with self.assertRaises(InputError):
            summarize(self.data)

    def test_missing_profile_field(self):
        del self.data["profile"]["criterion_revision"]
        with self.assertRaises(InputError):
            summarize(self.data)

    def test_unmodeled_row_data_rejected(self):
        self.data["responses"][0]["notes"] = "private data"
        with self.assertRaises(InputError):
            summarize(self.data)

    def test_wrong_design(self):
        self.data["design"] = "REPEATED_EXPOSURES"
        with self.assertRaises(InputError):
            summarize(self.data)

    def test_wrong_origin(self):
        self.data["data_origin"] = "VERIFIED"
        with self.assertRaises(InputError):
            summarize(self.data)

    def test_duplicate_json_keys(self):
        with self.assertRaises(InputError):
            json.loads('{"arm":"A","arm":"B"}', object_pairs_hook=unique_keys)

    def test_report_contains_no_listener_ids(self):
        r = json.dumps(summarize(self.data))
        self.assertNotIn('"listener_code"', r)

    def test_no_inference_even_complete(self):
        self.full()
        self.data["data_origin"] = "USER_REPORTED"
        r = summarize(self.data)
        for key in ("randomization_verified", "actual_first_exposure_verified",
                    "scoring_and_consent_verified", "raw_media_verified"):
            self.assertFalse(r[key])
        self.assertEqual(r["population_inference"], "NOT_ESTABLISHED")
        self.assertEqual(r["commercial_effect"], "NOT_MEASURED")
        self.assertEqual(r["casting_decision"], "NOT_AUTHORIZED")
        self.assertEqual(r["production_release"], "NOT_AUTHORIZED")


if __name__ == "__main__":
    unittest.main()
