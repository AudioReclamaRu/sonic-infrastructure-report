import copy
import json
from pathlib import Path
import subprocess
import sys
import unittest


ROOT = Path(__file__).resolve().parents[2]


def family(identifier, pitches, onsets):
    return {
        "id": identifier,
        "study": {"pitches": pitches, "onsets": onsets},
        "probe": {
            "pitches": [pitch + 5 for pitch in pitches],
            "onsets": [onset * 2 + 20 for onset in onsets],
        },
    }


def pitch_plan():
    return {
        "contrast": "pitch_intervals",
        "seed": 41,
        "pairs": [
            [
                family("m01", [61, 65, 63, 63], [0, 480, 720, 1440]),
                family("m02", [61, 66, 64, 64], [0, 480, 720, 1440]),
            ],
            [
                family("m03", [67, 64, 68, 67], [0, 120, 480, 720]),
                family("m04", [67, 65, 68, 67], [0, 120, 480, 720]),
            ],
        ],
    }


class E4MotifPlanTests(unittest.TestCase):
    def run_plan(self, value):
        return subprocess.run(
            [sys.executable, "-m", "tools.e4_motif_plan"],
            cwd=ROOT, input=json.dumps(value), text=True, capture_output=True, check=False,
        )

    def assert_rejected(self, value, reason):
        result = self.run_plan(value)
        self.assertEqual(result.returncode, 2)
        self.assertEqual(result.stdout, "")
        self.assertIn(reason, result.stderr)

    def test_role_and_position_balance(self):
        result = self.run_plan(pitch_plan())
        self.assertEqual(result.returncode, 0, result.stderr)
        report = json.loads(result.stdout)
        self.assertEqual(report["status"], "SYMBOLIC_PLAN_ONLY")
        self.assertEqual(report["contrast"], "pitch_intervals")
        self.assertEqual(report["probe_transform"], {
            "transposition_semitones": 5, "onset_span_ratio": "2",
        })
        cells = report["cells"]
        self.assertEqual(len(cells), 4)
        self.assertEqual(cells[0]["study_order"], ["m01", "m03"])
        self.assertEqual(cells[2]["study_order"], ["m02", "m04"])
        self.assertEqual(report["seed"], 41)
        self.assertEqual(result.stdout, self.run_plan(pitch_plan()).stdout)
        order = [probe["id"] for probe in cells[0]["probes"]]
        for first, second in (("m01", "m02"), ("m03", "m04")):
            self.assertEqual(abs(order.index(first) - order.index(second)), 2)
        for cell in cells:
            learned = set(cell["study_order"])
            for probe in cell["probes"]:
                self.assertEqual(probe["expected"], "old" if probe["id"] in learned else "new")
        self.assertEqual(cells[1]["probes"], list(reversed(cells[0]["probes"])))
        self.assertEqual(cells[3]["probes"], list(reversed(cells[2]["probes"])))
        for identifier in ("m01", "m02", "m03", "m04"):
            observations = []
            for cell in cells:
                entries = [(i, p["expected"]) for i, p in enumerate(cell["probes"]) if p["id"] == identifier]
                self.assertEqual(len(entries), 1)
                observations.extend(entries)
            self.assertEqual(observations[0][0], observations[2][0])
            self.assertEqual(observations[1][0], observations[3][0])
            self.assertCountEqual([status for _, status in observations], ["old", "new", "old", "new"])

    def test_accepts_rhythm_with_fixed_span_and_contour(self):
        value = {"contrast": "onset_gap_proportions", "seed": 41, "pairs": [[
            family("a", [60, 62, 65, 64], [0, 480, 720, 1440]),
            family("b", [60, 62, 65, 64], [0, 480, 672, 1440]),
        ], [
            family("c", [63, 66, 65, 68], [0, 480, 720, 1440]),
            family("d", [63, 66, 65, 68], [0, 480, 672, 1440]),
        ]]}
        result = self.run_plan(value)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_rejects_pitch_contrast_with_rhythm_changed_too(self):
        value = pitch_plan()
        value["pairs"][0][1] = family("m02", [61, 66, 64, 64], [0, 480, 672, 1440])
        self.assert_rejected(value, "must differ only in pitch_intervals")

    def test_rejects_missing_contrast_even_with_shifted_score_origin(self):
        value = pitch_plan()
        value["pairs"][0][1] = family("m02", [61, 65, 63, 63], [10, 490, 730, 1450])
        self.assert_rejected(value, "must differ only in pitch_intervals")

    def test_rejects_change_in_rhythm_contour_for_rhythm_contrast(self):
        value = {"contrast": "onset_gap_proportions", "seed": 41, "pairs": [[
            family("a", [60, 62, 65, 64], [0, 480, 720, 1440]),
            family("b", [60, 62, 65, 64], [0, 240, 960, 1440]),
        ], [
            family("c", [63, 66, 65, 68], [0, 480, 720, 1440]),
            family("d", [63, 66, 65, 68], [0, 480, 672, 1440]),
        ]]}
        self.assert_rejected(value, "must differ only in onset_gap_proportions")

    def test_rejects_register_or_span_difference_inside_pair(self):
        for pitches, onsets in (
            ([62, 67, 65, 65], [0, 480, 720, 1440]),
            ([61, 66, 64, 64], [0, 960, 1440, 2880]),
        ):
            with self.subTest(pitches=pitches, onsets=onsets):
                value = pitch_plan()
                value["pairs"][0][1] = family("m02", pitches, onsets)
                self.assert_rejected(value, "same initial pitch and onset span")

    def test_rejects_probe_that_changes_family_structure(self):
        value = pitch_plan()
        value["pairs"][0][1]["probe"]["pitches"][-1] += 1
        self.assert_rejected(value, "probe must preserve its study motif")

    def test_rejects_differential_probe_transform(self):
        base = pitch_plan()
        for field, update in (
            ("pitches", lambda pitches: [pitch - 2 for pitch in pitches]),
            ("onsets", lambda onsets: [onset // 2 for onset in onsets]),
        ):
            with self.subTest(field=field):
                value = copy.deepcopy(base)
                probe = value["pairs"][1][1]["probe"]
                probe[field] = update(probe[field])
                self.assert_rejected(value, "probe transform must match across all families")

    def test_rejects_same_family_structure_across_pairs_under_transform(self):
        value = pitch_plan()
        value["pairs"][1] = [
            family("m03", [62, 66, 64, 64], [0, 960, 1440, 2880]),
            family("m04", [62, 68, 66, 66], [0, 960, 1440, 2880]),
        ]
        self.assert_rejected(value, "reuses a motif structure")

    def test_rejects_duplicate_and_invalid_ids(self):
        for identifier, reason in (("m01", "duplicate family ID"), ("../audio.wav", "invalid family ID")):
            with self.subTest(identifier=identifier):
                value = pitch_plan()
                value["pairs"][0][1]["id"] = identifier
                self.assert_rejected(value, reason)

    def test_rejects_incomplete_pair_unknown_contrast_and_metadata(self):
        value = pitch_plan()
        self.assert_rejected(dict(value, contrast="timbre"), "unsupported contrast")
        self.assert_rejected(dict(value, pairs=[[], []]), "exactly two families")
        self.assert_rejected(dict(value, pairs=value["pairs"][:1]), "at least two pairs")
        value["pairs"][0][0]["audio_path"] = "sound.wav"
        self.assert_rejected(value, "exactly id, study and probe")

    def test_rejects_invalid_note_data_through_existing_comparator(self):
        value = pitch_plan()
        value["pairs"][0][0]["study"]["onsets"] = [0, 480, 480, 1440]
        self.assert_rejected(value, "strictly increasing")

    def test_rejects_bad_seed_and_duplicate_json_key(self):
        for seed in (-1, True, 2**32):
            with self.subTest(seed=seed):
                self.assert_rejected(dict(pitch_plan(), seed=seed), "seed must be an integer")
        result = subprocess.run(
            [sys.executable, "-m", "tools.e4_motif_plan"],
            cwd=ROOT, input='{"seed": 41, "seed": 2}', text=True, capture_output=True, check=False,
        )
        self.assertEqual(result.returncode, 2)
        self.assertEqual(result.stdout, "")
        self.assertIn("duplicate JSON key", result.stderr)
