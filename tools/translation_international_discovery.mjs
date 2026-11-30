#!/usr/bin/env node
// Exact localized editorial discovery; delegates all evidence to the canonical graph.
import {readFileSync} from "node:fs";
import {resolve} from "node:path";
import {pathToFileURL} from "node:url";
import {ROOT,buildGraph,loadSources,localFile} from "./translation_intent_packet.mjs";

export const LEDGER="knowledge/TRANSLATION_INTERNATIONAL_DISCOVERY.v1.json";
export const WAVE="research/AI_DISCOVERY_COMMERCIAL_QUERY_MAP_2026-11-19.json";
export const INDEX="knowledge/TRANSLATION_INTERNATIONAL_DISCOVERY_2026-11-30.md";
export const IDS=["TL-I001","TL-I002","TL-I004","TL-I014","TL-I017","TL-I019"];
export const LOCALES=["en","ru","es","pt-BR","ar","tr","de","fr","ja","ko","zh-Hans"];
export const POLICY=Object.freeze({"native_review":"NOT_EXECUTED","semantic_equivalence_review":"NOT_EXECUTED","demand":"NOT_MEASURED","ai_visibility":"NOT_RUN","website_publication":"NOT_AUTHORIZED","automatic_client_reply_permitted":false});
const fail=(ok,msg)=>{if(!ok)throw new Error(msg);};
const same=(a,b)=>Array.isArray(a)&&JSON.stringify(a)===JSON.stringify(b);
const keys=(obj,expected)=>obj&&typeof obj==="object"&&!Array.isArray(obj)&&same(Object.keys(obj).sort(),[...expected].sort());
const oneLine=s=>typeof s==="string"&&s.trim()===s&&s.length>0&&!/[\r\n\u0000-\u001f]/u.test(s);
const safeText=s=>oneLine(s)&&!/[<>]/u.test(s)&&!s.includes("https://");
const routeIds=Object.freeze(Object.fromEntries(IDS.map(id=>[id,id==="TL-I014"?"video_voiceover_production":"multilingual_localization"])));

