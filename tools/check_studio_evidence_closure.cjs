#!/usr/bin/env node
"use strict";
// Structural checks of the frozen evidence overlay; not a new source retrieval or expert signoff.
const fs=require("node:fs"),path=require("node:path");
const paths={
  "archive": "knowledge/DZEN_FULL_ARTICLE_TRIAGE_2026-12-01.v1.json",
  "portfolio": "knowledge/STUDIO_PORTFOLIO_LITERAL_EVIDENCE.v1.json",
  "translation": "knowledge/TRANSLATION_NINE_CAPABILITY_EVIDENCE.v1.json",
  "citation": "knowledge/STUDIO_EVIDENCE_ORIGIN_CITATION_AUDIT.v1.json",
  "bridge": "knowledge/DZEN_20261126_V2_SOURCE_BRIDGE.v1.json",
  "inventory": "knowledge/STUDIO_PORTFOLIO_SOURCE_INVENTORY.v1.json",
  "catalog": "knowledge/STUDIO_PORTFOLIO_SEMANTIC_CATALOG.v1.json",
  "atlas": "knowledge/STUDIO_COMPETENCE_ATLAS.v1.json",
  "cases": "knowledge/STUDIO_COMPETENCE_CASES.v1.json",
  "translationCases": "knowledge/TRANSLATION_LOCALIZATION_CASE_ATLAS.v2.json",
  "external": "research/industry-authority/data/external_production_credits.v1.json"
};
function validate(d) {
 const result=[];const check=(name,ok)=>{result.push({name,pass:!!ok});};
 const unique=(v)=>new Set(v).size===v.length, same=(a,b)=>a.length===b.length&&unique(a)&&unique(b)&&a.every(x=>b.includes(x));
 const {archive:a,portfolio:p,translation:t,citation:c,bridge:b,inventory:i,catalog:m,atlas:k,cases:j,translationCases:tc,external:e}=d;
 const archived=b.posts.filter(x=>x.type==="article"),byPost=new Map(archived.map(x=>[x.post_id,x])),entries=new Map(a.entries.map(x=>[x.post_id,x]));
 check("archive exact article ID coverage",same(a.entries.map(x=>x.post_id),archived.map(x=>x.post_id))&&a.entries.length===153);
 check("archive classifications all assigned",a.entries.every(x=>typeof x.classification==="string"&&x.classification!=="UNCLASSIFIED_REQUIRES_EDITOR"));
 check("archive bucket counts",Object.values(a.totals.buckets).reduce((x,y)=>x+y,0)===153&&Object.entries(a.totals.buckets).every(([key,n])=>n===a.entries.filter(x=>x.classification===key).length));
 check("archive pinned Markdown IDs",a.entries.every(x=>x.archive_markdown_blob===byPost.get(x.post_id)?.archived_blob_sha&&x.archive_markdown_path===byPost.get(x.post_id)?.archived_markdown_path));
 check("archive character totals",a.entries.reduce((n,x)=>n+x.body_characters,0)===712015&&a.totals.body_characters===712015);
 check("archive direct bylines and credit coverage",a.credit_anchors.length===30&&a.credit_anchors.filter(x=>x.role==="AUTHOR").length===7&&unique(a.credit_anchors.map(x=>x.id))&&same(a.entries.flatMap(x=>x.credit_anchor_ids),a.credit_anchors.map(x=>x.id)));
 check("archive credit line bounds",a.credit_anchors.concat(a.production_self_credit_anchors).every(x=>entries.has(x.post_id)&&x.jsonl_line===entries.get(x.post_id).jsonl_line&&Number.isInteger(x.body_line)&&x.body_line>=1&&x.body_line<=entries.get(x.post_id).body_lines&&x.exact_fragment.length>0));
 check("archive not promoted to approved editorial",a.policy.full_editorial_review===false&&a.policy.new_client_cases===0&&a.entries.every(x=>x.full_body_machine_scanned===true&&x.editorial_signoff===false&&x.site_publication==="NOT_AUTHORIZED"));
 const objects=new Map(m.objects.map(x=>[x.id,x])),occ=new Map(i.media_rows.map(x=>[x.id,x])),cap=new Set(k.competencies.map(x=>x.id)),caseIDs=new Set(j.projects.map(x=>x.id));
 check("portfolio exact object coverage",same(p.entries.map(x=>x.media_id),m.objects.map(x=>x.id))&&p.entries.length===236);
 check("portfolio 242 unique occurrence anchors",same(p.entries.flatMap(x=>x.anchors.map(y=>y.occurrence_id)),i.media_rows.map(x=>x.id))&&p.unresolved_occurrences.length===0);
 check("portfolio original references preserved",p.entries.every(x=>{let o=objects.get(x.media_id);return !!o&&x.reference_key===o.reference_key&&same(x.anchors.map(y=>y.occurrence_id),o.occurrence_ids)&&same(x.prior_case_context_ids,o.case_context_ids)}));
 check("portfolio literal locators",p.entries.every(x=>x.anchors.every(y=>{let v=occ.get(y.occurrence_id);return !!v&&y.literal===v.media_ref&&y.template===v.template&&y.old_locator===v.line&&Math.abs(y.literal_line-v.line)<=3&&y.url.endsWith("/"+y.template+"#L"+y.literal_line)})));
 check("portfolio locator correction count",p.entries.flatMap(x=>x.anchors).filter(x=>x.literal_line!==x.old_locator).length===87);
 check("portfolio 183 formerly unlinked covered",p.entries.filter(x=>!x.prior_case_context_ids.length&&!x.unresolved_occurrence_ids.length).length===183);
 check("portfolio known capabilities and cases",p.entries.every(x=>x.capability_context_ids.every(y=>cap.has(y))&&x.prior_case_context_ids.every(y=>caseIDs.has(y))&&x.additional_case_context.every(y=>caseIDs.has(y.case_id)&&/NOT_|ONLY/.test(y.relationship))));
 check("portfolio unknown and Audio+ don't become studio case",p.entries.filter(x=>["audio_plus_sample","unidentified_video"].includes(x.topic_id)).every(x=>x.capability_context_ids.length===0&&x.additional_case_context.length===0));
 check("portfolio no execution or rights claims",p.entries.every(x=>x.media_bytes_verified===false&&x.playback_verified===false&&x.client_confirmed===false&&x.rights_verified===false&&x.publication==="NOT_AUTHORIZED")&&p.totals.actual_new_confirmed_cases===0);
 const gaps=k.competencies.filter(x=>x.family==="TRANSLATION"&&!x.related_case_ids.length),trCases=new Set(tc.entries.map(x=>x.id));
 check("translation exactly nine baseline gaps",same(t.entries.map(x=>x.capability_id),gaps.map(x=>x.id))&&t.entries.length===9);
 check("translation exact locators 18 and 6",t.entries.flatMap(x=>x.source_anchors).length===18&&t.entries.flatMap(x=>x.archive_anchors).length===6&&t.entries.every(x=>x.source_anchors.every(y=>y.line>0&&y.fragment.length>0&&y.url.endsWith("#L"+y.line))));
 check("translation context links valid",t.entries.every(x=>x.existing_case_context.every(y=>trCases.has(y))&&x.archive_anchors.every(y=>entries.has(y.post_id)&&y.jsonl_line===entries.get(y.post_id).jsonl_line&&y.body_line<=entries.get(y.post_id).body_lines)));
 check("translation nine execution gaps remain",t.entries.every(x=>x.execution_status==="NOT_ESTABLISHED_FOR_EXACT_SCOPE"&&x.client_confirmation===false&&x.rights_verified===false&&x.ready_to_publish===false&&x.missing_production_evidence.length>0)&&t.totals.open_execution_gaps===9);
 check("citation source record IDs",same(c.entries.map(x=>x.id),e.records.map(x=>x.id))&&c.entries.length===10);
 check("citation award origin deduplication",new Set(c.entries.filter(x=>/AWARD/.test(x.evidence_class)).map(x=>x.origin_group)).size===1&&c.totals.award_origin_groups===1);
 check("citation participating agency origin deduplication",c.entries.filter(x=>x.evidence_class==="PARTICIPATING_AGENCY_CREDIT_CANDIDATE").length===2&&new Set(c.entries.filter(x=>x.evidence_class==="PARTICIPATING_AGENCY_CREDIT_CANDIDATE").map(x=>x.origin_group)).size===1);
 check("citation unknown not zero or organic traffic",c.measurement.current_ai_citation_rate===null&&c.measurement.current_bing_citations===null&&c.measurement.search_console.kind==="ORGANIC_SEARCH_NOT_AI_CITATION"&&c.entries.every(x=>x.refetched_external===false&&x.ai_citation_observed===false));
 return result;
}
const root=path.resolve(__dirname,"..");
const d=Object.fromEntries(Object.entries(paths).map(([k,p])=>[k,JSON.parse(fs.readFileSync(path.join(root,p),"utf8"))]));
const results=validate(d);
function validateLetters(j){const r=j.records;return [
r.length===5&&new Set(r.map(x=>x.id)).size===5,
new Set(r.map(x=>x.issuer)).size===5&&new Set(r.map(x=>x.source.content_sha256)).size===5,
r.every(x=>/^[a-f0-9]{64}$/.test(x.source.content_sha256)&&/^[a-f0-9]{40}$/.test(x.source.blob_sha)&&x.source.size_bytes>0&&x.source.repository_image.endsWith(x.source.repository_path)&&x.source.public_image.endsWith(x.source.repository_path)&&x.source.template_url.endsWith("#L"+x.source.template_line)),
r.filter(x=>x.document_date!==null).length===2&&r.find(x=>x.id==="LETTER-001").document_date==="2020-01-24"&&r.find(x=>x.id==="LETTER-004").document_date==="2019-08-08",
r.every(x=>x.provenance==="CLIENT_ORGANIZATION_ATTRIBUTED_DOCUMENT_ON_STUDIO_HOST"&&x.read_status==="VISUALLY_READ_FROM_PINNED_REPOSITORY_SCAN"&&x.issuer_authentication==="NOT_INDEPENDENTLY_AUTHENTICATED"&&x.public_image_live_bytes==="NOT_RETRIEVED_DIRECTLY"),
r.every(x=>x.quantitative_outcome_verified===false&&x.contract_acceptance_verified===false&&x.redistribution_rights==="NOT_REVALIDATED"&&x.current_relationship==="NOT_ESTABLISHED"),
r.find(x=>x.id==="LETTER-001").case_context_ids.includes("CASE-004")&&r.find(x=>x.id==="LETTER-001").limits.includes("7 000+")&&r.every(x=>x.visual_fragments.length>0&&x.limits.length>0),
j.totals.scans_visually_read===5&&j.totals.independently_authenticated_letters===0&&j.totals.independently_verified_numeric_outcomes===0
]}
const letters=JSON.parse(fs.readFileSync(path.join(root,"knowledge/STUDIO_CLIENT_LETTER_EVIDENCE.v1.json"),"utf8"));
validateLetters(letters).forEach((pass,i)=>results.push({name:"client letter evidence guard "+(i+1),pass}));
const forgedLetter=JSON.parse(JSON.stringify(letters));forgedLetter.records[0].quantitative_outcome_verified=true;
results.push({name:"reject promotion of Vnukovo quantity to verified client evidence",pass:validateLetters(forgedLetter).some(x=>!x)});
const mutations=[["false playback proof",x=>x.portfolio.entries[0].playback_verified=true],["remove an archive article",x=>x.archive.entries.pop()],["fabricate completed translation",x=>x.translation.entries[0].client_confirmation=true],["zero unmeasured AI citation",x=>x.citation.measurement.current_ai_citation_rate=0],["wrong locator",x=>x.portfolio.entries[0].anchors[0].literal_line+=10],["double-count award",x=>x.citation.entries.find(y=>y.id==="EXT-004").origin_group="FAKE_SECOND_AWARD"]];
for(const [name,mutate] of mutations){const q=JSON.parse(JSON.stringify(d));mutate(q);results.push({name:"reject "+name,pass:validate(q).some(y=>!y.pass)});}

