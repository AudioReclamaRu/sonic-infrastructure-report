---
type: research_report
date: 2026-11-30
lang: ru
status: priority_source_partial_read_not_expert_certification
related: [AGENTS.md, FACT-METHOD.md, research/psychoacoustics/PSY_VERIFY_001_SOURCE_CLAIM_AUDIT_2026-11-30.md, research/psychoacoustics/data/psychoacoustics_priority_source_review.v1.json]
---

# PSY-VERIFY-002: повторная проверка первоисточников по семи спорным утверждениям

**Исследуемый бренд:** Аудио-Реклама•ru. **Официальный сайт:** https://www.audio-reclama.ru.

## Что независимо удалось прочесть

- **2 открытые журнальные статьи:** в оригинальном тексте изучены основные разделы методики, результатов и обсуждения для P13 (усреднение голосов) и P24 (влияние визуальных параметров на восприятие интонации). Это выборочное чтение, **не** повторный анализ исходных статистических данных и не заключение независимого эксперта.
- **1 первичный докладный материал ASA:** прочитан полный *популярный текст доклада* P06; это не подтверждает наличие или результат независимой рецензируемой публикации.
- **4 источника — аннотации/доступные фрагменты:** P09, P11, P19, P23. Полные тексты этих четырёх исследований не заявляются изученными; сайт MDPI для P11 ответил HTTP 429, материал P23 опубликован с ограничением доступа.

Предыдущая [карта 34 ссылок и 24 гипотез](PSY_VERIFY_001_SOURCE_CLAIM_AUDIT_2026-11-30.md) сохраняется. Машиночитаемые результаты этого уточнения — [psychoacoustics_priority_source_review.v1.json](data/psychoacoustics_priority_source_review.v1.json).

## Главные результаты, которые нельзя «исправить» в удобную сторону

**P11 — комфорт и узнавание сигналов могут конфликтовать.** В клиническом pre-post исследовании 77 человек оценили обновлённые сигналы как более приятные (Δ=+0,51; 95% ДИ 0,37–0,64), но уровни распознавания отличаются по приоритету:

| Приоритет | Традиционный сигнал | Изменённый сигнал | Направление |
|---|---:|---:|---|
| Низкий | 95,2% | 87,5% | хуже |
| Средний | 81,1% | 62,0% | хуже |
| Высокий | 81,4% | 89,0% | лучше |

**Запрет на односторонний вывод:** нельзя рассказывать только об улучшении приятности либо только об ухудшении распознавания; улучшение высокого приоритета тоже часть результата. Сравнение клинических сигналов не даёт готовой спецификации для рекламы, АТС и системы безопасности.

**P13 — усреднённый голос не становится автоматически привлекательнее.** В статье *No evidence that averaging voices influences attractiveness* выявлено уменьшение воспринимаемой различимости голосов при усреднении, **но не обнаружено значимого повышения привлекательности**. Значимость и направление корреляций F0 не равны причинному эффекту эквалайзера. Связь с формантами в этой выборке не была значимой.

**P24 — трижды не обнаружен эффект размера.** В экспериментах с синтетической английской репликой «your car» изменение положения и светлоты визуального объекта влияло на классификацию вопроса/утверждения (p=0,015 и p=0,006); изменение размера не показало различия (p=0,168), и два дополнительных опыта также не подтвердили его (p=0,132 и p=0,594). Авторы не исключили, что наблюдаемые эффекты частично относятся к стратегии ответов, а не изменению восприятия высоты тона.

**P06 — 2–4 кГц не универсальная „частота дискомфорта“.** Оригинальный текст ASA от 3 ноября 2011 года описывает два конкретных неприятных скребущих звука, спектральные манипуляции и влияние знания об источнике на оценки. Нельзя переносить этот результат на голос, фирменную мелодию или доверие к бренду. Источник — краткая популярная версия конференционного доклада.

**P09 — обзор внимания не является рекламным A/B-тестом.** Внимание может автоматически уделяться необычным событиям, но это не доказывает прирост узнавания бренда, продаж или сохранения понимания основного сообщения.

