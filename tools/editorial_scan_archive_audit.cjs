#!/usr/bin/env node
"use strict";
// Read-only archival adapter for the existing tools/signal-scan.ps1 ->
// tools/lead-intent.ps1 -> reports/intel/intel-YYYY-MM-DD.json pipeline.
// No network, publication, mutable state, scheduler or production execution.
// Labels are reported as recorded, not certified. Repeated URLs do not imply
// unchanged content, new events, missed value, or independent sources.
// Usage: node tools/editorial_scan_archive_audit.cjs --self-test
//        node tools/editorial_scan_archive_audit.cjs --from 2026-09-11 --through 2026-09-23
// Default range is the historical, reproducible September 2026 archive.
function isDay(v){
  if(typeof v!=="string"||!/^\d{4}-\d{2}-\d{2}$/.test(v))return false;
  const d=new Date(v+"T00:00:00.000Z");
  return Number.isFinite(d.getTime())&&d.toISOString().slice(0,10)===v;
}

function daysInRange(from,through){
  if(!isDay(from)||!isDay(through)||from>through)throw Error("invalid date range");
  const out=[];let d=new Date(from+"T00:00:00.000Z");
  for(;d.toISOString().slice(0,10)<=through;d.setUTCDate(d.getUTCDate()+1)){
    if(out.length>=366)throw Error("range exceeds 366 days");
    out.push(d.toISOString().slice(0,10));
  }
  return out;
}

