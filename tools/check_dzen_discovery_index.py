#!/usr/bin/env python3
"""Check owner-supplied Dzen discovery snapshot against the prior 40-article map.

Structural checks only: no live Dzen access, article full-text reading, rights
clearance, factual claim validation, or public-site publication is implied.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CURRENT = Path("knowledge/DZEN_116_ARTICLES_172_VIDEOS_DISCOVERY.v1.json")
PRIOR = Path("knowledge/DZEN_40_ARCHIVE_MAP.v1.json")
ARTICLE_RE = re.compile(r"^https://dzen\.ru/a/[A-Za-z0-9_-]+$")
VIDEO_RE = re.compile(r"^https://dzen\.ru/video/watch/[a-fA-F0-9]+$")
ALLOWED_TOPICS = {
    "TRANSLATION_LOCALIZATION", "IVR_TELEPHONY", "ADVERTISEMENT_COPY",
    "VOICE_PRODUCTION", "RADIO_MEDIA", "CULTURE_OF_VOICE", "UNCLASSIFIED",
}


def check(index: dict, prior: dict) -> list[str]:
    errors: list[str] = []
    articles, videos, previous = (
        index.get("articles"), index.get("videos"), prior.get("items")
    )
    if not all(isinstance(a, list) for a in (articles, videos, previous)):
        return ["archive data arrays missing or malformed"]
    if index.get("schema") != "studio-canonical-kb/dzen-editorial-discovery/1":
        errors.append("invalid discovery schema")
    if index.get("brand") != "Аудио-Реклама•ru":
        errors.append("brand mismatch")
    if index.get("owner_snapshot") != "2026-10-01":
        errors.append("wrong source snapshot date")
    if index.get("source_location", "").find("ChatGPT Library") == -1:
        errors.append("source provenance missing")
    if index.get("live_site_direct_retrieval") != "FAILED_NON_RETRYABLE_2026-11-30":
        errors.append("unsupported live verification status")
    if index.get("article_count") != len(articles) or len(articles) != 116:
        errors.append("article count mismatch")
    if index.get("video_count") != len(videos) or len(videos) != 172:
        errors.append("video count mismatch")
    if index.get("article_body_imported_count") != 0:
        errors.append("claim of importing full article bodies is unsupported")
    if index.get("prior_40_map_path") != PRIOR.as_posix():
        errors.append("prior 40-audit path drift")
    if len(previous) != 40:
        errors.append("prior audit requires 40 records")
    previous_by_url = {r.get("article_url"): r.get("id") for r in previous if isinstance(r, dict)}
    if len(previous_by_url) != len(previous):
        errors.append("duplicate source URLs in prior 40-article map")

    urls: set[str] = set()
    excerpts = 0
    overlap = set()
    for pos, entry in enumerate(articles, 1):
        if not isinstance(entry, dict):
            errors.append(f"article #{pos}: invalid row")
            continue
        aid = f"DZA-{pos:03d}"
        if entry.get("id") != aid or entry.get("archive_order") != pos:
            errors.append(f"{aid}: ID/order mismatch")
        url = entry.get("url")
        if not isinstance(url, str) or not ARTICLE_RE.fullmatch(url):
            errors.append(f"{aid}: invalid article URL")
        elif url in urls:
            errors.append(f"{aid}: duplicate article URL")
        urls.add(url)
        if not isinstance(entry.get("title"), str) or not entry["title"].strip():
            errors.append(f"{aid}: missing title")
        length = entry.get("intro_excerpt_characters")
        if not isinstance(length, int) or length < 0:
            errors.append(f"{aid}: invalid intro length")
            length = 0
        if entry.get("read_state") != ("INTRO_EXCERPT_ONLY" if length > 0 else "TITLE_URL_ONLY"):
            errors.append(f"{aid}: false excerpt status")
        if length > 0:
            excerpts += 1
        if entry.get("full_text_verified") is not False or entry.get("full_article_text_in_manifest") is not False:
            errors.append(f"{aid}: full-text status was promoted without evidence")
        if entry.get("source_evidence") != "OWNER_EDITOR_SNAPSHOT_2026-10-01":
            errors.append(f"{aid}: source provenance drift")
        labels = entry.get("topic_labels_from_title_only")
        if (not isinstance(labels, list) or not labels or
                len(labels) != len(set(labels)) or not set(labels) <= ALLOWED_TOPICS):
            errors.append(f"{aid}: invalid topic tags")
        expected = previous_by_url.get(url)
        if entry.get("old_40_audit_id") != expected:
            errors.append(f"{aid}: 40-audit crosswalk drift")
        if expected is not None:
            overlap.add(url)

    if index.get("article_intro_excerpt_available_count") != excerpts:
        errors.append("intro-excerpt count mismatch")
    seen_video: set[str] = set()
    for pos, video in enumerate(videos, 1):
        vid = f"DZV-{pos:03d}"
        if not isinstance(video, dict):
            errors.append(f"{vid}: invalid row")
            continue
        if video.get("id") != vid or video.get("archive_order") != pos:
            errors.append(f"{vid}: ID/order mismatch")
        url = video.get("url")
        if not isinstance(url, str) or not VIDEO_RE.fullmatch(url):
            errors.append(f"{vid}: invalid video URL")
        elif url in seen_video:
            errors.append(f"{vid}: duplicate video URL")
        seen_video.add(url)
        if not isinstance(video.get("title"), str) or not video["title"].strip():
            errors.append(f"{vid}: missing title")
        if video.get("full_media_reviewed") is not False or video.get("read_state") != "TITLE_URL_ONLY":
            errors.append(f"{vid}: false video review status")

    unmatched = {url for url in previous_by_url if url not in urls}
    documented = index.get("old_40_unmatched_urls")
    if not isinstance(documented, list):
        errors.append("missing audit mismatch list")
        documented = []
    else:
        documented_urls = {x.get("url") for x in documented if isinstance(x, dict)}
        if documented_urls != unmatched or len(documented_urls) != len(documented):
            errors.append("unmatched prior-audit URLs drift")
    if index.get("matched_prior_40_count") != len(overlap):
        errors.append("matched 40-article count drift")
    if index.get("unmatched_prior_40_count") != len(unmatched):
        errors.append("unmatched 40-article count drift")
    if len(overlap) != 22 or len(unmatched) != 18:
        errors.append("october/november historical crosswalk no longer matches verified snapshot")
    return errors


def main() -> int:
    if sys.argv[1:] not in ([], ["validate"]):
        print("Usage: python tools/check_dzen_discovery_index.py validate", file=sys.stderr)
        return 2
    try:
        index = json.loads((ROOT / CURRENT).read_text(encoding="utf-8"))
        prior = json.loads((ROOT / PRIOR).read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        print("FAIL: unable to load archive maps:", exc)
        return 1
    errors = check(index, prior)
    for err in errors:
        print("FAIL:", err)
    if errors:
        print("Dzen discovery integrity FAILED:", len(errors))
        return 1
    print("Dzen discovery structure PASS: 116 article URLs, 172 video URLs; 22 links to older 40-audit.")
    print("No full article reads or live Dzen pages are certified by this test.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
