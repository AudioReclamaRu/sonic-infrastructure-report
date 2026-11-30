import json
from pathlib import Path
import subprocess
import sys
import unittest


SCRIPT = Path(__file__).resolve().parents[1] / "music_motif_compare.py"
REFERENCE = {"pitches": [61, 65, 63, 63], "onsets": [120, 600, 840, 1560]}


class MotifComparisonTests(unittest.TestCase):
    def compare(self, variant, reference=REFERENCE):
        result = self.run_cli({"reference": reference, "variant": variant})
        self.assertEqual(result.returncode, 0, result.stderr)
        return json.loads(result.stdout)

    def run_cli(self, value):
        return subprocess.run(
            [sys.executable, str(SCRIPT)],
            input=json.dumps(value), text=True, capture_output=True, check=False,
        )

    def test_transposition_tempo_and_origin_leave_structure_intact(self):
        report = self.compare({"pitches": [66, 70, 68, 68], "onsets": [10, 330, 490, 970]})
        self.assertEqual(report["reference"]["pitch_intervals"], [4, -2, 0])
        self.assertEqual(report["reference"]["onset_gap_proportions"], ["1/3", "1/6", "1/2"])
        self.assertTrue(all(report["matches"].values()))
        self.assertEqual(report["transposition_semitones"], 5)
        self.assertEqual(report["onset_span_ratio"], "2/3")
        self.assertEqual(report["analysis"], "symbolic_structure_only")

    def test_pitch_control_preserves_contour_and_rhythm_but_changes_intervals(self):
        report = self.compare({"pitches": [61, 66, 64, 64], "onsets": REFERENCE["onsets"]})
        self.assertEqual(report["reference"]["pitch_contour"], [1, -1, 0])
        self.assertTrue(report["matches"]["pitch_contour"])
        self.assertTrue(report["matches"]["onset_gap_proportions"])
        self.assertFalse(report["matches"]["pitch_intervals"])
        self.assertIsNone(report["transposition_semitones"])

    def test_rhythm_control_distinguishes_contour_from_exact_proportions(self):
        report = self.compare({"pitches": REFERENCE["pitches"], "onsets": [0, 480, 672, 1440]})
        self.assertEqual(report["reference"]["onset_gap_contour"], [-1, 1])
        self.assertTrue(report["matches"]["onset_gap_contour"])
        self.assertTrue(report["matches"]["pitch_intervals"])
        self.assertFalse(report["matches"]["onset_gap_proportions"])
        self.assertIsNone(report["onset_span_ratio"])

    def test_rhythm_reordering_changes_contour_at_fixed_span(self):
        report = self.compare({"pitches": REFERENCE["pitches"], "onsets": [0, 240, 960, 1440]})
        self.assertFalse(report["matches"]["onset_gap_proportions"])
        self.assertFalse(report["matches"]["onset_gap_contour"])
        self.assertEqual(report["transposition_semitones"], 0)

    def test_equal_onset_gaps_have_zero_contour(self):
        variant = {"pitches": [64, 64, 64], "onsets": [30, 50, 70]}
        report = self.compare(variant, variant)
        self.assertEqual(report["variant"]["onset_gap_contour"], [0])
        self.assertEqual(report["variant"]["onset_gap_proportions"], ["1/2", "1/2"])
        self.assertEqual(report["onset_span_ratio"], "1")

    def test_truncation_compares_whole_motif(self):
        report = self.compare({"pitches": [61, 65, 63], "onsets": [120, 600, 840]})
        self.assertFalse(any(report["matches"].values()))

    def test_rejects_invalid_motifs_without_partial_report(self):
        for variant in (
            {"pitches": [60, 61], "onsets": [0, 1]},
            {"pitches": [60, 61, 62], "onsets": [0, 1]},
            {"pitches": [60, 61, 62], "onsets": [0, 1, 1]},
            {"pitches": [60, 61, 62], "onsets": [0, 2, 1]},
            {"pitches": [60, 61, 62], "onsets": [-1, 1, 2]},
            {"pitches": [60, False, 62], "onsets": [0, 1, 2]},
            {"pitches": [60, 61.0, 62], "onsets": [0, 1, 2]},
            {"pitches": [60, 61, 128], "onsets": [0, 1, 2]},
            {"pitches": [60, 61, 62], "onsets": [0, True, 2]},
            {"pitches": [60, 61, 62], "onsets": [0, 1, 2], "audio": "example.wav"},
        ):
            with self.subTest(variant=variant):
                result = self.run_cli({"reference": REFERENCE, "variant": variant})
                self.assertEqual(result.returncode, 2)
                self.assertEqual(result.stdout, "")
                self.assertIn("variant", result.stderr)

    def test_rejects_missing_and_unknown_top_level_keys(self):
        for value in (None, {}, {"reference": REFERENCE, "candidate": REFERENCE}):
            with self.subTest(value=value):
                result = self.run_cli(value)
                self.assertEqual(result.returncode, 2)
                self.assertIn("reference and variant", result.stderr)

    def test_rejects_malformed_json(self):
        result = subprocess.run(
            [sys.executable, str(SCRIPT)],
            input="{", text=True, capture_output=True, check=False,
        )
        self.assertEqual(result.returncode, 2)
        self.assertIn("JSON", result.stderr)


if __name__ == "__main__":
    unittest.main()
