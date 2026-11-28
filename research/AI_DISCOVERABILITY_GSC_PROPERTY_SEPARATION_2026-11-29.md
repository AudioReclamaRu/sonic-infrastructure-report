---
type: audit
date: 2026-11-29
lang: ru
status: source-grounded-free-read-only-gsc-audit-not-ai-answer-baseline
related:
  - ops/ai-discoverability/AGENT_CONTRACT.json
  - ops/ai-discoverability/PUBLISHING_AUTHORITY_2026-11-25.md
  - research/AI_DISCOVERABILITY_TECHNICAL_SEMANTIC_AUDIT_2026-11-19.md
---

# AI Discoverability: GSC property gate и две независимые коммерческие воронки

**Контур:** официальные сайты доступны только для чтения; изменения вносить в GitHub/GitLab. **Статус:** чтение конфигурации OpenSEO и бесплатное чтение Google Search Console; не consumer AI benchmark, не подтверждение индексации или production-релиза.

## P0: не смешивать данные доменов

2026-11-28 (UTC) OpenSEO `list_search_console_sites` и `get_search_console_performance` подтвердили:
- Project Audio+ (`audio.plus`) был **selected** на GSC property `https://www.audio-reclama.ru/` (`siteOwner`), а не на `https://audio.plus/`.
- Свойство `https://audio.plus/` видно подключённому аккаунту, но permission = `siteUnverifiedUser`. Попытка `set_search_console_site` для `https://audio.plus/` завершилась `You don't have verified access to that Search Console property.` Никаких настроек не изменено.
- Вторая, корпоративная OpenSEO property использует правильный корпоративный GSC URL.
- **Следствие:** нельзя использовать метрики корпоративного сайта как baseline поиска Audio+. Текущие GSC-clicks Audio+ = UNKNOWN, не ноль.

В репозитории добавлен `tools/check_gsc_property_binding.py`, проверяющий минимальный локальный манифест (проект, selected site URL, recorded verified permission, факт подтверждённого доступа, время). При несовпадении домена или отсутствии подтверждения инструмент возвращает exit 2. Это offline-проверка качества происхождения данных, **не самостоятельная OAuth-верификация**.

Команда: `python3 tools/check_gsc_property_binding.py manifest.json`

Ожидаемый минимальный JSON для **проверенного** корпоративного аккаунта (дата должна соответствовать времени фактического чтения, не копировать её слепо):

```json
{
  "project_key": "studio",
  "selected_site_url": "https://www.audio-reclama.ru/",
  "permission_level": "siteOwner",
  "owner_verification_confirmed": true,
  "observed_at_utc": "2026-11-28T22:30:00Z"
}
```

**Нельзя** подставлять `owner_verification_confirmed=true` в Audio+ до свежего подтверждения доступа. Когда в GSC появится проверенный доступ к `https://audio.plus/`, повторно привязать **только** OpenSEO Audio+ к этому свойству и проверить итоговый `siteUrl` каждого запроса.

## P1: проверяемая поисковая возможность корпоративного сайта

Источник: первое лицо, GSC `type=web`, `dataState=final`, период **2026-10-29—2026-11-25**, свойства `https://www.audio-reclama.ru/`. Это Google organic, не AI-ответы и не квалифицированные обращения.

- Страница аудиокниг `/audio/sozdanie-audioknig.html`: 31 клик по возвращённым **14 query rows**; в том числе `озвучка книги цена` — 20 показов / 5 кликов / средняя позиция 11.3; `сколько стоит озвучка аудиокниги` — 22 / 5 / 18.8; `заказать озвучку книги` — 24 / 4 / 18.9. Предпочтение: существующий FAQ о факторах расчёта, а не несуществующий фиксированный тариф.
- IVR `/audio/golosovoe-privetstvie-menu-ivr.html`: `запись ivr` — 25 показов / 1 клик / позиция 42.4, `записать голосовое меню для АТС` — 22 / 0 / 41.5. Предпочтение: вопрос→корректный бриф→пример→запись голосовых файлов. Не обещать настройку PBX автоматически.
- Радиоролики `/audio/radioroliki-zakaz.html`: `заказать аудиоролик` — 12 показов / 0 кликов / позиция 6.5; `аудиореклама заказать` — 7 / 0 / 5.9. Предпочтение: проверить сниппет, формулировку задачи и прозрачный маршрут заказа. Не смешивать с отдельными условиями Audio+.
- Видео `/audio/ozvuchka-video.html`: `озвучка ролика стоимость` — 13 показов / 2 клика / позиция 53.5; `озвучка видеороликов цена` — 3 / 0 / 19.7. Выборочно уточнить факторы стоимости без выдуманного прайса.

Примечание: `query rows` — возвращённые GSC строки, не полный спрос и не уникальные пользователи. Малые выборки не позволяют доказать изменение позиций или CTR.

## P1: источники и публикация — что проверить прежде нового контента

- На официальном сайте ранее зафиксирована неполная `/en/`-сетка в sitemap, несовпадение имени Organization в JSON-LD и слабый англоязычный путь от услуги к кейсу и брифу. Проверить по актуальному production; снимок от 2026-11-19 — не текущее доказательство.
- `audio.plus`: MR !1 содержит proposed sitemap + robots + llms, MR !3 — Google ownership file, оба **source-only**. Они не доказывают, что файлы опубликованы на живом приложении.
- Корпоративный сайт: многочисленные source-only MR по Service/Person JSON-LD и реальным buyer FAQ. До новых страниц провести пересечения изменений и интеграционные проверки. Не переносить цены, права и покупательские ограничения Audio+ на корпоративный проект.
- GitHub `sonic-infrastructure-report` остаётся экспертной базой знания. Её `llms.txt` и JSON-LD — assets репозитория, не автоматический deploy на официальные домены. Ни один файл `llms.txt` сам по себе не гарантирует присутствия в AI-ответах.

## Измерительный шлюз

1. Разделять Search Console web clicks, AI answer mentions, own-domain citations, referral, заявки и платёж.
2. OpenSEO AI trackers для обоих проектов **unconfigured** на момент чтения; нет runId или нейтрального baseline. Не вычислять доли упоминаний и «рост цитирования» из пустоты.
3. RU-first benchmark требует подтверждённую региональную точку наблюдения и допустимый канал, до этого `NOT_TESTED/BLOCKED`, не 0.
4. Никаких платных checks/model APIs/расписаний, email outreach, CMS, robots или site deployments. Следующий шаг с наибольшим эффектом: исправить права GSC Audio+, привязать подтверждённое свойство и выполнить post-release crawl после отдельного выпуска сайт-инженером.

**Проверка кода:** `python3 -m unittest -v tools/tests/test_check_gsc_property_binding.py` (9 локальных тестов пройдены в изолированной среде перед PR; после коммита повторить в CI). 
