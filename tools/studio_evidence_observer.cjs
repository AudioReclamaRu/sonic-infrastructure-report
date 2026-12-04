#!/usr/bin/env node
"use strict";
// Re-observe known production claims independently of the original editorial classification.
// This is a deterministic stored-source join, not a live crawl, AI-citation measurement or expert judgement.
const fs=require("node:fs"),path=require("node:path");
const FILES={
 triage:"knowledge/DZEN_FULL_ARTICLE_TRIAGE_2026-12-01.v1.json",
 graph:"research/industry-authority/data/archive_professional_graph.v1.json",
 professional:"research/industry-authority/data/professional_contribution_evidence.v1.json",
 series:"knowledge/STUDIO_LOODLEVILLE_PRODUCTION_CREDIT.v1.json",
 translation:"knowledge/STUDIO_TRANSLATION_CASE_SCOPE_AND_FORM_GAP.v1.json",
 tasks:"knowledge/PORTFOLIO_TASK_ROUTE_MAP.v1.json",
 attention:"research/attention/GSC_ATTENTION_SNAPSHOT_2026-11-30.json",
 searchGrounding:"knowledge/STUDIO_SEARCH_TASK_GROUNDING.v1.json",
 routes:"ops/ai-discoverability/SERVICE_ROUTE_REGISTRY.json"
};
const CLASS="FIRST_PARTY_PROJECT_OR_MEDIA_CREDIT";
function load(root=path.resolve(__dirname,"..")) {
 return Object.fromEntries(Object.entries(FILES).map(([k,p])=>[k,JSON.parse(fs.readFileSync(path.join(root,p),"utf8"))]));
}
function observe(d) {
 const a=d.triage, byId=new Map(a.entries.map(x=>[x.post_id,x])), evidence=new Map();
 function add(id,origin){if(!id)return; if(!evidence.has(id))evidence.set(id,new Set());evidence.get(id).add(origin);}
 for(const x of a.production_self_credit_anchors)add(x.post_id,"EXPLICIT_STUDIO_SELF_CREDIT");
 for(const x of d.graph.sources.filter(x=>x.review_status==="EXPLICIT_PROJECT_CREDITS"))add(x.post_id,"ARCHIVE_PROJECT_CREDIT");
 const ps=new Map(d.professional.sources.map(x=>[x.id,x]));
 for(const x of d.professional.credits.filter(x=>x.evidence==="EXPLICIT_ARCHIVED_PROJECT_CREDIT"))add(ps.get(x.source_id)?.post_id,"PROFESSIONAL_PROJECT_CREDIT");
 if(d.series.project.owner_confirmed_production.evidence_class==="OWNER_EXPLICIT_FIRST_PARTY_PRODUCTION_CONFIRMATION")add(d.series.editorial.dzen_url.split("/").pop(),"OWNER_CONFIRMED_NAMED_PROJECT");
 const explicit=[...evidence].map(([post_id,origins])=>({post_id,origins:[...origins],classification:byId.get(post_id)?.classification??null,secondary:byId.get(post_id)?.secondary_classifications??[]}));
 const classification_conflicts=explicit.filter(x=>x.classification!==CLASS&&!x.secondary.includes(CLASS));
 const review_candidates=a.entries.filter(x=>x.classification==="EDITORIAL_POSITION_OR_AI_SELF_DESCRIPTION"&&!evidence.has(x.post_id)&&x.topic_candidates.some(t=>t.body_hits>=15)).map(x=>({post_id:x.post_id,title:x.title,signal:"HIGH_TOPIC_HITS_NOT_PROJECT_PROOF",topics:x.topic_candidates.filter(t=>t.body_hits>=15)}));
 const task=new Map(d.tasks.tasks.map(x=>[x.id,x])), translations=d.translation.editorial_production_credit_examples.records, voices=a.observer_voice_only_credits;
 const exposures=new Map();
 for(const [translated,rows] of [[true,translations],[false,voices]])for(const r of rows){
   const b=byId.get(r.post_id);
   if(exposures.has(r.post_id)||!b||(translated?r.blob_sha:r.archive_markdown_blob)!==b.archive_markdown_blob||
      r.public_url!==b.url||r.paid_client_order_verified!==false||r.rights_verified!==false||r.playback_verified!==false||
      (!translated&&r.translation_reported!==false))throw Error("unsafe or duplicate documentary source");
   exposures.set(r.post_id,translated);
 }
 const unexposed_direct_credits=a.production_self_credit_anchors.filter(x=>!exposures.has(x.post_id)||exposures.get(x.post_id)!==x.translation||
    task.get("picture_voiceover")?.archive_documentary_context!=="VOICE"||(x.translation&&task.get("localized_video")?.archive_documentary_context!=="TRANSLATION_AND_VOICE")).map(x=>x.post_id);
 const metric=d.attention.page_metrics.find(x=>x.route_id==="CARTOON-EXPERT");
 const animation=task.get("animation_character_voice");
 const attention_connection=animation?.historical_attention_context==="CARTOON-EXPERT"&&animation?.character_production_context==="LOODLEVILLE_OWNER_ATTESTED"&&metric&&metric.observed_url==="https://www.audio-reclama.ru/blog/osobennosti-ozvuchki-muljtfiljmov.html"?
 {task_id:animation.id,metric_class:"HISTORICAL_ORGANIC_SEARCH_NOT_AI_CITATIONS",observed_url:metric.observed_url,window:d.attention.window,impressions:metric.impressions,clicks:metric.clicks,related_evidence:animation.character_production_context,orders:null,ai_citations:null,causal_effect_measured:false}:null;
 const aliases=new Map(),routeById=new Map(d.routes.routes.map(r=>[r.id,r]));
 const normalize=s=>s.normalize("NFKC").toLowerCase().replace(/ё/g,"е").trim().replace(/\s+/g," ").replace(/[?! .]+$/,"").trim();
 for(const [kind,rows] of [["task",d.tasks.tasks],["hold",d.tasks.holds]])for(const t of rows)for(const a of [t.id,...t.aliases]){
  const key=normalize(a);if(aliases.has(key))throw Error("duplicate observed query alias");
  aliases.set(key,{kind,id:t.id,route:t.route_id??null});
 }
 const sg=d.searchGrounding,flat=d.attention.page_metrics.flatMap(p=>(p.query_sample?.rows??[]).map((q,i)=>({p,q,i:i+1})));
 if(sg.source.path!==FILES.attention||sg.source.git_blob_sha!=="f132a190b8ffc57483e8a3138f45cc2296ca5afc"||
    JSON.stringify(sg.source.window)!==JSON.stringify(d.attention.window)||sg.source.observed_on!==d.attention.observed_on||
    sg.release.site!=="HOLD"||sg.release.orders!==null||sg.release.ai_citations!==null||sg.release.commercial_intent_verified!==false||
    sg.release.current_prices_verified!==false||sg.release.automatic_client_reply_permitted!==false||
    sg.observations.length!==flat.length)throw Error("unsafe measured search source or coverage");
 const measured_search_routes=[],measured_search_conflicts=[],counts={};
 for(let j=0;j<flat.length;j++){
  const {p,q,i}=flat[j],r=sg.observations[j],a=aliases.get(normalize(q.query)),key=r.disposition;
  if(r.source_page_id!==p.route_id||r.source_row!==i||r.query!==q.query)throw Error("measured search row identity drift");
  counts[key]=(counts[key]??0)+1;
  let ok=false;
  if(key==="UNMAPPED_REQUIRES_CONTEXT")ok=!a&&r.task_id===null&&r.service_route_id===null;
  else if(key==="CLARIFY_SCOPE")ok=a?.kind==="hold"&&a.id===r.task_id&&r.service_route_id===null;
  else if(["PRODUCTION_SCOPE_CANDIDATE","COST_REVIEW_NOT_ORDER"].includes(key))ok=a?.kind==="task"&&a.id===r.task_id&&a.route===r.service_route_id&&routeById.get(a.route)?.destination_url===p.observed_url&&a.id.endsWith("_quote_review")===(key==="COST_REVIEW_NOT_ORDER");
  if(!ok)measured_search_conflicts.push({query:q.query,expected_task_id:r.task_id,actual_task_id:a?.id??null,disposition:key});
  else measured_search_routes.push({query:q.query,disposition:key,task_id:r.task_id,source_page_id:p.route_id,impressions:q.impressions,clicks:q.clicks,orders:null,ai_citations:null,current_price:null});
 }
 if(Object.keys(counts).length!==Object.keys(sg.counts).length||Object.entries(counts).some(([k,v])=>sg.counts[k]!==v))throw Error("measured search classification count drift");
 // Independently detect clearly scoped commissioning and price wording, even if the old classification is changed.
 const explicitRules=[
  ["IVR",/^(?:записать |запись )/,"PRODUCTION_SCOPE_CANDIDATE"],
  ["RADIO",/^(?:заказать |запись |аудиореклама (?:заказать|записать)$)/,"PRODUCTION_SCOPE_CANDIDATE"],
  ["AUDIOBOOK",/^(?:заказать |заказ на )/,"PRODUCTION_SCOPE_CANDIDATE"],
  ["AUDIOBOOK",/^(?:сколько стоит |стоимость )| цена$/,"COST_REVIEW_NOT_ORDER"],
  ["VIDEO-SERVICE",/стоимость$| цена$/,"COST_REVIEW_NOT_ORDER"]
 ];
 const overlooked_explicit_queries=[];
 for(let j=0;j<flat.length;j++){
  const {p,q}=flat[j],rule=explicitRules.find(([id,rx])=>id===p.route_id&&rx.test(q.query));
  if(rule&&sg.observations[j].disposition!==rule[2])overlooked_explicit_queries.push({query:q.query,expected_disposition:rule[2],actual_disposition:sg.observations[j].disposition});
 }
 return {articles_observed:a.entries.length,known_explicit_credit_articles:explicit.length,classification_conflicts,review_candidates,unexposed_direct_credits,
         measured_search_routes,measured_search_conflicts,overlooked_explicit_queries,
         voice_credit_contexts:exposures.size,translation_credit_contexts:[...exposures.values()].filter(Boolean).length,attention_connection,
         status:classification_conflicts.length||unexposed_direct_credits.length||!attention_connection||measured_search_conflicts.length||overlooked_explicit_queries.length?"ACTION_REQUIRED":"KNOWN_CROSS_SOURCE_JOINS_CLOSED",
         live_media_verified:false,full_editorial_review:false,website_release:"HOLD"};
}
if(require.main===module){
 try{const r=observe(load());console.log(JSON.stringify(r,null,2));if(process.argv.includes("--check")&&r.status!=="KNOWN_CROSS_SOURCE_JOINS_CLOSED")process.exitCode=1;}
 catch(e){console.error("FAIL: "+e.message);process.exitCode=1;}
}
module.exports={load,observe};
