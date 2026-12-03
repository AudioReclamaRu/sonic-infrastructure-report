#!/usr/bin/env python3
"""Read-only curated sector and deliverable evidence bridge. No live or sales decisions."""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

if __package__:
    from .portfolio_semantic_catalog import load as load_catalog
else:
    from portfolio_semantic_catalog import load as load_catalog

ROOT = Path(__file__).resolve().parents[1]
BRIDGE = "research/industry-authority/data/sector_deliverable_evidence_bridge.v1.json"
REFS = {
    "catalog": "knowledge/STUDIO_PORTFOLIO_SEMANTIC_CATALOG.v1.json",
    "atlas": "knowledge/STUDIO_COMPETENCE_ATLAS.v1.json",
    "cases": "knowledge/STUDIO_COMPETENCE_CASES.v1.json",
    "case_sources": "knowledge/STUDIO_COMPETENCE_SOURCE_LEDGER.v1.json",
    "client_letters": "knowledge/STUDIO_CLIENT_LETTER_EVIDENCE.v1.json",
    "questions": "knowledge/AGENT_136_QUESTION_ANSWER_ROUTER.v1.json",
    "tasks": "knowledge/PORTFOLIO_TASK_ROUTE_MAP.v1.json",
    "routes": "ops/ai-discoverability/SERVICE_ROUTE_REGISTRY.json",
    "authority_dedup": "research/industry-authority/data/authority_topic_dedup.v1.json",
    "historical_sector_atlas": "research/industry-authority/AUTH-001_INDUSTRY_EVIDENCE_ATLAS.md"
}
POLICY = {
    "ready_to_publish": False, "canonical_case_registry_changed": False,
    "rights_verified": False, "live_verified": False,
    "commercial_terms_verified": False, "market_demand_measured": False,
    "automatic_client_reply_permitted": False, "site_publication": "NOT_AUTHORIZED",
    "release": "HOLD",
}
SECTOR_FILTERS = {
    "finance": {"Финансы"}, "fmcg": {"FMCG"}, "realty": {"Realty"},
    "retail": {"Retail", "Mall"}, "horeca": {"HoReCa"},
    "pharma": {"Фарма"}, "industry": {"Industry"},
}
NO_ORDER = {"airport", "rail", "streaming", "smb_product"}
# A general brief is not a dedicated service checkout or proof of installation.
BRIEF_INTAKE_TASKS = {"airport_announcements": "airport_announcements",
                      "rail_messages": "rail_announcements"}

def read(root, rel):
    return json.loads((root / rel).read_text(encoding="utf-8"))

def index(rows, field="id"):
    if not isinstance(rows, list) or not rows:
        raise ValueError("empty record list")
    result = {}
    for row in rows:
        key = row.get(field)
        if not isinstance(key, str) or not key or key in result:
            raise ValueError("duplicate or missing ID: " + field)
        result[key] = row
    return result

def refs_valid(ids, mapping):
    return (isinstance(ids, list) and all(isinstance(x, str) and x in mapping for x in ids)
            and len(set(ids)) == len(ids))

# Case citation candidates come from the retained public source ledger only.
# Do not derive URLs from private templates, media filenames or a case name.
PUBLIC_CASE_URL = re.compile(
    r"https://www\.audio-reclama\.ru(?:/(?:project|audio)/[a-z0-9-]+\.html|/perevodchiki/)?\Z"
)
CASE_FIELDS = ("id", "name", "documented_observation", "scope_limit", "proof_level",
               "source_ids", "rights_for_republication")


