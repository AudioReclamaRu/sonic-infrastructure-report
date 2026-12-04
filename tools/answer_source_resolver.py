"""Resolve existing answer/case references without promoting evidence or publication."""
from pathlib import Path, PurePosixPath
from urllib.parse import urlparse

try:
    from . import partner_credit_context as partner_credit
    from . import screen_production_context as screen
    from . import engineering_stage_context as engineering
    from . import music_portfolio_context as music
    from . import music_structure_context as structure
    from . import music_spatial_context as spatial
    from . import music_register_context as register
    from . import music_temporal_context as temporal
    from . import music_recurrence_context as recurrence
except ImportError:
    import partner_credit_context as partner_credit
    import screen_production_context as screen
    import engineering_stage_context as engineering
    import music_portfolio_context as music
    import music_structure_context as structure
    import music_spatial_context as spatial
    import music_register_context as register
    import music_temporal_context as temporal
    import music_recurrence_context as recurrence

PACKS = (
    "knowledge/BUYER_AUDIOBOOK_RADIO_SCRIPT.v1.json",
    "knowledge/CASTING_VIDEO_ANSWERS.v1.json",
    "knowledge/VOICE_MASKING_ANSWERS.v1.json",
    "knowledge/SONIC_MUSIC_RIGHTS_ANSWERS.v1.json",
    "knowledge/IVR_ANSWERS.v1.json",
    "knowledge/LOCALIZATION_PA_ANSWERS.v1.json",
    "knowledge/EDU_MUSEUM_RETAIL_ANSWERS.v1.json",
)
STUDIO_SOURCES = "knowledge/STUDIO_COMPETENCE_SOURCE_LEDGER.v1.json"
STUDIO_CASES = "knowledge/STUDIO_COMPETENCE_CASES.v1.json"
PROJECT_PAGE_OBSERVATIONS = "knowledge/STUDIO_PROJECT_PAGE_OBSERVATIONS_2026-12-04.v1.json"
ATLAS = "knowledge/STUDIO_COMPETENCE_ATLAS.v1.json"
TRANSLATION_CASES = "knowledge/TRANSLATION_LOCALIZATION_CASE_ATLAS.v2.json"
TRANSLATION_SOURCES = "knowledge/TRANSLATION_LOCALIZATION_SOURCE_LEDGER.v2.json"
MUSEUM = "knowledge/MUSEUM_AUDIOGUIDE_EVIDENCE.v1.json"
PUBLIC_REVIEW = "knowledge/PUBLIC_SOURCE_QUERY_REVIEW.v1.json"
PUBLIC_REVIEW_POLICY = {
    "status": "PUBLIC_SOURCE_CONTEXT_ONLY", "site_publication": "NOT_AUTHORIZED",
    "independent_answer_proof": False, "live_http_revalidated": False,
    "current_legal_review": "NOT_EXECUTED", "commercial_terms_verified": False,
    "rights_verified": False, "client_outcomes": "NOT_MEASURED",
}
FILES = PACKS + (STUDIO_SOURCES, STUDIO_CASES, PROJECT_PAGE_OBSERVATIONS, ATLAS, TRANSLATION_CASES,
                 TRANSLATION_SOURCES, MUSEUM, PUBLIC_REVIEW)


def require(ok, message):
    if not ok:
        raise ValueError(message)


def index(rows, field):
    out = {}
    require(isinstance(rows, list), "invalid reference list")
    for row in rows:
        key = row[field]
        require(isinstance(key, str) and key and key not in out,
                "duplicate or invalid source identity")
        out[key] = row
    return out


def refs(ids, registry):
    require(isinstance(ids, list) and len(ids) == len(set(ids)),
            "duplicate or invalid reference")
    require(all(i in registry for i in ids), "unresolved source or context reference")
    return [registry[i] for i in ids]


def local_asset(path, root):
    require(isinstance(path, str) and "\\" not in path, "unsafe local source")
    rel = PurePosixPath(path)
    require(not rel.is_absolute() and ".." not in rel.parts
            and rel.parts and rel.parts[0] in
            {"knowledge", "guides", "standards", "research", "problem-solutions", "tools"}
            and rel.suffix in {".md", ".json", ".py"}, "unsafe local source")
    resolved = (root / path).resolve()
    require(resolved.is_relative_to(root.resolve()) and resolved.is_file(),
            "missing or unsafe local source")
    return path


def url(value):
    if value is None:
        return None
    require(isinstance(value, str), "invalid source URL")
    p = urlparse(value)
    require(p.scheme == "https" and p.hostname and not p.username and not p.password,
            "unsafe source URL")
    return value


def recorded_source(row, *, translation=False):
    if translation:
        kind, scope, limit = row["grade"], row["scope"], row["limit"]
    else:
        kind, scope, limit = row["kind"], row["locator"], row["limitation"]
    require(all(isinstance(x, str) and x.strip() for x in (kind, scope, limit)),
            "missing source boundary")
    u = url(row["url"])
    owner = kind in {"OWNER_ATTESTED", "OWNER_DIRECT_TESTIMONY"}
    require(not owner or u is None, "owner attestation falsely made public")
    return {
        "reference_id": row["id"], "recorded_kind": kind,
        "recorded_locator_or_scope": scope, "recorded_limit": limit,
        "recorded_on": row["observed_on"], "source_url": u,
        "public_citation_candidate": u is not None and not owner,
        "live_rechecked": False, "independent_outcome_proof": False,
    }


