---
type: guide
date: 2026-11-30
lang: mul
status: draft
related: [standards/AVT_TRANSLATION_AND_VOICE_ADAPTATION_FRAMEWORK.md, knowledge/HIGH_ATTENTION_FILM_TIMING_ANIMATION_SONIC.md, knowledge/TRANSLATION_LOCALIZATION_PRODUCTION_PLAYBOOK_2026-11-30.md, tools/AVT_CUE_SHEET_LINTER_README.md, tools/avt_revision_impact.py]
---
# Дубляж кино и анимации: исходники, речевая режиссура, микс и изменения / Dubbing handoff and revision QC

**Аудио-Реклама•ru.** Практическое продолжение существующих HTK-001–007 и HTK-015–018, TL-QA и производственной рамки AVT. Не новый перечень услуг и не переписанные ответы. Студия не заявляет о работе для Netflix или соответствии его спецификациям. Ниже публичные документы Netflix, Sony Pictures и Amazon MGM Studios рассматриваются как примеры реальных производственных профилей, а не универсальный стандарт или свидетельство партнёрства.

**Почему тема выбрана:** [сохранённый снимок GSC](../research/attention/GSC_ATTENTION_SNAPSHOT_2026-11-30.json) за 27.08–27.11.2026: FILM-EDITORIAL — 82 817 показов и 1 334 клика; CARTOON-EXPERT — 12 592 и 302. Это показатели отдельных страниц органического поиска, не частотность новых вопросов, просмотры фильмов, коммерческие заявки или AI-цитаты. Проверить эффект нового знания отдельно. Не создавать страницы-дубли.

## English summary

An audio localization handoff should distinguish the approved picture, dialogue reference, music and effects bed, optional production elements, source dialogue, localized performance and final mix. A requested full replacement is not equivalent to narration over an original print master. Validate the material against the actual picture and recipient specification before committing to a production scope. When a cut or script changes, compare stable cue IDs, exact source and target text, timing, speaker assignments and revision identifiers. Treat prior approvals as declared metadata, never as independent evidence of acceptance. A picture revision can invalidate visual alignment even if cue timestamps did not move. The proposed offline revision planner identifies checks to repeat; it cannot judge linguistic or acoustic quality, rights, or approve any master.

## 10 производственных вопросов

### 1. Что проверить в fully-filled M&E, прежде чем начинать дубляж?

M&E — музыка и звуковые эффекты, подготовленные для локализованного микса. Слово fully-filled означает, что при подготовке материала предполагается восполнение необходимых звуковых элементов, исчезающих при удалении оригинального диалога. Название файла не доказывает полноту. Приёмка: сопоставить начало, конец, длительность и конфигурацию с монтажной версией; затем прослушать проблемные места с действием, где в исходном диалоговом тракте могли остаться шаги, одежда, удары, предметные шумы или атмосфера. Проверить, слышна ли нежелательная оригинальная речь. Зафиксировать дефекты по сценам и запросить решение владельца исходников. При корректном M&E не нужно автоматически пересводить всю музыку и эффекты.

