---
type: research_report
date: 2026-12-12
lang: en
status: partial_checksum_and_source_provenance_open
related:
  - ops/ai-discoverability/WORK_QUEUE.json
  - ops/ai-discoverability/AGENT_CONTRACT.json
  - research/RELAY_DZEN_CORPUS_TASK_STATUS_2026-11-26.md
---

# AI-DISC-2026-008: pinned Dzen archive recheck (2026-12-12)

## Scope and source identity

This read-only audit used the archive at commit `730d9616a62719ad6ca23fb84e21bb9cc9cb3ba8` in `AudioReclamaRu/prime-lad-planetary-digital-twin`. The archive directory is absent from the repository's current `main` commit `746a9f7f4a79c9fbb3bc4d7d87eaa897ea1a084b`; the pinned commit was checked out separately for verification. No files were written to the source repository and no corpus files were copied into this repository.

## Recomputed structural totals

- 355 publication records and 355 unique IDs/canonical URLs: 153 articles, 172 videos, 30 shorts.
- 355 Markdown post files; 641 unique image URLs in normalized `_image_entries`, all 641 listed in the asset manifest and present locally with matching asset hashes.
- 42 link rows and 42 unique URLs.
- The reported 750,319 body-character total matches UTF-16 code units. Counting Unicode code points in Python gives 750,043; the archive does not name its counting convention.
- All 26 structural categories in the pinned validation report were independently rechecked and passed. This validates internal structure and consistency, not source truth or retrieval provenance.

## Checksum result

The canonical verifier examined all 1,010 entries: 1,006 match exactly, three match only after reversing Git's LF checkout normalization (`assets/manifest.csv`, `evidence/inaccessible_items.csv`, `links.csv`), and one remains mismatched (`publications.csv`). The manifest expects `a96bcc805bee019b7b9428ad301d48d659da6f68943652ddac5400e664340f69`; both the checked-out file and the raw Git blob at the pinned commit hash to `37a1cb96b7f64655af3ee17b0bd7e75cf70ce533efe8f4fc0654c28054b86238`. Git attributes specify LF checkout for this CSV. Tested LF/CRLF and final-newline variants do not produce the manifest hash. The audit cannot identify which side is wrong or explain the mismatch from this commit alone.

The verifier exits nonzero on this known mismatch. Its seven existing synthetic regression tests pass, confirming that exact matches, line-ending normalization, mismatches, missing/unlisted files and unsafe paths are distinguished as intended.

## Current public-source spot check

The public Dzen article [`aeT_vIRoKzDjEoS8`](https://dzen.ru/a/aeT_vIRoKzDjEoS8) loaded on 2026-12-12. Its visible title and channel match the pinned archive record. The current page labels it “7 months”; `publications.csv` records `2026-11-17T20:06:50.539Z`, which is only several weeks before the current observation. This conflict is unresolved and is not used to replace either date. One live page confirms only that one current page is accessible and title-matched; it does not prove complete coverage or the archived extraction history.

The pinned `evidence/retrieval_log.jsonl` contains 1,002 events, all carrying the same timestamp `2026-11-26T15:13:34.652Z`. It lists per-publication fetch URLs, but a single shared timestamp and repository-authored log do not independently establish when each source page was retrieved.

## Decision and limits

Keep the existing queue item at `partial_output_available`. The source's own report says that the 172 video and 30 short records contain public titles/descriptions, not transcripts. The checksum discrepancy and date/retrieval provenance questions also remain open. No transcript-based claim, independent professional review, public release, or publication receipt is established by this audit.

## Evidence

- [Pinned archive commit](https://github.com/AudioReclamaRu/prime-lad-planetary-digital-twin/commit/730d9616a62719ad6ca23fb84e21bb9cc9cb3ba8)
- [Pinned archive README](https://github.com/AudioReclamaRu/prime-lad-planetary-digital-twin/blob/730d9616a62719ad6ca23fb84e21bb9cc9cb3ba8/research/dzen-content-archive-20261126-v2/README.md)
- [Pinned structural report](https://github.com/AudioReclamaRu/prime-lad-planetary-digital-twin/blob/730d9616a62719ad6ca23fb84e21bb9cc9cb3ba8/research/dzen-content-archive-20261126-v2/validation/report.json)
- [Pinned checksum manifest](https://github.com/AudioReclamaRu/prime-lad-planetary-digital-twin/blob/730d9616a62719ad6ca23fb84e21bb9cc9cb3ba8/research/dzen-content-archive-20261126-v2/validation/SHA256SUMS)