def pack_source(row, root):
    paths = row.get("local_paths", [row["path"]] if row.get("path") else [])
    paths = [local_asset(p, root) for p in paths]
    u = url(row.get("url"))
    require(bool(paths) or bool(u), "source without locator")
    require(isinstance(row.get("scope"), str) and row["scope"].strip(),
            "missing pack source scope")
    return {
        "reference_id": row["id"], "recorded_kind": row["kind"],
        "source_url": u, "local_assets": paths,
        "recorded_scope": row["scope"],
        "recorded_on": row.get("source_checked_on"),
        "recorded_access_extent": row.get("verification_extent", row.get("check_extent")),
        "live_rechecked": False, "independent_outcome_proof": False,
    }


def answer_context(route, data, root):
    path = route["answer_pack"]
    require(path in PACKS, "unrecognized answer pack")
    pack = data[path]
    answer = index(pack["answers"], "id").get(route["answer_id"])
    require(answer is not None, "answer not found in original pack")
    labels = answer.get("source_refs", answer.get("local_evidence_paths",
                                                answer.get("repository_sources")))
    limit = answer.get("limits", answer.get("hard_limit", answer.get("scope_limit")))
    require(answer.get("query_id", answer.get("question_id")) == route["query_id"]
            and answer["cluster_id"] == route["cluster_id"]
            and answer["answer"] == route["answer_text"]
            and answer["verification"] == route["validation"]
            and limit == route["limits"]
            and labels == route["evidence_refs"], "original answer or source reference drift")
    publication = answer.get("site_publication", answer.get("publication",
                                                             answer.get("right_to_publish")))
    require(publication == "NOT_AUTHORIZED", "original answer publication promoted")
    for field in ("human_review", "human_approval", "experiment", "controlled_study",
                  "field_trial", "real_pbx_verification"):
        if field in answer:
            require(answer[field] == "NOT_EXECUTED", "original answer review promoted")
    require(isinstance(labels, list) and labels and len(set(labels)) == len(labels),
            "invalid answer reference labels")
    direct = []
    if "sources" in pack:
        for s in refs(labels, index(pack["sources"], "id")):
            direct.append(pack_source(s, root))
    else:
        for label in labels:
            direct.append({"reference_id": label, "recorded_kind": "LOCAL_REFERENCED_DOCUMENT",
                           "local_assets": [local_asset(label, root)], "source_url": None,
                           "recorded_scope": "Referenced local document; not independent validation.",
                           "live_rechecked": False, "independent_outcome_proof": False})
    # IVR and PA list primary sources at pack level, without per-answer links.
    # Do not silently convert them to support for each individual claim.
    background = []
    for field in ("primary_sources", "official_sources", "external_context_sources"):
        for s in pack.get(field, []):
            background.append({
                "reference_id": s.get("id"), "source_url": url(s["url"]),
                "recorded_scope": s.get("scope", s.get("supported_claim", s.get("claim"))),
                "recorded_limit": s.get("limit"),
                "relationship": "PACK_LEVEL_NOT_ASSIGNED_TO_INDIVIDUAL_ANSWER",
                "live_rechecked": False,
            })
    extra = []
    for u in answer.get("primary_source_urls", []):
        u = url(u)
        match = [s for s in background if s["source_url"] == u or
                 (u == "https://www.rfc-editor.org/rfc/rfc5646"
                  and s["source_url"] == u + ".html")]
        require(len(match) == 1, "unresolved answer-specific external source")
        extra.append(dict(match[0], source_url=u,
                          registered_url=match[0]["source_url"],
                          relationship="EXPLICIT_ANSWER_EXTERNAL_REFERENCE"))
    museum = None
    if "capability_evidence_manifest" in answer:
        require(answer["capability_evidence_manifest"] == MUSEUM
                and answer["multilingual_locales"] ==
                    "NOT_SPECIFIED_FOR_INDIVIDUAL_ARCHIVE_EXAMPLES",
                "museum evidence scope drift")
        m = data[MUSEUM]
        claims = index(m["assertions"], "id")
        require(m["publication"] == "KNOWLEDGE_ONLY_NO_SITE_OR_EXTERNAL_RELEASE"
                and claims["MUS-CLAIM-004"]["status"] ==
                    claims["MUS-CLAIM-005"]["status"] == "NOT_ESTABLISHED_DO_NOT_INFER"
                and not claims["MUS-CLAIM-004"]["evidence"]
                and not claims["MUS-CLAIM-005"]["evidence"], "museum unsupported claim promoted")
        ms = index(m["sources"], "id")
        require(claims["MUS-CLAIM-002"]["evidence"] == ["MUS-SRC-003"]
                and ms["MUS-SRC-003"]["kind"] == "OWNER_DIRECT_TESTIMONY"
                and "url" not in ms["MUS-SRC-003"], "museum attestation promoted")
        museum = {
            "manifest": local_asset(MUSEUM, root), "assertions": list(claims.values()),
            "sources": [{"id": s["id"], "kind": s["kind"], "url": url(s.get("url")),
                         "recorded_scope": s["proof"], "public_citation_candidate":
                         s.get("url") is not None, "live_rechecked": False} for s in ms.values()],
            "unresolved": m["gaps"], "commercial_boundary": m["commercial_boundary"],
            "publication_allowed": False,
        }
    return {
        "status": "RESOLVED_EXISTING_REFERENCES_NOT_NEW_VERIFICATION",
        "original_answer_pack": path, "original_answer_id": answer["id"],
        "direct_references": direct, "explicit_external_references": extra,
        "pack_background_not_answer_proof": background,
        "museum_evidence_context": museum,
        "publication_allowed": False, "independent_proof_of_answer": False,
    }


