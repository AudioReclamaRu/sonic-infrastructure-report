#!/usr/bin/env python3
"""Fail-closed preflight for assigning first-party GSC data to a site project.

Input is a small, locally created JSON manifest. Never use OAuth tokens here.
This does not verify Google's ownership: it validates recorded evidence.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from urllib.parse import urlparse

ALLOWED = {
    "audio_plus": "https://audio.plus/",
    "studio": "https://www.audio-reclama.ru/",
}


def inspect_record(data: dict) -> list[str]:
    errors = []
    if not isinstance(data, dict):
        return ["record must be an object"]
    key = data.get("project_key")
    if key not in ALLOWED:
        return ["unknown project_key"]
    expected = ALLOWED[key]
    actual = data.get("selected_site_url")
    if actual != expected:
        errors.append("CROSS_PROPERTY: expected %s, selected %r" % (expected, actual))
    permission = data.get("permission_level")
    if permission not in {"siteOwner", "siteFullUser", "siteRestrictedUser"}:
        errors.append("UNVERIFIED_ACCESS: missing verified Google Search Console permission")
    if data.get("owner_verification_confirmed") is not True:
        errors.append("UNVERIFIED_OWNERSHIP: owner confirmation required")
    if data.get("observed_at_utc") is None:
        errors.append("MISSING_TIMESTAMP: source retrieval timestamp required")
    if actual is not None and (not isinstance(actual, str) or urlparse(actual).scheme != "https"):
        errors.append("URL_SCHEME: HTTPS property required")
    return errors


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    args = parser.parse_args()
    try:
        data = json.loads(args.manifest.read_text(encoding="utf-8"))
        errors = inspect_record(data)
    except (OSError, ValueError, UnicodeError) as exc:
        errors = ["INPUT_INVALID: " + str(exc)]
    for e in errors:
        print("FAIL", e)
    if errors:
        return 2
    print("PASS verified GSC property binding (record-level only)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
