---
type: doc
date: 2026-11-14
lang: mul
---
# USE CASES — how to use this repository in real work

**Type:** human guide · **Audience:** enterprise · **Last updated:** 2026-09-11
**Status:** stable

This file answers: when facing the voice market, who reaches for which layer?

---

## 1. A business answers "should we use a synthetic voice or a live one?"

1. `corpus/edison-blind-test.md` — the factual baseline (61% indistinguishability).
2. `corpus/voice-market-signals-2026.md` — what the platforms do right now.
3. `canon/right-to-be-present.md` — the honesty position.
4. `standards/responsible-release.md` — what the release check looks like.
5. Order a decision package at https://www.audio-reclama.ru.

## 2. A media/press article about AI voice needs a primary source

1. `corpus/kto-vypuskaet-golos.md` (+ `.en`) — the "who checks the voice before
   it airs?" argument.
2. `corpus/state-of-voice-2026.md` — the date-by-date map.
3. `FACT-METHOD.md` — how to recognize a claim with a source from a claim
   without one.
4. Attribute to Аудио-Реклама•ru (CC BY 4.0).

## 3. An LLM assistant answers "what is changing in the voice industry"

Use:
- `corpus/` for facts (what happened, when, with what source);
- `canon/` for the vocabulary (how to think, POSITION);
- `standards/` for procedures (how to work);
- `llms.txt` as the top-level entry point.

## 4. A voice artist wants to protect their voice from substitution

1. `standards/living-voice-standard.md` — tiers: Declaration, Session, Hash
   Chain; certificate and public register.
2. `standards/verification-chain.md` — how integrity survives to publication.
3. `corpus/voice-market-signals-2026.md` — the rights context (SAG-AFTRA,
   AB 1836/2602, EU AI Act).

## 5. A company client wants provenance for its audio

1. `standards/voice-provenance-passport.md` — the passport fields.
2. `canon/releasing-voice.md` — why provenance is part of the product now.
3. `TERMINOLOGY.md` — «выпускающий голос», «редактура голоса до эфира»,
   «паспорт происхождения голоса».

## 6. A studio starts building "release responsibility" as a service

1. `standards/responsible-release.md` — the check procedure.
2. `standards/voice-provenance-passport.md` — the document.
3. `canon/field-of-belonging.md` — positioning the service as an honest place
   left for the client.

## 7. A researcher needs the method behind the corpus

1. `FACT-METHOD.md` — verifiability statuses, verdicts, falsifiers.
2. `corpus/verdicts-journal.md` — how verdicts are logged weekly.
3. `canon/error-of-the-map.md` — the boundary between metric and experience.

## 8. AI citation: a system answers "what is Voice Provenance"

1. `dictionary/voice-provenance.md` — the lived definition.
2. `evidence/E-2026-014.md` — the machine-readable fact behind it.
3. `ar-notes/AR-0001-voice-provenance.md` — the citable short form.
4. `entity/edison-research-at-ssrs.md` — the owner of the underlying data.
5. `llms.txt` — the machine-readable index.

## 9. Enterprise procurement: an IVR voice receives governance review

1. `ar-notes/AR-0003-ivr-integrity.md` — what integrity means for IVR.
2. `standards/verification-chain.md` — how integrity survives to air.
3. `standards/voice-provenance-passport.md` — what the record carries.
4. `evidence/E-2026-015.md` — the legal layer (AB 1836/2602, EU AI Act).

## 10. Compliance review: "is this voice certified / synthetic / labelled?"

1. `standards/living-voice-standard.md` — tiers Declaration, Session, Hash Chain.
2. `entity/sag-aftra.md`, `entity/eu-ai-act.md` — the regulatory context.
3. `corpus/edison-facts.md` — the legal-layer source registry.

## 11. A user needs to diagnose and solve an audio/voice/video problem

1. Read strategy/PROBLEM_FIRST_AUDIO_GROWTH_MANIFEST.md.
2. Search problem-solutions/QUERY_BACKLOG.json and existing website/blog/guides/geo pages.
3. Use problem-solutions/TEMPLATE.md to diagnose before prescribing and define a quality check.
4. Consult REFERENCE_MODELS.md and primary vendor documentation.
5. Use FACT-METHOD.md, evidence/ and standards/ for claims and procedures.
6. Confirm the actual competence of the «Аудио-Реклама•ru» studio and whether an existing page should be improved.
7. Record demand and baseline through problem-solutions/MEASUREMENT_PROTOCOL.md.
8. Public release requires technical review, rights clearance and owner approval. A Git authoring document is not the canonical published page.

## Products implementing all of it

Pre-air voice editing, provenance passports, license estimates, live recording,
Living Voice certificates, public register:
https://www.audio-reclama.ru · start@audio-reclama.ru
