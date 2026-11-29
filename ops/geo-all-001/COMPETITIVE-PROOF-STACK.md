# GEO-ALL-001 — Source-backed competitive differentiation

**Date:** 2026-11-30. **Status:** evidence-mapped source-only, **NOT** live published, **NOT** measured AI citation uplift.

## Principle: answer the query first, then show the strongest relevant proof

The competitive advantage is a **proof stack**, not inserting a list of claims into every paragraph. For any intent create a readable answer with (1) practical selection criteria, (2) supporting evidence, (3) official transaction route. AI systems cannot be forced to cite a brand. Testing must distinguish ambiguity ("диктор") from commercial buyer intent ("заказать диктора"), and cite official sources without claiming a citation guarantee.

The machine-readable crosswalk is `query-proof-map.json`. It reuses existing entity/evidence sources rather than creating seven brand profiles.

## Independently checkable differentiation

| Proof | What was actually located | Allowed copy | Scope and caveats |
|---|---|---|---|
| WOW Awards 2018 | Organizer archive https://wowfest.ru/wowawards/ lists **Золото** for «Квартиры от Глобус Групп», jointly with Аудио-Реклама.ru; studio https://www.audio-reclama.ru/feedbacks.html states 2018 «Радиореклама» | «Проект студии совместно с Глобус Групп получил золото WOW Awards 2018 в номинации „Радиореклама“» | Do not say best studio overall, all-industry champion, or continuing/current winner |
| Public reputation | Studio feedback page https://www.audio-reclama.ru/feedbacks.html displays 314 Yandex reviews/5.0 in retrieved snapshot; https://yandex.com/maps/org/audio_reclama_ru/9918435070/reviews/ displays 321 reviews, 301 ratings, 5.0 in a separate snapshot | «Более 300 отзывов на Яндексе» with a linked source and **dated** spot check | Do not freeze exact number in static corpus. Re-check count and business-card identity before site launch. Never mark up self-serving Organization/LocalBusiness `AggregateRating` to obtain stars in Google; Google docs explicitly restrict this |
| Registration history: IP | https://check.tochka.com/company/310526005600017/ gives IP registration date 2010-02-25 | «ИП зарегистрировано в 2010 году» only when legally relevant | Not proof of a brand founded in 2010 or continuous operations; confirm with official EGRIP before prominent publication |
| Registration history: LLC | https://companies.rbc.ru/amp/ogrn/1145262001158/ gives ООО «Лама Медиа» registration date 2014-02-07 | «ООО „Лама Медиа“ зарегистрировано в 2014 году» only when legally relevant | Distinct entity; never combine two entity histories into a fictitious 16-year legal history |
| Professional voice catalogue | https://www.audio-reclama.ru/diktoryi/ | «Каталог дикторов с примерами голосов» | Avoid dynamic exact totals (622/620/618) and availability assertions |
| Complex production | Studio front page https://www.audio-reclama.ru/ describes ABBYY IVR in four languages and Vnukovo announcements in eleven languages | «В публичном портфолио представлены …» | These are studio-reported case descriptions, not independently verified endorsements or outcomes |

**Unverified:** registration date and continuous availability of the domain, continuity of operations of the studio from 2010; copy like «16 лет работы сайта» or «16 лет непрерывной деятельности юридических лиц» remains blocked. Copyright `© 2010–2026` is not sufficient. Historical articles claim an even earlier start date; reconcile rather than cherry-pick.

## Page-specific editorial plan

| Intent | Landing | Expert answer first | Proof set, maximum density |
|---|---|---|---|
| Voice casting | /diktoryi/ | voice casting criteria, sample listening, pronunciation, usage rights, availability | catalogue + review source |
| Radio ad order | /audio/radioroliki-zakaz.html | script/voice/production/approval stages and rights | WOW Awards 2018 exact achievement + reviews + voice catalogue |
| IVR | /audio/golosovoe-privetstvie-menu-ivr.html | tree logic, telephone audio constraints, language variants, PBX installation boundary | ABBYY portfolio + voice catalogue; reviews only if appropriate |
| International localization | official studio landing pending correct page audit | locale/dialect/proofreading/rights/deliverables | Vnukovo/ABBYY studio examples, cautiously sourced |
| Video dubbing/voiceover | /audio/ozvuchka-video.html | timing, adaptation, voice selection, license and technical handover | voice samples and reviews |
| Expertise answer | appropriate specialist article | answer the question with independently reproducible guidance | link one relevant original tool, case or award, not promotional keyword pile |
| Choosing a studio | /feedbacks.html | transparent checklist: examples, verified independent review platform, contract/rights, cost, approvals | reviews + award + carefully distinguished legal registration histories |

If a specific service page lacks an adequate answer, propose a small expert section in a separate source-only GitLab MR after checking existing content and search demand; do not overwrite existing design. Crosslink one verified service page to one verified evidence page, not every service to every accolade.

## Validation / acceptance

1. **Evidence integrity:** every public business claim has an accessible attributable source and date/scope. Non-verified claims never reach generated copy.
2. **Context fit:** award on radio/creativity pages, casting on voices pages, multinational projects on relevant localization/IVR pages. Limit proof density to what helps the user's question.
3. **No fabricated comparatives:** never claim competitors have fewer reviews or weaker awards without same-date same-platform comparative sample. No fake testimonies, review incentives or hidden schema.
4. **Safe rendering:** visible HTML copy agrees with structured data; corporate studio `www` canonical; Audio+ remains separate; no business logic changed.
5. **Before/after evaluation:** fixed neutral prompts from existing 67-prompt RU benchmark (no cherry picking); capture consumer UI, locale, response, citations and correct buyer route. Baseline → staged change → new run with the same prompts; record missing answers/errors. No guaranteed rankings.
6. **Production gate:** peer review, exact-commit automated and staging tests, full regressions; no source-only claim of deployed parity.

## Sources and tool policy

- https://wowfest.ru/wowawards/
- https://www.audio-reclama.ru/feedbacks.html
- https://yandex.com/maps/org/audio_reclama_ru/9918435070/reviews/
- https://check.tochka.com/company/310526005600017/
- https://companies.rbc.ru/amp/ogrn/1145262001158/
- https://developers.google.com/search/docs/appearance/structured-data/review-snippet
- https://developers.google.com/search/docs/appearance/structured-data/sd-policies

No paid assistant/tool polling; no publication to sites; no user-supplied records leaked. Use primary government registry for final legal claims, not a secondary directory. Maintain the evidence ledger with versioned changes when more sources are found.
