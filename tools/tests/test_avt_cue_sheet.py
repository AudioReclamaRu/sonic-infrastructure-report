"""Synthetic tests for the AVT cue-sheet linter. No user media involved."""
from __future__ import annotations

import copy
import json
import unittest

from tools.avt_cue_sheet_lint import validate
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
FIXTURE = ROOT / "tools/examples/avt_cue_sheet.synthetic.json"


class TestAvtCueSheet(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.good = json.loads(FIXTURE.read_text(encoding="utf-8"))

    def setUp(self):
        self.data = copy.deepcopy(self.good)

    def errors(self):
        return validate(self.data)

    def test_valid_synthetic_sheet(self):
        self.assertEqual(self.errors(), [])

    def test_overlap_allowed(self):
        self.assertLess(self.data["cues"][2]["start_ms"],self.data["cues"][1]["end_ms"])
        self.assertEqual(self.errors(), [])

    def test_wrong_schema(self):
        self.data["schema"]="none"
        self.assertTrue(any("invalid schema" in s for s in self.errors()))

    def test_missing_locale(self):
        self.data["locale"]=""
        self.assertTrue(any("locale" in s for s in self.errors()))

    def test_zero_duration(self):
        self.data["video_duration_ms"]=0
        self.assertTrue(any("video_duration_ms" in s for s in self.errors()))

    def test_bool_time_not_integer(self):
        self.data["cues"][0]["start_ms"]=False
        self.assertTrue(any("invalid time interval" in s for s in self.errors()))

    def test_negative_start(self):
        self.data["cues"][0]["start_ms"]=-1
        self.assertTrue(any("invalid time interval" in s for s in self.errors()))

    def test_end_before_start(self):
        self.data["cues"][0]["end_ms"]=599
        self.assertTrue(any("invalid time interval" in s for s in self.errors()))

    def test_end_after_video(self):
        self.data["cues"][0]["end_ms"]=13000
        self.assertTrue(any("after video" in s for s in self.errors()))

    def test_duplicate_cue_id(self):
        self.data["cues"][1]["cue_id"]=self.data["cues"][0]["cue_id"]
        self.assertTrue(any("duplicate cue_id" in s for s in self.errors()))

    def test_wrong_order_of_start(self):
        self.data["cues"][1]["start_ms"]=100
        self.assertTrue(any("nondecreasing" in s for s in self.errors()))

    def test_missing_target_text(self):
        self.data["cues"][0]["target_text"]=""
        self.assertTrue(any("missing target_text" in s for s in self.errors()))

    def test_approval_wrong_script_version(self):
        self.data["cues"][0]["approved_script_revision"]="old"
        self.assertTrue(any("approved text revision" in s for s in self.errors()))

    def test_draft_with_approval_reference(self):
        self.data["cues"][1]["approved_script_revision"]="script-v1"
        self.assertTrue(any("unapproved cue" in s for s in self.errors()))

    def test_unknown_approval_status(self):
        self.data["cues"][1]["approval_status"]="PUBLISHED"
        self.assertTrue(any("invalid approval_status" in s for s in self.errors()))

    def test_missing_cue(self):
        self.data["cues"]=[]
        self.assertTrue(any("nonempty array" in s for s in self.errors()))



class TestAvSyncAnchors(unittest.TestCase):
    def setUp(self):
        from tools.av_sync_anchor_check import evaluate
        self.evaluate = evaluate
        self.data = json.loads((ROOT / "tools/examples/av_sync_anchor.synthetic.json").read_text(encoding="utf-8"))

    def test_exact_rate_mismatch(self):
        r = self.evaluate(self.data)
        self.assertEqual(r["verdict"], "OUTSIDE_LIMITS")
        self.assertEqual([x["residual_us"] for x in r["rows"]], [[0, 1], [-300000, 1], [-600000, 1]])
        self.assertEqual(r["rows"][2]["change_from_first_us"], [-600000, 1])

    def set_matching(self):
        for a in self.data["anchors"]:
            a["audio_tick"] = a["picture_tick"] * 2002

    def test_exact_match_not_release(self):
        self.set_matching()
        r = self.evaluate(self.data)
        self.assertEqual(r["verdict"], "ANCHORS_WITHIN_LIMITS")
        self.assertFalse(r["release_authorized"])
        self.assertFalse(r["media_playback_verified"])

    def test_fixed_offset_vs_drift(self):
        self.set_matching()
        for a in self.data["anchors"]:
            a["audio_tick"] += 4800
        r = self.evaluate(self.data)
        self.assertEqual([x["residual_us"] for x in r["rows"]], [[100000, 1]] * 3)
        self.assertEqual(r["rows"][2]["change_from_first_us"], [0, 1])

    def test_midpoint_failure_with_matching_endpoints(self):
        self.set_matching()
        self.data["anchors"][1]["audio_tick"] += 4800
        r = self.evaluate(self.data)
        self.assertEqual([x["status"] for x in r["rows"]], ["WITHIN", "OUTSIDE", "WITHIN"])

    def test_uncertainty_at_boundary(self):
        self.set_matching()
        a = self.data["anchors"][1]
        a["audio_tick"] += 1920
        a["uncertainty_us"] = 1
        self.assertEqual(self.evaluate(self.data)["verdict"], "HOLD")

    def test_inclusive_boundary(self):
        self.set_matching()
        self.data["anchors"][1]["audio_tick"] += 1920
        self.assertEqual(self.evaluate(self.data)["verdict"], "ANCHORS_WITHIN_LIMITS")

    def test_expected_nonzero(self):
        self.set_matching()
        for a in self.data["anchors"]:
            a["audio_tick"] += 4800
            a["expected_offset_us"] = 100000
        self.assertEqual(self.evaluate(self.data)["verdict"], "ANCHORS_WITHIN_LIMITS")

    def test_origin_unknown(self):
        self.data["common_origin_confirmed"] = False
        r = self.evaluate(self.data)
        self.assertEqual(r["verdict"], "HOLD")
        self.assertNotIn("residual_us", r["rows"][0])

    def test_missing_anchor(self):
        self.set_matching()
        del self.data["anchors"][1]
        self.assertEqual(self.evaluate(self.data)["rows"][1]["status"], "HOLD_MISSING")
        self.assertEqual(self.evaluate(self.data)["verdict"], "HOLD")

    def test_duplicate_anchor(self):
        self.data["anchors"].append(copy.deepcopy(self.data["anchors"][0]))
        with self.assertRaises(ValueError):
            self.evaluate(self.data)

    def test_boolean_tick_invalid(self):
        self.data["anchors"][0]["audio_tick"] = False
        with self.assertRaises(ValueError):
            self.evaluate(self.data)

    def test_zero_timebase_invalid(self):
        self.data["picture_time_base"] = [1, 0]
        with self.assertRaises(ValueError):
            self.evaluate(self.data)

    def test_fractional_microsecond_exact(self):
        self.set_matching()
        self.data["anchors"][1]["audio_tick"] += 1
        self.assertEqual(self.evaluate(self.data)["rows"][1]["residual_us"], [125, 6])

    def test_negative_ticks_common_origin(self):
        self.set_matching()
        for a in self.data["anchors"]:
            a["picture_tick"] -= 24000
            a["audio_tick"] -= 24000 * 2002
        self.assertEqual(self.evaluate(self.data)["verdict"], "ANCHORS_WITHIN_LIMITS")

    def test_order_invalid(self):
        self.set_matching()
        self.data["required_anchor_ids"] = ["end", "middle", "start"]
        with self.assertRaises(ValueError):
            self.evaluate(self.data)

    def test_missing_first_no_change_claim(self):
        self.set_matching()
        del self.data["anchors"][0]
        r = self.evaluate(self.data)
        self.assertNotIn("change_from_first_us", r["rows"][1])
        self.assertEqual(r["verdict"], "HOLD")



if __name__=="__main__":
    unittest.main()
