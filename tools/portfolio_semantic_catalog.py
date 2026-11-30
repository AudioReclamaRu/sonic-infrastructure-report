#!/usr/bin/env python3
"""Read-only semantic evidence catalog; checks structure, not live media or cases."""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CATALOG = "knowledge/STUDIO_PORTFOLIO_SEMANTIC_CATALOG.v1.json"
INVENTORY = "knowledge/STUDIO_PORTFOLIO_SOURCE_INVENTORY.v1.json"
ATLAS = "knowledge/STUDIO_COMPETENCE_ATLAS.v1.json"
CASES = "knowledge/STUDIO_COMPETENCE_CASES.v1.json"
TRANSLATION = "knowledge/TRANSLATION_LOCALIZATION_CASE_ATLAS.v2.json"
TASKS = "knowledge/PORTFOLIO_TASK_ROUTE_MAP.v1.json"
ROUTES = "ops/ai-discoverability/SERVICE_ROUTE_REGISTRY.json"
FILES = (CATALOG, INVENTORY, ATLAS, CASES, TRANSLATION, TASKS, ROUTES)
POLICY = {
    "ready_to_publish": False, "canonical_case_registry_changed": False,
    "rights_verified": False, "live_verified": False, "client_confirmed": False,
    "commercial_terms_verified": False, "site_publication": "NOT_AUTHORIZED",
    "release": "HOLD",
}
BLOCKED_TOPICS = {"audio_plus_sample", "unidentified_video", "example_series"}
CASE_RELATION = "LABEL_OR_CONTEXT_MATCH_NOT_MEDIA_IDENTITY_OR_NEW_ORDER"
TOPIC_RELATION = "TOPICAL_CONTEXT_NOT_CASE_PROOF"

def read(root, rel):
    return json.loads((root / rel).read_text(encoding="utf-8"))

def blob_id(path):
    raw = path.read_bytes()
    return hashlib.sha1(("blob %d\0" % len(raw)).encode("ascii") + raw).hexdigest()

def index(rows, field="id"):
    result = {}
    if not isinstance(rows, list) or not rows:
        raise ValueError("empty or invalid collection")
    for row in rows:
        ident = row.get(field)
        if not isinstance(ident, str) or not ident or ident in result:
            raise ValueError("missing or duplicate identifier: " + field)
        result[ident] = row
    return result

def unique_list(items):
    return (isinstance(items, list) and all(isinstance(x, str) for x in items)
            and len(items) == len(set(items)))

