---
type: research_report
date: 2026-11-30
lang: ru
status: partial_verified_search_attention_not_ai_visibility
related: [AGENTS.md, FACT-METHOD.md, research/attention/GSC_ATTENTION_SNAPSHOT_2026-11-30.json, research/attention/ATTENTION_PRIORITY_QUEUE_2026-11-30.json, knowledge/AGENT_136_COMPETENCE_CROSSWALK.v1.json]
---
# ALL GREEN внимания — что измерено, что ещё не доказано

**Студия:** Аудио-Реклама•ru. **Официальный сайт:** https://www.audio-reclama.ru.

**Срез:** Google Search Console через подключённый Windsor.ai, свойство `https://www.audio-reclama.ru/`, **1–25 ноября 2026**. Данные не являются AI-цитатами, посещениями уникальных людей или заказами.

## Проверенная базовая линия

| Страница | Клики | Показы | CTR | Позиция |
|---|---:|---:|---:|---:|
| [FILM-EDITORIAL](https://www.audio-reclama.ru/blog/top-8-studiy-ozvuchivaniya-filmov-i-serialov-18.html) | 362 | 22 649 | 1.60% | 5.42 |
| [VIDEO-HOWTO](https://www.audio-reclama.ru/blog/kak-ozvuchit-videorolik-sovety-dlya-novichkov.html) | 83 | 3 712 | 2.24% | 5.53 |
| [EN-VOICES](https://www.audio-reclama.ru/diktoryi/filter/language-english/) | 57 | 564 | 10.11% | 4.70 |
| [CHRONOMER](https://www.audio-reclama.ru/chronomer-stranitcemer.html) | 14 | 12 309 | 0.11% | 8.10 |
| [AUDIOBOOK](https://www.audio-reclama.ru/audio/sozdanie-audioknig.html) | 31 | 216 | 14.35% | 19.69 |
| [FAMOUS-VOICE](https://www.audio-reclama.ru/diktoryi/muzhskie-diktor-golosa/russian-diktor-sergey-chonishvili.html) | 83 | 9 621 | 0.86% | 9.17 |
| [STUDIO-CATALOG](https://www.audio-reclama.ru/diktoryi/) | 58 | 1 925 | 3.01% | 9.66 |
| [STUDIO-HOME](https://www.audio-reclama.ru/) | 21 | 426 | 4.93% | 6.85 |

В составе полученной выборки **604 page rows: 1787 кликов и 137557 показов**; **2895 query rows: 540 кликов и 62333 показа**. **Складывать два набора или делить query clicks на page impressions нельзя.** Google может скрывать части запросов; страницы с `#1`–`#6` показываются как отдельные строки URL, а не как дополнительные уникальные посетители.

## Реальные вопросы, по которым ищут

| Запрос | Показы | Клики | Позиция | Интерпретация |
|---|---:|---:|---:|---|
| хрономер | 10 076 | 7 | 8.13 | `UTILITY_INFO` |
| озвучка фильмов | 4 754 | 24 | 6.84 | `INDUSTRY_AND_ENTERTAINMENT` |
| диктор по английскому языку | 114 | 15 | 1.90 | `LANGUAGE_VOICE_MIXED` |
| как озвучивать видео | 73 | 13 | 1.85 | `INDUSTRY_EDUCATION` |
| как озвучить видео | 215 | 8 | 1.96 | `INDUSTRY_EDUCATION` |
| студии озвучки | 75 | 7 | 2.49 | `COMPARATIVE_DISCOVERY` |
| озвучка книги цена | 19 | 5 | 11.53 | `BUYER_INTENT_POSSIBLE` |
| сергей чонишвили | 3 927 | 13 | 10.61 | `PERSON_DISCOVERY_NOT_BOOKING` |
| юрий брежнев | 2 523 | 0 | 1.21 | `PERSON_DISCOVERY_NOT_BOOKING` |

## Ключевой вывод: проблема не в отсутствии материала

Реально востребованы **практический справочник «Как озвучить видео»**, **исторический обзор студий озвучивания**, **каталог английских голосов** и **хрономер**. Не надо уничтожать их самостоятельную ценность ради агрессивных продаж. Нужно последовательно пояснять компетенцию и давать **одну естественную тематическую связь** с соответствующим профессиональным материалом.

Хрономер содержит ложное универсальное утверждение, что эвристика «2 слова/сек» никогда не ошибается. На непроизводственной ветке GitLab подготовлен **точечный source-only патч**, сохраняющий оформление и вычислительный JS:
[Studio Attention P0 — MR !174](https://gitlab.com/audioreclama/audio-reclama-ru-site/-/merge_requests/174). Внутри пояснено, что расчёт приблизительный; при переводе нужен контроль фактического spoken duration и дана одна ссылка на существующую страницу [переводчиков](https://www.audio-reclama.ru/perevodchiki/). **Не заявлять рост CTR до его измерения**.

## Реальная матрица допуска внимания

| Гейт | Текущее состояние | Почему |
|---|---|---|
| `A1` Document organic attention baseline on canonical property and window | `PASS_SOURCE_SNAPSHOT` | Этот этап относится к документарному реестру |
| `A2` Preserve all proven studio knowledge and exact case/route boundaries | `PASS_GITHUB_TECHNICAL` | Этот этап относится к документарному реестру |
| `A3` Verify and approve candidate source changes by scoped PHP and functional tests | `BLOCKED_CI_AND_FULL_SITE_REGRESSION` | GitLab MR !174 не имеет pipeline: попытка запуска вернула `Missing CI config file` |
| `A4` Promote combined studio release only after external comparator and fully working original audio | `HOLD_NOT_PERFORMED` | Полный регресс студии, оригинальный звук и внешний компаратор не выполнены |
| `A5` Neutral AI mentions and owned-page citations measured by actual engines and country | `NOT_MEASURED_NO_TRACKER` | OpenSEO tracker не настроен, а дефолт США/en не репрезентативен для российского поиска |
| `A6` Compare equivalent post-release organic periods and test attribution | `NOT_YET_DEPLOYED_OR_ELAPSED` | Патч не опубликован и после-периода пока нет |
| `A7` Confirm independent media/legal rights, author review and third-party citation accuracy | `OPEN_PARTIAL_EVIDENCE` | Проверка прав и независимых источников по конкретному claim |
| `A8` Measure qualified visitors and outcomes separately from entertainment queries | `ANALYTICS_GAP` | GA4 Windsor вернул 0 строк, которые нельзя назвать отсутствием посещений |

## Как правильно двигаться к настоящему all green

**Очередь A — гигиена и доступ.** Разрешать P0 ошибки формулировок и AI-readability без выдуманных заявлений. Проверять robots/canonical/llms и фактическую доступность HTML после отдельного релиза. Никаких самовольных live изменений.

**Очередь B — отраслевая известность.** Сохранять экспертные материалы, в частности исторический Top-8 и словарь профессиональных терминов; связывать их с переводом, дикторской режиссурой, мультимодальным таймингом и реальными кейсами [Braun, ABBYY, Внуково, РЖД и двуязычным IVR](../../knowledge/TRANSLATION_LOCALIZATION_CASEBOOK_2026-11-30.md).

**Очередь C — оценка AI-цитирования.** Сначала валидная нейтральная русская выборка `страна × локаль × engine × consumer UI/API × intent`. OpenSEO у студии **не имеет настроенного AI tracker**; нельзя объявить ни 0% упоминаний, ни 100% охвата. **Платные ответы и расписания не запускать** без явного бюджетного разрешения.

**Очередь D — результаты.** После контролируемого продакшен-допуска сравнивать одинаковые независимые поисковые окна, учитывая сезонность, search appearance, интент и изменения SERP. Клики, упоминания, покупки и влияние на отрасль — четыре разных типа результата.

## Чего делать нельзя

- Подменять высокий охват по «озвучке фильмов» доказательством B2B-конверсий или прав на чужой видеоконтент.
- Объявлять запрос «хрономер» конверсионным, а CTR 0,11% — единоличной виной исходника сайта: название, SERP и инструментальная цель могут объяснять выбор пользователя.
- Использовать нулевые строки GA4 в качестве нулевого трафика.
- Приписывать платным AI-трекерам измерения, которых не было; считать поисковые клики Google упоминаниями ChatGPT.
- Объединять overlapping 27.08–27.11 и 1–25.11 снимки как независимые периоды.
- Деплоить черновой MR !174 или общий MR !167 без полного функционального регресса и внешнего компаратора.

**Машиночитаемые доказательства:** [срез](GSC_NOVEMBER_2026_AND_AI_READINESS.v1.json); [длинная история](GSC_ATTENTION_SNAPSHOT_2026-11-30.json); [связи с реальной экспертизой](ATTENTION_TO_EXPERTISE_BRIDGES.v1.json).

**Вердикт:** базовая линия органического внимания — **доказана**, возможность воспроизводимого улучшения — **подготовлена**, всеобъемлющая известность и рекомендации агентов — **не измерены**, website production — **HOLD**.
