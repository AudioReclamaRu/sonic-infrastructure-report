import test from "node:test";
import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import {resolve} from "node:path";
import {ROOT} from "../translation_intent_packet.mjs";
import {build,readInputs,query,renderGuide,POLICY} from "../translation_international_discovery.mjs";

const inputs=readInputs();
const readGuide=p=>readFileSync(resolve(ROOT,p),"utf8");
const baseline=()=>build(inputs.data,inputs.wave,inputs.graph,readGuide);
const clone=x=>JSON.parse(JSON.stringify(x));
function reject(name,mutate,match){
  test(name,()=>{const x=clone(inputs);mutate(x);assert.throws(()=>build(x.data,x.wave,x.graph,readGuide),match);});
}
test("11 locales, 66 exact questions, six existing intents",()=>{const b=baseline();assert.equal(b.summary.locales,11);assert.equal(b.summary.localized_questions,66);assert.equal(b.summary.canonical_intents,6);assert.deepEqual(b.summary.policy,POLICY);});
test("all exact routes delegate to canonical evidence with closed release flags",()=>{const b=baseline();for(const l of inputs.data.locales)for(const e of l.entries){const p=query(b,l.locale,e.question);assert.equal(p.intent_id,e.intent_id);assert.deepEqual(p.packet,inputs.graph.packets[e.intent_id]);assert.equal(p.packet.release.ready_to_publish,false);assert.equal(p.policy.automatic_client_reply_permitted,false);}});
test("two text-only modes in every locale remain without voice stages",()=>{const b=baseline();for(const l of inputs.data.locales)for(const e of l.entries.filter(x=>["TL-I001","TL-I017"].includes(x.intent_id))){const p=query(b,l.locale,e.question);assert.equal(p.route.text_only_no_voice_required,true);assert.ok(!p.packet.required_source_stages.some(x=>["T5","T6","T7","T8"].includes(x)));}});
test("generic translator queries never imply a studio commission",()=>{const b=baseline();for(const l of inputs.data.locales){const p=query(b,l.locale,l.hold_query);assert.equal(p.status,"HOLD_UNMAPPED_OR_AMBIGUOUS");assert.equal(p.route,null);assert.equal(p.packet,null);}});
test("no fuzzy or cross-locale fallback",()=>{const b=baseline();assert.equal(query(b,"en",inputs.data.locales.find(l=>l.locale==="ja").entries[0].question).route,null);assert.equal(query(b,"en","translation plus app deployment").route,null);assert.equal(query(b,"pt-PT",inputs.data.locales.find(l=>l.locale==="pt-BR").entries[0].question).status,"HOLD_UNSUPPORTED_LOCALE");});
test("trim and question punctuation normalization",()=>{const b=baseline();const e=inputs.data.locales[0].entries[0];assert.equal(query(b,"en","  "+e.question.toUpperCase()+"  ").intent_id,e.intent_id);});
test("human guides match registry",()=>{for(const l of inputs.data.locales)assert.equal(readGuide(l.guide_path),renderGuide(l,inputs.graph));});
reject("native review cannot be invented",x=>x.data.policy.native_review="PASS",/falsely promoted/);
reject("semantic review cannot be invented",x=>x.data.policy.semantic_equivalence_review="PASS",/falsely promoted/);
reject("search demand cannot be invented",x=>x.data.policy.demand="MEASURED",/falsely promoted/);
reject("AI visibility cannot be invented",x=>x.data.policy.ai_visibility="PASS",/falsely promoted/);
reject("website release cannot be granted",x=>x.data.policy.website_publication="AUTHORIZED",/falsely promoted/);
reject("locale missing",x=>x.data.locales.pop(),/locale set drift/);
reject("locale duplicated",x=>x.data.locales[1].locale="en",/locale set drift/);
reject("canonical intent substituted",x=>x.data.locales[0].entries[0].intent_id="TL-I003",/intent coverage drift/);
reject("missing localized answer",x=>x.data.locales[0].entries[0].answer="",/invalid localized/);
reject("duplicate normalized question",x=>x.data.locales[0].entries[1].question=x.data.locales[0].entries[0].question.toUpperCase(),/duplicate or ambiguous/);
reject("generic term promoted",x=>x.data.locales[0].entries[0].question=x.data.locales[0].hold_query,/duplicate or ambiguous/);
reject("guide path traversal",x=>x.data.locales[0].guide_path="../outside.md",/invalid locale metadata/);
reject("guide diverges from registry",x=>x.data.locales[0].entries[0].answer+=" Changed.",/rendered guide drift/);
reject("text-only request forced into voice",x=>x.graph.packets["TL-I001"].service.text_only_no_voice_required=false,/canonical scope/);
reject("text-only voice stage injected",x=>x.graph.packets["TL-I017"].required_source_stages.push("T7"),/text-only stages/);
reject("dubbing route replaced by general translation",x=>x.graph.packets["TL-I014"].service.route_id="multilingual_localization",/canonical scope/);
reject("canonical answer auto-publication",x=>x.graph.packets["TL-I002"].release.ready_to_publish=true,/canonical scope/);
reject("previous prompt measurement overwritten",x=>x.wave.measurement.status="tested",/language wave or measurement drift/);
