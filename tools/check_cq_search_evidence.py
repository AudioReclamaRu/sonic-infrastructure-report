#!/usr/bin/env python3
"""Read-only Search Console page evidence join for the 136-CQ studio answer graph.

Search Console gives PAGE visibility, not per-CQ demand or AI answer mentions.
No traffic may be summed across answer packets that share a single page.
"""
from __future__ import annotations

import argparse
import json
from datetime import date
from pathlib import Path
from urllib.parse import urlsplit
import sys

ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from tools.agent_answer_packet import (
    ROOT, PacketError, check_graph as check_answer_graph, load_sources as load_answer_sources,
    make_packet,
)

SNAPSHOT = "ops/ai-discoverability/GSC_CQ_ROUTE_BASELINE_2026-11-26.v1.json"
PREVIOUS = "ops/ai-discoverability/RECENT_SERVICE_ROUTE_SEARCHCONSOLE_OBSERVATION.json"
REGISTRY = "ops/ai-discoverability/SERVICE_ROUTE_REGISTRY.json"
SCHEMA = "studio/cq-organic-search-observation/1"


def _read(root: Path, rel: str) -> dict:
    try:
        data = json.loads((root / rel).read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise PacketError(f"{rel}: invalid source: {exc}") from exc
    if not isinstance(data, dict):
        raise PacketError(f"{rel}: JSON object required")
    return data


def load_sources(root: Path = ROOT) -> dict:
    return {"snapshot": _read(root, SNAPSHOT),
            "previous": _read(root, PREVIOUS),
            "registry": _read(root, REGISTRY),
            "answers": load_answer_sources(root)}


def _require(test: bool, message: str):
    if not test:
        raise PacketError(message)


def _official(url: object) -> bool:
    if not isinstance(url, str):
        return False
    parsed = urlsplit(url)
    return (parsed.scheme == "https"
            and parsed.netloc == "www.audio-reclama.ru"
            and parsed.query == "" and parsed.fragment == ""
            and parsed.username is None and parsed.password is None)


def _clean_urls(source: dict) -> tuple[dict, dict, dict]:
    j, prior, registry = source["snapshot"], source["previous"], source["registry"]
    pages = j.get("pages", [])
    _require(isinstance(pages, list) and len(pages) == 10, "exact 10 page observations required")
    _require(len({x.get("url") for x in pages}) == 10 and
             len({x.get("route_id") for x in pages}) == 10,
             "duplicate page URL or route ID")
    prev_pages = {p["url"]: p["route_id"] for p in prior.get("pages", [])}
    routes = {r["destination_url"]: r["id"] for r in registry.get("routes", [])}
    _require(set(prev_pages) == {x["url"] for x in pages},
             "selected page set must match the earlier authorized snapshot")
    observations = {}
    for p in pages:
        url = p["url"]
        _require(_official(url), f"{url}: unexpected website")
        _require(prev_pages.get(url) == p["route_id"] == routes.get(url),
                 f"{url}: route identity changed")
        clicks, impr = p.get("google_search_clicks"), p.get("google_search_impressions")
        ctr, position = p.get("google_search_ctr"), p.get("google_search_average_position")
        _require(isinstance(clicks, int) and not isinstance(clicks, bool) and clicks >= 0
                 and isinstance(impr, int) and not isinstance(impr, bool) and impr >= clicks
                 and impr > 0, f"{url}: impossible search count")
        _require(type(ctr) in (float, int) and abs((clicks / impr) - ctr) <= .00015,
                 f"{url}: CTR does not agree with clicks/impressions")
        _require(type(position) in (float, int) and position >= 1,
                 f"{url}: invalid average search position")
        _require(p.get("metric_granularity") == "EXACT_PAGE_ONLY_NO_CQ_ALLOCATION",
                 f"{url}: page metrics cannot be interpreted as CQ demand")
        observations[url] = p
    st, scope, source_meta = j.get("statistics", {}), j.get("scope", {}), j.get("source", {})
    total_clicks = sum(x["google_search_clicks"] for x in pages)
    total_impressions = sum(x["google_search_impressions"] for x in pages)
    _require((st.get("selected_pages"), st.get("clicks"), st.get("impressions")) ==
             (10, total_clicks, total_impressions), "wrong selected-page aggregate")
    _require(abs(st.get("weighted_ctr", -1) - total_clicks / total_impressions) < .00000002,
             "wrong aggregate click-through rate")
    _require(st.get("page_query_rows_returned") == 121 and
             st.get("page_query_rows_clicks_visible") == 41 and
             st.get("page_query_rows_impressions_visible") == 660 and
             st.get("selected_query_examples") == 25,
             "query-page sample evidence or denominators drifted")
    examples = j.get("selected_query_examples", [])
    _require(isinstance(examples, list) and len(examples) == 25,
             "selected query-page examples missing")
    unique_examples = set()
    for example in examples:
        key = (example.get("page"), example.get("query"))
        _require(key not in unique_examples, "duplicate selected query example")
        unique_examples.add(key)
        page = observations.get(example.get("page"))
        _require(page is not None and example.get("route_id") == page["route_id"],
                 "query-page example without exact measured page")
        _require(isinstance(example.get("query"), str) and example["query"].strip(),
                 "missing original search phrase")
        clicks, impressions = example.get("clicks"), example.get("impressions")
        _require(isinstance(clicks, int) and isinstance(impressions, int)
                 and 0 <= clicks <= impressions
                 and 0 < impressions <= page["google_search_impressions"],
                 "invalid query-page counts")
        _require(type(example.get("ctr")) in (float, int) and
                 abs(example["ctr"] - clicks / impressions) <= .00015,
                 "query example CTR mismatch")
        _require(example.get("scope") == "SELECTED_PAGE_QUERY_OBSERVATION_NOT_CQ_VOLUME",
                 "query-example cannot be converted into CQ-specific volume")
    _require(sum(e["clicks"] for e in examples) <= st["page_query_rows_clicks_visible"] and
             sum(e["impressions"] for e in examples) <= st["page_query_rows_impressions_visible"],
             "selected examples cannot exceed raw query-page rows")
    _require(j.get("schema") == "studio/verified-search-page-cq-join-input/1" and
             j.get("official_site") == "https://www.audio-reclama.ru" and
             j.get("brand") == "Аудио-Реклама•ru" and
             j.get("observed_on") == "2026-11-30",
             "snapshot identity or collection date drifted")
    _require(source_meta.get("property") == "https://www.audio-reclama.ru" + "/" and
             source_meta.get("connector") == "Windsor.ai searchconsole" and
             source_meta.get("type") == "GOOGLE_SEARCH_CONSOLE_CONNECTED_READ_ONLY" and
             source_meta.get("window_days") == 26 and
             source_meta.get("window_from") == "2026-11-01" and
             source_meta.get("window_to") == "2026-11-26",
             "Search Console property, window or read-only provenance altered")
    try:
        days = (date.fromisoformat(source_meta["window_to"]) -
                date.fromisoformat(source_meta["window_from"])).days + 1
        _require(days == 26, "date window length mismatch")
    except (ValueError, KeyError) as exc:
        raise PacketError(f"invalid date window: {exc}") from exc
    for field, expected in {
        "market": "PROPERTY_ALL_COUNTRIES_NOT_RU_ONLY",
        "traffic_kind": "GOOGLE_SEARCH_ANALYTICS_ONLY_NOT_AI_ANSWERS",
        "branded_split": "NOT_CLASSIFIED",
        "query_to_cq_attribution": "NOT_SUPPORTED",
        "page_to_cq_attribution": "ASSOCIATION_ONLY_NO_SPLIT",
        "lead_conversions": "NOT_MEASURED",
        "sales": "NOT_MEASURED",
        "old_snapshot_direct_trend": "NOT_COMPARABLE_DATES",
    }.items():
        _require(scope.get(field) == expected, f"invalid scope: {field}")
    ai, gate = j.get("ai_visibility", {}), j.get("release", {})
    _require(ai.get("configured") is False and ai.get("latest_run_id") is None
             and ai.get("neutral_answers_collected") == 0
             and ai.get("mention_rate") is None
             and ai.get("own_domain_citation_rate") is None
             and ai.get("collected_status") == "NOT_COLLECTED",
             "AI visibility data fabricated or unpaid tracker incorrectly enabled")
    _require(gate.get("website") == "HOLD" and gate.get("content_publish_authorized") is False
             and gate.get("independent_expert_review") == "NOT_EXECUTED",
             "unapproved website or human-review release")
    return observations, {x["route_id"]: x for x in pages}, routes


def make_search_evidence(query_id: str, data: dict) -> dict:
    observed, _, _ = _clean_urls(data)
    packet = make_packet(query_id, data["answers"])
    original = packet["live_site"]["source_router_service_url"]
    curated = packet["relevant_studio_context"]["curated_candidate_service_url"]
    question_url = packet["live_site"]["original_canonical_question_url"]
    relations = {}
    for url, role in (
        (original, "CANONICAL_SOURCE_QUESTION_ROUTE"),
        (curated, "CURATED_CANDIDATE_SERVICE_ROUTE"),
        (question_url, "QUESTION_CANONICAL_PAGE"),
    ):
        _require(_official(url), f"{query_id}: route not canonical official site")
        relations.setdefault(url, []).append(role)
    associations = []
    for url, roles in relations.items():
        p = observed.get(url)
        if p is None:
            continue
        associations.append({
            "url": url,
            "route_id": p["route_id"],
            "association_types": roles,
            "scope": "PAGE_METRICS_NOT_ATTRIBUTABLE_TO_THIS_CQ",
            "source_dimensions": ["page"],
            "source_property": data["snapshot"]["source"]["property"],
            "source_date_window": {"from": "2026-11-01", "to": "2026-11-26"},
            "page_search_metrics": {
                "clicks": p["google_search_clicks"],
                "impressions": p["google_search_impressions"],
                "ctr": p["google_search_ctr"],
                "average_position": p["google_search_average_position"],
            },
            "selected_page_query_examples": [
                {"query": example["query"],
                 "page_query_clicks": example["clicks"],
                 "page_query_impressions": example["impressions"],
                 "relationship_to_cq": "UNESTABLISHED_DO_NOT_ATTRIBUTE"}
                for example in data["snapshot"]["selected_query_examples"]
                if example["page"] == url
            ],
        })
    return {
        "schema": SCHEMA, "query_id": query_id,
        "question": packet["question"], "source_answer_id": packet["draft_answer"]["source_answer_id"],
        "snapshot_source": SNAPSHOT,
        "organic_search": {
            "status": ("EXACT_DESTINATION_PAGE_ASSOCIATION_FOUND"
                       if associations else "NO_EXACT_MATCH_IN_SELECTED_10_PAGE_SNAPSHOT"),
            "observed_page_associations": associations,
            "question_specific_clicks": None,
            "question_specific_impressions": None,
            "question_specific_search_volume": "NOT_MEASURED",
            "deduplication_rule": ("A source page may be shared by many CQs. Its metrics belong "
                                   "to the page only and must be counted ONCE per exact URL."),
            "search_property_country_scope": "ALL_COUNTRIES",
        },
        "ai_answers": {
            "tracked": False, "baseline": "NOT_COLLECTED", "consumer_ui_ru": "NOT_EXECUTED",
            "brand_mention_rate": None, "official_domain_citation_rate": None,
            "ai_competitor_gap": "UNKNOWN",
        },
        "conversions": {"qualified_leads": "NOT_MEASURED", "orders": "NOT_MEASURED"},
        "safety": {"automatic_client_reply_permitted": False,
                   "website_release": "HOLD",
                   "external_comparator": "NOT_EXECUTED"},
    }


def page_summary(data: dict) -> dict:
    observed, _, _ = _clean_urls(data)
    packets = [make_search_evidence(f"CQ-{i:03d}", data) for i in range(1, 137)]
    memberships = {url: set() for url in observed}
    for packet in packets:
        for a in packet["organic_search"]["observed_page_associations"]:
            memberships[a["url"]].add(packet["query_id"])
    totals = data["snapshot"]["statistics"]
    return {
        "schema": "studio/gsc-measurement-coverage/1",
        "window": {"from": "2026-11-01", "to": "2026-11-26"},
        "selected_page_level_totals": {
            "distinct_urls": 10, "clicks": totals["clicks"],
            "impressions": totals["impressions"], "ctr": totals["weighted_ctr"],
            "scope": "ONCE_PER_EXACT_URL_NOT_PER_CQ",
        },
        "joined_cqs": sum(bool(p["organic_search"]["observed_page_associations"]) for p in packets),
        "unjoined_cqs": sum(not p["organic_search"]["observed_page_associations"] for p in packets),
        "pages": [
            {"url": url, "route_id": p["route_id"],
             "observed_clicks": p["google_search_clicks"],
             "observed_impressions": p["google_search_impressions"],
             "linked_question_ids": sorted(memberships[url]),
             "scope": "RELATIONAL_INDEX_ONLY_NOT_CQ_METRICS"}
            for url, p in sorted(observed.items())
        ],
        "ai_brand_mentions": "NOT_MEASURED",
        "ai_citations": "NOT_MEASURED",
        "cross_period_comparison": "NOT_CALCULATED",
        "website_release": "HOLD",
    }


def check_graph(data: dict) -> tuple[int, int, int]:
    _clean_urls(data)
    count, psy = check_answer_graph(data["answers"])
    report = page_summary(data)
    _require(count == 136 and psy == 16, "original 136/16 evidence graph changed")
    _require(report["joined_cqs"] == 106 and report["unjoined_cqs"] == 30,
             "CQ-to-10-page association changed; inspect route drift")
    _require(sum(bool(p["linked_question_ids"]) for p in report["pages"]) == 8,
             "unexpected evidence page/CQ overlap")
    membership = {p["route_id"]: p["linked_question_ids"] for p in report["pages"]}
    _require(membership.get("presentation_voiceover_production") == ["CQ-089"] and
             membership.get("video_voiceover_production") == [f"CQ-{i:03d}" for i in range(90, 97)],
             "presentation/video route membership drift")
    _require(sum(p["observed_clicks"] for p in report["pages"]) == 46 and
             sum(p["observed_impressions"] for p in report["pages"]) == 1221,
             "page metrics incorrectly duplicated across CQ associations")
    return count, report["joined_cqs"], len(report["pages"])


def main(argv: list[str] | None = None, root: Path = ROOT) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    selected = parser.add_mutually_exclusive_group(required=True)
    selected.add_argument("--check", action="store_true", help="validate all 136 CQ joins")
    selected.add_argument("--query-id", help="display page evidence for an exact CQ")
    selected.add_argument("--pages", action="store_true", help="deduplicated page-level summary")
    args = parser.parse_args(argv)
    try:
        data = load_sources(root)
        if args.check:
            cqs, joins, pages = check_graph(data)
            print(f"PASS: {cqs} CQ drafts; {joins} exact selected-page associations; "
                  f"{pages} distinct GSC URLs; 0 AI answers, 0 web releases")
        elif args.pages:
            print(json.dumps(page_summary(data), ensure_ascii=False, sort_keys=True, indent=2))
        else:
            print(json.dumps(make_search_evidence(args.query_id, data),
                             ensure_ascii=False, sort_keys=True, indent=2))
        return 0
    except (PacketError, KeyError, TypeError) as exc:
        print(f"FAIL: {exc}")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
