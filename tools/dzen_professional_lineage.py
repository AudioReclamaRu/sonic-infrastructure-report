#!/usr/bin/env python3
"""Read-only retrieval of editorial observations, not scientific evidence."""
from __future__ import annotations

import argparse
import json
from pathlib import Path, PurePosixPath

ROOT = Path(__file__).resolve().parents[1]
LEDGER = "knowledge/DZEN_PROFESSIONAL_METHOD_LINEAGE.v1.json"
BRIDGE = "knowledge/DZEN_20261126_V2_SOURCE_BRIDGE.v1.json"
ROUTER = "knowledge/AGENT_136_QUESTION_ANSWER_ROUTER.v1.json"
DOMAINS = "knowledge/KBN_DOMAINS.v1.json"
FILES = (LEDGER, BRIDGE, ROUTER, DOMAINS)
SOURCE_REPO = "AudioReclamaRu/prime-lad-planetary-digital-twin"
SOURCE_COMMIT = "730d9616a62719ad6ca23fb84e21bb9cc9cb3ba8"
EXPECTED = ["W3VT4vGrfQCpt1LG","WoKxfiVtXMflp4Vm","WoLV0qgV8STgUf3W","WoLTCoyL42ijbsGW","WoLLiKhnMWD3x4nn","WoLL01eQaoZ9_k7f","XaAqLPc9nXn4_pwk","WoK4f3fQ5n7NVsk8","WoK5whqoDEhZTADj","W8mjbAqmMQCutQQm","WoLPE51cswAs1c5P","WoK5gf2WsWpW3qgz","WoK6jhaKke-vlT7k","WoK4M3mIXmOZ0Ihe","WoLOsOhqnrVPGeA-","WoLPU6hnMbB0bsoZ","WoK3BuhqntsJV8b9","WoKlsxqoDEhZS__L","Wrj4XkvxYTasbZn0","aeVAVdnrCGJ4MFTE","WoK5DahnMWD3x4i2","WoK3kFeQakVsJYVg","WoK7NHmdnYmSCV9I","WoK2m4MJBYw7EupE","WoKqnKgV8XRckSIA","WoKw0hqoDEhZTABn","WoLM3EvxYeZjHgj8","WoLUy_Axc_DnPTsE","WoKvk2EEkytXKsf2","WoLOOZtAPJWC3bp1","WoLWP3mdnUGOzLT5"]

# Historical health and perception claims must not lose their reviewed boundary.
REVIEWED_SAFETY_LIMITS = {
    "EDK-039": "Не выдавать указанные в статье уровни фонового шума за измерения всех объектов. Не обещать нулевую ошибку, гарантированную разборчивость или подтверждённое внедрение PA, IoT и приложений.",
    "EDK-040": "Не заявлять существующий CI/CD, эксплуатацию чужой системы, гарантированный откат или масштабируемость без журналов испытаний и договора. Концепция не является доказательством производственного внедрения.",
    "EDK-046": "Не обобщать значения цветов и жестов на целые страны или народы; исторические примеры и правовые требования не проверены. Не заявлять, что права на исходник или все необходимые разрешения получены.",
    "EDK-053": "Не считать формулу два слова в секунду универсальным нормативом. Не обещать, что звук всегда вторичен относительно изображения или что любая правка автоматически улучшит восприятие.",
    "EDK-055": "Не переносить заявление об отсутствии технических требований на реальные АТС. Не считать одного диктора обязательным, не применять гендерные стереотипы и не обещать работающий маршрут только по записи.",
    "EDK-056": "Не выдавать правильно названные файлы за успешное развёртывание IVR. Не обещать формат, конфигурацию, отсутствие ошибок или интеграцию без проверки на конкретной системе.",
    "EDK-061": "Не переносить старые проценты роста продаж и оценки охвата как подтверждённые эффекты. Не считать невозможность выключить сообщение преимуществом, а развлечения гарантией отсутствия раздражения.",
    "EDK-062": "Не устанавливать универсальный запрет на эффекты, единый уровень звука или гарантированный результат без обследования помещения. Историческая публикация не содержит измерений конкретного объекта.",
    "EDK-034": "Не выводить из высоты голоса честность, надёжность, привлекательность или покупательское поведение. Не использовать гендерные, возрастные и отраслевые стереотипы как обязательные правила кастинга либо обещать подсознательное управление.",
    "EDK-036": "Не обещать изменение голоса за заданный срок, универсальный рост уверенности или медицинский эффект. Не назначать режим упражнений и не превращать бытовые советы статьи в лечение или профилактику заболеваний.",
    "EDK-037": "Не предписывать исключительно один тип дыхания, не считать длительность выдоха критерием профессионализма. Архив не подтверждает медицинскую безопасность или эффективность упражнений. Не воспроизводить упражнения с форсированным дыханием, напряжением, болью или дискомфортом.",
    "EDK-038": "Блокировать перенос медицинских обещаний, представлений о влиянии отдельных звуков на органы, профилактике инфекций и опасных упражнений. Не назначать задержку дыхания, максимальную громкость, принудительное удлинение фразы или физическое воздействие. Исторический источник не является медицинским протоколом.",
}

