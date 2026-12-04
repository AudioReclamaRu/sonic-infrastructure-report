#!/usr/bin/env python3
"""Fail-closed November studio attention evidence audit.

This validates a dated first-party Google organic data snapshot and prohibits
fictitious AI visibility / sales / full-production green status. It never
fetches the web or treats search impressions as unique visits.
"""
from __future__ import annotations
import json
import sys
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parents[1]
SNAPSHOT = "research/attention/GSC_NOVEMBER_2026_AND_AI_READINESS.v1.json"
GUIDE = "research/attention/ATTENTION_ALL_GREEN_BASELINE_2026-11-30.md"
SITE = "https://www.audio-reclama.ru"
VALID_GATES = {"PASS_SOURCE_SNAPSHOT", "PASS_GITHUB_TECHNICAL",
 "BLOCKED_CI_AND_FULL_SITE_REGRESSION", "HOLD_NOT_PERFORMED",
 "NOT_MEASURED_NO_TRACKER", "NOT_YET_DEPLOYED_OR_ELAPSED",
 "OPEN_PARTIAL_EVIDENCE", "ANALYTICS_GAP"}

def load(root: Path, rel: str, issues: list[str]):
    try:
        return json.loads((root / rel).read_text(encoding="utf-8"))
    except (OSError, UnicodeError, ValueError) as err:
        issues.append(rel + ": " + str(err))
        return {}

def check(root: Path = ROOT, data: dict | None = None, prose: str | None = None) -> list[str]:
    issues = []
    a = data if data is not None else load(root, SNAPSHOT, issues)
    if a.get("schema") != "studio-attention/gsc-november25-and-ai-readiness/1":
        issues.append("attention snapshot schema missing")
    if a.get("brand") != "Аудио-Реклама•ru" or a.get("scope") != "knowledge_only":
        issues.append("canonical studio identity or scope drift")
    if a.get("snapshot_date") != "2026-11-30":
        issues.append("source observation date drift")
    src = a.get("source", {})
    if not isinstance(src, dict) or src.get("property") != SITE + "/":
        issues.append("wrong Search Console canonical property")
    if (src.get("date_start"), src.get("date_end")) != ("2026-11-01", "2026-11-25"):
        issues.append("search window changed without new evidence collection")
    for field, value in {
        "query_rows_returned": 2895, "page_rows_returned": 604,
        "query_rows_clicks_sum": 540, "query_rows_impressions_sum": 62333,
        "page_rows_clicks_sum": 1787, "page_rows_impressions_sum": 137557,
    }.items():
        if src.get(field) != value:
            issues.append("unverified GSC change: " + field)
    ps = a.get("pages", [])
    qs = a.get("queries", [])
    if not isinstance(ps, list) or len(ps) != 8 or not isinstance(qs, list) or len(qs) != 9:
        return issues + ["selected evidence rows missing"]
    if len({x.get("id") for x in ps}) != len(ps) or len({x.get("query") for x in qs}) != len(qs):
        issues.append("duplicate selected evidence identity")
    expected = {
        "FILM-EDITORIAL": (362, 22649),
        "VIDEO-HOWTO": (83, 3712),
        "EN-VOICES": (57, 564),
        "CHRONOMER": (14, 12309),
        "AUDIOBOOK": (31, 216),
    }
    by_id = {p["id"]: p for p in ps}
    for key, pair in expected.items():
        p = by_id.get(key, {})
        if (p.get("clicks"), p.get("impressions")) != pair:
            issues.append(key + ": primary GSC evidence mutated")
    for p in ps:
        u = urlparse(p.get("url", ""))
        if u.scheme != "https" or u.hostname != "www.audio-reclama.ru":
            issues.append("unexpected URL in official studio search sample")
        if p.get("ai_mentions") != "UNKNOWN" or p.get("buyer_actions_or_orders") != "UNKNOWN":
            issues.append(p.get("id", "?") + ": fabricated AI mentions or customer orders")
        if p.get("status") != "MEASURED_ORGANIC_SEARCH_ONLY":
            issues.append(p.get("id", "?") + ": misleading measurement kind")
        if not isinstance(p.get("ctr"), (float, int)) or not isinstance(p.get("impressions"), int):
            issues.append("missing numeric page evidence")
        elif abs(p.get("ctr", 0) - (p["clicks"] / p["impressions"])) > 0.00015:
            issues.append(p.get("id", "?") + ": GSC percentage inconsistent")
    for q in qs:
        if q.get("ai_response_prompt_executed") is not False:
            issues.append("organic query fabricated as AI answer")
    seo = a.get("open_seo", {})
    if seo.get("configured_ai_visibility_tracker") is not False or seo.get("paid_tracking_authorized") is not False:
        issues.append("paid AI tracking falsely enabled")
    if seo.get("ai_mentions_measured") != 0 or seo.get("ai_citation_measurements") != 0:
        issues.append("fictional AI visibility observations")
    ga = a.get("secondary_source_checks", {}).get("google_analytics_4", {})
    if ga.get("returned_rows") != 0 or ga.get("interpretation") != "UNAVAILABLE_NOT_ZERO_TRAFFIC":
        issues.append("GA4 connector gap falsely converted to zero traffic")
    if a.get("site_status") != "HOLD":
        issues.append("unverified production release state")
    candidate = a.get("current_source_candidate", {})
    if (candidate.get("merge_request"),candidate.get("status"),candidate.get("pipeline")) != (
        174, "DRAFT_SOURCE_PATCH_NOT_PRODUCTION",
        "MISSING_CI_CONFIG_FILE_CANNOT_CLAIM_PASS"
    ):
        issues.append("site patch invented as released or tested")
    gates = {p.get("id"):p.get("status") for p in a.get("attention_all_green_gates", [])}
    if set(gates) != {"A1","A2","A3","A4","A5","A6","A7","A8"}:
        issues.append("eight attention gates missing")
    if len(set(gates.values()) - VALID_GATES):
        issues.append("unapproved ALL GREEN gate status")
    if gates.get("A3") != "BLOCKED_CI_AND_FULL_SITE_REGRESSION" or gates.get("A4") != "HOLD_NOT_PERFORMED" or gates.get("A5") != "NOT_MEASURED_NO_TRACKER":
        issues.append("real blocked gates falsely marked green")
    try:
        md = prose if prose is not None else (root / GUIDE).read_text(encoding="utf-8")
    except (OSError, UnicodeError) as err:
        issues.append("readable report missing " + str(err))
        md = ""
    for needle in ("ALL GREEN внимания", "12 309", "22 649", "Missing CI config file", "NOT_MEASURED_NO_TRACKER", "HOLD"):
        if needle not in md.replace("\u202f", " ").replace("\u00a0", " "):
            issues.append("readable audit lost disclaimer/evidence: " + needle)
    return issues

def main(args: list[str]) -> int:
    if args not in ([], ["validate"]):
        print("Usage: python tools/check_attention_gsc_november.py validate", file=sys.stderr)
        return 2
    errors = check()
    for err in errors: print("FAIL:", err)
    if errors: return 1
    print("PASS: dated first-party search data, eight source and release gates, scope/privacy boundaries")
    print("NOT GREEN: consumer AI mentions, comparator, site rollout, new CTR, qualified leads, customer orders")
    return 0

if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
