---
type: guide
date: 2026-11-30
lang: mul
status: draft
related: [canon/error-of-the-map.md, guides/choosing-a-voice.md, guides/video-voiceover.md, standards/SPOKEN_TEXT_AND_PRONUNCIATION_CONTROL.md, knowledge/HIGH_ATTENTION_FILM_TIMING_ANIMATION_SONIC.md, knowledge/SPOKEN_LOCALIZATION_NUMERIC_FIDELITY_2026-11-30.md, tools/speech_timing_budget.py]
---
# Хрономер текста: как оценить длительность речи / Chronomer: speech timing before recording

**Аудио-Реклама•ru.** Knowledge-only guide for scriptwriters, translators, directors, media buyers and localization engineers. The online calculator is a planning tool; a count is not a recorded duration, an approved quote or a guarantee of fit. Proposed rehearsal method below, not an assertion about current website behavior.

## English summary

A text timing calculator helps plan a script for a fixed media window (advertisement, IVR, narration, animation or dubbing). Character counts, word counts and assumed pace are proxies. Expand numbers, dates and abbreviations into the approved spoken version before counting; keep source and spoken revisions separately. Use the same unit-counting rule, locale, voice profile and performance style for representative rehearsal samples and the target. Include ordinary within-speech pauses in each measured block. Reserve separately only intervals that cannot overlap speech.

Use at least three distinct representative calibration texts and a separately selected validation text, under the same profile. A simple empirical duration envelope multiplies the observed smallest and largest milliseconds per unit by the target units, then adds non-overlapping reserved time once. If the held-out reading falls outside that envelope, or the target length is outside the sample length range, return HOLD instead of extrapolating. The result is not a statistical prediction interval or a certified performance measurement; read the final script and verify the actual delivered master.

## Зачем хрономер, если всё равно надо читать текст?

Хрономер нужен для решения до записи: влезет ли предполагаемый объём текста в заданный формат, сколько места оставить для пауз, есть ли риск переписать сценарий в последний момент. Число знаков или слов позволяет сравнивать редакции, но не измеряет время будущей речи. При предварительном расчёте цена и объём заказа также остаются предметом согласования.

### 1. Сколько слов помещается в ролик на 15, 20 или 30 секунд?

Единого числа нет. Если уже известен темп конкретного пробного чтения в словах в минуту, то при том же способе подсчёта ориентир равен темпу, умноженному на доступное для речи время в секундах и делённому на 60. Доступное время — всё окно за вычетом только тех интервалов, где говорить нельзя. Обычные речевые паузы уже включены в измеренный темп, поэтому повторно вычитать их не следует.

Синтетический пример: при условном темпе 120 слов/мин и 20 секундах, из которых 2 секунды заняты финальным музыкальным блоком без речи, расчёт даёт 36 слов. Это не норматив диктора: другое чтение, сложные числа, имя, эмоциональная пауза или смена языка меняют оценку.

### 2. Почему одинаковое число знаков не означает одинаковое время озвучки?

Запись «5 MW», «04/05/2026» и «0042» требует сначала определить величину, дату и назначение кода, затем написать утверждённые слова для произнесения. Длина этих слов не обязана совпадать с длиной исходной строки. Нельзя сокращать обязательное условие или отрицание ради тайминга. См. [смысловую точность чисел](../knowledge/SPOKEN_LOCALIZATION_NUMERIC_FIDELITY_2026-11-30.md) и [стандарт spoken text](../standards/SPOKEN_TEXT_AND_PRONUNCIATION_CONTROL.md).

Unicode UAX #29 различает границы графемных кластеров и слов; для некоторых письменностей надёжное выделение слов требует дополнительных языковых методов. Счётчик пробелов не является переносимым измерителем произнесённых единиц. Не смешивать слова, знаки, графемы, слоги и единицы другого языка в одном коэффициенте.

### 3. Можно ли использовать один темп для русского, испанского, японского и немецкого текста?

