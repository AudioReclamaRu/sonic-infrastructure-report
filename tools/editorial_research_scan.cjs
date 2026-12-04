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
    if(typeof r.diagnostic==="string"&&/^[A-Z0-9_]{1,80}$/.test(r.diagnostic))a.provider_diagnostic=r.diagnostic;
    if(Number.isInteger(r.http_status)&&r.http_status>=100&&r.http_status<=599)a.http_status=r.http_status;
    if(Number.isInteger(r.curl_exit)&&r.curl_exit>=0&&r.curl_exit<=255)a.curl_exit=r.curl_exit;
    if(r.transport!=="OK"){
      a.status=["FAILED","TIMED_OUT","INVALID_RESPONSE","HTTP_ERROR"].includes(r.transport)?r.transport:"INVALID_TRANSPORT_STATUS";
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

function parseSearchTransport(v,q){
  const reject=(status,diagnostic,http_status=null,curl_exit=null)=>({transport:status,rows:[],diagnostic,http_status,curl_exit});
  if(!v||v.schema!=="kg-search-transport/1"||v.origin!=="NATIVE_TRANSPORT"||v.provider!=="duckduckgo-html"||v.query!==q.query||!Number.isInteger(q.max_results)||q.max_results<1||q.max_results>5)return reject("INVALID_RESPONSE","ENVELOPE_IDENTITY");
  const http=v.http_status===null?null:v.http_status,exit=v.curl_exit===null?null:v.curl_exit;
  if((http!==null&&(!Number.isInteger(http)||http<100||http>599))||(exit!==null&&(!Number.isInteger(exit)||exit<0||exit>255)))return reject("INVALID_RESPONSE","INVALID_STATUS_FIELDS");
  const bad=(s,d)=>reject(s,d,http,exit);
  if(v.status==="TIMED_OUT"&&exit===28&&v.html===null)return bad("TIMED_OUT","CURL_TIMEOUT");
  if(v.status==="HTTP_ERROR"&&exit===0&&http!==null&&http!==200&&v.html===null)return bad("HTTP_ERROR","HTTP_NON_200");
  if(v.status==="FAILED"&&exit!==0&&v.html===null)return bad("FAILED","TRANSPORT_FAILED");
  if(v.status==="INVALID_RESPONSE"&&v.html===null)return bad("INVALID_RESPONSE","TRANSPORT_INVALID_RESPONSE");
  if(v.status!=="HTTP_OK_UNPARSED"||http!==200||exit!==0||typeof v.html!=="string"||!v.html.trim()||v.html.length>524288||v.html.includes("\uFFFD"))return bad("INVALID_RESPONSE","INCONSISTENT_SUCCESS");
  const html=v.html;
  if(/<form\b[^>]*(?:anomaly\.js|captcha)[^>]*>|id\s*=\s*["']anomaly-modal["']/i.test(html))return bad("INVALID_RESPONSE","CHALLENGE_PAGE");
  // A conservative, bounded parser for the provider's expected markup, NOT a
  // general HTML parser. Unsupported/ambiguous layouts fail closed.
  const decode=s=>s.replace(/&(#x[0-9a-f]{1,6}|#\d{1,7}|amp|quot|apos|lt|gt|nbsp);/gi,(m,k)=>{
    const named={amp:"&",quot:'"',apos:"'",lt:"<",gt:">",nbsp:" "};k=k.toLowerCase();
    if(k[0]!=="#")return named[k]??m;
    const n=k[1]==="x"?parseInt(k.slice(2),16):Number(k.slice(1));
    return Number.isInteger(n)&&n>0&&n<=0x10ffff&&(n<0xd800||n>0xdfff)?String.fromCodePoint(n):"\uFFFD";
  });
  const clean=s=>decode(s.replace(/<[^>]*>/g," ")).replace(/\s+/g," ").trim();
  const attr=(s,k)=>{
    const re=new RegExp("(?:^|\\s)"+k+"\\s*=\\s*(?:\"([^\"]*)\"|'([^']*)')","gi"),a=[...s.matchAll(re)];
    return a.length===1?decode(a[0][1]??a[0][2]):null;
  };
  const classes=s=>(attr(s,"class")??"").split(/\s+/);
  const target=s=>{
    if(typeof s!=="string")return null;
    const wrapper=/^(?:https:\/\/|\/\/)duckduckgo\.com\/l\/\?([^#]+)$/i.exec(s);
    if(wrapper){
      const params=wrapper[1].split("&").filter(x=>x.startsWith("uddg="));
      if(params.length!==1)return null;
      try{s=decodeURIComponent(params[0].slice(5).replace(/\+/g," "));}catch{return null;}
    }
    if(!/^https?:\/\/[a-z0-9](?:[a-z0-9.-]*[a-z0-9])?(?::[0-9]{1,5})?(?:[/?#][^\s\\<>]*)?$/i.test(s)||s.length>4096||s.includes("\uFFFD"))return null;
    return s;
  };
  // Match a result to its own closing div. Text in surrounding navigation
  // or in the next result must never become its snippet.
  const markers=[],stack=[];
  const divTags=/<\/div\s*>|<div\b((?:[^>"']|"[^"]*"|'[^']*'){0,4000})>/gi;
  for(const m of html.matchAll(divTags)){
    if(m[1]!==undefined){
      const cls=classes(m[1]),isResult=cls.includes("result");
      if(isResult&&stack.some(x=>x.isResult))return bad("INVALID_RESPONSE","NESTED_RESULT_BLOCK");
      stack.push({start:m.index+m[0].length,isResult,cls});
      if(stack.length>128)return bad("INVALID_RESPONSE","EXCESSIVE_NESTING");
    }else{
      const open=stack.pop();
      if(open?.isResult)markers.push({...open,end:m.index});
    }
  }
  if(stack.some(x=>x.isResult))return bad("INVALID_RESPONSE","UNCLOSED_RESULT_BLOCK");
  const empty=[...html.matchAll(/<(?:div|p)\b([^>]{0,4000})>/gi)].some(m=>classes(m[1]).includes("no-results"));
  if(!markers.length)return empty?{transport:"OK",rows:[],diagnostic:"EXPLICIT_EMPTY_UNVERIFIED",http_status:http,curl_exit:exit}:bad("INVALID_RESPONSE","UNRECOGNIZED_LAYOUT");
  if(empty||markers.length>100)return bad("INVALID_RESPONSE","AMBIGUOUS_LAYOUT");
  const rows=[];
  for(let i=0;i<markers.length;i++){
    const m=markers[i];
    if(m.cls.includes("result--ad"))continue;
    const chunk=html.slice(m.start,m.end);
    const links=[...chunk.matchAll(/<a\b([^>]{0,4000})>([\s\S]*?)<\/a\s*>/gi)];
    const titles=links.filter(a=>classes(a[1]).includes("result__a"));
    const snippets=links.filter(a=>classes(a[1]).includes("result__snippet"));
    if(titles.length!==1||snippets.length>1)return bad("INVALID_RESPONSE","AMBIGUOUS_RESULT_BLOCK");
    const title=clean(titles[0][2]),url=target(attr(titles[0][1],"href")),snippet=snippets.length?clean(snippets[0][2]):"";
    if(!url||!title||title.length>2000||snippet.length>12000||title.includes("\uFFFD")||snippet.includes("\uFFFD"))return bad("INVALID_RESPONSE","INVALID_RESULT_BLOCK");
    rows.push({url,title,snippet});
  }
  if(!rows.length)return bad("INVALID_RESPONSE","NO_ORGANIC_RESULTS");
  return {transport:"OK",rows:rows.slice(0,q.max_results),diagnostic:"RESULT_BLOCKS_PARSED_UNVERIFIED",http_status:http,curl_exit:exit};
}

function transportSelfTest(){
  const tests=[],test=(n,fn)=>{if(!fn())throw Error("FAIL transport "+n);tests.push(n)};
  const q={query:"声 우",max_results:5};
  const item=(u,t,s)=>'<div class="result results_links"><a href="'+u+'" class="result__a">'+t+'</a>'+(s===null?"":'<a class="result__snippet" href="'+u+'">'+s+'</a>')+'</div>';
  const html=item("https://example.org/a","A",null)+item("https://example.org/b","B","Second &amp; text");
  const v={schema:"kg-search-transport/1",origin:"NATIVE_TRANSPORT",provider:"duckduckgo-html",query:q.query,curl_exit:0,http_status:200,status:"HTTP_OK_UNPARSED",html};
  const run=(o={},qq=q)=>parseSearchTransport({...v,...o},qq);
  test("missing snippet does not shift next result",()=>{const r=run();return r.transport==="OK"&&r.rows.length===2&&r.rows[0].snippet===""&&r.rows[1].snippet==="Second & text"});
  test("outside snippet is never attached",()=>run({html:item("https://example.org/a","A",null)+'<a class="result__snippet">Navigation</a>'+item("https://example.org/b","B","Actual")}).rows[0].snippet==="");
  test("nested layout still bound to same result",()=>run({html:'<div class="result"><div><a class="result__a" href="https://example.org/a">A</a></div><div><a class="result__snippet">B</a></div></div>'}).rows[0].snippet==="B");
  test("unclosed result fails closed",()=>run({html:'<div class="result"><a class="result__a" href="https://example.org/a">A</a>'}).diagnostic==="UNCLOSED_RESULT_BLOCK");
  test("nested result blocks fail closed",()=>run({html:'<div class="result">'+item("https://example.org/a","A",null)+'</div>'}).diagnostic==="NESTED_RESULT_BLOCK");
  test("preserve query and bound rows",()=>run({}, {...q,max_results:1}).rows.length===1);
  test("mismatched query rejected",()=>run({query:"other"}).diagnostic==="ENVELOPE_IDENTITY");
  test("legacy payload rejected",()=>parseSearchTransport({provider:"duckduckgo-html",query:q.query,results:[]},q).transport==="INVALID_RESPONSE");
  test("fixture origin not accepted",()=>run({origin:"FIXTURE"}).transport==="INVALID_RESPONSE");
  test("nonzero curl exit not successful",()=>run({curl_exit:7}).transport==="INVALID_RESPONSE");
  test("native timeout explicit",()=>run({curl_exit:28,http_status:null,status:"TIMED_OUT",html:null}).transport==="TIMED_OUT");
  test("native failure explicit",()=>run({curl_exit:7,http_status:null,status:"FAILED",html:null}).transport==="FAILED");
  test("http denial not empty",()=>{const r=run({http_status:403,status:"HTTP_ERROR",html:null});return r.transport==="HTTP_ERROR"&&r.http_status===403});
  test("rate limit distinct http",()=>run({http_status:429,status:"HTTP_ERROR",html:null}).http_status===429);
  test("redirect not followed",()=>run({http_status:302,status:"HTTP_ERROR",html:null}).transport==="HTTP_ERROR");
  test("challenge not empty",()=>run({html:'<form action="/anomaly.js"></form><div class="no-results"></div>'}).diagnostic==="CHALLENGE_PAGE");
  test("arbitrary html not no results",()=>run({html:"<html>OK</html>"}).diagnostic==="UNRECOGNIZED_LAYOUT");
  test("explicit empty remains unverified",()=>run({html:'<div class="no-results">No results</div>'}).diagnostic==="EXPLICIT_EMPTY_UNVERIFIED");
  test("malformed status fields rejected",()=>run({http_status:"200"}).diagnostic==="INVALID_STATUS_FIELDS");
  test("empty plus results is ambiguous",()=>run({html:html+'<div class="no-results"></div>'}).diagnostic==="AMBIGUOUS_LAYOUT");
  test("duplicate title held",()=>run({html:'<div class="result"><a class="result__a" href="https://example.org/a">A</a><a class="result__a" href="https://example.org/b">B</a></div>'}).diagnostic==="AMBIGUOUS_RESULT_BLOCK");
  test("decode provider redirect",()=>run({html:item("//duckduckgo.com/l/?uddg=https%3A%2F%2Fexample.org%2Fa%3Fx%3D1%26y%3D2&amp;rut=z","A","B")}).rows[0].url==="https://example.org/a?x=1&y=2");
  test("reject unsafe schemes",()=>run({html:item("file:///etc/passwd","A",null)}).transport==="INVALID_RESPONSE");
  test("reject URL credentials",()=>run({html:item("https://u@example.org/a","A",null)}).transport==="INVALID_RESPONSE");
  test("no fabricated snippet",()=>run({html:item("https://example.org/a","A",null)}).rows[0].snippet==="");
  test("decode numeric entities",()=>run({html:item("https://example.org/a","&#22768; &#x97f3;","&lt;literal&gt;")}).rows[0].title==="声 音");
  test("ads are not organic hits",()=>run({html:'<div class="result result--ad"><a class="result__a" href="https://example.org/ad">Ad</a></div>'+html}).rows.length===2);
  test("only ads not empty",()=>run({html:'<div class="result result--ad">Ad</div>'}).diagnostic==="NO_ORGANIC_RESULTS");
  test("empty success body rejected",()=>run({html:""}).transport==="INVALID_RESPONSE");
  test("oversized response rejected",()=>run({html:"a".repeat(524289)}).transport==="INVALID_RESPONSE");
  test("invalid UTF8 marker rejected",()=>run({html:"\uFFFD"}).transport==="INVALID_RESPONSE");
  test("invalid bounds rejected",()=>run({}, {...q,max_results:6}).transport==="INVALID_RESPONSE");
  test("duplicate redirect parameters rejected",()=>run({html:item("//duckduckgo.com/l/?uddg=https%3A%2F%2Fexample.org%2Fa&uddg=https%3A%2F%2Fexample.org%2Fb","A",null)}).transport==="INVALID_RESPONSE");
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
      let result={transport:"FAILED",rows:[],diagnostic:"PROCESS_FAILED",http_status:null,curl_exit:null};
      try{
        const p=cp.spawnSync(ps,["-NoProfile","-NonInteractive","-File",provider,"-Query",q.query,"-Out",file,"-Max",String(q.max_results),"-EditorialTransport"],{shell:false,windowsHide:true,encoding:"utf8",timeout:90000,maxBuffer:1048576});
        if(p.error?.code==="ETIMEDOUT")result={transport:"TIMED_OUT",rows:[],diagnostic:"PROCESS_TIMEOUT",http_status:null,curl_exit:null};
        else if(p.error||p.status!==0)result={transport:"FAILED",rows:[],diagnostic:"PROCESS_FAILED",http_status:null,curl_exit:null};
        else{
          result={transport:"INVALID_RESPONSE",rows:[],diagnostic:"ENVELOPE_MISSING",http_status:null,curl_exit:null};
          if(fs.existsSync(file)&&fs.statSync(file).isFile()&&fs.statSync(file).size<=4194304){
            const {TextDecoder}=require("node:util");
            const v=JSON.parse(new TextDecoder("utf-8",{fatal:true}).decode(fs.readFileSync(file)));
            result=parseSearchTransport(v,q);
          }
        }
      }catch{result={transport:"INVALID_RESPONSE",rows:[],diagnostic:"ENVELOPE_READ_FAILED",http_status:null,curl_exit:null};}
      receipts.push({query_id:q.id,observed_at_utc:new Date().toISOString(),...result});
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

function sourceCapturePlan(url,expectedBlob=null){
  // This pilot is intentionally bounded to explicitly approved public source
  // identities; search-result URLs cannot become arbitrary host requests.
  if(typeof url!=="string")throw Error("SOURCE_NOT_APPROVED");
  const m=/^https:\/\/raw\.githubusercontent\.com\/OHF-Voice\/piper1-gpl\/([a-f0-9]{40})\/docs\/VOICES\.md$/.exec(url);
  if(m){
    if(typeof expectedBlob!=="string"||!/^[a-f0-9]{40}$/.test(expectedBlob))throw Error("EXPECTED_GIT_BLOB_REQUIRED");
    return {kind:"GIT_TEXT",url,source_url:"https://github.com/OHF-Voice/piper1-gpl/blob/main/docs/VOICES.md",version:m[1],scope:"docs/VOICES.md",expectedBlob};
  }
  const speech=/^https:\/\/raw\.githubusercontent\.com\/WebAudio\/web-speech-api\/([a-f0-9]{40})\/index\.bs$/.exec(url);
  if(speech){
    if(typeof expectedBlob!=="string"||!/^[a-f0-9]{40}$/.test(expectedBlob))throw Error("EXPECTED_GIT_BLOB_REQUIRED");
    return {kind:"GIT_TEXT",url,source_url:"https://github.com/WebAudio/web-speech-api/blob/main/index.bs",version:speech[1],scope:"index.bs",expectedBlob};
  }
  if((url==="https://www.court.gov.cn/zixun/xiangqing/511101.html"||url==="https://www.court.gov.cn/zixun/xiangqing/514921.html")&&expectedBlob===null)return {kind:"HTML_BODY",url,source_url:url,version:null,scope:"full-http-body",expectedBlob:null};
  throw Error("SOURCE_NOT_APPROVED");
}

function sourceReceipt(plan,receipt,bytes){
  const crypto=require("node:crypto");
  const validPlan=sourceCapturePlan(plan.url,plan.expectedBlob);
  if(JSON.stringify(plan)!==JSON.stringify(validPlan))throw Error("SOURCE_PLAN_CHANGED");
  if(!receipt||!utcStamp(receipt.observed_at_utc))throw Error("INVALID_SOURCE_RECEIPT_TIME");
  const r={schema:plan.kind==="GIT_TEXT"?"kg-editorial-document-observation/1":"kg-editorial-source-http-receipt/1",editorial_research_only:true,publication_authorized:false,commercial_routing_authorized:false,source_url:plan.source_url,resource_url:plan.source_url,capture_url:plan.url,source_version:plan.version,observed_at_utc:receipt.observed_at_utc,capture_method:plan.kind==="GIT_TEXT"?"curl-verified-git-blob-utf8/1":"curl-raw-http-body/1",scope_id:plan.scope,representation:plan.kind==="GIT_TEXT"?"SOURCE_FILE_TEXT_UTF8":"RAW_HTTP_BODY_NOT_DOCUMENT_TEXT",capture_status:"UNVERIFIED",content:null,status:"REVIEW_REQUIRED",http_status:null,curl_exit:null,bytes:null,raw_sha256:null,git_blob_sha1:null,expected_git_blob_sha1:plan.expectedBlob,editorial_significance:"UNASSESSED",source_published_at:null};
  function held(status,capture="UNVERIFIED"){return {...r,status,capture_status:capture};}
  if(receipt.process_timeout===true)return held("PROCESS_TIMEOUT","TIMEOUT");
  if(receipt.process_failed===true)return held("PROCESS_FAILED","ACCESS_FAILED");
  if(!Number.isInteger(receipt.curl_exit)||receipt.curl_exit<0||receipt.curl_exit>255)return held("INVALID_TRANSPORT_RECEIPT");
  r.curl_exit=receipt.curl_exit;
  if(Number.isInteger(receipt.http_status)&&receipt.http_status>=100&&receipt.http_status<=599)r.http_status=receipt.http_status;
  if(r.curl_exit===28)return held("CURL_TIMEOUT","TIMEOUT");
  if(r.curl_exit===63)return held("BODY_LIMIT","PARTIAL");
  if(r.curl_exit!==0)return held("CURL_FAILED","ACCESS_FAILED");
  if(r.http_status===null)return held("INVALID_HTTP_STATUS");
  if(r.http_status===404)return held("HTTP_NOT_FOUND","NOT_FOUND");
  if(r.http_status!==200)return held("HTTP_NON_200","ACCESS_FAILED");
  if(receipt.effective_url!==plan.url)return held("CAPTURE_TARGET_MISMATCH");
  if(!Buffer.isBuffer(bytes)||bytes.length<1||bytes.length>1048576||receipt.download_bytes!==bytes.length)return held("INCOMPLETE_OR_OVERSIZED_BODY","PARTIAL");
  r.bytes=bytes.length;
  r.raw_sha256=crypto.createHash("sha256").update(bytes).digest("hex");
  const mime=typeof receipt.content_type==="string"?receipt.content_type.split(";")[0].trim().toLowerCase():"";
  if(plan.kind==="HTML_BODY"){
    if(mime!=="text/html"&&mime!=="application/xhtml+xml")return held("UNEXPECTED_CONTENT_TYPE");
    // A successful HTTP transfer is not proof of document visibility,
    // completeness, semantics, or a revision. No extracted text is fabricated.
    return held("HTTP_BODY_CAPTURED_REVIEW");
  }
  if(!["text/plain","text/markdown","application/octet-stream"].includes(mime))return held("UNEXPECTED_CONTENT_TYPE");
  r.git_blob_sha1=crypto.createHash("sha1").update("blob "+bytes.length+"\0","ascii").update(bytes).digest("hex");
  if(r.git_blob_sha1!==plan.expectedBlob)return held("GIT_BLOB_MISMATCH");
  let s;
  try{s=new (require("node:util").TextDecoder)("utf-8",{fatal:true,ignoreBOM:true}).decode(bytes);}catch{return held("INVALID_UTF8");}
  if(!s.trim()||s.includes("\u0000")||s.includes("\uFFFD")||!Buffer.from(s,"utf8").equals(bytes))return held("INVALID_SOURCE_TEXT");
  return {...r,status:"GIT_BLOB_TEXT_CAPTURED",capture_status:"CAPTURED",content:s};
}

function runSourceCapture(plan){
  const fs=require("node:fs"),path=require("node:path"),os=require("node:os"),cp=require("node:child_process");
  const curl=process.platform==="win32"?path.join(process.env.SystemRoot||"C:\\Windows","System32","curl.exe"):"curl";
  const temp=fs.mkdtempSync(path.join(os.tmpdir(),"kg-source-capture-"));
  const file=path.join(temp,"body");
  try{
    // Reuse the installed curl transport, no shell, redirect, credential
    // arguments, automatic source traversal, implicit proxy retry or new service.
    const p=cp.spawnSync(curl,["-q","--silent","--show-error","--max-time","20","--connect-timeout","8","--max-filesize","1048576","--proto","=https","--header","Accept-Encoding: identity","--user-agent","KG-Source-Observation/1.0","--output",file,"--write-out","%{http_code}\n%{content_type}\n%{url_effective}\n%{size_download}","--",plan.url],{shell:false,windowsHide:true,encoding:"utf8",timeout:25000,maxBuffer:65536});
    const stamp=new Date().toISOString();
    if(p.error||p.status===null)return sourceReceipt(plan,{observed_at_utc:stamp,process_timeout:p.error?.code==="ETIMEDOUT",process_failed:true},null);
    const lines=(p.stdout||"").split(/\r?\n/);
    const meta={observed_at_utc:stamp,curl_exit:p.status,http_status:/^[1-5][0-9]{2}$/.test(lines[0])?Number(lines[0]):null,content_type:lines[1]??null,effective_url:lines[2]??null,download_bytes:/^\d+$/.test(lines[3])?Number(lines[3]):null};
    let body=null;
    if(p.status===0&&meta.http_status===200&&fs.existsSync(file)){
      const stat=fs.statSync(file);
      if(stat.isFile()&&stat.size<=1048576)body=fs.readFileSync(file);
    }
    return sourceReceipt(plan,meta,body);
  }finally{fs.rmSync(temp,{recursive:true,force:true});}
}

function sourceCaptureSelfTest(){
  const crypto=require("node:crypto"),tests=[];
  const test=(name,fn)=>{if(!fn())throw Error("FAIL source capture "+name);tests.push(name)};
  const throws=fn=>{try{fn();return false}catch{return true}};
  const blob=b=>crypto.createHash("sha1").update("blob "+b.length+"\0","ascii").update(b).digest("hex");
  const bytes=Buffer.from("Arabic العربية\n","utf8");
  const url="https://raw.githubusercontent.com/OHF-Voice/piper1-gpl/"+"a".repeat(40)+"/docs/VOICES.md";
  const plan=sourceCapturePlan(url,blob(bytes));
  const ok={observed_at_utc:"2026-11-30T21:00:00.000Z",curl_exit:0,http_status:200,content_type:"text/plain; charset=utf-8",effective_url:url,download_bytes:bytes.length};
  const get=(patch={},b=bytes,p=plan)=>sourceReceipt(p,{...ok,...patch},b);
  test("approved immutable text and actual blob bytes",()=>{const r=get();return r.capture_status==="CAPTURED"&&r.git_blob_sha1===blob(bytes)&&r.content===bytes.toString("utf8")&&r.raw_sha256===crypto.createHash("sha256").update(bytes).digest("hex")});
  test("search result cannot select arbitrary host",()=>throws(()=>sourceCapturePlan("https://example.org/a",blob(bytes))));
  test("arbitrary GitHub repo rejected",()=>throws(()=>sourceCapturePlan(url.replace("OHF-Voice","other"),blob(bytes))));
  test("credentials rejected",()=>throws(()=>sourceCapturePlan(url.replace("https://","https://u@"),blob(bytes))));
  test("mutable ref rejected",()=>throws(()=>sourceCapturePlan(url.replace("a".repeat(40),"main"),blob(bytes))));
  test("query and fragment rejected",()=>throws(()=>sourceCapturePlan(url+"?a=1",blob(bytes)))&&throws(()=>sourceCapturePlan(url+"#b",blob(bytes))));
  test("expected blob required",()=>throws(()=>sourceCapturePlan(url)));
  test("modified plan rejected",()=>throws(()=>get({},bytes,{...plan,source_url:"https://example.org/a"})));
  test("DNS error is not empty document",()=>get({curl_exit:6,http_status:null},null).status==="CURL_FAILED");
  test("curl timeout",()=>get({curl_exit:28},null).capture_status==="TIMEOUT");
  test("process timeout",()=>get({process_timeout:true,process_failed:true},null).status==="PROCESS_TIMEOUT");
  test("curl size limit",()=>get({curl_exit:63},null).capture_status==="PARTIAL");
  test("404 is not deletion evidence",()=>get({http_status:404},null).capture_status==="NOT_FOUND");
  test("302 held without redirect",()=>get({http_status:302},null).status==="HTTP_NON_200");
  test("206 partial response held",()=>get({http_status:206},null).capture_status!=="CAPTURED");
  test("unexpected effective URL held",()=>get({effective_url:url+"?x"}).status==="CAPTURE_TARGET_MISMATCH");
  test("download byte mismatch held",()=>get({download_bytes:bytes.length+1}).status==="INCOMPLETE_OR_OVERSIZED_BODY");
  test("HTML challenge cannot be Git text",()=>get({content_type:"text/html"}).status==="UNEXPECTED_CONTENT_TYPE");
  test("wrong blob quarantined without content",()=>{const b=Buffer.from("different");const r=get({download_bytes:b.length},b);return r.status==="GIT_BLOB_MISMATCH"&&r.content===null});
  test("strict UTF8 despite matching blob",()=>{const b=Buffer.from([0xff,0xfe]);return get({download_bytes:b.length},b,sourceCapturePlan(url,blob(b))).status==="INVALID_UTF8"});
  test("preserve actual BOM and CRLF bytes",()=>{const b=Buffer.from("\uFEFFx\r\n","utf8");const r=get({download_bytes:b.length},b,sourceCapturePlan(url,blob(b)));return r.capture_status==="CAPTURED"&&Buffer.from(r.content,"utf8").equals(b)});
  test("HTML body stays review-only",()=>{const p=sourceCapturePlan("https://www.court.gov.cn/zixun/xiangqing/511101.html");const r=get({effective_url:p.url,content_type:"text/html"},bytes,p);return r.status==="HTTP_BODY_CAPTURED_REVIEW"&&r.capture_status==="UNVERIFIED"&&r.content===null&&r.raw_sha256!==null&&r.schema!=="kg-editorial-document-observation/1"});
  test("no route or inferred publication",()=>{const r=get();return !r.publication_authorized&&!r.commercial_routing_authorized&&r.source_published_at===null&&r.editorial_significance==="UNASSESSED"});
  test("valid source observations feed existing comparator",()=>{const r=get();return compareDocuments(r,r,s=>crypto.createHash("sha256").update(s,"utf8").digest("hex")).status==="SAME_SOURCE_TEXT_IN_PAIR"});
  return tests;
}

function classifyPiperVoiceList(before,after){
  // Narrow, source-specific evidence triage. Never suppress a change or
  // assert that documented support is implemented. No generic HTML stripping.
  const unmark=s=>s.replace(/^\* <span dir="rtl">العربية<\/span>, Jordan \(Arabic, ar_JO\)(?=\r?$)/gm,"* العربية, Jordan (Arabic, ar_JO)").replace(/^\* <span dir="rtl">فارسی<\/span>, Iran \(Farsi, fa_IR\)(?=\r?$)/gm,"* فارسی, Iran (Farsi, fa_IR)");
  const base={classification:"OTHER_SOURCE_TEXT_CHANGE_REVIEW",priority:"REVIEW",locale_delta:null,scope:"PIPER_DOCUMENTATION_ONLY",capability_verified:false,editorial_significance:"UNASSESSED",automatic_suppression:false};
  if(typeof before!=="string"||typeof after!=="string"||!before.trim()||!after.trim()||before.length>1048576||after.length>1048576)throw Error("Invalid source text");
  if(before===after)return {...base,classification:"EXACT_TEXT_UNCHANGED",priority:"NO_TEXT_DELTA_IN_PAIR"};
  const a=unmark(before),b=unmark(after);
  if(a===b)return {...base,classification:"KNOWN_RTL_MARKUP_ONLY_REVIEW",priority:"LOWER_REVIEW_PRIORITY"};
  function split(s){
    const start="Supported languages:\n\n",end="\n\n## Models\n";
    const i=s.indexOf(start),j=s.indexOf(end);
    if(i<0||j<i+start.length||s.indexOf(start,i+1)>=0||s.indexOf(end,j+1)>=0)return null;
    const rows=s.slice(i+start.length,j).split("\n"),map=new Map();
    if(rows.length>500)return null;
    for(const line of rows){
      const m=/^\* [^<>\r\n]+ \([^<>()\r\n]+, ([a-z]{2,3}_[A-Z]{2})\)$/.exec(line);
      if(!m||map.has(m[1]))return null;
      map.set(m[1],line);
    }
    return {prefix:s.slice(0,i+start.length),suffix:s.slice(j),map};
  }
  const x=split(a),y=split(b);
  if(!x||!y||x.prefix!==y.prefix||x.suffix!==y.suffix)return base;
  const added=[...y.map.keys()].filter(k=>!x.map.has(k)),removed=[...x.map.keys()].filter(k=>!y.map.has(k)),changed=[...x.map.keys()].filter(k=>y.map.has(k)&&x.map.get(k)!==y.map.get(k));
  const commonA=[...x.map.keys()].filter(k=>y.map.has(k)),commonB=[...y.map.keys()].filter(k=>x.map.has(k));
  if(JSON.stringify(commonA)!==JSON.stringify(commonB))return base;
  if(!added.length&&!removed.length&&!changed.length)return base;
  return {...base,classification:"DOCUMENTED_LANGUAGE_LIST_DELTA_REVIEW",priority:"CAPABILITY_FOLLOWUP",locale_delta:{added:added.sort(),removed:removed.sort(),entry_text_changed:changed.sort()}};
}

function bindSourceDiscovery(report,source,beforeTime){
  // Only link exact previously supplied search observations. This does not
  // authenticate the provider, prove worldwide coverage, or authorize a fetch.
  if(report===null)return {status:"NO_SEARCH_REPORT_SUPPLIED",query_ids:[]};
  compareResearch(report,report);
  const hits=report.items.filter(x=>x.url===source);
  if(hits.length!==1)return {status:"NO_EXACT_SOURCE_MATCH",query_ids:[]};
  const plan=makePlan(report.plan_day),ids=new Set();
  for(const o of hits[0].observations){
    const q=plan.queries.find(x=>x.id===o.query_id);
    const attempts=Array.isArray(report.attempts)?report.attempts.filter(x=>x.query_id===o.query_id):[];
    if(!q||attempts.length!==1||!["RETURNED_RESULTS_UNVERIFIED","PARTIAL_ROWS"].includes(attempts[0].status)||attempts[0].observed_at_utc!==o.observed_at_utc||q.planned_zone!==o.planned_zone||q.query_language!==o.query_language||q.theme!==o.theme||o.observed_at_utc>beforeTime||o.observed_at_utc.slice(0,10)<plan.day)continue;
    ids.add(q.id);
  }
  return {status:ids.size?"EXACT_SUPPLIED_SEARCH_REFERENCE_MATCH":"SEARCH_PROVENANCE_UNVERIFIED",query_ids:[...ids].sort()};
}

function reviewSourcePair(before,after,searchReport=null){
  const crypto=require("node:crypto");
  const hash=s=>crypto.createHash("sha256").update(s,"utf8").digest("hex");
  // Existing comparator rejects unsupported schemas, unsafe routing flags,
  // malformed dates and invalid source text. Review can never be a WIN gate.
  const c=compareDocuments(before,after,hash);
  const result={schema:"kg-editorial-source-review/1",editorial_research_only:true,publication_authorized:false,commercial_routing_authorized:false,coverage:"NOT_PROVEN",editorial_verdict:"UNASSESSED",source_publication_date:null,source_change_date:null,source_comparison:c,discovery:bindSourceDiscovery(searchReport,c.before.source_url,c.before.observed_at_utc),triage:{classification:"HOLD_UNVERIFIED_SOURCE_PAIR",priority:"REVIEW",capability_verified:false,automatic_suppression:false},provenance:"SUPPLIED_CAPTURE_NOT_INDEPENDENT_TRANSPORT_AUTHENTICATION"};
  if(!["SAME_SOURCE_TEXT_IN_PAIR","SOURCE_TEXT_DIFFERENT_REVIEW"].includes(c.status))return result;
  function verify(x){
    if(x.status!=="GIT_BLOB_TEXT_CAPTURED"||x.capture_status!=="CAPTURED"||x.http_status!==200||x.curl_exit!==0||typeof x.content!=="string")return false;
    try{
      const p=sourceCapturePlan(x.capture_url,x.expected_git_blob_sha1);
      if(p.kind!=="GIT_TEXT")return false;
      const bytes=Buffer.from(x.content,"utf8");
      const r=sourceReceipt(p,{observed_at_utc:x.observed_at_utc,curl_exit:0,http_status:200,content_type:"text/plain",effective_url:p.url,download_bytes:bytes.length},bytes);
      return r.status==="GIT_BLOB_TEXT_CAPTURED"&&["schema","source_url","resource_url","source_version","capture_method","scope_id","representation","expected_git_blob_sha1","git_blob_sha1","raw_sha256","bytes","content"].every(k=>r[k]===x[k]);
    }catch{return false;}
  }
  if(!verify(before)||!verify(after))return result;
  result.provenance="SUPPLIED_UTF8_BYTES_REVALIDATED_AGAINST_EXPECTED_GIT_BLOBS";
  if(c.before.source_url==="https://github.com/OHF-Voice/piper1-gpl/blob/main/docs/VOICES.md")result.triage=classifyPiperVoiceList(before.content,after.content);
  else if(c.before.source_url==="https://github.com/WebAudio/web-speech-api/blob/main/index.bs")result.triage=classifySpeechApiDraft(before.content,after.content);
  else result.triage={classification:"SOURCE_SCOPE_REVIEW_REQUIRED",priority:"REVIEW",capability_verified:false,automatic_suppression:false};
  return result;
}

function reviewSelfTest(){
  const crypto=require("node:crypto"),tests=[];
  const test=(n,f)=>{if(!f())throw Error("FAIL source review "+n);tests.push(n)};
  const text=(rows,tail="Original note.")=>"Title\n\nSupported languages:\n\n"+rows.join("\n")+"\n\n## Models\n\n"+tail+"\n";
  const ar="* العربية, Jordan (Arabic, ar_JO)",fa="* فارسی, Iran (Farsi, fa_IR)",te="* తెలుగు, India (Telugu, te_IN)",en="* English, Great Britain (English, en_GB)";
  const rtlAr='* <span dir="rtl">العربية</span>, Jordan (Arabic, ar_JO)',rtlFa='* <span dir="rtl">فارسی</span>, Iran (Farsi, fa_IR)';
  const orig=text([ar,en,fa]),rtl=text([rtlAr,en,rtlFa]),newLang=text([ar,en,fa,te]),classify=classifyPiperVoiceList;
  test("known RTL changes only",()=>classify(orig,rtl).classification==="KNOWN_RTL_MARKUP_ONLY_REVIEW");
  test("exact unchanged text",()=>classify(orig,orig).classification==="EXACT_TEXT_UNCHANGED");
  test("language added in documentation",()=>JSON.stringify(classify(orig,newLang).locale_delta.added)==='["te_IN"]');
  test("language removed not proven lost capability",()=>{const r=classify(newLang,orig);return r.locale_delta.removed[0]==="te_IN"&&!r.capability_verified});
  test("license text change not masked by markup",()=>classify(orig,text([rtlAr,en,rtlFa],"New license.")).classification==="OTHER_SOURCE_TEXT_CHANGE_REVIEW");
  test("meaning outside list prevents narrow classification",()=>classify(orig,text([ar,en,fa,te],"New license.")).locale_delta===null);
  test("unknown markup not normalized",()=>classify(orig,text(['* <b>العربية</b>, Jordan (Arabic, ar_JO)',en,fa])).classification==="OTHER_SOURCE_TEXT_CHANGE_REVIEW");
  test("duplicate locale ambiguous",()=>classify(orig,text([ar,en,fa,ar])).classification==="OTHER_SOURCE_TEXT_CHANGE_REVIEW");
  test("reordering held",()=>classify(orig,text([fa,en,ar])).classification==="OTHER_SOURCE_TEXT_CHANGE_REVIEW");
  test("entry text change distinguished from added language",()=>classify(orig,text([ar,en.replace("Great Britain","United Kingdom"),fa])).locale_delta.entry_text_changed[0]==="en_GB");
  test("mixed recognized markup and new entry",()=>classify(orig,text([rtlAr,en,rtlFa,te])).locale_delta.added[0]==="te_IN");
  test("no automatic suppression",()=>!classify(orig,rtl).automatic_suppression);
  function capture(s,ref,t){
    const b=Buffer.from(s),blob=crypto.createHash("sha1").update("blob "+b.length+"\0","ascii").update(b).digest("hex"),url="https://raw.githubusercontent.com/OHF-Voice/piper1-gpl/"+ref.repeat(40)+"/docs/VOICES.md";
    const p=sourceCapturePlan(url,blob);
    return sourceReceipt(p,{observed_at_utc:t,curl_exit:0,http_status:200,content_type:"text/plain",effective_url:url,download_bytes:b.length},b);
  }
  const a=capture(orig,"a","2026-11-30T20:01:00.000Z"),b=capture(rtl,"b","2026-11-30T20:02:00.000Z");
  const plan=makePlan("2026-11-30"),q=plan.queries[0],stamp="2026-11-30T20:00:00.000Z";
  const report=collectResearch(plan,[{query_id:q.id,observed_at_utc:stamp,transport:"OK",rows:[{url:a.source_url,title:"Fixture title",snippet:"Fixture snippet"}]}]);
  const run=(x=a,y=b,r=null)=>reviewSourcePair(x,y,r);
  test("actual hash-bound supplied text eligible for narrow triage",()=>run().triage.classification==="KNOWN_RTL_MARKUP_ONLY_REVIEW");
  test("altered stored hash held",()=>run(a,{...b,raw_sha256:"0".repeat(64)}).triage.classification==="HOLD_UNVERIFIED_SOURCE_PAIR");
  test("altered source content held",()=>run(a,{...b,content:newLang}).triage.classification==="HOLD_UNVERIFIED_SOURCE_PAIR");
  test("false expected blob held",()=>run(a,{...b,expected_git_blob_sha1:"0".repeat(40)}).triage.classification==="HOLD_UNVERIFIED_SOURCE_PAIR");
  test("different capture method held",()=>run(a,{...b,capture_method:"invented"}).triage.classification==="HOLD_UNVERIFIED_SOURCE_PAIR");
  test("missing capture not removal",()=>run(a,{...b,capture_status:"NOT_FOUND",content:null}).triage.classification==="HOLD_UNVERIFIED_SOURCE_PAIR");
  test("no search report not claimed as linked",()=>run().discovery.status==="NO_SEARCH_REPORT_SUPPLIED");
  test("exact search reference linked without authenticating it",()=>run(a,b,report).discovery.status==="EXACT_SUPPLIED_SEARCH_REFERENCE_MATCH");
  test("wrong search source not linked",()=>run(a,b,collectResearch(plan,[])).discovery.status==="NO_EXACT_SOURCE_MATCH");
  test("query attribution mismatch held",()=>{const r=JSON.parse(JSON.stringify(report));r.items[0].observations[0].theme="invented";return run(a,b,r).discovery.status==="SEARCH_PROVENANCE_UNVERIFIED"});
  test("future discovery not treated as original source",()=>{const r=JSON.parse(JSON.stringify(report));r.items[0].observations[0].observed_at_utc="2026-11-30T20:03:00.000Z";r.attempts[0].observed_at_utc=r.items[0].observations[0].observed_at_utc;return run(a,b,r).discovery.status==="SEARCH_PROVENANCE_UNVERIFIED"});
  test("no publication, commercial use, verified capability or editorial verdict",()=>{const r=run();return !r.publication_authorized&&!r.commercial_routing_authorized&&!r.triage.capability_verified&&r.editorial_verdict==="UNASSESSED"&&r.source_change_date===null});
  return tests;
}

function classifySpeechApiDraft(before,after){
  // Scope-specific triage for the Bikeshed Community Group draft. A new
  // anchor proves a change to this source, not a new law or implementation.
  const base={classification:"OTHER_SOURCE_TEXT_CHANGE_REVIEW",priority:"REVIEW",scope:"WEB_SPEECH_API_CG_DRAFT_ONLY",capability_verified:false,editorial_significance:"UNASSESSED",automatic_suppression:false,legal_effect:"NOT_ESTABLISHED",draft_anchors:null};
  if(typeof before!=="string"||typeof after!=="string"||!before.trim()||!after.trim()||before.length>1048576||after.length>1048576)throw Error("Invalid draft source");
  if(before===after)return {...base,classification:"EXACT_TEXT_UNCHANGED",priority:"NO_TEXT_DELTA_IN_PAIR"};
  const stage=s=>{const m=[...s.matchAll(/^Status:\s*([A-Z-]+)\s*$/gm)];return m.length===1?m[0][1]:null;};
  if(stage(before)!=="CG-DRAFT"||stage(after)!=="CG-DRAFT")return {...base,classification:"DRAFT_STATUS_REVIEW_REQUIRED"};
  const ids=["req-user-input-training","req-cloud-transparency","req-download-masking","req-model-version"];
  const extract=(s,id)=>{
    const re=new RegExp("<p\\s+id=[\"']"+id+"[\"']\\s*>([\\s\\S]*?)<\\/p\\s*>","g");
    const hits=[...s.matchAll(re)];
    if(hits.length!==1||hits[0][1].includes("<p ")||hits[0][1].length>12000)return {state:hits.length===0?"ANCHOR_NOT_LOCATED":"ANCHOR_AMBIGUOUS",body:null};
    return {state:"LOCATED",body:hits[0][1]};
  };
  const rows=ids.map(id=>{
    const a=extract(before,id),b=extract(after,id);
    let status="ANCHOR_NOT_LOCATED_IN_PAIR";
    if(a.state==="ANCHOR_AMBIGUOUS"||b.state==="ANCHOR_AMBIGUOUS")status="ANCHOR_IDENTITY_REVIEW";
    else if(a.body===null&&b.body!==null)status="NEW_LOCATED_ANCHOR_REVIEW";
    else if(a.body!==null&&b.body===null)status="ANCHOR_NO_LONGER_LOCATED_REVIEW";
    else if(a.body!==null&&b.body!==null)status=a.body===b.body?"EXACT_ANCHOR_TEXT_UNCHANGED":"ANCHOR_TEXT_CHANGED_REVIEW";
    const terms=s=>s===null?[]:[...new Set([...s.matchAll(/<em class="rfc2119">(MUST NOT|MUST|SHOULD NOT|SHOULD|MAY)<\/em>/g)].map(m=>m[1]))].sort();
    return {anchor:id,before:a.state,after:b.state,status,modal_markers_before:terms(a.body),modal_markers_after:terms(b.body)};
  });
  const changed=rows.some(x=>["NEW_LOCATED_ANCHOR_REVIEW","ANCHOR_NO_LONGER_LOCATED_REVIEW","ANCHOR_TEXT_CHANGED_REVIEW","ANCHOR_IDENTITY_REVIEW"].includes(x.status));
  return {...base,classification:changed?"DRAFT_REQUIREMENT_ANCHOR_REVIEW":"OTHER_SOURCE_TEXT_CHANGE_REVIEW",priority:changed?"REQUIREMENT_SCOPE_FOLLOWUP":"REVIEW",draft_anchors:rows};
}

function correctionDependencyReview(packet){
  // Explicit correction documents can have different URLs from originals.
  // This is a scope router for reviewed supplied references, not a crawler,
  // authentication of the notice, automatic withdrawal, or legal judgment.
  const bounded=s=>typeof s==="string"&&s.trim()===s&&s.length>0&&s.length<=500;
  const url=s=>bounded(s)&&/^https:\/\/[a-z0-9][a-z0-9.-]*(?:\/[^\s\\#]*)?$/i.test(s);
  const day=s=>isoDay(s);
  const fail=()=>{throw Error("Invalid correction review packet")};
  if(!packet||packet.schema!=="kg-editorial-correction-review-input/1"||packet.editorial_research_only!==true||packet.publication_authorized!==false||packet.commercial_routing_authorized!==false||!day(packet.as_of)||!Array.isArray(packet.dependencies)||packet.dependencies.length>200)fail();
  const n=packet.notice;
  if(!n||!bounded(n.original_id)||!bounded(n.original_edition)||!bounded(n.correction_id)||n.original_id===n.correction_id||!url(n.original_url)||!url(n.correction_url)||n.original_url===n.correction_url||!day(n.notice_date)||n.notice_date>packet.as_of||!bounded(n.locator)||!bounded(n.review_reference)||!["METHOD","RESULT","ATTRIBUTION","OTHER"].includes(n.scope)||!["SUPPLIED_SOURCE_REVIEW","UNVERIFIED"].includes(n.relation_status))fail();
  const seen=new Set(),rows=[];
  for(const d of packet.dependencies){
    if(!d||!bounded(d.id)||seen.has(d.id)||!bounded(d.source_id)||!(d.edition===null||bounded(d.edition))||!(d.locator===null||bounded(d.locator))||!["METHOD","RESULT","ATTRIBUTION","OTHER","UNKNOWN"].includes(d.scope))fail();
    seen.add(d.id);
    let status;
    if(d.source_id!==n.original_id)status="NO_EXACT_SOURCE_MATCH";
    else if(n.relation_status!=="SUPPLIED_SOURCE_REVIEW")status="HOLD_RELATION_UNVERIFIED";
    else if(d.edition===null||d.locator===null||d.scope==="UNKNOWN")status="HOLD_DEPENDENCY_SCOPE_UNKNOWN";
    else if(d.edition!==n.original_edition)status="DIFFERENT_EDITION_REVIEW";
    else if(d.locator===n.locator&&d.scope===n.scope)status="MATCHED_CORRECTION_SCOPE_REVIEW";
    else status="OTHER_SCOPE_REVIEW_NOT_PROOF_OF_NO_IMPACT";
    rows.push({id:d.id,status,source_id:d.source_id,edition:d.edition,locator:d.locator,scope:d.scope});
  }
  return {schema:"kg-editorial-correction-dependency-review/1",editorial_research_only:true,publication_authorized:false,commercial_routing_authorized:false,as_of:packet.as_of,notice:{original_id:n.original_id,original_edition:n.original_edition,correction_id:n.correction_id,original_url:n.original_url,correction_url:n.correction_url,notice_date:n.notice_date,locator:n.locator,scope:n.scope,review_reference:n.review_reference,relation_status:n.relation_status},provenance:"SUPPLIED_REVIEW_NOT_SOURCE_AUTHENTICATION",automatic_invalidation:false,automatic_suppression:false,editorial_verdict:"UNASSESSED",dependencies:rows};
}

function requirementSelfTest(){
  const tests=[],test=(n,f)=>{if(!f())throw Error("FAIL requirement review "+n);tests.push(n)};
  const throws=f=>{try{f();return false}catch{return true}};
  const a="Status: CG-DRAFT\nOther text.",p='<p id="req-user-input-training">\nImplementations <em class="rfc2119">MUST NOT</em> train.\n</p>',b=a+"\n"+p;
  const run=(x=a,y=b)=>classifySpeechApiDraft(x,y),anchor=r=>r.draft_anchors?.find(x=>x.anchor==="req-user-input-training");
  test("new scoped draft anchor",()=>anchor(run()).status==="NEW_LOCATED_ANCHOR_REVIEW");
  test("explicit modal marker",()=>anchor(run()).modal_markers_after[0]==="MUST NOT");
  test("not a legal obligation or implementation",()=>run().legal_effect==="NOT_ESTABLISHED"&&!run().capability_verified);
  test("changed anchor modal terms",()=>{const r=anchor(run(b,b.replace("MUST NOT","MAY")));return r.status==="ANCHOR_TEXT_CHANGED_REVIEW"&&r.modal_markers_after[0]==="MAY"});
  test("missing anchor not repeal",()=>anchor(run(b,a)).status==="ANCHOR_NO_LONGER_LOCATED_REVIEW");
  test("duplicate anchors held",()=>anchor(run(a,b+"\n"+p)).status==="ANCHOR_IDENTITY_REVIEW");
  test("status changes review",()=>run(a,b.replace("CG-DRAFT","REC")).classification==="DRAFT_STATUS_REVIEW_REQUIRED");
  test("unrelated change still review",()=>run(a,a+"\nnew note").classification==="OTHER_SOURCE_TEXT_CHANGE_REVIEW");
  test("no automatic suppression",()=>!run().automatic_suppression);
  const notice={original_id:"fixture-standard",original_edition:"2016",correction_id:"fixture-standard-cor1",original_url:"https://example.org/original",correction_url:"https://example.org/correction",notice_date:"2026-07-29",locator:"6.4",scope:"METHOD",review_reference:"fixture-review",relation_status:"SUPPLIED_SOURCE_REVIEW"};
  const dep={id:"claim-1",source_id:"fixture-standard",edition:"2016",locator:"6.4",scope:"METHOD"};
  const packet={schema:"kg-editorial-correction-review-input/1",editorial_research_only:true,publication_authorized:false,commercial_routing_authorized:false,as_of:"2026-11-30",notice,dependencies:[dep]};
  const audit=(deps=[dep],n=notice,patch={})=>correctionDependencyReview({...packet,notice:n,dependencies:deps,...patch});
  const status=(d=dep,n=notice)=>audit([d],n).dependencies[0].status;
  test("separate correction document linked to exact original scope",()=>status()==="MATCHED_CORRECTION_SCOPE_REVIEW");
  test("unrelated source no exact match",()=>status({...dep,source_id:"other"})==="NO_EXACT_SOURCE_MATCH");
  test("edition unknown held",()=>status({...dep,edition:null})==="HOLD_DEPENDENCY_SCOPE_UNKNOWN");
  test("locator unknown held",()=>status({...dep,locator:null})==="HOLD_DEPENDENCY_SCOPE_UNKNOWN");
  test("unknown scope held",()=>status({...dep,scope:"UNKNOWN"})==="HOLD_DEPENDENCY_SCOPE_UNKNOWN");
  test("different edition review",()=>status({...dep,edition:"2026"})==="DIFFERENT_EDITION_REVIEW");
  test("different clause not automatically cleared",()=>status({...dep,locator:"1"})==="OTHER_SCOPE_REVIEW_NOT_PROOF_OF_NO_IMPACT");
  test("authorship correction does not automatically overturn results",()=>status({...dep,scope:"RESULT"},{...notice,scope:"ATTRIBUTION"})==="OTHER_SCOPE_REVIEW_NOT_PROOF_OF_NO_IMPACT");
  test("unverified relationship held",()=>status(dep,{...notice,relation_status:"UNVERIFIED"})==="HOLD_RELATION_UNVERIFIED");
  test("future correction refused",()=>throws(()=>audit([dep],{...notice,notice_date:"2026-12-01"})));
  test("duplicate dependent identities refused",()=>throws(()=>audit([dep,dep])));
  test("same URL not a distinct correction notice",()=>throws(()=>audit([dep],{...notice,correction_url:notice.original_url})));
  test("no invented authority or auto release",()=>{const r=audit();return !r.automatic_invalidation&&!r.automatic_suppression&&!r.publication_authorized&&!r.commercial_routing_authorized&&r.provenance==="SUPPLIED_REVIEW_NOT_SOURCE_AUTHENTICATION"&&r.editorial_verdict==="UNASSESSED"});
  test("publication flag fails closed",()=>throws(()=>audit([dep],notice,{publication_authorized:true})));
  // Real publisher-described corrections with deliberately synthetic
  // downstream dependencies. No claim that these dependencies exist in production.
  const realITU={original_id:"11.1002/1000/12750",original_edition:"2016",correction_id:"11.1002/1000/16868",original_url:"https://www.itu.int/rec/T-REC-P.807-201602-I/_page.print",correction_url:"https://www.itu.int/dms_pubrec/itu-t/rec/p/T-REC-P.807-202607-I%21Cor1%21SUM-HTM-E.htm",notice_date:"2026-07-29",locator:"6.4",scope:"METHOD",review_reference:"ITU AAP 11553: approved 2026-07-29; source summary reviewed",relation_status:"SUPPLIED_SOURCE_REVIEW"};
  const realFrontiers={original_id:"10.3389/fdgth.2024.1440986",original_edition:"2024",correction_id:"10.3389/fdgth.2024.1488178",original_url:"https://doi.org/10.3389/fdgth.2024.1440986",correction_url:"https://www.frontiersin.org/journals/digital-health/articles/10.3389/fdgth.2024.1488178/full",notice_date:"2024-11-13",locator:"author-list",scope:"ATTRIBUTION",review_reference:"Publisher correction: author list and contributions amended; scientific conclusions reported unchanged",relation_status:"SUPPLIED_SOURCE_REVIEW"};
  test("ITU actual correction identity routes clause 6.4 method dependency",()=>{const r=audit([{...dep,source_id:realITU.original_id,edition:"2016",locator:"6.4",scope:"METHOD"}],realITU);return r.dependencies[0].status==="MATCHED_CORRECTION_SCOPE_REVIEW"&&r.notice.correction_id===realITU.correction_id});
  test("ITU original and corrigendum are distinct identifiers",()=>audit([{...dep,source_id:realITU.correction_id}],realITU).dependencies[0].status==="NO_EXACT_SOURCE_MATCH");
  test("Frontiers actual correction routes attribution without withdrawing scientific result",()=>{const r=audit([{...dep,id:"synthetic-attribution",source_id:realFrontiers.original_id,edition:"2024",locator:"author-list",scope:"ATTRIBUTION"},{...dep,id:"synthetic-result",source_id:realFrontiers.original_id,edition:"2024",locator:"results",scope:"RESULT"}],realFrontiers);return r.dependencies[0].status==="MATCHED_CORRECTION_SCOPE_REVIEW"&&r.dependencies[1].status==="OTHER_SCOPE_REVIEW_NOT_PROOF_OF_NO_IMPACT"&&!r.automatic_invalidation});
  return tests;
}

function main(args){
  if(args.length===1&&args[0]==="--self-test"){const t=[...selfTest(),...documentSelfTest(),...transportSelfTest(),...sourceCaptureSelfTest(),...reviewSelfTest(),...requirementSelfTest()];console.log(JSON.stringify({passed:t.length,tests:t},null,2));return 0;}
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
  if((args.length===2||args.length===3)&&args[0]==="--capture-source"){
    const plan=sourceCapturePlan(args[1],args[2]??null),report=runSourceCapture(plan);
    console.log(JSON.stringify(report,null,2));
    return ["GIT_BLOB_TEXT_CAPTURED","HTTP_BODY_CAPTURED_REVIEW"].includes(report.status)?0:1;
  }
  if((args.length===3||args.length===4)&&args[0]==="--review-source"){
    const fs=require("node:fs"),{TextDecoder}=require("node:util");
    const read=p=>{const s=fs.statSync(p);if(!s.isFile()||s.size>8388608)throw Error("Invalid review input");return JSON.parse(new TextDecoder("utf-8",{fatal:true}).decode(fs.readFileSync(p)));};
    console.log(JSON.stringify(reviewSourcePair(read(args[1]),read(args[2]),args.length===4?read(args[3]):null),null,2));return 0;
  }
  if(args.length===2&&args[0]==="--review-correction"){
    const fs=require("node:fs"),{TextDecoder}=require("node:util"),s=fs.statSync(args[1]);
    if(!s.isFile()||s.size>8388608)throw Error("Invalid correction input");
    console.log(JSON.stringify(correctionDependencyReview(JSON.parse(new TextDecoder("utf-8",{fatal:true}).decode(fs.readFileSync(args[1])))),null,2));return 0;
  }
  throw Error("Usage: node tools/editorial_research_scan.cjs --self-test | --plan | --run | --compare before.json after.json | --compare-documents before.json after.json | --capture-source approved-url [expected-git-blob] | --review-source before.json after.json [research.json] | --review-correction reviewed-packet.json");
}
module.exports={makePlan,collectResearch,compareResearch,compareDocuments,parseSearchTransport,selfTest,documentSelfTest,transportSelfTest,sourceCapturePlan,sourceReceipt,runSourceCapture,sourceCaptureSelfTest,classifyPiperVoiceList,bindSourceDiscovery,reviewSourcePair,reviewSelfTest,classifySpeechApiDraft,correctionDependencyReview,requirementSelfTest};
if(require.main===module){
  try{process.exitCode=main(process.argv.slice(2));}
  catch(e){console.error(e.message);process.exitCode=2;}
}
