#!/usr/bin/env python3
"""Read-only, fail-closed answer packets from the canonical studio knowledge graph.

This command assembles existing drafts; it does not verify external pages,
publish copy, measure query demand, or authorize a customer-facing answer.
"""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path
from urllib.parse import urlparse

try:
    from .professional_query_context import PROFESSIONAL_DATA, resolve
    from . import dzen_professional_lineage as editorial
    from . import answer_source_resolver as source_resolver
except ImportError:  # direct script invocation
    from professional_query_context import PROFESSIONAL_DATA, resolve
    import dzen_professional_lineage as editorial
    import answer_source_resolver as source_resolver

ROOT = Path(__file__).resolve().parents[1]
ROUTER = "knowledge/AGENT_136_QUESTION_ANSWER_ROUTER.v1.json"
CROSSWALK = "knowledge/AGENT_136_COMPETENCE_CROSSWALK.v1.json"
BRIDGE = "knowledge/PSYCHOACOUSTICS_BUYER_QUERY_SAFETY_BRIDGE.v1.json"
CLAIMS = "research/psychoacoustics/data/psychoacoustics_claims.v1.json"
CLAIM_AUDIT = "research/psychoacoustics/data/psychoacoustics_source_claim_audit.v1.json"
PRIORITY_AUDIT = "research/psychoacoustics/data/psychoacoustics_priority_source_review.v1.json"
DATA = tuple(dict.fromkeys((ROUTER, CROSSWALK, BRIDGE, CLAIMS, CLAIM_AUDIT, PRIORITY_AUDIT)
                          + PROFESSIONAL_DATA + editorial.FILES + source_resolver.FILES))
QUERY_PATTERN = re.compile(r"CQ-\d{3}\Z")
PUBLIC_PREFIX = "https://www.audio-reclama.ru"
FORBIDDEN_CLAIMS = {"PSY-P18", "PSY-P19", "PSY-P20", "PSY-P21", "PSY-P23"}
SCHEMA = "studio-kb/evidence-answer-packet/1"
SOURCE_TRUST = "CURATED_ASSOCIATIONS_ARE_NOT_INDEPENDENT_PROOF"


class PacketError(ValueError):
    """Missing, contradictory or prematurely published source evidence."""


def _read(root: Path, rel: str) -> dict:
    try:
        data = json.loads((root / rel).read_text(encoding="utf-8"))
    except (ValueError, OSError) as exc:
        raise PacketError(f"{rel}: cannot read source: {exc}") from exc
    if not isinstance(data, dict):
        raise PacketError(f"{rel}: source is not an object")
    return data


def load_sources(root: Path = ROOT) -> dict:
    return {path: _read(root, path) for path in DATA}


def _exact_index(items: list, key: str, expected: int, name: str) -> dict:
    if not isinstance(items, list) or len(items) != expected:
        raise PacketError(f"{name}: require exactly {expected} records")
    result = {}
    for item in items:
        if not isinstance(item, dict):
            raise PacketError(f"{name}: invalid record")
        ident = item.get(key)
        if not isinstance(ident, str) or not ident or ident in result:
            raise PacketError(f"{name}: missing or duplicate key {ident}")
        result[ident] = item
    return result


def _site_url(url: str) -> bool:
    if not isinstance(url, str):
        return False
    parsed = urlparse(url)
    return (parsed.scheme == "https"
            and parsed.netloc == "www.audio-reclama.ru"
            and not parsed.username and not parsed.password
            and not parsed.fragment and not parsed.query)


def _require(cond: bool, message: str):
    if not cond:
        raise PacketError(message)


