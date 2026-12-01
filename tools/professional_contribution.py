#!/usr/bin/env python3
"""Source-linked professional credits; no biography, employment or release inference."""
import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LEDGER = "research/industry-authority/data/professional_contribution_evidence.v1.json"
BRIDGE = "knowledge/DZEN_20261126_V2_SOURCE_BRIDGE.v1.json"
POLICY = {
    "full_archive_authorship_audit": False,
    "media_reviewed": False,
    "independent_client_confirmation": False,
    "current_employment_verified": False,
    "current_availability_verified": False,
    "scientific_validation": False,
    "rights_verified": False,
    "site_modified": False,
    "site_publication": "NOT_AUTHORIZED",
    "production": "HOLD"
}
EXPECTED_SIGNED = {
    "PCS-001": "aL2AII5851n4tuoU",
    "PCS-002": "aMajflt5JBk27TN2",
    "PCS-003": "aKrCC7tcORy6ZLCR",
    "PCS-004": "aLQ_OZtyxwcn99P9",
    "PCS-005": "aKGCkVEHwhbdMDhG"
}
EXPECTED_NAMES = {
    "PCP-001": "Калинин Кирилл Евгеньевич",
    "PCP-002": "Александр Хонин",
    "PCP-003": "Анна Демидова",
    "PCP-004": "Михаил Жаринов",
    "PCP-005": "Александр Фирстов",
    "PCP-006": "Сергей Малаховский",
    "PCP-007": "Андрей Одинцов",
    "PCP-008": "Эрик Таджибаев",
    "PCP-009": "Елена Луцкевич",
    "PCP-010": "Андрей Ярославцев",
    "PCP-011": "Андрей Митропольский",
    "PCP-012": "Ольга Жуланова",
    "PCP-013": "Silvia McClure",
    "PCP-014": "Сергей Чонишвили",
    "PCP-015": "Ольга Дадишкилиани",
    "PCP-016": "Андрей Алексеев",
    "PCP-017": "Александр Головчанский"
}
EXPECTED_SOURCES = {
    "PCS-001": [
        "PINNED_DZEN_ARTICLE",
        "https://dzen.ru/a/aL2AII5851n4tuoU",
        "aL2AII5851n4tuoU",
        "ARCHIVE_BODY_AND_END_INSPECTED"
    ],
    "PCS-002": [
        "PINNED_DZEN_ARTICLE",
        "https://dzen.ru/a/aMajflt5JBk27TN2",
        "aMajflt5JBk27TN2",
        "ARCHIVE_BODY_AND_END_INSPECTED"
    ],
    "PCS-003": [
        "PINNED_DZEN_ARTICLE",
        "https://dzen.ru/a/aKrCC7tcORy6ZLCR",
        "aKrCC7tcORy6ZLCR",
        "ARCHIVE_BODY_AND_END_INSPECTED"
    ],
    "PCS-004": [
        "PINNED_DZEN_ARTICLE",
        "https://dzen.ru/a/aLQ_OZtyxwcn99P9",
        "aLQ_OZtyxwcn99P9",
        "ARCHIVE_BODY_AND_END_INSPECTED"
    ],
    "PCS-005": [
        "PINNED_DZEN_ARTICLE",
        "https://dzen.ru/a/aKGCkVEHwhbdMDhG",
        "aKGCkVEHwhbdMDhG",
        "ARCHIVE_BODY_AND_END_INSPECTED"
    ],
    "PCS-006": [
        "PINNED_DZEN_ARTICLE",
        "https://dzen.ru/a/aJi_cLOUSC_OwHVH",
        "aJi_cLOUSC_OwHVH",
        "ARCHIVE_BODY_AND_END_INSPECTED"
    ],
    "PCS-007": [
        "PINNED_DZEN_ARTICLE",
        "https://dzen.ru/a/W2APupb5uQCo8mD6",
        "W2APupb5uQCo8mD6",
        "ARCHIVE_BODY_AND_END_INSPECTED"
    ],
    "PCS-008": [
        "PINNED_DZEN_ARTICLE",
        "https://dzen.ru/a/W3FKm9F3SwCp9HR4",
        "W3FKm9F3SwCp9HR4",
        "ARCHIVE_BODY_AND_END_INSPECTED"
    ],
    "PCS-009": [
        "PINNED_DZEN_ARTICLE",
        "https://dzen.ru/a/W3FOG48p9gCphKjt",
        "W3FOG48p9gCphKjt",
        "ARCHIVE_BODY_AND_END_INSPECTED"
    ],
    "PCS-010": [
        "PINNED_DZEN_ARTICLE",
        "https://dzen.ru/a/W3Laa_Q6CQCp8R5p",
        "W3Laa_Q6CQCp8R5p",
        "ARCHIVE_BODY_AND_END_INSPECTED"
    ],
    "PCS-011": [
        "UNIVERSITY_ROSTER",
        "https://lunn.ru/sveden/employees",
        None,
        "INDEXED_PAGE_TEXT"
    ],
    "PCS-012": [
        "UNIVERSITY_EVENT",
        "https://legacy.lunn.ru/news/studenty-i-magistranty-vysshey-shkoly-perevoda-nglu-posetili-studiyu-zvukozapisi",
        None,
        "INDEXED_PAGE_TEXT_DIRECT_CACHE_MISS"
    ],
    "PCS-013": [
        "OWNED_VIDEO_DESCRIPTION",
        "https://rutube.ru/video/87142c58e4f58ba2a846bfdf66997b09/",
        None,
        "INDEXED_DESCRIPTION_ONLY"
    ],
    "PCS-014": [
        "OWNED_VIDEO_DESCRIPTION",
        "https://rutube.ru/video/0c8498b35e7761ea57c4eefbcbe5bcd7/",
        None,
        "INDEXED_DESCRIPTION_ONLY"
    ],
    "PCS-015": [
        "PINNED_DZEN_ARTICLE",
        "https://dzen.ru/a/aOZFOGFxXWhWoyTX",
        "aOZFOGFxXWhWoyTX",
        "ARCHIVE_BODY_AND_END_INSPECTED"
    ],
    "PCS-016": [
        "PINNED_DZEN_ARTICLE",
        "https://dzen.ru/a/XjlABqjSwTogZqS3",
        "XjlABqjSwTogZqS3",
        "ARCHIVE_BODY_AND_END_INSPECTED"
    ]
}
EXPECTED_ROLES = {
    "PCC-001": [
        "PCP-001",
        "PCS-001",
        "AUTHOR",
        "EXPLICIT_ARCHIVED_BYLINE"
    ],
    "PCC-002": [
        "PCP-001",
        "PCS-002",
        "AUTHOR",
        "EXPLICIT_ARCHIVED_BYLINE"
    ],
    "PCC-003": [
        "PCP-001",
        "PCS-003",
        "AUTHOR",
        "EXPLICIT_ARCHIVED_BYLINE"
    ],
    "PCC-004": [
        "PCP-001",
        "PCS-004",
        "AUTHOR",
        "EXPLICIT_ARCHIVED_BYLINE"
    ],
    "PCC-005": [
        "PCP-001",
        "PCS-005",
        "AUTHOR",
        "EXPLICIT_ARCHIVED_BYLINE"
    ],
    "PCC-006": [
        "PCP-001",
        "PCS-011",
        "ACADEMIC_QUALIFICATION",
        "UNIVERSITY_INDEXED_TEXT"
    ],
    "PCC-007": [
        "PCP-001",
        "PCS-012",
        "WORKSHOP_INSTRUCTOR",
        "UNIVERSITY_INDEXED_TEXT"
    ],
    "PCC-008": [
        "PCP-002",
        "PCS-012",
        "RECORDING_ENGINEER_EDUCATIONAL_PRACTICE",
        "UNIVERSITY_INDEXED_TEXT"
    ],
    "PCC-009": [
        "PCP-003",
        "PCS-012",
        "VISIT_ORGANIZER",
        "UNIVERSITY_INDEXED_TEXT"
    ],
    "PCC-010": [
        "PCP-012",
        "PCS-007",
        "VOICE_PERFORMER",
        "EXPLICIT_ARCHIVED_PROJECT_CREDIT"
    ],
    "PCC-011": [
        "PCP-013",
        "PCS-007",
        "VOICE_PERFORMER",
        "EXPLICIT_ARCHIVED_PROJECT_CREDIT"
    ],
    "PCC-012": [
        "PCP-014",
        "PCS-008",
        "VOICE_PERFORMER",
        "EXPLICIT_ARCHIVED_PROJECT_CREDIT"
    ],
    "PCC-013": [
        "PCP-010",
        "PCS-009",
        "VOICE_PERFORMER",
        "EXPLICIT_ARCHIVED_PROJECT_CREDIT"
    ],
    "PCC-014": [
        "PCP-002",
        "PCS-009",
        "RECORDING_ENGINEER",
        "EXPLICIT_ARCHIVED_PROJECT_CREDIT"
    ],
    "PCC-015": [
        "PCP-011",
        "PCS-009",
        "PROJECT_MANAGER",
        "EXPLICIT_ARCHIVED_PROJECT_CREDIT"
    ],
    "PCC-016": [
        "PCP-008",
        "PCS-010",
        "VOICE_PERFORMER",
        "EXPLICIT_ARCHIVED_PROJECT_CREDIT"
    ],
    "PCC-017": [
        "PCP-002",
        "PCS-010",
        "RECORDING_ENGINEER",
        "EXPLICIT_ARCHIVED_PROJECT_CREDIT"
    ],
    "PCC-018": [
        "PCP-009",
        "PCS-010",
        "PROJECT_MANAGER",
        "EXPLICIT_ARCHIVED_PROJECT_CREDIT"
    ],
    "PCC-019": [
        "PCP-004",
        "PCS-013",
        "RECORDING_ENGINEER",
        "EXPLICIT_OWNED_DESCRIPTION_CREDIT"
    ],
    "PCC-020": [
        "PCP-005",
        "PCS-013",
        "VOICE_PERFORMER",
        "EXPLICIT_OWNED_DESCRIPTION_CREDIT"
    ],
    "PCC-021": [
        "PCP-006",
        "PCS-014",
        "SUBTITLE_CREDIT",
        "EXPLICIT_OWNED_DESCRIPTION_CREDIT"
    ],
    "PCC-022": [
        "PCP-007",
        "PCS-014",
        "VOICE_PERFORMER",
        "EXPLICIT_OWNED_DESCRIPTION_CREDIT"
    ],
    "PCC-023": [
        "PCP-004",
        "PCS-014",
        "RECORDING_ENGINEER",
        "EXPLICIT_OWNED_DESCRIPTION_CREDIT"
    ],
    "PCC-024": [
        "PCP-015",
        "PCS-015",
        "AUTHOR",
        "EXPLICIT_ARCHIVED_BYLINE"
    ],
    "PCC-025": ["PCP-016", "PCS-016", "AUTHOR", "EXPLICIT_ARCHIVED_BYLINE"],
    "PCC-026": ["PCP-017", "PCS-016", "VOICE_PERFORMER", "EXPLICIT_ARCHIVED_PROJECT_CREDIT"],
    "PCC-027": ["PCP-010", "PCS-016", "VOICE_PERFORMER", "EXPLICIT_ARCHIVED_PROJECT_CREDIT"]
}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def index(rows, count, label):
    require(isinstance(rows, list) and len(rows) == count, label + " count")
    result = {}
    for row in rows:
        require(isinstance(row, dict) and isinstance(row.get("id"), str)
                and row["id"] not in result, label + " ID")
        result[row["id"]] = row
    return result


