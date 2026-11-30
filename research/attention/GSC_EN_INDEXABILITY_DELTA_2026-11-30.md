---
type: research_report
date: 2026-11-30
lang: ru
status: stored_index_observation_not_live_test
related: [research/AI_DISCOVERABILITY_EN_INDEXABILITY_P0_EXECUTION_BRIEF_2026-11-21.md, research/attention/STUDIO_CRAWL_SOURCE_AUDIT_2026-11-30.v1.json]
---
# Международная видимость: повторная проверка шести EN URL

**Источник:** Google Search Console, 30.11.2026, чтение через OpenSEO. Это сохранённый результат обхода, не live-тест. [Ранее 21.11](../../research/AI_DISCOVERABILITY_EN_INDEXABILITY_P0_EXECUTION_BRIEF_2026-11-21.md) были зафиксированы проблемы английского входа. Сейчас состояние двух ранее проверенных URL улучшилось; одновременно установлены две блокировки на других кейсах.

| URL | Сохранённое состояние | Последний обход | В sitemap проверенного исходника |
|---|---|---|---|
| [/en/](https://www.audio-reclama.ru/en/) | Submitted and indexed | 2026-11-26T20:07:39Z | да |
| [/en/project/abbyy.html](https://www.audio-reclama.ru/en/project/abbyy.html) | Blocked by robots.txt | 2026-11-23T12:54:28Z | нет |
| [/en/project/braun.html](https://www.audio-reclama.ru/en/project/braun.html) | Blocked by robots.txt | 2026-11-24T07:48:37Z | нет |
| [/en/project/vnukovo.html](https://www.audio-reclama.ru/en/project/vnukovo.html) | Submitted and indexed | 2026-11-29T03:01:33Z | нет |
| [/en/project/renessans-credit.html](https://www.audio-reclama.ru/en/project/renessans-credit.html) | URL is unknown to Google | нет данных | нет |
| [/en/online-zakaz.html](https://www.audio-reclama.ru/en/online-zakaz.html) | URL is unknown to Google | нет данных | нет |

Главная EN и Vnukovo теперь индексируются; ABBYY и Braun были заблокированы robots.txt при обходах 23 и 24 ноября. Ренессанс Кредит и английская форма заказа неизвестны Google. Это не доказательство, что два последних адреса возвращают 404. Публичный robots.txt недоступен через используемый web reader.

**Противоречие исходника и наблюдения:** [аудит исходника](STUDIO_CRAWL_SOURCE_AUDIT_2026-11-30.v1.json) для MR !167 `9d303e94fbc5bc8ac70e0e45e46f6cb74afc52c9` не обнаружил блокировку перечисленных маршрутов в принятой модели robots. В sitemap из 874 URL присутствует только /en/ среди английских путей. Даже уже индексируемый Vnukovo отсутствует в этом исходном sitemap. Отсутствие в sitemap не означает деиндексацию. Повторно проверен MR !167: draft=true, pipeline=failed; совпадение HEAD с проверенным исходником: true.

## Измеренный поисковый след

27.08–27.11.2026, final, Google web, page contains /en/, без фильтра страны:

| URL | Показы | Клики | Ср. позиция |
|---|---:|---:|---:|
| [Страница](https://www.audio-reclama.ru/en/) | 29 | 0 | 21.6 |
| [Страница](https://www.audio-reclama.ru/en/diktoryi/) | 1 | 0 | 4 |

Две возвращённые строки: 30 показов и ноль кликов; это не размер англоязычного рынка, не язык запроса, не результат AI-выдачи и не отсутствие всех международных клиентов. /en/diktoryi/ не входил в шесть инспекций.

## Критерии закрытия

1. Read actual HTTP and robots by applicable crawler; compare live bytes and deployment generation with pinned source. Cached GSC status alone cannot establish current rules.
2. Verify intended public English case and buyer URLs, final HTTP 200, canonical, HTML language, index permissions and links. Retain only verified canonical/indexable paths in sitemap, and reciprocal hreflang for true counterparts.
3. Full studio regression including original audio, forms and external comparator before release. Do not deploy from knowledge branch.
4. After authorized release compare saved Google inspection states after actual recrawl and matched organic windows. Unknown URLs may be missing, redirected, or unobserved; resolve individually.
5. Measure English lead route and neutral AI answers separately. No paid runs or requests for indexing performed.

[Машинная версия](GSC_EN_INDEXABILITY_DELTA_2026-11-30.v1.json). Сайт не изменён. **HOLD**.
