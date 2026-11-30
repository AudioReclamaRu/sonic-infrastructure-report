#!/usr/bin/env python3
"""PSY-LAB-002: deterministic, low-amplitude synthetic masking fixture.

No human speech, participant data, external files, playback, or network access.
This tests signal-processing and provenance invariants, NOT speech comprehension.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import random
import struct
import wave
from pathlib import Path

SAMPLE_RATE = 24000
DURATION_SECONDS = 3
N_SAMPLES = SAMPLE_RATE * DURATION_SECONDS
VERSION = "psy-lab-002/1"
MASK_DUCK_FACTOR = 0.50
PEAK_LIMIT = 0.25  # digital full scale; NOT a guarantee of listening SPL.
OUTPUT_FILES = (
    "target_proxy.wav",
    "masker_reference.wav",
    "masker_ducked.wav",
    "clip_01.wav",
    "clip_02.wav",
)
FIELDS = ("stimulus_id", "version", "sha256", "source", "license", "lufs", "true_peak_dbfs",
          "eq_bands", "arrangement", "sample_peak_dbfs", "rms_dbfs")


def _hash(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _pcm16(samples: list[float]) -> bytes:
    if any(not math.isfinite(x) or abs(x) >= PEAK_LIMIT for x in samples):
        raise ValueError("unsafe or clipped synthetic sample")
    return struct.pack("<" + "h" * len(samples), *(round(x * 32767) for x in samples))


def _write_wav(path: Path, data: bytes):
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SAMPLE_RATE)
        w.writeframes(data)


def _read_wav(path: Path) -> list[int]:
    with wave.open(str(path), "rb") as w:
        if w.getnchannels() != 1 or w.getsampwidth() != 2 or w.getframerate() != SAMPLE_RATE:
            raise ValueError(f"{path.name}: unsupported format")
        if w.getnframes() != N_SAMPLES:
            raise ValueError(f"{path.name}: unexpected duration")
        return list(struct.unpack("<" + "h" * N_SAMPLES, w.readframes(N_SAMPLES)))


def _levels(pcm_samples: list[int]) -> dict[str, float]:
    peak = max(abs(x) for x in pcm_samples) / 32768
    rms = math.sqrt(sum(x * x for x in pcm_samples) / len(pcm_samples)) / 32768
    return {"sample_peak_dbfs": round(20 * math.log10(max(peak, 1e-12)), 4),
            "rms_dbfs": round(20 * math.log10(max(rms, 1e-12)), 4)}


def _activity(t: float) -> float:
    # Six Hann-shaped, nonverbal target-energy windows. Not words or syllables.
    windows = ((0.44, 0.24), (0.78, 0.23), (1.14, 0.27),
               (1.53, 0.24), (1.93, 0.28), (2.38, 0.25))
    result = 0.0
    for center, half_width in windows:
        delta = abs(t - center)
        if delta < half_width:
            result = max(result, 0.5 * (1 + math.cos(math.pi * delta / half_width)))
    return result


def _synthesize(seed: int):
    rng = random.Random(seed)
    p1, p2, p3 = (rng.random() * 2 * math.pi for _ in range(3))
    target, masker, ducked = [], [], []
    for i in range(N_SAMPLES):
        t = i / SAMPLE_RATE
        env = _activity(t)
        fade = min(1.0, t / 0.08, (DURATION_SECONDS - t) / 0.08)
        # Nonverbal, voiced-like harmonic proxy. It contains NO intelligible speech.
        voice_proxy = fade * env * (
            0.055 * math.sin(2 * math.pi * 183 * t)
            + 0.022 * math.sin(2 * math.pi * 366 * t + 0.2)
            + 0.014 * math.sin(2 * math.pi * 549 * t + 0.7)
        )
        # Synthetic music-like masker shares 183/366 Hz energy with the proxy.
        base_mask = fade * (0.92 + 0.08 * math.sin(2 * math.pi * 0.6 * t)) * (
            0.040 * math.sin(2 * math.pi * 183 * t + p1)
            + 0.024 * math.sin(2 * math.pi * 366 * t + p2)
            + 0.012 * math.sin(2 * math.pi * 735 * t + p3)
        )
        target.append(voice_proxy)
        masker.append(base_mask)
        ducked.append(base_mask * (1 - MASK_DUCK_FACTOR * env))
    return target, masker, ducked


def generate(output_dir: Path, seed: int = 20261130) -> dict:
    output_dir = Path(output_dir).resolve()
    if output_dir == Path(__file__).resolve().parents[1]:
        raise ValueError("choose a dedicated output directory, never repository root")
    output_dir.mkdir(parents=True, exist_ok=True)
    target, masker, ducked = _synthesize(seed)
    files = {
        "target_proxy.wav": _pcm16(target),
        "masker_reference.wav": _pcm16(masker),
        "masker_ducked.wav": _pcm16(ducked),
    }
    rng = random.Random(seed)
    conditions = ["A", "B"]
    rng.shuffle(conditions)
    assignments = {}
    for ix, condition in enumerate(conditions, start=1):
        filename = f"clip_{ix:02d}.wav"
        mixture = [t + m for t, m in zip(target, masker if condition == "A" else ducked)]
        files[filename] = _pcm16(mixture)
        assignments[condition] = filename
    for name in OUTPUT_FILES:
        _write_wav(output_dir / name, files[name])
    target_sha = _hash(output_dir / "target_proxy.wav")
    rows = []
    for condition in ("A", "B"):
        filename = assignments[condition]
        row = {
            "stimulus_id": f"PSY-E3-SYN-001-{condition}",
            "version": VERSION,
            "condition": condition,
            "filename": filename,
            "sha256": _hash(output_dir / filename),
            "source": "ORIGINAL_ALGORITHMIC_NONVERBAL_TONES",
            "license": "ORIGINAL_INTERNAL_SYNTHETIC_FIXTURE_NO_THIRD_PARTY_ASSETS",
            "target_stem_sha256": target_sha,
            "masker_stem_sha256": _hash(output_dir / (
                "masker_reference.wav" if condition == "A" else "masker_ducked.wav")),
            "lufs": None,
            "lra_lu": None,
            "true_peak_dbfs": None,
            "loudness_measurement_status": "NOT_EXECUTED_BS1770",
            "true_peak_measurement_status": "NOT_EXECUTED_OVERSAMPLED",
            "eq_bands": [],
            "arrangement": {"music_gain": "UNCHANGED" if condition == "A" else "DUCKED_ONLY_WHEN_PROXY_ACTIVE",
                            "duck_factor": 0.0 if condition == "A" else MASK_DUCK_FACTOR},
            **_levels(_read_wav(output_dir / filename)),
        }
        rows.append(row)
    manifest = {
        "schema": VERSION,
        "as_of": "2026-11-30",
        "studio": "Аудио-Реклама•ru",
        "experiment": "E3",
        "kind": "SYNTHETIC_ENGINEERING_FIXTURE_NOT_SPEECH",
        "seed": seed,
        "sample_rate_hz": SAMPLE_RATE,
        "channels": 1,
        "bit_depth": 16,
        "duration_seconds": DURATION_SECONDS,
        "stem_hashes": {name: _hash(output_dir / name) for name in OUTPUT_FILES[:3]},
        "files": {name: _hash(output_dir / name) for name in OUTPUT_FILES},
        "stimuli": rows,
        "blinded_sequence": [assignments[c] for c in conditions],
        "human_trial_status": "NOT_EXECUTED",
        "semantic_intelligibility": "NOT_MEASURABLE_NONVERBAL",
        "offer_recall": "NOT_MEASURABLE_NONVERBAL",
        "sample_peak_unit": "dBFS_DIGITAL_NOT_SPL",
        "safety": "LOW_DIGITAL_SAMPLE_PEAK_NO_AUTOPLAY_DEVICE_SPL_UNKNOWN",
        "playback_policy": "MANUAL_OPT_IN_ONLY",
        "website_publication": "NOT_AUTHORIZED",
        "independent_review": "NOT_EXECUTED",
    }
    (output_dir / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    errs = validate(output_dir)
    if errs:
        raise ValueError("invalid generated fixture: " + "; ".join(errs))
    return manifest


def validate(output_dir: Path) -> list[str]:
    path = Path(output_dir)
    errors = []
    try:
        manifest = json.loads((path / "manifest.json").read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        return [f"invalid manifest: {e}"]
    for field, expected in {
        "schema": VERSION, "experiment": "E3", "kind": "SYNTHETIC_ENGINEERING_FIXTURE_NOT_SPEECH",
        "sample_rate_hz": SAMPLE_RATE, "duration_seconds": DURATION_SECONDS,
        "channels": 1, "bit_depth": 16, "human_trial_status": "NOT_EXECUTED",
        "semantic_intelligibility": "NOT_MEASURABLE_NONVERBAL",
        "offer_recall": "NOT_MEASURABLE_NONVERBAL", "website_publication": "NOT_AUTHORIZED",
        "independent_review": "NOT_EXECUTED", "playback_policy": "MANUAL_OPT_IN_ONLY",
    }.items():
        if manifest.get(field) != expected:
            errors.append(f"{field}: misrepresented laboratory scope")
    rows = manifest.get("stimuli", [])
    if len(rows) != 2 or {r.get("condition") for r in rows} != {"A", "B"}:
        errors.append("exact A/B pair required")
        return errors
    if set(manifest.get("files", {})) != set(OUTPUT_FILES):
        errors.append("complete source and test audio file inventory required")
        return errors
    pcm = {}
    for name in OUTPUT_FILES:
        filepath = path / name
        if not filepath.is_file() or _hash(filepath) != manifest["files"][name]:
            errors.append(f"{name}: missing or SHA mismatch")
            continue
        try:
            pcm[name] = _read_wav(filepath)
        except (ValueError, EOFError, wave.Error) as e:
            errors.append(f"{name}: invalid WAV: {e}")
            continue
        if max(abs(x) for x in pcm[name]) / 32768 >= PEAK_LIMIT:
            errors.append(f"{name}: clipping/safety digital-peak limit exceeded")
        if not any(x != 0 for x in pcm[name]):
            errors.append(f"{name}: empty or silent file")
    if len(pcm) != len(OUTPUT_FILES):
        return errors
    by = {row["condition"]: row for row in rows}
    if by["A"].get("target_stem_sha256") != by["B"].get("target_stem_sha256") or by["A"].get("target_stem_sha256") != manifest["stem_hashes"]["target_proxy.wav"]:
        errors.append("target stem is not constant across A/B")
    for cond, expected, duck in (("A", "UNCHANGED", 0.0), ("B", "DUCKED_ONLY_WHEN_PROXY_ACTIVE", MASK_DUCK_FACTOR)):
        row = by[cond]
        name = row.get("filename")
        masker = "masker_reference.wav" if cond == "A" else "masker_ducked.wav"
        if name not in ("clip_01.wav", "clip_02.wav") or row.get("sha256") != manifest["files"].get(name):
            errors.append(f"{cond}: invalid/blinding or hashed stimulus")
            continue
        if row.get("masker_stem_sha256") != manifest["stem_hashes"][masker]:
            errors.append(f"{cond}: masker identity changed")
        if any(row.get(x) is not None for x in ("lufs", "true_peak_dbfs", "lra_lu")):
            errors.append(f"{cond}: fabricated LUFS/true-peak")
        if row.get("loudness_measurement_status") != "NOT_EXECUTED_BS1770" or row.get("true_peak_measurement_status") != "NOT_EXECUTED_OVERSAMPLED":
            errors.append(f"{cond}: unsupported metrology certification")
        if row.get("source") != "ORIGINAL_ALGORITHMIC_NONVERBAL_TONES" or row.get("license") != "ORIGINAL_INTERNAL_SYNTHETIC_FIXTURE_NO_THIRD_PARTY_ASSETS":
            errors.append(f"{cond}: unsafe or unlicensed source")
        if row.get("eq_bands") != [] or row.get("arrangement") != {"music_gain": expected, "duck_factor": duck}:
            errors.append(f"{cond}: undocumented signal-processing difference")
        if set(FIELDS) - set(row):
            errors.append(f"{cond}: incomplete stimulus provenance")
        digital_levels = _levels(pcm[name])
        for k in ("sample_peak_dbfs", "rms_dbfs"):
            if row.get(k) != digital_levels[k]:
                errors.append(f"{cond}: sample statistics altered")
        delta = [abs(m - (v + b)) for m, v, b in zip(pcm[name], pcm["target_proxy.wav"], pcm[masker])]
        if max(delta) > 2:
            errors.append(f"{cond}: non-masker signal changed outside documented transformation")
    if by["A"].get("sha256") == by["B"].get("sha256"):
        errors.append("A and B must be distinct")
    if len(manifest.get("blinded_sequence", [])) != 2 or set(manifest["blinded_sequence"]) != {r.get("filename") for r in rows}:
        errors.append("invalid blind sequence")
    return errors


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["generate", "validate"])
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--seed", type=int, default=20261130)
    args = parser.parse_args()
    if args.command == "generate":
        manifest = generate(args.output_dir, args.seed)
        print(f"PASS generated {len(manifest['stimuli'])} deterministic, nonverbal synthetic conditions")
    else:
        errors = validate(args.output_dir)
        if errors:
            print("\n".join(f"FAIL: {x}" for x in errors))
            raise SystemExit(1)
        print("PASS validated deterministic A/B source, SHA, PCM, no fabricated psychoacoustic outcomes")


if __name__ == "__main__":
    main()