function checkWow(doc,graph,external,archive,cases){
 const result=[];const check=(name,ok)=>result.push({name:"WOW "+name,pass:!!ok});
 const rows=doc.records, byID=new Map(rows.map(x=>[x.id,x]));
 check("exact visual record identities",rows.length===7&&byID.size===7&&new Set(rows.map(x=>x.blob_sha)).size===7&&Array.from({length:7},(_,i)=>"WOW-VIS-0"+(i+1)).every(id=>byID.has(id)));
 check("pinned source locators",rows.every(x=>/^[a-f0-9]{64}$/.test(x.sha256)&&/^[a-f0-9]{40}$/.test(x.blob_sha)&&x.repository_url==="https://gitlab.com/audioreclama/audio-reclama-ru-site/-/blob/"+doc.source_revision+"/"+x.path.split("/").map(encodeURIComponent).join("/")&&x.read_status==="VISUALLY_READ_PINNED_IMAGE"&&x.size_bytes>0&&x.live_image_revalidated===false&&x.rights_verified===false&&x.limit.length>0));
 const award=doc.award, ex=external.records.filter(x=>award.existing_source_ids.includes(x.id));
 check("same award origin not extra wins",award.additional_awards===0&&award.origin_group==="WOW_2018_RESULTS"&&award.claim_group==="WOW_2018_RADIO_GOLD"&&ex.length===2&&ex.every(x=>x.origin_group===award.origin_group&&x.claim_group===award.claim_group)&&award.visual_document_id==="WOW-VIS-01"&&byID.get(award.visual_document_id)?.grade==="ORGANIZER_ATTRIBUTED_DIPLOMA_PHOTOGRAPH");
 check("official grade distinct from historical wording",award.official_grade==="GOLD_PER_EXISTING_ORGANIZER_RECORD"&&award.historical_grand_prix_wording_not_canonical===true&&award.existing_organizer_record_retrieved_this_cycle===false&&ex.some(x=>x.id==="EXT-003"&&x.url===award.organizer_url));
 const p=doc.production, ar=archive.entries.find(x=>x.post_id===p.archive.post_id);
 check("archive source and existing case linkage",doc.case_id==="CASE-001"&&cases.projects.some(x=>x.id===doc.case_id)&&ar?.jsonl_line===p.archive.jsonl_line&&ar?.url===p.archive.public_url&&p.archive.body_line>0&&p.archive.body_line<=ar.body_lines&&p.archive.blob_sha===archive.source.blob_sha);
 check("historical written credits only",p.source_id==="WOW-VIS-04"&&byID.get(p.source_id)?.grade==="FIRST_PARTY_PRODUCTION_SCRIPT_AND_CREDIT_CARD"&&p.related_professional_ids.join(",")==="AP-004,AP-005,AP-006"&&p.related_professional_ids.every(id=>graph.persons.some(x=>x.id===id)&&graph.credits.some(x=>x.person_id===id&&x.post_id===p.archive.post_id&&x.role==="VOICE")));
 const m=doc.reported_campaign_metrics;
 check("reported metric identities and source",m.source_id==="WOW-VIS-05"&&byID.get(m.source_id)?.grade==="HISTORICAL_CAMPAIGN_METRIC_CARD_ORIGIN_UNVERIFIED"&&m.classification==="HISTORICAL_GRAPHIC_REPORTED_NOT_INDEPENDENTLY_VERIFIED"&&m.claims.map(x=>x.id+":"+x.metric+":"+x.display_value).join(",")==="WOW-METRIC-01:calls:×2,WOW-METRIC-02:brand_recognition:×1.7,WOW-METRIC-03:apartments_sold_per_month:22");
 check("unmeasured inputs stay unknown",m.claims.every(x=>x.baseline===null&&x.period===null&&x.measurement_method===null&&x.fragment.length>0));
 check("no outcome promotion",m.raw_data_available===false&&m.customer_source_authenticated===false&&m.causal_attribution_verified===false&&m.independent_numeric_outcome_verified===false&&m.required_evidence.length===4);
 check("unrelated award logo is not a win",byID.get("WOW-VIS-07")?.grade==="THIRD_PARTY_EVENT_LOGO_ONLY"&&doc.release==="KNOWLEDGE_ONLY_NO_SITE_PUBLICATION");
 return result;
}
const wow=JSON.parse(fs.readFileSync(path.join(root,"knowledge/STUDIO_WOW_2018_VISUAL_EVIDENCE.v1.json"),"utf8"));
const wowGraph=JSON.parse(fs.readFileSync(path.join(root,"research/industry-authority/data/archive_professional_graph.v1.json"),"utf8"));
const wowArgs=[wowGraph,d.external,d.archive,d.cases];
results.push(...checkWow(wow,...wowArgs));
const wowMutations=[["extra award",x=>x.award.additional_awards=1],["verified client performance",x=>x.reported_campaign_metrics.independent_numeric_outcome_verified=true],["unmeasured baseline to zero",x=>x.reported_campaign_metrics.claims[0].baseline=0],["foreign logo as award",x=>x.records[6].grade="AWARD"],["wrong metric",x=>x.reported_campaign_metrics.claims[2].display_value="220"]];
for(const [name,mutate] of wowMutations){const q=JSON.parse(JSON.stringify(wow));mutate(q);results.push({name:"reject WOW "+name,pass:checkWow(q,...wowArgs).some(x=>!x.pass)});}

