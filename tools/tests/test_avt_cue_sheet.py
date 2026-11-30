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


if __name__=="__main__":
    unittest.main()
