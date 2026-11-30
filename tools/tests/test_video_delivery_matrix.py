"""Synthetic declarations only; no real media or release claims."""
import copy
import json
import unittest
from pathlib import Path

from tools.video_delivery_matrix import declaration_sha256, report, unique_keys, validate

ROOT = Path(__file__).resolve().parents[2]


class VideoDeliveryMatrixTests(unittest.TestCase):
    def setUp(self):
        self.data = json.loads((ROOT / "tools/examples/video_delivery_matrix.synthetic.json").read_text())

    def error(self, phrase):
        self.assertTrue(any(phrase in item for item in validate(self.data)), validate(self.data))

    def test_valid_matrix_is_not_acceptance(self):
        result = report(self.data)
        self.assertEqual(result["status"], "PASS_DECLARED_MATRIX_ONLY")
        self.assertEqual(result["declared_deliveries"], 2)
        self.assertEqual(result["pending_review_references"], 2)
        for flag in ("media_bytes_verified", "rights_verified", "reviewer_authenticated", "release_authorized"):
            self.assertFalse(result[flag])

    def test_missing_variant(self):
        self.data["deliveries"].pop()
        self.error("missing delivery")

    def test_unrequested_variant(self):
        row = copy.deepcopy(self.data["deliveries"][0])
        row.update(id="extra", artifact_id="extra-video")
        self.data["deliveries"].append(row)
        self.error("unrequested delivery")

    def test_duplicate_requirement(self):
        self.data["requirements"].append(copy.deepcopy(self.data["requirements"][0]))
        self.error("duplicate requirement")

    def test_duplicate_delivery(self):
        self.data["deliveries"].append(copy.deepcopy(self.data["deliveries"][0]))
        self.error("duplicate delivery")

    def test_stale_revisions(self):
        for field in ("picture", "script", "audio", "graphics", "captions", "rights"):
            with self.subTest(field=field):
                before = self.data["deliveries"][0]["revisions"][field]
                self.data["deliveries"][0]["revisions"][field] = "stale-r1"
                self.error("differs from requirement: revisions")
                self.data["deliveries"][0]["revisions"][field] = before

    def test_profile_locale_dimensions_mismatch(self):
        for field, value in (("profile_revision", "wrong-r1"), ("locale", "en-US"),
                             ("width", 1080), ("height", 1920)):
            with self.subTest(field=field):
                before = self.data["deliveries"][0][field]
                self.data["deliveries"][0][field] = value
                self.error("differs from requirement: " + field)
                self.data["deliveries"][0][field] = before

    def test_invalid_duration_window(self):
        self.data["requirements"][0]["duration_min_ms"] = 40000
        self.error("invalid duration window")

    def test_duration_outside_window(self):
        self.data["deliveries"][0]["duration_ms"] = 29999
        self.error("outside duration window")

    def test_duration_boundaries_inclusive(self):
        self.data["deliveries"][0]["duration_ms"] = 30000
        self.assertEqual(validate(self.data), [])
        self.data["deliveries"][0]["duration_ms"] = 30200
        self.assertEqual(validate(self.data), [])

    def test_boolean_is_not_a_dimension(self):
        self.data["deliveries"][0]["width"] = True
        self.error("invalid dimensions")

    def test_separate_captions_missing(self):
        self.data["deliveries"][0]["caption_asset_id"] = None
        self.error("missing separate caption asset")

    def test_burned_captions_do_not_imply_sidecar(self):
        self.data["deliveries"][1]["caption_asset_id"] = "stray"
        self.error("unexpected separate caption asset")

    def test_caption_revision_mismatch(self):
        self.data["deliveries"][0]["revisions"]["captions"] = "NONE"
        self.error("caption revision inconsistent")

    def test_caption_reuse_requires_matching_context(self):
        for group in ("requirements", "deliveries"):
            self.data[group][1]["caption_mode"] = "SEPARATE"
        self.data["deliveries"][1]["caption_asset_id"] = self.data["deliveries"][0]["caption_asset_id"]
        self.error("incompatible context")

    def test_duplicate_video_artifact(self):
        self.data["deliveries"][1]["artifact_id"] = self.data["deliveries"][0]["artifact_id"]
        self.error("duplicate video artifact")

    def test_video_caption_collision(self):
        self.data["deliveries"][0]["caption_asset_id"] = self.data["deliveries"][1]["artifact_id"]
        self.error("identity collision")

    def test_review_reference_matches_declaration_not_media(self):
        row = self.data["deliveries"][0]
        row["review"] = {"record_id": "review-demo", "declaration_sha256": declaration_sha256(row)}
        self.assertEqual(validate(self.data), [])
        result = report(self.data)
        self.assertEqual(result["review_references"], 1)
        self.assertFalse(result["reviewer_authenticated"])
        self.assertFalse(result["release_authorized"])

    def test_stale_review_on_changed_declaration(self):
        row = self.data["deliveries"][0]
        row["review"] = {"record_id": "review-demo", "declaration_sha256": declaration_sha256(row)}
        row["duration_ms"] = 30050  # still within profile; old reference must fail
        self.error("stale or invalid review reference")

    def test_rights_record_not_permission(self):
        self.data["deliveries"][0]["revisions"]["rights"] = "NONE"
        self.error("picture and rights record required")

    def test_fake_release_fields_are_rejected(self):
        self.data["release_authorized"] = True
        self.error("invalid matrix or release scope")

    def test_duplicate_json_keys(self):
        with self.assertRaisesRegex(ValueError, "duplicate JSON key"):
            json.loads('{"scope":"DECLARATIONS_ONLY","scope":"RELEASED"}', object_pairs_hook=unique_keys)

    def test_wrong_schema_and_bad_row(self):
        self.data["deliveries"][0] = {}
        self.error("field set")
        self.data["schema"] = "other"
        self.error("invalid matrix")


if __name__ == "__main__":
    unittest.main()