function checkPartnerRecheck(doc, ext){
 const out=[]; const check=(name,ok)=>out.push({name:"partner recheck "+name,pass:!!ok});
 const rows=doc.records, ids=rows.flatMap(x=>x.embedded_video_ids);
 check("same existing two claim groups", rows.length===2&&rows.map(x=>x.id).join(",")==="EXT-001,EXT-002"&&rows.every(x=>ext.records.some(y=>y.id===x.id&&y.url===x.url&&y.origin_group===x.origin_group&&y.claim_group===x.claim_group)));
 check("single agency origin explicit credit",new Set(rows.map(x=>x.origin_group)).size===1&&rows.every(x=>x.origin_group==="KSAN_APEC_2012"&&x.read_state==="DIRECT_TEXT_AND_IFRAME_LINKS_RETRIEVED"&&x.credit_locator==="Команда проекта / Озвучка роликов"&&Array.isArray(x.credit_literal_tokens)&&JSON.stringify(x.credit_literal_tokens)===JSON.stringify(["Студия ","audio","-","reclama",".","ru"])&&x.canonical_credit_display==="Студия Аудио-Реклама•ru"&&x.evidence_class==="PARTICIPATING_AGENCY_EXPLICIT_HISTORICAL_CREDIT"));
 check("distinct media locators, not verified delivery counts",rows.map(x=>x.embedded_video_count).join(",")==="14,2"&&rows.every(x=>x.embedded_video_ids.length===x.embedded_video_count&&x.verified_individual_voiceover_count===null)&&ids.length===16&&new Set(ids).size===16&&ids.every(x=>/^[A-Za-z0-9_-]{11}$/.test(x)));
 check("no direct customer, translation, rights or playback promotion",rows.every(x=>x.client_acceptance_verified===false&&x.direct_client_contract_verified===false&&x.rights_verified===false&&x.translation_delivery_verified===false&&x.media_playback_verified===false));
 check("museum origin and access boundaries",doc.museum.sources.some(x=>x.origin==="NGHM_PUBLISHER"&&x.read_state==="DIRECT_TEXT_RETRIEVED")&&doc.museum.sources.some(x=>x.read_state==="INDEXED_TEXT_DIRECT_404")&&doc.museum.studio_named_by_museum_in_checked_text===false&&doc.museum.studio_role_independently_verified===false&&doc.museum.media_identity_verified===false);
 check("no cross-campaign promotion",doc.negative_control.publication_date==="2019-02-14"&&doc.negative_control.accepted_as_wow_2018_source===false);
 check("counts and release scope",doc.counts.agency_credit_claim_groups===2&&doc.counts.agency_credit_origin_groups===1&&doc.counts.embedded_video_ids===16&&doc.counts.verified_playback_count===0&&doc.counts.new_independent_end_customer_acceptances===0&&doc.release==="KNOWLEDGE_ONLY_NO_SITE_PUBLICATION");
 return out;
}
const partnerDoc=JSON.parse(fs.readFileSync(path.join(root,"knowledge/STUDIO_PARTNER_CREDIT_DIRECT_RECHECK.v1.json"),"utf8"));
results.push(...checkPartnerRecheck(partnerDoc,d.external));
for(const [name,mutate] of [["fabricated client acceptance",x=>x.records[0].client_acceptance_verified=true],["second agency origin",x=>x.records[1].origin_group="OTHER"],["invented delivered count",x=>x.records[0].verified_individual_voiceover_count=14],["duplicate video",x=>x.records[1].embedded_video_ids[0]=x.records[0].embedded_video_ids[0]],["museum supplier promotion",x=>x.museum.studio_role_independently_verified=true],["cross-campaign credit",x=>x.negative_control.accepted_as_wow_2018_source=true]]){
 const q=JSON.parse(JSON.stringify(partnerDoc));mutate(q);
 results.push({name:"reject partner recheck "+name,pass:checkPartnerRecheck(q,d.external).some(x=>!x.pass)});
}

