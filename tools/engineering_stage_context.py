"""Retrieve declared engineering stages from existing pinned project evidence.

This is not a measurement of current equipment, processing parameters or delivery quality.
No new cases, source documents or independent attestations are created here.
"""
REVISION = "9d303e94fbc5bc8ac70e0e45e46f6cb74afc52c9"
BASE = "https://gitlab.com/audioreclama/audio-reclama-ru-site/-/blob/" + REVISION + "/"
EXPECTED = {
    "RECORDING": (
        ("CASE-001", 38),
        ("CASE-002", 49),
        ("CASE-003", 36),
        ("CASE-004", 36),
        ("CASE-006", 35),
        ("CASE-007", 35),
        ("CASE-008", 35),
        ("CASE-009", 35),
        ("CASE-010", 35),
        ("CASE-012", 35),
        ("CASE-013", 36),
        ("CASE-014", 35),
    ),
    "EDITING": (
        ("CASE-001", 39),
        ("CASE-002", 50),
        ("CASE-003", 37),
        ("CASE-004", 37),
        ("CASE-006", 36),
        ("CASE-007", 36),
        ("CASE-008", 36),
        ("CASE-009", 36),
        ("CASE-010", 36),
        ("CASE-012", 36),
        ("CASE-013", 37),
        ("CASE-014", 36),
    ),
    "PROCESSING": (
        ("CASE-001", 40),
        ("CASE-002", 50),
        ("CASE-003", 37),
        ("CASE-004", 37),
        ("CASE-006", 36),
        ("CASE-007", 36),
        ("CASE-008", 36),
        ("CASE-009", 36),
        ("CASE-010", 36),
        ("CASE-013", 37),
        ("CASE-014", 36),
    ),
    "RECIPIENT_FILES": (
        ("CASE-002", 51),
        ("CASE-004", 38),
        ("CASE-007", 37),
        ("CASE-008", 37),
        ("CASE-010", 37),
        ("CASE-014", 37),
    ),
    "LICENSED_MUSIC": (
        ("CASE-002", 52),
        ("CASE-005", 31),
    ),
}
CAPABILITY_GROUP = {"CAP-026": "RECORDING", "CAP-027": "EDITING", "CAP-074": "RECIPIENT_FILES"}
QUERY_GROUPS = {
    "CQ-025": ("RECORDING",),
    "CQ-030": ("RECORDING",),
    "CQ-032": ("RECORDING", "EDITING", "PROCESSING"),
    "CQ-035": ("PROCESSING",),
    "CQ-049": ("LICENSED_MUSIC",),
    "CQ-050": ("LICENSED_MUSIC",),
}
LIMITS = {
    "RECORDING": "Организация записи указана в кейсах; отдельная режиссура, акустика, микрофон, gain и качество дублей по каждому из них не измерены.",
    "EDITING": "Монтаж указан в кейсах; его наличие не доказывает конкретные операции, QC или художественный результат.",
    "PROCESSING": "Прямо перечислены три вида обработки; неизвестны их настройки, фактические измерения и эффект на слушателя.",
    "RECIPIENT_FILES": "Подготовка готовых файлов к формату/загрузке; не установка системы, не подтверждение её приёмки и не гарантия выдачи raw takes или stems.",
    "LICENSED_MUSIC": "Лицензионная музыка прямо указана в двух кейсах; документы, объём, срок и текущие права отдельно не проверены.",
}

def require(ok, message):
    if not ok:
        raise ValueError(message)

def classify(anchor):
    tags, literal = set(anchor["stages"]), anchor["literal"].casefold()
    out = []
    if tags & {"recording", "external_studio_recording"}:
        require("звукозаписывающего процесса" in literal, "engineering recording literal drift")
        out.append("RECORDING")
    if tags & {"editing", "editing_and_processing"}:
        require("монтаж" in literal, "engineering editing literal drift")
        out.append("EDITING")
    if tags & {"processing", "editing_and_processing"}:
        require(all(x in literal for x in ("пространственн", "динамическ", "частотн")),
                "engineering processing literal drift")
        out.append("PROCESSING")
    if tags & {"recipient_format", "recipient_system_file_preparation"}:
        require("формате" in literal or "загрузки в систему" in literal,
                "engineering recipient literal drift")
        out.append("RECIPIENT_FILES")
    if "licensed_music" in tags:
        require(literal == "лицензионная музыка.", "engineering music literal drift")
        out.append("LICENSED_MUSIC")
    return out

def validate(atlas, cases):
    pinned = [c for c in cases["projects"] if c.get("pinned_project_evidence")]
    require(len(pinned) == 14 and len({c["id"] for c in pinned}) == 14,
            "engineering pinned case coverage drift")
    output = {g: [] for g in EXPECTED}
    for c in pinned:
        p = c["pinned_project_evidence"]
        require(p["source_revision"] == REVISION
                and p["evidence_class"] == "FIRST_PARTY_PROJECT_TEMPLATE_DIRECT_READ"
                and all(p.get(k) is False for k in ("independent_client_acceptance_verified",
                    "current_contract_verified", "media_playback_verified", "rights_for_republication_verified")),
                "engineering project evidence promoted")
        base = BASE + p["source_path"]
        for anchor in p["stage_anchors"]:
            selected = classify(anchor)
            if not selected:
                continue
            require(anchor["url"] == base + "#L" + str(anchor["line"])
                    and p["source_lines"][0] <= anchor["line"] <= p["source_lines"][1],
                    "engineering stage locator drift")
            for g in selected:
                output[g].append({"case_id": c["id"], "name": c["name"],
                    "line": anchor["line"], "source_url": anchor["url"],
                    "source_literal": anchor["literal"], "stage_tags": list(anchor["stages"]),
                    "evidence_class": p["evidence_class"],
                    "independent_client_acceptance_verified": False,
                    "measured_quality": None, "current_equipment_verified": False})
    for g, expected in EXPECTED.items():
        require(tuple((x["case_id"], x["line"]) for x in output[g]) == expected,
                "engineering stage coverage drift: " + g)
    capmap = {cap["id"]: cap for cap in atlas["competencies"]}
    for capid, group in CAPABILITY_GROUP.items():
        expected = [x["case_id"] for x in output[group]]
        require(capmap[capid]["related_case_ids"] == expected
                and {c["id"] for c in cases["projects"] if capid in c["competence_ids"]} == set(expected),
                "engineering capability relation drift: " + capid)
    require(capmap["CAP-074"]["name"] == "Подготовка звуковых файлов к требованиям получателя",
            "engineering recipient scope drift")
    return output

def packet(groups):
    return {"status": "HISTORICAL_DECLARED_STAGE_CONTEXT" if groups else "NO_MAPPED_STAGE_CONTEXT",
            "groups": groups, "source_case_population": 14,
            "independent_proof_of_answer": False, "publication_allowed": False,
            "actual_client_outcomes": None, "measured_quality": None,
            "current_production_parameters": None, "current_ai_citation_rate": None}

def for_cases(case_ids, validated):
    chosen = set(case_ids)
    groups = []
    for g, allrows in validated.items():
        rows = [r for r in allrows if r["case_id"] in chosen]
        if rows:
            groups.append({"id": g, "matched_case_count": len(rows),
                "snapshot_case_count": len(allrows), "records": rows, "scope_limit": LIMITS[g]})
    return packet(groups)

def for_query(query_id, validated):
    return packet([{"id": g, "matched_case_count": len(validated[g]),
                    "snapshot_case_count": len(validated[g]), "records": validated[g],
                    "scope_limit": LIMITS[g]} for g in QUERY_GROUPS.get(query_id, ())])
