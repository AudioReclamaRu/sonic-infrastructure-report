import copy
import json
import unittest
from pathlib import Path

from tools.psy_e5_status_analysis import summarize, validate, unique_keys

ROOT = Path(__file__).resolve().parents[2]


class E5StatusAnalysisTests(unittest.TestCase):
    def setUp(self):
        self.data = json.loads((ROOT / "tools/examples/psy_e5_status.synthetic.json").read_text())

    def p(self, i=0):
        return self.data["participants"][i]

    def error(self, pattern):
        with self.assertRaisesRegex(ValueError, pattern):
            summarize(self.data)

    def test_synthetic_tradeoff(self):
        result = summarize(self.data)
        p = result["overall"]
        self.assertEqual(p["assigned"], 8)
        self.assertEqual(p["complete_pairs"], 7)
        self.assertEqual(p["stopped"], 1)
        self.assertEqual(p["conditions"]["A"]["correct"], 14)
        self.assertEqual(p["conditions"]["B"]["correct"], 19)
        self.assertAlmostEqual(p["delta_B_minus_A"]["mean_participant_correct_rate"], 5/21)
        self.assertEqual(p["delta_B_minus_A"]["mean_comfort"], 1)
        self.assertEqual(result["status_regressions"], ["ERROR"])
        self.assertTrue(result["false_emergency_increase"])
        self.assertAlmostEqual(p["status_correct_rate_deltas"]["ERROR"], -2/7)
        self.assertEqual(result["observed_trials_all"], 46)
        self.assertEqual(result["observed_trials_stopped"], 4)

    def test_closed_policy(self):
        r = summarize(self.data)
        self.assertEqual(r["status"], "SYNTHETIC_DESCRIPTIVE_ONLY")
        self.assertEqual(r["policy"]["human_experiment"], "NOT_EXECUTED")
        self.assertFalse(any(v for k, v in r["policy"].items() if k != "human_experiment"))
        self.assertEqual(r["decision"], "NO_PRODUCT_OR_HUMAN_EFFECT_CONCLUSION")

    def test_device_order_strata(self):
        r = summarize(self.data)
        self.assertEqual(r["by_device"]["HEADPHONES"]["complete_pairs"], 4)
        self.assertEqual(r["by_device"]["SPEAKER"]["complete_pairs"], 3)
        self.assertEqual(r["by_device_and_order"]["SPEAKER"]["BA"]["stopped"], 1)
        self.assertEqual(r["by_order"]["BA"]["assigned"], 4)
        self.assertTrue(r["missingness_warning"])

    def test_unknown_not_missing(self):
        p = summarize(self.data)["overall"]["conditions"]["A"]
        self.assertEqual(p["unknown"], 7)
        self.assertEqual(p["trials"], 21)

    def test_no_completed_pairs(self):
        for p in self.data["participants"]:
            p.update(state="STOPPED", blocks=[])
        r = summarize(self.data)
        self.assertIsNone(r["overall"]["delta_B_minus_A"]["mean_participant_correct_rate"])
        self.assertIsNone(r["overall"]["conditions"]["A"]["mean_comfort"])
        self.assertEqual(r["overall"]["stopped"], 8)

    def test_stopped_before_rating(self):
        p = self.p()
        p["state"] = "STOPPED"
        p["blocks"][1]["comfort"] = None
        self.assertEqual(summarize(self.data)["overall"]["complete_pairs"], 6)

    def test_reject_actual_data(self):
        self.data["classification"] = "ACTUAL"
        self.error("synthetic E5 only")

    def test_reject_release_field(self):
        self.data["release_authorized"] = True
        self.error("matrix fields")

    def test_duplicate_participant(self):
        self.p(1)["id"] = self.p()["id"]
        self.error("ID invalid or duplicate")

    def test_identity_data_rejected(self):
        self.p()["name"] = "not-allowed"
        self.error("participant fields")

    def test_bad_order(self):
        self.p()["blocks"].reverse()
        self.error("block order")

    def test_assignment_imbalance(self):
        self.data["participants"].pop()
        self.error("planned AB/BA balance")

    def test_duplicate_status(self):
        rows = self.p()["blocks"][0]["trials"]
        rows[1]["expected"] = rows[0]["expected"]
        self.error("duplicate or invalid expected")

    def test_invalid_response(self):
        self.p()["blocks"][0]["trials"][0]["response"] = None
        self.error("invalid response")

    def test_emergency_flag_strict(self):
        self.p()["blocks"][0]["trials"][0]["perceived_emergency"] = 1
        self.error("emergency response")

    def test_latency_units(self):
        self.p()["blocks"][0]["trials"][0]["latency_ms"] = 0
        self.error("latency")

    def test_negative_replays(self):
        self.p()["blocks"][0]["trials"][0]["replays"] = -1
        self.error("replay count")

    def test_comfort_bounds_and_boolean(self):
        for bad in (0, 8, True):
            with self.subTest(bad=bad):
                self.p()["blocks"][0]["comfort"] = bad
                self.error("comfort invalid")

    def test_partial_block_cannot_be_followed_by_full_block(self):
        p = self.p()
        p["state"] = "STOPPED"
        p["blocks"][0]["trials"].pop()
        p["blocks"][0]["comfort"] = None
        self.error("partial block must be final")

    def test_stopped_cannot_claim_two_completed_blocks(self):
        self.p()["state"] = "STOPPED"
        self.error("completion state mismatch")

    def test_completed_cannot_omit_block(self):
        self.p()["blocks"].pop()
        self.error("completion state mismatch")

    def test_duplicate_json_key(self):
        with self.assertRaisesRegex(ValueError, "duplicate JSON key"):
            json.loads('{"classification":"SYNTHETIC_ONLY","classification":"ACTUAL"}',
                       object_pairs_hook=unique_keys)


if __name__ == "__main__":
    unittest.main()