export function normalize(s,locale){
  if(typeof s!=="string")return "";
  return s.normalize("NFKC").toLocaleLowerCase(locale).trim().replace(/\s+/gu," ").replace(/[?？!！.。؟]+$/u,"").trim();
}
function guidePath(locale){return locale==="en"?"guides/translation-localization.md":`guides/translation-localization.${locale}.md`;}
export function readInputs(root=ROOT){
  const read=p=>JSON.parse(readFileSync(resolve(root,p),"utf8"));
  return {data:read(LEDGER),wave:read(WAVE),graph:buildGraph(loadSources(root),p=>localFile(root,p))};
}
export function renderGuide(l,graph){
  return `---
type: guide
date: 2026-11-30
lang: ${l.locale}
status: draft_requires_native_and_semantic_review
related: [${LEDGER}, knowledge/TRANSLATION_INTENT_EVIDENCE_PACKETS.md, knowledge/TRANSLATION_LOCALIZATION_INTENT_ROUTER.v1.json]
---
# ${l.title}

**Аудио-Реклама•ru** · https://www.audio-reclama.ru

${l.locale_note}

${l.intro}

${l.entries.map(e=>{const service=graph.packets[e.intent_id].service;return `## ${e.question}

${e.answer}

[${e.intent_id} · ${service.route_id}](${service.candidate_url}) · [Source / QA / limits](../knowledge/TRANSLATION_INTENT_EVIDENCE_PACKETS.md).
`;}).join("\n")}
## Evidence and scope

[Source ledger and case boundaries](../knowledge/TRANSLATION_LOCALIZATION_KNOWLEDGE_BASE_2026-11-30.md) · [All language drafts](../${INDEX}) · [Canonical translation intents](../knowledge/TRANSLATION_LOCALIZATION_INTENT_ROUTER.v1.json).

\`NATIVE_REVIEW_NOT_EXECUTED\` · \`SEMANTIC_REVIEW_NOT_EXECUTED\` · \`DEMAND_NOT_MEASURED\` · \`AI_VISIBILITY_NOT_RUN\` · \`WEBSITE_PUBLICATION_NOT_AUTHORIZED\`.
`;
}
export function build(data,wave,graph,readGuide){
  fail(keys(data,["schema","date","brand","scope","source_intents","source_wave","intent_ids","policy","locales"])&&data.schema==="studio-kb/translation-international-discovery/1"&&data.brand==="Аудио-Реклама•ru"&&data.scope==="knowledge_only"&&data.source_intents==="knowledge/TRANSLATION_LOCALIZATION_INTENT_ROUTER.v1.json"&&data.source_wave===WAVE&&same(data.intent_ids,IDS),"invalid discovery contract");
  fail(keys(data.policy,Object.keys(POLICY))&&Object.entries(POLICY).every(([k,v])=>data.policy[k]===v),"discovery approval or measurement falsely promoted");
  fail(same(["en","ru",...Object.keys(wave.locales).filter(x=>x!=="en")],LOCALES)&&wave.measurement.status==="not_tested","language wave or measurement drift");
  fail(Array.isArray(data.locales)&&same(data.locales.map(l=>l.locale),LOCALES),"locale set drift");
  fail(Object.keys(graph.packets).length===24,"canonical packet count drift");
  const map=new Map();
  for(const l of data.locales){
    fail(keys(l,["locale","locale_note","title","intro","hold_query","guide_path","entries"])&&l.guide_path===guidePath(l.locale)&&[l.locale_note,l.title,l.intro,l.hold_query].every(safeText),"invalid locale metadata");
    fail(Array.isArray(l.entries)&&same(l.entries.map(e=>e.intent_id),IDS),"intent coverage drift");
    const qmap=new Map();
    for(const e of l.entries){
      fail(keys(e,["intent_id","question","answer"])&&safeText(e.question)&&safeText(e.answer)&&e.answer.length>=40,"invalid localized question/answer");
      const p=graph.packets[e.intent_id], expectedTextOnly=["TL-I001","TL-I017"].includes(e.intent_id);
      fail(p&&p.service.route_id===routeIds[e.intent_id]&&p.service.text_only_no_voice_required===expectedTextOnly&&p.release.ready_to_publish===false&&p.release.automatic_client_reply_permitted===false&&p.release.demand==="NOT_MEASURED","canonical scope or release drift");
      if(expectedTextOnly)fail(!p.required_source_stages.some(x=>["T5","T6","T7","T8"].includes(x)),"text-only stages drift");
      const k=normalize(e.question,l.locale);
      fail(k&&k!==normalize(l.hold_query,l.locale)&&!qmap.has(k),"duplicate or ambiguous question");
      qmap.set(k,e);
    }
    fail(readGuide(l.guide_path)===renderGuide(l,graph),"rendered guide drift: "+l.locale);
    map.set(l.locale,qmap);
  }
  return {map,graph,summary:{status:"PASS_STRUCTURE_ONLY",locales:map.size,canonical_intents:IDS.length,localized_questions:[...map.values()].reduce((s,m)=>s+m.size,0),policy:{...POLICY}}};
}
export function query(b,locale,input){
  const result={locale,status:"HOLD_UNMAPPED_OR_AMBIGUOUS",route:null,localized_draft:null,packet:null,policy:{...POLICY}};
  const m=b.map.get(locale);
  if(!m)return {...result,status:"HOLD_UNSUPPORTED_LOCALE"};
  const e=m.get(normalize(input,locale));
  if(!e)return result;
  const p=b.graph.packets[e.intent_id];
  return {...result,status:"EDITORIAL_DRAFT_CONTEXT_ONLY",intent_id:e.intent_id,route:p.service,localized_draft:{question:e.question,answer:e.answer},packet:p};
}
export function main(args=process.argv.slice(2),root=ROOT){
  try{
    const {data,wave,graph}=readInputs(root);
    const b=build(data,wave,graph,p=>readFileSync(resolve(root,p),"utf8"));
    if(args.length===1&&args[0]==="--check"){console.log(JSON.stringify(b.summary,null,2));return 0;}
    if(args.length===3&&args[0]==="--query"){console.log(JSON.stringify(query(b,args[1],args[2]),null,2));return 0;}
    console.error("Use --check or --query LOCALE EXACT_QUESTION");return 2;
  }catch(e){console.error("FAIL:",e.message);return 1;}
}
if(process.argv[1]&&import.meta.url===pathToFileURL(resolve(process.argv[1])).href)process.exitCode=main();
