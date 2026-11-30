#!/usr/bin/env python3
"""Read-only portfolio task resolver; exact task IDs or normalized examples."""
from __future__ import annotations
import argparse
import json
import sys
import unicodedata
import re
from collections import Counter, defaultdict
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]
MAP = "knowledge/PORTFOLIO_TASK_ROUTE_MAP.v1.json"
ATLAS = "knowledge/STUDIO_COMPETENCE_ATLAS.v1.json"
CASES = "knowledge/STUDIO_COMPETENCE_CASES.v1.json"
SOURCES = "knowledge/STUDIO_COMPETENCE_SOURCE_LEDGER.v1.json"
ROUTES = "ops/ai-discoverability/SERVICE_ROUTE_REGISTRY.json"
INVENTORY = "knowledge/STUDIO_PORTFOLIO_SOURCE_INVENTORY.v1.json"
FILES = (MAP, ATLAS, CASES, SOURCES, ROUTES, INVENTORY)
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


def validate_inventory(data):
    """Check only the saved source inventory, not media bytes or contracts."""
    policy = {
        "ready_to_publish": False, "canonical_case_registry_changed": False,
        "rights_verified": False, "media_verified": False,
        "commercial_terms_verified": False, "site_publication": "NOT_AUTHORIZED",
        "release": "HOLD",
    }
    source = data.get("source", {})
    if (data.get("schema") != "studio-kb/portfolio-source-inventory/1"
            or data.get("scope") != "knowledge_only"
            or data.get("status") != "PINNED_SOURCE_OBSERVATIONS_NOT_PROJECT_COUNT"
            or data.get("release_policy") != policy
            or source.get("gitlab_project_id") != 29409891
            or not re.fullmatch(r"[a-f0-9]{40}", source.get("revision", ""))):
        raise ValueError("unsafe inventory contract")
    templates = {row["template"]: row for row in data["templates"]}
    if len(templates) != len(data["templates"]) or not templates:
        raise ValueError("duplicate or empty inventory templates")
    rows = index(data["media_rows"])
    keys, kinds, per_template = defaultdict(list), Counter(), defaultdict(Counter)
    for ident, row in rows.items():
        template = templates.get(row.get("template"))
        if (not template or row.get("route_id") != template["route_id"]
                or not isinstance(row.get("line"), int)
                or not 1 <= row["line"] <= template["lines"]
                or row.get("live_verified") is not False
                or row.get("rights_verified") is not False):
            raise ValueError("unsafe source observation")
        kind = row.get("kind")
        ref = row.get("media_ref")
        if not isinstance(ref, str) or not ref:
            raise ValueError("empty media reference")
        if kind == "audio_href":
            if not ref.startswith("/playerOk/") or not ref.lower().endswith(".mp3"):
                raise ValueError("unexpected source audio reference")
            expected = "audio:" + ref
        elif kind == "video_embed":
            expected = "video:" + row.get("provider", "") + ":" + ref
        else:
            raise ValueError("unknown inventory media kind")
        if row.get("reference_key") != expected:
            raise ValueError("source reference identity drift")
        if row.get("source_context") in ("ANTHEM_CARD", "SONG_CARD"):
            if (row["route_id"] != "corporate_song_anthem_production"
                    or kind != "audio_href" or not row.get("label")
                    or not isinstance(row.get("card_line"), int)
                    or not 1 <= row["card_line"] <= row["line"]):
                raise ValueError("invalid named musical card")
        keys[expected].append(ident)
        kinds[kind] += 1
        per_template[row["template"]][kind] += 1
    for path, template in templates.items():
        subset = [row for row in rows.values() if row["template"] == path]
        if (template["audio_anchor_occurrences"] != per_template[path]["audio_href"]
                or template["video_anchor_occurrences"] != per_template[path]["video_embed"]
                or template["unique_reference_keys"] != len({row["reference_key"] for row in subset})):
            raise ValueError("template inventory totals drift")
    duplicates = {key: ids for key, ids in keys.items() if len(ids) > 1}
    recorded = {row["reference_key"]: row["occurrence_ids"] for row in data["duplicate_literal_reference_groups"]}
    if len(recorded) != len(data["duplicate_literal_reference_groups"]) or recorded != duplicates:
        raise ValueError("duplicate reference ledger drift")
    totals = data["totals"]
    checks = {
        "templates": len(templates), "media_anchor_occurrences": len(rows),
        "audio_anchor_occurrences": kinds["audio_href"], "video_anchor_occurrences": kinds["video_embed"],
        "distinct_literal_reference_keys": len(keys), "duplicate_reference_groups": len(duplicates),
        "duplicate_occurrences": len(rows) - len(keys),
        "anthem_cards": sum(row["source_context"] == "ANTHEM_CARD" for row in rows.values()),
        "song_cards": sum(row["source_context"] == "SONG_CARD" for row in rows.values()),
        "labels_unresolved": sum(not row.get("label") for row in rows.values()),
        "independent_client_confirmations": 0, "media_playback_tests": 0,
    }
    if any(totals.get(k) != v for k, v in checks.items()):
        raise ValueError("inventory aggregate drift")
    return rows

