import copy
import json
import unittest

from tools.e4_delayed_recognition import example, summarize, unique_keys


class E4DelayedRecognitionTests(unittest.TestCase):
    def setUp(self):
        self.data = example()

    def fail_with(self, pattern):
        with self.assertRaisesRegex(ValueError, pattern):
            summarize(self.data)

    def test_false_familiarity_counterexample(self):
        r = summarize(self.data)
        a,b = [c["overall"] for c in r["cohorts"]]
        self.assertEqual(a["hit"]["possible_rate"], ["1","1"])
        self.assertEqual(a["false_alarm"]["possible_rate"], ["1","1"])
        self.assertEqual(a["balanced_accuracy_possible"], ["1/2","1/2"])
        self.assertEqual(a["correct_brand"]["positive"], 2)
        self.assertEqual(a["recognition_and_correct_brand"]["positive"], 2)
        self.assertEqual(a["lure_attributed_to_learned_brand"]["positive"], 8)
        self.assertEqual(b["hit"]["known"], 7)
        self.assertEqual(b["hit"]["positive"], 4)
        self.assertEqual(b["balanced_accuracy_possible"], ["3/4","13/16"])

    def test_by_cell_and_all_assigned(self):
        r = summarize(self.data)
        self.assertEqual([x["overall"]["assigned"] for x in r["cohorts"]], [4,4])
        self.assertTrue(all(set(c["by_cell"]) == {"0","1","2","3"} for c in r["cohorts"]))

    def test_no_invented_release(self):
        r = summarize(self.data)
        self.assertEqual(r["policy"]["human_experiment"], "NOT_EXECUTED")
        self.assertFalse(any(v for v in r["policy"].values() if type(v) is bool))
        self.assertEqual(r["decision"], "NO_RETENTION_OR_BRAND_EFFECT_CONCLUSION")

    def test_all_missing_is_full_uncertainty(self):
        for row in self.data["outcomes"]:
            for t in row["trials"]:
                t.update(state="MISSING", presentations=None, delay_s=None,
                         recognition=None, brand=None)
        r = summarize(self.data)
        self.assertEqual(r["cohorts"][0]["overall"]["balanced_accuracy_possible"], ["0","1"])

    def test_recognition_and_brand_are_independent(self):
        t = next(t for t in self.data["outcomes"][0]["trials"] if t["brand"] ==
                 self.data["plan"]["brand_codes"][t["family"]])
        t["recognition"] = "NEW"
        a = summarize(self.data)["cohorts"][0]["overall"]
        self.assertEqual(a["correct_brand"]["positive"], 2)
        self.assertEqual(a["recognition_and_correct_brand"]["positive"], 1)

    def test_reused_participant_across_delays(self):
        self.data["plan"]["cohorts"][1]["assignments"][0]["id"] = "S0001"
        self.fail_with("reused participant")

    def test_unbalanced_cell(self):
        self.data["plan"]["cohorts"][0]["assignments"].pop()
        self.fail_with("equal assignments")

    def test_bool_cell(self):
        self.data["plan"]["cohorts"][0]["assignments"][0]["cell"] = True
        self.fail_with("invalid cell")

    def test_overlapping_windows(self):
        self.data["plan"]["cohorts"][1]["delay_min_s"] = 1200
        self.fail_with("nonoverlapping")

    def test_prior_test(self):
        self.data["outcomes"][0]["prior_tests"] = 1
        self.fail_with("prior recognition")

    def test_bool_prior_tests(self):
        self.data["outcomes"][0]["prior_tests"] = False
        self.fail_with("prior recognition")

    def test_replayed_probe(self):
        self.data["outcomes"][0]["trials"][0]["presentations"] = 2
        self.fail_with("replay")

    def test_delay_outside_window(self):
        self.data["outcomes"][0]["trials"][0]["delay_s"] = 599
        self.fail_with("delay outside")

    def test_probe_time_must_increase(self):
        ts = self.data["outcomes"][0]["trials"]
        ts[1]["delay_s"] = ts[0]["delay_s"]
        self.fail_with("delay outside")

    def test_probe_order(self):
        self.data["outcomes"][0]["trials"].reverse()
        self.fail_with("identity or order")

    def test_missing_trial_row(self):
        self.data["outcomes"][0]["trials"].pop()
        self.fail_with("explicit rows")

    def test_missing_participant_row(self):
        self.data["outcomes"].pop()
        self.fail_with("every assigned participant")

    def test_duplicate_outcome(self):
        self.data["outcomes"].append(copy.deepcopy(self.data["outcomes"][0]))
        self.fail_with("duplicate outcome")

    def test_missing_cannot_have_scores(self):
        self.data["outcomes"][0]["trials"][0]["state"] = "MISSING"
        self.fail_with("missing response")

    def test_unpresented_cannot_have_timestamp(self):
        self.data["outcomes"][0]["trials"][0]["presentations"] = 0
        self.fail_with("unconfirmed exposure")

    def test_unpresented_known_response(self):
        self.data["outcomes"][0]["trials"][0].update(presentations=0, delay_s=None)
        self.fail_with("known response")

    def test_unlearned_code_rejected(self):
        self.data["outcomes"][0]["trials"][0]["brand"] = "B99"
        self.fail_with("brand code")

    def test_brand_mapping_unique(self):
        self.data["plan"]["brand_codes"]["m01"] = "B02"
        self.fail_with("distinct")

    def test_invalid_symbolic_plan_rejected(self):
        self.data["plan"]["stimuli"]["contrast"] = "invalid"
        self.fail_with("unsupported contrast")

    def test_actual_records_rejected(self):
        self.data["classification"] = "ACTUAL"
        self.fail_with("synthetic E4 only")

    def test_primary_metric_cannot_be_swapped(self):
        self.data["plan"]["primary_metric"] = "hit"
        self.fail_with("design drift")

    def test_extra_personal_fields_rejected(self):
        self.data["outcomes"][0]["name"] = "not-allowed"
        self.fail_with("outcome fields")

    def test_duplicate_json_keys(self):
        with self.assertRaisesRegex(ValueError, "duplicate JSON key"):
            json.loads('{"prior_tests":0,"prior_tests":1}', object_pairs_hook=unique_keys)

    def test_deterministic_and_nonmutating(self):
        before = copy.deepcopy(self.data)
        self.assertEqual(summarize(self.data), summarize(self.data))
        self.assertEqual(self.data, before)


if __name__ == "__main__":
    unittest.main()
