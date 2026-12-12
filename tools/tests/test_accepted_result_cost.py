"""Exact arithmetic and anti-fabrication regression tests; invented inputs."""
import copy
import json
import unittest
from fractions import Fraction
from itertools import product

from tools.accepted_result_cost import cost_bounds, example, summarize, unique_keys


class AcceptedResultCostTests(unittest.TestCase):
    def setUp(self):
        self.data = example()

    def test_cheaper_production_can_cost_more_per_accepted(self):
        r = summarize(self.data)
        a, b = [r["arms"][k] for k in ("A", "B")]
        self.assertEqual(a["total_cost_minor_bounds"], [20000, 20000])
        self.assertEqual(b["total_cost_minor_bounds"], [24000, 24000])
        self.assertEqual((a["accepted"], b["accepted"]), (40, 80))
        self.assertEqual(a["cost_per_accepted"]["lower"], [20000, 40])
        self.assertEqual(b["cost_per_accepted"]["upper"], [24000, 80])
        self.assertEqual(r["cost_order"], "DESCRIPTIVE_B_COST_STRICTLY_LOWER")
        self.assertEqual(r["commercial_effect"], "NOT_MEASURED")

    def test_all_assigned_including_rejected_are_counted(self):
        a = summarize(self.data)["arms"]["A"]
        self.assertEqual(a["assigned_targets"], 100)
        self.assertEqual(a["not_accepted"], 60)
        self.assertEqual(a["cost_per_assigned"]["lower"], [20000, 100])

    def test_missing_outcomes_can_reverse_order(self):
        for row in self.data["arms"]["A"]["outcomes"][40:]:
            row["outcome"] = "UNRESOLVED"
        r = summarize(self.data)
        a = r["arms"]["A"]
        self.assertEqual(a["acceptance_count_bounds"], [40, 100])
        self.assertEqual(a["cost_per_accepted"]["lower"], [20000, 100])
        self.assertEqual(a["cost_per_accepted"]["upper"], [20000, 40])
        self.assertEqual(r["cost_order"], "HOLD_COST_ORDER_NOT_FIXED")

    def test_missing_cost_not_free(self):
        self.data["arms"]["B"]["costs"][-1]["upper_minor"] = None
        r = summarize(self.data)
        self.assertIsNone(r["arms"]["B"]["total_cost_minor_bounds"][1])
        self.assertIsNone(r["arms"]["B"]["cost_per_accepted"]["upper"])
        self.assertEqual(r["cost_order"], "HOLD_COST_ORDER_NOT_FIXED")

    def test_one_sided_bound_can_separate_costs(self):
        self.data["arms"]["A"]["costs"][-1]["upper_minor"] = None
        self.assertEqual(summarize(self.data)["cost_order"], "DESCRIPTIVE_B_COST_STRICTLY_LOWER")

    def test_stop_everything_has_no_cost_per_accepted(self):
        for row in self.data["arms"]["A"]["outcomes"]:
            row["outcome"] = "NOT_ACCEPTED"
        r = summarize(self.data)
        self.assertEqual(r["arms"]["A"]["cost_per_accepted"],
                         {"lower": None, "upper": None, "state": "NO_ACCEPTED_POSSIBLE"})
        self.assertEqual(r["cost_order"], "HOLD_ZERO_DENOMINATOR_POSSIBLE")

    def test_unknown_accepted_denominator_is_not_success(self):
        for row in self.data["arms"]["A"]["outcomes"]:
            row["outcome"] = "UNRESOLVED"
        a = summarize(self.data)["arms"]["A"]
        self.assertEqual(a["acceptance_count_bounds"], [0, 100])
        self.assertIsNone(a["cost_per_accepted"]["upper"])
        self.assertEqual(a["cost_per_accepted"]["state"], "HOLD_ZERO_DENOMINATOR_POSSIBLE")

    def test_equal_cost_is_exact_tie(self):
        self.data["arms"]["B"]["outcomes"] = [
            dict(r, outcome=self.data["arms"]["A"]["outcomes"][i]["outcome"])
            for i, r in enumerate(self.data["arms"]["B"]["outcomes"])]
        for a, b in zip(self.data["arms"]["A"]["costs"], self.data["arms"]["B"]["costs"]):
            b.update(lower_minor=a["lower_minor"], upper_minor=a["upper_minor"])
        self.assertEqual(summarize(self.data)["cost_order"], "DESCRIPTIVE_EXACT_COST_TIE")

    def test_missing_target_row_fails(self):
        self.data["arms"]["A"]["outcomes"].pop()
        with self.assertRaises(ValueError):
            summarize(self.data)

    def test_duplicate_target_outcome_fails(self):
        self.data["arms"]["A"]["outcomes"][1]["target_id"] = "T001"
        with self.assertRaises(ValueError):
            summarize(self.data)

    def test_missing_cost_category_fails(self):
        self.data["arms"]["A"]["costs"].pop()
        with self.assertRaises(ValueError):
            summarize(self.data)

    def test_duplicate_cost_record_fails(self):
        self.data["arms"]["B"]["costs"][0]["record_ref"] = self.data["arms"]["A"]["costs"][0]["record_ref"]
        with self.assertRaises(ValueError):
            summarize(self.data)

    def test_invalid_money_interval_fails(self):
        for lo, hi in ((True, 1), (-1, 5), (10, 9), (0, False), (1.5, 2)):
            d = copy.deepcopy(self.data)
            d["arms"]["A"]["costs"][0].update(lower_minor=lo, upper_minor=hi)
            with self.subTest(lo=lo, hi=hi), self.assertRaises(ValueError):
                summarize(d)

    def test_wrong_horizon_fails(self):
        self.data["profile"]["observation_horizon_ms"] = 1
        with self.assertRaises(ValueError):
            summarize(self.data)

    def test_no_mixed_product_scope(self):
        self.data["profile"]["product_scope"] = "STUDIO+AUDIO_PLUS"
        with self.assertRaises(ValueError):
            summarize(self.data)

    def test_duplicate_json_key_fails(self):
        with self.assertRaises(ValueError):
            json.loads('{"A":1,"A":2}', object_pairs_hook=unique_keys)

    def test_no_claim_of_verified_production_or_economics(self):
        self.data["classification"] = "PRIVATE_OBSERVATIONS_DECLARED"
        r = summarize(self.data)
        for k in ("outcome_records_verified", "cost_completeness_verified",
                  "allocation_and_scope_verified", "acceptance_spec_verified",
                  "rights_and_critical_quality_verified"):
            self.assertFalse(r[k])
        self.assertEqual(r["production_release"], "NOT_AUTHORIZED")
        self.assertEqual(r["production_decision"], "NOT_AUTHORIZED")
        self.assertNotIn('"record_ref"', json.dumps(r))

    def test_exhaustive_small_finite_completions(self):
        # All 27 three-target states and all 21 closed integer cost intervals
        # on [0,5]. Enumerate both cost values and missing-outcome completions.
        for states in product((False, True, None), repeat=3):
            k, q = states.count(True), states.count(None)
            for lo in range(6):
                for hi in range(lo, 6):
                    r = cost_bounds(lo, hi, k, q)
                    values = [Fraction(c, k + sum(fill))
                              for c in range(lo, hi+1)
                              for fill in product((0, 1), repeat=q)
                              if k + sum(fill) > 0]
                    self.assertEqual(None if r["lower"] is None else Fraction(*r["lower"]),
                                     min(values) if values else None)
                    if k:
                        self.assertEqual(Fraction(*r["upper"]), max(values))
                    else:
                        self.assertIsNone(r["upper"])


if __name__ == "__main__":
    unittest.main()