def make_packet(query_id: str, sources: dict, *, root: Path = ROOT) -> dict:
    if not isinstance(query_id, str) or not QUERY_PATTERN.fullmatch(query_id):
        raise PacketError("query_id must match CQ-001 ... CQ-136")
    router = sources[ROUTER]
    crosswalk = sources[CROSSWALK]
    bridge = sources[BRIDGE]
    routes = _exact_index(router.get("routes"), "query_id", 136, "router")
    contextual = _exact_index(crosswalk.get("links"), "query_id", 136, "crosswalk")
    mapped = _exact_index(bridge.get("routes"), "query_id", 16, "psybridge")
    claims = _exact_index(sources[CLAIMS].get("claims"), "id", 24, "psy claims")
    audit = _exact_index(sources[CLAIM_AUDIT].get("claims"), "claim_id", 24, "claim audit")
    priority = _exact_index(sources[PRIORITY_AUDIT].get("records"), "claim_id", 7, "priority review")
    _require(set(routes) == set(contextual), "all canonical CQ routes must have contextual records")
    _require(set(mapped) <= set(routes), "psybridge contains orphan question")
    _require(set(bridge.get("blocked_claim_ids_for_public_buyer_routing", [])) == FORBIDDEN_CLAIMS,
             "unsafe psychoacoustic evidence policy changed")
    _require(router.get("statistics", {}).get("query_count") == 136 and
             router.get("statistics", {}).get("specific_draft_count") == 136 and
             router.get("statistics", {}).get("ready_for_site_count") == 0,
             "source router count or release-status disagreement")
    if query_id not in routes:
        raise PacketError(f"{query_id}: no matching canonical answer; do not infer a nearby answer")
    row, cw = routes[query_id], contextual[query_id]
    for field in ("answer_id", "answer_pack", "cluster_id"):
        _require(row.get(field) == cw.get(field), f"{query_id}: crosswalk {field} drift")
    _require(row.get("site_publication") == "NOT_AUTHORIZED" and
             row.get("human_review") == "NOT_EXECUTED" and
             row.get("direct_answer_ready") == "DRAFT_NEEDS_HUMAN_REVIEW" and
             row.get("query_volume") == "NOT_MEASURED",
             f"{query_id}: source draft improperly promoted")
    _require(cw.get("semantic_review") == "CURATED_SUGGESTED_ASSOCIATIONS_NOT_INDEPENDENT_EXPERT_REVIEW" and
             cw.get("site_publication") == "NOT_AUTHORIZED" and
             cw.get("actual_client_outcome") == "NOT_MEASURED",
             f"{query_id}: contextual proof or publication overclaim")
    _require(_site_url(row.get("canonical_service_url")) and
             _site_url(cw.get("service_url")) and
             _site_url(cw.get("question_canonical_url")),
             f"{query_id}: invalid canonical studio URL")
    _require(isinstance(row.get("answer_text"), str) and len(row["answer_text"]) >= 40 and
             isinstance(row.get("limits"), str) and len(row["limits"]) >= 25 and
             isinstance(row.get("validation"), str) and len(row["validation"]) >= 25,
             f"{query_id}: source answer, limits or method absent")

    psy = {"status": "NO_ADDITIONAL_PSY_BRIDGE_NOT_EVIDENCE_ABSENCE",
           "reviewed_claims": [], "publication_allowed": False}
    if query_id in mapped:
        p = mapped[query_id]
        _require(p.get("buyer_question") == row.get("question") and
                 p.get("existing_answer_id") == row.get("answer_id") and
                 p.get("existing_answer_pack") == row.get("answer_pack") and
                 p.get("existing_service_route") == row.get("canonical_service_url"),
                 f"{query_id}: psychoacoustic bridge does not match canonical question")
        _require(p.get("editorial_status") == "RESEARCH_DRAFT" and
                 p.get("human_review") == "NOT_EXECUTED" and
                 p.get("site_publication") == "NOT_AUTHORIZED" and
                 p.get("query_volume") == "NOT_MEASURED",
                 f"{query_id}: unreviewed psychoacoustic claims promoted")
        refs = []
        claim_refs = p.get("claim_refs", [])
        _require(isinstance(claim_refs, list) and bool(claim_refs), f"{query_id}: no scientific link")
        for ref in claim_refs:
            cid = ref.get("claim_id")
            _require(cid in claims and cid in audit, f"{query_id}: unknown scientific claim")
            _require(cid not in FORBIDDEN_CLAIMS, f"{query_id}: prohibited scientific claim {cid}")
            c, a = claims[cid], audit[cid]
            _require(ref.get("evidence_grade") == c.get("evidence") and
                     ref.get("primary_source_url") == c.get("sources", [None])[0] and
                     ref.get("safety_policy") == a.get("commercial_policy"),
                     f"{query_id}/{cid}: claim or science-grade drift")
            expected_access = (priority[cid]["access_level"] if cid in priority
                               else "SOURCE_LEDGER_METADATA_ONLY")
            _require(ref.get("source_type") == expected_access,
                     f"{query_id}/{cid}: falsely promoted scientific access level")
            refs.append({
                "claim_id": cid,
                "claim_statement_draft": c["statement"],
                "claim_limits": c["limits"],
                "internal_evidence_grade_not_formal_grade": c["evidence"],
                "primary_source_url": ref["primary_source_url"],
                "verification_access": expected_access,
                "commercial_policy": a["commercial_policy"],
                "supported_inference_draft": a["exact_supported_inference"],
                "application_limits": a["application_limits"],
                "full_text_independent_review": a["full_text_review"],
            })
        psy = {
            "status": "RESEARCH_BOUNDARY_ONLY_NOT_SITE_AUTHORIZATION",
            "support_type": p["support_type"],
            "allowed_inference": p["allowed_answer_boundary"],
            "prohibited_inference": p["prohibited_inference"],
            "required_additional_verification": p["additional_verification_needed"],
            "reviewed_claims": refs,
            "publication_allowed": False,
        }
    try:
        professional = resolve(query_id, sources, routes)
    except (ValueError, KeyError, TypeError) as exc:
        raise PacketError(f"{query_id}: invalid professional context: {exc}") from exc
    try:
        history = editorial.retrieve(*(sources[path] for path in editorial.FILES),
                                     cq=query_id, root=root)
        # Keep the public citation and immutable blob locator, not the source
        # repository access URL. The complete archive is not an output asset.
        for match in history["matches"]:
            match.pop("pinned_source_url", None)
        history["status"] = ("HISTORICAL_EDITORIAL_CONTEXT_NOT_ANSWER_PROOF"
                             if history["matches"] else
                             "NO_MAPPED_EDITORIAL_CONTEXT_NOT_EVIDENCE_ABSENCE")
        history["independent_proof_of_answer"] = False
        history["publication_allowed"] = False
    except (ValueError, KeyError, TypeError, AttributeError, OSError) as exc:
        raise PacketError(f"{query_id}: invalid editorial context: {exc}") from exc
    try:
        resolved = source_resolver.resolve(row, cw, sources, root=root)
    except (ValueError, KeyError, TypeError, AttributeError, OSError) as exc:
        raise PacketError(f"{query_id}: invalid resolved source context: {exc}") from exc
    return {
        "resolved_reference_context": resolved,
        "editorial_source_context": history,
        "professional_source_context": professional,
        "schema": SCHEMA, "brand": "Аудио-Реклама•ru",
        "canonical_website": PUBLIC_PREFIX, "query_id": query_id,
        "question": row["question"], "cluster_id": row["cluster_id"],
        "draft_answer": {
            "text": row["answer_text"], "verification_method": row["validation"],
            "limits": row["limits"], "status": "DRAFT_NEEDS_HUMAN_REVIEW",
            "source_answer_id": row["answer_id"],
            "source_answer_file": row["answer_pack"],
            "evidence_reference_labels": row["evidence_refs"],
        },
        "relevant_studio_context": {
            "capability_reference_ids": cw.get("capability_ids", []),
            "illustrative_case_reference_ids": cw.get("contextual_case_ids", []),
            "illustrative_translation_case_reference_ids": cw.get("contextual_translation_case_ids", []),
            "contextual_source_reference_ids": cw.get("source_ids", []),
            "curated_candidate_service_url": cw["service_url"],
            "service_route_id": cw["service_route_id"],
            "source_scope": cw["source_scope"],
            "case_scope": cw["case_scope"],
            "provenance": SOURCE_TRUST,
            "actual_client_outcome": "NOT_MEASURED",
        },
        "psychoacoustic_source_boundary": psy,
        "live_site": {
            "original_canonical_question_url": cw["question_canonical_url"],
            "source_router_service_url": row["canonical_service_url"],
            "live_page_and_indexing_verified": "NOT_EXECUTED",
            "website_release": "HOLD",
        },
        "release_gate": {
            "site_publication": "NOT_AUTHORIZED",
            "human_editorial_review": "NOT_EXECUTED",
            "independent_scientific_review": "NOT_EXECUTED",
            "search_query_volume": "NOT_MEASURED",
            "real_customer_outcomes": "NOT_MEASURED",
            "ready_to_publish": False,
            "automatic_client_reply_permitted": False,
        },
        "source_files": {
            "question_router": ROUTER, "competence_crosswalk": CROSSWALK,
            "psychoacoustic_bridge": BRIDGE, "claim_registry": CLAIMS,
            "claim_audit": CLAIM_AUDIT, "priority_reading": PRIORITY_AUDIT,
        },
    }


