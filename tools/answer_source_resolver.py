"""Resolve existing answer/case references without promoting evidence or publication."""
from pathlib import Path, PurePosixPath
from urllib.parse import urlparse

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
ATLAS = "knowledge/STUDIO_COMPETENCE_ATLAS.v1.json"
TRANSLATION_CASES = "knowledge/TRANSLATION_LOCALIZATION_CASE_ATLAS.v2.json"
TRANSLATION_SOURCES = "knowledge/TRANSLATION_LOCALIZATION_SOURCE_LEDGER.v2.json"
MUSEUM = "knowledge/MUSEUM_AUDIOGUIDE_EVIDENCE.v1.json"
FILES = PACKS + (STUDIO_SOURCES, STUDIO_CASES, ATLAS, TRANSLATION_CASES,
                 TRANSLATION_SOURCES, MUSEUM)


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


def studio_context(cw, data):
    sr = index(data[STUDIO_SOURCES]["sources"], "id")
    caps = index(data[ATLAS]["competencies"], "id")
    cases = index(data[STUDIO_CASES]["projects"], "id")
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
                "current_terms_verified": False}

    def case(c):
        require(c["site_publication"] == "NOT_AUTHORIZED"
                and c["claims_current_relationship"] is False
                and c["rights_for_republication"] == "NOT_CHECKED"
                and c["independent_client_confirmed"] == "NOT_EXECUTED",
                "case verification promoted")
        return {"id": c["id"], "name": c["name"], "recorded_proof_level": c["proof_level"],
                "recorded_observation": c["documented_observation"],
                "scope_limit": c["scope_limit"], "source_records": studio_sources(c["source_ids"]),
                "rights_verified": False, "independent_client_confirmed": False}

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


def resolve(route, cw, data, *, root: Path):
    return {"answer_sources": answer_context(route, data, root),
            "studio_sources": studio_context(cw, data)}
