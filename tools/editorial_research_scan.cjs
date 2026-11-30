#!/usr/bin/env node
"use strict";
// Opt-in KG discovery mode for the existing signal-scan.ps1.
// A planned region or language is NOT verified event geography or source language.
// Search-result observations remain review-only; no publication, outreach,
// queue, database, source-document fetch, or production state writes.
// --plan / --self-test / --compare are offline; only explicit --run uses
// the existing Windows search-web.ps1, with bounded query count and timeout.
const ZONES=[
  [
    "USA",
    [
      [
        "en",
        "voice_physics",
        "site:pubmed.ncbi.nlm.nih.gov voice speech perception vocal acoustics"
      ],
      [
        "en",
        "psychoacoustics",
        "speech intelligibility auditory masking competing talkers research"
      ],
      [
        "en",
        "voice_rights",
        "site:sagaftra.org voice performers dubbing synthetic voice consent"
      ]
    ]
  ],
  [
    "UK",
    [
      [
        "en",
        "public_address",
        "site:gov.uk accessible audio announcements transport speech information"
      ],
      [
        "en",
        "localization",
        "site:bbc.co.uk audio description dubbing accessibility speech"
      ],
      [
        "en",
        "voice_rights",
        "site:equity.org.uk voice performers audio dubbing rights"
      ]
    ]
  ],
  [
    "EU",
    [
      [
        "fr",
        "localization",
        "doublage localisation traduction adaptation voix recherche Europe"
      ],
      [
        "de",
        "public_address",
        "Sprachverständlichkeit Durchsagen Bahnhof Flughafen Akustik Forschung"
      ],
      [
        "en",
        "voice_rights",
        "site:eur-lex.europa.eu synthetic speech performers rights transparency"
      ]
    ]
  ],
  [
    "Japan",
    [
      [
        "ja",
        "public_address",
        "site:jstage.jst.go.jp 多言語 音声案内 明瞭度"
      ],
      [
        "ja",
        "psychoacoustics",
        "site:jstage.jst.go.jp 音声 知覚 聴覚 マスキング"
      ],
      [
        "ja",
        "dubbing",
        "声優 吹き替え 音声 翻訳 研究"
      ]
    ]
  ],
  [
    "Korea",
    [
      [
        "ko",
        "localization",
        "더빙 음성 번역 현지화 연구"
      ],
      [
        "ko",
        "voice_rights",
        "성우 음성 인공지능 저작권 정책"
      ],
      [
        "ko",
        "speech_technology",
        "한국어 음성 합성 발음 평가 연구"
      ]
    ]
  ],
  [
    "China",
    [
      [
        "zh",
        "speech_technology",
        "语音合成 多语种 发音 评测 研究"
      ],
      [
        "zh",
        "public_address",
        "公共广播 多语言 语音 清晰度 研究"
      ],
      [
        "zh",
        "voice_rights",
        "合成声音 配音 演员 权利 规范"
      ]
    ]
  ],
  [
    "India",
    [
      [
        "hi",
        "localization",
        "बहुभाषी डबिंग अनुवाद आवाज़ अनुसंधान"
      ],
      [
        "en",
        "speech_technology",
        "site:bhashini.gov.in multilingual speech translation evaluation"
      ],
      [
        "en",
        "public_address",
        "Indian languages public announcement speech intelligibility research"
      ]
    ]
  ],
  [
    "LatinAmerica",
    [
      [
        "es",
        "localization",
        "doblaje traducción audiovisual adaptación de voz investigación América Latina"
      ],
      [
        "pt",
        "sonic_design",
        "identidade sonora percepção voz pesquisa Brasil"
      ],
      [
        "es",
        "voice_rights",
        "derechos intérpretes de voz doblaje normativa América Latina"
      ]
    ]
  ],
  [
    "MENA",
    [
      [
        "ar",
        "localization",
        "الدبلجة والترجمة الصوتية اللغة العربية أبحاث"
      ],
      [
        "ar",
        "public_address",
        "وضوح الكلام الإعلانات الصوتية متعددة اللغات أبحاث"
      ],
      [
        "en",
        "speech_technology",
        "Arabic dialect speech synthesis evaluation research"
      ]
    ]
  ],
  [
    "Russia",
    [
      [
        "ru",
        "psychoacoustics",
        "психоакустика разборчивость речи маскировка голоса исследование"
      ],
      [
        "ru",
        "localization",
        "перевод адаптация текста дубляж локализация речи исследования"
      ],
      [
        "ru",
        "public_address",
        "речевое информирование многоязычные объявления разборчивость исследование"
      ]
    ]
  ],
  [
    "CrossRegionResearch",
    [
      [
        "en",
        "voice_physics",
        "site:pubmed.ncbi.nlm.nih.gov voice identity language acoustics speaker perception"
      ],
      [
        "en",
        "sonic_design",
        "sound branding auditory attention psychoacoustics experimental research"
      ],
      [
        "en",
        "localization",
        "site:aclanthology.org dubbing speech translation prosody timing evaluation"
      ]
    ]
  ]
];
function isoDay(s){
  if(typeof s!=="string"||!/^\d{4}-\d{2}-\d{2}$/.test(s))return false;
  const t=new Date(s+"T00:00:00.000Z");
  return Number.isFinite(t.getTime())&&t.toISOString().slice(0,10)===s;
}

