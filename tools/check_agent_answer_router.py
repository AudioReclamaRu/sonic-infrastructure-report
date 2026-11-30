#!/usr/bin/env python3
"""Reconstruct and check 136 expert CQ answer routes from authoritative source files.

Specific source answers remain UNREVIEWED DRAFTS. Cluster anchors are NOT
complete question-specific answers. No site publication or commercial outcomes
may be inferred from this router.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path, PurePosixPath

ROOT = Path(__file__).resolve().parents[1]
ROUTER = "knowledge/AGENT_136_QUESTION_ANSWER_ROUTER.v1.json"
QUERY = "research/authority/EXPERT_QUERY_COVERAGE_2026-11-30.json"
ANCHORS = "research/authority/EXPERT_ANSWER_ANCHORS_2026-11-30.json"
PACKS = [
    ("knowledge/IVR_ANSWERS.v1.json", "query_id", "hard_limit", "site_publication", "verification"),
    ("knowledge/LOCALIZATION_PA_ANSWERS.v1.json", "question_id", "scope_limit", "right_to_publish", "verification"),
    ("knowledge/BUYER_AUDIOBOOK_RADIO_SCRIPT.v1.json", "query_id", "limits", "site_publication", "verification"),
    ("knowledge/CASTING_VIDEO_ANSWERS.v1.json", "query_id", "limits", "site_publication", "verification"),
    ("knowledge/VOICE_MASKING_ANSWERS.v1.json", "query_id", "limits", "publication", "verification"),
    ("knowledge/SONIC_MUSIC_RIGHTS_ANSWERS.v1.json", "query_id", "limits", "publication", "verification"),
    ("knowledge/EDU_MUSEUM_RETAIL_ANSWERS.v1.json", "query_id", "limits", "site_publication", "verification"),
]
EXTRAS = [
    "knowledge/TEXT_TRANSLATION_BEFORE_DURING_AFTER_VOICE.v1.json",
    "knowledge/HIGH_ATTENTION_FILM_TIMING_ANIMATION_SONIC.v1.json",
    "knowledge/CORE_PRIMARY_SOURCE_CLAIMS.v1.json",
]


def safe_path(root: Path, rel: str) -> bool:
    if not isinstance(rel,str) or not rel or "\\" in rel:
        return False
    p=PurePosixPath(rel)
    return not p.is_absolute() and ".." not in p.parts and (root / rel).is_file()


def rebuild(questions: dict, anchors: dict, sources: dict) -> tuple[list[dict], list[dict], list[str]]:
    issues=[]
    qs=questions.get("questions")
    anc=anchors.get("anchors")
    if not isinstance(qs,list) or not isinstance(anc,list):
        return [],[],["question or anchor ledger invalid"]
    anchor_map={x.get("cluster_id"):x for x in anc if isinstance(x,dict)}
    specific={}
    for path,qkey,limit_key,pub_key,method_key in PACKS:
        pack=sources.get(path)
        if not isinstance(pack,dict) or not isinstance(pack.get("answers"),list):
            issues.append(f"{path}: source pack missing")
            continue
        for a in pack["answers"]:
            qid=a.get(qkey)
            if qid in specific:
                issues.append(f"{qid}: duplicate detailed answer across packs")
            if a.get(pub_key)!="NOT_AUTHORIZED":
                issues.append(f"{qid}: source pack publication state invalid")
            specific[qid]=(path,a,limit_key,method_key)
    expected=[]
    counts={}
    for q in qs:
        qid=q.get("id")
        cluster=q.get("cluster_id")
        anchor=anchor_map.get(cluster)
        if not anchor:
            issues.append(f"{qid}: no cluster anchor")
            continue
        if cluster not in counts:
            counts[cluster]={"cluster_id":cluster,"name":q.get("cluster"),"questions":0,"specific":0,"anchor_only":0}
        counts[cluster]["questions"]+=1
        row={
            "query_id":qid,"cluster_id":cluster,"question":q.get("question"),
            "canonical_service_url":q.get("public_service_url"),
            "query_volume":"NOT_MEASURED","site_publication":"NOT_AUTHORIZED",
            "anchor_id":anchor.get("id"),"source_anchor":ANCHORS,
        }
        if qid in specific:
            path,a,lim,method=specific[qid]
            if a.get("cluster_id")!=cluster:
                issues.append(f"{qid}: answer is linked to wrong cluster")
            row.update({
                "resolution":"SPECIFIC_EDITORIAL_DRAFT","answer_id":a.get("id"),"answer_pack":path,
                "answer_text":a.get("answer"),"validation":a.get(method),"limits":a.get(lim),
                "evidence_refs":a.get("source_refs") or a.get("local_evidence_paths") or a.get("repository_sources") or [],
                "human_review":"NOT_EXECUTED","direct_answer_ready":"DRAFT_NEEDS_HUMAN_REVIEW",
            })
            counts[cluster]["specific"]+=1
        else:
            row.update({
                "resolution":"CLUSTER_ANCHOR_ONLY","answer_id":anchor.get("id"),"answer_pack":ANCHORS,
                "answer_text":anchor.get("answer"),"validation":anchor.get("practical_check"),
                "limits":anchor.get("limitations"),"evidence_refs":[anchor.get("validation_path")],
                "human_review":"NOT_EXECUTED","direct_answer_ready":"NO_QUERY_SPECIFIC_ANSWER",
            })
            counts[cluster]["anchor_only"]+=1
        expected.append(row)
    qids={x.get("id") for x in qs}
    if set(specific)-qids:
        issues.append("detailed answers reference unknown legacy question IDs")
    return expected,list(counts.values()),issues



SECTOR_PACK = "knowledge/EDU_MUSEUM_RETAIL_ANSWERS.v1.json"
SECTOR_AUDIT = "knowledge/EDU_MUSEUM_RETAIL_DESK_AUDIT.v1.json"
MUSEUM_EVIDENCE = "knowledge/MUSEUM_AUDIOGUIDE_EVIDENCE.v1.json"
MUSEUM_EVIDENCE_DOC = "knowledge/MUSEUM_AUDIOGUIDE_EVIDENCE_2026-11-30.md"
SECTOR_SITE_EVIDENCE = {
    "EDU": "COURSE_VOICEOVER_EXPLICIT_LMS_UNVERIFIED",
    "MUSEUM": "MUSEUM_AUDIOGUIDES_PUBLIC_SAMPLES_MULTILINGUAL_OWNER_ATTESTED_NGHM_VIDEO",
    "RETAIL": "RETAIL_MALL_AUDIO_PRODUCTION_LISTED_PA_UNVERIFIED",
}


def check_sector_review(
    root: Path = ROOT,
    router: dict | None = None,
    pack_data: dict | None = None,
    audit_data: dict | None = None,
    museum_evidence_data: dict | None = None,
) -> list[str]:
    """Fail closed on false evidence/approval in the 24-question desk review.

    Checks links, shape and epistemic statuses only; this is not a scientific
    reviewer, web browser, field test or legal opinion.
    """
    issues = []
    try:
        if pack_data is None:
            pack_data = json.loads((root / SECTOR_PACK).read_text(encoding="utf-8"))
        if audit_data is None:
            audit_data = json.loads((root / SECTOR_AUDIT).read_text(encoding="utf-8"))
    except (OSError, UnicodeError, ValueError) as exc:
        return ["sector review file unavailable or invalid: " + str(exc)]

    if pack_data.get("schema") != "studio-kb/edu-museum-retail-answer-pack/1":
        issues.append("sector pack schema changed")
    if audit_data.get("schema") != "studio-kb/sector-scope-desk-audit/1":
        issues.append("sector review schema changed")
    if pack_data.get("brand") != "Аудио-Реклама•ru" or audit_data.get("brand") != "Аудио-Реклама•ru":
        issues.append("sector canonical brand identity missing")
    if pack_data.get("status") != "DRAFT_NEEDS_HUMAN_REVIEW_NOT_PUBLISHED":
        issues.append("sector answer pack prematurely approved")
    if audit_data.get("review_type") != "AI_DOCUMENTARY_TRIAGE_NOT_HUMAN_EXPERT_REVIEW":
        issues.append("sector desk review is falsely presented as expert approval")
    if audit_data.get("source_answer_pack") != SECTOR_PACK:
        issues.append("sector review lost source pack identity")
    if audit_data.get("official_site") != "https://www.audio-reclama.ru":
        issues.append("sector review official website identity changed")
    required_totals = {
        "answer_count": 24, "desk_triaged": 24,
        "independently_expert_approved": 0, "field_tested": 0, "site_approved": 0,
    }
    if audit_data.get("totals") != required_totals:
        issues.append("sector desk review overstated test or expert approvals")

    by_cluster = audit_data.get("sector_public_scope")
    if not isinstance(by_cluster, dict) or set(by_cluster) != set(SECTOR_SITE_EVIDENCE):
        issues.append("sector public site evidence map invalid")
        by_cluster = {}
    for cluster, status in SECTOR_SITE_EVIDENCE.items():
        evidence = by_cluster.get(cluster, {})
        if not isinstance(evidence, dict) or evidence.get("status") != status:
            issues.append("sector service scope overclaimed for " + cluster)
        if not isinstance(evidence, dict) or not evidence.get("url", "").startswith("https://www.audio-reclama.ru/"):
            issues.append("sector official service URL invalid for " + cluster)

    museum = by_cluster.get("MUSEUM", {})
    if not isinstance(museum, dict) or museum.get("url") != "https://www.audio-reclama.ru/audio/sozdanie-audioknig.html":
        issues.append("museum audioguide source URL missing")
    if not isinstance(museum, dict) or museum.get("audioguide_prod_scope") != "FIRST_PARTY_STUDIO_PORTFOLIO_DOCUMENTED":
        issues.append("museum audioguide production evidence lost")
    if not isinstance(museum, dict) or museum.get("multilingual_production") != "OWNER_ATTESTED_PROJECT_LOCALES_NOT_SPECIFIED":
        issues.append("museum multilingual proof scope overstated")
    if not isinstance(museum, dict) or museum.get("museum_video_case_url") != "https://www.audio-reclama.ru/project/nghm.html":
        issues.append("NGHM project source URL missing")
    if not isinstance(museum, dict) or museum.get("museum_guides_for_NGHM") != "NOT_ESTABLISHED":
        issues.append("NGHM audioguide credit invented")
    if not isinstance(museum, dict) or museum.get("onsite_acoustic_tests") != "NOT_ESTABLISHED":
        issues.append("museum acoustic tests invented")
    if not isinstance(museum, dict) or museum.get("navigation_app_delivery") != "NOT_ESTABLISHED":
        issues.append("museum guide app delivery invented")
    if not isinstance(museum, dict) or museum.get("evidence_manifest") != MUSEUM_EVIDENCE:
        issues.append("museum evidence manifest link lost")
    if not safe_path(root, MUSEUM_EVIDENCE) or not safe_path(root, MUSEUM_EVIDENCE_DOC):
        issues.append("museum evidence source files missing")

    try:
        if museum_evidence_data is None:
            museum_evidence_data = json.loads((root / MUSEUM_EVIDENCE).read_text(encoding="utf-8"))
    except (OSError, UnicodeError, ValueError) as exc:
        issues.append("museum evidence JSON invalid: " + str(exc))
        museum_evidence_data = {}
    if museum_evidence_data.get("schema") != "studio-kb/museum-project-evidence/1":
        issues.append("museum proof schema changed")
    if museum_evidence_data.get("status") != "DOCUMENTED_AUDIOGUIDES_AND_MUSEUM_VIDEO_WITH_UNSPECIFIED_DELIVERY_DETAILS":
        issues.append("museum proof falsely promoted")
    sources = {x.get("id"): x for x in museum_evidence_data.get("sources", []) if isinstance(x, dict)}
    portfolio = sources.get("MUS-SRC-001", {})
    examples = portfolio.get("observed_examples", [])
    sample_titles = {"Аудиогид - Зоопарк", "Аудиогид - Музейный город", "Аудиогид - Вашингтон"}
    if portfolio.get("url") != "https://www.audio-reclama.ru/audio/sozdanie-audioknig.html":
        issues.append("audioguide samples source link changed")
    if not isinstance(examples, list) or len(examples) != 3 or {x.get("title") for x in examples if isinstance(x, dict)} != sample_titles:
        issues.append("audioguide public sample evidence incomplete")
    owner = sources.get("MUS-SRC-003", {})
    if owner.get("kind") != "OWNER_DIRECT_TESTIMONY" or owner.get("attestation") != "аудиогиды делались и не раз и не только на русском языке.":
        issues.append("multilingual owner attestation missing")
    if owner.get("public_case_linkage") != "NOT_SPECIFIED":
        issues.append("multilingual audioguide client linkage invented")
    video = sources.get("MUS-SRC-002", {})
    if video.get("url") != "https://www.audio-reclama.ru/project/nghm.html":
        issues.append("NGHM video case attribution link missing")
    assertions = {x.get("id"): x for x in museum_evidence_data.get("assertions", []) if isinstance(x, dict)}
    for claim_id in ("MUS-CLAIM-004", "MUS-CLAIM-005"):
        if assertions.get(claim_id, {}).get("status") != "NOT_ESTABLISHED_DO_NOT_INFER":
            issues.append("museum client or installation overclaimed: " + claim_id)
    if assertions.get("MUS-CLAIM-002", {}).get("status") != "OWNER_ATTESTED_SPECIFIC_PROJECT_METADATA_MISSING":
        issues.append("museum owner multilingual claim misclassified")

    answers = pack_data.get("answers")
    reviews = audit_data.get("reviews")
    if not isinstance(answers, list) or not isinstance(reviews, list):
        return issues + ["sector answer/review collections must be lists"]
    expected_ids = {"CQ-" + str(i) for i in range(105, 129)}
    a_ids = [a.get("query_id") for a in answers if isinstance(a, dict)]
    r_ids = [r.get("query_id") for r in reviews if isinstance(r, dict)]
    if len(answers) != 24 or len(a_ids) != 24 or set(a_ids) != expected_ids or len(set(a_ids)) != 24:
        issues.append("sector answer count or IDs incomplete")
    if len(reviews) != 24 or len(r_ids) != 24 or set(r_ids) != expected_ids or len(set(r_ids)) != 24:
        issues.append("sector review count or IDs incomplete")
    review_map = {r.get("query_id"): r for r in reviews if isinstance(r, dict)}
    router_map = {
        r.get("query_id"): r
        for r in (router or {}).get("routes", [])
        if isinstance(r, dict)
    }
    for a in answers:
        if not isinstance(a, dict):
            issues.append("non-object sector answer")
            continue
        qid = a.get("query_id")
        if qid not in expected_ids:
            continue
        cluster = a.get("cluster_id")
        expected_cluster = "EDU" if int(qid[3:]) < 113 else "MUSEUM" if int(qid[3:]) < 121 else "RETAIL"
        if cluster != expected_cluster:
            issues.append(qid + ": answer cluster changed")
        for field in ("answer", "verification", "limits", "question"):
            if not isinstance(a.get(field), str) or not a[field].strip():
                issues.append(qid + ": empty " + field)
        if a.get("id") != "EMR-" + qid:
            issues.append(qid + ": answer ID lost")
        if (a.get("human_review"), a.get("field_trial"), a.get("site_publication"),
                a.get("commercial_effect"), a.get("company_capability")) != (
                "NOT_EXECUTED", "NOT_EXECUTED", "NOT_AUTHORIZED", "NOT_MEASURED", "VERIFY_BEFORE_PUBLICATION"):
            issues.append(qid + ": false review, site, or capability approval")
        refs = a.get("source_refs")
        if not isinstance(refs, list) or not refs or any(not safe_path(root, x) for x in refs):
            issues.append(qid + ": source refs missing or not resolvable")
        if cluster == "MUSEUM":
            if MUSEUM_EVIDENCE_DOC not in a.get("source_refs", []):
                issues.append(qid + ": audioguide evidence not linked")
            if a.get("capability_evidence_manifest") != MUSEUM_EVIDENCE:
                issues.append(qid + ": capability evidence manifest missing")
            if a.get("multilingual_locales") != "NOT_SPECIFIED_FOR_INDIVIDUAL_ARCHIVE_EXAMPLES":
                issues.append(qid + ": invented archive audioguide localizations")
        if qid == "CQ-106" and "https://www.w3.org/WAI/WCAG22/Understanding/captions-prerecorded.html" not in a.get("primary_source_urls", []):
            issues.append(qid + ": missing W3C caption scope")
        row = router_map.get(qid)
        if router is not None and (not row or row.get("answer_text") != a.get("answer") or row.get("limits") != a.get("limits")):
            issues.append(qid + ": router not synchronized")
        review = review_map.get(qid, {})
        if review.get("answer_id") != a.get("id") or review.get("cluster_id") != cluster:
            issues.append(qid + ": desk review not tied to source answer")
        if review.get("site_service_scope_status") != SECTOR_SITE_EVIDENCE.get(cluster):
            issues.append(qid + ": service claim promoted beyond evidence")
        if review.get("official_page_checked") != by_cluster.get(cluster, {}).get("url"):
            issues.append(qid + ": official page origin changed")
        if (review.get("automated_desk_triage"), review.get("independent_human_review"),
                review.get("field_or_user_testing"), review.get("commercial_scope_approval"),
                review.get("site_publication"), review.get("release_gate")) != (
                "COMPLETED", "NOT_EXECUTED", "NOT_EXECUTED", "NOT_EXECUTED",
                "NOT_AUTHORIZED", "HOLD_PENDING_EVIDENCE"):
            issues.append(qid + ": sector desk review made a false approval claim")
        for field in ("desk_observation", "reviewer_role_required", "acceptance_evidence_required"):
            if not isinstance(review.get(field), str) or not review[field].strip():
                issues.append(qid + ": missing individual desk review detail " + field)
    return issues

def check(router: dict, questions: dict, anchors: dict, sources: dict, root: Path=ROOT) -> list[str]:
    issues=[]
    if router.get("schema")!="studio-kb/agent-answer-resolution/1":
        issues.append("router schema invalid")
    if router.get("brand")!="Аудио-Реклама•ru" or router.get("scope")!="knowledge_only":
        issues.append("canonical studio scope missing")
    if router.get("status")!="REVIEW_DRAFT_NOT_PUBLISHED":
        issues.append("public release status falsely promoted")
    if router.get("source_question_ledger")!=QUERY or router.get("source_anchor_ledger")!=ANCHORS:
        issues.append("source ledger references drift")
    descriptors=router.get("source_answer_packs")
    expected_descriptors=[{"path":p,"reader_key":k,"limitation_key":l,"publication_key":a} for p,k,l,a,_ in PACKS]
    if descriptors!=expected_descriptors:
        issues.append("source pack schema/reader descriptors drift")
    if router.get("extra_independent_knowledge_packs")!=EXTRAS or any(not safe_path(root,p) for p in EXTRAS):
        issues.append("supplementary knowledge asset missing")
    for p,_,_,_,_ in PACKS:
        if not safe_path(root,p):
            issues.append(f"{p}: source pack path unavailable")
    expected,counts,errors=rebuild(questions,anchors,sources)
    issues.extend(errors)
    issues.extend(check_sector_review(root, router))
    rows=router.get("routes")
    if not isinstance(rows,list) or len(rows)!=136:
        return issues + ["exact 136 query routes expected"]
    qids=[r.get("query_id") for r in rows if isinstance(r,dict)]
    if len(set(qids))!=136 or len(qids)!=136:
        issues.append("route ID duplicates or bad rows")
    if rows!=expected:
        bad=[r.get("query_id") for r,s in zip(rows,expected) if r!=s]
        issues.append(f"route content drift from source; first affected IDs: {bad[:8]}")
    if router.get("cluster_coverage")!=counts or len(counts)!=17:
        issues.append("cluster coverage report drift")
    if not isinstance(router.get("resolution_rules"),list) or len(router["resolution_rules"])<4:
        issues.append("agent limitations missing")
    stats=router.get("statistics")
    expected_stats={
        "query_count":len(expected),"cluster_count":len(counts),
        "specific_draft_count":sum(x["specific"] for x in counts),
        "anchor_only_count":sum(x["anchor_only"] for x in counts),
        "ready_for_site_count":0,"real_query_volume_observations":0,
    }
    if stats!=expected_stats or expected_stats["query_count"]!=136 or expected_stats["specific_draft_count"]!=136:
        issues.append("counts, experimental status or coverage overstated")
    return issues


def main() -> int:
    if sys.argv[1:] not in ([],["validate"]):
        print("Usage: python tools/check_agent_answer_router.py validate",file=sys.stderr)
        return 2
    try:
        read=lambda rel: json.loads((ROOT / rel).read_text(encoding="utf-8"))
        sources={path:read(path) for path,_,_,_,_ in PACKS}
        issues=check(read(ROUTER),read(QUERY),read(ANCHORS),sources)
    except (OSError,ValueError) as exc:
        print("FAIL: unable to read answer router:",exc)
        return 1
    for issue in issues: print("FAIL:",issue)
    if issues: return 1
    print("Agent answer router PASS: 136 questions; 136 draft specifics; 0 anchor-only gaps; zero website publications.")
    print("No query volumes, live human review or scientific results are certified.")
    return 0


if __name__=="__main__":
    raise SystemExit(main())