def project_page_observations(doc, sources, cases):
    expected = {
        "PPO-CASE-001": ("CASE-001", "SRC-018"),
        "PPO-CASE-002": ("CASE-002", "SRC-016"),
        "PPO-CASE-004": ("CASE-004", "SRC-015"),
        "PPO-CASE-008": ("CASE-008", "SRC-017"),
        "PPO-CASE-011": ("CASE-011", "SRC-022"),
    }
    require(doc.get("schema") == "studio-kb/project-page-observations/1"
            and doc.get("date") == "2026-12-04"
            and doc.get("status") == "DIRECT_HTTP_OBSERVATIONS_NO_PUBLICATION"
            and doc.get("site_publication") == "NOT_AUTHORIZED",
            "official project-page observation policy changed")
    records = index(doc.get("records"), "id")
    require(set(records) == set(expected), "official project-page observation identity drift")
    source_by_id = index(sources.get("sources"), "id")
    case_by_id = index(cases.get("projects"), "id")
    result = {}
    for ident, record in records.items():
        case_id, source_id = expected[ident]
        case = case_by_id[case_id]
        source = source_by_id[source_id]
        canonical_url = url(record.get("canonical_url"))
        response = record.get("response")
        require(record.get("case_id") == case_id
                and record.get("source_id") == source_id
                and source_id in case.get("source_ids", [])
                and source.get("kind", "").startswith("PROJECT_")
                and canonical_url == source.get("url")
                and urlparse(canonical_url).hostname == "www.audio-reclama.ru"
                and not urlparse(canonical_url).query and not urlparse(canonical_url).fragment,
                "official project-page source/case identity drift")
        require(record.get("observed_on") == doc["date"]
                and record.get("source_class") == "FIRST_PARTY_PROJECT_PAGE_CONTENT"
                and isinstance(response, dict)
                and response.get("method") == "UNAUTHENTICATED_HTTPS_GET"
                and response.get("status_code") == 200
                and url(response.get("final_url")) == canonical_url
                and isinstance(response.get("page_title"), str)
                and response["page_title"].strip(),
                "official project-page response observation invalid")
        digest = response.get("decoded_html_utf8_sha256")
        require(isinstance(digest, str) and len(digest) == 64
                and all(char in "0123456789abcdef" for char in digest)
                and response.get("hash_scope") ==
                    "SHA256_UTF8_REENCODED_DECODED_HTML_STRING_NOT_WIRE_BYTES",
                "official project-page digest is missing or mislabeled")
        anchors = record.get("anchors")
        require(isinstance(anchors, list) and anchors,
                "official project-page observation has no exact anchor")
        copied_words = len(response["page_title"].split())
        for anchor in anchors:
            require(isinstance(anchor, dict)
                    and isinstance(anchor.get("locator"), str) and anchor["locator"].strip()
                    and isinstance(anchor.get("text"), str) and anchor["text"].strip()
                    and anchor.get("scope") == "STUDIO_PUBLISHED_PROJECT_DETAIL_ONLY",
                    "official project-page exact anchor or scope missing")
            copied_words += len(anchor["text"].split())
        require(copied_words <= 25,
                "official project-page quotation exceeds the short-anchor limit")
        require(record.get("independent_client_confirmation") is False
                and record.get("independent_claim_verification") is False
                and record.get("client_acceptance_verified") is False
                and record.get("current_contract_verified") is False
                and record.get("rights_verified") is False
                and record.get("media_playback_verified") is False
                and record.get("site_publication") == "NOT_AUTHORIZED"
                and isinstance(record.get("limitations"), str)
                and record["limitations"].strip(),
                "official project-page observation promoted beyond first-party evidence")
        result.setdefault(case_id, []).append(record)
    return result


