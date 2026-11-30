#!/usr/bin/env python3
"""Compare two monophonic note sequences from JSON on stdin."""

import json
import sys
from fractions import Fraction
from itertools import pairwise


def read_motif(value, label):
    if not isinstance(value, dict) or set(value) != {"pitches", "onsets"}:
        raise ValueError(f"{label} must contain exactly pitches and onsets")

    pitches, onsets = value["pitches"], value["onsets"]
    if not isinstance(pitches, list) or not isinstance(onsets, list):
        raise ValueError(f"{label} pitches and onsets must be arrays")
    if len(pitches) < 3 or len(pitches) != len(onsets):
        raise ValueError(f"{label} requires at least three pitches and one onset per pitch")
    if any(type(pitch) is not int or not 0 <= pitch <= 127 for pitch in pitches):
        raise ValueError(f"{label} pitches must be integers in 0..127")
    if any(type(onset) is not int or onset < 0 for onset in onsets):
        raise ValueError(f"{label} onsets must be non-negative integers")
    if any(later <= earlier for earlier, later in pairwise(onsets)):
        raise ValueError(f"{label} onsets must be strictly increasing")
    return pitches, onsets


def direction(change):
    return (change > 0) - (change < 0)


def describe(pitches, onsets):
    intervals = [later - earlier for earlier, later in pairwise(pitches)]
    gaps = [later - earlier for earlier, later in pairwise(onsets)]
    span = onsets[-1] - onsets[0]
    return {
        "pitch_intervals": intervals,
        "pitch_contour": [direction(interval) for interval in intervals],
        "onset_gap_proportions": [str(Fraction(gap, span)) for gap in gaps],
        "onset_gap_contour": [direction(later - earlier) for earlier, later in pairwise(gaps)],
    }


def compare(value):
    if not isinstance(value, dict) or set(value) != {"reference", "variant"}:
        raise ValueError("input must contain exactly reference and variant")
    reference_pitches, reference_onsets = read_motif(value["reference"], "reference")
    variant_pitches, variant_onsets = read_motif(value["variant"], "variant")
    reference = describe(reference_pitches, reference_onsets)
    variant = describe(variant_pitches, variant_onsets)
    matches = {key: reference[key] == variant[key] for key in reference}

    transposition = None
    if matches["pitch_intervals"]:
        transposition = variant_pitches[0] - reference_pitches[0]
    span_ratio = None
    if matches["onset_gap_proportions"]:
        span_ratio = str(Fraction(
            variant_onsets[-1] - variant_onsets[0],
            reference_onsets[-1] - reference_onsets[0],
        ))

    return {
        "analysis": "symbolic_structure_only",
        "reference": reference,
        "variant": variant,
        "matches": matches,
        "transposition_semitones": transposition,
        "onset_span_ratio": span_ratio,
    }


def main():
    try:
        report = compare(json.load(sys.stdin))
    except ValueError as exc:
        print(f"Invalid motif JSON: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
