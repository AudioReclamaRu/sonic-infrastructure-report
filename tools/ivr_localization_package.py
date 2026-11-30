#!/usr/bin/env python3
"""Validate a local, synthetic or authorized IVR localization audio package."""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path, PurePosixPath


SCHEMA = "studio-kb/ivr-localization-audio-package/1"
LOCALE = re.compile(r"^[a-z]{2,3}(?:-[A-Z][a-z]{3})?(?:-(?:[A-Z]{2}|[0-9]{3}))?$")
IDENT = re.compile(r"^[A-Za-z][A-Za-z0-9_-]{0,63}$")
SHA = re.compile(r"^[a-f0-9]{64}$")
MAX_FILE = 64 * 1024 * 1024
MAX_TOTAL = 512 * 1024 * 1024


class PackageError(ValueError):
    pass


def need(condition: bool, code: str) -> None:
    if not condition:
        raise PackageError(code)


def exact_fields(value: object, fields: set[str], code: str) -> bool:
    need(isinstance(value, dict) and set(value) == fields, code)
    return True


def safe_relpath(value: object) -> str:
    need(isinstance(value, str) and value.startswith("audio/"), "UNSAFE_AUDIO_PATH")
    p = PurePosixPath(value)
    need(not p.is_absolute() and ".." not in p.parts and "." not in p.parts and "\\" not in value,
         "UNSAFE_AUDIO_PATH")
    need(len(p.parts) <= 8 and all(re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9._-]{0,79}", x) for x in p.parts),
         "UNSAFE_AUDIO_PATH")
    return value


def validate_manifest(m: object) -> dict:
    exact_fields(m, {"schema", "classification", "package_id", "scenario_revision", "profile_id",
                     "required_locales", "prompts", "assets", "technical_profile", "permissions"},
                 "MANIFEST_FIELDS")
    need(m["schema"] == SCHEMA, "SCHEMA")
    need(m["classification"] in {"SYNTHETIC", "AUTHORIZED_LOCAL"}, "CLASSIFICATION")
    need(isinstance(m["package_id"], str) and IDENT.fullmatch(m["package_id"]), "PACKAGE_ID")
    need(isinstance(m["scenario_revision"], str) and IDENT.fullmatch(m["scenario_revision"]), "SCENARIO_REVISION")
    need(isinstance(m["profile_id"], str) and IDENT.fullmatch(m["profile_id"]), "PROFILE_ID")
    locales = m["required_locales"]
    need(isinstance(locales, list) and 1 <= len(locales) <= 32 and all(isinstance(x, str) and LOCALE.fullmatch(x) for x in locales)
         and len(set(locales)) == len(locales), "LOCALE_SET")
    need(isinstance(m["prompts"], list) and 1 <= len(m["prompts"]) <= 512, "PROMPT_SET")
    prompt_ids: list[str] = []
    for p in m["prompts"]:
        exact_fields(p, {"prompt_id", "text_revision"}, "PROMPT_FIELDS")
        need(isinstance(p["prompt_id"], str) and IDENT.fullmatch(p["prompt_id"]), "PROMPT_ID")
        need(isinstance(p["text_revision"], str) and IDENT.fullmatch(p["text_revision"]), "TEXT_REVISION")
        prompt_ids.append(p["prompt_id"])
    need(len(set(prompt_ids)) == len(prompt_ids), "DUPLICATE_PROMPT_ID")
    need(isinstance(m["technical_profile"], dict), "TECHNICAL_PROFILE")
    exact_fields(m["technical_profile"], {"container", "codec", "sample_rate_hz", "channels", "bit_depth", "profile_revision"}, "TECHNICAL_PROFILE_FIELDS")
    t = m["technical_profile"]
    need(all(isinstance(t[k], str) and 0 < len(t[k]) <= 80 for k in ("container", "codec", "profile_revision")), "TECHNICAL_PROFILE_TEXT")
    if m["classification"] == "SYNTHETIC":
        need(t["container"] == "NOT_APPLICABLE_SYNTHETIC_TEXT" and t["codec"] == "NOT_APPLICABLE", "SYNTHETIC_PROFILE")
    else:
        need(t["container"] != "NOT_APPLICABLE_SYNTHETIC_TEXT" and t["codec"] != "NOT_APPLICABLE", "MISSING_RECEIVER_MEDIA_PROFILE")
    need(type(t["sample_rate_hz"]) is int and 4000 <= t["sample_rate_hz"] <= 384000, "SAMPLE_RATE")
    need(type(t["channels"]) is int and 1 <= t["channels"] <= 8, "CHANNELS")
    need(t["bit_depth"] is None or type(t["bit_depth"]) is int and 8 <= t["bit_depth"] <= 64, "BIT_DEPTH")
    exact_fields(m["permissions"], {"operator_approved_content", "recording_rights_checked", "local_access_authorized", "site_publication"}, "PERMISSIONS_FIELDS")
    need(all(m["permissions"][k] is True for k in ("operator_approved_content", "recording_rights_checked", "local_access_authorized")), "PERMISSIONS_NOT_CONFIRMED")
    need(m["permissions"]["site_publication"] == "NOT_AUTHORIZED", "SITE_PUBLICATION_BOUNDARY")
    need(isinstance(m["assets"], list), "ASSET_SET")
    expected = {(p, l) for p in prompt_ids for l in locales}
    actual: set[tuple[str, str]] = set()
    paths: set[str] = set()
    total = 0
    for a in m["assets"]:
        exact_fields(a, {"prompt_id", "locale", "text_revision", "scenario_revision", "profile_id", "path", "size_bytes", "sha256"}, "ASSET_FIELDS")
        key = (a["prompt_id"], a["locale"])
        need(key in expected and key not in actual, "ASSET_COVERAGE_OR_DUPLICATE")
        need(a["text_revision"] == next(p["text_revision"] for p in m["prompts"] if p["prompt_id"] == a["prompt_id"]), "STALE_TEXT_REVISION")
        need(a["scenario_revision"] == m["scenario_revision"], "STALE_SCENARIO_REVISION")
        need(a["profile_id"] == m["profile_id"], "STALE_RECEIVER_PROFILE")
        path = safe_relpath(a["path"])
        need(path not in paths, "DUPLICATE_FILE_PATH")
        need(type(a["size_bytes"]) is int and 1 <= a["size_bytes"] <= MAX_FILE, "FILE_SIZE")
        need(isinstance(a["sha256"], str) and SHA.fullmatch(a["sha256"]), "SHA256_FORMAT")
        total += a["size_bytes"]
        need(total <= MAX_TOTAL, "PACKAGE_SIZE")
        actual.add(key)
        paths.add(path)
    need(actual == expected, "INCOMPLETE_LOCALE_PROMPT_MATRIX")
    return {"status": "MANIFEST_VALID", "classification": m["classification"], "prompt_count": len(prompt_ids),
            "locale_count": len(locales), "expected_asset_count": len(expected), "declared_asset_count": len(m["assets"]),
            "scenario_revision": m["scenario_revision"], "profile_id": m["profile_id"],
            "site_publication": "NOT_AUTHORIZED", "telephone_system_test": "NOT_PERFORMED"}