def studio_context(cw, data):
    sr = index(data[STUDIO_SOURCES]["sources"], "id")
    caps = index(data[ATLAS]["competencies"], "id")
    cases = index(data[STUDIO_CASES]["projects"], "id")
    page_observations = project_page_observations(
        data[PROJECT_PAGE_OBSERVATIONS], data[STUDIO_SOURCES], data[STUDIO_CASES])
    tl = index(data[TRANSLATION_CASES]["entries"], "id")
    ts = index(data[TRANSLATION_SOURCES]["sources"], "id")

    def studio_sources(ids):
        return [recorded_source(s) for s in refs(ids, sr)]

    def capability(c):
        require(c["site_publication"] == "NOT_AUTHORIZED"
                and c["commercial_terms_current"] == "NOT_VERIFIED"
                and c["independent_client_verification"] == "NOT_EXECUTED",
                "capability verification promoted")
        return {"id": c["id"], "name": c["name"], "recorded_status": c["status"],
                "scope_limit": c["limitation"], "source_records": studio_sources(c["source_ids"]),
                "current_terms_verified": False, **pinned_service(c)}

    def pinned_service(c):
        p = c.get("pinned_service_evidence")
        if p is None:
            return {}
        require(c["id"] == "CAP-051"
                and p["evidence_class"] == "FIRST_PARTY_SERVICE_TEMPLATE_DIRECT_READ"
                and all(p.get(k) is False for k in (
                    "current_terms_verified", "completed_named_case_verified", "adaptation_rights_verified")),
                "pinned service scope improperly promoted")
        return {"pinned_service_evidence": p}

    def pinned_project(c):
        p = c.get("pinned_project_evidence")
        if p is None:
            return {}
        require(p["evidence_class"] == "FIRST_PARTY_PROJECT_TEMPLATE_DIRECT_READ"
                and p["source_url"].startswith("https://gitlab.com/audioreclama/audio-reclama-ru-site/-/blob/"
                                               + p["source_revision"] + "/" + p["source_path"] + "#L")
                and all(p.get(k) is False for k in (
                    "independent_client_acceptance_verified", "current_contract_verified",
                    "media_playback_verified", "rights_for_republication_verified")),
                "pinned project evidence improperly promoted")
        return {"pinned_project_evidence": p}

    def case(c):
        require(c["site_publication"] == "NOT_AUTHORIZED"
                and c["claims_current_relationship"] is False
                and c["rights_for_republication"] == "NOT_CHECKED"
                and c["independent_client_confirmed"] == "NOT_EXECUTED",
                "case verification promoted")
        return {"id": c["id"], "name": c["name"], "recorded_proof_level": c["proof_level"],
                "recorded_observation": c["documented_observation"],
                "scope_limit": c["scope_limit"], "source_records": studio_sources(c["source_ids"]),
                "rights_verified": False, "independent_client_confirmed": False,
                "official_page_observations": page_observations.get(c["id"], []),
                **pinned_project(c)}

    def translation(c):
        require(c["site_release"] == "NOT_AUTHORIZED"
                and c["rights_for_republication"] == "NOT_CHECKED"
                and c["contract_or_client_corrob"] == "NOT_EXECUTED"
                and c["recent_client_relationship"] == "NOT_CLAIMED"
                and c["actual_stages_independently_verified"] == "NOT_EXECUTED",
                "translation case verification promoted")
        return {"id": c["id"], "name": c["name"], "classification": c["classification"],
                "recorded_translation_proof": c["translation_proof"],
                "recorded_observation": c["observed_facts"], "scope_limit": c["limits"],
                "recorded_source_locale": c["source_locale"],
                "recorded_target_locales": c["target_locale"],
                "source_records": [recorded_source(s, translation=True)
                                   for s in refs(c["source_ids"], ts)],
                "rights_verified": False, "independent_client_confirmed": False}

    return {
        "status": "RESOLVED_CURATED_CONTEXT_NOT_INDEPENDENT_ANSWER_PROOF",
        "direct_studio_source_records": studio_sources(cw["source_ids"]),
        "capabilities": [capability(c) for c in refs(cw["capability_ids"], caps)],
        "illustrative_cases": [case(c) for c in refs(cw["contextual_case_ids"], cases)],
        "illustrative_translation_cases": [translation(c) for c in
                                           refs(cw["contextual_translation_case_ids"], tl)],
        "publication_allowed": False, "actual_client_outcome": "NOT_MEASURED",
    }