def case_citation_context(case, sources, letters):
    if (not case.get("scope_limit")
            or case.get("independent_client_confirmed") != "NOT_EXECUTED"
            or case.get("claims_current_relationship") is not False
            or case.get("rights_for_republication") != "NOT_CHECKED"
            or case.get("site_publication") != "NOT_AUTHORIZED"):
        raise ValueError("case citation scope drift")
    ids = case.get("source_ids")
    if not ids or not refs_valid(ids, sources):
        raise ValueError("missing case citation source")
    public = []
    for sid in ids:
        s = sources[sid]
        if (not PUBLIC_CASE_URL.fullmatch(s.get("url") or "")
                or s.get("observation") != "SNAPSHOT"
                or not (s.get("kind") in ("SITE_HOME", "PROJECTS_MAIN_NAV") or
                        (s.get("kind") or "").startswith(("PROJECT_", "SERVICE_")))
                or not all(isinstance(s.get(k), str) and s[k].strip()
                           for k in ("locator", "limitation", "observed_on"))):
            raise ValueError("unsafe case citation source")
        public.append({**{k: s[k] for k in
                          ("id", "kind", "url", "locator", "limitation", "observed_on", "observation")},
                       "origin": "FIRST_PARTY_STUDIO_SNAPSHOT",
                       "live_verified": False, "independent_outcome_proof": False})
    testimony = []
    for letter in letters.values():
        if case["id"] not in letter["case_context_ids"]:
            continue
        src = letter["source"]
        testimony.append({
            "id": letter["id"], "issuer": letter["issuer"],
            "document_date": letter["document_date"], "claim": letter["claim"],
            "limits": letter["limits"], "provenance": letter["provenance"],
            "issuer_authentication": letter["issuer_authentication"],
            "public_page": src["public_page"], "public_image": src["public_image"],
            "scan_sha256": src["content_sha256"],
            "public_image_live_bytes": letter["public_image_live_bytes"],
            "quantitative_outcome_verified": False, "contract_acceptance_verified": False,
            "current_relationship": "NOT_ESTABLISHED",
            "redistribution_rights": letter["redistribution_rights"],
            "publication_allowed": False,
        })
    return {**{k: case[k] for k in CASE_FIELDS},
            "citation_sources": public, "client_attributed_testimony": testimony,
            "citation_scope": "HISTORICAL_CONTEXT_NOT_INDEPENDENT_ANSWER_PROOF",
            "current_contract_verified": False, "publication_allowed": False}


def validate_client_letters(doc):
    records = index(doc["records"])
    if (doc.get("schema") != "studio-kb/client-origin-letter-evidence/1"
            or doc.get("brand") != "Аудио-Реклама•ru"
            or set(records) != {f"LETTER-{n:03}" for n in range(1, 6)}):
        raise ValueError("client letter identity drift")
    for ident, letter in records.items():
        expected = ["CASE-004"] if ident == "LETTER-001" else []
        if (letter.get("case_context_ids") != expected
                or letter.get("provenance") != "CLIENT_ORGANIZATION_ATTRIBUTED_DOCUMENT_ON_STUDIO_HOST"
                or letter.get("read_status") != "VISUALLY_READ_FROM_PINNED_REPOSITORY_SCAN"
                or letter.get("issuer_authentication") != "NOT_INDEPENDENTLY_AUTHENTICATED"
                or letter.get("public_image_live_bytes") != "NOT_RETRIEVED_DIRECTLY"
                or letter.get("quantitative_outcome_verified") is not False
                or letter.get("contract_acceptance_verified") is not False
                or letter.get("current_relationship") != "NOT_ESTABLISHED"
                or letter.get("redistribution_rights") != "NOT_REVALIDATED"
                or letter.get("publication") != "REPOSITORY_EVIDENCE_ONLY"
                or not all(letter.get(k) for k in ("issuer", "claim", "limits"))):
            raise ValueError("client letter scope drift")
        if expected:
            src = letter["source"]
            if (letter["document_date"] != "2020-01-24"
                    or src.get("public_page") != "https://www.audio-reclama.ru/feedbacks.html"
                    or src.get("public_image") != "https://www.audio-reclama.ru/themes/classic/img/recommendation/vnukovo-500.jpg"
                    or src.get("content_sha256") != "91943ca91d611499045fe5651f34151760f5668acd1ebacf572fda1574640f54"):
                raise ValueError("linked client letter locator drift")
    return records


