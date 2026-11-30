---
type: research_report
date: 2026-11-30
lang: ru
status: documentary_source_review_full_text_pending
related: [AGENTS.md, FACT-METHOD.md, research/psychoacoustics/data/psychoacoustics_source_claim_audit.v1.json]
---

# PSY-VERIFY-001 — сверка 34 источников и 24 психоакустических утверждений

**Студия:** Аудио-Реклама•ru. **Официальный сайт:** https://www.audio-reclama.ru.

## Результат и граница проверки

Проверены публично доступные издательские карточки, аннотации и проиндексированные фрагменты **34 библиографических источников**. Для **24 утверждений** построены явные связи с источниками, точная граница вывода, отрицательные/нулевые результаты и запрет неподтверждённого коммерческого обещания. Никаких собственных слушательских, физиологических или опасных звуковых испытаний не проводилось.

**Не выполнены:** сквозное независимое чтение полных статей, проверка всех таблиц и дополнительных файлов, независимая научная рецензия, испытания на клиентах, допуск конкретных аудиоматериалов и правовой анализ. Состояние **DOCUMENTARY AUDIT**, а не SCIENCE ALL GREEN. На страницах официального сайта изменения запрещены до общего компараторного релиза.

Проверенный машинный реестр: [psychoacoustics_source_claim_audit.v1.json](data/psychoacoustics_source_claim_audit.v1.json). Первичный корпус и источники сохраняются без удаления исторических данных.

## Отдельно выявленные ошибки интерпретации

- **P06:** основа о неприятности 2–4 кГц — популярное изложение конференционного сообщения ASA 2011 года. Не маскировать его под проверенную рецензируемую статью; редакционная степень понижена B → C.
- **P09:** источник о слуховом внимании — обзорная концептуальная работа, не прямой рекламный эксперимент о звуковых onset; B → C.
- **P11:** исследование 2025 года показало улучшение субъективной приятности сигналов, но ухудшение распознавания низко- и среднеприоритетных сигналов. Скрывать ухудшение нельзя.
- **P13:** научная публикация 2024 года называется «No evidence that averaging voices influences attractiveness»; нельзя утверждать, будто усреднение гарантированно повышает привлекательность.
- **P19:** систематический обзор 2026 года дал умеренную определённость только для annoyance/sensitivity; для большинства остальных исходов определённость очень низкая. Отдельные RCT и малые исследования содержат несовпадающие результаты.
- **P24:** в исследовании неоднозначной интонации визуальные светлота и высота имели эффект, а изменение размера **не** имело. Нельзя объявлять все три воздействия одинаково доказанными.
- **P14/P16:** истинный шёпот не имеет обычной периодической F0; 15 кГц нельзя использовать как надёжный возрастной идентификатор. Внесены дополнительные опоры по физиологии голоса и возрастному слуху.

## Claim → первоисточник → вывод → граница

