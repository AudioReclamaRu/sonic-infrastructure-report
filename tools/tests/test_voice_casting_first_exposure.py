"""Synthetic arithmetic, validation and evidence-boundary tests."""
import json
import unittest
from tools.voice_casting_first_exposure import (InputError, example, summarize, unique_keys,
    joint_example, summarize_joint, marginal_joint_bounds)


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



class JointIntentTests(unittest.TestCase):
    def setUp(self):
        self.data = joint_example()

    def test_equal_margins_opposite_joint_outcomes(self):
        r = summarize_joint(self.data)
        a, b = r["arms"]["A"], r["arms"]["B"]
        self.assertEqual(a["per_unit"], b["per_unit"])
        for arm in (a, b):
            self.assertEqual(arm["correct_unit_answers"], 380)
            self.assertEqual(arm["assigned_unit_answers"], 400)
            self.assertEqual(arm["marginals_only_possible_count"], [0, 19])
        self.assertEqual(a["all_required_units_correct_possible_count"], [19, 19])
        self.assertEqual(b["all_required_units_correct_possible_count"], [0, 0])
        self.assertEqual(r["difference_A_minus_B_possible"],
                         {"numerator_bounds": [380, 380], "common_denominator": 400})
        self.assertEqual(r["status"], "DESCRIPTIVE_A_ABOVE_B")

    def test_all_missing_is_unresolved(self):
        self.data["responses"] = []
        r = summarize_joint(self.data)
        for arm in r["arms"].values():
            self.assertEqual(arm["unresolved"], 20)
            self.assertEqual(arm["all_required_units_correct_possible_count"], [0, 20])
            self.assertEqual(arm["marginals_only_possible_count"], [0, 20])
        self.assertEqual(r["status"], "HOLD_DIRECTION_NOT_FIXED")

    def test_observed_error_rules_out_success_despite_missing(self):
        self.data["responses"] = [r for r in self.data["responses"]
                                  if r["listener_code"] == "A0" and r["unit_id"] == "U01"]
        a = summarize_joint(self.data)["arms"]["A"]
        self.assertEqual(a["at_least_one_observed_incorrect"], 1)
        self.assertEqual(a["unresolved"], 19)
        self.assertEqual(a["all_required_units_correct_possible_count"], [0, 19])

    def test_missing_answer_removes_certainty_not_listener(self):
        self.data["responses"] = [r for r in self.data["responses"]
                                  if not (r["listener_code"] == "A1" and r["unit_id"] == "U01")]
        a = summarize_joint(self.data)["arms"]["A"]
        self.assertEqual(a["assigned"], 20)
        self.assertEqual(a["unresolved"], 1)
        self.assertEqual(a["all_required_units_correct_possible_count"], [18, 19])

    def test_unequal_denominators(self):
        self.data["assignments"] = [r for r in self.data["assignments"] if r["listener_code"] != "B0"]
        self.data["responses"] = [r for r in self.data["responses"] if r["listener_code"] != "B0"]
        self.assertEqual(summarize_joint(self.data)["difference_A_minus_B_possible"],
                         {"numerator_bounds": [361, 361], "common_denominator": 380})

    def test_duplicate_cell_rejected(self):
        self.data["responses"].append(dict(self.data["responses"][0]))
        with self.assertRaises(InputError):
            summarize_joint(self.data)

    def test_unknown_unit_rejected(self):
        self.data["responses"][0]["unit_id"] = "UNKNOWN"
        with self.assertRaises(InputError):
            summarize_joint(self.data)

    def test_duplicate_unit_rejected(self):
        self.data["required_unit_ids"].append("U01")
        with self.assertRaises(InputError):
            summarize_joint(self.data)

    def test_cross_arm_rejected(self):
        self.data["responses"][0]["arm"] = "B"
        with self.assertRaises(InputError):
            summarize_joint(self.data)

    def test_repeated_or_boolean_exposure_rejected(self):
        for v in (2, True):
            with self.subTest(v=v):
                self.data["responses"][0]["exposure_count"] = v
                with self.assertRaises(InputError):
                    summarize_joint(self.data)

    def test_null_not_an_observed_error(self):
        self.data["responses"][0]["correct"] = None
        with self.assertRaises(InputError):
            summarize_joint(self.data)

    def test_invalid_margins_rejected(self):
        for c in ({"correct": 2, "incorrect": 1, "missing": 0},
                  {"correct": True, "incorrect": 1, "missing": 0},
                  {"correct": -1, "incorrect": 3, "missing": 0}):
            with self.subTest(c=c), self.assertRaises(InputError):
                marginal_joint_bounds(2, [c])

    def test_no_empirical_or_release_claim(self):
        self.data["data_origin"] = "USER_REPORTED"
        r = summarize_joint(self.data)
        self.assertFalse(r["mandatory_unit_coverage_verified"])
        self.assertFalse(r["actual_first_exposure_verified"])
        self.assertEqual(r["population_inference"], "NOT_ESTABLISHED")
        self.assertEqual(r["production_release"], "NOT_AUTHORIZED")
        self.assertNotIn('"listener_code"', json.dumps(r))

    def test_exhaustive_binary_four_by_four(self):
        # Independent enumeration of all 65,536 finite binary outcome matrices.
        extrema = {}
        for mask in range(1 << 16):
            rows4 = [(mask >> (4 * i)) & 15 for i in range(4)]
            margins = tuple(sum(bool(row & (1 << j)) for row in rows4) for j in range(4))
            joint = sum(row == 15 for row in rows4)
            low, high = extrema.get(margins, (4, 0))
            extrema[margins] = (min(low, joint), max(high, joint))
        self.assertEqual(len(extrema), 625)
        for margins, expected in extrema.items():
            columns = [{"correct": c, "incorrect": 4-c, "missing": 0} for c in margins]
            self.assertEqual(marginal_joint_bounds(4, columns), list(expected))

    def test_exhaustive_ternary_two_by_two(self):
        # For each ternary matrix, enumerate ALL completions of missing cells.
        # Group extrema by ternary margins to check sharpness with missing data.
        from itertools import product
        extrema = {}
        for cells in product((False, True, None), repeat=4):
            columns = [[cells[j], cells[j+2]] for j in range(2)]
            margins = tuple((c.count(True), c.count(False), c.count(None)) for c in columns)
            unknown = [i for i, v in enumerate(cells) if v is None]
            scores = []
            for fill in product((False, True), repeat=len(unknown)):
                completed = list(cells)
                for i, v in zip(unknown, fill):
                    completed[i] = v
                scores.append(int(all(completed[:2])) + int(all(completed[2:])))
            lower = sum(all(v is True for v in cells[i:i+2]) for i in (0, 2))
            upper = sum(not any(v is False for v in cells[i:i+2]) for i in (0, 2))
            self.assertEqual([lower, upper], [min(scores), max(scores)])
            old = extrema.get(margins, (2, 0))
            extrema[margins] = (min(old[0], lower), max(old[1], upper))
        self.assertEqual(len(extrema), 36)
        for margins, expected in extrema.items():
            cols = [dict(zip(("correct", "incorrect", "missing"), c)) for c in margins]
            self.assertEqual(marginal_joint_bounds(2, cols), list(expected))


if __name__ == "__main__":
    unittest.main()
