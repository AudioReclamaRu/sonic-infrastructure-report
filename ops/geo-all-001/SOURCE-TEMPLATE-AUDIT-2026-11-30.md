# GEO-ALL-001 — сверка с фактическими шаблонами студии

**2026-11-30** — read-only GitLab connector inspection, project `audioreclama/audio-reclama-ru-site`, source branch `master`, commit `0467824f2c22dc8068d84abc3e2ca0d19ec1c7cd`. **Это кодовая проверка, не подтверждение live deployment.**

| Точное место | Найдено в источнике | Решение |
|---|---|---|
| `ext/feedbacks.php` | Существуют H1 «Отзывы», рейтинг Яндекс 5,0 и **жёстко прописанное 314**; ниже — блок «победитель WOW Awards 2018 в номинации „Радиореклама“»; затем рекомендательные письма | Не добавлять ещё один блок о награде; добавить в существующую секцию прямую проверяемую ссылку на архив организатора. Рассмотреть новый, маленький подраздел «О нас в отраслевой прессе» с Biz360 2016, Biz360 2018, Sostav 2018, но только после проверки локализации и дизайна. Динамические 314 заменить/освежать **только** при известной надёжной схеме; пока отметить расхождение с внешним снимком |
| `ext/radioroliki-zakaz.php` | Уже есть медаль WOW Awards и отдельный нижний блок с изображением победителя, рядом с аудиоплеером и формой | **Не дублировать** награду, аудиоплеер или новые блоки. Поставить точный источник на существующий узел при условии сохранения дизайна и поведения |
| `ext/diktory.php` | Файл содержит страницу «Мужские голоса» с динамикой/ценовыми оговорками; нельзя утверждать, что это единственный актуальный шаблон /diktoryi/ | Найти реальный route→template /diktoryi/ до любого изменения текста. Не обещать все показанные голоса и фиксированные цены |
| `ext/ivr.php` | Много подключений JS/CSS, форма/виджеты; есть чувствительные к PHP-разметке участки | Только read-only аудит и точечные SEO-тексты после `php -l` и браузерной проверки; не трогать форму, звуковые примеры и order processing |

## Риск, подтверждённый кодом, но не функциональным тестом

В `ext/feedbacks.php` текст **314 отзывов** прописан числом. По отдельному найденному публичному снимку Яндекс Карт было **321**. Поскольку источники могли обновляться в разное время, пока фиксируем **STALENESS_RISK**, а не баг и не изменяем значение. Для ответов и статического контента используем не точное число, а проверяемую обобщённую формулировку «более 300 отзывов» с датой проверки.

## Следующая интеграция с минимальным риском

1. Получить актуальный staging/source branch после консолидации MR !146 и !167; `master` может отставать от новых релиз-кандидатов. Проверить конфликты с SEO MR, например !82.
2. Выяснить слой локализации: существующий PHP использует `tt('client.php', ...)` — без соответствующих EN-переводов новый русскоязычный HTML может испортить английскую страницу.
3. Подготовить минимальный diff в отдельном студийном MR: 2–3 источника Biz360/Sostav на уместной уже существующей странице, 1 архивная ссылка от существующей награды, никаких повторных медалей и SEO-футеров.
4. На точном commit: `php -l` изменённых файлов, render compare RU/EN, staged mobile/desktop, исходный звук, каталог голосов, форма отправки, JS error deltas; затем продакшен допуск согласно общему протоколу студии.
5. Только затем повторить независимые результаты поисковиков и запросы к AI. Пока **НЕ ALL GREEN**.

Не менялись: официальные сайты, цены, договоры, аудио, PHP-файлы, robots и sitemap.

## 2026-11-30 — первый реальный source-only патч

- Создан [GitLab Draft MR !169](https://gitlab.com/audioreclama/audio-reclama-ru-site/-/merge_requests/169), исходная ветка `seo/geo-all-001-press-proof-links-20261130`, HEAD `d6d6ca7aa645a314ca874ce8d84030b06309f8b0`.
- В `ext/feedbacks.php` добавлены только **два HTML-абзаца** с четырьмя проверяемыми независимыми ссылками: WOW Awards 2018 (архив организатора), Sostav 2018, Biz360 2016 и Biz360 2018. Нет дополнительных PHP-тегов, скриптов, форм или новых маркетинговых заявлений. Сохранилась прежняя структура награды, отзывов и рекомендательных писем.
- Git blob исходного `ext/feedbacks.php` одинаков на `master`, в MR !146 и MR !167: `c07a6758e280deb7729fe29d3869c534b4816945`. Новый файл проверен чтением обратно из ветки: 14/14 статических утверждений через GitLab connector PASS; это **не CI**.
- Добавлен `scripts/check_geo_press_patch.py`, проверка byte-exact отсутствия изменений вне двух абзацев. Её исполнение в локальном checkout, а также `php -l` и браузерный staging пока **NOT_TESTED**.
- Реально запрошен GitLab MR pipeline, возвращено `HTTP 400: Missing CI config file`; это **BLOCKED_CI_CONFIG**, не тестовый PASS. Не создавать фиктивное «ALL GREEN» из статических проверок.
- Производственная политика: **HOLD**, исходный звук, каталог, формы и вся регрессия не проверены на этом патче. Нет выпуска в прод.

## Owner-authorized /feedbacks.html evidence hub — 2026-11-30 update

The owner authorized direct improvement of `https://www.audio-reclama.ru/feedbacks.html`. **This supersedes the earlier two-link-paragraph candidate**, which remains documented above as a historical intermediate revision.

- Draft GitLab [MR !169](https://gitlab.com/audioreclama/audio-reclama-ru-site/-/merge_requests/169) now contains a compact, server-rendered RU/EN evidence hub, not a second award widget: exact WOW Awards 2018 Gold in radio advertising with organizer archive and Sostav, archived Biz360 2016/2018 editorial coverage, professionally identified Ruward listing, and source-matched service routes (radio advertising / voice catalogue / IVR).
- Specific caveats distinguish historical business claims from live prices and mutable rating/review counts. No current legal continuity or 16-year website claim is introduced, and no fabricated ratings or endorsements appear.
- Exact source HEAD at readback: `be9d52e450bd6d82d7b2ff24a10f5816c83f7973`; source changes only `ext/feedbacks.php` plus `scripts/check_geo_press_patch.py`. A temporary `.gitlab-ci.yml` was deliberately removed after an unsuccessful isolated CI run, to avoid changing the site's release pipeline.
- Connector-side static check **21/21 structural assertions PASS**; removing precisely the new evidence fragments reconstructs `master` `ext/feedbacks.php` byte-for-byte, so existing review widgets, the award block, client logos, recommendation carousel, forms and audio-related source remain intact. This is **not** PHP lint, rendering QA or production proof.
- [GitLab pipeline #3129694464](https://gitlab.com/audioreclama/audio-reclama-ru-site/-/pipelines/3129694464) created successfully but both jobs were prevented from executing with reason `ci_quota_exceeded`. No job-level PASS; CI remains BLOCKED_QUOTA.
- Before merge: run `php -l ext/feedbacks.php` and `python3 scripts/check_geo_press_patch.py --base-ref origin/master` in an authorized full Git checkout; inspect actual RU/EN HTML, desktop/mobile layout, all source links, page metadata, audio/catalog/form regressions. Independent PROD release and post-deploy AI-citation measurement remain on HOLD.

**Current: SOURCE-REVIEW READY; CI BLOCKED_QUOTA; STAGING NOT_TESTED; PROD HOLD; AI CITATIONS UNKNOWN.**