| ID | Источники | Поддерживаемый ограниченный вывод | Что не разрешено |
|---|---|---|---|
| PSY-P01 | S01 | Publisher ISO abstract defines equal loudness for pure tones in free field, directly ahead and binaural normal-hearing 18–25-y listeners | Not a mixing recipe or population-general result |
| PSY-P02 | S17 | EEG and behavioural study of speech against familiar/unfamiliar background music identifies attention/familiarity and masking interactions | Not a measured client ad, recall or sales outcome |
| PSY-P03 | S02, S03 | ITU defines algorithmic programme loudness and true peak; EBU R128 recommends -23 LUFS for its broadcasting scope | Do not use -23 LUFS for every platform or confuse loudness with ear SPL |
| PSY-P04 | S04 | IEC defines STI model and test conditions and explicitly describes exclusions including fluctuating noise and codecs | Does not certify PA system or replace real-user understanding |
| PSY-P05 | S10, S11 | Experimental scream roughness in modulation power spectrum associated with threat responses and reaction time | Never infer distress/behaviour control via an EQ centre frequency |
| PSY-P06 | S12 | ASA 2011 lay conference summary describes selected unpleasant squeaking sounds and 2–4 kHz manipulations | No peer-reviewed full report verified; cannot be generalized to all speech, ages or listening settings |
| PSY-P07 | S13 | Kumar et al. 2008 validated multivariate unpleasantness model on stimulus set with 2.5–5.5 kHz and 1–16 Hz region | Model specificity; no universal fear or sales response |
| PSY-P08 | S14, S15 | Controlled auditory looming paradigms show processing bias from intensity and/or individualized spectral-motion cues | Not a universal attentional capture method; do not generate fake imminent hazards |
| PSY-P09 | S16 | Conceptual auditory attention review describes selective processing and competition | Direct effect size or advertising novelty onset not established by that source alone |
| PSY-P10 | S18 | Edworthy et al. 1991 directly tested acoustic parameters affecting perceived warning urgency | Perceived urgency is not true emergency priority or safety certification |
| PSY-P11 | S19 | 2025 Zurich pre/post n=77: sound appeal improved while low/medium priority recognition declined | Affective preference cannot be a proxy for alarm safety |
| PSY-P12 | S20, S21 | Peer-reviewed accepted-version Cambridge work: 90 commercial sonic logos, N=1860, recognition and sung recall vary; separate 2022 study shows context-dependent ad attitude | Neither proves increased sales, revenue, or universal distinctiveness |
| PSY-P13 | S22 | 2024 three-study paper: sex-dependent association of F0 with rated attractiveness; average-voice manipulation did not improve attractiveness | Voice F0 not EQ, formant relations null; cannot offer a universal pitch attractiveness recipe |
| PSY-P14 | S10 + доп. источник | Supplementary 2016 phonation analysis: true whispered vowels lack periodic vocal-fold vibration and thus conventional F0 | Original studio 100–140 Hz history is not proof of an F0 in true whisper; whispery voiced speech is different |
| PSY-P15 | S10 | Scream roughness literature analyzes modulation and spectrotemporal features rather than one universal peak | No evidence for a unique female scream frequency of 2400 Hz |
| PSY-P16 | S07 + доп. источник | WHO safe-listening advice addresses exposure; NIDCD education describes age-related loss patterns | No evidence that 15 kHz alone identifies listeners' ages or reliably targets young audiences |
| PSY-P17 | S23, S24 | 2018 ASMR psychophysiology and 2025 audiovisual/nature comparison report individual and condition-dependent changes | Not a medical or universal relaxation effect |
| PSY-P18 | S26 | 2026 systematic review covered 10 heterogeneous interventions in young adults, including both music and binaural beats | Not proof that binaural beats alone treat anxiety or control cognition |
| PSY-P19 | S27, S28, S29, S30 | 2026 review 39 studies supports annoyance/sensitivity with moderate certainty; other outcomes very low. 2023 double-blind 72h crossover n=37 found no effect on tested outcomes; 2026 n=36 cortisol study reported an association | No universal physiological effects; no attempts to reproduce hazardous exposure |
| PSY-P20 | S31 | ICNIRP 2024 statement reviews airborne ultrasound exposure limits and evidence gaps | No assumption inaudible equals harmless, no operating instructions |
| PSY-P21 | S32 | 2020 Acoustical Society of America policy warns about permanent hearing loss and urges safeguards | Not an engineering recipe or proof of a commercial use-case |
| PSY-P22 | S33 | 2025 review 24 papers found voice-acoustic cues interact with context/demographics and sparse external validity | No EQ frequency guarantees trustworthiness or buying |
| PSY-P23 | S25 | 2026 two experiments n=370 Chinese students report subtle thirst-goal contingent masked prime effects | No general covert influence recipe; hidden manipulation excluded from client materials |
| PSY-P24 | S34 | 2025 visual lightness and elevation bias ambiguity decisions for 'your car'; visual size condition null | No universal mapping to emotion across languages |

## Проверка 34 библиографических объектов

