"""Synthetic review-planning tests, not evaluation of actual dubbing."""
import copy
import json
import unittest
from pathlib import Path

from tools.avt_revision_impact import InputError, compare, unique_keys

FIXTURE = Path(__file__).resolve().parents[1] / "examples/avt_cue_sheet.synthetic.json"


class RevisionImpactTests(unittest.TestCase):
    def setUp(self):
        self.old = json.loads(FIXTURE.read_text(encoding="utf-8"))
        for c in self.old["cues"]:
            c["approval_status"] = "APPROVED"
            c["approved_script_revision"] = self.old["script_revision"]
        self.new = copy.deepcopy(self.old)

    def revise_script(self):
        self.new["script_revision"] = "script-v2"
        for c in self.new["cues"]:
            c["approved_script_revision"] = self.new["script_revision"]

    def row(self, result, cue_id="SC01_L001"):
        return next(r for r in result["rows"] if r["cue_id"] == cue_id)

    def test_identical_not_release(self):
        r = compare(self.old, self.new)
        self.assertEqual(r["status"], "NO_MODELED_CHANGES")
        self.assertEqual(r["cues_requiring_review"], 0)
        self.assertFalse(r["media_verified"])
        self.assertFalse(r["rights_verified"])
        self.assertFalse(r["approval_evidence_verified"])
        self.assertFalse(r["translation_verified"])
        self.assertEqual(r["production_release"], "NOT_AUTHORIZED")
        self.assertTrue(all(not row["recording_reuse_verified"] for row in r["rows"]))

    def test_pending_text_even_without_edit(self):
        self.old["cues"][0].update(approval_status="DRAFT", approved_script_revision=None)
        self.new = copy.deepcopy(self.old)
        r = compare(self.old, self.new)
        self.assertEqual(r["status"], "REVIEW_REQUIRED")
        self.assertIn("APPROVAL_EVIDENCE", self.row(r)["required_reviews"])

    def test_source_change_even_if_target_same(self):
        self.revise_script()
        self.new["cues"][0]["source_text"] = "Welcome to our large planet."
        r = compare(self.old, self.new)
        self.assertIn("SOURCE_CHANGED", self.row(r)["reasons"])
        self.assertIn("LANGUAGE", self.row(r)["required_reviews"])
        self.assertIn("ASSESS_RERECORD", self.row(r)["required_reviews"])

    def test_target_change_rechecks_recording(self):
        self.revise_script()
        self.new["cues"][0]["target_text"] = "Привет!"
        r = compare(self.old, self.new)
        self.assertIn("TARGET_CHANGED", self.row(r)["reasons"])
        self.assertIn("SPOKEN_TEXT", self.row(r)["required_reviews"])

    def test_script_only_rechecks_approval(self):
        self.revise_script()
        r = compare(self.old, self.new)
        self.assertEqual(r["cues_requiring_review"], 3)
        self.assertEqual(self.row(r)["required_reviews"], ["APPROVAL_EVIDENCE"])

    def test_changed_text_same_version_is_conflict(self):
        self.new["cues"][0]["target_text"] = "Привет!"
        r = compare(self.old, self.new)
        self.assertEqual(r["status"], "HOLD_REVISION_CONFLICT")
        self.assertIn("SC01_L001:CONTENT_CHANGED_WITH_SAME_SCRIPT_REVISION", r["conflicts"])

    def test_speaker_change(self):
        self.revise_script()
        self.new["cues"][0]["speaker_id"] = "roleB"
        self.assertIn("CASTING_RECORDING", self.row(compare(self.old, self.new))["required_reviews"])

    def test_timing_change_without_text_change(self):
        self.new["cues"][0]["end_ms"] -= 50
        r = compare(self.old, self.new)
        self.assertIn("TIMING_CHANGED", self.row(r)["reasons"])
        self.assertIn("TIMING", self.row(r)["required_reviews"])

    def test_picture_change_rechecks_all_even_equal_times(self):
        self.new["video_revision"] = "picture-lock-v2"
        r = compare(self.old, self.new)
        self.assertEqual(r["cues_requiring_review"], 3)
        self.assertTrue(all("VISUAL_CONTEXT" in x["required_reviews"] for x in r["rows"]))

    def test_duration_change_same_picture_conflict(self):
        self.new["video_duration_ms"] += 500
        self.assertIn("DURATION_CHANGED_WITH_SAME_PICTURE_REVISION",
                      compare(self.old, self.new)["conflicts"])

    def test_added_removed_and_unchanged_ids_partition(self):
        self.revise_script()
        self.new["cues"][0]["cue_id"] = "SC01_L004"
        r = compare(self.old, self.new)
        self.assertEqual(r["old_cue_count"], 3)
        self.assertEqual(r["new_cue_count"], 3)
        self.assertEqual(r["union_cue_count"], 4)
        self.assertEqual(self.row(r)["reasons"], ["REMOVED"])
        self.assertIn("ADDED", self.row(r, "SC01_L004")["reasons"])

    def test_changed_cue_set_without_revision_is_conflict(self):
        self.new["cues"].pop()
        self.assertIn("CUE_SET_CHANGED_WITH_SAME_SCRIPT_REVISION",
                      compare(self.old, self.new)["conflicts"])

    def test_approval_metadata_not_approval_proof(self):
        self.new["cues"][0].update(approval_status="NEEDS_REVIEW", approved_script_revision=None)
        r = compare(self.old, self.new)
        self.assertIn("APPROVAL_METADATA_CHANGED", self.row(r)["reasons"])
        self.assertFalse(r["approval_evidence_verified"])

    def test_unknown_cue_metadata_change(self):
        self.new["cues"][0]["context_id"] = "new-context"
        self.assertIn("CONTEXT_REVIEW", self.row(compare(self.old, self.new))["required_reviews"])

    def test_unknown_project_metadata_change(self):
        self.new["mix_revision"] = "mix-v2"
        self.assertEqual(compare(self.old, self.new)["cues_requiring_review"], 3)

    def test_other_project_rejected(self):
        self.new["project_id"] = "other-project"
        with self.assertRaises(InputError):
            compare(self.old, self.new)

    def test_other_locale_rejected(self):
        self.new["locale"] = "en-US"
        with self.assertRaises(InputError):
            compare(self.old, self.new)

    def test_duplicate_cue_rejected_by_existing_linter(self):
        self.new["cues"].insert(1, copy.deepcopy(self.new["cues"][0]))
        with self.assertRaises(InputError):
            compare(self.old, self.new)

    def test_stale_approval_rejected(self):
        self.new["script_revision"] = "script-v2"
        with self.assertRaises(InputError):
            compare(self.old, self.new)

    def test_out_of_bounds_rejected(self):
        self.new["cues"][-1]["end_ms"] = 20000
        with self.assertRaises(InputError):
            compare(self.old, self.new)

    def test_valid_overlap_remains_valid(self):
        self.assertGreater(self.new["cues"][1]["end_ms"], self.new["cues"][2]["start_ms"])
        self.assertEqual(compare(self.old, self.new)["status"], "NO_MODELED_CHANGES")

    def test_malformed_status_rejected(self):
        self.new["cues"][0]["approval_status"] = []
        with self.assertRaises(InputError):
            compare(self.old, self.new)

    def test_duplicate_json_keys_rejected(self):
        with self.assertRaises(InputError):
            json.loads('{"cue_id":"a","cue_id":"b"}', object_pairs_hook=unique_keys)

    def test_no_dialogue_in_result(self):
        self.new["cues"][0]["target_text"] = "PRIVATE_EXAMPLE_TEXT"
        self.assertNotIn("PRIVATE_EXAMPLE_TEXT", json.dumps(compare(self.old, self.new)))

    def test_no_mutation(self):
        before = copy.deepcopy(self.new)
        compare(self.old, self.new)
        self.assertEqual(self.new, before)


if __name__ == "__main__":
    unittest.main()