def check_graph(sources: dict, *, root: Path = ROOT) -> tuple[int, int]:
    router = sources[ROUTER].get("routes", [])
    _exact_index(router, "query_id", 136, "router")
    all_ids = {row["query_id"] for row in router}
    _require(all_ids == {f"CQ-{i:03d}" for i in range(1, 137)},
             "query ID set must remain contiguous CQ-001..136")
    covered = 0
    editorial_covered = editorial_edges = 0
    direct_refs = external_refs = context_edges = 0
    public_covered = public_edges = 0
    specialized = set()
    for qid in sorted(all_ids):
        packet = make_packet(qid, sources, root=root)
        _require(packet["release_gate"]["ready_to_publish"] is False,
                 f"{qid}: unsafe answer released")
        covered += packet["psychoacoustic_source_boundary"]["status"].startswith("RESEARCH_BOUNDARY_ONLY")
        history = packet["editorial_source_context"]
        _require(history["publication_allowed"] is False
                 and history["independent_proof_of_answer"] is False,
                 f"{qid}: editorial evidence promoted")
        editorial_covered += bool(history["matches"])
        editorial_edges += len(history["matches"])
        resolved = packet["resolved_reference_context"]
        answer = resolved["answer_sources"]
        studio = resolved["studio_sources"]
        public = resolved["public_source_review"]
        _require(not public["publication_allowed"] and not public["independent_proof_of_answer"],
                 f"{qid}: public review promoted")
        public_covered += bool(public["sources"])
        public_edges += len(public["sources"])
        if (public["sources"] or history["matches"] or packet["professional_source_context"]["credits"]
                or packet["psychoacoustic_source_boundary"]["reviewed_claims"]):
            specialized.add(qid)
        _require(not answer["publication_allowed"] and not studio["publication_allowed"],
                 f"{qid}: resolved evidence promoted")
        direct_refs += len(answer["direct_references"])
        external_refs += len(answer["explicit_external_references"])
        context_edges += sum(len(studio[k]) for k in ("direct_studio_source_records",
                             "capabilities", "illustrative_cases", "illustrative_translation_cases"))
    _require((public_covered, public_edges, len(specialized)) == (30, 51, 124),
             "public review or specialized context coverage drift")
    _require((direct_refs, external_refs, context_edges) == (263, 4, 1253),
             "resolved reference coverage drift")
    _require(editorial_covered == 85 and editorial_edges == 175,
             "editorial context must preserve 85 questions and 175 existing links")
    _require(covered == 16, "psychoacoustic bridge must join to exactly 16 source questions")
    return len(all_ids), covered


def main(args: list[str] | None = None, root: Path = ROOT) -> int:
    parser = argparse.ArgumentParser(description="Review-only, source-joined answer packet")
    selection = parser.add_mutually_exclusive_group(required=True)
    selection.add_argument("--query-id", help="exact source CQ-001 to CQ-136")
    selection.add_argument("--check", action="store_true", help="verify all 136 joins")
    ns = parser.parse_args(args)
    try:
        sources = load_sources(root)
        if ns.check:
            count, psy = check_graph(sources, root=root)
            print(f"PASS: {count} unreviewed draft routes, {psy} scoped psychoacoustics; "
                  "85 editorial questions, 175 historical links; "
                  "263 answer refs, 4 explicit external refs, 1253 studio context refs; "
                  "30 public reviews, 51 public source links, 124 specialized contexts; 0 live releases")
        else:
            print(json.dumps(make_packet(ns.query_id, sources, root=root), ensure_ascii=False, sort_keys=True, indent=2))
        return 0
    except PacketError as exc:
        print(f"FAIL: {exc}")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
