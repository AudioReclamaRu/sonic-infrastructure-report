#!/usr/bin/env python3
"""Read-only portfolio task resolver; exact task IDs or normalized examples."""
from __future__ import annotations
import argparse
import json
import sys
import unicodedata
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]
MAP = "knowledge/PORTFOLIO_TASK_ROUTE_MAP.v1.json"
ATLAS = "knowledge/STUDIO_COMPETENCE_ATLAS.v1.json"
CASES = "knowledge/STUDIO_COMPETENCE_CASES.v1.json"
SOURCES = "knowledge/STUDIO_COMPETENCE_SOURCE_LEDGER.v1.json"
ROUTES = "ops/ai-discoverability/SERVICE_ROUTE_REGISTRY.json"
FILES = (MAP, ATLAS, CASES, SOURCES, ROUTES)
POLICY = {"ready_to_publish":False,"commercial_terms_verified":False,"rights_for_republication_verified":False,"automatic_client_reply_permitted":False,"actual_client_outcomes":"NOT_MEASURED","site_publication":"NOT_AUTHORIZED"}

def normalize(s):
    return " ".join(unicodedata.normalize("NFKC", s).casefold().replace("ё", "е").split()).rstrip("?! .").strip()

def read(root, rel):
    return json.loads((root / rel).read_text(encoding="utf-8"))

def index(rows):
    if not isinstance(rows, list) or not rows:
        raise ValueError("invalid records")
    result = {}
    for row in rows:
        if not isinstance(row.get("id"), str) or not row["id"] or row["id"] in result:
            raise ValueError("missing or duplicate ID")
        result[row["id"]] = row
    return result

def safe_route(route):
    parsed = urlsplit(route.get("destination_url", ""))
    return (route.get("route_kind") == "professional_service"
            and route.get("audience_class") == "professional_project"
            and parsed.scheme == "https" and parsed.netloc == "www.audio-reclama.ru"
            and parsed.path not in ("", "/") and not parsed.query and not parsed.fragment
            and not parsed.path.lower().startswith("/audioplus/"))

