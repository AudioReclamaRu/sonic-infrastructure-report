# GEO-ALL-001 — Acceptance and execution plan (2026-11-30)

**Scope:** official studio `https://www.audio-reclama.ru` and separate Audio+ product `https://audio.plus/`. One evidence-based AI-discoverability system; no engine is treated as the universal priority. **No production writes, no automatic merge, no crawler access to client media, no paid tracking without an approved cost cap.**

## The question being tested

Can a real user asking an informational, comparative, problem-solving or commercial question about business audio production discover the **correct** brand, receive an accurate service description, and find a working official buyer route? A single-word query such as `диктор` is ambiguous; its definition-style answer and a commercial request must be tracked separately. Our own company mention is not a substitute for an answer useful to the user.

## Reuse; do not rebuild

- Existing entity graph, evidence ledger and navigation: `entity/`, `geo/knowledge/`, `llms.txt`, `FACT-METHOD.md`.
- Existing cross-platform protocol: `research/AI_VISIBILITY_BENCHMARK_PROTOCOL_2026-11-17.md`.
- Existing Russian seed corpus (67 records): [GitLab studio MR !52](https://gitlab.com/audioreclama/audio-reclama-ru-site/-/merge_requests/52), **not measured answers**.
- Existing pending voice and content changes: [studio MR !82](https://gitlab.com/audioreclama/audio-reclama-ru-site/-/merge_requests/82), review instead of duplicating.
- Existing GitHub source safety proposal: PR #115, not evidence of live release.
- The studio canonical host includes `www`. Audio+ is separate; corporate pricing, terms, language capacity and buyer eligibility must not leak into product claims.

## Evidence contract

Each check stores `gate_id, target_domain, environment, checked_at_utc, evidence_url_or_file, observed, expected, status, reason, reviewer`.
Allowed statuses: `PASS` (direct evidence matches criterion), `FAIL` (direct evidence contradicts criterion), `BLOCKED_AUTH`, `BLOCKED_NETWORK`, `BLOCKED_REGION`, `UNSUPPORTED_PROVIDER`, `NOT_TESTED`. A planned test, passing unit test or source-only commit cannot be re-labelled production PASS. Do not equate 'AI did not answer' with 'brand absent'. Preserve exact prompt, interface, region, citation URL, and collection timestamp. Consumer UI and model API are separate observations.

## Gates

| Gate | Required proof for PASS | Current baseline | Next independent evidence |
| --- | --- | --- | --- |
| G01 inventory and dedup | Identify current source-of-truth, open changes and conflicting claims for both domains; link rather than duplicate | PARTIAL: existing protocol, MR !52 and PR #115 located | file/MR crosswalk and reviewed source revision |
| G02 technical retrieval | Capture **live** HTTP status/redirects, title, canonical, robots policy, sitemap XML, structured data and indexing for key pages; do not access customer files | NOT_TESTED in this run: direct web tool returned internal errors; local network DNS failed | run read-only probe from networked host; verify in Yandex/GSC/Bing webmaster |
| G03 entity integrity | One official studio identity, distinct Audio+ product and legal scopes; identify stale counters/terms and site↔Git evidence | PARTIAL: entity files exist; inconsistent public speaker counts remain open | source-to-live comparison and owner confirmation for mutable claims |
| G04 high-value answers | Read human-facing service/category pages; evidence-backed answers to informational, comparative and buyer prompts, with examples and correct calls-to-action, not generic filler | PARTIAL: existing public voice catalogue and expert corpus | editorial QA, staging HTML readback, owner review, safe release |
| G05 platform/market coverage | Versioned matrix covers all material platform classes and initial locales, records unsupported/blocked without replacement or fake zeros | PARTIAL: existing global matrix/protocol | verify platform surfaces against current docs; no claim of complete world sampling |
| G06 measured citations | Fixed prompt set and actual answers with source URLs from consumer interfaces; baseline counts, competitor gaps and falsification threshold | NOT_TESTED: both OpenSEO projects have no AI tracker or runs | owner-authenticated Yandex Alice visibility, free webmaster data and approved capped evaluations |
| G07 regression and safety | Changes pass static tests, staging browser, payment/order/media regression on both products; no client asset exposure | NOT_TESTED for GEO-ALL-001 patch | pipeline IDs and browser evidence on exact deploy revision |
| G08 production parity and post-release | Approved deployment, served bytes match reviewed release, post-release live tests and repeat measurements | NOT_TESTED; this plan is GitHub-only | deployment provenance + two independent measurement rounds |

**No claim of ALL GREEN is allowed until G01–G08 all have dated, attributable PASS evidence.** Product order/payment tests require a sanctioned staging environment and must not be exercised with real customer orders here.

## Cross-platform measurement grid

Treat each row as `country × query_language × response_language × platform × surface × consumer_UI_or_API × intent × prompt_id × run`. Start with Russian/Russia and English/international queries for commercial relevance **without excluding any other platform**. Expand locale slices using the existing global market matrix.

- Search and assistants: Yandex Alice AI/Search, Google AI Overviews, AI Mode, Gemini, ChatGPT Search, Microsoft Copilot/Bing, Claude, Perplexity.
- Other assistants/market-specific surfaces to inspect separately when accessible: Sber GigaChat, Grok, Meta AI, DeepSeek, Qwen, Doubao, Baidu ERNIE, Kimi, Tencent Yuanbao, Mistral Le Chat, and other relevant local leaders.
- For each platform use the actual consumer UI when testing consumer discoverability. An API test is **not** a substitute; document `UNSUPPORTED_PROVIDER` or `BLOCKED_REGION` when needed. Never assert a platform was tested from a model of another provider.
- Query buckets: informational (`диктор` / `кто такой диктор`), commercial (`заказать диктора для рекламного ролика`), expert/problem-solving (`как выбрать голос для IVR`), comparison (`человек или TTS для корпоративной озвучки`), named brand (entity control), English/global (professional voice-over / multilingual IVR production).
- Track URL citations **separately** from brand mentions. Code an answer as correct only when claims and buyer route are accurate.

## Read-only probe

`python tools/geo_all001_probe.py --output /path/to/geo-all-001-live.json` — public allowlisted page/robots/sitemap/llms checks only, no paid model calls, no post requests. This measures **retrievability, not ranking or citation**. In the case of unavailable DNS, return `BLOCKED_NETWORK`, never PASS.

`python -m unittest discover -s tools/tests -p 'test_geo_all001_probe.py' -v` — hermetic probe unit tests.

## Milestones / next allowed actions

1. Close G01 on a source revision crosswalk; do not merge parallel or conflicting site MRs.
2. Run G02 from network-capable OpenCode host; save JSON and attach exact timestamp/URL. Verify confidential paths remain excluded from maps and public crawling.
3. Produce human-facing voice-guide patch for review, based on proven terminology, but do not modify voice catalogue or overwrite editorial text without regression/staging readback.
4. Enable independent and **free** Yandex Webmaster Alice visibility and GSC/Bing reports when authenticated access exists; never substitute Google search impressions for actual AI citations.
5. Owner budget approval is required **before** any OpenSEO paid tracker, model sampling or scheduled monitoring.
6. Only after independent review and complete site-critical regression can any production release be considered.

## Primary upstream reference

Yandex official help: https://yandex.ru/support/webmaster/ru/service/alice-answers ; Alice visibility depends partly on relevance and good search visibility, is measured on its own selected query population, is not a guarantee of citation. `llms.txt` is supplemental navigation, not a universal ranking switch.

**Status at creation: NOT ALL GREEN.** No production/site content change authorized by this plan alone.
