import copy
import json
import unittest
from pathlib import Path

from tools.psy_e3_recall_scoring import summarize, unique_keys

ROOT = Path(__file__).resolve().parents[2]


class E3RecallTests(unittest.TestCase):
    def setUp(self):
        self.data = json.loads((ROOT / "tools/examples/psy_e3_recall.synthetic.json").read_text())

    def row(self, i=0):
        return self.data["outcomes"][i]

    def error(self, pattern):
        with self.assertRaisesRegex(ValueError, pattern):
            summarize(self.data)

    def test_offer_gain_joint_loss(self):
        r = summarize(self.data)
        p = r["overall"]["possible_differences"]["B_MINUS_A"]
        self.assertEqual(p["offer_recall"], ["1/4", "1/2"])
        self.assertEqual(p["offer_and_brand"], ["-1/2", "-1/4"])
        self.assertTrue(r["offer_gain_joint_loss_counterexample"])

    def test_all_assigned_preserved(self):
        arms = summarize(self.data)["overall"]["arms"]
        self.assertEqual([(arms[a]["assigned"], arms[a]["known"]) for a in ("A","B","C")],
                         [(4,4),(4,3),(4,4)])
        self.assertEqual(arms["B"]["missing"], 1)
        self.assertEqual(arms["B"]["metrics"]["offer_recall"]["possible_rate"], ["3/4", "1"])

    def test_wrong_brand_distinct_from_omission(self):
        b = summarize(self.data)["overall"]["arms"]["B"]["metrics"]
        self.assertEqual(b["wrong_brand"]["positive"], 1)
        self.assertEqual(b["brand_correct"]["positive"], 0)

    def test_condition_is_essential(self):
        a = summarize(self.data)["overall"]["arms"]["A"]["metrics"]
        self.assertEqual(a["offer_recall"]["positive"], 2)
        self.assertEqual(a["condition_wrong"]["positive"], 1)
        self.assertEqual(a["brand_correct"]["positive"], 4)

    def test_arbitration_and_strata(self):
        r = summarize(self.data)
        self.assertEqual(r["overall"]["arms"]["A"]["coder_field_disagreements"], 1)
        self.assertEqual(len(r["by_stratum"]), 4)
        self.assertEqual(r["by_stratum"]["stratum-4"]["arms"]["B"]["known"], 0)

    def test_three_arm_contrasts(self):
        self.assertEqual(set(summarize(self.data)["overall"]["possible_differences"]),
                         {"B_MINUS_A", "C_MINUS_A", "B_MINUS_C"})

    def test_policy_closed(self):
        r = summarize(self.data)
        self.assertEqual(r["status"], "SYNTHETIC_DESCRIPTIVE_ONLY")
        self.assertEqual(r["policy"]["human_experiment"], "NOT_EXECUTED")
        self.assertEqual(r["policy"]["commercial_effect"], "NOT_MEASURED")
        self.assertFalse(any(v for v in r["policy"].values() if type(v) is bool))
        self.assertEqual(r["decision"], "NO_PRODUCT_OR_HUMAN_EFFECT_CONCLUSION")

    def test_deterministic_digest_and_no_mutation(self):
        before = copy.deepcopy(self.data)
        self.assertEqual(summarize(self.data), summarize(self.data))
        self.assertEqual(before, self.data)
        self.assertEqual(len(summarize(self.data)["plan_sha256"]), 64)

    def test_actual_class_rejected(self):
        self.data["classification"] = "ACTUAL"
        self.error("synthetic E3 only")

    def test_release_field_rejected(self):
        self.data["release_authorized"] = True
        self.error("root fields")

    def test_duplicate_assignment(self):
        self.data["plan"]["strata"][1]["assignments"][0]["id"] = self.row()["id"]
        self.error("duplicate assignment")

    def test_missing_assignment_row(self):
        self.data["outcomes"].pop()
        self.error("explicit outcome")

    def test_duplicate_outcome(self):
        self.data["outcomes"].append(copy.deepcopy(self.row()))
        self.error("duplicate outcome")

    def test_unknown_outcome(self):
        self.row()["id"] = "S9999"
        self.error("unknown or duplicate")

    def test_stratum_imbalance(self):
        self.data["plan"]["strata"][0]["assignments"].pop()
        self.error("arm imbalance")

    def test_duplicate_cell(self):
        self.data["plan"]["strata"][1]["device"] = "HEADPHONES"
        self.error("duplicate scenario/device")

    def test_stimulus_revision_mismatch(self):
        self.row()["stimulus_revision"] = "wrong-r1"
        self.error("revision mismatch")

    def test_rubric_and_window_mismatch(self):
        for key in ("rubric_revision", "window_revision"):
            with self.subTest(key=key):
                original = self.row()[key]
                self.row()[key] = "changed"
                self.error("revision mismatch")
                self.row()[key] = original

    def test_same_scenario_different_stimuli_rejected(self):
        self.data["plan"]["strata"][1]["stimuli"]["A"] = "changed"
        self.error("scenario stimulus revision drift")

    def test_prompted_or_repeated_not_unaided(self):
        row = self.row()
        row["phase"] = "AIDED"
        self.error("unaided exposure")
        row["phase"] = "FREE_UNAIDED"
        row["exposure_count"] = 2
        self.error("exposure count")

    def test_unknown_exposure_known_outcome_rejected(self):
        self.row()["exposure_count"] = None
        self.error("unaided exposure")

    def test_bool_exposure_rejected(self):
        self.row()["exposure_count"] = True
        self.error("exposure count")

    def test_missing_cannot_have_scores(self):
        missing = next(r for r in self.data["outcomes"] if r["state"] == "MISSING")
        missing["ratings"] = copy.deepcopy(self.row()["ratings"])
        self.error("missing outcome")

    def test_rater_field_missing(self):
        del self.row()["ratings"]["R1"]["condition"]
        self.error("coder field coverage")

    def test_invalid_rater_label(self):
        self.row()["ratings"]["R1"]["brand"] = "MAYBE"
        self.error("invalid coder label")

    def test_missing_adjudication(self):
        self.row()["adjudication"] = {}
        self.error("exactly disagreements")

    def test_arbitration_cannot_override_agreement(self):
        self.row()["adjudication"]["brand"] = "WRONG"
        self.error("exactly disagreements")

    def test_primary_metric_not_changed(self):
        self.data["plan"]["primary_metric"] = "story_correct"
        self.error("study design drift")

    def test_no_personal_or_free_text_fields(self):
        self.row()["transcript"] = "not accepted"
        self.error("outcome fields")

    def test_duplicate_key(self):
        with self.assertRaisesRegex(ValueError, "duplicate JSON key"):
            json.loads('{"state":"KNOWN","state":"MISSING"}', object_pairs_hook=unique_keys)


if __name__ == "__main__":
    unittest.main()