POLICY = {
    "original_text_copied": False, "editor_dashboard_metrics_copied": False,
    "live_dzen_verified": False, "independent_expert_review": False,
    "experiment_executed": False, "rights_for_republication_verified": False,
    "website_release": "HOLD", "automatic_client_reply_permitted": False,
}
UNIT_FIELDS = {"id", "source_locator", "editorial_observation", "proposed_production_check",
               "cq_ids", "domain_ids", "method_asset", "prohibited_transfer", "source_kind",
               "method_status", "independent_evidence", "site_publication"}
ARTICLE_FIELDS = {"post_id", "topic", "title", "source_url", "source_date",
                  "archived_markdown_path", "archived_blob_sha", "text_review",
                  "live_comparison", "attribution", "units"}


def load(root=ROOT):
    return [json.loads((root / p).read_text(encoding="utf-8")) for p in FILES]


def require(condition, message):
    if not condition:
        raise ValueError(message)


def index(rows, field):
    require(isinstance(rows, list) and all(isinstance(r, dict) for r in rows),
            "invalid source rows")
    result = {r[field]: r for r in rows}
    require(len(result) == len(rows), "duplicate source identity")
    return result


def safe_asset(root, value):
    if not isinstance(value, str) or not value or "\\" in value:
        return False
    p = PurePosixPath(value)
    return (not p.is_absolute() and ".." not in p.parts
            and (root / value).is_file()
            and (root / value).resolve().is_relative_to(root.resolve()))


