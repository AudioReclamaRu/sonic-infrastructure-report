#!/usr/bin/env python3
"""Fail-closed structural validator of read-only editorial source identities."""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
INDEX = ROOT / "knowledge/EDITORIAL_LIVE_SOURCES.v1.json"


def check(data: dict) -> list[str]:
    errors: list[str] = []
    if data.get("schema") != "studio-knowledge/live-editorial-source-registry/1":
        errors.append("invalid schema")
    if data.get("brand") != "Аудио-Реклама•ru" or data.get("canonical_studio_site") != "https://www.audio-reclama.ru":
        errors.append("canonical studio identity mismatch")
    if not data.get("read_only") or data.get("auto_publishing") or data.get("web_deploy"):
        errors.append("monitor must remain read-only and cannot publish or deploy")
    units = data.get("editorial_units")
    if not isinstance(units, list):
        return errors + ["missing editorial units"]
    by_id = {u.get("editorial_id"): u for u in units if isinstance(u, dict)}
    if len(units) != 2 or set(by_id) != {"CULTURE_OF_VOICE", "PRIMARY_SOURCE_N52"}:
        return errors + ["expected two distinct verified editorial identities"]
    kg, n52 = by_id["CULTURE_OF_VOICE"], by_id["PRIMARY_SOURCE_N52"]
    if kg.get("verified_public_primary") != "https://t.me/s/audioreclama_ru":
        errors.append("Culture of Voice verified Telegram primary identity drift")
    if kg.get("permalink_template") != "https://t.me/audioreclama_ru/{message_id}":
        errors.append("Telegram permalink template drift")
    if kg.get("account_subscription") != "NOT_PERFORMED":
        errors.append("subscription cannot be claimed without evidence")
    baseline = kg.get("observed_public_permalink_ids")
    if not isinstance(baseline, list) or baseline != sorted(set(baseline)) or len(baseline) != 20:
        errors.append("first read-only sample invalid")
    elif kg.get("baseline_last_seen_message_id") != max(baseline) or min(baseline) != 87 or max(baseline) != 119:
        errors.append("Telegram checkpoint inconsistent with observed IDs")
    if kg.get("baseline_status") != "MAX_PUBLIC_PREVIEW_PERMALINK_OBSERVED_NOT_COMPLETE_ARCHIVE":
        errors.append("unverified completeness promotion")
    if n52.get("verified_public_primary") != "https://t.me/Nizhny_N52":
        errors.append("N52 owner-confirmed channel identity drift")
    if n52.get("permalink_template") != "https://t.me/Nizhny_N52/{message_id}":
        errors.append("N52 permalink pattern drift")
    if n52.get("owner_confirmation") != "OWNER_PROVIDED_EXACT_URL_2026-11-30":
        errors.append("N52 owner confirmation missing")
    if n52.get("primary_access") != "OWNER_CONFIRMED_LINK_PUBLIC_CHANNEL_PAGE_FETCHED_2026-11-30":
        errors.append("N52 channel access status is unsupported")
    if n52.get("public_preview_url") != "https://t.me/s/Nizhny_N52":
        errors.append("N52 public preview URL drift")
    if n52.get("public_displayed_title") != "Рай":
        errors.append("N52 observed public display name drift")
    if n52.get("baseline_last_seen_message_id") is not None or n52.get("observed_public_permalink_ids") != []:
        errors.append("N52 cannot invent a message cursor or post ID without retrieval")
    if n52.get("baseline_status") != "CHANNEL_LANDING_PAGE_ONLY_NO_POSTS_VERIFIED":
        errors.append("N52 post verification was promoted without evidence")
    if n52.get("account_subscription") != "NOT_PERFORMED":
        errors.append("N52 subscription claim unsupported")
    if not str(n52.get("editorial_gate", "")).startswith("Independent N52 process"):
        errors.append("N52 editorial autonomy missing")
    mirrors = kg.get("secondary_mirrors")
    if not isinstance(mirrors, list) or not any(
        item.get("url") == "https://dzen.ru/id/5a7af3763dceb70c6f475c95" and item.get("access") == "TIMEOUT_2026-11-30"
        for item in mirrors if isinstance(item, dict)
    ):
        errors.append("Dzen mirror unavailable status lost")
    return errors


def main() -> int:
    if sys.argv[1:] not in ([], ["validate"]):
        print("Usage: python tools/check_editorial_live_sources.py validate", file=sys.stderr)
        return 2
    try:
        index = json.loads(INDEX.read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        print("FAIL: unable to read registry", e)
        return 1
    errors = check(index)
    for e in errors:
        print("FAIL:", e)
    if errors:
        print("Editorial live source contract FAILED:", len(errors))
        return 1
    print("Editorial live sources PASS: Culture of Voice public preview; N52 owner-confirmed URL with post contents NOT READ.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
