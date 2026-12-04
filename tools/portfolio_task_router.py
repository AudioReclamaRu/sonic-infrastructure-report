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

ROOT = Path(__file__).resolve().parents[1]
MAP = "knowledge/PORTFOLIO_TASK_ROUTE_MAP.v1.json"
ATLAS = "knowledge/STUDIO_COMPETENCE_ATLAS.v1.json"
CASES = "knowledge/STUDIO_COMPETENCE_CASES.v1.json"
SOURCES = "knowledge/STUDIO_COMPETENCE_SOURCE_LEDGER.v1.json"
ROUTES = "ops/ai-discoverability/SERVICE_ROUTE_REGISTRY.json"
INVENTORY = "knowledge/STUDIO_PORTFOLIO_SOURCE_INVENTORY.v1.json"
LOODLEVILLE = "knowledge/STUDIO_LOODLEVILLE_PRODUCTION_CREDIT.v1.json"
ARCHIVED_PRODUCTION = "knowledge/STUDIO_ARCHIVED_CUSTOM_PRODUCTION.v1.json"
PROFESSIONAL_CREDITS = "research/industry-authority/data/professional_contribution_evidence.v1.json"
DZEN_TRIAGE = "knowledge/DZEN_FULL_ARTICLE_TRIAGE_2026-12-01.v1.json"
TRANSLATION_SCOPE = "knowledge/STUDIO_TRANSLATION_CASE_SCOPE_AND_FORM_GAP.v1.json"
SEARCH_ATTENTION = "research/attention/GSC_ATTENTION_SNAPSHOT_2026-11-30.json"
FILES = (MAP, ATLAS, CASES, SOURCES, ROUTES, INVENTORY, LOODLEVILLE, ARCHIVED_PRODUCTION, PROFESSIONAL_CREDITS,
         DZEN_TRIAGE, TRANSLATION_SCOPE, SEARCH_ATTENTION) + partner_credit.FILES
SEARCH_GROUNDING = "knowledge/STUDIO_SEARCH_TASK_GROUNDING.v1.json"
FILES += (SEARCH_GROUNDING,) + screen.FILES + music.FILES + (structure.LEDGER, spatial.LEDGER, register.LEDGER, temporal.LEDGER) + recurrence.FILES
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

def safe_task_route(task, route):
    # Explicit non-catalogue briefs use the existing general intake, not an invented service page.
    if task["id"] in {"custom_event_audio", "airport_announcements", "rail_announcements"}:
        return (task["route_id"] == "general_voice_order_intake"
                and route.get("route_kind") == "general_intake"
                and route.get("audience_class") == "general_intake"
                and route.get("destination_url") == "https://www.audio-reclama.ru/online-zakaz.html")
    return safe_route(route)


def validate_archived_production(doc, credits):
    policy = {"new_canonical_case_ids": 0, "independent_client_acceptance_verified": False,
              "current_contract_verified": False, "rights_verified": False,
              "media_playback_verified": False, "site_publication": "NOT_AUTHORIZED",
              "release": "KNOWLEDGE_ONLY_NO_SITE_PUBLICATION"}
    expected = {
        "ARC-PROD-001": ("radio_spot", "radio_advertising_production", "W3FKm9F3SwCp9HR4", "PCS-008", [35, 44, 45, 46], ["PCC-012"], [47]),
        "ARC-PROD-002": ("character_ivr", "ivr_voice_production", "W3FOG48p9gCphKjt", "PCS-009", [41, 46, 53, 54, 55], ["PCC-013", "PCC-014", "PCC-015"], [53, 54, 55]),
        "ARC-PROD-003": ("custom_event_audio", "general_voice_order_intake", "W3Laa_Q6CQCp8R5p", "PCS-010", [40, 66, 70, 71, 72], ["PCC-016", "PCC-017", "PCC-018"], [70, 71, 72]),
    }
    revision = "730d9616a62719ad6ca23fb84e21bb9cc9cb3ba8"
    base = "https://github.com/AudioReclamaRu/prime-lad-planetary-digital-twin/blob/" + revision + "/research/dzen-content-archive-20261126-v2/posts/"
    if (doc.get("schema") != "studio-kb/archived-custom-production-context/1"
            or doc.get("scope") != "knowledge_only" or doc.get("policy") != policy
            or doc.get("source_revision") != revision or doc.get("prior_credit_registry") != PROFESSIONAL_CREDITS):
        raise ValueError("unsafe archived production contract")
    rows = index(doc["records"])
    src, cr, people = index(credits["sources"]), index(credits["credits"]), index(credits["persons"])
    if set(rows) != set(expected):
        raise ValueError("archived production record drift")
    for ident, (task, route, post, source, lines, cids, role_lines) in expected.items():
        row = rows[ident]
        url = base + post + ".md"
        if (row["task_id"] != task or row["route_id"] != route or row["post_id"] != post
                or row["source_id"] != source or row["source_url"] != url
                or row["public_url"] != src[source]["url"] or row["source_blob"] != src[source]["blob_sha"]
                or row["evidence_class"] != "FIRST_PARTY_ARCHIVED_PROJECT_NARRATIVE"
                or [x["line"] for x in row["claim_anchors"]] != lines
                or any(not x["claim"] or x["url"] != url + "#L" + str(x["line"]) for x in row["claim_anchors"])
                or row["credit_ids"] != cids or [x["line"] for x in row["production_roles"]] != role_lines
                or not row["scope_limit"] or not row["model"] or not row["title"]):
            raise ValueError("unsafe archived production source")
        for role, cid in zip(row["production_roles"], cids):
            credit = cr[cid]
            if (credit["source_id"] != source or credit["role"] != role["role"]
                    or people[credit["person_id"]]["name"] != role["name"]
                    or role["url"] != url + "#L" + str(role["line"])):
                raise ValueError("archived production credit mismatch")
    return rows