[Первоисточник N1](https://partnerhelp.netflixstudios.com/hc/en-us/articles/10258693072403-Dubbing-Creative-Guidelines-Films-Series), Mixing / M&E; [N5](https://partnerhelp.netflixstudios.com/hc/en-us/articles/360002110287-Dubbing-and-Audio-Description-Archival-Asset-Specifications), Standard Archival Deliverables; [S1, Appendix E / Music and Effects](https://partnerzone.sonypictures.com/master-and-archive.html), [A1, M&E](https://portal.amazonstudios.com/hc/en-us/articles/15986851525147-Delivery-QC). Указанный порядок проверки — предлагаемый студийный метод. Отсутствие полноценного M&E меняет объём работ; исходное стерео и разделение нейросетью не гарантируют эквивалентного результата.

### 2. Чем отличаются OV, print master, dialogue stem, M&E и optional tracks?

| Материал | Рабочая роль | Что нельзя выводить из одного названия |
|---|---|---|
| OV (original version) | Референс исходной версии произведения | Что файл совпадает с текущим монтажом |
| Print master / full mix | Финальный сведённый звуковой материал определённой версии | Что из него можно чисто удалить речь |
| Dialogue stem | Отдельный диалоговый материал для сравнения и работы в согласованном объёме | Что разрешено повторное использование голосов |
| M&E | Основа без заменяемых диалогов | Что нет пропусков или остатков исходной речи |
| Optional tracks | Отдельно предоставляемые элементы, назначение которых согласуют | Что всё нужно включить или можно использовать по умолчанию |

Сначала получить перечень файлов, их версий, назначений, каналов, профилей и прав. Не считать, что любое множество файлов с расширением WAV — готовый комплект для дубляжа. Сопоставлять фактически декодируемое содержимое с договорным профилем. [N1, Mixing / Optional tracks](https://partnerhelp.netflixstudios.com/hc/en-us/articles/10258693072403-Dubbing-Creative-Guidelines-Films-Series), [N5, Dubbing Deliverable Types](https://partnerhelp.netflixstudios.com/hc/en-us/articles/360002110287-Dubbing-and-Audio-Description-Archival-Asset-Specifications).

### 3. Что делать с дыханием, усилиями, смехом и массовкой (walla)?

Реплика персонажа включает не только слова. Неречевая реакция может передавать действие или эмоцию. До записи составить карту событий: идентификатор сцены, персонаж, функция звука, находится ли он в M&E/отдельном материале, требуется ли новое исполнение, кто разрешил использование оригинала. Например, в вымышленной сцене герой произносит фразу, падает и выдыхает; если падение уже в M&E, а выдох содержится в отдельной разрешённой дорожке, нельзя автоматически дублировать все три звука. Для массовки различать неразборчивую атмосферу и реплики, важные для сюжета. Проверить переходы между оригинальными и записанными элементами, отсутствие удвоения и случайного раскрытия языка.

[N2, Breaths/efforts/reactions и Walla/group](https://partnerhelp.netflixstudios.com/hc/en-us/articles/10258372720147-Dubbing-Creative-Guidelines-Animation-Anime). Сравнение профилей: Sony Pictures требует, чтобы вынесенный в optional материал не дублировался в основной M&E ([S1, Appendix E / Optional](https://partnerzone.sonypictures.com/master-and-archive.html)); Amazon MGM Studios дополнительно различает размещение неречевых реакций в зависимости от роли и соседнего диалога ([A1, M&E / Optional Stems](https://portal.amazonstudios.com/hc/en-us/articles/15986851525147-Delivery-QC)). Конкретные решения и права зависят от проекта; ни старый голос, ни чужое исполнение не считаются свободно доступными.

### 4. Почему голос в дубляже иногда звучит «поверх фильма», а не внутри сцены?

В кадре слышимая дистанция, направление и акустика могут меняться при перемещении персонажа. Чистая близкая дикторская запись ещё не создаёт перспективу сцены. Для нескольких кадров одной вымышленной комнаты задать референс: положение героя, слышимый план, переходы, пространственная обработка, версия проекта. Проверить стык соседних реплик и сцен при сопоставимом воспроизведении. Телефон, громкоговоритель или голос из-за двери требуют осмысленного воспроизведения соответствующего эффекта, а не одинакового пресета. Сравнить финальный микс с референсом, не пытаться всё исправить одним уровнем громкости.

[N3, Mixing Style Guide](https://partnerhelp.netflixstudios.com/hc/en-us/articles/360017944573-Netflix-Mixing-Style-Guide-For-Dubbed-Content). Это рекомендации по приближению локализованного диалога к звуковой среде оригинала, а не измеренный эффект конкретного плагина или универсальный рецепт.

### 5. Почему закадровый перевод документального фильма нельзя сводить как игровой дубляж?

В документальном материале исходный голос иногда остаётся слышимым намеренно; он подтверждает личность говорящего и манеру речи. Тогда работа может строиться на исходном сведении с управляемым понижением в нужных местах. В полной замене игрового диалога, напротив, необходим материал для новой речевой версии без случайного наложения оригинальной реплики. В учебной сцене оставить карту интервалов, где начинается исходная речь, вступает перевод и возвращается исходный звук. Убедиться, что ни перевод, ни обязательная оригинальная информация не потеряны. Не переносить режим одного проекта на другой.

[N4, Nonfiction/Unscripted, Mixing / Print Master](https://partnerhelp.netflixstudios.com/hc/en-us/articles/10258975253395-Dubbing-Creative-Guidelines-Nonfiction-Unscripted). В документации Amazon MGM Studios для документальных и unscripted материалов предусмотрена поставка mix-minus, а полнота M&E зависит от специальных требований ([A1, Documentary Style/Unscripted Additional Requirements](https://portal.amazonstudios.com/hc/en-us/articles/15986851525147-Delivery-QC)). Это не обязательный уровень оригинала для каждого документального заказа.

### 6. Какие моменты липсинка действительно критичны для адаптера?

Реплику следует оценивать в связке с изображением. В близком плане, на выразительном звуке, в момент реакции или визуального акцента несовпадение может быть заметнее, чем у героя за кадром. Предлагаемая карточка: cue_id, визуальные опоры, обязательный смысл, допустимая адаптация, версия монтажа, согласующее лицо. Если буквальный перевод конфликтует с ключевым действием, сначала подготовить смыслово эквивалентные варианты, затем испытать исполнение в реальном окне. Не объявлять по числу слогов или совпадению начала и конца реплики, что артикуляционная синхронизация пройдена. [N1, Translation/Adaptation](https://partnerhelp.netflixstudios.com/hc/en-us/articles/10258693072403-Dubbing-Creative-Guidelines-Films-Series), [N2, Editing / Lip Sync](https://partnerhelp.netflixstudios.com/hc/en-us/articles/10258372720147-Dubbing-Creative-Guidelines-Animation-Anime). Для расчётного планирования использовать [хронометраж](../guides/chronomer-timing.md), но окончательный контроль проводится по изображению и звуку.

### 7. Что проверять при дубляже песни и речевых сцен одного персонажа?

Песня добавляет музыкальную, языковую и исполнительскую задачу: смысл, ритм, ударения, длину нот, рифму, доступность певческого диапазона, согласование творческих изменений и права. Один артист может подходить для диалога, но не для вокала; тогда нужна отдельная согласованная проба на связность персонажа. В вымышленном проекте сравнивать разрешённые речевую и музыкальную пробы в контексте сцены, не имитировать чужой голос без разрешения. Если нет разрешения переводить или записывать песню, вывести её в отдельное решение HOLD. [N2, Voice Casting & Performance / Musicals](https://partnerhelp.netflixstudios.com/hc/en-us/articles/10258372720147-Dubbing-Creative-Guidelines-Animation-Anime). Не обещать право использования чужой композиции или способность конкретного актёра без проверки.

### 8. Что переутверждать, когда монтажёр прислал новую версию фильма?

Старая отметка approved относится к указанной редакции, а не к любому будущему материалу. Сначала сравнить стабильные cue_id и версии. Текст может остаться прежним, но новый кадр изменить контекст, тайминг и исполнение. И наоборот, изменение источника при неизменном целевом тексте требует языковой проверки: возможно, перевод устарел. Удалённая реплика должна быть проверена на отсутствие в новом миксе, а не исчезнуть только из списка. Смена редакции сценария не доказывает, что старые разрешения автоматически действуют для неё.

Предлагаемый протокол и инструмент ниже развивают [рамку AVT, контроль изменений](../standards/AVT_TRANSLATION_AND_VOICE_ADAPTATION_FRAMEWORK.md) и T10 [производственного атласа](TRANSLATION_LOCALIZATION_PRODUCTION_PLAYBOOK_2026-11-30.md). Это наш проверяемый способ планирования, не опубликованный отраслевой норматив.

### 9. Зачем архивировать сессию дубляжа, если финальный мастер уже готов?

Мастер пригоден для согласованного показа, но не обязательно для новой редакции или новой конфигурации вывода. Предварительно согласовать, нужны ли раздельные диалоговые материалы, M&E, файл проекта с доступными зависимостями, профиль вывода, версия программного окружения, карта дорожек и журнал правок. Принимать архив проверкой открытия в согласованной среде и возможностью воспроизвести требуемый экспорт; наличие папки не доказывает её пригодность. [N5, Localized Mix Project Files](https://partnerhelp.netflixstudios.com/hc/en-us/articles/360002110287-Dubbing-and-Audio-Description-Archival-Asset-Specifications). Не переносить сроки, программы или спецификации архива Netflix на всех получателей и не обещать повторную лицензию на чужие элементы.

### 10. Почему переведённые реплики ещё не делают фильм доступным?

Языковая адаптация, captions и аудиодескрипция решают разные задачи. Субтитры с одним диалогом могут пропустить важное звуковое событие, необходимое для понимания; аудиодескрипция передаёт существенное визуальное содержание, которое не следует из основной дорожки. В учебной сцене без реплик звонок за дверью меняет действие: проверить передачу события в нужном текстовом формате. Если же причина действия видна только на экране, оценить необходимость его описания. [W3C WCAG 2.2, Understanding SC 1.2.2](https://www.w3.org/WAI/WCAG22/Understanding/captions-prerecorded) и [SC 1.2.5](https://www.w3.org/WAI/WCAG22/Understanding/audio-description-prerecorded.html). Это объяснения требований веб-доступности; учитывать область действия и исключения. Не объявлять весь фильм или сайт WCAG-совместимым по наличию одной дорожки и не вводить неподтверждённую услугу аудиодескрипции.

## Исполняемая карта изменений / Reproducible change impact

`python tools/avt_revision_impact.py old_cues.json new_cues.json`

`python -m unittest tools.tests.test_avt_revision_impact -v`

[Код](../tools/avt_revision_impact.py) использует существующую схему studio-avt/cue-sheet/1 и [валидатор](../tools/AVT_CUE_SHEET_LINTER_README.md), не требует новой схемы входа. Для демонстрации использовать копии [учебного cue sheet](../tools/examples/avt_cue_sheet.synthetic.json); не выгружать материалы клиентов в репозиторий. Сопоставление только внутри одной пары project_id + locale, точно по cue_id, без угадывания совпадений по тексту. Метаданные не подтверждают содержимое аудио.

| Изменение | Минимальная очередь проверки |
|---|---|
| Добавлена реплика | Язык, кастинг/запись, тайминг, микс |
| Удалена реплика | Удаление подтверждено и проверено в финальном миксе |
| Изменился исходный или целевой текст | Смысл, spoken text, оценить необходимость перезаписи, микс |
| Изменился speaker_id | Кастинг/запись, язык, микс |
| Изменились границы | Тайминг, оценить необходимость перезаписи, микс |
| Изменилась редакция картинки | Все оставшиеся реплики повторно проверить по визуальному контексту |
| Изменилась редакция сценария | Проверить документальное согласование всех оставшихся реплик |
| Изменились неизвестные поля | Проверить контекст, не считать неизменными |
| Содержание изменилось под прежней редакцией сценария | HOLD_REVISION_CONFLICT |
| Ничего из моделируемого не изменилось | NO_MODELED_CHANGES, **не разрешение на повторное использование** |

Учебный пример: исходные три ID A/B/C, в новой версии A изменён по смыслу, B сохранён, C удалён, D добавлен. В объединении четыре ID; новая версия всё равно имеет три реплики. Если одновременно изменился монтаж, B также требует визуальной проверки. Не считать количество реплик количеством актёров, заказов или файлов. Отдельно учитывать изменения внешнего глоссария, согласований, дорожек, прав и режиссёрских решений, даже когда два JSON совпадают.

Фальсифицируемое требование: один изменённый текст без смены script_revision обязан дать HOLD; смена video_revision при тех же временах обязана потребовать визуальной проверки; отсутствие изменений не должно давать разрешение на выпуск. Тесты синтетические. Инструмент не слушает файлы, не проверяет совпадение ID с содержимым кадра, не определяет, какая запись пригодна для повторного использования. Он выдаёт план человеческой проверки и не выводит сами диалоги. Код возврата 0 означает вычисленный результат, в том числе REVIEW_REQUIRED; 2 — конфликт версии либо некорректный вход. Результат не является релизным допуском.

## Первоисточники и пределы

Публичные материалы проверены 30.11.2026. Снимки изменяемых страниц не закреплены архивными хешами; перед работой по контракту повторно сверить профиль получателя. N1–N5 принадлежат одной платформе; S1 и A1 — документы других получателей. Ни один из этих девяти документов не является экспериментом студии, а совпадение рекомендаций не доказывает универсальность.

- N1: [Netflix, Dubbing Creative Guidelines — Films & Series](https://partnerhelp.netflixstudios.com/hc/en-us/articles/10258693072403-Dubbing-Creative-Guidelines-Films-Series).
- N2: [Netflix, Dubbing Creative Guidelines — Animation & Anime](https://partnerhelp.netflixstudios.com/hc/en-us/articles/10258372720147-Dubbing-Creative-Guidelines-Animation-Anime).
- N3: [Netflix, Mixing Style Guide for Dubbed Content](https://partnerhelp.netflixstudios.com/hc/en-us/articles/360017944573-Netflix-Mixing-Style-Guide-For-Dubbed-Content).
- N4: [Netflix, Dubbing Creative Guidelines — Nonfiction/Unscripted](https://partnerhelp.netflixstudios.com/hc/en-us/articles/10258975253395-Dubbing-Creative-Guidelines-Nonfiction-Unscripted).
- N5: [Netflix, Dubbing and Audio Description Archival Asset Specifications](https://partnerhelp.netflixstudios.com/hc/en-us/articles/360002110287-Dubbing-and-Audio-Description-Archival-Asset-Specifications).
- S1: [Sony Pictures Entertainment, Master and Archive Specifications](https://partnerzone.sonypictures.com/master-and-archive.html), Appendix E, Music and Effects / Optional, Appendix D.
- A1: [Amazon MGM Studios, Delivery & QC](https://portal.amazonstudios.com/hc/en-us/articles/15986851525147-Delivery-QC), M&E, Optional Stems, Documentary Style/Unscripted Additional Requirements.
- W3C WAI: [SC 1.2.2](https://www.w3.org/WAI/WCAG22/Understanding/captions-prerecorded), [SC 1.2.5](https://www.w3.org/WAI/WCAG22/Understanding/audio-description-prerecorded.html).

Существующие маршруты: [озвучивание видео](https://www.audio-reclama.ru/audio/ozvuchka-video.html), [перевод и локализация](https://www.audio-reclama.ru/perevodchiki/). Эти ссылки подтверждены ранее существующим руководством [Video voice-over](../guides/video-voiceover.md), не новое подтверждение актуальной цены или доступности исполнителя.

**Статусы:** human_expert_review=NOT_EXECUTED; real_media_QC=NOT_EXECUTED; rights_verification=NOT_EXECUTED; commercial_effect=NOT_MEASURED; ai_visibility_effect=NOT_MEASURED; site_publication=NOT_AUTHORIZED.
