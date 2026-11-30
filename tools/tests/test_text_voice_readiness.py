import copy
import json
import unittest
from pathlib import Path
from tools.text_voice_readiness import evaluate, STAGES

ROOT = Path(__file__).resolve().parents[2]

class TextVoiceReadinessTests(unittest.TestCase):
    def setUp(self):
        self.data = json.loads((ROOT / "tools/examples/text_voice_readiness.synthetic.json").read_text(encoding="utf-8"))
    def complete(self):
        for target in self.data["targets"]:
            for row in target["checks"]:
                row.update(status="REVIEWED_OK", reviewer_role="DEMO_REVIEWER",
                           evidence_refs=["DEMO-REF"], next_action=None)
    def test_demo_holds(self):
        out = evaluate(self.data)
        self.assertEqual(out["status"], "HOLD_UNRESOLVED")
        self.assertEqual([len(x["open_stages"]) for x in out["locales"]], [6, 6])
        self.assertEqual(out["recording_release"], "NOT_AUTHORIZED")
    def test_complete_demo_never_promoted(self):
        self.complete()
        self.assertEqual(evaluate(self.data)["status"], "DEMO_ONLY")
    def test_reported_complete_is_declaration_only(self):
        self.complete()
        self.data["data_origin"] = "USER_REPORTED"
        out = evaluate(self.data)
        self.assertEqual(out["status"], "DECLARED_REVIEW_COMPLETE")
        for key in ("evidence_inspected", "linguistic_review_performed", "actual_timing_measured"):
            self.assertFalse(out[key])
        self.assertEqual(out["production_release"], "NOT_AUTHORIZED")
    def test_missing_stage_rejected(self):
        self.data["targets"][0]["checks"].pop()
        with self.assertRaisesRegex(ValueError, "missing pre-recording"):
            evaluate(self.data)
    def test_duplicate_stage_rejected(self):
        self.data["targets"][0]["checks"].append(copy.deepcopy(self.data["targets"][0]["checks"][0]))
        with self.assertRaisesRegex(ValueError, "duplicate stage"):
            evaluate(self.data)
    def test_duplicate_locale_rejected(self):
        self.data["targets"].append(copy.deepcopy(self.data["targets"][0]))
        with self.assertRaisesRegex(ValueError, "duplicate locale"):
            evaluate(self.data)
    def test_stale_source_rejected(self):
        self.data["source_revision"] = "SRC-2"
        with self.assertRaisesRegex(ValueError, "stale review"):
            evaluate(self.data)
    def test_stale_spoken_rejected(self):
        self.data["targets"][0]["spoken_revision"] = "SPK-2"
        with self.assertRaisesRegex(ValueError, "stale review"):
            evaluate(self.data)
    def test_review_without_evidence_rejected(self):
        self.data["targets"][0]["checks"][0]["evidence_refs"] = []
        with self.assertRaisesRegex(ValueError, "requires reviewer and evidence"):
            evaluate(self.data)
    def test_open_without_action_rejected(self):
        self.data["targets"][0]["checks"][1]["next_action"] = None
        with self.assertRaisesRegex(ValueError, "requires next action"):
            evaluate(self.data)
    def test_no_fake_approval_field(self):
        self.data["release"] = True
        with self.assertRaisesRegex(ValueError, "unexpected fields"):
            evaluate(self.data)
    def test_existing_stage_coverage(self):
        checks = json.loads((ROOT / "knowledge/TRANSLATION_LOCALIZATION_QUALITY_GATES.v2.json").read_text(encoding="utf-8"))["checks"]
        self.assertEqual({s: sum(c["stage"] == s for c in checks) for s in STAGES},
                         {s: 5 for s in STAGES})

if __name__ == "__main__":
    unittest.main()
