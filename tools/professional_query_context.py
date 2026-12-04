"""Resolve explicitly curated historical professional context, not answer proof."""
from __future__ import annotations

CONTEXT = "research/industry-authority/data/professional_query_context.v1.json"
PROFESSIONAL = "research/industry-authority/data/professional_contribution_evidence.v1.json"
ARCHIVE = "research/industry-authority/data/archive_professional_graph.v1.json"
PROFESSIONAL_DATA = (CONTEXT, PROFESSIONAL, ARCHIVE)
POLICY = {
    "role": "HISTORICAL_CONTEXT_ONLY",
    "site_publication": "NOT_AUTHORIZED",
    "current_availability_verified": False,
    "rights_verified": False,
    "independent_client_outcome_verified": False,
    "automatic_client_reply_permitted": False,
}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def index(rows, key):
    result = {}
    for row in rows:
        ident = key(row)
        require(ident not in result, "duplicate professional reference")
        result[ident] = row
    return result


def archive_key(row):
    return row["post_id"], row["person_id"], row["work"]


def resolve(query_id, sources, canonical_routes):
    bridge, prior, archive = (sources[path] for path in PROFESSIONAL_DATA)
    require(bridge["schema"] == "studio-kb/professional-query-context/1"
            and bridge["policy"] == POLICY, "professional context policy changed")
    require(prior["policy"]["production"] == archive["policy"]["production"] == "HOLD"
            and not prior["policy"]["rights_verified"]
            and not archive["policy"]["rights_verified"],
            "professional source policy changed")
    routes = index(bridge["routes"], lambda row: row["query_id"])
    require(set(routes) <= set(canonical_routes), "orphan professional query")
    for ident, route in routes.items():
        require(route["answer_id"] == canonical_routes[ident]["answer_id"],
                "professional answer ID drift")
        require(bool(route["refs"]) and bool(route["context"]) and bool(route["limits"]),
                "missing professional boundary")
    result = dict(POLICY, credits=[], status="NO_MAPPED_PROFESSIONAL_CONTEXT_NOT_EVIDENCE_ABSENCE")
    if query_id not in routes:
        return result
    route = routes[query_id]
    prior_credits = index(prior["credits"], lambda row: row["id"])
    prior_people = index(prior["persons"], lambda row: row["id"])
    prior_sources = index(prior["sources"], lambda row: row["id"])
    archive_credits = index(archive["credits"], archive_key)
    archive_people = index(archive["persons"], lambda row: row["id"])
    archive_sources = index(archive["sources"], lambda row: row["post_id"])
    seen = set()
    for ref in route["refs"]:
        registry = ref["registry"]
        if registry == "AUTH-008":
            key = ref["credit_id"]
            credit = prior_credits[key]
            person, source = prior_people[credit["person_id"]], prior_sources[credit["source_id"]]
            require(credit["role"] == ref["role"] and credit["evidence"] == ref["evidence"],
                    "professional role or evidence drift")
            require(credit["ready_to_publish"] is False
                    and credit["rights_verified"] is False
                    and credit["current_contract_verified"] is False,
                    "professional credit promoted")
            require(credit["evidence"] in {"EXPLICIT_ARCHIVED_BYLINE",
                    "EXPLICIT_ARCHIVED_PROJECT_CREDIT", "EXPLICIT_OWNED_DESCRIPTION_CREDIT",
                    "UNIVERSITY_INDEXED_TEXT"}, "unsupported professional evidence class")
            locator = credit["locator"]
            evidence = credit["evidence"]
            access = source["read_state"]
            scope = credit["claim"]
        elif registry == "AUTH-009":
            key = archive_key(ref)
            credit = archive_credits[key]
            person, source = archive_people[credit["person_id"]], archive_sources[credit["post_id"]]
            require(credit["confidence"] == ref["evidence"] == "EXPLICIT"
                    and credit["role"] == ref["role"] == "VOICE",
                    "ambiguous archive credit not permitted")
            require(credit["rights_verified"] is False
                    and credit["current_availability_verified"] is False,
                    "archive credit promoted")
            locator = f'Markdown lines {credit["line_start"]}-{credit["line_end"]}'
            evidence = credit["confidence"]
            access = source["scope"]
            scope = credit["work"]
        else:
            raise ValueError("unknown professional registry")
        require((registry, key) not in seen, "duplicate professional route credit")
        seen.add((registry, key))
        require(source["live_verified"] is False, "source access status changed; re-review required")
        result["credits"].append({
            "registry": registry, "reference": key, "professional_name_label": person["name"],
            "role": credit["role"], "evidence_class": evidence, "source_url": source["url"],
            "source_date": source["publication_date"], "source_access": access,
            "source_blob_sha": source["blob_sha"], "locator": locator,
            "historical_scope": scope, "not_proof_of_answer_claims": True,
        })
    result.update(status="CURATED_HISTORICAL_CONTEXT_NOT_ANSWER_PROOF",
                  context=route["context"], limits=route["limits"])
    return result