| ID | Проверенное публичное обозначение | Доступный уровень свидетельства |
|---|---|---|
| S01 | [ISO 226:2023 — Normal equal-loudness-level contours](https://www.iso.org/standard/83117.html) | PUBLISHER_ABSTRACT_OR_LISTING |
| S02 | [ITU-R BS.1770-5 — Algorithms to measure audio programme loudness and true-peak audio level](https://www.itu.int/rec/R-REC-BS.1770/en) | PUBLISHER_ABSTRACT_OR_LISTING |
| S03 | [EBU R 128 — Loudness normalisation and permitted maximum level of audio signals](https://tech.ebu.ch/publications/r128) | PUBLISHER_ABSTRACT_OR_LISTING |
| S04 | [IEC 60268-16:2020 — Objective rating of speech intelligibility by speech transmission index](https://webstore.iec.ch/en/publication/26771) | PUBLISHER_ABSTRACT_OR_LISTING |
| S05 | [ITU-R BS.1116-3 — Methods for the subjective assessment of small impairments in audio systems](https://www.itu.int/rec/R-REC-BS.1116-3-201502-I/en) | PUBLISHER_ABSTRACT_OR_LISTING |
| S06 | [ITU-R BS.1534-3 — Method for the subjective assessment of intermediate quality level of audio systems](https://www.itu.int/rec/R-REC-BS.1534-3-201510-I/en) | PUBLISHER_ABSTRACT_OR_LISTING |
| S07 | [WHO — Deafness and hearing loss: Safe listening](https://www.who.int/news-room/questions-and-answers/item/deafness-and-hearing-loss-safe-listening) | PUBLISHER_ABSTRACT_OR_LISTING |
| S08 | [WHO global standard for safe listening venues and events](https://www.who.int/publications/i/item/9789240043114) | PUBLISHER_ABSTRACT_OR_LISTING |
| S09 | [WHO Environmental noise guidelines for the European Region](https://www.who.int/publications/i/item/9789289053563) | PUBLISHER_ABSTRACT_OR_LISTING |
| S10 | [Human Screams Occupy a Privileged Niche in the Communication Soundscape](https://pmc.ncbi.nlm.nih.gov/articles/PMC4562283/) | SEARCH_INDEXED_ABSTRACT_OR_EXCERPT |
| S11 | [Acoustic estimation of voice roughness](https://link.springer.com/article/10.3758/s13414-025-03060-3) | PUBLISHER_ABSTRACT_OR_LISTING |
| S12 | [Psychoacoustics of chalkboard squeaking — ASA lay-language summary](https://acoustics.org/pressroom/httpdocs/162nd/Oehler_4pPP6.html) | PUBLISHER_ABSTRACT_OR_LISTING |
| S13 | [Mapping unpleasantness of sounds to their auditory representation](https://pubmed.ncbi.nlm.nih.gov/19206807/) | SEARCH_INDEXED_ABSTRACT_OR_EXCERPT |
| S14 | [Frontal cortex selectively overrides auditory processing to bias perception for looming sonic motion](https://pmc.ncbi.nlm.nih.gov/articles/PMC6898789/) | SEARCH_INDEXED_ABSTRACT_OR_EXCERPT |
| S15 | [Asymmetries in behavioral and neural responses to spectral cues demonstrate the generality of auditory looming bias](https://pmc.ncbi.nlm.nih.gov/articles/PMC5594652/) | SEARCH_INDEXED_ABSTRACT_OR_EXCERPT |
| S16 | [Defining attention from an auditory perspective](https://pmc.ncbi.nlm.nih.gov/articles/PMC9712589/) | SEARCH_INDEXED_ABSTRACT_OR_EXCERPT |
| S17 | [Attention, Musicality, and Familiarity Shape Cortical Speech Tracking at the Musical Cocktail Party](https://pmc.ncbi.nlm.nih.gov/articles/PMC10634879/) | SEARCH_INDEXED_ABSTRACT_OR_EXCERPT |
| S18 | [Improving auditory warning design: relationship between warning sound parameters and perceived urgency](https://pubmed.ncbi.nlm.nih.gov/1860703/) | SEARCH_INDEXED_ABSTRACT_OR_EXCERPT |
| S19 | [User-Centered Redesign of Monitoring Alarms: A Pre-Post Study on Perception, Functionality, and Recognizability Following Real-Life Clinical Implementation](https://pubmed.ncbi.nlm.nih.gov/41373249/) | SEARCH_INDEXED_ABSTRACT_OR_EXCERPT |
| S20 | [The Recall and Recognition of Sonic Logos](https://www.repository.cam.ac.uk/items/903c50f3-6d66-4721-af94-7c037073b139) | REPOSITORY_INDEXED_ABSTRACT_HTTP_429_ON_DIRECT_OPEN |
| S21 | [Small sounds, big impact: sonic logos and their effect on consumer attitudes, emotions, brands and advertising placement](https://www.sciencedirect.com/science/article/pii/S1061042122000129) | PUBLISHER_INDEXED_ABSTRACT_HTTP_403_ON_DIRECT_OPEN |
| S22 | [No evidence that averaging voices influences attractiveness](https://pubmed.ncbi.nlm.nih.gov/38714709/) | SEARCH_INDEXED_ABSTRACT_OR_EXCERPT |
| S23 | [More than a feeling: Autonomous sensory meridian response (ASMR) is characterized by reliable changes in affect and physiology](https://pmc.ncbi.nlm.nih.gov/articles/PMC6010208/) | SEARCH_INDEXED_ABSTRACT_OR_EXCERPT |
| S24 | [More relaxing than nature? The impact of ASMR content on psychological and physiological measures of parasympathetic activity](https://pmc.ncbi.nlm.nih.gov/articles/PMC12060867/) | SEARCH_INDEXED_ABSTRACT_OR_EXCERPT |
| S25 | [Goal-Driven Effects of Masked Priming in Advertising: How Word, Image, and Audio Priming Shape Consumer Brand Choices](https://pubmed.ncbi.nlm.nih.gov/41930729/) | SEARCH_INDEXED_ABSTRACT_OR_EXCERPT |
| S26 | [Music and binaural beat interventions for young adults: A systematic review of effects on anxiety, sleep, and cognition](https://pubmed.ncbi.nlm.nih.gov/41656644/) | SEARCH_INDEXED_ABSTRACT_OR_EXCERPT |
| S27 | [Nonauditory Effects of Infrasound and Low-Frequency Noise in Humans: A Systematic Literature Review](https://pubmed.ncbi.nlm.nih.gov/42976015/) | SEARCH_INDEXED_ABSTRACT_OR_EXCERPT |
| S28 | [The Health Effects of 72 Hours of Simulated Wind Turbine Infrasound: A Double-Blind Randomized Crossover Study in Noise-Sensitive, Healthy Adults](https://pubmed.ncbi.nlm.nih.gov/36946580/) | SEARCH_INDEXED_ABSTRACT_OR_EXCERPT |
| S29 | [Can expectations produce symptoms from infrasound associated with wind turbines?](https://pubmed.ncbi.nlm.nih.gov/23477573/) | SEARCH_INDEXED_ABSTRACT_OR_EXCERPT |
| S30 | [Infrasound exposure is linked to aversive responding, negative appraisal, and elevated salivary cortisol in humans](https://pubmed.ncbi.nlm.nih.gov/42125313/) | SEARCH_INDEXED_ABSTRACT_OR_EXCERPT |
| S31 | [Validity of the 1984 Interim Guidelines on Airborne Ultrasound and Gaps in the Current Knowledge](https://doi.org/10.1097/hp.0000000000001800) | PUBLISHER_ABSTRACT_OR_LISTING |
| S32 | [Acoustical Society of America policy on Acoustic Hailing Devices (2020)](https://acousticalsociety.org/asa-adopts-policy-on-acoustic-hailing-devices/) | PUBLISHER_ABSTRACT_OR_LISTING |
| S33 | [How do voice acoustics affect the perceived trustworthiness of a speaker? A systematic review](https://pmc.ncbi.nlm.nih.gov/articles/PMC11931160/) | SEARCH_INDEXED_ABSTRACT_OR_EXCERPT |
| S34 | [Influence of simple crossmodal correspondence on interpretation of spoken intent](https://pmc.ncbi.nlm.nih.gov/articles/PMC12568907/) | SEARCH_INDEXED_ABSTRACT_OR_EXCERPT |

## Неизменные запреты и критерии следующего допуска

Никакого «лечебного» эффекта аудио, универсального внушения доверия частотой EQ, скрытых манипуляций, обещания контроля поведения, опасных инфра-/ультразвуковых тестов, воздействия тревогой или рекламы направленных высокоинтенсивных сигналов. Нормативы измерения не подтверждают произвольные коммерческие KPI. Уровень в LUFS не даёт измеренного SPL у слушателя.

Машинная проверка в CI:

```bash
python tools/check_psy_source_claim_audit.py validate
python -m unittest tools.tests.test_psy_source_claim_audit -v
```

**Следующая незакрытая научная работа:** выборочная независимая полнотекстовая ревизия наиболее рискованных P06, P09, P11, P13, P19, P23 и P24; затем безопасный экспериментальный стенд без людей из Issue #120, но без публикации результатов, которых ещё нет.

## Поправка после выборочного чтения первоисточников (30.11.2026)

[PSY-VERIFY-002: семь приоритетных первоисточников](PSY_VERIFY_002_PRIORITY_SOURCE_REVIEW_2026-11-30.md) уточняет клинический сигнал P11: высокий приоритет распознавался **лучше**, несмотря на снижение узнаваемости низкого и среднего. В P13 усреднение голоса снижало различимость без значимого роста привлекательности; в P23 повышение частоты повторений не дало значимого отличия. Эти данные уточняют предыдущую документарную сводку без притворной полной научной приёмки.
