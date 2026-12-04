"""Source-bounded screen production: practice, methods, portfolio, metadata, service list."""
from copy import deepcopy

LEDGER = "knowledge/STUDIO_SCREEN_PRODUCTION_CONTEXT.v1.json"
VISUAL = "knowledge/STUDIO_ARCHIVE_AVT_VISUAL_PROCESS.v1.json"
MEDIA = "knowledge/RUTUBE_PRODUCTION_CREDITS.v1.json"
FILES = (LEDGER, VISUAL, MEDIA)
REVISION = "9d303e94fbc5bc8ac70e0e45e46f6cb74afc52c9"
ARCHIVE = "730d9616a62719ad6ca23fb84e21bb9cc9cb3ba8"
GITLAB = "https://gitlab.com/audioreclama/audio-reclama-ru-site/-/blob/" + REVISION + "/"
ARCHIVE_BASE = ("https://github.com/AudioReclamaRu/prime-lad-planetary-digital-twin/blob/"
                + ARCHIVE + "/research/dzen-content-archive-20261126-v2/posts/")
POLICY = {"ready_to_publish": False, "rights_verified": False,
          "independent_client_acceptance_verified": False, "current_contract_verified": False,
          "media_playback_verified": False, "current_capacity_verified": False}
TASKS = {
    "serial_dialogue_recording": ("SCREEN-SERIAL", "SCREEN-AVT", "SCREEN-SERVICE"),
    "lip_sync_dubbing": ("SCREEN-SERIAL", "SCREEN-AVT", "SCREEN-SERVICE"),
    "film_dialogue_voiceover": ("SCREEN-PETTSON", "SCREEN-SERVICE"),
    "screen_sound_design": ("SCREEN-KNYAZ", "SCREEN-QUANTUM", "SCREEN-SERVICE"),
    "documentary_soundtrack": ("SCREEN-KNYAZ", "SCREEN-SERVICE"),
    "localized_video": ("SCREEN-AVT",),
}
QUERY_CONTEXT = {
    "CQ-073": ("SCREEN-AVT", "SCREEN-SERIAL"),
    "CQ-078": ("SCREEN-AVT",),
    "CQ-089": ("SCREEN-AVT",),
    "CQ-093": ("SCREEN-AVT", "SCREEN-SERIAL"),
}
KINDS = {
    "SCREEN-SERIAL": "FIRST_PERSON_HISTORICAL_STUDIO_NARRATIVE_AUTHOR_UNRESOLVED",
    "SCREEN-AVT": "SIGNED_STUDIO_PROFESSIONAL_METHOD",
    "SCREEN-KNYAZ": "FIRST_PARTY_ACTIVE_PORTFOLIO_LABEL",
    "SCREEN-PETTSON": "STORED_FIRST_PARTY_MEDIA_METADATA",
    "SCREEN-QUANTUM": "STORED_FIRST_PARTY_MEDIA_METADATA",
    "SCREEN-SERVICE": "FIRST_PARTY_SERVICE_TEMPLATE_DIRECT_READ",
}

def require(ok, message):
    if not ok:
        raise ValueError(message)