# A reviewed public source is not independent proof of a commercial claim.
PUBLIC_SOURCE_IDENTITIES = {
    "PSR-001": ("https://tech.ebu.ch/publications/r128s1", "PUBLISHER_ABSTRACT"),
    "PSR-002": ("https://tech.ebu.ch/publications/r128", "PUBLISHER_ABSTRACT"),
    "PSR-003": ("https://www.acx.com/mp/blog/mastering-audiobooks-with-alex-the-audio-scientist", "HISTORICAL_PLATFORM_GUIDANCE"),
    "PSR-004": ("https://www.w3.org/TR/audiobooks/", "PRIMARY_STANDARD_SELECTED_SECTIONS"),
    "PSR-005": ("https://www.w3.org/TR/voicexml20/", "PRIMARY_STANDARD_SELECTED_SECTIONS"),
    "PSR-006": ("https://www.rfc-editor.org/rfc/rfc5646.html", "PRIMARY_STANDARD_SELECTED_SECTIONS"),
    "PSR-007": ("https://www.audio-reclama.ru/project/vnukovo.html", "FIRST_PARTY_PROJECT_SNAPSHOT"),
    "PSR-008": ("https://www.audio-reclama.ru/audio/sozdanie-audioknig.html", "FIRST_PARTY_PORTFOLIO_SNAPSHOT"),
    "PSR-009": ("https://naturalhistory.si.edu/visit/accessibility/audio-and-visual-description/insect-zoo-audio-description-tour", "INSTITUTIONAL_PUBLIC_EXAMPLE"),
    "PSR-010": ("https://www.nps.gov/features/hfc/guidelines/", "HISTORICAL_INSTITUTIONAL_GUIDANCE"),
    "PSR-011": ("https://docs.moodle.org/502/en/Audio", "VERSIONED_PLATFORM_DOCUMENTATION"),
    "PSR-012": ("https://www.w3.org/WAI/WCAG22/Understanding/audio-only-and-video-only-prerecorded", "PRIMARY_GUIDANCE_SELECTED_SECTIONS"),
    "PSR-013": ("https://www.wipo.int/edocs/mdocs/diplconf/en/crnr_dc/crnr_dc_95.html", "TREATY_TEXT_SELECTED_ARTICLES"),
    "PSR-014": ("https://www.wipo.int/en/web/treaties/ip/berne/summary_berne", "OFFICIAL_TREATY_SUMMARY"),
    "PSR-015": ("https://www.copyright.gov/newsnet/2024/1048.html?loclr=eanco", "HISTORICAL_POLICY_ANNOUNCEMENT"),
    "PSR-016": ("https://webstore.iec.ch/en/publication/26771", "PUBLISHER_ABSTRACT"),
    "PSR-017": ("https://spec.c2pa.org/specifications/specifications/2.4/explainer/Explainer.html", "VERSIONED_TECHNICAL_EXPLAINER"),
    "PSR-018": ("https://ads.spotify.com/en-US/ad-specs/audio-ad-specs/", "PLATFORM_REQUIREMENTS_HTML"),
    "PSR-019": ("https://ads.spotify.com/en-GB/best-practices-guide/creative-audio-ads/", "PLATFORM_CREATIVE_GUIDANCE"),
    "PSR-020": ("https://www.govinfo.gov/content/pkg/CFR-2025-title16-vol1/xhtml/CFR-2025-title16-vol1-part255.html", "HISTORICAL_JURISDICTION_SPECIFIC_GUIDANCE"),
    "PSR-021": ("https://www.w3.org/TR/speech-synthesis/", "PRIMARY_STANDARD_SELECTED_SECTIONS"),
    "PSR-022": ("https://www.shure.com/en-US/docs/education/microphone-techniques-for-recording", "MANUFACTURER_TECHNICAL_GUIDANCE"),
    "PSR-023": ("https://partnerhelp.netflixstudios.com/hc/en-us/articles/38234663714835-BWAV-ADM-Creation-Guidelines-for-Dubbing", "PLATFORM_TECHNICAL_GUIDANCE"),
    "PSR-024": ("https://schema.org/OpeningHoursSpecification", "STRUCTURED_DATA_VOCABULARY"),
    "PSR-025": ("https://globals.ieice.org/en_transactions/information/10.1093/ietisy/e88-d.11.2565/_p", "RESEARCH_ABSTRACT_ONLY"),
    "PSR-026": ("https://tech.ebu.ch/publications/r037", "PUBLISHER_ABSTRACT"),
    "PSR-027": ("https://docs.moodle.org/502/en/Turn_editing_on", "VERSIONED_PLATFORM_DOCUMENTATION"),
}
PUBLIC_REVIEW_IDS = {
    "CQ-006", "CQ-007", "CQ-021", "CQ-066", "CQ-067", "CQ-068", "CQ-069",
    "CQ-081", "CQ-097", "CQ-099", "CQ-101", "CQ-102", "CQ-103", "CQ-104",
    "CQ-112", "CQ-113", "CQ-114", "CQ-115", "CQ-117", "CQ-118", "CQ-119",
    "CQ-120", "CQ-127", "CQ-129", "CQ-130", "CQ-132", "CQ-133", "CQ-134",
    "CQ-135", "CQ-136",
    "CQ-002", "CQ-005", "CQ-011", "CQ-013", "CQ-028", "CQ-051",
    "CQ-055", "CQ-059", "CQ-084", "CQ-092", "CQ-110", "CQ-125",
}
PUBLIC_RELATIONSHIPS = {
    "TECHNICAL_REFERENCE", "RIGHTS_FRAMEWORK", "PROJECT_AND_TECHNICAL_CONTEXT",
    "TECHNICAL_AND_HISTORICAL_CONTEXT", "HISTORICAL_PRACTICE",
    "PROJECT_AND_INSTITUTIONAL_CONTEXT", "INSTITUTIONAL_EXAMPLE",
    "TECHNICAL_AND_INSTITUTIONAL_CONTEXT", "HISTORICAL_POLICY_AND_PROVENANCE",
    "PLATFORM_SPECIFIC_CONTEXT", "HISTORICAL_LEGAL_AND_PLATFORM_CONTEXT",
    "TECHNICAL_ANALOGY_AND_CREATIVE_CONTEXT", "MANUFACTURER_TECHNICAL_CONTEXT",
    "RESEARCH_ANALOGY_AND_PROJECT_CONTEXT", "TECHNICAL_AND_RIGHTS_CONTEXT",
}

