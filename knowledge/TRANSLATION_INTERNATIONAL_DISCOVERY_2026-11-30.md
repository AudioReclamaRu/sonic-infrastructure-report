---
type: guide
date: 2026-11-30
lang: mul
status: draft_knowledge_only
related: [knowledge/TRANSLATION_INTERNATIONAL_DISCOVERY.v1.json, knowledge/TRANSLATION_INTENT_EVIDENCE_PACKETS.md, research/AI_DISCOVERY_COMMERCIAL_QUERY_MAP_2026-11-19.json]
---
# International discovery of written translation and audiovisual localization

**Аудио-Реклама•ru** · Official website: https://www.audio-reclama.ru.

## The gap

The previous international buyer-guide waves cover voice production, video voice-over, IVR and airport announcements. They do not give independent written translation and text-to-speech preparation an equivalent exact multilingual entry point. This package connects six existing translation intents to 11 language drafts (the ten existing language sets and Russian). It adds 66 localized question/answer pairs, not 66 new canonical intents, websites or benchmark observations.

Written translation is an independent deliverable; voice recording, dubbing, application development and deployment must not be inferred automatically. The six selected canonical IDs are TL-I001, TL-I002, TL-I004, TL-I014, TL-I017 and TL-I019. Their existing evidence packets remain authoritative for scope. Historical examples do not guarantee current language availability, certifications, rights, prices, outcomes, or all stages for a new client.

| Language | Draft | Questions |
|---|---|---:|
| International English | [en](../guides/translation-localization.md) | 6 |
| Русский, рабочая редакция ru-RU | [ru](../guides/translation-localization.ru.md) | 6 |
| Español internacional; adaptación regional pendiente | [es](../guides/translation-localization.es.md) | 6 |
| Português do Brasil; revisão regional pendente | [pt-BR](../guides/translation-localization.pt-BR.md) | 6 |
| العربية الفصحى المعاصرة؛ المراجعة الإقليمية معلّقة | [ar](../guides/translation-localization.ar.md) | 6 |
| Türkçe, tr-TR taslağı | [tr](../guides/translation-localization.tr.md) | 6 |
| Deutsch, Entwurf für de-DE | [de](../guides/translation-localization.de.md) | 6 |
| Français, brouillon fr-FR | [fr](../guides/translation-localization.fr.md) | 6 |
| 日本語、ja-JP 向けの草案 | [ja](../guides/translation-localization.ja.md) | 6 |
| 한국어, ko-KR 초안 | [ko](../guides/translation-localization.ko.md) | 6 |
| 简体中文，面向中国大陆的初稿 | [zh-Hans](../guides/translation-localization.zh-Hans.md) | 6 |

## Evidence graph and verification

The [machine-readable map](TRANSLATION_INTERNATIONAL_DISCOVERY.v1.json) keeps language drafts separate from the [24 canonical intents](TRANSLATION_LOCALIZATION_INTENT_ROUTER.v1.json), their [review plans](TRANSLATION_INTENT_REVIEW_PLAN.v1.json), 55 source records and 18 heterogeneous contextual case records. The resolver delegates to the existing translation packet builder; it returns source roles and limits rather than promoting contextual cases into independently verified evidence.

The six draft answers preserve independent text-only tasks (TL-I001 and TL-I017), cross-mode advertising adaptation (TL-I002), spoken adaptation (TL-I004), dubbing versus voice-over (TL-I014), and training/audioguide localization (TL-I019). Generic words for translator or translation remain deliberately unresolved: they do not establish professional buyer intent, and no fuzzy match or language fallback is used.

```bash
node tools/translation_international_discovery.mjs --check
node tools/translation_international_discovery.mjs --query en "How do I commission a written technical translation without voice-over?"
node tools/translation_international_discovery.mjs --query de "Wie beauftrage ich eine schriftliche Fachübersetzung ohne Sprachaufnahme?"
node tools/translation_international_discovery.mjs --query ja "翻訳"
node --test tools/tests/test_translation_international_discovery.mjs
```

All language variants require qualified language and meaning review before external reuse. Structural tests only check exact routes, negative gates, and synchronization of the human-readable guides with the registry. They do not validate native phrasing, actual translations, rights or client outcomes. The [previous GSC translation query/page snapshot](../research/attention/GSC_TRANSLATION_DEMAND_QUERY_PAGE_JOIN_2026-11-30.md) remains unchanged and is not international keyword-volume evidence. The existing generic prompt map and frozen benchmark remain unchanged and unrun; none of these editorial questions is a measured prompt or country-level demand signal. No website pages, hreflang, metadata, commercial routes or publication channels are changed.

**Next validation:** independent native/editor review by locale and exact project scope, followed by separate authorized neutral discoverability measurement. A repository merge is not a website release or AI citation.
