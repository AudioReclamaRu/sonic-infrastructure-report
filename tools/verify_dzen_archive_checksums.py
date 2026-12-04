#!/usr/bin/env python3
"""Verify a local checkout against its validation/SHA256SUMS manifest.

No network access or archive extraction is performed. Git's configured text
normalization can be reported separately when the original line-ending bytes
are reproducible from the checked-out file.
"""
from __future__ import annotations

import argparse
import hashlib
import re
from pathlib import Path, PurePosixPath
import sys


MANIFEST_RELATIVE_PATH = "validation/SHA256SUMS"
SHA256_RE = re.compile(r"^[0-9a-fA-F]{64}$")


def _safe_relative_path(raw: str) -> PurePosixPath | None:
    if not raw or "\\" in raw or ":" in raw:
        return None
    path = PurePosixPath(raw)
    if path.is_absolute() or path.as_posix() != raw:
        return None
    if any(part in {"", ".", ".."} for part in path.parts):
        return None
    return path


def _read_manifest(path: Path) -> tuple[list[tuple[str, str]], list[str]]:
    entries: list[tuple[str, str]] = []
    errors: list[str] = []
    seen: set[str] = set()
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except (OSError, UnicodeError) as exc:
        return [], [f"cannot read SHA256SUMS: {exc}"]

    for line_number, line in enumerate(lines, start=1):
        if not line.strip():
            continue
        try:
            digest, raw_relative_path = line.split("  ", 1)
        except ValueError:
            errors.append(f"invalid manifest row at line {line_number}")
            continue
        relative_path = _safe_relative_path(raw_relative_path)
        if not SHA256_RE.fullmatch(digest):
            errors.append(f"invalid SHA-256 at line {line_number}")
            continue
        if relative_path is None:
            errors.append(f"unsafe path at line {line_number}: {raw_relative_path}")
            continue
        normalized_path = relative_path.as_posix()
        if normalized_path == MANIFEST_RELATIVE_PATH:
            errors.append("manifest must not include its own checksum")
            continue
        if normalized_path in seen:
            errors.append(f"duplicate path at line {line_number}: {normalized_path}")
            continue
        seen.add(normalized_path)
        entries.append((digest.lower(), normalized_path))
    return entries, errors


def _line_ending_matches(data: bytes, expected_digest: str) -> bool:
    if b"\0" in data:
        return False
    try:
        data.decode("utf-8")
    except UnicodeDecodeError:
        return False
    lf_data = data.replace(b"\r\n", b"\n")
    crlf_data = lf_data.replace(b"\n", b"\r\n")
    return any(
        candidate != data
        and hashlib.sha256(candidate).hexdigest() == expected_digest
        for candidate in (lf_data, crlf_data)
    )


def verify_archive(archive_root: Path) -> dict[str, object]:
    """Return exact, line-ending-normalized, and failing manifest results."""
    root = archive_root.resolve()
    if not root.is_dir():
        return {
            "entries": 0,
            "exact": 0,
            "line_ending_normalized": 0,
            "missing": [],
            "mismatched": [],
            "unlisted": [],
            "errors": [f"archive root is not a directory: {root}"],
            "actual_files": 0,
            "ok": False,
        }

    manifest_path = root / MANIFEST_RELATIVE_PATH
    if manifest_path.is_symlink():
        return {
            "entries": 0,
            "exact": 0,
            "line_ending_normalized": 0,
            "missing": [],
            "mismatched": [],
            "unlisted": [],
            "errors": ["SHA256SUMS must not be a symbolic link"],
            "actual_files": 0,
            "ok": False,
        }
    entries, errors = _read_manifest(manifest_path)

    actual_paths: set[str] = set()
    for path in root.rglob("*"):
        if path.is_file() or path.is_symlink():
            relative = path.relative_to(root).as_posix()
            if relative != MANIFEST_RELATIVE_PATH:
                actual_paths.add(relative)

    expected_paths = {relative for _, relative in entries}
    unlisted = sorted(actual_paths - expected_paths)
    missing: list[str] = []
    mismatched: list[str] = []
    exact = 0
    line_ending_normalized = 0

    for expected_digest, relative in entries:
        relative_path = _safe_relative_path(relative)
        if relative_path is None:
            errors.append(f"unsafe path: {relative}")
            continue
        path = root.joinpath(*relative_path.parts)
        resolved = path.resolve()
        if not resolved.is_relative_to(root) or path.is_symlink():
            errors.append(f"unsafe path: {relative}")
            continue
        if not path.is_file():
            missing.append(relative)
            continue
        try:
            data = path.read_bytes()
        except OSError as exc:
            errors.append(f"cannot read {relative}: {exc}")
            continue
        actual_digest = hashlib.sha256(data).hexdigest()
        if actual_digest == expected_digest:
            exact += 1
        elif _line_ending_matches(data, expected_digest):
            line_ending_normalized += 1
        else:
            mismatched.append(relative)

    result: dict[str, object] = {
        "entries": len(entries),
        "exact": exact,
        "line_ending_normalized": line_ending_normalized,
        "missing": sorted(missing),
        "mismatched": sorted(mismatched),
        "unlisted": unlisted,
        "errors": errors,
        "actual_files": len(actual_paths) + 1 if manifest_path.is_file() else len(actual_paths),
    }
    result["ok"] = not any(
        (missing, mismatched, unlisted, errors)
    )
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive_root", type=Path, help="local root of the extracted archive")
    args = parser.parse_args()
    result = verify_archive(args.archive_root)
    print(
        "entries={entries} exact={exact} line_ending_normalized={line_ending_normalized} "
        "missing={missing_count} mismatched={mismatched_count} unlisted={unlisted_count} "
        "actual_files={actual_files}".format(
            **result,
            missing_count=len(result["missing"]),
            mismatched_count=len(result["mismatched"]),
            unlisted_count=len(result["unlisted"]),
        )
    )
    for label in ("missing", "mismatched", "unlisted", "errors"):
        for value in result[label]:
            print(f"{label}: {value}")
    if not result["ok"]:
        print("FAIL: at least one archive checksum or coverage issue remains")
        return 1
    print("PASS: every listed file matches exactly or by line-ending normalization")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