def validate(data, bridge, router, domains, root=ROOT):
    require(data.get("schema") == "studio-kb/dzen-professional-method-lineage/1"
            and data.get("brand") == "Аудио-Реклама•ru"
            and data.get("scope") == "knowledge_only"
            and data.get("source_bridge") == BRIDGE
            and data.get("status") == "SELECTED_ARTICLE_BODIES_REVIEWED_EDITORIAL_NOT_PRIMARY_SCIENCE"
            and data.get("policy") == POLICY, "unsafe editorial release contract")
    require(data.get("source_repository") == bridge.get("source_repository") == SOURCE_REPO
            and data.get("source_commit") == bridge.get("source_commit_sha") == SOURCE_COMMIT,
            "immutable archive origin changed")
    source = index(bridge["posts"], "post_id")
    cq = index(router["routes"], "query_id")
    dm = index(domains["domains"], "id")
    require(len(cq) == 136 and set(cq) == {f"CQ-{i:03d}" for i in range(1, 137)},
            "canonical CQ set changed")
    articles = index(data["articles"], "post_id")
    require(list(articles) == EXPECTED, "selected article identity or order changed")
    all_ids, all_cqs = [], set()
    for pid, row in articles.items():
        src = source[pid]
        require(set(row) == ARTICLE_FIELDS and src["type"] == "article"
                and src["text_scope"] == "article_body", "invalid article scope")
        require(row["title"] == src["title_normalized"].strip()
                and row["source_url"] == src["url"]
                and row["source_date"] == src["publication_date"]
                and row["archived_markdown_path"] == src["archived_markdown_path"]
                and row["archived_blob_sha"] == src["archived_blob_sha"],
                "source locator drift: " + pid)
        require(row["text_review"] == "ARCHIVED_BODY_AND_END_INSPECTED"
                and row["live_comparison"] == "NOT_EXECUTED"
                and row["attribution"] == "CHANNEL_ARCHIVE_NOT_PERSONAL_BYLINE_VERIFIED",
                "article evidence falsely promoted")
        require(isinstance(row["topic"], str) and row["topic"].strip()
                and isinstance(row["units"], list) and len(row["units"]) == 2,
                "article units incomplete")
        for u in row["units"]:
            require(isinstance(u, dict) and set(u) == UNIT_FIELDS, "unit fields changed")
            all_ids.append(u["id"])
            if u["id"] in REVIEWED_SAFETY_LIMITS:
                require(u["prohibited_transfer"] == REVIEWED_SAFETY_LIMITS[u["id"]],
                        "reviewed safety boundary changed")
            require(u["source_kind"] == "HISTORICAL_EDITORIAL"
                    and u["method_status"] == "PROPOSED_NOT_EXECUTED"
                    and u["independent_evidence"] == "NOT_ESTABLISHED_BY_ARTICLE"
                    and u["site_publication"] == "NOT_AUTHORIZED", "unit evidence falsely promoted")
            require(all(isinstance(u[k], str) and len(u[k].strip()) >= 12 for k in
                        ("source_locator", "editorial_observation", "proposed_production_check",
                         "prohibited_transfer")), "missing observation, check or limitation")
            for key, available in (("cq_ids", cq), ("domain_ids", dm)):
                values = u[key]
                require(isinstance(values, list) and bool(values)
                        and len(set(values)) == len(values)
                        and all(x in available for x in values), "unknown or duplicate " + key)
            require(safe_asset(root, u["method_asset"]), "missing or unsafe method asset")
            all_cqs.update(u["cq_ids"])
    require(all_ids == [f"EDK-{i:03d}" for i in range(1, 63)], "unit IDs not exact")
    require(data["counts"] == {
        "archive_articles": bridge["markdown_article_count"],
        "archive_videos_without_transcripts": bridge["metadata_only_video_count"],
        "archive_shorts_without_transcripts": bridge["metadata_only_short_count"],
        "articles_reviewed_in_this_pack": len(articles),
        "knowledge_units": len(all_ids), "distinct_cq_ids": len(all_cqs),
    }, "count or scope inflation")
    return len(articles), len(all_ids), len(all_cqs)


def retrieve(data, bridge, router, domains, *, cq=None, domain=None, article=None, root=ROOT):
    validate(data, bridge, router, domains, root)
    require(sum(v is not None for v in (cq, domain, article)) == 1, "one exact selector required")
    if cq is not None:
        require(cq in index(router["routes"], "query_id"), "unknown CQ")
    if domain is not None:
        require(domain in index(domains["domains"], "id"), "unknown domain")
    if article is not None:
        require(article in index(bridge["posts"], "post_id"), "unknown archive post")
    matches = []
    for row in data["articles"]:
        for unit in row["units"]:
            if not ((cq is not None and cq in unit["cq_ids"])
                    or (domain is not None and domain in unit["domain_ids"])
                    or (article is not None and article == row["post_id"])):
                continue
            matches.append({
                "post_id": row["post_id"], "title": row["title"], "source_date": row["source_date"],
                "source_url": row["source_url"], "source_blob": row["archived_blob_sha"],
                "pinned_source_url": f"https://github.com/{SOURCE_REPO}/blob/{SOURCE_COMMIT}/{row['archived_markdown_path']}",
                "text_review": row["text_review"], "attribution": row["attribution"],
                "live_comparison": row["live_comparison"], "unit": unit,
            })
    return {"status": "EDITORIAL_CONTEXT_ONLY" if matches else "NO_LINK_IN_THIS_PACK",
            "policy": dict(POLICY), "matches": matches}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--check", action="store_true")
    mode.add_argument("--cq")
    mode.add_argument("--domain")
    mode.add_argument("--article")
    args = parser.parse_args()
    try:
        data = load()
        if args.check:
            n, m, q = validate(*data)
            result = {"status": "PASS_STRUCTURE_ONLY", "articles": n, "units": m,
                      "linked_cqs": q, "policy": dict(POLICY)}
        else:
            result = retrieve(*data, cq=args.cq, domain=args.domain, article=args.article)
        print(json.dumps(result, indent=2, ensure_ascii=False))
        return 0
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as exc:
        print("FAIL: " + str(exc))
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