def read(root, rel):
    return json.loads((root / rel).read_text(encoding="utf-8"))


def validate(data, bridge, domains):
    require(data["schema"] == "studio-professional-contribution/1"
            and data["brand"] == "Аудио-Реклама•ru"
            and data["scope"] == "SELECTED_PUBLIC_PROFESSIONAL_CREDITS_KNOWLEDGE_ONLY",
            "identity or scope")
    require(data["policy"] == POLICY, "release or verification boundary")
    require(data["archive"] == {
        "repository": bridge["source_repository"],
        "commit": bridge["source_commit_sha"],
        "bridge": BRIDGE,
    }, "archive revision mismatch")
    people = index(data["persons"], 17, "person")
    sources = index(data["sources"], 16, "source")
    credits = index(data["credits"], 27, "credit")
    require(set(people) == set(EXPECTED_NAMES) and set(sources) == set(EXPECTED_SOURCES)
            and set(credits) == set(EXPECTED_ROLES), "evidence IDs")
    for p in people.values():
        require(set(p) == {"id", "name", "identity_scope", "current_studio_employment",
                           "current_availability", "endorsement_of_new_materials"}
                and p["name"] == EXPECTED_NAMES[p["id"]]
                and p["identity_scope"] == ("OWNER_CONFIRMED_ENTITY_AND_PUBLIC_PROFESSIONAL_SOURCES"
                                            if p["id"] == "PCP-001"
                                            else "NAME_AS_PUBLISHED_NO_BIOGRAPHIC_MERGE")
                and p["current_studio_employment"] == "NOT_ESTABLISHED"
                and p["current_availability"] == "NOT_ESTABLISHED"
                and p["endorsement_of_new_materials"] is False, "person scope")
    posts = {x["post_id"]: x for x in bridge["posts"]}
    for s in sources.values():
        require([s[k] for k in ("kind","url","post_id","read_state")] ==
                EXPECTED_SOURCES[s["id"]], "source identity")
        require(s["live_verified"] is False, "live verification not established")
        if s["kind"] == "PINNED_DZEN_ARTICLE":
            p = posts.get(s["post_id"])
            require(p is not None and p["type"] == "article"
                    and (s["url"],s["source_path"],s["blob_sha"],s["publication_date"]) ==
                    (p["url"],p["archived_markdown_path"],p["archived_blob_sha"],
                     p["publication_date"]), "archive article identity")
        else:
            require(s["post_id"] is None and s["source_path"] is None
                    and s["blob_sha"] is None, "nonarchive source promoted")
    for sid, pid in EXPECTED_SIGNED.items():
        require(sources[sid]["post_id"] == pid, "signed source mismatch")
    known_domains = {d["id"] for d in domains["domains"]}
    for cid, c in credits.items():
        require(set(c) == {"id", "person_id", "source_id", "role", "claim", "locator",
                          "evidence", "domains", "rights_verified",
                          "current_contract_verified", "ready_to_publish"}, "credit fields")
        require([c[k] for k in ("person_id","source_id","role","evidence")] ==
                EXPECTED_ROLES[cid], "credit identity or evidence class")
        require(c["person_id"] in people and c["source_id"] in sources, "source or person reference")
        require(c["rights_verified"] is False and c["current_contract_verified"] is False
                and c["ready_to_publish"] is False, "credit promoted")
        require(all(isinstance(c[k],str) and bool(c[k].strip())
                    for k in ("claim","locator")), "missing claim or locator")
        require(bool(c["domains"]) and set(c["domains"]).issubset(known_domains),
                "domain reference")
    require(credits["PCC-024"]["locator"] ==
            "Markdown line 111 (intro line 79; role and casting context lines 89–110)",
            "new author locator mismatch")
    require(credits["PCC-025"]["locator"] == "Markdown line 79"
            and credits["PCC-026"]["locator"] == "Markdown lines 63–64"
            and credits["PCC-027"]["locator"] == "Markdown lines 67–68",
            "ivr author or credit locator mismatch")
    require("не новый проект" in credits["PCC-027"]["claim"]
            and "не независимое подтверждение" in credits["PCC-027"]["claim"],
            "repeated project credit inflated")
    c = data["indirect_author_candidate"]
    require(c["person_id"] == "PCP-001" and c["target_source_id"] == "PCS-006"
            and set(c["support_source_ids"]) == set(EXPECTED_SIGNED)
            and len(c["support_source_ids"]) == 5
            and c["status"] == "CROSS_REFERENCED_AUTHOR_COLLECTION_NO_DIRECT_BYLINE"
            and c["direct_byline"] is False and c["independent_corroboration"] is False
            and c["ready_to_publish"] is False, "indirect authorship promoted")
    require(not any(c["source_id"] == "PCS-006" for c in credits.values()),
            "unsigned article counted as direct")
    require(data["counts"] == {"persons":17,"sources":16,"explicit_credits":27,
                               "explicit_author_bylines":7,"indirect_author_candidates":1,
                               "project_credit_edges":16}, "counts")
    return people, sources, credits


def packet(data, bridge, domains, person_id):
    people, sources, credits = validate(data, bridge, domains)
    require(person_id in people, "unknown person ID")
    rows = [dict(c, source=sources[c["source_id"]])
            for c in credits.values() if c["person_id"] == person_id]
    candidate = data["indirect_author_candidate"]
    return {"status":"SOURCE_CONTEXT_ONLY","person":people[person_id],"credits":rows,
            "indirect_author_candidate":candidate if candidate["person_id"] == person_id else None,
            "policy":data["policy"],"decision":"NO_AUTOMATIC_PERSON_PROFILE_OR_RELEASE"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--check", action="store_true")
    mode.add_argument("--person")
    args = parser.parse_args()
    try:
        data, bridge, domains = (read(ROOT,p) for p in (LEDGER,BRIDGE,"knowledge/KBN_DOMAINS.v1.json"))
        if args.check:
            validate(data,bridge,domains)
            print("PASS: source-linked professional attribution; no current employment or release.")
        else:
            print(json.dumps(packet(data,bridge,domains,args.person),ensure_ascii=False,indent=2))
        return 0
    except (OSError,ValueError,KeyError,TypeError):
        print("HOLD: invalid or unavailable attribution data")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
