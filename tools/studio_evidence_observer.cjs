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
 attention:"research/attention/GSC_ATTENTION_SNAPSHOT_2026-11-30.json"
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
 const queryRules=[
  ["IVR","corporate_ivr_recording","RECORDING_REQUEST",/^(?:записать |запись )/],
  ["RADIO","radio_spot","RECORDING_REQUEST",/^(?:заказать |запись |аудиореклама (?:заказать|записать)$)/],
  ["AUDIOBOOK","audiobook_recording","RECORDING_REQUEST",/^(?:заказать |заказ на )/],
  ["AUDIOBOOK","audiobook_quote","PRICE_INFORMATION_REQUEST",/^(?:сколько стоит |стоимость )| цена$/]
 ];
 const queryOwners=new Map();
 for(const t of d.tasks.tasks)for(const alias of t.aliases){
  const key=alias.normalize("NFKC").toLowerCase().replace(/ё/g,"е").trim().replace(/\s+/g," ").replace(/[?! .]+$/,"").trim();
  if(queryOwners.has(key))throw Error("duplicate query alias");queryOwners.set(key,t.id);
 }
 const measured_buyer_query_routes=[],unmapped_measured_buyer_queries=[];
 for(const [page_id,task_id,intent,rule] of queryRules){
  const p=d.attention.page_metrics.find(x=>x.route_id===page_id),t=task.get(task_id);
  if(!p)throw Error("missing measured buyer page");
  const rows=p.query_sample.rows.filter(r=>rule.test(r.query));
  for(const r of rows){
   const aliasOwner=queryOwners.get(r.query);
   if(aliasOwner!==task_id||t?.measured_buyer_search?.page_id!==page_id||t?.measured_buyer_search?.intent!==intent)
    unmapped_measured_buyer_queries.push({query:r.query,expected_task_id:task_id,observed_alias_owner:aliasOwner??null,intent,impressions:r.impressions,clicks:r.clicks});
   else measured_buyer_query_routes.push({query:r.query,task_id,intent,page:p.observed_url,impressions:r.impressions,clicks:r.clicks,orders:null,ai_citations:null,current_price:null});
  }
 }
 return {articles_observed:a.entries.length,known_explicit_credit_articles:explicit.length,classification_conflicts,review_candidates,unexposed_direct_credits,
         measured_buyer_query_routes,unmapped_measured_buyer_queries,
         voice_credit_contexts:exposures.size,translation_credit_contexts:[...exposures.values()].filter(Boolean).length,attention_connection,
         status:classification_conflicts.length||unexposed_direct_credits.length||!attention_connection||unmapped_measured_buyer_queries.length?"ACTION_REQUIRED":"KNOWN_CROSS_SOURCE_JOINS_CLOSED",
         live_media_verified:false,full_editorial_review:false,website_release:"HOLD"};
}
if(require.main===module){
 try{const r=observe(load());console.log(JSON.stringify(r,null,2));if(process.argv.includes("--check")&&r.status!=="KNOWN_CROSS_SOURCE_JOINS_CLOSED")process.exitCode=1;}
 catch(e){console.error("FAIL: "+e.message);process.exitCode=1;}
}
module.exports={load,observe};