function checkTranslationScope(doc, translationCases) {
 const out=[]; const check=(name,ok)=>out.push({name:"translation scope "+name,pass:!!ok});
 const rows=doc.case_claims, gap=doc.form_gap, ids=new Set(translationCases.entries.map(x=>x.id));
 check("existing cases only", rows.length===3&&rows.map(x=>x.case_id).join(",")==="TL-C001,TL-C002,TL-C003"&&rows.every(x=>ids.has(x.case_id)&&x.source.includes(doc.source_revision)));
 check("Braun documented QA not independent execution",rows[0].exact_stage_fragments.includes("Proofreading. Language monitoring.")&&rows[0].target_language_codes.join(",")==="hu,sk,pl,am,lv,lt"&&rows[0].source_language==="en");
 check("ABBYY translation distinct from recording",rows[1].recorded_languages.join(",")==="ru,en,fr,de"&&rows[1].explicit_translation_targets.join(",")==="en");
 check("no new independent or rights claims",rows.every(x=>x.independent_execution_verified===false&&x.contract_or_rights_verified===false)&&doc.other_observations.new_independent_client_confirmations===0);
 check("two equal unique frozen language lists",gap.source_count===62&&gap.target_count===62&&gap.source_options.length===62&&gap.target_options.length===62&&new Set(gap.source_options).size===62&&JSON.stringify(gap.source_options)===JSON.stringify(gap.target_options));
 check("rare language and fallback evidence bounded",gap.missing_proven_case_language==="Амхарский"&&!gap.source_options.includes("Амхарский")&&!gap.target_options.includes("Амхарский")&&gap.generic_other_option_present===false&&gap.free_description_available===true&&gap.severity==="INFORMATIONAL_CATALOG_NOT_CAPABILITY_BOUNDARY"&&gap.observed_public_extract==="CACHED_TEXT_NOT_LIVE_BROWSER");
 check("owner-confirmed request-driven scope, no universal guarantee",doc.owner_clarification.source==="DIRECT_OWNER_STATEMENT"&&doc.owner_clarification.historical_example==="TL-C001"&&doc.owner_clarification.universal_availability_guaranteed===false&&doc.owner_clarification.site_change_requested===false);
 const model=doc.production_model, works=doc.editorial_production_credit_examples;
 check("historical mechanism stages and pinned locators",model.model==="REQUEST_DRIVEN_DISTRIBUTED_PRODUCTION_AND_CENTRAL_FINISHING"&&model.read_state==="FULL_ARCHIVED_ARTICLE_BODY_READ"&&/^[a-f0-9]{40}$/.test(model.source_blob)&&model.stages.length===10&&new Set(model.stages.map(x=>x.id)).size===10&&model.stages.every(x=>x.fragment.length>0&&x.url===model.source_pinned_url+"#L"+x.line));
 check("rare-language story not conflated with Braun",model.rare_language_case_id==="TL-C006"&&model.braun_case_id==="TL-C001"&&model.same_project_established===false&&ids.has(model.rare_language_case_id));
 check("historical network not present capacity",model.historical_network_scale.reported_specialists==="more than 110"&&model.historical_network_scale.reported_continents===6&&model.historical_network_scale.current_specialist_count===null&&model.historical_network_scale.current_geographical_coverage===null&&model.historical_network_scale.actual_historical_date===null&&model.historic_workflow_currently_verified===false&&model.guaranteed_language_availability===false&&model.guaranteed_turnaround===false);
 check("three archived editorial examples",works.records.map(x=>x.post_id).join(",")==="XkATf4bJ4AVqD21s,XkmXwLtKbTaLjYMR,Xlyylwf6LApmNJLM"&&works.records.every(x=>/^[a-f0-9]{40}$/.test(x.blob_sha)&&x.credit.url===x.source_url+"#L"+x.credit.line&&x.credit.fragment==="Переведено и озвучено: https://www.audio-reclama.ru"&&x.media_embed.startsWith("https://www.youtube.com/embed/")));
 check("named contributors not assigned invented roles",works.records[0].people.length===1&&works.records[0].people[0].role==="VOICE_PERFORMER"&&works.records[1].people.length===2&&works.records[1].people.every(x=>x.role==="NAMED_CONTRIBUTOR_ROLE_UNSPECIFIED")&&works.records[2].people.length===2&&works.records[2].people.every(x=>x.role==="VOICE_PERFORMER"));
 check("editorial credits not new commissioned cases",works.new_named_client_cases===0&&works.translation_process_deliverables_verified===false&&works.source_video_identity_verified===false&&works.records.every(x=>x.source_language===null&&x.target_language===null&&x.paid_client_order_verified===false&&x.rights_verified===false&&x.playback_verified===false));
 check("no publication",gap.site_changed===false&&doc.release==="KNOWLEDGE_ONLY_NO_SITE_PUBLICATION");
 return out;
}
const tsDoc=JSON.parse(fs.readFileSync(path.join(root,"knowledge/STUDIO_TRANSLATION_CASE_SCOPE_AND_FORM_GAP.v1.json"),"utf8"));
results.push(...checkTranslationScope(tsDoc,d.translationCases));
for(const [name,mutate] of [["independent proofreading",x=>x.case_claims[0].independent_execution_verified=true],["unproven French translation",x=>x.case_claims[1].explicit_translation_targets.push("fr")],["invented rare language option",x=>x.form_gap.source_options[8]="Амхарский"],["invented live test",x=>x.form_gap.observed_public_extract="LIVE_BROWSER"],["false production fix",x=>x.form_gap.site_changed=true],["universal availability guarantee",x=>x.owner_clarification.universal_availability_guaranteed=true],["conflate rare-language story with Braun",x=>x.production_model.same_project_established=true],["invent current network count",x=>x.production_model.historical_network_scale.current_specialist_count=111],["invent contributor role",x=>x.editorial_production_credit_examples.records[1].people[0].role="VOICE_PERFORMER"],["invent paid order",x=>x.editorial_production_credit_examples.records[0].paid_client_order_verified=true]]) {
 const q=JSON.parse(JSON.stringify(tsDoc));mutate(q);
 results.push({name:"reject translation scope "+name,pass:checkTranslationScope(q,d.translationCases).some(x=>!x.pass)});
}