class Bridge:
    def __init__(self, data, catalog, atlas, cases, questions, tasks, routes, auth,
                 case_sources, client_letters, historic):
        if (data.get("schema") != "studio-kb/sector-deliverable-evidence-bridge/1"
                or data.get("scope") != "knowledge_only"
                or data.get("brand") != "Аудио-Реклама•ru"
                or data.get("status") != "CURATED_SECTOR_CONTEXT_NOT_LIVE_OR_AUTOMATIC_SALES"
                or data.get("policy") != POLICY or data.get("reference_paths") != REFS
                or data.get("source_revision") != catalog.data["source"]["revision"]):
            raise ValueError("unsafe bridge contract")
        self.data, self.catalog = data, catalog
        self.sectors = index(data["sectors"])
        self.lanes = index(data["lanes"])
        self.caps = index(atlas["competencies"])
        self.cases = index(cases["projects"])
        self.questions = index(questions["routes"], "query_id")
        self.tasks = index(tasks["tasks"])
        self.routes = index(routes["routes"])
        self.auth = index(auth["items"])
        if (case_sources.get("schema") != "studio/competence-source-ledger/1"
                or case_sources.get("brand") != "Аудио-Реклама•ru"):
            raise ValueError("case source ledger identity drift")
        sources = index(case_sources["sources"])
        letters = validate_client_letters(client_letters)
        old = {}
        for line in historic.splitlines():
            if line.startswith("| ") and len(line) > 5 and line[2:4].isdigit() and line[4:6] == " |":
                cols = [c.strip() for c in line.split("|")]
                old[cols[1]] = (cols[2], cols[5])
        if (len(old) != 18 or len(self.sectors) != 18
                or len({s["atlas_id"] for s in self.sectors.values()}) != len(old)
                or any(old.get(s["atlas_id"]) != (s["title"], s["historical_level"])
                       for s in self.sectors.values())):
            raise ValueError("historical sector atlas drift")
        for a in self.lanes.values():
            sector = a.get("sector_id")
            if sector not in self.sectors or a.get("status") != "REVIEW_DRAFT_NOT_DEPLOYED":
                raise ValueError("unknown sector or promoted lane")
            if any(a.get(k) is not False for k in ("current_terms_verified", "live_verified", "ready_to_publish")):
                raise ValueError("lane promoted without review")
            if (a.get("claim_scope") != "CONTEXT_NOT_PROOF_OF_ALL_OPERATIONS"
                    or not all(a.get(k) for k in ("title", "brief", "acceptance", "limit"))):
                raise ValueError("missing lane evidence boundary")
            for key, mapping in (("capability_ids", self.caps), ("case_ids", self.cases),
                                 ("object_ids", catalog.objects), ("query_ids", self.questions),
                                 ("authority_topic_ids", self.auth)):
                if not refs_valid(a.get(key), mapping):
                    raise ValueError("invalid lane references: " + a["id"] + " " + key)
            capset = set(a["capability_ids"])
            if any(not capset.intersection(self.cases[c]["competence_ids"]) for c in a["case_ids"]):
                raise ValueError("unrelated case")
            rid = a.get("route_id")
            if rid is not None:
                route = self.routes.get(rid, {})
                if (sector in NO_ORDER or route.get("route_kind") != "professional_service"
                        or route.get("audience_class") != "professional_project"
                        or not any(self.caps[c]["service_route_id"] == rid for c in capset)):
                    raise ValueError("unsafe professional route")
            tid = a.get("task_id")
            if tid is not None and (tid not in self.tasks or self.tasks[tid]["route_id"] != rid):
                raise ValueError("task route mismatch")
            brief_task = a.get("brief_intake_task_id")
            if brief_task != BRIEF_INTAKE_TASKS.get(a["id"]):
                raise ValueError("brief intake link drift")
            if brief_task is not None:
                task = self.tasks.get(brief_task, {})
                intake = self.routes.get(task.get("route_id"), {})
                if (rid is not None or tid is not None
                        or sector not in {"airport", "rail"}
                        or task.get("route_id") != "general_voice_order_intake"
                        or intake.get("route_kind") != "general_intake"
                        or intake.get("audience_class") != "general_intake"
                        or intake.get("destination_url") != "https://www.audio-reclama.ru/online-zakaz.html"
                        or task.get("case_ids") != a["case_ids"]
                        or not capset.issubset(task.get("capability_ids", []))):
                    raise ValueError("unsafe brief intake")
            proof = a.get("case_reference_route_id")
            if proof is not None and (rid is not None or sector != "airport"
                    or self.routes.get(proof, {}).get("route_kind") != "case_reference"):
                raise ValueError("unsafe proof route")
            for ident in a["object_ids"]:
                obj = catalog.objects[ident]
                if sector == "smb_product":
                    if obj["topic_id"] != "audio_plus_sample" or rid is not None:
                        raise ValueError("product boundary")
                elif (obj["topic_id"] in {"audio_plus_sample", "unidentified_video", "example_series"}
                      or not capset.intersection(catalog.topics[obj["topic_id"]]["competence_ids"])):
                    raise ValueError("unrelated object")
                if obj["sector"] is not None and obj["sector"] not in SECTOR_FILTERS.get(sector, set()):
                    raise ValueError("literal sector mismatch")
            expected_auth = [t["id"] for t in self.auth.values()
                             if set(t["linked_query_ids"]).intersection(a["query_ids"])]
            if a["authority_topic_ids"] != expected_auth:
                raise ValueError("authority reuse drift")
            expected_evidence = ("SEPARATE_PRODUCT_HOLD" if sector == "smb_product" else
                                 "FIRST_PARTY_CASE_CONTEXT" if a["case_ids"] else
                                 "SOURCE_PORTFOLIO_CONTEXT" if a["object_ids"] else "METHOD_OR_SERVICE_ONLY")
            expected_route = ("CANDIDATE_SCOPE_REVIEW_REQUIRED" if rid else
                              "PROOF_REFERENCE_ONLY_NO_ORDER_ROUTE" if proof else
                              "HOLD_NO_SCOPED_ORDER_ROUTE")
            if a.get("evidence_class") != expected_evidence or a.get("route_status") != expected_route:
                raise ValueError("lane status drift")
            if sector == "smb_product" and (a["case_ids"] or a["query_ids"] or a["capability_ids"] or tid or proof):
                raise ValueError("product scope drift")
        if {a["sector_id"] for a in self.lanes.values()} != set(self.sectors):
            raise ValueError("missing sector coverage")
        lanes = list(self.lanes.values())
        used = {i for a in lanes for i in a["object_ids"]}
        literal = {o["id"] for o in catalog.objects.values() if o["sector"] is not None}
        unassigned = {o["id"]: o["sector"] for o in data["unassigned_literal_sector_objects"]}
        if (len(unassigned) != len(data["unassigned_literal_sector_objects"])
                or unassigned != {i: catalog.objects[i]["sector"] for i in literal - used}
                or not all(s in {"Service", "Другое"} for s in unassigned.values())):
            raise ValueError("literal sector coverage drift")
        totals = {
            "sectors": len(self.sectors), "lanes": len(lanes),
            "professional_candidates": sum(a["route_id"] is not None for a in lanes),
            "case_context_lanes": sum(a["evidence_class"] == "FIRST_PARTY_CASE_CONTEXT" for a in lanes),
            "source_context_lanes": sum(a["evidence_class"] == "SOURCE_PORTFOLIO_CONTEXT" for a in lanes),
            "method_only_lanes": sum(a["evidence_class"] == "METHOD_OR_SERVICE_ONLY" for a in lanes),
            "product_hold_lanes": sum(a["evidence_class"] == "SEPARATE_PRODUCT_HOLD" for a in lanes),
            "distinct_object_ids": len(used), "distinct_case_ids": len({i for a in lanes for i in a["case_ids"]}),
            "distinct_cq_ids": len({i for a in lanes for i in a["query_ids"]}),
            "distinct_authority_ids": len({i for a in lanes for i in a["authority_topic_ids"]}),
            "assigned_sector_filter_objects": len(literal & used), "sector_filter_objects": len(literal),
        }
        if data.get("totals") != totals:
            raise ValueError("bridge totals drift")
        # Validate all reachable case citations even if the caller selects only one lane.
        case_ids = sorted({i for a in lanes for i in a["case_ids"]})
        self.case_citations = {i: case_citation_context(self.cases[i], sources, letters)
                               for i in case_ids}
        all_sources = [s for c in self.case_citations.values() for s in c["citation_sources"]]
        self.citation_coverage = {
            "case_ids": len(self.case_citations),
            "source_records": len({s["id"] for s in all_sources}),
            "distinct_public_urls": len({s["url"] for s in all_sources}),
            "case_source_links": len(all_sources),
            "case_context_lanes": sum(bool(a["case_ids"]) for a in lanes),
            "case_linked_client_letters": sum(len(c["client_attributed_testimony"])
                                               for c in self.case_citations.values()),
        }

    def sector(self, ident):
        out = {"policy": dict(POLICY), "route": None, "lanes": []}
        if ident not in self.sectors:
            return dict(out, status="HOLD_UNKNOWN_SECTOR")
        return dict(out, status="CHOOSE_EXPLICIT_DELIVERABLE", sector=self.sectors[ident],
                    lanes=[{k: a[k] for k in ("id", "title", "route_status", "evidence_class")}
                           for a in self.lanes.values() if a["sector_id"] == ident])

    def lane(self, ident):
        out = {"policy": dict(POLICY), "route": None, "proof_reference": None, "brief_intake": None, "objects": [], "cases": []}
        a = self.lanes.get(ident)
        if a is None:
            return dict(out, status="HOLD_UNKNOWN_DELIVERABLE")
        rid, proof = a["route_id"], a["case_reference_route_id"]
        brief_task = a.get("brief_intake_task_id")
        brief = None
        if brief_task is not None:
            task = self.tasks[brief_task]
            route = self.routes[task["route_id"]]
            brief = {"task_id": brief_task, "id": route["id"],
                     "url": route["destination_url"], "scope_note": route["scope_note"],
                     "status": "GENERAL_BRIEF_SCOPE_REVIEW_REQUIRED",
                     "not_dedicated_checkout": True, "live_verified": False}
        # Never choose a route merely from the industry name or a logo.
        return dict(out, status=a["route_status"], lane=a, brief_intake=brief,
                    route={"id": rid, "url": self.routes[rid]["destination_url"],
                           "scope_note": self.routes[rid]["scope_note"], "live_verified": False}
                    if rid else None,
                    proof_reference={"id": proof, "url": self.routes[proof]["destination_url"],
                                     "not_an_order_route": True} if proof else None,
                    objects=[dict(self.catalog.objects[i],
                                  topic=self.catalog.topics[self.catalog.objects[i]["topic_id"]])
                             for i in a["object_ids"]],
                    cases=[self.case_citations[i] for i in a["case_ids"]],
                    questions=[{k: self.questions[i].get(k) for k in ("query_id", "question", "answer_id")}
                               for i in a["query_ids"]],
                    authority=[{k: self.auth[i][k] for k in ("id", "title", "disposition",
                                "existing_repo_paths", "human_review", "site_publication")}
                               for i in a["authority_topic_ids"]])

def load(root=ROOT):
    data = read(root, BRIDGE)
    catalog = load_catalog(root)
    return Bridge(data, catalog, *(read(root, REFS[k]) for k in
                  ("atlas", "cases", "questions", "tasks", "routes", "authority_dedup",
                   "case_sources", "client_letters")),
                  (root / REFS["historical_sector_atlas"]).read_text(encoding="utf-8"))

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--check", action="store_true")
    mode.add_argument("--sector")
    mode.add_argument("--lane")
    args = parser.parse_args()
    try:
        bridge = load()
        if args.check:
            for ident in bridge.lanes:
                bridge.lane(ident)
            value = {"status": "PASS_STRUCTURE_ONLY", "totals": bridge.data["totals"],
                     "citation_coverage": bridge.citation_coverage, "release": "HOLD"}
        elif args.sector is not None:
            value = bridge.sector(args.sector)
        else:
            value = bridge.lane(args.lane)
        print(json.dumps(value, ensure_ascii=False, indent=2))
    except (OSError, ValueError, TypeError, KeyError, AttributeError) as exc:
        print("FAIL: " + str(exc), file=sys.stderr)
        return 1
    return 0

if __name__ == "__main__":
    sys.exit(main())