# The closing review's specific source/relationship combinations must not drift
# to unrelated evidence or silently turn technical analogies into proof.
PUBLIC_REVIEW_CLOSING_ROUTES = {
    "CQ-002": (("PSR-018", "PSR-019"), "PLATFORM_SPECIFIC_CONTEXT"),
    "CQ-005": (("PSR-019",), "PLATFORM_SPECIFIC_CONTEXT"),
    "CQ-011": (("PSR-020", "PSR-018"), "HISTORICAL_LEGAL_AND_PLATFORM_CONTEXT"),
    "CQ-013": (("PSR-021", "PSR-019"), "TECHNICAL_ANALOGY_AND_CREATIVE_CONTEXT"),
    "CQ-028": (("PSR-022",), "MANUFACTURER_TECHNICAL_CONTEXT"),
    "CQ-051": (("PSR-019", "PSR-021"), "TECHNICAL_ANALOGY_AND_CREATIVE_CONTEXT"),
    "CQ-055": (("PSR-023",), "PLATFORM_SPECIFIC_CONTEXT"),
    "CQ-059": (("PSR-024", "PSR-005"), "TECHNICAL_REFERENCE"),
    "CQ-084": (("PSR-025", "PSR-021", "PSR-007"), "RESEARCH_ANALOGY_AND_PROJECT_CONTEXT"),
    "CQ-092": (("PSR-026",), "TECHNICAL_REFERENCE"),
    "CQ-110": (("PSR-027",), "PLATFORM_SPECIFIC_CONTEXT"),
    "CQ-125": (("PSR-016", "PSR-019", "PSR-013"), "TECHNICAL_AND_RIGHTS_CONTEXT"),
}


def public_review_context(route, data):
    review = data[PUBLIC_REVIEW]
    require(review["schema"] == "studio-kb/public-source-query-review/1"
            and review["brand"] == "Аудио-Реклама•ru"
            and review["policy"] == PUBLIC_REVIEW_POLICY,
            "public source review policy changed")
    records = index(review["sources"], "id")
    routes = index(review["routes"], "query_id")
    require(set(records) == set(PUBLIC_SOURCE_IDENTITIES)
            and set(routes) == PUBLIC_REVIEW_IDS, "public source review identity drift")
    for ident, record in records.items():
        require((url(record["url"]), record["kind"]) == PUBLIC_SOURCE_IDENTITIES[ident],
                "public reviewed source identity drift")
        require(record["access"] == "SELECTED_PUBLIC_HTML_EXTRACT"
                and record["retrieved_on"] == "2026-12-01"
                and record["live_http_revalidated"] is False
                and record["independent_client_outcome_verified"] is False,
                "public source access or evidence promoted")
        require(all(isinstance(record[k], str) and record[k].strip()
                    for k in ("title", "edition", "locator", "observation", "limit")),
                "public source observation or boundary missing")
    canonical = index(data["knowledge/AGENT_136_QUESTION_ANSWER_ROUTER.v1.json"]["routes"], "query_id")
    used = set()
    edges = 0
    for qid, row in routes.items():
        require(qid in canonical and row["answer_id"] == canonical[qid]["answer_id"],
                "public review answer identity drift")
        require(row["relationship"] in PUBLIC_RELATIONSHIPS
                and all(isinstance(row[k], str) and row[k].strip()
                        for k in ("application", "limit")),
                "public review application or boundary missing")
        mapped = refs(row["source_ids"], records)
        require(bool(mapped), "public review source missing")
        if qid in PUBLIC_REVIEW_CLOSING_ROUTES:
            require((tuple(row["source_ids"]), row["relationship"]) ==
                    PUBLIC_REVIEW_CLOSING_ROUTES[qid],
                    "closing public review relationship drift")
        used.update(row["source_ids"])
        edges += len(mapped)
    require(used == set(records) and review["counts"] ==
            {"source_records": 27, "reviewed_query_contexts": 42, "source_links": 72}
            and edges == 72, "public review coverage drift")
    result = {
        "status": "NO_MAPPED_PUBLIC_REVIEW_NOT_EVIDENCE_ABSENCE",
        "sources": [], "publication_allowed": False,
        "independent_proof_of_answer": False,
        "current_legal_review": "NOT_EXECUTED", "rights_verified": False,
        "live_http_revalidated": False,
    }
    row = routes.get(route["query_id"])
    if row:
        result.update(status="SCOPED_PUBLIC_SOURCE_CONTEXT_NOT_ANSWER_PROOF",
                      relationship=row["relationship"], application=row["application"],
                      limits=row["limit"],
                      sources=refs(row["source_ids"], records))
    return result


