#!/usr/bin/env python3
"""Structural QA only; not linguistic certification."""
import json,re,sys
from collections import Counter
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
LEDGER="knowledge/TRANSLATION_DELIVERY_QA.v1.json"
GUIDE="knowledge/TRANSLATION_DELIVERY_QA_PACK.md"
BRIDGE="knowledge/DZEN_20261126_V2_SOURCE_BRIDGE.v1.json"
OCT="knowledge/DZEN_116_ARTICLES_172_VIDEOS_DISCOVERY.v1.json"
OLD="knowledge/DZEN_40_ARCHIVE_MAP.v1.json"
PARENT="knowledge/TEXT_TRANSLATION_BEFORE_DURING_AFTER_VOICE.v1.json"
QUEUE="research/attention/ATTENTION_PRIORITY_QUEUE_2026-11-30.json"
DOMAINS="knowledge/KBN_DOMAINS.v1.json"
def token_match(source,target):
    pattern=r"\{[a-zA-Z_][a-zA-Z0-9_]*\}"
    return Counter(re.findall(pattern,source))==Counter(re.findall(pattern,target))
def validate(root=ROOT):
    errors=[]
    def load(p): return json.loads((root/p).read_text(encoding="utf-8"))
    def req(ok,label):
        if not ok: errors.append(label)
    try:
        p,b,o,a,parent,q,d=[load(x) for x in (LEDGER,BRIDGE,OCT,OLD,PARENT,QUEUE,DOMAINS)]
        md=(root/GUIDE).read_text(encoding="utf-8")
        req(p["schema"]=="studio-kb/translation-delivery-qa/1" and p["brand"]=="Аудио-Реклама•ru" and p["scope"]=="knowledge_only" and p["release"]=="HOLD_FOR_COMPARATOR","scope")
        req(p["source_commit"]==b["source_commit_sha"]=="730d9616a62719ad6ca23fb84e21bb9cc9cb3ba8" and p["source_repository"]==b["source_repository"],"source pin")
        aa={x["url"] for x in o["articles"]}; vv={x["url"] for x in o["videos"]}; oo={x["article_url"] for x in a["items"]}
        pp={x["post_id"]:x for x in b["posts"]}; uu={x["url"] for x in b["posts"]}
        req([len(aa),len(vv),len(oo),len(aa&oo),len(aa-oo),len(oo-aa),len(uu),len((aa|vv)&uu),len(oo&uu)]==p["crosswalk"]==[116,172,40,22,94,18,355,288,40],"crosswalk")
        req(len(pp)==len(b["posts"])==355 and len(o["articles"])==116 and len(o["videos"])==172 and len(a["items"])==40,"archive duplicates")
        reads={x["id"]:x for x in p["readings"]}; ss={x["id"]:x for x in p["sources"]}; ans={x["id"]:x for x in p["answers"]}
        req(len(reads)==len(p["readings"])==5 and len(ss)==len(p["sources"])==7 and len(ans)==len(p["answers"])==12,"unique counts")
        signatures={"aMajflt5JBk27TN2":"SIGNED_BODY_BYLINE","aL2AII5851n4tuoU":"SIGNED_BODY_BYLINE","aJi_cLOUSC_OwHVH":"CROSS_REFERENCE_NO_DIRECT_BODY_BYLINE","aq44gmJSZDo2fGUv":"PUBLISHER_ONLY","apPJlcnPKxt-VPh7":"PUBLISHER_ONLY"}
        req({x["post_id"]:x["attribution"] for x in reads.values()}==signatures,"authorship")
        for x in reads.values():
            y=pp[x["post_id"]]
            req(y["type"]=="article" and y["archived_blob_sha"]==x["blob_sha"] and y["archived_markdown_path"]==x["source_path"] and y["url"]==x["url"],"archive edge")
            req(x["read_state"]=="FULL_ARCHIVED_BODY_READ_END_CHECKED" and x["live_equivalence"]=="NOT_EXECUTED" and x["publication"]=="NOT_AUTHORIZED","archive release")
            req(x["author"]==("UNKNOWN_PER_ARTICLE" if x["attribution"]=="PUBLISHER_ONLY" else "Кирилл Калинин"),"author scope")
            req(x["kind"] in {"PROFESSIONAL_POSITION","EDITORIAL_POSITION","FICTION"} and bool(x["locator"] and x["limit"]),"editorial not research")
        for x in ss.values(): req(x["url"].startswith("https://") and x["status"]=="PRIMARY_PAGE_CHECKED" and all(x.get(k) for k in ("date","locator","claim","limit","checked_on","falsifier")),"source fields")
        parents={x["id"] for x in parent["answers"]}; used=set()
        for x in ans.values():
            req(x["parent_answer"] in parents and x["stage"] in {"text","prevoice","duringvoice","postvoice"},"parent edge")
            req(bool(x["source_ids"] or x["reading_ids"]) and set(x["source_ids"])<=ss.keys() and set(x["reading_ids"])<=reads.keys(),"source edge")
            req(all(reads[i]["kind"]=="PROFESSIONAL_POSITION" for i in x["reading_ids"] if i in reads),"fiction used as method")
            req(x["kind"]=="PROPOSED_METHOD_NOT_HUMAN_REVIEWED" and x["expert_approval"]=="NOT_EXECUTED" and x["site_publication"]=="NOT_AUTHORIZED" and x["demand"]=="NOT_MEASURED","answer release")
            req(all(x[k] in md for k in ("id","question","answer","verification","limit")),"markdown drift")
            used.update(x["source_ids"])
        req(set(ss)-used=={"TR-QA-S07"},"unused source other than academic context")
        req(len(re.findall(r"^### TR-QA-\d{3}\.",md,re.M))==12,"markdown ids")
        req(p["tests_performed"]==dict(real_project="NOT_EXECUTED",linguist="NOT_EXECUTED",site="NOT_EXECUTED"),"test status")
        req(p["routing"]==dict(commercial="BUY-01",attention="UNCHANGED",ai_visibility="NOT_MEASURED",conversions="NOT_MEASURED"),"routing claims")
        req(sum(x["lane"]=="commercial" for x in q["groups"])==sum(x["lane"]=="attention" for x in q["groups"])==6,"two lanes")
        req(any(x["id"]=="BUY-01" and GUIDE in x["answer_assets"] for x in q["groups"]),"buyer route")
        req({x["id"] for x in d["domains"] if GUIDE in x["primary_repo_assets"]}=={"KB-006","KB-012","KB-013","KB-015","KB-024"},"domain edges")
        for path in p["methods"]:
            rel=Path(path); req(not rel.is_absolute() and ".." not in rel.parts and (root/rel).is_file(),"method path")
        req(p["editorial_live"]["new_posts_verified"]=="NOT_EXECUTED","live claim")
    except (OSError,ValueError,TypeError,KeyError) as e: errors.append(str(e))
    return errors
if __name__=="__main__":
    e=validate()
    print("\n".join(e) if e else "PASS: 5 archived readings, 12 proposed answers, archive crosswalk, source and routing edges")
    sys.exit(bool(e))
