#!/usr/bin/env python3
"""Fail-closed integrity of seven high-risk primary-source reading decisions.

A passing validation proves traceable data and conservative boundaries, not scientific truth.
"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DETAIL_PATH = "research/psychoacoustics/data/psychoacoustics_priority_source_review.v1.json"
AUDIT_PATH = "research/psychoacoustics/data/psychoacoustics_source_claim_audit.v1.json"
CLAIMS_PATH = "research/psychoacoustics/data/psychoacoustics_claims.v1.json"

EXPECTED = {
    "PSY-P06": ("S12", "ORIGINAL_CONFERENCE_LAY_TEXT_READ", "HOLD_AS_SINGLE_CONFERENCE_SUMMARY"),
    "PSY-P09": ("S16", "INDEXED_ARTICLE_ABSTRACT_AND_EXCERPTS", "HOLD_DIRECT_EFFECT_UNVERIFIED"),
    "PSY-P11": ("S19", "PUBLISHER_ABSTRACT_AND_PUBMED_RECORD", "MANDATORY_TRADEOFF_DISCLOSURE"),
    "PSY-P13": ("S22", "OPEN_ACCESS_ORIGINAL_METHODS_RESULTS_DISCUSSION_INSPECTED", "MANDATORY_NULL_RESULT_DISCLOSURE"),
    "PSY-P19": ("S27", "PUBMED_SYSTEMATIC_REVIEW_ABSTRACT", "BLOCK_EXPOSURE_EXPERIMENTS"),
    "PSY-P23": ("S25", "PUBLISHER_ABSTRACT_RESTRICTED_ARTICLE", "BLOCK_COVERT_MANIPULATION"),
    "PSY-P24": ("S34", "OPEN_ACCESS_ORIGINAL_METHODS_RESULTS_DISCUSSION_INSPECTED", "ALLOW_NARROW_TECHNICAL_DESCRIPTION"),
}
MUST_RETAIN = {
    "PSY-P06": ["two selected", "not independently"],
    "PSY-P09": ["not a primary", "no experimentally"],
    "PSY-P11": ["low", "medium", "high"],
    "PSY-P13": ["averaging", "did not significantly", "formant"],
    "PSY-P19": ["39", "three randomized", "very low"],
    "PSY-P23": ["motivation", "no statistically significant"],
    "PSY-P24": ["size", "could not exclude", "p=0.594"],
}


def read_sources(root: Path = ROOT):
    return {
        "priority": json.loads((root / DETAIL_PATH).read_text(encoding="utf-8")),
        "audit": json.loads((root / AUDIT_PATH).read_text(encoding="utf-8")),
        "claims": json.loads((root / CLAIMS_PATH).read_text(encoding="utf-8")),
    }


def validate(root: Path = ROOT, sources=None) -> list[str]:
    d = read_sources(root) if sources is None else sources
    priority, audit, claims = d["priority"], d["audit"], d["claims"]
    errors = []
    records = priority.get("records", [])
    ids = [r.get("claim_id") for r in records]
    if len(records) != 7 or len(ids) != len(set(ids)) or set(ids) != set(EXPECTED):
        errors.append("seven exact unique priority claims are mandatory")
    original_bib = {s["id"]: s for s in audit.get("bibliography", [])}
    original_claims = {s["id"]: s for s in claims.get("claims", [])}
    original_links = {s["claim_id"]: s for s in audit.get("claims", [])}
    summary = priority.get("counts", {})
    required_counts = {
        "priority_claims": 7,
        "article_primary_main_text_inspected": 2,
        "conference_lay_text_inspected": 1,
        "abstract_or_excerpts_only": 4,
        "independent_expert_reviews": 0,
        "independent_raw_data_replications": 0,
        "participants_recruited_by_studio": 0,
    }
    for key, value in required_counts.items():
        if summary.get(key) != value:
            errors.append(f"unsupported document scope/count: {key}")
    access_counts = {
        "article_primary_main_text_inspected": 0,
        "conference_lay_text_inspected": 0,
        "abstract_or_excerpts_only": 0,
    }
    for r in records:
        ident = r.get("claim_id")
        if ident not in EXPECTED:
            errors.append(f"{ident}: unknown claim")
            continue
        bib_id, access, policy = EXPECTED[ident]
        if (r.get("source_id"), r.get("access_level"), r.get("marketing_policy")) != (bib_id, access, policy):
            errors.append(f"{ident}: source/access/policy mismatch")
        if bib_id not in original_bib:
            errors.append(f"{ident}: source missing from prior bibliography")
        if r.get("source_id") not in original_links[ident]["source_ids"]:
            errors.append(f"{ident}: source not attached to canonical claim")
        if r.get("source_url") != original_bib.get(bib_id, {}).get("url"):
            # Original publisher URLs in the prior atlas are immutable; exceptions
            # require a separate preserved alternative URL, not overwriting source.
            approved_aliases = {
                "S19": "https://www.mdpi.com/2227-9032/13/23/3033",
                "S22": "https://www.nature.com/articles/s41598-024-61064-9",
                "S25": "https://journals.sagepub.com/doi/10.1177/17470218261442535",
            }
            if r.get("source_url") != approved_aliases.get(bib_id):
                errors.append(f"{ident}: ungrounded primary source URL")
        if not isinstance(r.get("doi"), str) and ident not in ("PSY-P06",):
            errors.append(f"{ident}: missing DOI")
        if original_claims.get(ident, {}).get("evidence") != original_links.get(ident, {}).get("evidence_grade_after_review"):
            errors.append(f"{ident}: mismatch with claim grade")
        for field in ("method_scope", "supported_inference", "negative_or_null_finding", "precise_limitation"):
            if not isinstance(r.get(field), str) or len(r[field]) < 70:
                errors.append(f"{ident}: insufficient evidence field {field}")
        check_text = (r.get("method_scope", "") + " " + r.get("supported_inference", "") +
                      " " + r.get("negative_or_null_finding", "") + " " +
                      r.get("precise_limitation", "")).lower()
        for term in MUST_RETAIN[ident]:
            if term not in check_text:
                errors.append(f"{ident}: required counter-evidence missing: {term}")
        negative_rules = {
            "PSY-P11": ("decreased", "improved"),
            "PSY-P13": ("null attractiveness", "non-significant"),
            "PSY-P19": ("not establish", "nor justify"),
            "PSY-P23": ("no statistically significant",),
            "PSY-P24": ("size condition was null", "could not exclude"),
        }
        negative_text = r.get("negative_or_null_finding", "").lower()
        for term in negative_rules.get(ident, ()):
            if term not in negative_text:
                errors.append(f"{ident}: mandatory negative-result disclosure missing: {term}")
        if r.get("scientific_status") != "PARTIAL_SOURCE_REVIEW_NOT_PEER_SIGNOFF":
            errors.append(f"{ident}: unsupported scientific certification")
        if access.startswith("OPEN_ACCESS_ORIGINAL"):
            access_counts["article_primary_main_text_inspected"] += 1
        elif access == "ORIGINAL_CONFERENCE_LAY_TEXT_READ":
            access_counts["conference_lay_text_inspected"] += 1
        else:
            access_counts["abstract_or_excerpts_only"] += 1
    for key, count in access_counts.items():
        if summary.get(key) != count:
            errors.append(f"source access classes miscounted: {key}")
    by_id = {r["claim_id"]: r for r in records}
    measurements = by_id.get("PSY-P11", {}).get("measurements", {})
    expected_p11 = {"low": (95.2, 87.5), "medium": (81.1, 62.0), "high": (81.4, 89.0)}
    if measurements.get("participants") != 77 or measurements.get("appeal_mean_difference") != 0.51 or measurements.get("appeal_ci95") != [0.37, 0.64]:
        errors.append("P11 source numbers/CI inconsistent")
    for band, (old, new) in expected_p11.items():
        p = measurements.get("recognition_percentage", {}).get(band, {})
        if p.get("traditional") != old or p.get("refined") != new:
            errors.append(f"P11 source recognition changed: {band}")
    if measurements.get("recognition_percentage", {}).get("high", {}).get("refined", 0) <= measurements.get("recognition_percentage", {}).get("high", {}).get("traditional", 0):
        errors.append("P11 favorable high-priority result cannot be suppressed")
    mm = by_id.get("PSY-P24", {}).get("measurements", {})
    for key, value in {
        "p_value_elevation": 0.015,
        "p_value_lightness": 0.006,
        "p_value_size": 0.168,
        "p_value_size_replication_1": 0.132,
        "p_value_size_replication_2": 0.594,
    }.items():
        if mm.get(key) != value:
            errors.append(f"P24 primary-source p-value changed: {key}")
    g = priority.get("gates", {})
    if g.get("site_publication") != "HOLD" or g.get("independent_domain_expert") != "NOT_EXECUTED" or g.get("original_studio_study") != "NOT_EXECUTED" or g.get("full_text_of_all_34") != "NOT_EXECUTED":
        errors.append("false site/scientific release claim")
    if any(g.get(key) != "BLOCKED" for key in ("commercial_health_promise", "covert_priming", "unsafe_sound_exposure")):
        errors.append("unsafe client application unlocked")
    if priority.get("reviewer_type") != "AI_SECOND_PASS_DOCUMENTARY_READER_NOT_INDEPENDENT_DOMAIN_EXPERT" or priority.get("scope") != "RESEARCH_ONLY_NO_WEBSITE_CHANGE" or priority.get("official_site") != "https://www.audio-reclama.ru":
        errors.append("reviewer/site boundary violated")
    return errors


def main():
    import sys
    if sys.argv[1:] not in ([], ["validate"]):
        raise SystemExit("usage: python tools/check_psy_priority_source_review.py validate")
    errors = validate()
    if errors:
        print("\n".join("FAIL: " + e for e in errors))
        raise SystemExit(1)
    print("PASS 7 prioritized evidence links, 2 original full articles inspected, 1 conference summary, 4 abstracts/excerpts; all scientific gates remain explicit")


if __name__ == "__main__":
    main()