function archiveAudit(inputs,from,through){
  const wanted=daysInRange(from,through);
  if(!Array.isArray(inputs))throw Error("inputs must be an array");
  const indexed=new Map(),conflicts=new Set(),issues=[];
  const bump=(map,key)=>map.set(key,(map.get(key)||0)+1);
  const counts=map=>Object.fromEntries([...map].sort((a,b)=>a[0].localeCompare(b[0])));
  const label=v=>typeof v==="string"&&v.trim()&&v.length<=80?v.trim():"MISSING";
  // Exact URL identity only. Do not equate redirects, mirrored URLs, or versions.
  const safeURL=v=>typeof v==="string"&&v.length<=8192&&/^https?:\/\/[^/\s?#@\\]+(?:[/?#][^\s\\]*)?$/i.test(v);
  for(const entry of inputs){
    if(!entry||!wanted.includes(entry.day)){issues.push({day:entry?.day??null,reason:"UNEXPECTED_INPUT"});continue}
    if(indexed.has(entry.day)){conflicts.add(entry.day);continue}
    indexed.set(entry.day,entry);
  }
  let rawRows=0,acceptedRows=0,postRows=0,missingGeo=0,unverifiedCoverage=0,completeDays=0;
  const allURLs=new Map(),postGeo=new Map(),postLanguage=new Map(),postStatus=new Map(),daily=[];
  for(const day of wanted){
    const e=indexed.get(day),record={day,status:"UNKNOWN",rows:null,valid_rows:0,first_seen_exact_urls:0,previously_seen_exact_urls:0,within_day_repeated_rows:0,declared_geo:{},declared_language:{},coverage:"UNKNOWN_NOT_VERIFIED"};
    if(conflicts.has(day)){record.status="DUPLICATE_SNAPSHOT";issues.push({day,reason:record.status});daily.push(record);continue}
    if(!e||!e.data||typeof e.data!=="object"||e.data.date!==day||!Array.isArray(e.data.rows)){
      record.status=e?.error?"UNREADABLE_SNAPSHOT":e?"INVALID_SNAPSHOT":"MISSING_SNAPSHOT";
      issues.push({day,reason:record.status});daily.push(record);continue;
    }
    record.git_blob_sha1=typeof e.sha==="string"&&/^[a-f0-9]{40}$/.test(e.sha)?e.sha:null;
    record.rows=e.data.rows.length;rawRows+=record.rows;
    const dailyURLs=new Set(),g=new Map(),l=new Map();
    for(let i=0;i<e.data.rows.length;i++){
      const row=e.data.rows[i];
      if(!row||!safeURL(row.url)||typeof row.title!=="string"||!row.title.trim()){
        issues.push({day,row:i,reason:"INVALID_ROW"});continue;
      }
      record.valid_rows++;acceptedRows++;
      const geo=label(row.event_geo),lang=label(row.source_language);
      bump(g,geo);bump(l,lang);
      if(day>="2026-09-13"){
        postRows++;bump(postGeo,geo);bump(postLanguage,lang);bump(postStatus,label(row.status));
        if(["MISSING","UNDETERMINED","UNKNOWN"].includes(geo))missingGeo++;
      }
      let hit=allURLs.get(row.url);
      if(dailyURLs.has(row.url))record.within_day_repeated_rows++;
      else if(hit)record.previously_seen_exact_urls++;
      else record.first_seen_exact_urls++;
      if(!hit){hit={first_archive_day:day,last_archive_day:day,appearances:0,days:new Set(),titles:new Set()};allURLs.set(row.url,hit)}
      hit.appearances++;hit.last_archive_day=day;hit.days.add(day);hit.titles.add(row.title);
      dailyURLs.add(row.url);
    }
    record.declared_geo=counts(g);record.declared_language=counts(l);
    record.status=record.valid_rows===record.rows?"ARCHIVE_READ":"PARTIAL_READ";
    if(record.status==="ARCHIVE_READ")completeDays++;
    unverifiedCoverage++;
    daily.push(record);
  }
  const repeated=[...allURLs].filter(([,v])=>v.appearances>1);
  const top=repeated.sort((a,b)=>b[1].appearances-a[1].appearances||a[0].localeCompare(b[0])).slice(0,10).map(([url,v])=>({url,appearances:v.appearances,days:v.days.size,first_archive_day:v.first_archive_day,last_archive_day:v.last_archive_day,distinct_recorded_titles:v.titles.size,document_revision:"UNKNOWN"}));
  return {schema:"editorial-scan-archive-audit/1",scope:"READ_ONLY_ARCHIVED_INTEL_NOT_LIVE",from,through,
    status:issues.length||completeDays!==wanted.length?"PARTIAL_OR_INVALID":"ARCHIVE_READ",
    expected_days:wanted.length,complete_days:completeDays,raw_rows:rawRows,valid_rows:acceptedRows,
    unique_exact_urls:allURLs.size,repeated_exact_urls:repeated.length,excess_url_appearances:acceptedRows-allURLs.size,
    post_x12:{from:"2026-09-13",valid_rows:postRows,declared_geo:counts(postGeo),declared_source_language:counts(postLanguage),declared_status:counts(postStatus),unknown_geo_rows:missingGeo,semantic_geo_verified:false,language_verified:false},
    coverage:{days_with_archive_no_independent_coverage_verification:unverifiedCoverage,actual_coverage:"UNKNOWN",document_revision_identity:"UNKNOWN",editorial_recall:"NOT_ESTIMATED",publication_delivery:"NOT_ESTIMATED"},
    daily,top_repeated_urls:top,issues,publication_authorized:false};
}

function selfTest(){
 const d1="2026-09-13",d2="2026-09-14";
 const row={title:"Example",url:"https://example.org/a",event_geo:"USA",source_language:"EN",status:"MONITOR_ONLY"};
 const doc=(day,rows)=>({day,data:{date:day,rows}});
 const input=[doc(d1,[row,{...row}]),doc(d2,[{...row,title:"Changed headline"},{...row,url:"https://example.org/b",event_geo:"UNDETERMINED"}])];
 const t=[];const check=(name,f)=>{if(!f())throw Error("FAIL "+name);t.push(name)};
 const a=archiveAudit(input,d1,d2);
 check("valid archive",()=>a.status==="ARCHIVE_READ"&&a.complete_days===2);
 check("exact URL counts",()=>a.raw_rows===4&&a.valid_rows===4&&a.unique_exact_urls===2&&a.repeated_exact_urls===1&&a.excess_url_appearances===2);
 check("within-day repeat",()=>a.daily[0].within_day_repeated_rows===1);
 check("previously seen across days",()=>a.daily[1].previously_seen_exact_urls===1);
 check("first archive appearance not source publication",()=>a.daily[0].first_seen_exact_urls===1&&a.top_repeated_urls[0].first_archive_day===d1);
 check("changed title does not prove document revision",()=>a.top_repeated_urls[0].distinct_recorded_titles===2&&a.top_repeated_urls[0].document_revision==="UNKNOWN");
 check("declared tags separated from semantic proof",()=>a.post_x12.declared_geo.USA===3&&a.post_x12.unknown_geo_rows===1&&!a.post_x12.semantic_geo_verified&&!a.post_x12.language_verified);
 check("no coverage claim",()=>a.coverage.actual_coverage==="UNKNOWN"&&a.coverage.editorial_recall==="NOT_ESTIMATED");
 check("no publication authorization",()=>a.publication_authorized===false);
 check("missing day visible",()=>archiveAudit(input.slice(0,1),d1,d2).status==="PARTIAL_OR_INVALID");
 check("duplicate snapshot not counted",()=>archiveAudit([...input,input[0]],d1,d2).daily[0].status==="DUPLICATE_SNAPSHOT");
 check("wrong internal day",()=>archiveAudit([{day:d1,data:{date:d2,rows:[row]}}],d1,d1).daily[0].status==="INVALID_SNAPSHOT");
 check("invalid row held",()=>archiveAudit([doc(d1,[row,{...row,url:"file:///etc/passwd"}])],d1,d1).daily[0].status==="PARTIAL_READ");
 check("unknown tags",()=>archiveAudit([doc(d1,[{title:"Example",url:row.url}])],d1,d1).post_x12.declared_geo.MISSING===1);
 check("empty file is not global silence",()=>archiveAudit([doc(d1,[])],d1,d1).coverage.actual_coverage==="UNKNOWN");
 check("invalid date",()=>{try{daysInRange("2026-02-30",d2);return false}catch{return true}});
 check("bounded period",()=>{try{daysInRange("2020-01-01",d2);return false}catch{return true}});
 check("unreadable file",()=>archiveAudit([{day:d1,error:"UNREADABLE"}],d1,d1).daily[0].status==="UNREADABLE_SNAPSHOT");
 check("source labels pre-X12 excluded from post-X12",()=>archiveAudit([doc("2026-09-12",[row])],"2026-09-12","2026-09-12").post_x12.valid_rows===0);
 check("exact URLs not lowercased",()=>archiveAudit([doc(d1,[row,{...row,url:"https://example.org/A"}])],d1,d1).unique_exact_urls===2);
 check("repeat deterministic",()=>JSON.stringify(a)===JSON.stringify(archiveAudit(input,d1,d2)));
 return t;
}

function main(argv){
 const fs=require("node:fs"),path=require("node:path"),crypto=require("node:crypto");
 if(argv.length===1&&argv[0]==="--self-test"){
   const passed=selfTest();console.log(JSON.stringify({passed:passed.length,tests:passed},null,2));return 0;
 }
 let from="2026-09-11",through="2026-09-23";
 if(argv.length){
   if(argv.length!==4||argv[0]!=="--from"||argv[2]!=="--through")throw Error("Usage: node tools/editorial_scan_archive_audit.cjs [--self-test | --from YYYY-MM-DD --through YYYY-MM-DD]");
   from=argv[1];through=argv[3];
 }
 const root=fs.realpathSync(path.resolve(__dirname,"..")),dir=path.join(root,"reports","intel");
 if(fs.realpathSync(dir)!==dir)throw Error("noncanonical archive directory");
 const inputs=daysInRange(from,through).map(day=>{
   const file=path.join(dir,"intel-"+day+".json");
   if(!fs.existsSync(file))return {day,error:"MISSING"};
   try{
     if(fs.realpathSync(file)!==file)throw Error("noncanonical snapshot");
     const s=fs.statSync(file);if(!s.isFile()||s.size>16*1024*1024)throw Error("invalid snapshot size/type");
     const bytes=fs.readFileSync(file);
     const sha=crypto.createHash("sha1").update("blob "+bytes.length+"\0").update(bytes).digest("hex");
     return {day,sha,data:JSON.parse(bytes.toString("utf8").replace(/^\uFEFF/,""))};
   }catch{return {day,error:"UNREADABLE"}}
 });
 const report=archiveAudit(inputs,from,through);
 console.log(JSON.stringify(report,null,2));
 return report.status==="ARCHIVE_READ"?0:1;
}
module.exports={archiveAudit,daysInRange,selfTest};
if(require.main===module){
 try{process.exitCode=main(process.argv.slice(2));}
 catch(e){console.error(e.message);process.exitCode=2;}
}
