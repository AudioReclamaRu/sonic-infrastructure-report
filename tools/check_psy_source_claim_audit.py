#!/usr/bin/env python3
"""Fail closed on unsourced psychoacoustic and unsafe marketing claims.

This validates DOCUMENTARY provenance, not full-text scientific truth.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
AUDIT_PATH = "research/psychoacoustics/data/psychoacoustics_source_claim_audit.v1.json"
CLAIMS_PATH = "research/psychoacoustics/data/psychoacoustics_claims.v1.json"
ATLAS_PATH = "research/psychoacoustics/PSY-003_COMBAT_PSYCHOACOUSTICS_EVIDENCE_ATLAS.md"
SAFE_COMMERCIAL_STATUSES = {
    "ALLOW_NARROW_TECHNICAL_DESCRIPTION",
    "HOLD_AS_SINGLE_CONFERENCE_SUMMARY",
    "HOLD_DIRECT_EFFECT_UNVERIFIED",
    "MANDATORY_TRADEOFF_DISCLOSURE",
    "MANDATORY_NULL_RESULT_DISCLOSURE",
    "BLOCK_UNIVERSAL_FREQUENCY_CLAIM",
    "BLOCK_AGE_TARGETING",
    "BLOCK_MEDICAL_MARKETING",
    "BLOCK_EXPOSURE_EXPERIMENTS",
    "BLOCK_BEHAVIOUR_PROMISE",
    "BLOCK_COVERT_MANIPULATION",
}
SENSITIVE = {
    "PSY-P06": "HOLD_AS_SINGLE_CONFERENCE_SUMMARY",
    "PSY-P09": "HOLD_DIRECT_EFFECT_UNVERIFIED",
    "PSY-P11": "MANDATORY_TRADEOFF_DISCLOSURE",
    "PSY-P13": "MANDATORY_NULL_RESULT_DISCLOSURE",
    "PSY-P14": "BLOCK_UNIVERSAL_FREQUENCY_CLAIM",
    "PSY-P16": "BLOCK_AGE_TARGETING",
    "PSY-P17": "BLOCK_MEDICAL_MARKETING",
    "PSY-P18": "BLOCK_MEDICAL_MARKETING",
    "PSY-P19": "BLOCK_EXPOSURE_EXPERIMENTS",
    "PSY-P20": "BLOCK_EXPOSURE_EXPERIMENTS",
    "PSY-P21": "BLOCK_EXPOSURE_EXPERIMENTS",
    "PSY-P22": "BLOCK_BEHAVIOUR_PROMISE",
    "PSY-P23": "BLOCK_COVERT_MANIPULATION",
}
SOURCE_TYPES = {
    "TECHNICAL_STANDARD_OR_RECOMMENDATION",
    "HEALTH_GUIDANCE",
    "CONFERENCE_LAY_SUMMARY",
    "PROFESSIONAL_POLICY",
    "REVIEW",
    "EXPOSURE_GUIDELINE_EVIDENCE_STATEMENT",
    "RESEARCH_PUBLICATION",
}
ALLOWED_ACCESS = {
    "PUBLISHER_ABSTRACT_OR_LISTING",
    "SEARCH_INDEXED_ABSTRACT_OR_EXCERPT",
    "REPOSITORY_INDEXED_ABSTRACT_HTTP_429_ON_DIRECT_OPEN",
    "PUBLISHER_INDEXED_ABSTRACT_HTTP_403_ON_DIRECT_OPEN",
}


def read_sources(root: Path = ROOT):
    return {
        "audit": json.loads((root / AUDIT_PATH).read_text(encoding="utf-8")),
        "claims": json.loads((root / CLAIMS_PATH).read_text(encoding="utf-8")),
        "atlas": (root / ATLAS_PATH).read_text(encoding="utf-8"),
    }


def validate(root: Path = ROOT, sources=None) -> list[str]:
    d = read_sources(root) if sources is None else sources
    a, claims, atlas = d["audit"], d["claims"], d["atlas"]
    errors = []
    bibliography = a.get("bibliography", [])
    reviews = a.get("claims", [])
    source_ids = [s.get("id") for s in bibliography]
    claim_ids = [c.get("claim_id") for c in reviews]
    expected_sources = {f"S{i:02d}" for i in range(1, 35)}
    expected_claims = {f"PSY-P{i:02d}" for i in range(1, 25)}
    if len(bibliography) != 34 or set(source_ids) != expected_sources or len(set(source_ids)) != 34:
        errors.append("exact 34 unique Sxx source identifiers required")
    if len(reviews) != 24 or set(claim_ids) != expected_claims or len(set(claim_ids)) != 24:
        errors.append("exact 24 unique PSY claim identifiers required")
    registry = {c["id"]: c for c in claims.get("claims", [])}
    if len(registry) != 24 or set(registry) != expected_claims:
        errors.append("source claim registry IDs drifted")
    atlas_sources = {
        id_: url
        for id_, url in re.findall(
            r"^- \[(S\d\d)\] .*? — (https?://\S+) — ",
            atlas,
            flags=re.MULTILINE,
        )
    }
    if set(atlas_sources) != expected_sources:
        errors.append("atlas bibliography source list drifted")
    for s in bibliography:
        ident = s.get("id")
        if s.get("url") != atlas_sources.get(ident):
            errors.append(f"{ident}: bibliography URL differs from canonical atlas")
        if not s.get("confirmed_title_or_publisher_label") or not s.get("source_description"):
            errors.append(f"{ident}: missing source metadata")
        if s.get("source_kind") not in SOURCE_TYPES:
            errors.append(f"{ident}: invalid source kind")
        if s.get("access_scope") not in ALLOWED_ACCESS:
            errors.append(f"{ident}: unknown access limitation")
        for field in ("metadata_review", "full_text_verification", "expert_signoff", "last_checked"):
            value = s.get(field)
            valid = {
                "metadata_review": "PUBLIC_METADATA_OR_ABSTRACT_CHECKED",
                "full_text_verification": "NOT_EXECUTED",
                "expert_signoff": "NOT_EXECUTED",
                "last_checked": "2026-11-30",
            }[field]
            if value != valid:
                errors.append(f"{ident}: unsupported source verification promotion {field}")
    by_source = {s["id"]: s for s in bibliography}
    if by_source.get("S12", {}).get("source_kind") != "CONFERENCE_LAY_SUMMARY":
        errors.append("S12 is a conference lay summary, not a peer-reviewed study")
    if by_source.get("S16", {}).get("source_kind") != "REVIEW":
        errors.append("S16 is an auditory attention review, not direct novelty testing")
    if by_source.get("S32", {}).get("source_kind") != "PROFESSIONAL_POLICY":
        errors.append("S32 is an ASA safety policy, not an experiment")
    if by_source.get("S21", {}).get("access_scope") != "PUBLISHER_INDEXED_ABSTRACT_HTTP_403_ON_DIRECT_OPEN":
        errors.append("S21 inaccessible full text must remain explicit")
    for c in reviews:
        ident = c.get("claim_id")
        reference = registry.get(ident)
        if reference is None:
            errors.append(f"{ident}: no canonical claim")
            continue
        if c.get("topic") != reference.get("topic"):
            errors.append(f"{ident}: claim topic diverged")
        if c.get("evidence_grade_after_review") != reference.get("evidence"):
            errors.append(f"{ident}: grade diverges from source registry")
        sids = c.get("source_ids", [])
        if not sids or len(sids) != len(set(sids)) or any(sid not in by_source for sid in sids):
            errors.append(f"{ident}: missing, duplicate or invalid source references")
        if not isinstance(c.get("exact_supported_inference"), str) or len(c["exact_supported_inference"]) < 40:
            errors.append(f"{ident}: source-bounded inference missing")
        if not isinstance(c.get("application_limits"), str) or len(c["application_limits"]) < 40:
            errors.append(f"{ident}: limitations missing")
        if c.get("commercial_policy") not in SAFE_COMMERCIAL_STATUSES:
            errors.append(f"{ident}: unsafe commercial claim permission")
        if ident in SENSITIVE and c.get("commercial_policy") != SENSITIVE[ident]:
            errors.append(f"{ident}: mandatory safety/review disposition altered")
        for field in ("full_text_review", "human_expert_review", "studio_study"):
            if c.get(field) != "NOT_EXECUTED":
                errors.append(f"{ident}: simulated completed validation {field}")
        if c.get("checked_on") != "2026-11-30":
            errors.append(f"{ident}: provenance date drifted")
    if registry.get("PSY-P06", {}).get("evidence") != "C":
        errors.append("PSY-P06 cannot be B evidence from conference lay summary")
    if registry.get("PSY-P09", {}).get("evidence") != "C":
        errors.append("PSY-P09 cannot be B evidence from conceptual review")
    for ident, terms in {
        "PSY-P11": ("распознаван", "ухудш"),
        "PSY-P13": ("усреднен", "не выявлено"),
        "PSY-P19": ("умерен", "очень низ"),
        "PSY-P24": ("размер", "не показало"),
    }.items():
        text = registry.get(ident, {}).get("statement", "").lower()
        if not all(term in text for term in terms):
            errors.append(f"{ident}: essential null/tradeoff evidence lost")
    extra = {c["claim_id"]: c.get("supplementary_source_urls", []) for c in reviews}
    if "https://pmc.ncbi.nlm.nih.gov/articles/PMC5051627/" not in extra.get("PSY-P14", []):
        errors.append("true whispered phonation source must remain identifiable")
    if "https://www.nidcd.nih.gov/health/age-related-hearing-loss" not in extra.get("PSY-P16", []):
        errors.append("age-related hearing source must remain identifiable")
    stats = a.get("statistics", {})
    if any(stats.get(key) != value for key, value in {
        "atlas_source_count": 34, "claim_count": 24, "publisher_or_index_metadata_checked": 34,
        "independent_full_text_reviews": 0, "expert_signoffs": 0, "studio_human_experiments": 0,
        "website_changes": 0,
    }.items()):
        errors.append("audit statistics must not represent unperformed verification")
    gate = a.get("publication_gate", {})
    if (gate.get("website") != "HOLD"
            or gate.get("full_text_sources") != "NOT_EXECUTED"
            or gate.get("independent_domain_expert") != "NOT_EXECUTED"
            or any(gate.get(k) != "BLOCKED" for k in (
                "health_claims", "subliminal_persuasion", "high_intensity_or_ultrasound_experiments"))):
        errors.append("unsafe source-gate or website publication promotion")
    if a.get("scope") != "knowledge_only" or a.get("official_site") != "https://www.audio-reclama.ru":
        errors.append("brand/website scope violation")
    return errors


def main():
    import sys
    if sys.argv[1:] not in ([], ["validate"]):
        raise SystemExit("usage: python tools/check_psy_source_claim_audit.py validate")
    errors = validate()
    if errors:
        print("\n".join("FAIL: " + e for e in errors))
        raise SystemExit(1)
    print("PASS: 34 metadata/abstract source records, 24 bounded claims, zero fabricated reviews or dangerous experiments")


if __name__ == "__main__":
    main()
