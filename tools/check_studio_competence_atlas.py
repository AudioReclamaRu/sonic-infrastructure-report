#!/usr/bin/env python3
"""Fail-closed structural and epistemic contract for the studio competence atlas.

This validates internal references and published-evidence boundaries.
A passing result does NOT verify current offer, website availability, rights,
scientific effects, client permission, individual audio playback or a site release.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path
from urllib.parse import urlparse

try:
    from . import engineering_stage_context as engineering
except ImportError:
    import engineering_stage_context as engineering

ROOT = Path(__file__).resolve().parents[1]
ATLAS = "knowledge/STUDIO_COMPETENCE_ATLAS.v1.json"
SOURCES = "knowledge/STUDIO_COMPETENCE_SOURCE_LEDGER.v1.json"
CASES = "knowledge/STUDIO_COMPETENCE_CASES.v1.json"
DOC = "knowledge/STUDIO_COMPETENCE_ATLAS_2026-11-30.md"
ROUTES = "ops/ai-discoverability/SERVICE_ROUTE_REGISTRY.json"

BRAND = "Аудио-Реклама•ru"
SITE = "https://www.audio-reclama.ru"
VALID_STATUSES = {
    "SERVICE_AND_CASE", "SERVICE_LISTED", "PROCESS_PUBLISHED",
    "CASE_DOCUMENTED", "PORTFOLIO_EXAMPLE", "OWNER_ATTESTED_AND_PUBLIC_DEMOS",
    "EDITORIAL_RESEARCH_ONLY",
}
PUBLIC_CASE_TYPES = {
    "NAMED_PROJECT_PAGE", "FIRST_PARTY_SERVICE_EXAMPLE", "HOME_FEATURED_CARD",
    "PUBLIC_AUDIO_SAMPLE", "PUBLIC_AUDIOVISUAL_SAMPLE", "PUBLIC_VIDEO_SAMPLE",
    "PUBLIC_PRESENTATION_SAMPLE",
}
CASE_EXPLICIT_EXAMPLES = {
    "CASE-002": "ABBYY",
    "CASE-004": "Внуково",
    "CASE-011": "Нижегородский государственный художественный музей",
    "CASE-013": "Moscow Business School",
    "CASE-015": "Зоопарк",
    "CASE-016": "Музейный город",
    "CASE-017": "Вашингтон",
    "CASE-018": "Axalta",
    "CASE-019": "Иркутскэнерго",
    "CASE-020": "Папа Джонс",
    "CASE-021": "Физика 7",
    "CASE-022": "Бельтион",
    "CASE-023": "Князь",
    "CASE-024": "EXEN",
    "CASE-025": "CAAS",
    "CASE-026": "Корпоративное радио",
    "CASE-027": "IGLA",
}


def read(root: Path, relative: str, issues: list[str]) -> dict:
    try:
        data = json.loads((root / relative).read_text(encoding="utf-8"))
        if not isinstance(data, dict):
            raise ValueError("JSON root must be object")
        return data
    except (OSError, UnicodeError, ValueError) as exc:
        issues.append(relative + ": unreadable: " + str(exc))
        return {}


def url_ok(value: object, allow_owner_null: bool = False) -> bool:
    if value is None:
        return allow_owner_null
    if not isinstance(value, str):
        return False
    parsed = urlparse(value)
    return (
        parsed.scheme == "https"
        and parsed.hostname in {"www.audio-reclama.ru", "github.com"}
        and not parsed.username and not parsed.password
        and not parsed.fragment
        and (parsed.hostname != "www.audio-reclama.ru"
             or value == SITE or value.startswith(SITE + "/"))
    )


def duplicates(values: list[object]) -> bool:
    return len(values) != len(set(values))


def validate(
    root: Path = ROOT,
    atlas: dict | None = None,
    sources: dict | None = None,
    cases: dict | None = None,
    routes: dict | None = None,
    doc: str | None = None,
) -> list[str]:
    issues: list[str] = []
    a = atlas if atlas is not None else read(root, ATLAS, issues)
    s = sources if sources is not None else read(root, SOURCES, issues)
    c = cases if cases is not None else read(root, CASES, issues)
    r = routes if routes is not None else read(root, ROUTES, issues)
    try:
        d = doc if doc is not None else (root / DOC).read_text(encoding="utf-8")
    except (OSError, UnicodeError) as exc:
        issues.append(DOC + ": unreadable: " + str(exc))
        d = ""
    if a.get("schema") != "studio/competence-atlas/1":
        issues.append("competence schema changed")
    if s.get("schema") != "studio/competence-source-ledger/1":
        issues.append("source schema changed")
    if c.get("schema") != "studio/competence-case-ledger/1":
        issues.append("case schema changed")
    if r.get("schema") != "studio/service-route-registry/1":
        issues.append("existing canonical service routes unavailable")
    for item in (a, s, c):
        if item.get("brand") != BRAND:
            issues.append("canonical studio identity changed")
        if item.get("date") != "2026-11-30":
            issues.append("snapshot date changed without a new edition")
    if a.get("official_site") != SITE or s.get("official_site") != SITE:
        issues.append("site URL identity changed")
    if a.get("scope") != "knowledge_only" or c.get("scope") != "knowledge_only":
        issues.append("site release scope promoted")
    if a.get("status") != "REVIEW_DRAFT_FIRST_PARTY_EVIDENCE_ATLAS_NO_SITE_RELEASE":
        issues.append("competence evidence falsely approved")
    if c.get("status") != "FIRST_PARTY_CASES_AND_DEMOS_NOT_INDEPENDENT_CLIENT_VERIFIED":
        issues.append("case evidence falsely elevated")
    if s.get("status") != "CURATED_FIRST_PARTY_SNAPSHOT_AND_OWNER_TESTIMONY_NOT_COMPREHENSIVE_CRAWL":
        issues.append("source census falsely declared exhaustive")
    if (a.get("source_ledger"), a.get("case_ledger"), a.get("canonical_service_route_ledger")) != (
        SOURCES, CASES, ROUTES
    ):
        issues.append("atlas ledger links changed")
    if (c.get("source_ledger"), c.get("competence_atlas")) != (SOURCES, ATLAS):
        issues.append("case ledger references changed")

    methods = s.get("method", {})
    gates = a.get("governance", {})
    if not isinstance(methods, dict) or not isinstance(gates, dict):
        issues.append("source methodology / release gate missing")
        methods, gates = {}, {}
    for key in ("full_site_crawl_completed", "dynamic_media_verified",
                "contract_scope_confirmed", "rights_for_republication_confirmed"):
        if methods.get(key) is not False:
            issues.append("source method falsely claims executed verification: " + key)
    if methods.get("site_source_read_only") is not True:
        issues.append("site read-only boundary missing")
    for key in ("live_buyer_forms_tested", "archive_audio_playback_tested",
                "source_proof_independently_verified", "current_contract_terms_checked",
                "scientific_experiments_executed", "human_expert_review_completed",
                "official_website_write_authorized", "github_pages_deploy_authorized"):
        if gates.get(key) is not False:
            issues.append("knowledge release boundary falsely promoted: " + key)

    source_list = s.get("sources")
    cap_list = a.get("competencies")
    case_list = c.get("projects")
    if not all(isinstance(v, list) for v in (source_list, cap_list, case_list)):
        return issues + ["atlas lists must all be arrays"]
    if len(source_list) < 32 or len(cap_list) < 80 or len(case_list) < 37:
        issues.append("documentary coverage regressed from 32/80/37 baseline")
    source_ids = [x.get("id") for x in source_list if isinstance(x, dict)]
    cap_ids = [x.get("id") for x in cap_list if isinstance(x, dict)]
    case_ids = [x.get("id") for x in case_list if isinstance(x, dict)]
    for label, objs, ids, pattern in (
        ("source", source_list, source_ids, r"SRC-\d{3}"),
        ("competence", cap_list, cap_ids, r"CAP-\d{3}"),
        ("case", case_list, case_ids, r"CASE-\d{3}"),
    ):
        if len(objs) != len(ids) or duplicates(ids) or any(
            not isinstance(i, str) or not re.fullmatch(pattern, i) for i in ids
        ):
            issues.append(label + " IDs missing, duplicated or invalid")
    source_map = {x.get("id"): x for x in source_list if isinstance(x, dict)}
    cap_map = {x.get("id"): x for x in cap_list if isinstance(x, dict)}
    case_map = {x.get("id"): x for x in case_list if isinstance(x, dict)}
    route_list = r.get("routes", [])
    route_map = {x.get("id"): x for x in route_list if isinstance(x, dict)}
    service = [x for x in route_list if isinstance(x, dict) and x.get("route_kind") == "professional_service"]
    expected_routes = {x.get("id") for x in service}
    if len(expected_routes) != 10 or len(service) != 10:
        issues.append("existing ten professional service routes regressed")
    mapped = 0
    for route in service:
        dest = route.get("destination_url")
        if not url_ok(dest):
            issues.append("route destination URL invalid: " + str(dest))
        if not any(x.get("url") == dest for x in source_list):
            issues.append("professional service has no official source: " + str(route.get("id")))
        elif not any(x.get("service_route_id") == route.get("id") for x in cap_list):
            issues.append("professional route has no mapped competence: " + str(route.get("id")))
        else:
            mapped += 1
    coverage = a.get("public_service_route_coverage", {})
    if not isinstance(coverage, dict) or (coverage.get("registry_total"), coverage.get("matched")) != (len(service), mapped):
        issues.append("service route coverage cannot be independently reproduced")

    for source in source_list:
        if not isinstance(source, dict):
            issues.append("source entry is not an object")
            continue
        if not url_ok(source.get("url"), source.get("kind") == "OWNER_ATTESTED"):
            issues.append("source URL invalid or unofficial: " + str(source.get("id")))
        if source.get("kind") == "OWNER_ATTESTED" and source.get("id") != "SRC-028":
            issues.append("untracked owner testimony")
        if source.get("observed_on") != "2026-11-30":
            issues.append("source observation date missing")
        for field in ("locator", "observation", "limitation"):
            if not isinstance(source.get(field), str) or not source[field].strip():
                issues.append("source missing " + field + " for " + str(source.get("id")))

    allowed_families = {"WRITING", "TRANSLATION", "VOICE", "AUDIO_PRODUCTION", "TELEPHONY",
                        "LONGFORM", "MUSIC", "VIDEO", "INDUSTRIES", "OPERATIONS", "KNOWLEDGE"}
    computed = {}
    for cap in cap_list:
        if not isinstance(cap, dict):
            issues.append("competence record not object")
            continue
        cid, fam = cap.get("id"), cap.get("family")
        if fam not in allowed_families:
            issues.append("competence family invalid: " + str(cid))
        else:
            computed[fam] = computed.get(fam, 0) + 1
        if cap.get("status") not in VALID_STATUSES:
            issues.append("competence evidence status invalid: " + str(cid))
        if cap.get("independent_client_verification") != "NOT_EXECUTED":
            issues.append("unverified client claim falsely promoted: " + str(cid))
        if cap.get("commercial_terms_current") != "NOT_VERIFIED" or cap.get("site_publication") != "NOT_AUTHORIZED":
            issues.append("competence declared commercially released: " + str(cid))
        if cap.get("service_route_id") not in route_map:
            issues.append("unknown buyer route for competence: " + str(cid))
        for field in ("name", "limitation"):
            if not isinstance(cap.get(field), str) or not cap[field].strip():
                issues.append("missing competence " + field + ": " + str(cid))
        refs = cap.get("source_ids", [])
        if not isinstance(refs, list) or not refs or any(x not in source_map for x in refs):
            issues.append("competence source missing: " + str(cid))
        case_links = cap.get("related_case_ids", [])
        if not isinstance(case_links, list) or any(x not in case_map for x in case_links):
            issues.append("competence cases do not resolve: " + str(cid))
        elif set(case_links) != {x.get("id") for x in case_list if isinstance(x, dict) and cid in x.get("competence_ids", [])}:
            issues.append("case graph not bidirectionally linked: " + str(cid))
        if cap.get("status") == "SERVICE_AND_CASE" and not case_links:
            issues.append("service and case class has no case: " + str(cid))
        if not isinstance(cap.get("knowledge_domain_ids"), list) or not cap["knowledge_domain_ids"] or any(
            not re.fullmatch(r"KB-\d{3}", x) for x in cap["knowledge_domain_ids"] if isinstance(x, str)
        ):
            issues.append("missing domain relationship: " + str(cid))
    if a.get("families") != computed or set(computed) != allowed_families:
        issues.append("competence group counts or grouping mismatched")

    for case in case_list:
        if not isinstance(case, dict):
            issues.append("case record not object")
            continue
        pid = case.get("id")
        if case.get("proof_level") not in PUBLIC_CASE_TYPES:
            issues.append("invalid case proof type: " + str(pid))
        if case.get("claims_current_relationship") is not False:
            issues.append("historical case falsely promoted as current partner: " + str(pid))
        if case.get("rights_for_republication") != "NOT_CHECKED" or case.get("independent_client_confirmed") != "NOT_EXECUTED":
            issues.append("case rights / client approvals invented: " + str(pid))
        if case.get("site_publication") != "NOT_AUTHORIZED":
            issues.append("case site publication falsely authorized: " + str(pid))
        if not isinstance(case.get("source_ids"), list) or not case["source_ids"] or any(i not in source_map for i in case["source_ids"]):
            issues.append("case source unresolved: " + str(pid))
        if not any(source_map.get(i, {}).get("url", "").startswith(SITE) for i in case.get("source_ids", []) if isinstance(source_map.get(i, {}).get("url"), str)):
            issues.append("case lacks first-party official page evidence: " + str(pid))
        if not isinstance(case.get("competence_ids"), list) or not case["competence_ids"] or any(i not in cap_map for i in case["competence_ids"]):
            issues.append("case competence linkage invalid: " + str(pid))
        if not isinstance(case.get("scope_limit"), str) or not case["scope_limit"].strip():
            issues.append("case lacks epistemic limit: " + str(pid))
    try:
        engineering.validate(a, c)
    except (ValueError, KeyError, TypeError, AttributeError) as exc:
        issues.append("engineering evidence boundary: " + str(exc))
    # Scope recovered from the original project templates, not the homepage cards.
    pinned_expected = {
        "CASE-001": ("globus-group", (34, 42), None),
        "CASE-002": ("abbyy", (35, 52), ("audio_files", "exact_reported", 214)),
        "CASE-003": ("braun", (31, 39), ("target_languages", "exact_reported", 6)),
        "CASE-004": ("vnukovo", (32, 39), ("audio_tracks", "greater_than", 7000)),
        "CASE-005": ("pegperego", (25, 31), None),
        "CASE-006": ("microsoft", (31, 38), None),
        "CASE-007": ("renessans-kredit", (31, 38), ("audio_files", "greater_than", 500)),
        "CASE-008": ("rzhd", (31, 38), None),
        "CASE-009": ("mercedes", (31, 37), None),
        "CASE-010": ("sberbank", (31, 38), ("audio_files", "greater_than", 1500)),
        "CASE-011": ("nghm", (31, 41), ("episodes", "exact_reported", 29)),
        "CASE-012": ("nizhniy-800", (31, 36), None),
        "CASE-013": ("mbs", (31, 38), ("summary_audiobooks", "exact_reported", 48)),
        "CASE-014": ("nss", (31, 38), ("audio_files", "greater_than", 13000)),
    }
    for case_id, (slug, lines, quantity) in pinned_expected.items():
        p = case_map.get(case_id, {}).get("pinned_project_evidence", {})
        q = p.get("quantity")
        q_expected = None if quantity is None else dict(zip(("unit", "relation", "value"), quantity))
        if not (
            p.get("evidence_class") == "FIRST_PARTY_PROJECT_TEMPLATE_DIRECT_READ"
            and p.get("source_revision") == "9d303e94fbc5bc8ac70e0e45e46f6cb74afc52c9"
            and p.get("source_path") == "ext/promo/" + slug + ".php"
            and p.get("source_lines") == list(lines)
            and p.get("source_url") == "https://gitlab.com/audioreclama/audio-reclama-ru-site/-/blob/9d303e94fbc5bc8ac70e0e45e46f6cb74afc52c9/ext/promo/" + slug + ".php#L" + str(lines[0]) + "-" + str(lines[1])
            and q == q_expected
            and all(p.get(k) is False for k in (
                "independent_client_acceptance_verified", "current_contract_verified",
                "media_playback_verified", "rights_for_republication_verified"))
        ):
            issues.append("pinned project scope missing or altered: " + case_id)
    # Visible project-stage evidence is distinct from hidden template placeholders.
    stage_expected = {
        "CASE-001": [[37,["casting"]],[38,["recording"]],[39,["editing"]],[40,["processing"]],[41,["legal_support"]]],
        "CASE-002": [[47,["casting"]],[48,["translation_en"]],[49,["recording"]],[50,["editing_and_processing"]],[51,["recipient_format"]],[52,["licensed_music"]]],
        "CASE-003": [[34,["translation","proofreading","language_monitoring"]],[35,["casting"]],[36,["recording"]],[37,["editing_and_processing"]],[38,["mix_with_video"]],[39,["rights_transfer"]]],
        "CASE-004": [[35,["casting"]],[36,["recording"]],[37,["editing_and_processing"]],[38,["recipient_system_file_preparation"]],[39,["rights_transfer"]]],
        "CASE-005": [[28,["scriptwriting"]],[29,["actor_casting"]],[30,["video_shooting"]],[31,["licensed_music"]]],
        "CASE-006": [[34,["casting"]],[35,["recording"]],[36,["editing_and_processing"]],[37,["mix_with_video"]],[38,["rights_transfer"]]],
        "CASE-007": [[34,["casting"]],[35,["recording"]],[36,["editing_and_processing"]],[37,["recipient_system_file_preparation"]],[38,["rights_transfer"]]],
        "CASE-008": [[34,["casting"]],[35,["recording"]],[36,["editing_and_processing"]],[37,["recipient_system_file_preparation"]],[38,["rights_transfer"]]],
        "CASE-009": [[34,["casting"]],[35,["external_studio_recording"]],[36,["editing_and_processing"]],[37,["rights_transfer"]]],
        "CASE-010": [[34,["casting"]],[35,["recording"]],[36,["editing_and_processing"]],[37,["recipient_system_file_preparation"]],[38,["rights_transfer"]]],
        "CASE-011": [[34,["artist_and_musician_casting"]],[35,["shooting_coordination"]],[36,["lighting"]],[37,["video_shooting"]],[38,["video_editing"]],[39,["graphics"]],[40,["production_and_postproduction"]],[41,["social_video_preparation"]]],
        "CASE-012": [[34,["casting"]],[35,["recording"]],[36,["editing"]]],
        "CASE-013": [[34,["identity_design_unspecified_medium"]],[35,["casting"]],[36,["recording"]],[37,["editing_and_processing"]],[38,["rights_transfer"]]],
        "CASE-014": [[34,["casting"]],[35,["recording"]],[36,["editing_and_processing"]],[37,["recipient_system_file_preparation"]],[38,["legal_support"]]],
    }
    excluded_expected = {
        "CASE-006": [["broadcast_regions",18,"Европа, Африка"]],
        "CASE-008": [["audio_files",18,"> 1500"]],
        "CASE-009": [["audio_files",18,"> 7 000"]],
        "CASE-011": [["broadcast_regions",18,"Европа, Африка"]],
        "CASE-012": [["audio_files",18,"> 1500"]],
    }
    quantity_expected = {
        "CASE-002": [42],
        "CASE-003": [14,34],
        "CASE-004": [18,19],
        "CASE-007": [31],
        "CASE-010": [31],
        "CASE-011": [14,15],
        "CASE-013": [31],
        "CASE-014": [31],
    }
    if {cid for cid, c in case_map.items() if c.get("pinned_project_evidence")} != set(pinned_expected):
        issues.append("pinned project template coverage drift")
    for cid, expected in stage_expected.items():
        p = case_map.get(cid, {}).get("pinned_project_evidence", {})
        anchors = p.get("stage_anchors", [])
        blocked = p.get("excluded_template_literals", [])
        quantities = p.get("quantity_anchors", [])
        source_url = p.get("source_url", "").split("#L")[0]
        if ([[a.get("line"), a.get("stages")] for a in anchors] != expected
                or p.get("production_stages") != [stage for _, stages in expected for stage in stages]
                or any(not a.get("literal") or a.get("url") != source_url + "#L" + str(a.get("line"))
                       for a in anchors)):
            issues.append("pinned project stage anchors drift: " + cid)
        if ([[a.get("field"), a.get("line"), a.get("literal")] for a in blocked] != excluded_expected.get(cid, [])
                or any(a.get("classification") != "COMMENTED_OUT_TEMPLATE_NOT_PROJECT_EVIDENCE"
                       or a.get("url") != source_url + "#L" + str(a.get("line")) for a in blocked)):
            issues.append("commented project placeholders promoted: " + cid)
        if ([a.get("line") for a in quantities] != quantity_expected.get(cid, [])
                or any(a.get("url") != source_url + "#L" + str(a.get("line")) for a in quantities)):
            issues.append("pinned quantity anchors drift: " + cid)
    p2 = case_map.get("CASE-002", {}).get("pinned_project_evidence", {})
    p4 = case_map.get("CASE-004", {}).get("pinned_project_evidence", {})
    p8 = case_map.get("CASE-008", {}).get("pinned_project_evidence", {})
    p9 = case_map.get("CASE-009", {}).get("pinned_project_evidence", {})
    p11 = case_map.get("CASE-011", {}).get("pinned_project_evidence", {})
    p13 = case_map.get("CASE-013", {}).get("pinned_project_evidence", {})
    if (p2.get("explicit_translation_targets") != ["en"]
            or p4.get("recorded_languages") != ["ru","en","de","es","el","tr","az","mo","uz","tg","kk"]
            or p4.get("client_letter_quantity_verified") is not False
            or p8.get("recorded_languages") != ["ru","en"]
            or p8.get("prepared_for_client_system") is not True
            or p9.get("recording_location_as_published") != "BBC London"
            or p9.get("commissioning_agency") != "BBDO Moscow"
            or p9.get("own_branch_verified") is not False
            or p11.get("audioguide_for_same_client_verified") is not False
            or "identity_design_medium" not in p13 or p13["identity_design_medium"] is not None):
        issues.append("pinned production source boundary altered")
    if (case_map.get("CASE-014", {}).get("pinned_project_evidence", {}).get("cooperation_years_reported") != 7
            or "CAP-038" in case_map.get("CASE-014", {}).get("competence_ids", [])
            or any("CAP-033" not in case_map.get(i, {}).get("competence_ids", [])
                   for i in ("CASE-007", "CASE-010", "CASE-014"))):
        issues.append("corporate speech infrastructure scope lost or telecom mistaken for banking")
    if (case_map.get("CASE-003", {}).get("pinned_project_evidence", {}).get("target_languages") != ["hu","sk","pl","am","lv","lt"]
            or not {"translation", "proofreading", "language_monitoring"}.issubset(
                case_map.get("CASE-003", {}).get("pinned_project_evidence", {}).get("production_stages", []))):
        issues.append("Braun language production scope lost")
    # Service-page production options are scope evidence, not completed projects or prices.
    music = cap_map.get("CAP-051", {}).get("pinned_service_evidence", {})
    music_base = "https://gitlab.com/audioreclama/audio-reclama-ru-site/-/blob/9d303e94fbc5bc8ac70e0e45e46f6cb74afc52c9/ext/gimn-new-2.php"
    options = music.get("options", [])
    if (music.get("evidence_class") != "FIRST_PARTY_SERVICE_TEMPLATE_DIRECT_READ"
            or music.get("source_revision") != "9d303e94fbc5bc8ac70e0e45e46f6cb74afc52c9"
            or music.get("source_path") != "ext/gimn-new-2.php"
            or music.get("source_url") != music_base + "#L230-237"
            or [(x.get("id"), x.get("line")) for x in options] != [
                ("original_anthem_full", 230), ("existing_song_lyric_adaptation", 231),
                ("standalone_lyrics", 232), ("anthem_customer_lyrics", 236),
                ("performance_customer_lyrics_and_music", 237)]
            or any(not x.get("literal") or x.get("url") != music_base + "#L" + str(x.get("line"))
                   or "₽" in x.get("literal", "") for x in options)
            or any(music.get(k) is not False for k in (
                "current_terms_verified", "completed_named_case_verified", "adaptation_rights_verified"))):
        issues.append("pinned music production scope or terms promoted")
    if (cap_map.get("CAP-078", {}).get("name") != "Разработка фирменного стиля серии аудиокниг"
            or cap_map.get("CAP-078", {}).get("service_route_id") != "audiobook_production"):
        issues.append("audio-series identity medium improperly inferred")
    # Retain the historical credit uncertainty; a portfolio sample is not legal attribution.
    game = case_map.get("CASE-022", {})
    expected_historical = {
        "status": "UNRESOLVED_PRE_BRAND_CREDIT",
        "evidence_ref": "research/industry-authority/data/historical_portfolio_evidence.v1.json",
        "evidence_id": "HIST-004",
        "original_release_date": "2009-04-16",
        "brand_name_year_reported": 2010,
        "legal_successor_verified": False,
        "original_credits_verified": False,
    }
    if game.get("historical_attribution") != expected_historical or "HIST-004" not in game.get("scope_limit", ""):
        issues.append("historical attribution uncertainty lost: CASE-022")
    # Separate the owner's personal credit and the first-party scope from original legal credits.
    beltion = game.get("production_evidence_followup", {})
    owner = beltion.get("owner_attestation", {})
    project = beltion.get("project", {})
    bel_sources = {x.get("id"): x for x in beltion.get("sources", []) if isinstance(x, dict)}
    lim = beltion.get("limits", {})
    if not (
        beltion.get("evidence_class") == "OWNER_PERSONAL_ATTESTATION_AND_PUBLIC_PORTFOLIO_WITH_SECONDARY_CAST_CONTEXT"
        and beltion.get("scope") == "ALL_CHARACTER_VOICEOVER_FIRST_PARTY_PORTFOLIO"
        and owner.get("person") == "Игорь Табаков"
        and owner.get("origin") == "FIRST_PARTY_DIRECT_OWNER_STATEMENT"
        and owner.get("claim") == "Лично участвовал в озвучивании многих персонажей игры."
        and owner.get("role_count") is None and owner.get("character_names") is None
        and project.get("release_date") == "2009-04-16" and project.get("voice_language") == "ru"
        and beltion.get("related_case") == "CASE-022"
        and set(beltion.get("related_capabilities", [])) == {"CAP-022", "CAP-069"}
        and beltion.get("task_route") == "game_character_voice"
        and beltion.get("prior_historical_record") == "HIST-004"
        and beltion.get("prior_media_id") == "MEDIA-SRCMEDIA-220"
        and set(bel_sources) == {"BEL-S01", "BEL-S02", "BEL-S03", "BEL-S04", "BEL-S05", "BEL-S06"}
        and bel_sources.get("BEL-S01", {}).get("origin") == "FIRST_PARTY_PORTFOLIO"
        and bel_sources.get("BEL-S01", {}).get("claim") == "Озвучивание всех персонажей компьютерной RPG игры"
        and bel_sources.get("BEL-S02", {}).get("url", "").endswith("ext/zvuk-dlya-media.php#L264-274")
        and bel_sources.get("BEL-S03", {}).get("url") == "https://rutube.ru/video/4821ddce9ac0dbe57bb641bd1732defc/"
        and bel_sources.get("BEL-S03", {}).get("playback_verified") is False
        and bel_sources.get("BEL-S05", {}).get("origin") == "UNOFFICIAL_COMMUNITY_CREDIT"
        and bel_sources.get("BEL-S05", {}).get("actor_count_reported") == 26
        and bel_sources.get("BEL-S05", {}).get("actor_count_independently_verified") is False
        and bel_sources.get("BEL-S05", {}).get("person_credit") == "Игорь Табаков"
        and bel_sources.get("BEL-S05", {}).get("credit_studio") == "SoundFabrika"
        and lim.get("actor_count_reported") == 26
        and all(k in lim and lim[k] is None for k in ("verified_actor_count", "verified_character_count", "owner_role_count"))
        and all(lim.get(k) is False for k in (
            "all_character_scope_independently_verified", "original_credits_verified",
            "legal_successor_verified", "rights_verified", "client_acceptance_verified",
            "current_relationship", "full_game_development", "full_game_localization", "full_sound_production"))
        and beltion.get("release") == "KNOWLEDGE_ONLY_NO_SITE_PUBLICATION"
    ):
        issues.append("Beltion first-party scope or historical evidence boundary lost: CASE-022")
    if "HIST-004" not in cap_map.get("CAP-069", {}).get("limitation", ""):
        issues.append("historical attribution caveat lost: CAP-069")
    if (root / expected_historical["evidence_ref"]).is_file():
        historical = read(root, expected_historical["evidence_ref"], issues)
        hs = historical.get("sources", [])
        hr = historical.get("records", [])
        ids = {x.get("id") for x in hs if isinstance(x, dict)}
        row = next((x for x in hr if isinstance(x, dict) and x.get("id") == "HIST-004"), {})
        if row.get("state") != "EXISTING_CASE_HISTORICAL_ATTRIBUTION_UNRESOLVED" or row.get("case_ids") != ["CASE-022"] or set(row.get("source_ids", [])) != {"HPS-004", "HPS-005", "HPS-006", "HPS-007"} or not set(row.get("source_ids", [])).issubset(ids):
            issues.append("historical source record missing or promoted")
        candidates = [x for x in hr if isinstance(x, dict) and str(x.get("state", "")).startswith("ARCHIVE_CANDIDATE_")]
        if len(candidates) != 3 or any(x.get("case_ids") != [] or x.get("ready_to_publish") is not False or x.get("contract_verified") is not False for x in candidates):
            issues.append("archive candidates promoted without evidence")
        if historical.get("policy", {}).get("production") != "HOLD":
            issues.append("historical evidence incorrectly authorizes release")
    else:
        issues.append("historical evidence ledger missing")
    for cid, fragment in CASE_EXPLICIT_EXAMPLES.items():
        if cid not in case_map or fragment not in case_map[cid].get("name", ""):
            issues.append("named critical project disappeared: " + cid)
    if "SRC-005" not in cap_map.get("CAP-045", {}).get("source_ids", []):
        issues.append("published audioguide portfolio source lost")
    multi = cap_map.get("CAP-046", {})
    if multi.get("status") != "OWNER_ATTESTED_AND_PUBLIC_DEMOS" or not {"SRC-005", "SRC-028"}.issubset(set(multi.get("source_ids", []))):
        issues.append("multilingual audioguide testimony silently lost or promoted")
    if not {"CASE-015","CASE-016","CASE-017"}.issubset(set(case_map)):
        issues.append("three audioguide demos disappeared")
    if not {"CASE-018","CASE-019","CASE-020","CASE-021"}.issubset(set(case_map)):
        issues.append("four training samples disappeared")
    if {"CAP-045","CAP-046"} & set(case_map.get("CASE-011", {}).get("competence_ids", [])):
        issues.append("NGHM video case was falsely promoted to audioguide commission")
    for cid,fragment in {"CASE-002":"214", "CASE-004":"7 000", "CASE-011":"29", "CASE-013":"48"}.items():
        if fragment not in case_map.get(cid, {}).get("documented_observation", ""):
            issues.append("documented bounded volume changed: " + cid)
    blocks = a.get("excluded_unsupported_claims", [])
    conflicts = a.get("unresolved_source_conflicts", [])
    if not isinstance(blocks, list) or len(blocks) < 15 or {x.get("id") for x in blocks if isinstance(x, dict)} != {
        "EX-" + str(i).zfill(3) for i in range(1,16)
    }:
        issues.append("unsupported claim exclusion registry incomplete")
    if not isinstance(conflicts, list) or len(conflicts) < 5 or {x.get("id") for x in conflicts if isinstance(x, dict)} != {
        "CON-" + str(i).zfill(3) for i in range(1,6)
    }:
        issues.append("source conflicts suppressed")
    if not d.startswith("---\n") or "# Карта компетенций студии" not in d:
        issues.append("human-facing atlas document missing/invalid")
    for mandatory in ("80 компетенций", "37 проектов", "32 источника",
                      "аудиогид", "РЖД", "Нижегородский", "## Что остаётся незакрытым"):
        if mandatory not in d:
            issues.append("reader-facing report lost key evidence: " + mandatory)
    for identifier in cap_ids + case_ids:
        if isinstance(identifier, str) and identifier not in d:
            issues.append("reader-facing report omitted ID: " + identifier)
    return issues


def main(args: list[str]) -> int:
    if args not in ([], ["validate"]):
        print("Usage: python tools/check_studio_competence_atlas.py validate", file=sys.stderr)
        return 2
    issues = validate()
    for issue in issues:
        print("FAIL:", issue)
    if issues:
        return 1
    print("PASS: studio competence atlas; >=80 competences, >=37 cases, >=32 sources.")
    print("PASS: all ten professional service routes, key demos, bounded cases, unresolved claims and website HOLD.")
    print("No live buyer forms, scientific studies, client permissions or independent expert approvals were validated.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