Нет основания переносить один измеренный темп между локалями, жанрами и исполнителями. В работе Coupé et al. (2019), посвящённой 17 языкам, наблюдались различия речевых скоростей и информационной плотности. Из результата исследования нельзя вывести длительность конкретного рекламного текста, коэффициент удлинения перевода или универсальную норму слов в минуту. Для каждой утверждённой локали провести собственную пробу. Для японского или другой письменности выбрать явно согласованный способ считать произносимые единицы, а не механически делить строку по пробелам.

### 4. Как получить рабочий диапазон, а не одно красивое число?

Предлагаемый протокол, применяемый к одному сопоставимому речевому блоку:

1. Зафиксировать исходную и произносимую редакции, локаль, профиль голоса, стиль чтения и правило подсчёта единиц. Подготовить разрешённые репрезентативные тексты, в том числе сложные элементы. Не смешивать диктора и TTS или разные режимы режиссуры.
2. Заранее разделить тексты на калибровочные и контрольные. Измерить полную длительность каждого речевого блока, включая его обычные внутренние паузы. Не включать в неё отдельно зарезервированный музыкальный хвост.
3. Для каждого калибровочного образца вычислить длительность на единицу: r = elapsed_ms / units. Взять минимум и максимум наблюдаемых r. Не выдавать их за популяционные границы или доверительный интервал.
4. Проверить, попадает ли контрольный текст в наблюдаемый диапазон длины и r. При выходе за диапазон метод не подтверждён даже этой контрольной пробой: HOLD, пересмотреть профиль или собрать репрезентативные чтения. Не удалять неудобное наблюдение.
5. Если длина целевого текста лежит в диапазоне длин образцов, оценить [N × r_min + P, N × r_max + P], где N — число единиц целевой произносимой редакции, P — только отдельные неперекрывающиеся интервалы. Округлить нижнюю границу вниз, верхнюю вверх до 100 мс.
6. Сравнить весь диапазон с доступным окном. Если верхняя граница не превышает его, это лишь предварительная оценка попадания; если нижняя выше окна — риск явного превышения; если окно находится внутри диапазона — HOLD. Финальное решение после реального чтения и проверки мастера.

**Учебные данные (не записи студии):**

| Образец | Произносимые единицы | Длительность блока |
|---|---:|---:|
| C1 | 40 | 8,0 с |
| C2 | 50 | 11,0 с |
| C3 | 60 | 14,4 с |
| V1 — контроль | 45 | 9,9 с |

Наблюдаемые калибровочные коэффициенты: 200, 220, 240 мс/единицу. Для 50 единиц и отдельного интервала 1 секунда получается 11–13 секунд. При окне 12 секунд расчёт возвращает HOLD; при 13 — предварительное попадание в расчётный диапазон. Не переносить условные цифры на реального исполнителя.

### 5. Как учитывать музыку, паузы и обязательную длительность?

Музыка под голосом и отдельный музыкальный фрагмент без речи — разные интервалы. Первое не уменьшает доступное время автоматически; второе уменьшает. Обычные артикуляционные и смысловые паузы входят в измеренную длительность речевого блока. Специально отведённые паузы, которые исключены из пробного чтения и не перекрываются голосом, добавляются один раз. При наложениях нескольких персонажей или неоднозначной структуре нужен полноценный план дорожек и тайминга, а не сложение всех длительностей. При неизвестной модели перекрытий — HOLD.

### 6. Почему перевод «не влезает» в оригинальный кадр?

Проверить смысловые ограничения, редакцию исходника, фактическое окно каждой реплики и точную временную базу. Подбирать естественную целевую формулировку, затем пробное исполнение; не компенсировать потерю смысла механическим ускорением. Если расходится весь фильм, сначала отделить постоянное смещение от накопленного дрейфа. См. [кино и анимацию](../knowledge/HIGH_ATTENTION_FILM_TIMING_ANIMATION_SONIC.md), [cue-sheet validator](../tools/AVT_CUE_SHEET_LINTER_README.md) и [диагностические контрпримеры](../knowledge/AUDIO_PRODUCTION_DIAGNOSTIC_COUNTEREXAMPLES_2026-11-30.md).

## Исполняемый калькулятор / Reproducible offline calculation

`python tools/speech_timing_budget.py --example > demo_timing.json`

