#!/usr/bin/env python3
"""Check GSC demand snapshot, commercial/attention routes and localization provenance.

Structural/provenance checks only. They do NOT validate the GSC provider,
commercial conversion, actual AI assistant demand, experimental conclusions,
individual Dzen authorship, rights or website release eligibility.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parents[1]
DIR = Path("research/attention")
FILE_GSC = DIR / "GSC_ATTENTION_SNAPSHOT_2026-11-30.json"
FILE_QUEUE = DIR / "ATTENTION_PRIORITY_QUEUE_2026-11-30.json"
FILE_PROV = DIR / "TRANSLATION_AUTHOR_SOURCE_PROVENANCE.v1.json"
STUDIO = "Аудио-Реклама•ru"
WEBSITE = "https://www.audio-reclama.ru"


def safe_local(root: Path, rel: object) -> bool:
    if not isinstance(rel, str) or not rel or "\\" in rel:
        return False
    p = Path(rel)
    if p.is_absolute() or ".." in p.parts or "." in p.parts:
        return False
    return (root / p).is_file()


def load(root: Path, path: Path, errors: list[str]) -> dict:
    try:
        x = json.loads((root / path).read_text(encoding="utf-8"))
        if not isinstance(x, dict):
            raise ValueError("JSON root must be object")
        return x
    except (OSError, ValueError, UnicodeError) as e:
        errors.append(f"{path}: {e}")
        return {}


def is_url(value: object, host: str | None = None) -> bool:
    if not isinstance(value, str):
        return False
    p = urlparse(value)
    return p.scheme == "https" and bool(p.hostname) and not p.username and (host is None or p.hostname == host)


def validate(root: Path = ROOT) -> list[str]:
    errors: list[str] = []
    g = load(root, FILE_GSC, errors)
    q = load(root, FILE_QUEUE, errors)
    a = load(root, FILE_PROV, errors)
    if errors:
        return errors
    if g.get("schema") != "studio-attention/gsc-source-snapshot/1":
        errors.append("invalid GSC snapshot schema")
    if g.get("property", "").rstrip("/") != WEBSITE or g.get("source_system", "").find("Search Console") < 0:
        errors.append("GSC source/property drift")
    window = g.get("window", {})
    if window.get("start") != "2026-08-27" or window.get("end") != "2026-11-27" or window.get("data_state") != "final":
        errors.append("GSC measurement window changed without new version")
    if not g.get("limitations") or not isinstance(g.get("limitations"), list):
        errors.append("missing measurement limitations")
    pages = g.get("page_metrics", [])
    if not isinstance(pages, list) or len(pages) != 12:
        errors.append("page sample must retain 12 measured routes")
        pages = []
    route_ids = [p.get("route_id") for p in pages if isinstance(p, dict)]
    if len(set(route_ids)) != len(route_ids):
        errors.append("duplicate measured route ids")
    for p in pages:
        if not isinstance(p, dict):
            errors.append("page metric not object")
            continue
        i, c, ctr, pos = (p.get(k) for k in ("impressions", "clicks", "ctr", "average_position"))
        if not is_url(p.get("observed_url"), "www.audio-reclama.ru"):
            errors.append(f"{p.get('route_id')}: noncanonical service URL")
        if not isinstance(i, (int, float)) or not isinstance(c, (int, float)) or not isinstance(ctr, (int, float)) or not isinstance(pos, (int, float)):
            errors.append(f"{p.get('route_id')}: invalid GSC numeric type")
            continue
        if not i > 0 or not 0 <= c <= i or not 0 <= ctr <= 1 or pos < 1:
            errors.append(f"{p.get('route_id')}: impossible GSC metrics")
        elif abs(c / i - ctr) > 0.00015:
            errors.append(f"{p.get('route_id')}: CTR disagrees with observed clicks/impressions")
        sample = p.get("query_sample")
        if sample is not None:
            rows = sample.get("rows", [])
            if len(rows) > 12:
                errors.append(f"{p.get('route_id')}: oversize query sample")
            for r in rows:
                if not str(r.get("query", "")).strip() or r.get("impressions", -1) < 0:
                    errors.append(f"{p.get('route_id')}: broken query sample")
    if q.get("schema") != "studio-attention/priority-queue/1" or q.get("status") != "RESEARCH_PRIORITY_NOT_PUBLICATION":
        errors.append("queue schema/publication state invalid")
    if q.get("source") != str(FILE_GSC):
        errors.append("queue source points to different GSC snapshot")
    groups = q.get("groups", [])
    if not isinstance(groups, list) or len(groups) != 12:
        errors.append("priority queue must retain 12 routes")
        groups = []
    ids = set()
    qroutes = []
    lanes = {"commercial": 0, "attention": 0}
    for x in groups:
        if not isinstance(x, dict):
            errors.append("priority route not object")
            continue
        ident = x.get("id")
        if ident in ids:
            errors.append(f"duplicate priority id {ident}")
        ids.add(ident)
        rid = x.get("route_id")
        qroutes.append(rid)
        lane = x.get("lane")
        if lane not in lanes:
            errors.append(f"{ident}: invalid lane")
        else:
            lanes[lane] += 1
        if x.get("tier") not in {"P0", "P1", "P2"}:
            errors.append(f"{ident}: invalid tier")
        if not x.get("questions") or not x.get("exclusions") or not x.get("business_scope"):
            errors.append(f"{ident}: missing questions/scope/limits")
        for rel in x.get("answer_assets", []):
            if not safe_local(root, rel):
                errors.append(f"{ident}: missing/unsafe knowledge path {rel}")
    if len(set(qroutes)) != len(qroutes) or set(qroutes) != set(route_ids):
        errors.append("queue routes and GSC page routes differ")
    if lanes != {"commercial": 6, "attention": 6}:
        errors.append("queue must keep both business and broad-attention lanes")
    if q.get("decision_model", {}).get("ai_visibility") != "NOT_MEASURED":
        errors.append("AI visibility falsely claimed as measured")
    if q.get("decision_model", {}).get("conversions") != "NOT_MEASURED":
        errors.append("GSC metrics falsely claimed as conversions")
    if a.get("schema") != "studio-translation/provenance/1" or a.get("brand") != STUDIO or a.get("scope") != "knowledge_only":
        errors.append("translation provenance identity or scope invalid")
    if not safe_local(root, a.get("study_reference")):
        errors.append("missing translation atlas")
    expert = a.get("expert", {})
    if expert.get("name") != "Калинин Кирилл Евгеньевич" or not safe_local(root, expert.get("local_entity")):
        errors.append("expert source/entity missing")
    if not is_url(expert.get("academic_primary"), "lunn.ru") or not is_url(expert.get("university_event"), "legacy.lunn.ru"):
        errors.append("not university primary references")
    studio = a.get("first_party_articles", [])
    dzen = a.get("dzen_mapped_articles", [])
    if len(studio) != 9 or len(dzen) != 3:
        errors.append("translation article provenance counts drifted")
    all_ids = [v.get("id") for v in studio + dzen]
    if len(set(all_ids)) != len(all_ids):
        errors.append("duplicate translation article id")
    for item in studio:
        if not is_url(item.get("url"), "www.audio-reclama.ru"):
            errors.append(f"{item.get('id')}: studio article URL invalid")
        if item.get("verification") not in {"PAGE_READ", "CATEGORY_INDEX_TITLE_SEEN"}:
            errors.append(f"{item.get('id')}: title-only publication elevated")
    for item in dzen:
        if not is_url(item.get("url"), "dzen.ru") or item.get("named_author") != "UNKNOWN_PER_ARTICLE":
            errors.append(f"{item.get('id')}: invented Dzen authorship or invalid URL")
        if item.get("verification") != "ARCHIVE_TITLE_URL_MAPPED_FULL_TEXT_NOT_IMPORTED":
            errors.append(f"{item.get('id')}: false original-text import")
        if not safe_local(root, item.get("research_link")):
            errors.append(f"{item.get('id')}: broken editorial link")
    faq_path = "knowledge/TEXT_TRANSLATION_BEFORE_DURING_AFTER_VOICE.v1.json"
    faq = load(root, Path(faq_path), errors)
    if faq.get("schema") != "studio-translation/qa-before-during-after-voice/1":
        errors.append("translation FAQ schema invalid")
    entries = faq.get("answers", [])
    if not isinstance(entries, list) or len(entries) != 18:
        errors.append("translation FAQ must retain 18 expert answers")
        entries = []
    qa_ids = [x.get("id") for x in entries if isinstance(x, dict)]
    if len(set(qa_ids)) != len(qa_ids):
        errors.append("duplicate translation FAQ ids")
    for x in entries:
        if not isinstance(x, dict):
            errors.append("translation FAQ entry malformed")
            continue
        if x.get("site_publication") != "NOT_AUTHORIZED" or x.get("expert_author") != "NOT_ATTRIBUTED_TO_KALININ":
            errors.append(f"{x.get('id')}: false publication or authorship")
        if not x.get("answer") or not x.get("verification") or not x.get("limits"):
            errors.append(f"{x.get('id')}: incomplete answer or method")
        if x.get("stage") not in {"text", "prevoice", "duringvoice", "postvoice"}:
            errors.append(f"{x.get('id')}: invalid translation stage")
    md = root / "knowledge/TEXT_TRANSLATION_BUYER_FAQ_2026-11-30.md"
    if not md.is_file():
        errors.append("missing human translation FAQ")
    else:
        text = md.read_text(encoding="utf-8")
        for id_ in qa_ids:
            if isinstance(id_, str) and f"### {id_}." not in text:
                errors.append(f"missing human-readable translation answer {id_}")
    return errors


def main() -> int:
    if len(sys.argv) > 2 or (len(sys.argv) == 2 and sys.argv[1] != "validate"):
        print("Usage: python tools/check_attention_translation.py validate", file=sys.stderr)
        return 2
    errors = validate()
    for e in errors:
        print("FAIL:", e)
    if errors:
        print(f"Attention/translation evidence FAILED ({len(errors)})")
        return 1
    print("PASS: 12 GSC routes, 12 decision routes, 9 studio articles, 3 bounded Dzen references, linked assets")
    print("NOT VERIFIED BY THIS CHECK: demand outside GSC, AI citations, client leads, author identity, content rights, website eligibility")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
