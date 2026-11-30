import copy
import json
import unittest

from tools.voice_direction_review import binding, example, summarize, unique_keys


class VoiceDirectionReviewTests(unittest.TestCase):
    def setUp(self):
        self.data = example()

    def error(self, pattern):
        with self.assertRaisesRegex(ValueError, pattern):
            summarize(self.data)

    def test_artistic_rating_does_not_compensate_semantic_defect(self):
        r = summarize(self.data)
        self.assertEqual(r["variants"]["A"]["state"], "ELIGIBLE_FOR_HUMAN_REVIEW_ONLY")
        self.assertEqual(r["variants"]["B"]["state"], "BLOCKED_DECLARED_DEFECT")
        self.assertEqual(r["variants"]["B"]["blocked_segments"], ["segment-2"])
        b = r["segments"]["segment-2"]["B"]
        self.assertEqual(b["defects"], ["semantic_accuracy", "focus"])
        self.assertEqual(b["ratings"], {"naturalness": 7, "expressive_fit": 7})
        self.assertIsNone(r["selected_variant"])

    def test_missing_take_is_not_silently_excluded(self):
        self.data["takes"].pop(0)
        r = summarize(self.data)
        self.assertEqual(r["variants"]["A"]["state"], "HOLD_INCOMPLETE")
        self.assertEqual(r["variants"]["A"]["required_segments"], 2)
        self.assertEqual(r["segments"]["segment-1"]["A"]["state"], "HOLD_MISSING_TAKE")

    def test_missing_review_holds(self):
        self.data["takes"][0]["review"] = None
        self.assertEqual(summarize(self.data)["variants"]["A"]["state"], "HOLD_INCOMPLETE")

    def test_unknown_focus_holds(self):
        self.data["takes"][0]["review"]["focus_observed"] = None
        r = summarize(self.data)
        self.assertIn("focus", r["segments"]["segment-1"]["A"]["pending"])

    def test_missing_artistic_rating_holds(self):
        self.data["takes"][0]["review"]["naturalness"] = None
        self.assertEqual(summarize(self.data)["variants"]["A"]["state"], "HOLD_INCOMPLETE")

    def test_critical_hold_holds(self):
        self.data["takes"][0]["review"]["pronunciation"] = "HOLD"
        self.assertEqual(summarize(self.data)["variants"]["A"]["state"], "HOLD_INCOMPLETE")

    def test_critical_defect_precedes_pending(self):
        t = self.data["takes"][3]
        t["review"]["naturalness"] = None
        r = summarize(self.data)["variants"]["B"]
        self.assertEqual(r["state"], "BLOCKED_DECLARED_DEFECT")
        self.assertEqual(r["pending_segments"], ["segment-2"])

    def test_comparison_controls_cannot_change(self):
        for key in ("performer_code", "locale", "script_revision", "context_revision",
                    "capture_profile"):
            with self.subTest(key=key):
                t = self.data["takes"][0]
                old = t[key]
                t[key] = "changed"
                self.error("comparison conditions differ")
                t[key] = old

    def test_changed_take_revision_invalidates_review(self):
        self.data["takes"][0]["revision"] = "r2"
        self.error("stale review binding")

    def test_changed_rubric_invalidates_review(self):
        self.data["plan"]["rubric_revision"] = "rubric-r2"
        self.error("stale review binding")

    def test_changed_focus_target_invalidates_review(self):
        self.data["plan"]["segments"][0]["focus_target"] = "changed"
        self.error("stale review binding")

    def test_changed_context_even_when_metadata_matches(self):
        self.data["plan"]["segments"][0]["context_revision"] = "scene-r2"
        for t in self.data["takes"][:2]:
            t["context_revision"] = "scene-r2"
        self.error("stale review binding")

    def test_distinct_direction_revision_required(self):
        self.data["plan"]["direction_revisions"]["B"] = "neutral-r1"
        self.error("distinct directions required")

    def test_wrong_direction_revision(self):
        self.data["takes"][0]["direction_revision"] = "wrong"
        self.error("direction revision mismatch")

    def test_duplicate_take(self):
        self.data["takes"].append(copy.deepcopy(self.data["takes"][0]))
        self.error("duplicate take")

    def test_unknown_segment(self):
        self.data["takes"][0]["segment_id"] = "not-in-plan"
        self.error("unknown segment")

    def test_invalid_rating(self):
        for v in (0, 8, True, 4.5):
            with self.subTest(v=v):
                self.data["takes"][0]["review"]["naturalness"] = v
                self.error("rating must")

    def test_bad_critical_status(self):
        self.data["takes"][0]["review"]["pronunciation"] = "GOOD"
        self.error("critical status invalid")

    def test_actual_records_rejected(self):
        self.data["classification"] = "ACTUAL"
        self.error("synthetic only")

    def test_extra_personal_field_rejected(self):
        self.data["takes"][0]["name"] = "not-allowed"
        self.error("take fields")

    def test_release_flag_rejected(self):
        self.data["release_authorized"] = True
        self.error("root fields")

    def test_rebound_review_can_be_compared_not_released(self):
        t = self.data["takes"][0]
        t["revision"] = "r2"
        t["review"]["declaration_sha256"] = binding(
            t, self.data["plan"]["segments"][0], self.data["plan"]["rubric_revision"])
        r = summarize(self.data)
        self.assertEqual(r["variants"]["A"]["state"], "ELIGIBLE_FOR_HUMAN_REVIEW_ONLY")
        self.assertEqual(r["policy"]["production_release"], "NOT_AUTHORIZED")
        self.assertFalse(r["policy"]["actual_audio_verified"])
        self.assertFalse(r["policy"]["reviewer_authenticated"])
        self.assertIsNone(r["selected_variant"])

    def test_no_mutation_and_deterministic(self):
        before = copy.deepcopy(self.data)
        self.assertEqual(summarize(self.data), summarize(self.data))
        self.assertEqual(self.data, before)

    def test_duplicate_json_key(self):
        with self.assertRaisesRegex(ValueError, "duplicate JSON key"):
            json.loads('{"classification":"SYNTHETIC_ONLY","classification":"ACTUAL"}',
                       object_pairs_hook=unique_keys)


if __name__ == "__main__":
    unittest.main()