function utcStamp(s){
  if(typeof s!=="string"||!/^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}\.\d{3}Z$/.test(s))return false;
  const t=new Date(s);return Number.isFinite(t.getTime())&&t.toISOString()===s;
}

function makePlan(day){
  if(!isoDay(day))throw Error("Invalid UTC day");
  const ordinal=Math.floor(Date.parse(day+"T00:00:00Z")/86400000);
  const slot=((ordinal%3)+3)%3;
  return {schema:"kg-editorial-research-plan/1",editorial_research_only:true,day,scope:"PLANNED_SEARCH_NOT_ACTUAL_COVERAGE",publication_authorized:false,commercial_routing_authorized:false,
    queries:ZONES.map(([zone,variants])=>{const [query_language,theme,query]=variants[slot];return {id:zone+"."+slot,planned_zone:zone,query_language,theme,query,max_results:5};})};
}

function sourceHost(u){
  if(typeof u!=="string"||u.length>4096)return null;
  const m=/^https?:\/\/([a-z0-9](?:[a-z0-9.-]*[a-z0-9])?)(?::[0-9]{1,5})?(?:[/?#][^\s\\]*)?$/i.exec(u);
  return m?m[1].toLowerCase():null;
}

function scriptHints(text){
  return [["Latin",/[A-Za-z]/],["Cyrillic",/[\u0400-\u052f]/],["Han",/[\u3400-\u9fff]/],["Kana",/[\u3040-\u30ff]/],["Hangul",/[\uac00-\ud7af]/],["Arabic",/[\u0600-\u06ff]/],["Devanagari",/[\u0900-\u097f]/]].filter(([,p])=>p.test(text)).map(([n])=>n);
}

function collectResearch(plan,receipts){
  if(!plan||!isoDay(plan.day)||JSON.stringify(plan)!==JSON.stringify(makePlan(plan.day))||!Array.isArray(receipts))throw Error("Invalid or modified research plan");
  const byID=new Map(),conflicts=new Set(),unexpected=[];
  const ids=new Set(plan.queries.map(q=>q.id));
  for(const r of receipts){
    if(!r||!ids.has(r.query_id)){unexpected.push("UNEXPECTED_RECEIPT");continue}
    if(byID.has(r.query_id)){conflicts.add(r.query_id);continue}
    byID.set(r.query_id,r);
  }
  const attempts=[],items=new Map();
  for(const q of plan.queries){
    const r=byID.get(q.id);
    const a={query_id:q.id,planned_zone:q.planned_zone,query_language:q.query_language,theme:q.theme,status:"MISSING_RECEIPT",observed_at_utc:null,accepted_rows:0,invalid_rows:0};
    attempts.push(a);
    if(conflicts.has(q.id)){a.status="DUPLICATE_RECEIPT_REVIEW";continue}
    if(!r)continue;
    if(!utcStamp(r.observed_at_utc)||r.observed_at_utc.slice(0,10)<plan.day){a.status="INVALID_RECEIPT_TIME";continue}
    a.observed_at_utc=r.observed_at_utc;
    if(r.transport!=="OK"){
      a.status=["FAILED","TIMED_OUT","INVALID_RESPONSE"].includes(r.transport)?r.transport:"INVALID_TRANSPORT_STATUS";
      continue;
    }
    if(!Array.isArray(r.rows)||r.rows.length>q.max_results){a.status="INVALID_RESULT_COUNT";continue}
    if(r.rows.length===0){a.status="EMPTY_UNVERIFIED";continue}
    for(const row of r.rows){
      const host=sourceHost(row?.url);
      if(!host||typeof row.title!=="string"||!row.title.trim()||row.title.length>2000||typeof row.snippet!=="string"||row.snippet.length>12000){a.invalid_rows++;continue}
      const entry=items.get(row.url)??{url:row.url,source_host:host,event_geo:"UNDETERMINED",source_language:"UNDETERMINED",source_published_at:null,document_revision:"UNKNOWN",status:"REVIEW_PENDING",observations:[]};
      const obs={query_id:q.id,planned_zone:q.planned_zone,query_language:q.query_language,theme:q.theme,observed_at_utc:r.observed_at_utc,title:row.title,snippet:row.snippet,text_script_hints:scriptHints(row.title+" "+row.snippet)};
      if(!entry.observations.some(x=>JSON.stringify(x)===JSON.stringify(obs)))entry.observations.push(obs);
      items.set(row.url,entry);a.accepted_rows++;
    }
    a.status=a.invalid_rows?"PARTIAL_ROWS":"RETURNED_RESULTS_UNVERIFIED";
  }
  return {schema:"kg-editorial-research-report/1",editorial_research_only:true,plan_day:plan.day,status:unexpected.length||attempts.some(a=>a.status!=="RETURNED_RESULTS_UNVERIFIED")?"PARTIAL_OR_UNVERIFIED":"ATTEMPTS_RETURNED_RESULTS_UNVERIFIED",
    coverage:"NOT_PROVEN",publication_authorized:false,commercial_routing_authorized:false,attempts,unexpected,items:[...items.values()].sort((a,b)=>a.url.localeCompare(b.url))};
}

function compareResearch(before,after){
  for(const r of [before,after]){
    if(!r||r.schema!=="kg-editorial-research-report/1"||r.editorial_research_only!==true||r.publication_authorized!==false||r.commercial_routing_authorized!==false||!isoDay(r.plan_day)||!Array.isArray(r.items))throw Error("Expected research-only report");
    const keys=new Set();
    for(const i of r.items){
      if(!sourceHost(i?.url)||keys.has(i.url)||!Array.isArray(i.observations)||!i.observations.length||i.observations.some(x=>typeof x.title!=="string"||typeof x.snippet!=="string"||!utcStamp(x.observed_at_utc)))throw Error("Invalid research observations");
      keys.add(i.url);
    }
  }
  if(before.plan_day>after.plan_day)throw Error("Reversed report days");
  const representation=i=>JSON.stringify([...new Set(i.observations.map(o=>JSON.stringify([o.title,o.snippet])))].sort());
  const a=new Map(before.items.map(i=>[i.url,i])),b=new Map(after.items.map(i=>[i.url,i]));
  return {schema:"kg-editorial-research-comparison/1",editorial_research_only:true,publication_authorized:false,commercial_routing_authorized:false,document_revision:"UNKNOWN",coverage:"NOT_PROVEN",items:[...new Set([...a.keys(),...b.keys()])].sort().map(url=>({url,status:!a.has(url)?"FIRST_IN_SUPPLIED_PAIR":!b.has(url)?"NOT_RETURNED_IN_NEW_REPORT":representation(a.get(url))===representation(b.get(url))?"SAME_SEARCH_REPRESENTATION":"SEARCH_REPRESENTATION_CHANGED_REVIEW"}))};
}

function selfTest(){
 const tests=[],test=(name,fn)=>{if(!fn())throw Error("FAIL "+name);tests.push(name)};
 const day="2026-11-30",plan=makePlan(day),time=day+"T21:00:00.000Z";
 const row={url:"https://example.org/a",title:"English headline",snippet:"Search excerpt"};
 const receipt=(q,rows=[row],extra={})=>({query_id:q.id,observed_at_utc:time,transport:"OK",rows,...extra});
 const all=plan.queries.map(q=>receipt(q));
 const run=(r=all)=>collectResearch(plan,r),base=run(),one=run([all[0]]);
 const status=(r,id=plan.queries[0].id)=>r.attempts.find(a=>a.query_id===id)?.status;
 const throws=f=>{try{f();return false}catch{return true}};
 test("all ten X12 zones plus cross-region research",()=>plan.queries.length===11&&new Set(plan.queries.map(q=>q.planned_zone)).size===11);
 test("rotating three day slots",()=>new Set(["2026-11-29","2026-11-30","2026-12-01"].map(d=>makePlan(d).queries[0].id)).size===3);
 test("multilingual discovery plan not source-language attribution",()=>new Set(plan.queries.map(q=>q.query_language)).size>=7);
 test("three-day thematic breadth",()=>new Set(["2026-11-29","2026-11-30","2026-12-01"].flatMap(d=>makePlan(d).queries.map(q=>q.theme))).size>=8);
 test("bounded provider requests",()=>plan.queries.every(q=>q.max_results===5));
 test("explicit no publication or commercial routing",()=>!plan.publication_authorized&&!plan.commercial_routing_authorized&&!base.publication_authorized&&!base.commercial_routing_authorized);
 test("plan deterministic",()=>JSON.stringify(makePlan(day))===JSON.stringify(plan));
 test("invalid date rejected",()=>throws(()=>makePlan("2026-02-30")));
 test("modified plan rejected",()=>throws(()=>collectResearch({...plan,queries:[]},[])));
 test("exact URL grouped, query provenance retained",()=>base.items.length===1&&base.items[0].observations.length===11);
 test("no source-language or geography inference",()=>base.items[0].event_geo==="UNDETERMINED"&&base.items[0].source_language==="UNDETERMINED"&&base.items[0].source_host==="example.org");
 test("no fabricated date or revision",()=>base.items[0].source_published_at===null&&base.items[0].document_revision==="UNKNOWN");
 test("results are not world coverage",()=>base.coverage==="NOT_PROVEN");
 test("missing receipt explicit",()=>one.status==="PARTIAL_OR_UNVERIFIED"&&status(one,plan.queries[1].id)==="MISSING_RECEIPT");
 test("empty provider response not no events",()=>status(run([receipt(plan.queries[0],[])]))==="EMPTY_UNVERIFIED");
 test("transport failure explicit",()=>status(run([receipt(plan.queries[0],[],{transport:"FAILED"})]))==="FAILED");
 test("timeout explicit",()=>status(run([receipt(plan.queries[0],[],{transport:"TIMED_OUT"})]))==="TIMED_OUT");
 test("invalid response explicit",()=>status(run([receipt(plan.queries[0],[],{transport:"INVALID_RESPONSE"})]))==="INVALID_RESPONSE");
 test("duplicate receipt quarantined",()=>status(run([all[0],all[0]]))==="DUPLICATE_RECEIPT_REVIEW");
 test("unknown query receipt held",()=>run([{...all[0],query_id:"unknown"}]).unexpected.length===1);
 test("invalid timestamp held",()=>status(run([{...all[0],observed_at_utc:"not a time"}]))==="INVALID_RECEIPT_TIME");
 test("prior observation not attributed to this plan",()=>status(run([{...all[0],observed_at_utc:"2026-11-29T21:00:00.000Z"}]))==="INVALID_RECEIPT_TIME");
 test("over-limit result held",()=>status(run([receipt(plan.queries[0],Array(6).fill(row))]))==="INVALID_RESULT_COUNT");
 test("invalid row held with valid observation",()=>status(run([receipt(plan.queries[0],[row,{...row,url:"file:///etc/passwd"}])]))==="PARTIAL_ROWS");
 test("credentials not accepted in URL",()=>sourceHost("https://user@example.org/a")===null);
 test("source host independent of region",()=>run([receipt(plan.queries[0],[{...row,url:"https://www.bbc.co.uk/a",title:"日本の研究"}])]).items[0].event_geo==="UNDETERMINED");
 test("Cyrillic script is not Russian language proof",()=>{const v=run([receipt(plan.queries[0],[{...row,title:"Українська мова"}])]).items[0];return v.source_language==="UNDETERMINED"&&v.observations[0].text_script_hints.includes("Cyrillic")});
 test("Japanese script hint not language proof",()=>{const v=run([receipt(plan.queries[0],[{...row,title:"音声かな"}])]).items[0];return v.source_language==="UNDETERMINED"&&v.observations[0].text_script_hints.includes("Kana")});
 test("URL path case not collapsed",()=>run([receipt(plan.queries[0],[row,{...row,url:"https://example.org/A"}])]).items.length===2);
 test("distinct search observations retained",()=>run([receipt(plan.queries[0],[row,{...row,title:"Different search headline"}])]).items[0].observations.length===2);
 test("exact duplicate observation collapsed",()=>run([receipt(plan.queries[0],[row,row])]).items[0].observations.length===1);
 test("same search representation not unchanged document",()=>compareResearch(one,one).items[0].status==="SAME_SEARCH_REPRESENTATION"&&compareResearch(one,one).document_revision==="UNKNOWN");
 test("snippet change requests review only",()=>compareResearch(one,run([receipt(plan.queries[0],[{...row,snippet:"different"}])])).items[0].status==="SEARCH_REPRESENTATION_CHANGED_REVIEW");
 test("absence not removal",()=>compareResearch(one,run([])).items[0].status==="NOT_RETURNED_IN_NEW_REPORT");
 test("new URL first only within pair",()=>compareResearch(run([]),one).items[0].status==="FIRST_IN_SUPPLIED_PAIR");
 test("comparison rejects legacy commercial payload",()=>throws(()=>compareResearch({items:[]},one)));
 test("no mutation or new queue",()=>JSON.stringify(run())===JSON.stringify(base));
 return tests;
}

function runWindows(plan){
  if(process.platform!=="win32")throw Error("Live research mode requires the existing Windows search-web.ps1 provider; no fallback");
  const fs=require("node:fs"),path=require("node:path"),os=require("node:os"),cp=require("node:child_process");
  const ps=path.join(process.env.SystemRoot||"C:\\Windows","System32","WindowsPowerShell","v1.0","powershell.exe");
  const provider=path.join(__dirname,"search-web.ps1");
  if(!fs.existsSync(ps)||!fs.existsSync(provider))throw Error("Existing PowerShell search provider unavailable");
  const tmp=fs.mkdtempSync(path.join(os.tmpdir(),"kg-editorial-research-"));
  const receipts=[];
  try{
    for(let i=0;i<plan.queries.length;i++){
      const q=plan.queries[i],file=path.join(tmp,"result-"+i+".json");
      let transport="FAILED",rows=[];
      try{
        const p=cp.spawnSync(ps,["-NoProfile","-NonInteractive","-File",provider,"-Query",q.query,"-Out",file,"-Max",String(q.max_results)],{shell:false,windowsHide:true,encoding:"utf8",timeout:90000,maxBuffer:1048576});
        if(p.error?.code==="ETIMEDOUT")transport="TIMED_OUT";
        else if(p.error||p.status!==0)transport="FAILED";
        else{
          transport="INVALID_RESPONSE";
          if(fs.existsSync(file)&&fs.statSync(file).isFile()&&fs.statSync(file).size<=2097152){
            const v=JSON.parse(fs.readFileSync(file,"utf8").replace(/^\uFEFF/,""));
            if(v.provider==="duckduckgo-html"&&v.query===q.query&&Array.isArray(v.results)&&v.count===v.results.length&&v.results.length<=q.max_results){transport="OK";rows=v.results;}
          }
        }
      }catch{if(transport==="OK")transport="INVALID_RESPONSE";}
      receipts.push({query_id:q.id,observed_at_utc:new Date().toISOString(),transport,rows});
    }
  }finally{fs.rmSync(tmp,{recursive:true,force:true});}
  return collectResearch(plan,receipts);
}
// Compare supplied full document text, never search snippets. No network or state writes.
function compareDocuments(before,after,hashText){
  const validTime=s=>typeof s==="string"&&/^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}\.\d{3}Z$/.test(s)&&Number.isFinite(Date.parse(s))&&new Date(s).toISOString()===s;
  const validURL=s=>typeof s==="string"&&s.length<=4096&&/^https?:\/\/[A-Za-z0-9][A-Za-z0-9.-]*(?:\/[^\s\\#]*)?$/.test(s);
  const label=s=>typeof s==="string"&&s.trim()===s&&s.length>0&&s.length<=200;
  const sha=s=>typeof s==="string"&&/^[a-f0-9]{64}$/.test(s);
  const kinds=["SOURCE_FILE_TEXT_UTF8","EXTRACTED_FULL_TEXT"];
  function check(x){
    if(!x||x.schema!=="kg-editorial-document-observation/1"||x.editorial_research_only!==true||x.publication_authorized!==false||x.commercial_routing_authorized!==false)throw Error("Expected research-only document observation");
    if(!validURL(x.source_url)||!validURL(x.resource_url)||!validURL(x.capture_url)||!validTime(x.observed_at_utc)||!label(x.capture_method)||!label(x.scope_id)||!kinds.includes(x.representation))throw Error("Invalid source identity, representation, or observation time");
    if(x.source_version!==null&&!label(x.source_version))throw Error("Invalid source version");
    if(!["CAPTURED","ACCESS_FAILED","TIMEOUT","NOT_FOUND","PARTIAL","UNVERIFIED"].includes(x.capture_status))throw Error("Invalid capture status");
    if(x.capture_status==="CAPTURED"){
      if(typeof x.content!=="string"||!x.content.trim()||x.content.length>2097152||x.content.includes("\uFFFD")||x.content.includes("\u0000"))throw Error("Missing, invalid or oversized document text");
      // An unpaired surrogate would be silently replaced by UTF-8 encoding.
      if(/[\uD800-\uDBFF](?![\uDC00-\uDFFF])|(?<![\uD800-\uDBFF])[\uDC00-\uDFFF]/u.test(x.content))throw Error("Invalid Unicode document text");
    }else if(x.content!==null)throw Error("Unavailable observation must not carry content");
  }
  check(before);check(after);
  function metadata(x){
    const digest=x.capture_status==="CAPTURED"&&typeof hashText==="function"?hashText(x.content):null;
    if(digest!==null&&!sha(digest))throw Error("Invalid computed text digest");
    return {source_url:x.source_url,resource_url:x.resource_url,capture_url:x.capture_url,source_version:x.source_version,observed_at_utc:x.observed_at_utc,representation:x.representation,capture_method:x.capture_method,scope_id:x.scope_id,capture_status:x.capture_status,text_utf8_sha256:digest};
  }
  const out={schema:"kg-editorial-document-comparison/1",editorial_research_only:true,publication_authorized:false,commercial_routing_authorized:false,coverage:"NOT_PROVEN",event_geo:"UNDETERMINED",source_language:"UNDETERMINED",source_published_at:null,source_change_at:null,editorial_significance:"UNASSESSED",document_revision:"UNKNOWN",status:"REVIEW_REQUIRED",before:metadata(before),after:metadata(after)};
  if(before.source_url!==after.source_url){out.status="DIFFERENT_SOURCE_IDENTITIES";return out;}
  if(before.resource_url!==after.resource_url||before.capture_method!==after.capture_method||before.representation!==after.representation||before.scope_id!==after.scope_id){out.status="INCOMPARABLE_REPRESENTATIONS";return out;}
  if(before.observed_at_utc>after.observed_at_utc){out.status="REVERSED_OBSERVATIONS";return out;}
  if(before.capture_status!=="CAPTURED"||after.capture_status!=="CAPTURED"){out.status="CAPTURE_UNAVAILABLE_NOT_REMOVAL";return out;}
  const same=before.content===after.content;
  const bothVersioned=before.source_version!==null&&after.source_version!==null;
  if(before.capture_url!==after.capture_url&&(!bothVersioned||before.source_version===after.source_version)){out.status="CAPTURE_TARGET_CHANGED_REVIEW";return out;}
  if(bothVersioned&&before.source_version===after.source_version&&!same){out.status="SAME_VERSION_DIFFERENT_TEXT_REVIEW";return out;}
  if(before.observed_at_utc===after.observed_at_utc&&!bothVersioned){out.status="OBSERVATION_ORDER_UNVERIFIED";return out;}
  // Exact text comparison, not hash equality alone. A full-source-text claim
  // is still supplied provenance, not proof of authenticity or raw wire bytes.
  // resource_url identifies the stable logical resource; capture_url records the
  // actual retrieved reference (which may be an immutable revision URL).
  out.status=before.representation==="SOURCE_FILE_TEXT_UTF8"?(same?"SAME_SOURCE_TEXT_IN_PAIR":"SOURCE_TEXT_DIFFERENT_REVIEW"):(same?"SAME_EXTRACTED_TEXT_IN_PAIR":"EXTRACTED_TEXT_DIFFERENT_REVIEW");
  out.document_revision=before.representation==="SOURCE_FILE_TEXT_UTF8"&&!same&&bothVersioned&&before.source_version!==after.source_version?"DISTINCT_SUPPLIED_SOURCE_TEXT_VERSIONS":"UNKNOWN";
  return out;
}

function documentSelfTest(){
  const tests=[],test=(name,fn)=>{if(!fn())throw Error("FAIL document "+name);tests.push(name)};
  const x={schema:"kg-editorial-document-observation/1",editorial_research_only:true,publication_authorized:false,commercial_routing_authorized:false,source_url:"https://example.org/voice",resource_url:"https://example.org/voice",capture_url:"https://example.org/voice/revision-a",source_version:"revision-a",observed_at_utc:"2026-11-30T20:00:00.000Z",capture_method:"git-source-text/1",scope_id:"docs/voices.md",representation:"SOURCE_FILE_TEXT_UTF8",capture_status:"CAPTURED",content:"Language list\nArabic"};
  const y={...x,capture_url:"https://example.org/voice/revision-b",source_version:"revision-b",observed_at_utc:"2026-11-30T21:00:00.000Z"};
  const c=(a=x,b=y,h)=>compareDocuments(a,b,h);
  const throws=f=>{try{f();return false}catch{return true}};
  test("same exact source text",()=>c().status==="SAME_SOURCE_TEXT_IN_PAIR");
  test("version labels alone do not prove text change",()=>c().document_revision==="UNKNOWN");
  test("same source changed text",()=>c(x,{...y,content:"Language list\n<span>Arabic</span>"}).status==="SOURCE_TEXT_DIFFERENT_REVIEW");
  test("distinct supplied version pair only",()=>c(x,{...y,content:"Changed"}).document_revision==="DISTINCT_SUPPLIED_SOURCE_TEXT_VERSIONS");
  test("no asserted change date or editorial value",()=>{const r=c(x,{...y,content:"Changed"});return r.source_change_at===null&&r.source_published_at===null&&r.editorial_significance==="UNASSESSED"});
  test("same version conflict",()=>c(x,{...y,source_version:x.source_version,capture_url:x.capture_url,content:"Changed"}).status==="SAME_VERSION_DIFFERENT_TEXT_REVIEW");
  test("no source version not certified revision",()=>{const r=c({...x,source_version:null},{...y,capture_url:x.capture_url,source_version:null,content:"Changed"});return r.status==="SOURCE_TEXT_DIFFERENT_REVIEW"&&r.document_revision==="UNKNOWN"});
  test("unversioned capture redirect is not a revision",()=>c({...x,source_version:null},{...y,source_version:null,content:"Changed"}).status==="CAPTURE_TARGET_CHANGED_REVIEW");
  test("different immutable capture links retained",()=>{const r=c(x,{...y,content:"Changed"});return r.status==="SOURCE_TEXT_DIFFERENT_REVIEW"&&r.before.capture_url!==r.after.capture_url});
  test("exact URL identity",()=>c(x,{...y,source_url:"https://example.org/Voice"}).status==="DIFFERENT_SOURCE_IDENTITIES");
  test("redirect target change not comparable",()=>c(x,{...y,resource_url:"https://example.org/new"}).status==="INCOMPARABLE_REPRESENTATIONS");
  test("extractor version change not comparable",()=>c(x,{...y,capture_method:"git-source-text/2"}).status==="INCOMPARABLE_REPRESENTATIONS");
  test("scope mismatch not comparable",()=>c(x,{...y,scope_id:"summary"}).status==="INCOMPARABLE_REPRESENTATIONS");
  test("full source vs extracted not comparable",()=>c(x,{...y,representation:"EXTRACTED_FULL_TEXT"}).status==="INCOMPARABLE_REPRESENTATIONS");
  test("extraction change not document revision",()=>{const r=c({...x,representation:"EXTRACTED_FULL_TEXT"},{...y,representation:"EXTRACTED_FULL_TEXT",content:"Changed"});return r.status==="EXTRACTED_TEXT_DIFFERENT_REVIEW"&&r.document_revision==="UNKNOWN"});
  test("same extracted text",()=>c({...x,representation:"EXTRACTED_FULL_TEXT"},{...y,representation:"EXTRACTED_FULL_TEXT"}).status==="SAME_EXTRACTED_TEXT_IN_PAIR");
  test("missing source not removed",()=>c(x,{...y,capture_status:"NOT_FOUND",content:null}).status==="CAPTURE_UNAVAILABLE_NOT_REMOVAL");
  test("partial source not compared",()=>c(x,{...y,capture_status:"PARTIAL",content:null}).status==="CAPTURE_UNAVAILABLE_NOT_REMOVAL");
  test("failed fetch not compared",()=>c(x,{...y,capture_status:"ACCESS_FAILED",content:null}).status==="CAPTURE_UNAVAILABLE_NOT_REMOVAL");
  test("reversed timestamps",()=>c(y,x).status==="REVERSED_OBSERVATIONS");
  test("unversioned same-time pair unproven order",()=>c({...x,source_version:null},{...x,source_version:null,content:"Changed"}).status==="OBSERVATION_ORDER_UNVERIFIED");
  test("historical version pair can be read together",()=>c(x,{...y,observed_at_utc:x.observed_at_utc,content:"Changed"}).document_revision==="DISTINCT_SUPPLIED_SOURCE_TEXT_VERSIONS");
  test("malformed calendar rejected",()=>throws(()=>c(x,{...y,observed_at_utc:"2026-02-30T00:00:00.000Z"})));
  test("search snippet refused",()=>throws(()=>c(x,{...y,representation:"SEARCH_SNIPPET"})));
  test("untrusted legacy payload refused",()=>throws(()=>c({items:[]},y)));
  test("publication authorization refused",()=>throws(()=>c(x,{...y,publication_authorized:true})));
  test("commercial authorization refused",()=>throws(()=>c(x,{...y,commercial_routing_authorized:true})));
  test("non-web source rejected",()=>throws(()=>c(x,{...y,source_url:"file:///etc/passwd"})));
  test("credential URL rejected",()=>throws(()=>c(x,{...y,source_url:"https://u@example.org/"})));
  test("empty text rejected",()=>throws(()=>c(x,{...y,content:" "})));
  test("unavailable with content rejected",()=>throws(()=>c(x,{...y,capture_status:"PARTIAL"})));
  test("malformed Unicode rejected",()=>throws(()=>c(x,{...y,content:"abc\uD800"})));
  test("replacement character rejected",()=>throws(()=>c(x,{...y,content:"abc\uFFFD"})));
  test("no silent whitespace normalization",()=>c(x,{...y,content:x.content+"\n"}).status==="SOURCE_TEXT_DIFFERENT_REVIEW");
  test("digest does not substitute for equality",()=>{const r=c(x,{...y,content:"Changed"},()=>"a".repeat(64));return r.status==="SOURCE_TEXT_DIFFERENT_REVIEW"&&r.after.text_utf8_sha256==="a".repeat(64)});
  test("digest format checked",()=>throws(()=>c(x,y,()=>"bad")));
  test("raw content absent from output",()=>!Object.prototype.hasOwnProperty.call(c().before,"content"));
  test("unknown geo, language, coverage, no route",()=>{const r=c();return r.event_geo==="UNDETERMINED"&&r.source_language==="UNDETERMINED"&&r.coverage==="NOT_PROVEN"&&!r.publication_authorized&&!r.commercial_routing_authorized});
  return tests;
}

function main(args){
  if(args.length===1&&args[0]==="--self-test"){const t=[...selfTest(),...documentSelfTest()];console.log(JSON.stringify({passed:t.length,tests:t},null,2));return 0;}
  if(args.length===1&&args[0]==="--plan"){console.log(JSON.stringify(makePlan(new Date().toISOString().slice(0,10)),null,2));return 0;}
  if(args.length===1&&args[0]==="--run"){
    const report=runWindows(makePlan(new Date().toISOString().slice(0,10)));
    console.log(JSON.stringify(report,null,2));
    return report.status==="ATTEMPTS_RETURNED_RESULTS_UNVERIFIED"?0:1;
  }
  if(args.length===3&&args[0]==="--compare"){
    const fs=require("node:fs");
    const read=p=>{const s=fs.statSync(p);if(!s.isFile()||s.size>8388608)throw Error("Invalid report file");return JSON.parse(fs.readFileSync(p,"utf8").replace(/^\uFEFF/,""));};
    console.log(JSON.stringify(compareResearch(read(args[1]),read(args[2])),null,2));return 0;
  }
  if(args.length===3&&args[0]==="--compare-documents"){
    const fs=require("node:fs"),crypto=require("node:crypto");
    const {TextDecoder}=require("node:util");
    const read=p=>{const s=fs.statSync(p);if(!s.isFile()||s.size>8388608)throw Error("Invalid document observation file");return JSON.parse(new TextDecoder("utf-8",{fatal:true}).decode(fs.readFileSync(p)));};
    const hash=s=>crypto.createHash("sha256").update(s,"utf8").digest("hex");
    console.log(JSON.stringify(compareDocuments(read(args[1]),read(args[2]),hash),null,2));return 0;
  }
  throw Error("Usage: node tools/editorial_research_scan.cjs --self-test | --plan | --run | --compare before.json after.json | --compare-documents before.json after.json");
}
module.exports={makePlan,collectResearch,compareResearch,compareDocuments,selfTest,documentSelfTest};
if(require.main===module){
  try{process.exitCode=main(process.argv.slice(2));}
  catch(e){console.error(e.message);process.exitCode=2;}
}