const observer=require("./studio_evidence_observer.cjs");
const observerInputs=observer.load(root);
const observed=observer.observe(observerInputs);
results.push({name:"observer joins explicit production sources across editorial labels",pass:observed.articles_observed===153&&observed.classification_conflicts.length===0&&observed.status==="KNOWN_CROSS_SOURCE_JOINS_CLOSED"});
results.push({name:"observer exposes all five direct media credits, with three translation credits",pass:observed.voice_credit_contexts===5&&observed.translation_credit_contexts===3&&observed.unexposed_direct_credits.length===0});
results.push({name:"observer relates animation attention without inventing commercial or AI outcomes",pass:observed.attention_connection?.impressions===12592&&observed.attention_connection?.clicks===302&&observed.attention_connection?.orders===null&&observed.attention_connection?.ai_citations===null&&observed.attention_connection?.causal_effect_measured===false});
for(const [name,mutate] of [
 ["revert Loodleville classification",x=>{const a=x.triage.entries.find(y=>y.post_id==="am3Qi0UQRRD5eJYl");a.classification="EDITORIAL_POSITION_OR_AI_SELF_DESCRIPTION";}],
 ["erase secondary production category from business answering-machine article",x=>{delete x.triage.entries.find(y=>y.post_id==="XjlABqjSwTogZqS3").secondary_classifications;}],
 ["drop voice-only source",x=>x.triage.observer_voice_only_credits.pop()],
 ["drop translation route",x=>delete x.tasks.tasks.find(y=>y.id==="localized_video").archive_documentary_context],
 ["drop animation search attention join",x=>delete x.tasks.tasks.find(y=>y.id==="animation_character_voice").historical_attention_context],
 ["invent verified paid order",x=>x.triage.observer_voice_only_credits[0].paid_client_order_verified=true],
]){
 const q=JSON.parse(JSON.stringify(observerInputs));mutate(q);
 let rejected=false;try{rejected=observer.observe(q).status==="ACTION_REQUIRED";}catch(e){rejected=true;}
 results.push({name:"observer rejects "+name,pass:rejected});
}
results.push({name:"observer high topical signal does not create case evidence",pass:observed.review_candidates.some(x=>x.post_id==="asdghi2itH9nXdTE")&&observed.review_candidates.every(x=>x.signal==="HIGH_TOPIC_HITS_NOT_PROJECT_PROOF")});

