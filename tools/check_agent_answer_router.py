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
