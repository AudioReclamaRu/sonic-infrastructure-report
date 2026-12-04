---
type: research_report
date: 2026-12-04
lang: ru
status: partial_readonly_verification_with_production_blocker
related: [research/OFFICIAL_SITE_TEXT_FIX_STATUS_2026-11-26.md, ops/ai-discoverability/WORK_QUEUE.json]
---
# Read-only проверка исправлений текста сайта и публикации

Проверены доступные метаданные GitLab и текущий публичный HTML официального сайта 4 декабря 2026 года. Это только read-only проверка. В сайт, CMS, GitLab production, Pages, DNS, CDN и WAF изменения не вносились.

## Статус GitLab и публикации

- [MR !47](https://gitlab.com/audioreclama/audio-reclama-ru-site/-/merge_requests/47), «Fix visible Russian spelling and punctuation errors», имеет состояние `merged`; дата слияния — 26 ноября 2026 года, merge commit `3e0340b196675603bd8b7905fb9b2df849d90608`.
- [MR !48](https://gitlab.com/audioreclama/audio-reclama-ru-site/-/merge_requests/48), «Correct copy typos in video voice-over guide», имеет состояние `merged`; дата слияния — 26 ноября 2026 года, merge commit `f7f877d6310576a2e6a41e18427d883a247557cf`.
- [MR !71](https://gitlab.com/audioreclama/audio-reclama-ru-site/-/merge_requests/71) с метаданными заголовков архивов и ключевых аудиостраниц также имеет состояние `merged` с 27 ноября; его наличие не доказывает обновление production или улучшение видимости.
- Текущая ветка `master` указывает на `0467824f2c22dc8068d84abc3e2ca0d19ec1c7cd` (`release: explicitly record no studio production-ready candidate`, 29 ноября). В данных MR !47/!48/!71 поля `pipeline`, `head_pipeline` и `first_deployed_to_production_at` пусты. Read-only запрос последнего pipeline для `master` вернул HTTP 403. Поэтому наличие подтверждённых production pipeline или deployment по этому доступу установить нельзя; пустые поля сами по себе не доказывают, что запусков не было.
- [MR !68](https://gitlab.com/audioreclama/audio-reclama-ru-site/-/merge_requests/68) с JSON-LD `Service` остаётся открытым и не подтверждает опубликованную разметку.
- Открыты [work item #1](https://gitlab.com/audioreclama/audio-reclama-ru-site/-/work_items/1) о выпуске текущего `master`, [#8](https://gitlab.com/audioreclama/audio-reclama-ru-site/-/work_items/8) об исправлениях страницы видео и [#9](https://gitlab.com/audioreclama/audio-reclama-ru-site/-/work_items/9) о написании имён брендов.

Итог по источнику стал определённее: GitLab подтверждает слияние !47 и !48, то есть более ранние взаимоисключающие сообщения о состоянии самих MR больше не нужны. При этом состояние source branch не равняется состоянию production. Проверенные ниже страницы и после дат слияния продолжают показывать старый текст.

## Наблюдаемые строки на публичных страницах

| Страница | Что сейчас отображается | Следующее действие |
| --- | --- | --- |
| [ТОП-8 студий](https://www.audio-reclama.ru/blog/top-8-studiy-ozvuchivaniya-filmov-i-serialov-18.html) | «онлайн-кинотеатров предоставляющих», «Звездных воин»; CTA «Закажи озвучку Гоблином» и «Закажи озвучку актёрами студии LOSTFILM» | Орфографию/грамматику сверить с автором. CTA требуют отдельного решения о правах и точности обещания, не удалять автоматически. |
| [IVR](https://www.audio-reclama.ru/audio/golosovoe-privetstvie-menu-ivr.html) | «Озвучим на 62-х языках» | Утверждение о числе языков требует актуального подтверждения состава услуги; по одной странице нельзя решить, верно оно или нет. |
| [Озвучка видео](https://www.audio-reclama.ru/audio/ozvuchka-video.html) | «инфорафику», «Первокласная», «диктором Илья Гулько», «систмемы SpeefFit» | Минимальные языковые и написательные исправления остаются видимыми. Исправление имени и названия проекта нужно сверить с их первичными написаниями. |
| [Аудиокниги](https://www.audio-reclama.ru/audio/sozdanie-audioknig.html) | «Предлагаем доступные цен на любой вид услуг.» | Текст на публичной странице расходится с шаблонной формулировкой в репозитории; активный CMS/render path не установлен. |

Проверка подтверждает текущее отображение строк на момент обхода, но не причину расхождения. Источник может быть в CMS/БД, активном render path, release pipeline или слое публикации; ни одна из этих причин отдельно не подтверждена. Профиль Сергея Чонишвили и его названия брендов в этой проверке не перепроверялись; вопрос остаётся в work item #9.

## Решение и остатки

- Оставить `AI-DISC-2026-007` в `waiting_for_public_update`: source MR !47/!48/!71 слиты, но точный production release не подтверждён, а публичные строки остаются прежними.
- Не менять тексты, CMS/БД, цены, предложения, CTA, разметку, сайт или публикацию. Следующий безопасный шаг — подтверждённый владельцем/системным инженером штатный выпуск и повторная read-only проверка тех же URL.
- Независимое подтверждение проектов Rolf, ТЭФИ, Яндекс Музыки и Gillette, качество полного каталога и реальные AI-цитаты этим обходом не закрываются.