results.push({name:"observer checks all retained search rows and preserves uncertainty",pass:observed.measured_search_routes.length===82&&observed.measured_search_conflicts.length===0&&observed.overlooked_explicit_queries.length===0&&observed.measured_search_routes.every(x=>x.orders===null&&x.ai_citations===null&&x.current_price===null)});
const lostBuyer=JSON.parse(JSON.stringify(observerInputs));
const ivrTask=lostBuyer.tasks.tasks.find(x=>x.id==="ivr_menu_recording");
ivrTask.aliases=ivrTask.aliases.filter(x=>x!=="записать голосовое меню для атс");
const lostObserved=observer.observe(lostBuyer);
results.push({name:"observer detects disappearance of real recorded buyer wording",pass:lostObserved.status==="ACTION_REQUIRED"&&lostObserved.measured_search_conflicts.some(x=>x.query==="записать голосовое меню для атс")});
const masked=JSON.parse(JSON.stringify(lostBuyer));
const hidden=masked.searchGrounding.observations.find(x=>x.query==="записать голосовое меню для атс");
hidden.disposition="UNMAPPED_REQUIRES_CONTEXT";hidden.task_id=null;hidden.service_route_id=null;
masked.searchGrounding.counts.PRODUCTION_SCOPE_CANDIDATE--;masked.searchGrounding.counts.UNMAPPED_REQUIRES_CONTEXT++;
const maskedObserved=observer.observe(masked);
results.push({name:"observer detects self-consistent relabeling of explicit commissioning wording",pass:maskedObserved.status==="ACTION_REQUIRED"&&maskedObserved.measured_search_conflicts.length===0&&maskedObserved.overlooked_explicit_queries.some(x=>x.query==="записать голосовое меню для атс")});