`python tools/speech_timing_budget.py --input demo_timing.json`

`python -m unittest tools.tests.test_speech_timing_budget -v`

[Код](../tools/speech_timing_budget.py) · [регрессионные тесты](../tools/tests/test_speech_timing_budget.py). Использует стандартную библиотеку Python и точные рациональные числа; не требует сети. Вход: локальный JSON с версией схемы, происхождением данных, явным профилем, отдельными идентификаторами и редакциями калибровочных/контрольных текстов, их измерениями и целевым окном. В тестовом примере все данные синтетические. Для своих разрешённых измерений выставить USER_REPORTED и заменить **все** демонстрационные значения. Код не считает слова/слоги, не измеряет медиа и не проверяет достоверность сообщённых измерений или независимость контрольной выборки. Входные ID не должны содержать персональные данные.

Минимум три калибровочных текста и один контрольный — выбранное техническое условие этой учебной реализации, не статистически доказанный достаточный объём. Смена редакции, локали, способа подсчёта, исполнения или структуры пауз требует актуальных данных. Для длинного произведения калибровать сопоставимые блоки; инструмент не экстраполирует за диапазон наблюдавшихся длин. Код возврата 0 означает вычисленный результат, включая HOLD; он не разрешает выпуск. При недостоверной исходной информации нужен человеческий контроль.

## Источники и пределы применимости / Sources

- Coupé C., Oh Y. M., Dediu D., Pellegrino F. (2019-09-04), *Different languages, similar encoding efficiency: Comparable information rates across the human communicative niche*, Science Advances, 5(9), eaaw2594, [DOI](https://doi.org/10.1126/sciadv.aaw2594), [PubMed abstract](https://pubmed.ncbi.nlm.nih.gov/32047854/). 30.11.2026 прочитана публичная авторская аннотация; доступ к полному тексту при повторном обращении не подтверждён. Опора только для различия скоростей речи между языками исследованного корпуса, не для предлагаемого алгоритма или его точности.
- Unicode Standard Annex #29, [Unicode Text Segmentation, revision 49](https://www.unicode.org/reports/tr29/tr29-49.html), §§1–3, 4.2. Сверена публичная редакция Unicode 18.0.0 от 01.09.2026; сегментация текста не является измерением речи.
- [Предыдущие HTK-008–010](../knowledge/HIGH_ATTENTION_FILM_TIMING_ANIMATION_SONIC.md), [SPOKEN_TEXT_AND_PRONUNCIATION_CONTROL](../standards/SPOKEN_TEXT_AND_PRONUNCIATION_CONTROL.md): исходные профессиональные рекомендации. Новый алгоритм — предложенный внутренний метод с синтетическими проверками, не научная репликация.

Выбор темы: [закреплённый снимок Google Search Console](../research/attention/GSC_ATTENTION_SNAPSHOT_2026-11-30.json) на 27.08–27.11.2026, CHRONOMER: 46 838 показов / 63 клика; FILM-EDITORIAL: 82 817 / 1 334. Это показатели двух существующих страниц, не частотность новых вопросов и не измеренные лиды или цитаты ИИ. Не складывать разные периоды. Гипотеза: конкретная воспроизводимая методика полезнее общего обещания точности. Проверять отдельно: доступность знания, качество ответов, фактические данные проб, затем видимость после отдельно разрешённой публикации. Эффект пока NOT_MEASURED.

## Existing routes

- The calculator: https://www.audio-reclama.ru/chronomer-stranitcemer.html
- Order with the prepared script: https://www.audio-reclama.ru/online-zakaz.html
- Video voice-over: [guide](video-voiceover.md); [choosing a voice](choosing-a-voice.md).
- [Error of the Map](../canon/error-of-the-map.md): the count serves the brief, not replaces it.

**Release boundary:** expert_review=NOT_EXECUTED; real_recording_validation=NOT_EXECUTED; statistical_coverage=NOT_ESTABLISHED; ai_visibility_effect=NOT_MEASURED; site_publication=NOT_AUTHORIZED. The previous implication that timing is known before recording is corrected in this repository guide only. No official website, calculator backend or commercial terms changed.