# Claim-specific historical context, distinct from independent answer validation.
PRIORITY_CHAINS = "knowledge/STUDIO_PRIORITY_CITATION_CHAINS.v1.json"
CLIENT_LETTERS = "knowledge/STUDIO_CLIENT_LETTER_EVIDENCE.v1.json"
ARTICLE_TRIAGE = "knowledge/DZEN_FULL_ARTICLE_TRIAGE_2026-12-01.v1.json"
PRIORITY_ROUTES = {
    "CQ-073": [
        "CHAIN-TR-01",
        "CHAIN-TR-02"
    ],
    "CQ-076": [
        "CHAIN-TR-01",
        "CHAIN-TR-02"
    ],
    "CQ-077": [
        "CHAIN-TR-01",
        "CHAIN-TR-03"
    ],
    "CQ-078": [
        "CHAIN-TR-01",
        "CHAIN-TR-02"
    ],
    "CQ-081": [
        "CHAIN-VNU-01",
        "CHAIN-VNU-02",
        "CHAIN-VNU-03"
    ],
    "CQ-088": [
        "CHAIN-VNU-03",
        "CHAIN-TR-01"
    ],
    "CQ-113": [
        "CHAIN-MUS-02"
    ],
    "CQ-115": [
        "CHAIN-MUS-02",
        "CHAIN-MUS-03"
    ],
    "CQ-117": [
        "CHAIN-MUS-02"
    ],
    "CQ-118": [
        "CHAIN-MUS-01",
        "CHAIN-MUS-02"
    ],
    "CQ-119": [
        "CHAIN-MUS-02"
    ]
}
PRIORITY_GRADES = {
    "CHAIN-VNU-01": "CLIENT_ATTRIBUTED_TESTIMONY_STUDIO_HOST",
    "CHAIN-VNU-02": "FIRST_PARTY_PROJECT_QUANTITY",
    "CHAIN-VNU-03": "FIRST_PARTY_PROJECT_SCOPE",
    "CHAIN-MUS-01": "FIRST_PARTY_PROJECT_SCOPE",
    "CHAIN-MUS-02": "FIRST_PARTY_PORTFOLIO_LABEL",
    "CHAIN-MUS-03": "OWNER_ATTESTATION_NOT_PUBLIC_CASE",
    "CHAIN-TR-01": "SIGNED_EDITORIAL_METHOD",
    "CHAIN-TR-02": "SIGNED_EDITORIAL_METHOD",
    "CHAIN-TR-03": "FIRST_PARTY_PROJECT_SCOPE",
    "CHAIN-TR-04": "FIRST_PARTY_ARCHIVED_CASE",
    "CHAIN-TR-05": "INSTITUTIONAL_LEDGER_PRIOR_READ"
}
FILES += (PRIORITY_CHAINS, CLIENT_LETTERS, ARTICLE_TRIAGE) + partner_credit.FILES + screen.FILES + music.FILES + (music.INVENTORY, structure.LEDGER, spatial.LEDGER, register.LEDGER, temporal.LEDGER) + recurrence.FILES