class Resolver:
    def __init__(self, data, atlas, cases, sources, routes, inventory, loodleville, archived_production, professional_credits,
                 dzen_triage, translation_scope, search_attention, partner, external, partner_bridge, search_grounding, screen_doc, screen_visual, screen_media, music_snapshot, music_comparison, structure_doc, spatial_doc, register_doc, temporal_doc, recurrence_doc, recurrence_waveform_doc):
        if (data.get("schema") != "studio-kb/portfolio-task-route-map/1"
                or data.get("scope") != "knowledge_only" or data.get("policy") != POLICY
                or data.get("sources") != {"atlas": ATLAS, "cases": CASES,
                                           "source_ledger": SOURCES, "route_registry": ROUTES}):
            raise ValueError("unsafe contract")
        self.tasks, self.holds = index(data["tasks"]), index(data["holds"])
        self.caps, self.cases = index(atlas["competencies"]), index(cases["projects"])
        self.sources, self.routes = index(sources["sources"]), index(routes["routes"])
        self.loodleville = loodleville
        self.archived_production = validate_archived_production(archived_production, professional_credits)
        self.documentary_credits = self._validate_documentary_credits(dzen_triage, translation_scope)
        self.search_attention = search_attention
        self.partner_credits = partner_credit.validate(partner, external, partner_bridge)
        self.screen_records = screen.validate(screen_doc, screen_visual, screen_media, dzen_triage, cases)
        self.engineering_records = engineering.validate(atlas, cases)
        self.music_records = music.validate(music_snapshot, music_comparison, inventory)
        self.structure_records = structure.validate(structure_doc, music_snapshot)
        self.spatial_records = spatial.validate(spatial_doc, music_snapshot, self.structure_records)
        self.register_records = register.validate(register_doc,music_snapshot,self.spatial_records)
        self.temporal_records = temporal.validate(temporal_doc,music_snapshot)
        self.recurrence_records = recurrence.validate(recurrence_doc,music_snapshot,temporal_doc,recurrence_waveform_doc)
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
            if not safe_task_route(t, self.routes.get(t["route_id"], {})):
                raise ValueError("unsafe service route")
            if t.get("scope_review") != "REQUIRED":
                raise ValueError("unapproved scope")
            if any(c not in self.caps for c in cap_ids) or not any(
                    self.caps[c]["service_route_id"] == t["route_id"] for c in cap_ids):
                raise ValueError("route lacks competence")
            mode = t["evidence_mode"]
            if mode not in {"FIRST_PARTY_CONTEXT", "NO_NAMED_CASE", "OWNER_ATTESTATION_NO_NAMED_CASE", "OWNER_ATTESTED_NAMED_SUPPLEMENT", "ARCHIVED_FIRST_PARTY_NAMED_SUPPLEMENT", "PARTNER_CREDIT_NAMED_SUPPLEMENT"} or bool(case_ids) != (mode == "FIRST_PARTY_CONTEXT"):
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
            self._character_context(t)
            self._archived_context(t)
            for cap_id in cap_ids:
                self._pinned_service(self.caps[cap_id])
            self._documentary_context(t)
            self._search_attention_context(t)
            partner_credit.for_task(t, self.partner_credits)
            screen.for_task(t, self.screen_records)

        for h in self.holds.values():
            if any(k in h for k in ("route_id", "case_ids", "destination_url")) or not h.get("reason"):
                raise ValueError("unsafe hold")
        self.measured_search = self._validate_search_grounding(search_grounding)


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

    @staticmethod
    def _work_distribution_context(d):
        w = d["work_distribution_context"]
        f, b, identity = w["format"], w["production_credit_boundary"], w["identity"]
        records = index(w["records"])
        expected = {
            "LUD-D01": "https://twelvep.ae/projects/the-loodles",
            "LUD-D02": "https://licensing-in-russia.com/news/multserialy-soyuzmultfilma-vyshli-na-krupneyshikh-platformakh-kitaya/",
            "LUD-D03": "https://licensingrussia.ru/article/14834-multserialy-soiuzmultfilma-pokazhut-v-efire-odnogo-iz-glavnykh-detskikh-telekanalov-v-oae/",
        }
        if (w["scope"] != "WORK_IDENTITY_FORMAT_AND_DISTRIBUTION_NOT_STUDIO_DELIVERY_PROOF"
                or identity["title_ru"] != d["project"]["title"]
                or identity["international_catalog_title"] != "The Loodles"
                or identity["historical_english_title"] != "Loodleville"
                or len(records) != 8 or set(records) != {"LUD-D%02d" % i for i in range(1, 9)}
                or any(records[k]["source_url"] != v or records[k]["read_state"] != "DIRECT_PAGE_TEXT_RETRIEVED" for k,v in expected.items())
                or any(not x.get("limit") or not x.get("origin_group") for x in records.values())
                or (f["catalog_episode_count"], f["nominal_minutes_per_episode"], f["nominal_programme_minutes"]) != (52,7,364)
                or f["nominal_programme_minutes_not_recording_duration"] is not True
                or f["catalog_version_discrepancy"]["reported_2024_market_package_episode_count"] != 26
                or f["catalog_version_discrepancy"]["reconciled"] is not False
                or b["owner_confirmed_character_voice_recording_episode_count"] != 52
                or set(b) != {"owner_confirmed_character_voice_recording_episode_count", "independent_per_episode_studio_credit_verified",
                    "foreign_language_recording_by_studio_verified", "english_recording_by_studio_verified",
                    "distribution_by_studio_verified", "marketing_by_studio_verified", "source_frame_match_verified"}
                or any(v is not False for k,v in b.items() if k != "owner_confirmed_character_voice_recording_episode_count")
                or w["recovery_review"]["direct_page_text_rechecked"] != list(expected)
                or w["recovery_review"]["work_level_only"] is not True
                or w["recovery_review"]["distribution_events"] != 2):
            raise ValueError("unsafe animation work distribution evidence")
        # Only the three directly reviewed source cards enter the answer packet.
        # Earlier indexed recognition/rating/campaign records remain in the ledger.
        return {
            "scope": w["scope"], "identity": identity, "format": f,
            "source_records": [records[k] for k in expected],
            "production_credit_boundary": b,
            "reuse_policy": w["reuse_policy"], "distribution_events": 2,
            "platform_playback_verified": False, "ready_to_publish": False,
        }

    def _character_context(self, task):
        """Return attributed project evidence, not independent outcome or publication proof."""
        ident = task["id"]
        selector = task.get("character_production_context")
        expected = {"game_character_voice": "BELTION_CASE_022",
                    "animation_character_voice": "LOODLEVILLE_OWNER_ATTESTED"}.get(ident)
        if selector != expected or ((task["evidence_mode"] == "OWNER_ATTESTED_NAMED_SUPPLEMENT")
                                    != (ident == "animation_character_voice")):
            raise ValueError("unsafe character project selector")
        if expected is None:
            return []
        if task["route_id"] != "video_voiceover_production":
            raise ValueError("unsafe character voice route")
        if ident == "game_character_voice":
            if task["case_ids"] != ["CASE-022"] or set(task["capability_ids"]) != {"CAP-022", "CAP-069"}:
                raise ValueError("unsafe game voice relation")
            case = self.cases["CASE-022"]
            ev = case["production_evidence_followup"]
            limits = ev["limits"]
            owner = ev["owner_attestation"]
            loc = ev["original_credit_retrieval"]
            src = index(ev["sources"])
            if (ev["scope"] != "ALL_CHARACTER_VOICEOVER_FIRST_PARTY_PORTFOLIO"
                    or ev["evidence_class"] != "OWNER_PERSONAL_ATTESTATION_AND_PUBLIC_PORTFOLIO_WITH_SECONDARY_CAST_CONTEXT"
                    or owner["origin"] != "FIRST_PARTY_DIRECT_OWNER_STATEMENT"
                    or owner["role_count"] is not None
                    or limits["actor_count_reported"] != 26
                    or limits["verified_character_count"] is not None
                    or any(limits.get(k) is not False for k in (
                        "all_character_scope_independently_verified", "original_credits_verified",
                        "legal_successor_verified", "rights_verified", "client_acceptance_verified",
                        "full_game_development", "full_game_localization", "full_sound_production"))
                    or src["BEL-S05"]["origin"] != "UNOFFICIAL_COMMUNITY_CREDIT"
                    or src["BEL-S05"]["actor_count_reported"] != 26
                    or loc["status"] != "LOCATOR_FOUND_ORIGINAL_BYTES_NOT_RETRIEVED"
                    or loc["filename_evidence_class"] != "COMMUNITY_REPORTED_CONFIGURATION_NOT_DEPOT_BYTES"
                    or loc["reported_credit_filenames"] != ["credits.ogg", "credits_eng.ogg"]
                    or loc["original_credit_bytes_retrieved"] is not False
                    or loc["primary_credit_verified"] is not False
                    or any(loc.get(k) is not None for k in (
                        "original_credit_sha256", "original_credit_timestamp_seconds", "original_credit_transcript"))
                    or ev["release"] != "KNOWLEDGE_ONLY_NO_SITE_PUBLICATION"):
                raise ValueError("unsafe game production evidence")
            return [{
                "id": "CASE-022", "title": ev["project"]["title"],
                "kind": ev["evidence_class"], "scope": ev["scope"],
                "recorded_claim": ev["scope_canonical_ru"], "owner_attestation": owner,
                "actor_count_reported_by_secondary_source": 26, "verified_character_count": None,
                "source_records": [{"url": src[s]["url"], "origin": src[s]["origin"],
                                    "claim": src[s]["claim"]} for s in ("BEL-S01", "BEL-S03", "BEL-S04", "BEL-S05")],
                "original_credit_locator": {
                    "source_url": loc["reported_config_source"],
                    "reported_filenames": loc["reported_credit_filenames"],
                    "evidence_class": loc["filename_evidence_class"],
                    "primary_credit_verified": False},
                "scope_limit": case["scope_limit"], "rights_verified": False,
                "independent_client_confirmed": False, "ready_to_publish": False,
            }]
        d = self.loodleville
        p = d["project"]["owner_confirmed_production"]
        lim, frame = d["limits"], d["credit_frame"]
        src = index(d["public_sources"])
        if (task["case_ids"] or set(task["capability_ids"]) != {"CAP-022", "CAP-031"}
                or d["project"]["title"] != "Лудлвилль"
                or p["evidence_class"] != "OWNER_EXPLICIT_FIRST_PARTY_PRODUCTION_CONFIRMATION"
                or p["scope"] != "ALL_CHARACTER_VOICE_RECORDING_FOR_SERIES"
                or p["episode_count"] != 52 or p["episode_range"] != [1, 52]
                or p["producer_compilation_ids"] != ["LUD-S03", "LUD-S04"]
                or p["independently_verified_per_episode"] is not False
                or lim["owner_confirmed_episode_count"] != 52
                or lim["all_episode_recording_claim"] is not True
                or lim["verified_studio_episode_count"] is not None
                or any(lim.get(k) is not False for k in (
                    "producer_credit_frame_verified", "client_acceptance_verified",
                    "full_sound_production_claim", "rights_verified", "cultural_outcome_measured",
                    "other_role_credit_promoted"))
                or frame["source_frame_match_verified"] is not False
                or frame["raw_frame_republished"] is not False
                or frame["visible_credits"][1]["role"] != "Запись звука"
                or any(src[s]["origin_group"] != "SOYUZMULTFILM_OFFICIAL" for s in ("LUD-S03", "LUD-S04"))
                or d["release"] != "KNOWLEDGE_ONLY_NO_SITE_PUBLICATION"):
            raise ValueError("unsafe animation production evidence")
        return [{
            "id": "LOODLEVILLE_OWNER_ATTESTED", "title": d["project"]["title"],
            "kind": p["evidence_class"], "scope": p["scope"],
            "recorded_claim": p["canonical_claim_ru"], "owner_confirmed_episode_count": 52,
            "verified_studio_episode_count": None,
            "source_records": [
                {"url": d["editorial"]["dzen_url"], "origin": d["editorial"]["origin_group"],
                 "claim": "Собственная производственная методология студии"},
                *[{"url": src[s]["url"], "origin": src[s]["origin_group"], "claim": src[s]["claim"]}
                  for s in ("LUD-S03", "LUD-S04")]],
            "credit_frame_status": frame["evidence_class"],
            "work_distribution_context": self._work_distribution_context(d),
            "independently_verified_per_episode": False, "rights_verified": False,
            "independent_client_confirmed": False, "ready_to_publish": False,
            "scope_limit": task["limit"], "ledger": LOODLEVILLE,
        }]

    @staticmethod
    def _pinned_service(cap):
        p = cap.get("pinned_service_evidence")
        if p is None:
            return {}
        if (cap["id"] != "CAP-051"
                or p.get("evidence_class") != "FIRST_PARTY_SERVICE_TEMPLATE_DIRECT_READ"
                or any(p.get(k) is not False for k in (
                    "current_terms_verified", "completed_named_case_verified", "adaptation_rights_verified"))):
            raise ValueError("unsafe pinned service scope")
        return {"pinned_service_evidence": p}

    def _archived_context(self, task):
        expected = {"radio_spot": "ARC-PROD-001", "character_ivr": "ARC-PROD-002",
                    "custom_event_audio": "ARC-PROD-003"}.get(task["id"])
        selector = task.get("archived_production_context")
        if (selector != expected or ((task["evidence_mode"] == "ARCHIVED_FIRST_PARTY_NAMED_SUPPLEMENT")
                                    != (task["id"] in {"character_ivr", "custom_event_audio"}))):
            raise ValueError("unsafe archived production selector")
        if expected is None:
            return []
        row = self.archived_production[selector]
        if (row["task_id"] != task["id"] or row["route_id"] != task["route_id"]
                or (task["id"] != "radio_spot" and task["case_ids"])):
            raise ValueError("unsafe archived production relation")
        return [dict(row, rights_verified=False, independent_client_confirmed=False,
                     current_contract_verified=False, media_playback_verified=False,
                     ready_to_publish=False, ledger=ARCHIVED_PRODUCTION)]

    @staticmethod
    def _validate_documentary_credits(triage, scope):
        articles = {x["post_id"]: x for x in triage["entries"]}
        anchors = {x["post_id"]: x for x in triage["production_self_credit_anchors"]}
        translations = scope["editorial_production_credit_examples"]["records"]
        voice_only = triage["observer_voice_only_credits"]
        out = {}
        for translated, records in ((True, translations), (False, voice_only)):
            for row in records:
                pid = row["post_id"]
                article, anchor = articles[pid], anchors[pid]
                credit = row["credit"] if translated else {"url": row["source_url"], "line": row["credit_line"]}
                expected = "ARCHIVED_FIRST_PARTY_EXPLICIT_TRANSLATION_AND_VOICE_CREDIT" if translated else "ARCHIVED_FIRST_PARTY_EXPLICIT_VOICE_CREDIT"
                blob = row["blob_sha"] if translated else row["archive_markdown_blob"]
                if (pid in out or anchor["translation"] is not translated
                        or blob != article["archive_markdown_blob"]
                        or row["public_url"] != article["url"]
                        or row["evidence"] != expected
                        or any(row.get(k) is not False for k in ("paid_client_order_verified", "rights_verified", "playback_verified"))
                        or row["source_language"] is not None or row["target_language"] is not None
                        or not credit["url"].endswith("#L" + str(credit["line"]))
                        or not row["people"]
                        or any(p["role"] not in {"VOICE_PERFORMER", "NAMED_CONTRIBUTOR_ROLE_UNSPECIFIED"} for p in row["people"])):
                    raise ValueError("unsafe documentary production credit")
                if not translated and row["translation_reported"] is not False:
                    raise ValueError("voice credit promoted to translation")
                out[pid] = {
                    "post_id": pid, "title": row["title_label"] if translated else row["title"],
                    "evidence_class": expected, "source_url": credit["url"], "public_url": row["public_url"],
                    "source_blob": blob, "people": [{"name": p["name"], "role": p["role"]} for p in row["people"]],
                    "translation_reported": translated, "voiceover_reported": True,
                    "source_language": None, "target_language": None,
                    "paid_client_order_verified": False, "independent_client_confirmed": False,
                    "rights_verified": False, "playback_verified": False, "ready_to_publish": False,
                    "scope_limit": "Историческая собственная подпись о работе; не подтверждение оплаченного заказа, полного цикла локализации, прав или языка.",
                    "ledger": TRANSLATION_SCOPE if translated else DZEN_TRIAGE,
                }
        if set(out) != set(anchors):
            raise ValueError("documentary direct credit coverage drift")
        return out

    def _documentary_context(self, task):
        expected = {"localized_video": "TRANSLATION_AND_VOICE", "picture_voiceover": "VOICE"}.get(task["id"])
        if task.get("archive_documentary_context") != expected:
            raise ValueError("unsafe documentary task selector")
        if expected is None:
            return []
        return [r for r in self.documentary_credits.values() if expected == "VOICE" or r["translation_reported"]]

    def _search_attention_context(self, task):
        expected = "CARTOON-EXPERT" if task["id"] == "animation_character_voice" else None
        if task.get("historical_attention_context") != expected:
            raise ValueError("unsafe search attention selector")
        if expected is None:
            return None
        rows = [r for r in self.search_attention["page_metrics"] if r["route_id"] == expected]
        if (len(rows) != 1
                or self.search_attention["source_system"] != "Google Search Console via connected OpenSEO; free read only"
                or rows[0]["observed_url"] != "https://www.audio-reclama.ru/blog/osobennosti-ozvuchki-muljtfiljmov.html"
                or any(not isinstance(rows[0][k], int) or rows[0][k] < 0 for k in ("impressions", "clicks"))
                or rows[0]["clicks"] > rows[0]["impressions"]):
            raise ValueError("unsafe historical search attention")
        row = rows[0]
        return {
            "source": SEARCH_ATTENTION, "source_system": self.search_attention["source_system"],
            "observed_on": self.search_attention["observed_on"], "window": self.search_attention["window"],
            "observed_url": row["observed_url"], "impressions": row["impressions"], "clicks": row["clicks"],
            "average_position": row["average_position"], "metric_class": "HISTORICAL_ORGANIC_SEARCH_NOT_AI_CITATIONS",
            "related_named_evidence": "LOODLEVILLE_OWNER_ATTESTED",
            "orders": None, "ai_citations": None, "causal_project_effect_measured": False, "live_rechecked": False,
        }

    def _validate_search_grounding(self, ledger):
        source = self.search_attention
        release = {"site": "HOLD", "ai_citations": None, "orders": None,
                   "commercial_intent_verified": False, "current_prices_verified": False,
                   "automatic_client_reply_permitted": False}
        if (ledger["release"] != release or ledger["source"]["path"] != SEARCH_ATTENTION
                or ledger["source"]["git_blob_sha"] != "f132a190b8ffc57483e8a3138f45cc2296ca5afc"
                or ledger["source"]["window"] != source["window"]
                or ledger["source"]["observed_on"] != source["observed_on"]
                or source["source_system"] != "Google Search Console via connected OpenSEO; free read only"
                or source["property"] != "https://www.audio-reclama.ru/"):
            raise ValueError("unsafe measured search source or release")
        expected = [(p, i, q) for p in source["page_metrics"]
                    for i, q in enumerate((p.get("query_sample") or {}).get("rows", []), 1)]
        rows = ledger["observations"]
        if len(rows) != len(expected):
            raise ValueError("measured search row coverage drift")
        output = defaultdict(list)
        counts = Counter()
        for row, (p, i, q) in zip(rows, expected):
            if (row["source_page_id"], row["source_row"], row["query"]) != (p["route_id"], i, q["query"]):
                raise ValueError("measured search row identity drift")
            key = row["disposition"]
            counts[key] += 1
            owner = self.aliases.get(normalize(q["query"]))
            if key == "UNMAPPED_REQUIRES_CONTEXT":
                valid = owner is None and row["task_id"] is None and row["service_route_id"] is None
            elif key == "CLARIFY_SCOPE":
                valid = owner == row["task_id"] and owner in self.holds and row["service_route_id"] is None
            elif key in {"PRODUCTION_SCOPE_CANDIDATE", "COST_REVIEW_NOT_ORDER"}:
                t = self.tasks.get(owner, {})
                valid = (owner == row["task_id"] and t.get("route_id") == row["service_route_id"]
                         and self.routes[t["route_id"]]["destination_url"] == p["observed_url"]
                         and (key == "COST_REVIEW_NOT_ORDER") == owner.endswith("_quote_review"))
            else:
                valid = False
            if (not valid or any(type(q[k]) is not int or q[k] < 0 for k in ("impressions", "clicks"))
                    or q["clicks"] > q["impressions"]):
                raise ValueError("measured search route or disposition drift: " + q["query"])
            output[normalize(q["query"])].append({
                "query": q["query"], "source_page_id": p["route_id"], "source_row": i,
                "observed_url": p["observed_url"], "impressions": q["impressions"], "clicks": q["clicks"],
                "average_position": q["average_position"], "disposition": key,
                "source": SEARCH_ATTENTION, "window": source["window"], "orders": None, "ai_citations": None,
                "current_price": None, "commercial_intent_verified": False,
                "metric_class": "HISTORICAL_ORGANIC_QUERY_PAGE_NOT_ORDERS", "live_rechecked": False,
            })
        if dict(counts) != ledger["counts"]:
            raise ValueError("measured search classification count drift")
        return dict(output)

    def resolve(self, request):
        ident = self.aliases.get(normalize(request))
        result = {"policy": dict(POLICY), "route": None, "cases": [], "sources": [], "source_observations": [], "character_production_evidence": [], "archived_production_evidence": [], "documentary_production_evidence": [], "historical_search_attention": None, "partner_production_evidence": [], "screen_production_evidence": [], "engineering_production_context": engineering.for_cases((), self.engineering_records), "measured_music_context": music.packet((), self.music_records), "measured_music_structure_context": structure.packet(self.structure_records), "measured_music_spatial_context": spatial.packet(self.spatial_records), "measured_music_register_context": register.packet(self.register_records), "measured_music_temporal_context": temporal.packet((),self.temporal_records), "measured_music_recurrence_context": recurrence.packet((),self.recurrence_records), "measured_search_observations": self.measured_search.get(normalize(request), [])}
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
                    character_production_evidence=self._character_context(t),
                    archived_production_evidence=self._archived_context(t),
                    documentary_production_evidence=self._documentary_context(t),
                    historical_search_attention=self._search_attention_context(t),
                    partner_production_evidence=partner_credit.for_task(t, self.partner_credits),
                    screen_production_evidence=screen.for_task(t, self.screen_records),
                    engineering_production_context=engineering.for_cases(t["case_ids"], self.engineering_records),
                    measured_music_context=music.for_task(t,self.music_records),
                    measured_music_structure_context=structure.for_task(t,self.structure_records),
                    measured_music_spatial_context=spatial.for_task(t,self.spatial_records),
                    measured_music_register_context=register.for_task(t,self.register_records),
                    measured_music_temporal_context=temporal.for_task(t,self.temporal_records),
                    measured_music_recurrence_context=recurrence.for_task(t,self.recurrence_records),
                    route={"id": route["id"], "url": route["destination_url"], "scope_note": route["scope_note"], "live_verified": False},
                    capabilities=[dict({k: row[k] for k in ("id", "name", "status", "limitation")},
                                       **self._pinned_service(row)) for row in caps],
                    cases=[dict({k: row[k] for k in ("id", "name", "proof_level", "documented_observation", "scope_limit", "rights_for_republication", "source_ids")},
                                **({"pinned_project_evidence": row["pinned_project_evidence"]}
                                   if "pinned_project_evidence" in row else {})) for row in cases],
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