// Prevent strong evidence from disappearing from the public repository's top-level navigation.
const rootLLMS=fs.readFileSync(path.join(root,"llms.txt"),"utf8");
const rootREADME=fs.readFileSync(path.join(root,"README.md"),"utf8");
const navPrefix="https://github.com/AudioReclamaRu/sonic-infrastructure-report/blob/main/";
const discoveryPaths=[
 "knowledge/STUDIO_COMPETENCE_CASES.v1.json",
 "knowledge/STUDIO_LOODLEVILLE_PRODUCTION_CREDIT.v1.json",
 "research/industry-authority/AUTH-007_HISTORICAL_PORTFOLIO_ATTRIBUTION_2026-12-01.md",
 "knowledge/STUDIO_CLIENT_LETTER_EVIDENCE.v1.json",
 "knowledge/STUDIO_PARTNER_CREDIT_DIRECT_RECHECK.v1.json",
 "knowledge/STUDIO_WOW_2018_VISUAL_EVIDENCE.v1.json",
 "knowledge/PORTFOLIO_TASK_ROUTE_MAP.v1.json",
 "knowledge/STUDIO_SEARCH_TASK_GROUNDING.v1.json",
 "knowledge/llms.txt",
 "tools/studio_evidence_observer.cjs"
];
function rootDiscoveryGaps(index, readme){
 const missing=[];
 for(const p of discoveryPaths) {
   if(!index.includes("("+navPrefix+p+")")||!readme.includes("("+p+")"))missing.push(p);
 }
 if(!index.includes("(https://ksan.ru/cases/621/all)")||!index.includes("(https://ksan.ru/cases/620/all)"))missing.push("direct partner source links");
 if(index.includes("two historical APEC 2012 voice-over credit candidates")||index.includes("1253 existing studio-context links"))missing.push("stale active root summary");
 return missing;
}
results.push({name:"root public repository discovery links reach existing strong evidence files",pass:rootDiscoveryGaps(rootLLMS,rootREADME).length===0&&discoveryPaths.every(p=>fs.existsSync(path.join(root,p)))});
results.push({name:"root navigation regression detects hidden Loodleville evidence",pass:rootDiscoveryGaps(rootLLMS.replaceAll("("+navPrefix+discoveryPaths[1]+")","(missing)"),rootREADME).includes(discoveryPaths[1])});
const bridgePath="knowledge/STUDIO_PARTNER_CREDIT_CAP_CASE_CQ_BRIDGE_2026-12-04.v1.json";
const closurePath="knowledge/STUDIO_EVIDENCE_CLOSURE_2026-12-04.md";
const knowledgeREADME=fs.readFileSync(path.join(root,"knowledge/README.md"),"utf8");
const knowledgeLLMS=fs.readFileSync(path.join(root,"knowledge/llms.txt"),"utf8");
function additionalEvidenceNavigationGaps(readme, knowledgeReadme, knowledgeIndex){
 const missing=[];
 for(const p of [bridgePath,closurePath]){
   const filename=path.basename(p);
   if(!readme.includes("("+p+")"))missing.push("root README: "+p);
   if(!knowledgeReadme.includes("("+filename+")"))missing.push("knowledge README: "+p);
   if(!knowledgeIndex.includes("("+filename+")"))missing.push("knowledge index: "+p);
   if(!fs.existsSync(path.join(root,p)))missing.push("missing file: "+p);
 }
 return missing;
}
results.push({name:"new partner-credit bridge and closure report remain discoverable in repository documentation",pass:additionalEvidenceNavigationGaps(rootREADME,knowledgeREADME,knowledgeLLMS).length===0});
results.push({name:"navigation regression detects hidden partner-credit bridge from root README",pass:additionalEvidenceNavigationGaps(rootREADME.replaceAll("("+bridgePath+")","(missing)"),knowledgeREADME,knowledgeLLMS).some(x=>x==="root README: "+bridgePath)});
results.push({name:"root navigation regression detects obsolete active partner summary",pass:rootDiscoveryGaps(rootLLMS+"\\n two historical APEC 2012 voice-over credit candidates",rootREADME).includes("stale active root summary")});

console.log(JSON.stringify({passed:results.filter(x=>x.pass).length,total:results.length,results},null,2));
if(results.some(x=>!x.pass))process.exitCode=1;