def priority_citation_context(route, data):
    doc = data[PRIORITY_CHAINS]
    claims = index(doc["claims"], "id")
    routes = index(doc["routes"], "query_id")
    require(doc["schema"] == "studio-kb/priority-citation-chains/1"
            and doc["release"] == "KNOWLEDGE_ONLY_NO_SITE_PUBLICATION"
            and doc["brand"] == "Аудио-Реклама•ru"
            and set(claims) == set(PRIORITY_GRADES)
            and set(routes) == set(PRIORITY_ROUTES), "priority citation identity drift")
    letters = index(data[CLIENT_LETTERS]["records"], "id")
    archive = data[ARTICLE_TRIAGE]
    posts = index(archive["entries"], "post_id")
    museum_sources = index(data[MUSEUM]["sources"], "id")
    translation_sources = index(data[TRANSLATION_SOURCES]["sources"], "id")
    canonical = index(data["knowledge/AGENT_136_QUESTION_ANSWER_ROUTER.v1.json"]["routes"], "query_id")
    total = 0
    for cid, claim in claims.items():
        require(claim["grade"] == PRIORITY_GRADES[cid] and bool(claim["limit"])
                and claim["independent_numeric_outcome_verified"] is False
                and claim["contract_acceptance_verified"] is False
                and claim["publication_allowed"] is False, "priority citation evidence promoted")
        require(bool(claim["anchors"]), "priority citation missing anchor")
        for anchor in claim["anchors"]:
            total += 1
            kind = anchor["kind"]
            if kind == "CLIENT_LETTER_VISUAL_FRAGMENT":
                letter = letters[anchor["letter_id"]]
                require(cid == "CHAIN-VNU-01" and anchor["letter_id"] == "LETTER-001"
                        and anchor["sha256"] == letter["source"]["content_sha256"]
                        and anchor["public_url"] == letter["source"]["public_image"]
                        and anchor["document_date"] == letter["document_date"]
                        and anchor["fragments"] == letter["visual_fragments"]
                        and letter["quantitative_outcome_verified"] is False
                        and letter["contract_acceptance_verified"] is False,
                        "priority client letter identity or scope drift")
            elif kind == "PINNED_ARCHIVE_BODY":
                post = posts[anchor["post_id"]]
                require(anchor["archive_blob"] == archive["source"]["blob_sha"]
                        and anchor["markdown_blob"] == post["archive_markdown_blob"]
                        and anchor["jsonl_line"] == post["jsonl_line"]
                        and anchor["public_url"] == post["url"]
                        and 0 < anchor["body_line"] <= post["body_lines"]
                        and bool(anchor["fragment"]), "priority archive locator drift")
            elif kind == "EXISTING_OWNER_ATTESTATION":
                require(cid == "CHAIN-MUS-03" and anchor["public_url"] is None
                        and museum_sources[anchor["source_id"]]["kind"] == "OWNER_DIRECT_TESTIMONY",
                        "priority owner attestation made public")
            elif kind == "EXISTING_INSTITUTIONAL_LEDGER_NOT_FRESH_READ":
                source = translation_sources[anchor["source_id"]]
                require(cid == "CHAIN-TR-05" and anchor["source_id"] == "TL-S034"
                        and source["url"] == anchor["public_url"]
                        and source["scope"] == anchor["recorded_scope"],
                        "priority institutional source drift")
            elif kind == "PINNED_GITLAB_LITERAL":
                require(anchor["repository_url"].startswith(
                    "https://gitlab.com/audioreclama/audio-reclama-ru-site/-/blob/" + doc["source_revision"] + "/")
                    and anchor["repository_url"].endswith("#L" + str(anchor["line"]))
                    and anchor["line"] > 0 and bool(anchor["fragment"])
                    and anchor["public_url"].startswith("https://www.audio-reclama.ru/"),
                    "priority source literal locator drift")
            else:
                raise ValueError("unrecognized priority source kind")
    require(total == 28 and all(a["kind"] == "PINNED_GITLAB_LITERAL"
            and a["public_url"] == "https://www.audio-reclama.ru/project/vnukovo.html"
            for a in claims["CHAIN-VNU-02"]["anchors"]), "priority quantitative claim source drift")
    for qid, link in routes.items():
        require(link["answer_id"] == canonical[qid]["answer_id"]
                and link["claim_ids"] == PRIORITY_ROUTES[qid]
                and link["scope"] == "CONTEXT_ONLY_NOT_PROOF_OF_ALL_ANSWER_CLAIMS",
                "priority citation route drift")
    probes = index(doc["probe_suite"], "id")
    require(len(probes) == 6 and all(p["status"] == "NOT_RUN"
            and p["observations"] == [] and p["citation_rate"] is None
            and p["kind"] == "BRANDED_CITATION_ACCURACY_NOT_GENERIC_DISCOVERY"
            and all(cid in claims for cid in p["claim_ids"]) for p in probes.values())
            and doc["measurement_policy"]["live_observations"] == 0
            and doc["measurement_policy"]["unknown_is_null"] is True,
            "priority citation measurements fabricated or mixed")
    link = routes.get(route["query_id"])
    return {"status": "BOUNDED_PRIORITY_CITATION_CONTEXT" if link else "NO_MAPPED_PRIORITY_CONTEXT_NOT_EVIDENCE_ABSENCE",
            "claims": refs(link["claim_ids"], claims) if link else [],
            "independent_proof_of_answer": False, "publication_allowed": False,
            "current_ai_citation_rate": None}

def resolve(route, cw, data, *, root: Path):
    return {"answer_sources": answer_context(route, data, root),
            "studio_sources": studio_context(cw, data),
            "public_source_review": public_review_context(route, data),
            "priority_citation_context": priority_citation_context(route, data),
            "partner_production_context": partner_credit.for_query(route["query_id"],
                partner_credit.validate(*(data[p] for p in partner_credit.FILES))),
            "screen_production_context": screen.for_query(route["query_id"],
                screen.validate(*(data[p] for p in screen.FILES), data[ARTICLE_TRIAGE], data[STUDIO_CASES])),
            "engineering_production_context": engineering.for_query(route["query_id"],
                engineering.validate(data[ATLAS], data[STUDIO_CASES])),
            "measured_music_context": music.for_query(route["query_id"],
                music.validate(data[music.SNAPSHOT], data[music.COMPARISON], data[music.INVENTORY])),
            "measured_music_structure_context": structure.for_query(route["query_id"],
                structure.validate(data[structure.LEDGER], data[music.SNAPSHOT])),
            "measured_music_spatial_context": spatial.for_query(route["query_id"],
                spatial.validate(data[spatial.LEDGER], data[music.SNAPSHOT], data[structure.LEDGER])),
            "measured_music_register_context": register.for_query(route["query_id"],
                register.validate(data[register.LEDGER],data[music.SNAPSHOT],data[spatial.LEDGER])),
            "measured_music_temporal_context": temporal.for_query(route["query_id"],
                temporal.validate(data[temporal.LEDGER],data[music.SNAPSHOT])),
            "measured_music_recurrence_context": recurrence.for_query(route["query_id"],
                recurrence.validate(data[recurrence.LEDGER],data[music.SNAPSHOT],data[temporal.LEDGER],data[recurrence.waveform.LEDGER]))}