def validate(doc, visual, media, triage, cases):
    require(doc["schema"] == "studio-kb/screen-production-context/1"
            and doc["scope"] == "knowledge_only" and doc["source_revision"] == REVISION
            and doc["archive_revision"] == ARCHIVE and doc["policy"] == POLICY
            and doc["release"] == "KNOWLEDGE_ONLY_NO_SITE_PUBLICATION",
            "screen evidence scope promoted")
    rows = {r["id"]: r for r in doc["records"]}
    require(len(doc["records"]) == len(rows) == len(KINDS) and set(rows) == set(KINDS)
            and all(r["kind"] == KINDS[i] and r["scope_limit"] for i, r in rows.items()),
            "screen evidence identity drift")
    posts = {r["post_id"]: r for r in triage["entries"]}
    def anchors(row, url, expected):
        require(row["source_url"] == url
                and [(a["id"], a["line"]) for a in row["anchors"]] == expected
                and all(a["claim"] and a["url"] == url + "#L" + str(a["line"]) for a in row["anchors"]),
                "screen source locator drift")
    serial, avt = rows["SCREEN-SERIAL"], rows["SCREEN-AVT"]
    serial_url = GITLAB + "ext/blog/put-novichka-ili-kak-my-s-dimkoj-serialy-ozvuchivali.php"
    for row, pid, blob in ((serial, "XMKysxXfYACzwfEb", "872628cc658a1ad6d018764734083c1f3f045094"),
                           (avt, "aL2AII5851n4tuoU", "6b408fe015880fee85f36f5ff2cdc30841f46621")):
        require(row["archive_post_id"] == pid and row["archive_blob"] == blob
                and posts[pid]["archive_markdown_blob"] == blob
                and posts[pid]["url"] == "https://dzen.ru/a/" + pid, "screen archive identity drift")
    require(serial["archive_url"] == ARCHIVE_BASE + serial["archive_post_id"] + ".md"
            and serial["origin_group"] == "SERIAL_ARTICLE_SINGLE_ORIGIN"
            and serial["public_url"] == visual["source_article"]["public_url"]
            and serial["source_url"] == visual["source_article"]["url"]
            and serial["author_name"] is None
            and all(serial[k] is False for k in ("legal_entity_attribution_verified", "licensing_verified",
                    "independent_delivery_verified", "current_serial_operation_verified")),
            "serial historical scope promoted")
    anchors(serial, serial_url, [("PICTURE_MONITOR", 28), ("ENSEMBLE_CAST", 38),
        ("TIME_AND_PROMPT_MONITOR", 42), ("SCHEDULE_AND_ACOUSTIC_MATCH", 45),
        ("PERFORMANCE_ADAPTATION", 46), ("CHARACTER_RECORDING", 50),
        ("LONG_SESSION_CONSTRAINT", 53), ("FIRST_PERFORMER_DIALOGUE", 54), ("HISTORICAL_END", 64)])
    photos = {x["path"]: x for x in visual["records"]}
    require(len(serial["visual_sources"]) == 2 and
            {x["path"] for x in serial["visual_sources"]} ==
            {"themes/classic/img/blog/kak-my-serialy-ozvuchivali-3.jpg",
             "themes/classic/img/blog/kak-my-serialy-ozvuchivali-4.jpg"} and
            all(photos[x["path"]]["blob_sha"] == x["blob"] and
                photos[x["path"]]["classification"] == "HISTORICAL_EDITORIAL_PROCESS_PHOTO" and
                photos[x["path"]]["rights_verified"] is False for x in serial["visual_sources"]),
            "serial photo identity or rights drift")
    projects = serial["projects"]
    require(len(projects) == 2 and
            [(x["title_as_published"], x["scope"], x["reported_paid"]) for x in projects] ==
            [("Once Upon A Time In Wonderland", "REPORTED_ONE_WHOLE_SEASON", False),
             ("Inside No. 9", "REPORTED_LATER_SERIAL_VOICEOVER_ORDER", True)] and
            [(x["title_source"], x["scope_source"], x["reported_paid_source"]) for x in projects] ==
            [(serial_url+"#L35", serial_url+"#L54", serial_url+"#L38"),
             (serial_url+"#L59", serial_url+"#L55", serial_url+"#L63")] and
            all(x[k] is None for x in projects for k in ("episode_count", "client_name", "canonical_case_id"))
            and projects[0]["source_translation_origin"] == "EXISTING_SUBTITLES"
            and projects[0]["translation_source"] == serial_url+"#L31"
            and projects[1]["source_translation_origin"] is None and projects[1]["translation_source"] is None,
            "serial project or payment scope promoted")
    avt_url = ARCHIVE_BASE + avt["archive_post_id"] + ".md"
    require(avt["public_url"] == posts[avt["archive_post_id"]]["url"]
            and avt["author_name"] == "Кирилл Калинин"
            and avt["author_role_as_published"] == "Продюсер международных проектов"
            and avt["author_source"] == avt_url + "#L114"
            and avt["origin_group"] == "KALININ_SIGNED_EDITORIAL", "signed AVT attribution drift")
    anchors(avt, avt_url, [("MULTIMODAL_WORK", 65), ("TIMECODE_HANDOFF", 82),
            ("SEMANTIC_COMPRESSION", 90), ("READ_ALOUD_QC", 96),
            ("LIP_SYNC", 98), ("CHARACTER_AND_PRODUCT_CONTEXT", 111)])
    k = rows["SCREEN-KNYAZ"]
    kurl = GITLAB + "ext/zvuk-dlya-media.php"
    anchors(k, kurl, [("SOUNDTRACK_COMPONENTS", 288)])
    case = next(x for x in cases["projects"] if x["id"] == "CASE-023")
    require(k["case_id"] == case["id"] and k["historical_record_id"] == "HIST-005"
            and {"CAP-028", "CAP-031", "CAP-053"}.issubset(case["competence_ids"])
            and case["rights_for_republication"] == "NOT_CHECKED"
            and k["media_id"] == "MEDIA-SRCMEDIA-221"
            and k["video_id"] == "8a8d974fc3eaf1fb642431ef6c17eb6e"
            and k["media_locator"] == kurl + "#L283"
            and k["public_url"] == "https://www.audio-reclama.ru/audio/zvuk-media.html"
            and k["reported_components"] == ["atmosphere","effects","music_accompaniment","voiceover"]
            and all(k[x] is False for x in ("original_music_composition_verified",
                "source_video_production_verified","full_film_rights_verified")), "film soundtrack scope promoted")
    credits = {r["id"]: r for r in media["rows"]}
    for ident, cid, vid, seconds in (
            ("SCREEN-PETTSON", "RT-CREDIT-019", "c9b822d26444dd3c417d603bc9e01b6b", 123),
            ("SCREEN-QUANTUM", "RT-CREDIT-030", "1933b59b42d5be8115397a7e9c33f589", 30)):
        row, credit = rows[ident], credits[cid]
        require(row["credit_id"] == cid and row["video_id"] == credit["video_id"] == vid
                and row["public_url"] == credit["url"]
                and row["sample_duration_seconds"] == credit["duration_seconds"] == seconds
                and credit["playback"] == "NOT_TESTED" and credit["rights"] == "NOT_VERIFIED"
                and row["case_id"] is None and row["full_work_scope_verified"] is False,
                "screen sample promoted to full production")
    service = rows["SCREEN-SERVICE"]
    anchors(service, GITLAB + "ext/ozvuchka-video-new.php", [
        ("CASTING",69), ("ATMOSPHERE_NOISE",70), ("ORIGINAL_MUSIC",71),
        ("SOUND_DESIGN",74), ("VOICEOVER",75), ("LIP_SYNC",76)])
    require(service["public_url"] == "https://www.audio-reclama.ru/audio/ozvuchka-video.html"
            and [a["claim"] for a in service["anchors"]] == [
                "кастинг дикторов и актёров дубляжа", "атмосфера и шумы", "авторская музыка",
                "саунд-дизайн", "закадр", "lipsync"], "screen service scope drift")
    return {i: dict(deepcopy(r), **POLICY, ledger=LEDGER) for i,r in rows.items()}

def for_task(task, records):
    expected = TASKS.get(task["id"])
    require(task.get("screen_production_context") == (list(expected) if expected else None),
            "unsafe screen production selector")
    if task["id"] in {"serial_dialogue_recording", "lip_sync_dubbing", "film_dialogue_voiceover"}:
        require(task["evidence_mode"] == "NO_NAMED_CASE" and not task["case_ids"],
                "screen context promoted to canonical case")
    if expected and task["id"] != "localized_video":
        require(task["route_id"] == "video_voiceover_production", "screen service route drift")
    return [records[i] for i in expected] if expected else []

def for_query(query_id, records):
    selected = [records[i] for i in QUERY_CONTEXT.get(query_id, ())]
    return {"status": "HISTORICAL_AND_METHOD_CONTEXT" if selected else "NO_MAPPED_SCREEN_CONTEXT",
            "records": selected, "independent_proof_of_answer": False,
            "publication_allowed": False, "current_ai_citation_rate": None}
