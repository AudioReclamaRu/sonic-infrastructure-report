#!/usr/bin/env node
// Read-only translation-intent evidence packets. No network, publication or approval.
import {readFileSync, statSync} from "node:fs";
import {resolve, dirname} from "node:path";
import {fileURLToPath, pathToFileURL} from "node:url";
export const ROOT=resolve(dirname(fileURLToPath(import.meta.url)),"..");
export const FILES={
  "intents": "knowledge/TRANSLATION_LOCALIZATION_INTENT_ROUTER.v1.json",
  "sources": "knowledge/TRANSLATION_LOCALIZATION_SOURCE_LEDGER.v2.json",
  "cases": "knowledge/TRANSLATION_LOCALIZATION_CASE_ATLAS.v2.json",
  "qa": "knowledge/TRANSLATION_LOCALIZATION_QUALITY_GATES.v2.json",
  "atlas": "knowledge/STUDIO_COMPETENCE_ATLAS.v1.json",
  "routes": "ops/ai-discoverability/SERVICE_ROUTE_REGISTRY.json",
  "bridge": "knowledge/DZEN_20261126_V2_SOURCE_BRIDGE.v1.json",
  "inventory": "knowledge/TRANSLATION_LOCALIZATION_DZEN_INVENTORY.v2.json",
  "old": "knowledge/DZEN_116_ARTICLES_172_VIDEOS_DISCOVERY.v1.json",
  "audit": "knowledge/DZEN_40_ARCHIVE_MAP.v1.json",
  "plan": "knowledge/TRANSLATION_INTENT_REVIEW_PLAN.v1.json"
};
export function buildGraph(d, exists) {
  const fail=(ok,msg)=>{if(!ok)throw new Error(msg);};
  const ids=(prefix,n)=>Array.from({length:n},(_,i)=>prefix+String(i+1).padStart(3,"0"));
  const eq=(a,b)=>a.length===b.length&&[...a].sort().every((v,i)=>v===[...b].sort()[i]);
  const nonempty=x=>typeof x==="string"&&x.trim().length>0;
  const index=(rows,key,n,label,expected)=>{
    fail(Array.isArray(rows)&&rows.length===n,`${label}: record count`);
    const out=new Map();
    for(const x of rows){fail(x&&nonempty(x[key])&&!out.has(x[key]),`${label}: invalid/duplicate ${key}`);out.set(x[key],x);}
    if(expected)fail(eq([...out.keys()],expected),`${label}: ID set drift`);
    return out;
  };
  const refs=(arr,map,label)=>{
    fail(Array.isArray(arr)&&arr.length>0&&new Set(arr).size===arr.length&&arr.every(x=>map.has(x)),`${label}: missing/duplicate/unresolved references`);
    return arr.map(x=>map.get(x));
  };
  const safePath=p=>typeof p==="string"&&p.length>0&&!p.startsWith("/")&&!p.includes("\\")&&!p.split("/").some(x=>!x||x===".."||x===".")&&exists(p);
  const site=u=>typeof u==="string"&&/^https:\/\/www\.audio-reclama\.ru\/[^?#\s]*$/.test(u);
  const sha="730d9616a62719ad6ca23fb84e21bb9cc9cb3ba8";
  const brand="Аудио-Реклама•ru";
  for(const k of ["intents","sources","cases","qa","atlas","bridge","inventory","old","plan"])fail(d[k]?.brand===brand,`${k}: brand drift`);
  fail(d.plan.schema==="studio-kb/translation-intent-review-plan/1"&&d.plan.status==="PROPOSED_NOT_EXECUTED"&&d.plan.scope==="knowledge_only"&&d.plan.source_intents==="knowledge/TRANSLATION_LOCALIZATION_INTENT_ROUTER.v1.json"&&d.plan.source_qa==="knowledge/TRANSLATION_LOCALIZATION_QUALITY_GATES.v2.json","plan schema/gate");
  fail(d.intents.schema==="studio/translation-localization-intent-router/1"&&d.intents.intent_volume==="NOT_MEASURED"&&d.intents.reviewer_signoff==="NOT_EXECUTED"&&d.intents.site_ready_answer_count===0,"intent release status");
  const intents=index(d.intents.answers,"id",24,"intents",ids("TL-I",24));
  const sources=index(d.sources.sources,"id",55,"sources",ids("TL-S",55));
  const cases=index(d.cases.entries,"id",18,"cases",ids("TL-C",18));
  const qa=index(d.qa.checks,"id",55,"QA",ids("TL-QA-",55));
  const caps=index(d.atlas.competencies,"id",80,"capabilities",ids("CAP-",80));
  const routes=index(d.routes.routes,"id",13,"service routes");
  const plans=index(d.plan.entries,"intent_id",24,"review plans",ids("TL-I",24));
  const posts=index(d.bridge.posts,"post_id",355,"archive bridge");
  const inv=index(d.inventory.entries,"post_id",355,"archive inventory",[...posts.keys()]);
  fail(d.bridge.source_commit_sha===sha&&d.inventory.source_commit===sha&&d.bridge.source_repository==="AudioReclamaRu/prime-lad-planetary-digital-twin"&&d.inventory.source_repository===d.bridge.source_repository,"archive pin drift");
  const typeCounts={article:0,video:0,short:0};
  for(const [id,p] of posts){
    const v=inv.get(id);
    fail(Object.hasOwn(typeCounts,p.type),`${id}: unknown archive type`);
    typeCounts[p.type]++;
    fail(p.type===v.type&&p.text_scope===v.text_scope&&p.url===v.original_url&&p.archived_markdown_path===v.archived_markdown_path&&p.archived_blob_sha===v.source_blob_sha&&/^[a-f0-9]{40}$/.test(p.archived_blob_sha),`${id}: archive lineage drift`);
    fail(p.comparison_with_live_version==="NOT_EXECUTED",`${id}: fabricated live archive comparison`);
    fail(p.type==="article"?p.text_scope==="article_body":p.text_scope!=="article_body",`${id}: metadata promoted to body`);
    if(p.type!=="article")fail(v.archive_content_status!=="ARTICLE_BODY_PRESENT_RETRIEVED_IN_THIS_CYCLE"&&!String(v.review_status).includes("FULL_BODY"),`${id}: metadata promoted to reading`);
  }
  fail(typeCounts.article===153&&typeCounts.video===172&&typeCounts.short===30,"archive type counts");
  const octA=index(d.old.articles,"id",116,"October articles");
  const octV=index(d.old.videos,"id",172,"October videos");
  const audit=index(d.audit.items,"id",40,"40-article audit");
  for(const [id,x] of octA)fail([...posts.values()].filter(p=>p.old_october_listing_id===id&&p.url===x.url&&p.type==="article").length===1,`${id}: October article unresolved`);
  for(const [id,x] of octV)fail([...posts.values()].filter(p=>p.old_october_listing_id===id&&p.url===x.url&&p.type==="video").length===1,`${id}: October video unresolved`);
  for(const [id,x] of audit)fail([...posts.values()].filter(p=>p.prior_40_audit_id===id&&p.url===x.article_url&&p.type==="article").length===1,`${id}: earlier audit unresolved`);
  const oldUrls=new Set([...octA.values()].map(x=>x.url)), auditUrls=new Set([...audit.values()].map(x=>x.article_url));
  fail(oldUrls.size===116&&auditUrls.size===40&&[...oldUrls].filter(x=>auditUrls.has(x)).length===22,"historical URL overlap drift");
  const grades=new Set(["FIRST_PARTY_SERVICE","FIRST_PARTY_CLIENT_CASE","FIRST_PARTY_SERVICE_DEMOS","FIRST_PARTY_HOME","FIRST_PARTY_BLOG","FIRST_PARTY_REVIEW","PINNED_FIRST_PARTY_DZEN_ARTICLE","INSTITUTIONAL_EXTERNAL","PRIMARY_STANDARD_ABSTRACT","PRIMARY_GUIDANCE","INTERNAL_PROCESS_DRAFT","INTERNAL_SOURCE_INDEX","INTERNAL_CASE_ATLAS","OWNER_DIRECT_TESTIMONY","INTERNAL_PROVENANCE","FIRST_PARTY_BLOG_INDEX"]);
  for(const [id,s] of sources){
    fail(grades.has(s.grade)&&nonempty(s.scope)&&nonempty(s.limit)&&/^\d{4}-\d{2}-\d{2}$/.test(s.observed_on),`${id}: missing provenance/limits`);
    if(s.grade.startsWith("INTERNAL_"))fail(s.url===null&&safePath(s.repo_path),`${id}: invalid internal source`);
    else if(s.grade==="OWNER_DIRECT_TESTIMONY")fail(s.url===null,`${id}: testimony promoted to external source`);
    else fail(typeof s.url==="string"&&/^https:\/\/[^/@\s]+(?:\/|$)/.test(s.url),`${id}: invalid source URL`);
    if(s.grade==="PINNED_FIRST_PARTY_DZEN_ARTICLE"){
      const p=posts.get(s.post_id);
      fail(p&&p.type==="article"&&s.immutable_commit===sha&&s.source_repo===d.bridge.source_repository&&s.source_path===p.archived_markdown_path&&s.url===p.url&&s.text_scope==="ARCHIVED_ARTICLE_BODY",`${id}: unpinned editorial article`);
    }
  }
  const exactCases={"TL-C013":"EDUCATIONAL_ANALYSIS_NOT_CLIENT_CASE","TL-C014":"ILLUSTRATIVE_TEXT_REWRITE_NOT_CONFIRMED_CLIENT","TL-C015":"INSTITUTIONAL_EDUCATION_NOT_CLIENT_CASE","TL-C016":"CROSS_CASE_SYNTHESIS_NOT_EXTRA_PROJECT","TL-C017":"EDITIORIAL_ADVICE_NOT_CLIENT_CASE","TL-C018":"EDITORIAL_INTELLECTUAL_SOURCE_NOT_CLIENT_CASE"};
  for(const [id,c] of cases){
    refs(c.source_ids,sources,`${id} sources`);
    refs(c.related_cap_ids,caps,`${id} capabilities`);
    fail(nonempty(c.classification)&&nonempty(c.translation_proof)&&nonempty(c.limits)&&nonempty(c.observed_facts),`${id}: case scope missing`);
    fail(c.project_body_or_audio_assets_verified==="NOT_EXECUTED"&&c.contract_or_client_corrob==="NOT_EXECUTED"&&c.rights_for_republication==="NOT_CHECKED"&&c.recent_client_relationship==="NOT_CLAIMED"&&c.site_release==="NOT_AUTHORIZED"&&c.actual_stages_independently_verified==="NOT_EXECUTED",`${id}: case/rights promoted`);
    if(id in exactCases)fail(c.classification===exactCases[id],`${id}: educational/contextual case promoted`);
    if(id==="TL-C004")fail(c.translation_proof==="MULTILINGUAL_VOICE_RECORDING_TRANSLATION_AUTHORSHIP_NOT_DOCUMENTED",`${id}: unknown translation authorship promoted`);
  }
  for(const [id,g] of qa){
    refs(g.source_ids,sources,`${id} source`);
    fail(/^T(?:[0-9]|10)$/.test(g.stage)&&nonempty(g.check)&&nonempty(g.acceptance_evidence)&&nonempty(g.severity)&&g.state==="PROPOSED_NOT_EXECUTED"&&g.automatic_approval===false&&g.pass_claims_from_existing_studio_cases===false&&g.applicable_to==="CONDITIONAL_BY_PROJECT_BRIEF",`${id}: QA falsely promoted or malformed`);
  }
  for(const stage of Array.from({length:11},(_,i)=>`T${i}`))fail([...qa.values()].filter(g=>g.stage===stage).length===5,`${stage}: QA coverage drift`);
  const modes=new Set(["TEXT_ONLY","AVT_OR_VOICE","CASE_EVIDENCE","FORMAT_DECISION","SCOPE_DECISION","CROSS_MODE"]);
  const sourceReverse=Object.fromEntries([...sources.keys()].map(id=>[id,{direct_answer:[],case_context:[],qa_context:[]}]));
  const qaReverse=Object.fromEntries([...qa.keys()].map(id=>[id,[]]));
  const packets={};
  for(const [id,a] of intents){
    const p=plans.get(id), route=routes.get(a.service_route_id);
    fail(a.status==="EDITORIAL_DRAFT_NOT_EXPERT_REVIEWED"&&a.site_publication==="NOT_AUTHORIZED"&&a.demand_measurement==="NOT_MEASURED"&&nonempty(a.question)&&nonempty(a.answer),`${id}: answer state or content`);
    fail(route&&site(route.destination_url)&&nonempty(route.scope_note)&&route.route_kind==="professional_service",`${id}: wrong professional service route`);
    const cc=refs(a.case_ids,cases,`${id} cases`), ca=refs(a.capability_ids,caps,`${id} competencies`), ss=refs(a.source_ids,sources,`${id} direct sources`);
    fail(Array.isArray(a.required_stage_ids)&&a.required_stage_ids.length>0&&new Set(a.required_stage_ids).size===a.required_stage_ids.length&&a.required_stage_ids.every(s=>/^T(?:[0-9]|10)$/.test(s)),`${id}: stage set`);
    const gates=[...qa.values()].filter(g=>a.required_stage_ids.includes(g.stage));
    const focus=refs(p.focus_gate_ids,qa,`${id} focus gates`);
    fail(focus.every(g=>a.required_stage_ids.includes(g.stage)),`${id}: focus gate outside declared stages`);
    fail(modes.has(p.mode)&&nonempty(p.evidence_needed)&&nonempty(p.stop_rule)&&p.review_state==="NOT_EXECUTED"&&p.site_publication==="NOT_AUTHORIZED",`${id}: review plan state`);
    const textOnly=["TL-I001","TL-I017"].includes(id);
    fail((p.mode==="TEXT_ONLY")===textOnly,`${id}: text-only service boundary drift`);
    if(textOnly)fail(!a.required_stage_ids.some(s=>["T5","T6","T7","T8"].includes(s)),`${id}: text-only intent incorrectly requires voice stages`);
    const use=(sourceId,role)=>{const arr=sourceReverse[sourceId][role];if(!arr.includes(id))arr.push(id);};
    for(const s of ss)use(s.id,"direct_answer");
    for(const c of cc)for(const sid of c.source_ids)use(sid,"case_context");
    for(const g of gates){qaReverse[g.id].push(id);for(const sid of g.source_ids)use(sid,"qa_context");}
    const sourceRecords=[...sources.values()].filter(s=>Object.values(sourceReverse[s.id]).some(list=>list.includes(id))).map(s=>{
      const r={...s,roles:Object.keys(sourceReverse[s.id]).filter(k=>sourceReverse[s.id][k].includes(id)),verification_extent:"INHERITED_SOURCE_LEDGER_NOT_FRESH_EXTERNAL_CHECK"};
      if(s.grade==="PINNED_FIRST_PARTY_DZEN_ARTICLE"){const b=posts.get(s.post_id);r.archive_blob_sha=b.archived_blob_sha;r.archive_publication_date=b.publication_date;r.archive_review_status=inv.get(s.post_id).review_status;r.live_text_comparison="NOT_EXECUTED";}
      return r;
    });
    packets[id]={schema:"studio-kb/translation-intent-evidence-packet/1",brand,intent_id:id,question:a.question,draft_answer:a.answer,mode:p.mode,required_source_stages:a.required_stage_ids,focus_gate_ids:p.focus_gate_ids,evidence_needed:p.evidence_needed,stop_rule:p.stop_rule,gate_candidates:gates,source_records:sourceRecords,contextual_cases:cc,competencies:ca.map(c=>({id:c.id,name:c.name,status:c.status,limitation:c.limitation,source_ids:c.source_ids})),service:{route_id:route.id,candidate_url:route.destination_url,scope_note:route.scope_note,text_only_no_voice_required:textOnly},release:{human_review:"NOT_EXECUTED",actual_project_tests:"NOT_EXECUTED",live_external_recheck:"NOT_EXECUTED",demand:"NOT_MEASURED",rights:"VERIFY_FOR_PROJECT",site_publication:"NOT_AUTHORIZED",ready_to_publish:false,automatic_client_reply_permitted:false},source_roles_note:"Direct answer anchors, contextual cases and proposed QA references are separate; an attached case or standard is not independent proof or accreditation."};
  }
  fail(Object.values(qaReverse).every(v=>v.length>0),"unrouted QA gate");
  return {packets,source_reverse:sourceReverse,qa_reverse:qaReverse,summary:{intent_count:intents.size,qa_count:qa.size,source_count:sources.size,case_count:cases.size,capability_count:caps.size,direct_source_count:Object.values(sourceReverse).filter(x=>x.direct_answer.length>0).length,referenced_source_count:Object.values(sourceReverse).filter(x=>Object.values(x).some(a=>a.length>0)).length,contextual_case_count:new Set([...intents.values()].flatMap(x=>x.case_ids)).size,archive_counts:typeCounts,archive_overlap:{october_articles:116,october_videos:172,prior_audit:40,overlap:22,october_only:94,audit_only:18},ready_to_publish_count:0}};
}
export function loadSources(root=ROOT){return Object.fromEntries(Object.entries(FILES).map(([k,p])=>[k,JSON.parse(readFileSync(resolve(root,p),"utf8"))]));}
export function localFile(root,p){try{return statSync(resolve(root,p)).isFile();}catch{return false;}}
export function main(args=process.argv.slice(2),root=ROOT){
  try{
    const graph=buildGraph(loadSources(root),p=>localFile(root,p));
    if(args.length===1&&args[0]==="--check"){console.log(JSON.stringify(graph.summary,null,2));return 0;}
    if(args.length===1&&args[0]==="--index"){console.log(JSON.stringify({summary:graph.summary,source_reverse:graph.source_reverse,qa_reverse:graph.qa_reverse},null,2));return 0;}
    if(args.length===2&&args[0]==="--intent-id"&&Object.hasOwn(graph.packets,args[1])){console.log(JSON.stringify(graph.packets[args[1]],null,2));return 0;}
    console.error("Use --intent-id TL-I001 through TL-I024, --check or --index; no inferred fallback.");return 2;
  }catch(error){console.error("FAIL:",error.message);return 1;}
}
if(process.argv[1]&&import.meta.url===pathToFileURL(resolve(process.argv[1])).href)process.exitCode=main();