class Resolver:
    def __init__(self, data, atlas, cases, sources, routes, inventory):
        if (data.get("schema") != "studio-kb/portfolio-task-route-map/1"
                or data.get("scope") != "knowledge_only" or data.get("policy") != POLICY
                or data.get("sources") != {"atlas": ATLAS, "cases": CASES,
                                           "source_ledger": SOURCES, "route_registry": ROUTES}):
            raise ValueError("unsafe contract")
        self.tasks, self.holds = index(data["tasks"]), index(data["holds"])
        self.caps, self.cases = index(atlas["competencies"]), index(cases["projects"])
        self.sources, self.routes = index(sources["sources"]), index(routes["routes"])
        self.inventory = inventory
        self.observations = validate_inventory(inventory)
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
            if "source_inventory_ref" in t:
                self._source_context(t)

        for h in self.holds.values():
            if any(k in h for k in ("route_id", "case_ids", "destination_url")) or not h.get("reason"):
                raise ValueError("unsafe hold")


    def _source_context(self, task):
        """Explicit source-only selectors; never promote them to case_ids."""
        ref = task.get("source_inventory_ref")
        if ref is None:
            return []
        if (ref.get("path") != INVENTORY
                or ref.get("evidence_scope") != "NAMED_TEMPLATE_CARDS_NOT_CANONICAL_CASES_NOT_LIVE_VERIFIED"
                or ref.get("canonical_case_count") != len(task["case_ids"])
                or task["route_id"] != "corporate_song_anthem_production"
                or ref.get("source_contexts") != ["ANTHEM_CARD", "SONG_CARD"]):
            raise ValueError("unsafe inventory selector")
        selected = [row for row in self.observations.values()
                    if row["route_id"] == task["route_id"]
                    and row["source_context"] in ref["source_contexts"]]
        if not selected or len({row["reference_key"] for row in selected}) != len(selected):
            raise ValueError("missing or duplicate source cards")
        return [dict(
            id=row["id"], label=row["label"], source_context=row["source_context"],
            template=row["template"], line=row["line"], card_line=row["card_line"],
            gitlab_project_id=self.inventory["source"]["gitlab_project_id"],
            source_revision=self.inventory["source"]["revision"],
            ledger=INVENTORY, evidence_status="NAMED_SOURCE_CARD_NOT_CANONICAL_CASE",
            live_verified=False, rights_verified=False, client_confirmed=False,
        ) for row in selected]

    def resolve(self, request):
        ident = self.aliases.get(normalize(request))
        result = {"policy": dict(POLICY), "route": None, "cases": [], "sources": [], "source_observations": []}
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
                    source_observations=self._source_context(t),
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
            value = {"status": "PASS_STRUCTURE_ONLY", "tasks": len(r.tasks), "holds": len(r.holds), "inputs": len(r.aliases), "actual_live_tests": 0, "inventory_observations": len(r.observations), "inventory_reference_keys": len({x["reference_key"] for x in r.observations.values()})}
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