def verify_package(root: Path) -> dict:
    root = root.resolve(strict=True)
    need(root.is_dir() and not root.is_symlink(), "INVALID_PACKAGE_ROOT")
    try:
        manifest_path = root / "manifest.json"
        need(not manifest_path.is_symlink() and manifest_path.is_file(), "MANIFEST_UNREADABLE")
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError):
        raise PackageError("MANIFEST_UNREADABLE") from None
    result = validate_manifest(manifest)
    total = 0
    for a in manifest["assets"]:
        rel = safe_relpath(a["path"])
        path = root.joinpath(*PurePosixPath(rel).parts)
        try:
            # Refuse symlinks in every component and only inspect regular files.
            current = root
            for part in PurePosixPath(rel).parts:
                current = current / part
                need(not current.is_symlink(), "SYMLINK_REJECTED")
            st = path.stat()
            need(path.is_file() and st.st_nlink == 1 and st.st_size == a["size_bytes"], "FILE_MISSING_OR_SIZE_MISMATCH")
            digest = hashlib.sha256(path.read_bytes()).hexdigest()
        except OSError:
            raise PackageError("FILE_MISSING_OR_UNSAFE") from None
        need(digest == a["sha256"], "BYTE_HASH_MISMATCH")
        total += st.st_size
    result["byte_integrity"] = "ALL_DECLARED_FILES_MATCH_SIZE_AND_SHA256"
    result["verified_file_count"] = len(manifest["assets"])
    result["verified_total_bytes"] = total
    result["audio_decode_or_playback"] = "NOT_PERFORMED"
    result["telephony_import_or_call_test"] = "NOT_PERFORMED"
    result["linguistic_quality_or_content_truth"] = "NOT_ASSESSED"
    result["rights_or_client_acceptance"] = "NOT_ASSESSED_BY_TOOL"
    return result


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("package", type=Path, help="local package folder containing manifest.json")
    args = parser.parse_args(argv)
    try:
        print(json.dumps(verify_package(args.package), ensure_ascii=False, indent=2))
        return 0
    except (PackageError, OSError, RuntimeError) as exc:
        code = str(exc) if re.fullmatch(r"[A-Z0-9_]+", str(exc)) else "PACKAGE_INVALID_OR_UNSAFE"
        print(json.dumps({"status": "FAIL", "code": code}, ensure_ascii=False), file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