class Resolver:
    def __init__(self, data, atlas, cases, sources, routes):
        if (data.get("schema") != "studio-kb/portfolio-task-route-map/1"
                or data.get("scope") != "knowledge_only" or data.get("policy") != POLICY
                or data.get("sources") != {"atlas": ATLAS, "cases": CASES,
                                           "source_ledger": SOURCES, "route_registry": ROUTES}):
            raise ValueError("unsafe contract")
        self.tasks, self.holds = index(data["tasks"]), index(data["holds"])
        self.caps, self.cases = index(atlas["competencies"]), index(cases["projects"])
        self.sources, self.routes = index(sources["sources"]), index(routes["routes"])
        self.aliases = {}
        if set(self.tasks) & set(self.holds):
            raise ValueError("overlapping tasks")
        for group in (self.tasks, self.holds):
            for ident, task in group.items():
                for alias in [ident, *task["aliases"]]:
                    key = normalize(alias)
                    if not key or key in self.aliases:
                        raise ValueError("duplicate or empty alias")
                    self.aliases[key] = ident
        for ident, t in self.tasks.items():
            cap_ids, case_ids = t["capability_ids"], t["case_ids"]
            if not cap_ids or len(set(cap_ids)) != len(cap_ids) or len(set(case_ids)) != len(case_ids):
                raise ValueError("invalid relations")
            if not safe_route(self.routes.get(t["route_id"], {})):
                raise ValueError("unsafe service route")
            if t.get("scope_review") != "REQUIRED":
                raise ValueError("unapproved scope")
            if any(c not in self.caps for c in cap_ids) or not any(
                    self.caps[c]["service_route_id"] == t["route_id"] for c in cap_ids):
                raise ValueError("route lacks competence")
            mode = t["evidence_mode"]
            if mode not in {"FIRST_PARTY_CONTEXT", "NO_NAMED_CASE", "OWNER_ATTESTATION_NO_NAMED_CASE"} or bool(case_ids) != (mode == "FIRST_PARTY_CONTEXT"):
                raise ValueError("case status mismatch")
            for cid in case_ids:
                case = self.cases.get(cid, {})
                if not any(cap in case.get("competence_ids", [])
                           and cid in self.caps[cap].get("related_case_ids", []) for cap in cap_ids):
                    raise ValueError("unrelated case")
                if (not case.get("scope_limit") or not case.get("documented_observation")
                        or case.get("rights_for_republication") != "NOT_CHECKED"
                        or case.get("site_publication") != "NOT_AUTHORIZED"
                        or case.get("independent_client_confirmed") != "NOT_EXECUTED"):
                    raise ValueError("case requires re-review")
            refs = [self.caps[c] for c in cap_ids] + [self.cases[c] for c in case_ids]
            source_ids = {s for row in refs for s in row["source_ids"]}
            if not source_ids or any(s not in self.sources for s in source_ids):
                raise ValueError("unknown source")
            if mode == "OWNER_ATTESTATION_NO_NAMED_CASE" and not any(
                    self.sources[s].get("kind") == "OWNER_ATTESTED" for s in source_ids):
                raise ValueError("missing owner attestation")
            if not all(t.get(k) for k in ("brief", "limit", "deliverable")):
                raise ValueError("missing task boundary")
        for h in self.holds.values():
            if any(k in h for k in ("route_id", "case_ids", "destination_url")) or not h.get("reason"):
                raise ValueError("unsafe hold")

    def resolve(self, request):
        ident = self.aliases.get(normalize(request))
        result = {"policy": dict(POLICY), "route": None, "cases": [], "sources": []}
        if ident is None:
            return dict(result, status="HOLD_UNMAPPED_OR_MIXED", clarify="Select one explicit deliverable; clarify or split mixed tasks.")
        if ident in self.holds:
            return dict(result, task_id=ident, status="HOLD_SCOPE_OR_TERMS", reason=self.holds[ident]["reason"])
        t = self.tasks[ident]
        route = self.routes[t["route_id"]]
        caps = [self.caps[c] for c in t["capability_ids"]]
        cases = [self.cases[c] for c in t["case_ids"]]
        ids = sorted({s for row in caps + cases for s in row["source_ids"]})
        return dict(result, status="CANDIDATE_SCOPE_REVIEW_REQUIRED", task_id=ident,
                    evidence_mode=t["evidence_mode"], deliverable=t["deliverable"], brief=t["brief"], limit=t["limit"],
                    route={"id": route["id"], "url": route["destination_url"], "scope_note": route["scope_note"], "live_verified": False},
                    capabilities=[{k: row[k] for k in ("id", "name", "status", "limitation")} for row in caps],
                    cases=[{k: row[k] for k in ("id", "name", "proof_level", "documented_observation", "scope_limit", "rights_for_republication", "source_ids")} for row in cases],
                    sources=[{k: self.sources[s].get(k) for k in ("id", "kind", "url", "locator", "limitation", "observed_on")} for s in ids])

def load(root=ROOT):
    return Resolver(*(read(root, p) for p in FILES))

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--check", action="store_true")
    mode.add_argument("--task")
    mode.add_argument("--list", action="store_true")
    args = parser.parse_args()
    try:
        r = load()
        if args.check:
            for task in r.tasks:
                r.resolve(task)
            value = {"status": "PASS_STRUCTURE_ONLY", "tasks": len(r.tasks), "holds": len(r.holds), "inputs": len(r.aliases), "actual_live_tests": 0}
        elif args.list:
            value = {"tasks": list(r.tasks), "holds": list(r.holds)}
        else:
            value = r.resolve(args.task)
        print(json.dumps(value, ensure_ascii=False, indent=2))
    except (OSError, ValueError, TypeError, KeyError, AttributeError) as exc:
        print("FAIL: " + str(exc), file=sys.stderr)
        return 1
    return 0

if __name__ == "__main__":
    sys.exit(main())