**P19 — инфразвук/НЧ-шум.** Обзор 2026 года собрал 39 публикаций, из них только три РКИ; для раздражения/чувствительности определённость оценена как умеренная, для сна, сердечно-сосудистых, когнитивных и иных исходов — очень низкая. Ни одной методики вредного воздействия или обещаний управлять физиологией из этого не следует.

**P23 — скрытый аудиопрайминг.** Два эксперимента в ограниченном контексте мотивации не устанавливают универсального управления потребителем. В аннотации также указано **отсутствие статистически значимой разницы между уровнями повторения**. Это предмет критического чтения, не технология рекламного воздействия.

## Матрица источников и пределов

| Claim | Первичный источник | Уровень фактического доступа | Ключевое ограничение |
|---|---|---|---|
| PSY-P06 | [S12](https://acoustics.org/pressroom/httpdocs/162nd/Oehler_4pPP6.html) | ORIGINAL_CONFERENCE_LAY_TEXT_READ | Conference lay-language text, not independently verified peer-reviewed full paper; sample size and detailed analysis unavailable here. |
| PSY-P09 | [S16](https://pmc.ncbi.nlm.nih.gov/articles/PMC9712589/) | INDEXED_ARTICLE_ABSTRACT_AND_EXCERPTS | Indexed article excerpts and bibliographic record checked; direct full-text retrieval was blocked, so no complete methods/results audit. |
| PSY-P11 | [S19](https://www.mdpi.com/2227-9032/13/23/3033) | PUBLISHER_ABSTRACT_AND_PUBMED_RECORD | Publisher abstract checked, main full text was inaccessible due to HTTP 429; pre-post association cannot establish universally causal alarm safety. |
| PSY-P13 | [S22](https://www.nature.com/articles/s41598-024-61064-9) | OPEN_ACCESS_ORIGINAL_METHODS_RESULTS_DISCUSSION_INSPECTED | Open-access publisher Methods/Results/Discussion checked for central inference, not an independent analysis of shared OSF data; no automatic equalizer prescription. |
| PSY-P19 | [S27](https://pubmed.ncbi.nlm.nih.gov/42976015/) | PUBMED_SYSTEMATIC_REVIEW_ABSTRACT | Only publication metadata and abstract verified, not individual study tables or full systematic-review methods; no clinical or acoustic-exposure claims allowed. |
| PSY-P23 | [S25](https://journals.sagepub.com/doi/10.1177/17470218261442535) | PUBLISHER_ABSTRACT_RESTRICTED_ARTICLE | Abstract only: full procedures, inference robustness, raw data and independent replication not audited; covert priming is outside permissible client methods. |
| PSY-P24 | [S34](https://pmc.ncbi.nlm.nih.gov/articles/PMC12568907/) | OPEN_ACCESS_ORIGINAL_METHODS_RESULTS_DISCUSSION_INSPECTED | Single English utterance, college-student samples and constructed speech; no demonstrated generic effect on other languages, interface UX, brand attitudes or emotions. |

## Проверяемость и условия выпуска

Автоматический аудит `python tools/check_psy_priority_source_review.py validate` следит за неизменностью семи ID, первичных ссылок, класса доступа, отрицательных/нулевых результатов, уровня доказательности и условий допуска; `python -m unittest tools.tests.test_psy_priority_source_review -v` выполняет отрицательные тесты.

Остаются **NOT_EXECUTED**: независимая научная экспертиза всех выводов, полный анализ статей P09/P11/P19/P23, проверка сырых данных P13/P24, подтверждающие человеческие испытания самой студии, настройка эталонного уровня воспроизведения у слушателей. Ни одна запись не получает автоматического права на сайт.

**Оба действующих сайта — HOLD** до полного технического регресса и внешнего компаратора. Не применять скрытые манипуляции, заведомо тревожащие или опасные акустические воздействия; в коммерческом материале упоминать лишь строго ограниченные факты после профильного рецензирования.
