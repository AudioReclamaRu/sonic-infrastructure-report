"""Validate symbolic E4 stimulus pairs and emit experimenter-only order templates."""

import json
import random
import re
import sys

from tools.music_motif_compare import compare


CONTRASTS = ("pitch_intervals", "onset_gap_proportions")
FAMILY_ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]{0,63}")


def inspect_family(value, location):
    if not isinstance(value, dict) or set(value) != {"id", "study", "probe"}:
        raise ValueError(f"{location}: expected exactly id, study and probe")
    identifier = value["id"]
    if not isinstance(identifier, str) or not FAMILY_ID.fullmatch(identifier):
        raise ValueError(f"{location}: invalid family ID")

    try:
        relation = compare({"reference": value["study"], "variant": value["probe"]})
    except ValueError as exc:
        raise ValueError(f"{location}: {exc}") from exc
    if not all(relation["matches"].values()):
        raise ValueError(f"{location}: probe must preserve its study motif")

    profile = relation["reference"]
    structure = (tuple(profile["pitch_intervals"]), tuple(profile["onset_gap_proportions"]))
    transform = (relation["transposition_semitones"], relation["onset_span_ratio"])
    return identifier, structure, transform


def check_contrast(pair, contrast, location):
    left, right = (member["study"] for member in pair)
    relation = compare({"reference": left, "variant": right})
    differences = {feature for feature, equal in relation["matches"].items() if not equal}
    if differences != {contrast}:
        raise ValueError(f"{location}: the two study motifs must differ only in {contrast}")

    left_span = left["onsets"][-1] - left["onsets"][0]
    right_span = right["onsets"][-1] - right["onsets"][0]
    if left["pitches"][0] != right["pitches"][0] or left_span != right_span:
        raise ValueError(f"{location}: study motifs must have the same initial pitch and onset span")


def make_cells(pairs, seed):
    rng = random.Random(seed)
    shuffled_pairs = list(pairs)
    rng.shuffle(shuffled_pairs)
    # Both blocks use the same pair order so partners are never adjacent.
    first, second = [], []
    for pair in shuffled_pairs:
        side = rng.randrange(2)
        first.append(pair[side])
        second.append(pair[1 - side])
    probe_order = first + second

    cells = []
    for study_side in (0, 1):
        study_order = [pair[study_side] for pair in pairs]
        studied = set(study_order)
        probes = [
            {"id": identifier, "expected": "old" if identifier in studied else "new"}
            for identifier in probe_order
        ]
        for order, ordered_probes in (("forward", probes), ("reverse", probes[::-1])):
            cells.append({
                "study_side": study_side,
                "probe_order": order,
                "study_order": study_order,
                "probes": ordered_probes,
            })
    return cells


def plan(value):
    if not isinstance(value, dict) or set(value) != {"contrast", "seed", "pairs"}:
        raise ValueError("input must contain exactly contrast, seed and pairs")
    contrast, seed, pairs = value["contrast"], value["seed"], value["pairs"]
    if contrast not in CONTRASTS:
        raise ValueError("unsupported contrast")
    if type(seed) is not int or not 0 <= seed < 2**32:
        raise ValueError("seed must be an integer in 0..4294967295")
    if not isinstance(pairs, list) or len(pairs) < 2:
        raise ValueError("pairs must be an array with at least two pairs")

    identifiers = set()
    structures = set()
    paired_ids = []
    transform = None
    for index, pair in enumerate(pairs):
        location = f"pairs[{index}]"
        if not isinstance(pair, list) or len(pair) != 2:
            raise ValueError(f"{location}: expected exactly two families")
        family_ids = []
        pair_structures = []
        for side, member in enumerate(pair):
            member_location = f"{location}[{side}]"
            identifier, structure, member_transform = inspect_family(member, member_location)
            if identifier in identifiers:
                raise ValueError(f"{member_location}: duplicate family ID")
            if transform is not None and member_transform != transform:
                raise ValueError(f"{member_location}: probe transform must match across all families")
            identifiers.add(identifier)
            family_ids.append(identifier)
            transform = member_transform
            # Within-pair contrast is checked below, so compare only with earlier pairs.
            if structure in structures:
                raise ValueError(f"{member_location}: reuses a motif structure")
            pair_structures.append(structure)
        check_contrast(pair, contrast, location)
        structures.update(pair_structures)
        paired_ids.append(family_ids)

    return {
        "status": "SYMBOLIC_PLAN_ONLY",
        "contrast": contrast,
        "seed": seed,
        "probe_transform": {
            "transposition_semitones": transform[0],
            "onset_span_ratio": transform[1],
        },
        "cells": make_cells(paired_ids, seed),
    }


def unique_keys(items):
    result = {}
    for key, value in items:
        if key in result:
            raise ValueError(f"duplicate JSON key {key!r}")
        result[key] = value
    return result


def main():
    try:
        report = plan(json.load(sys.stdin, object_pairs_hook=unique_keys))
    except ValueError as exc:
        print(f"Invalid E4 plan: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
