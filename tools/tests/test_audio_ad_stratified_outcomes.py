"""Synthetic aggregate experiments; not client, audience or campaign data."""
import copy
import json
import unittest

from tools.audio_ad_stratified_outcomes import InputError, example, summarize, unique_keys


class AdOutcomeTests(unittest.TestCase):
    def setUp(self):
        self.data = example()

    def test_simpson_reversal(self):
        r = summarize(self.data)
        self.assertEqual(r["crude_difference_A_minus_B_possible"], ["-23/50", "-23/50"])
        self.assertEqual(r["standardized_difference_A_minus_B_possible"], ["1/10", "1/10"])
        self.assertTrue(r["direction_reversal"])
        self.assertTrue(all(x["difference_A_minus_B_possible"] == ["1/10", "1/10"] for x in r["strata"]))

    def test_delivery_never_changes_outcome_denominator(self):
        a = summarize(self.data)
        for s in self.data["strata"]:
            s["A"]["delivery_units"] = 1
            s["B"]["delivery_units"] = 0
        self.assertEqual(summarize(self.data), a)

    def test_missing_outcomes_can_reverse_direction(self):
        s = self.data["strata"][0]
        s["B"]["known_outcomes"] = 72
        r = summarize(self.data)
        self.assertEqual(r["standardized_difference_A_minus_B_possible"], ["0", "1/10"])
        self.assertEqual(r["standardized_direction"], "HOLD_DIRECTION_NOT_FIXED")
        self.assertFalse(r["direction_reversal"])

    def test_all_missing_is_not_zero_effect(self):
        for s in self.data["strata"]:
            for a in ("A", "B"):
                s[a].update(known_outcomes=0, positive_outcomes=0)
        r = summarize(self.data)
        self.assertEqual(r["standardized_difference_A_minus_B_possible"], ["-1", "1"])
        self.assertEqual(r["standardized_direction"], "HOLD_DIRECTION_NOT_FIXED")

    def test_exact_tie(self):
        for s in self.data["strata"]:
            for a in ("A", "B"):
                s[a]["positive_outcomes"] = 0
        r = summarize(self.data)
        self.assertEqual(r["standardized_direction"], "DESCRIPTIVE_TIE")

    def test_weights_change_estimand_not_source_counts(self):
        self.data["strata"][0]["A"]["positive_outcomes"] = 10
        a = summarize(self.data)
        self.data["strata"][0]["target_weight_units"] = 3
        b = summarize(self.data)
        self.assertEqual(a["assigned_totals"], b["assigned_totals"])
        self.assertEqual(a["crude_difference_A_minus_B_possible"], b["crude_difference_A_minus_B_possible"])
        self.assertEqual(a["standardized_difference_A_minus_B_possible"], ["3/20", "3/20"])
        self.assertEqual(b["standardized_difference_A_minus_B_possible"], ["7/40", "7/40"])

    def test_empty_strata(self):
        self.data["strata"] = []
        with self.assertRaises(InputError):
            summarize(self.data)

    def test_duplicate_stratum(self):
        self.data["strata"].append(copy.deepcopy(self.data["strata"][0]))
        with self.assertRaises(InputError):
            summarize(self.data)

    def test_empty_arm(self):
        self.data["strata"][0]["A"].update(assigned=0, known_outcomes=0, positive_outcomes=0)
        with self.assertRaises(InputError):
            summarize(self.data)

    def test_more_known_than_assigned(self):
        self.data["strata"][0]["A"]["known_outcomes"] = 11
        with self.assertRaises(InputError):
            summarize(self.data)

    def test_more_positive_than_known(self):
        self.data["strata"][0]["A"]["positive_outcomes"] = 11
        with self.assertRaises(InputError):
            summarize(self.data)

    def test_negative_or_noninteger_counts(self):
        for value in (-1, True, 2.5):
            with self.subTest(value=value), self.assertRaises(InputError):
                self.data["strata"][0]["A"]["assigned"] = value
                summarize(self.data)

    def test_impression_count_not_unique_delivery(self):
        self.data["strata"][0]["A"]["delivery_units"] = 11
        with self.assertRaises(InputError):
            summarize(self.data)

    def test_zero_weight_fails_closed(self):
        self.data["strata"][0]["target_weight_units"] = 0
        with self.assertRaises(InputError):
            summarize(self.data)

    def test_duplicate_key(self):
        with self.assertRaises(InputError):
            json.loads('{"A":1,"A":2}', object_pairs_hook=unique_keys)

    def test_cluster_assignment_not_analyzed_as_persons(self):
        self.data["profile"]["assignment_unit"] = "STORE"
        with self.assertRaises(InputError):
            summarize(self.data)

    def test_comparison_type_explicit(self):
        self.data["profile"]["comparison"] = "AD_A_VS_NO_AD_B"
        with self.assertRaises(InputError):
            summarize(self.data)
        self.data["profile"]["creative_b_revision"] = "NO_AD"
        self.assertEqual(summarize(self.data)["comparison"], "AD_A_VS_NO_AD_B")

    def test_creative_comparison_cannot_hide_no_ad(self):
        self.data["profile"]["creative_b_revision"] = "NO_AD"
        with self.assertRaises(InputError):
            summarize(self.data)

    def test_identical_treatment_revisions(self):
        self.data["profile"]["creative_b_revision"] = self.data["profile"]["creative_a_revision"]
        with self.assertRaises(InputError):
            summarize(self.data)

    def test_unknown_origin(self):
        self.data["origin"] = "VERIFIED"
        with self.assertRaises(InputError):
            summarize(self.data)

    def test_missing_plan(self):
        del self.data["profile"]["weight_plan_revision"]
        with self.assertRaises(InputError):
            summarize(self.data)

    def test_unknown_input_field(self):
        self.data["strata"][0]["A"]["extra"] = "unmodeled"
        with self.assertRaises(InputError):
            summarize(self.data)

    def test_never_authorize_spend_or_claim_causal_effect(self):
        self.data["origin"] = "USER_REPORTED"
        r = summarize(self.data)
        for k in ("delivery_conditioning_used", "randomization_verified", "weight_plan_verified",
                  "unique_person_assignment_verified", "outcome_tracking_verified"):
            self.assertFalse(r[k])
        self.assertEqual(r["causal_incrementality"], "NOT_ESTABLISHED")
        self.assertEqual(r["population_inference"], "NOT_ESTABLISHED")
        self.assertEqual(r["production_release"], "NOT_AUTHORIZED")
        self.assertEqual(r["spend_decision"], "NOT_AUTHORIZED")

    def test_input_unchanged(self):
        old = copy.deepcopy(self.data)
        summarize(self.data)
        self.assertEqual(self.data, old)


if __name__ == "__main__":
    unittest.main()