class Catalog:
    def __init__(self, data, inventory, atlas, cases, translation, task_map, registry):
        if (data.get("schema") != "studio-kb/portfolio-semantic-catalog/1"
                or data.get("scope") != "knowledge_only"
                or data.get("brand") != "Аудио-Реклама•ru"
                or data.get("status") != "SOURCE_BOUNDED_DESCRIPTIONS_NOT_NEW_CASES"
                or data.get("policy") != POLICY
                or data.get("source", {}).get("inventory") != INVENTORY
                or data["source"].get("revision") != inventory["source"]["revision"]
                or data["source"].get("gitlab_project_id") != inventory["source"]["gitlab_project_id"]
                or data.get("references") != {"atlas": ATLAS, "cases": CASES,
                                              "translation_cases": TRANSLATION,
                                              "tasks": TASKS, "service_routes": ROUTES}):
            raise ValueError("unsafe catalog contract")
        self.data = data
        self.topics = index(data["topics"])
        self.objects = index(data["objects"])
        self.series = index(data["series"])
        occurrences = index(inventory["media_rows"])
        templates = index(inventory["templates"], "template")
        caps = index(atlas["competencies"])
        cases = index(cases["projects"])
        translation = index(translation["entries"])
        self.tasks = index(task_map["tasks"])
        self.holds = index(task_map["holds"])
        routes = index(registry["routes"])
        for t in self.topics.values():
            if (t.get("relation_kind") != TOPIC_RELATION
                    or not unique_list(t.get("competence_ids"))
                    or not unique_list(t.get("task_ids"))
                    or not all(k in caps for k in t["competence_ids"])
                    or not all(k in self.tasks for k in t["task_ids"])
                    or not all(t.get(k) for k in ("title", "buyer_context", "limit"))):
                raise ValueError("invalid topic references")
            if t["id"] in BLOCKED_TOPICS and t["task_ids"]:
                raise ValueError("blocked topic promoted")
        used, keys, actual_groups = [], set(), defaultdict(list)
        counts = Counter()
        for o in self.objects.values():
            t = self.topics.get(o.get("topic_id"))
            ids = o.get("occurrence_ids")
            if (not t or not unique_list(ids) or not ids
                    or any(i not in occurrences for i in ids)
                    or o["id"] != "MEDIA-" + ids[0]):
                raise ValueError("invalid object occurrence IDs")
            ref = o.get("reference_key")
            rs = [occurrences[i] for i in ids]
            if not isinstance(ref, str) or ref in keys or any(x["reference_key"] != ref for x in rs):
                raise ValueError("reference key mismatch")
            keys.add(ref)
            used.extend(ids)
            if set(o.get("source_route_ids", [])) != {x["route_id"] for x in rs}:
                raise ValueError("source routes changed")
            if any(o.get(k) is not False for k in ("media_verified", "rights_verified", "client_confirmed", "ready_to_publish")):
                raise ValueError("unsafe object promotion")
            if (o.get("case_link_semantics") != CASE_RELATION
                    or not unique_list(o.get("case_context_ids"))
                    or not unique_list(o.get("translation_context_ids"))
                    or not unique_list(o.get("review_flags"))
                    or not isinstance(o.get("review_notes"), list)
                    or not all(o.get(k) for k in ("group_label", "source_label", "description", "label_evidence"))):
                raise ValueError("invalid object evidence boundary")
            for c in o["case_context_ids"]:
                if c not in cases or not set(cases[c]["competence_ids"]) & set(t["competence_ids"]):
                    raise ValueError("unrelated canonical case")
            for c in o["translation_context_ids"]:
                if c not in translation or not set(translation[c]["related_cap_ids"]) & set(t["competence_ids"]):
                    raise ValueError("unrelated translation case")
            route = o.get("professional_context_route_id")
            allowed = set(o["source_route_ids"]) | {self.tasks[i]["route_id"] for i in t["task_ids"]}
            if route is not None and (route not in allowed or route not in routes
                    or routes[route].get("route_kind") != "professional_service"):
                raise ValueError("unsupported professional context")
            if t["id"] in BLOCKED_TOPICS and (route is not None or o["case_context_ids"] or o["translation_context_ids"]):
                raise ValueError("blocked object promoted")
            if any("/mp3/audioplus/" in x["media_ref"].lower() for x in rs):
                if t["id"] != "audio_plus_sample":
                    raise ValueError("product sample attributed to studio")
            if t["id"] == "language_demo" and (o["case_context_ids"] or o["translation_context_ids"]
                    or o.get("label_evidence") != "EXACT_PLAYER_ATTRIBUTE" or not o.get("declared_language")):
                raise ValueError("language sample promoted")
            if o.get("label_evidence") == "UNRESOLVED" and t["id"] != "unidentified_video":
                raise ValueError("unresolved object routed")
            metadata = o.get("metadata_evidence")
            if metadata is not None:
                tpl = templates.get(metadata.get("template"))
                if (not tpl or metadata["template"] not in {x["template"] for x in rs}
                        or not isinstance(metadata.get("lines"), list) or not metadata["lines"]
                        or any(type(n) is not int or not 1 <= n <= tpl["lines"] for n in metadata["lines"])):
                    raise ValueError("invalid metadata locator")
            duration = o.get("declared_duration_attribute")
            if duration is not None and (type(duration) is not int or duration <= 0 or not metadata
                    or metadata["status"] != "EXACT_PLAYER_ATTRIBUTES_NOT_AUDIO_MEASUREMENT"):
                raise ValueError("unproven duration attribute")
            if o.get("sector") is not None and not any(x["source_context"] == "RADIO_PORTFOLIO_CARD" for x in rs):
                raise ValueError("sector without portfolio filter")
            actual_groups[o["group_label"]].append(o["id"])
            counts[t["id"]] += 1
        if Counter(used) != Counter({i: 1 for i in occurrences}) or len(keys) != inventory["totals"]["distinct_literal_reference_keys"]:
            raise ValueError("incomplete or duplicated occurrence coverage")
        if set(counts) != set(self.topics):
            raise ValueError("empty topic")
        expected_groups = {k: v for k, v in actual_groups.items() if len(v) > 1}
        recorded_groups = {}
        for g in self.series.values():
            if (g["label"] in recorded_groups or not unique_list(g.get("member_ids"))
                    or g["object_count"] != len(g["member_ids"])
                    or g["relationship"] != "SHARED_SOURCE_LABEL_NOT_ONE_VERIFIED_CONTRACT"):
                raise ValueError("unsafe series grouping")
            recorded_groups[g["label"]] = g["member_ids"]
        if recorded_groups != expected_groups:
            raise ValueError("series membership drift")
        totals = {
            "source_occurrences": len(used), "semantic_objects": len(self.objects),
            "topic_count": len(counts),
            "source_labels_or_context": sum(o["label_evidence"] != "UNRESOLVED" for o in self.objects.values()),
            "unresolved_identity": counts["unidentified_video"],
            "separate_product_objects": counts["audio_plus_sample"],
            "explicit_language_labels": sum(o["declared_language"] is not None for o in self.objects.values()),
            "language_player_attributes": counts["language_demo"],
            "declared_duration_attributes": sum(o["declared_duration_attribute"] is not None for o in self.objects.values()),
            "sector_labeled_objects": sum(o["sector"] is not None for o in self.objects.values()),
            "case_context_objects": sum(bool(o["case_context_ids"]) for o in self.objects.values()),
            "distinct_case_context_ids": len({c for o in self.objects.values() for c in o["case_context_ids"]}),
            "flagged_objects": sum(bool(o["review_flags"]) for o in self.objects.values()),
            "series_groups": len(self.series),
            "series_member_objects": sum(len(g["member_ids"]) for g in self.series.values()),
            "actual_playback_tests": 0, "independent_client_confirmations": 0,
        }
        if data.get("totals") != totals:
            raise ValueError("catalog aggregate drift")

    def packet(self, objects):
        return {
            "status": "SOURCE_CONTEXT_ONLY",
            "policy": dict(POLICY),
            "source_revision": self.data["source"]["revision"],
            "objects": [dict(o, topic=self.topics[o["topic_id"]]) for o in objects],
        }

    def select_task(self, ident):
        if ident not in self.tasks:
            return dict(self.packet([]), status="HOLD_UNKNOWN_OR_STOP_TASK")
        selected = [o for o in self.objects.values()
                    if ident in self.topics[o["topic_id"]]["task_ids"]
                    and o["topic_id"] not in BLOCKED_TOPICS
                    and o["professional_context_route_id"] == self.tasks[ident]["route_id"]]
        return dict(self.packet(selected), task_id=ident,
                    status="SOURCE_CONTEXT_ONLY" if selected else "HOLD_NO_SCOPED_MEDIA")

    def select_topic(self, ident):
        if ident not in self.topics:
            return dict(self.packet([]), status="HOLD_UNKNOWN_TOPIC")
        return dict(self.packet([o for o in self.objects.values() if o["topic_id"] == ident]),
                    topic_id=ident, research_only=True)

    def select_object(self, ident):
        if ident not in self.objects:
            return dict(self.packet([]), status="HOLD_UNKNOWN_OBJECT")
        return dict(self.packet([self.objects[ident]]), research_only=True)

def load(root=ROOT):
    data = [read(root, p) for p in FILES]
    if data[0]["source"].get("inventory_blob") != blob_id(root / INVENTORY):
        raise ValueError("source inventory blob changed")
    return Catalog(*data)

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--check", action="store_true")
    mode.add_argument("--task")
    mode.add_argument("--topic")
    mode.add_argument("--object")
    args = parser.parse_args()
    try:
        c = load()
        if args.check:
            value = {"status": "PASS_STRUCTURE_ONLY", "totals": c.data["totals"], "release": "HOLD"}
        elif args.task is not None:
            value = c.select_task(args.task)
        elif args.topic is not None:
            value = c.select_topic(args.topic)
        else:
            value = c.select_object(args.object)
        print(json.dumps(value, ensure_ascii=False, indent=2))
    except (OSError, ValueError, TypeError, KeyError, AttributeError) as exc:
        print("FAIL: " + str(exc), file=sys.stderr)
        return 1
    return 0

if __name__ == "__main__":
    sys.exit(main())
