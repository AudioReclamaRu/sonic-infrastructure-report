#!/usr/bin/env node
// Local-only byte and dependency checks. No uploading, decoding, linguistic assessment or rights approval.
import {constants, lstatSync, realpathSync, openSync, fstatSync, readSync, closeSync, readFileSync} from "node:fs";
import {resolve, join, dirname} from "node:path";
import {fileURLToPath,pathToFileURL} from "node:url";
import {createHash} from "node:crypto";
export const ROOT=resolve(dirname(fileURLToPath(import.meta.url)),"..");
function requireThat(ok, code){if(!ok)throw new Error(code);}
function exactObject(x,fields,code){requireThat(x!==null&&typeof x==="object"&&!Array.isArray(x)&&Object.keys(x).length===fields.length&&fields.every(k=>Object.hasOwn(x,k)),code);}
export function validateManifest(m, allowPrivate=false){
  const validId=x=>typeof x==="string"&&/^[A-Za-z][A-Za-z0-9_-]{0,63}$/.test(x);
  const locale=x=>typeof x==="string"&&/^[a-z]{2,3}(?:-[A-Z][a-z]{3})?(?:-(?:[A-Z]{2}|[0-9]{3}))?$/.test(x);
  const sha=x=>typeof x==="string"&&/^[a-f0-9]{64}$/.test(x);
  const maxFile=16*1024*1024,maxTotal=128*1024*1024;
  const list=(a,pred,min,max)=>Array.isArray(a)&&a.length>=min&&a.length<=max&&a.every(pred)&&new Set(a).size===a.length;
  const fields=["schema","classification","project_id","mode","source_locale","target_locales","source_revision","line_ids","operator_declared_local_access","rights_status","publication","reviewer_signoff","artifacts"];
  exactObject(m,fields,"MANIFEST_FIELDS");
  requireThat(m.schema==="studio-kb/translation-artifact-manifest/1","SCHEMA");
  requireThat(["SYNTHETIC","PRIVATE_LOCAL"].includes(m.classification),"CLASSIFICATION");
  requireThat(m.classification!=="PRIVATE_LOCAL"||allowPrivate===true,"PRIVATE_LOCAL_REQUIRES_EXPLICIT_FLAG");
  requireThat(validId(m.project_id)&&m.project_id.startsWith(m.classification==="SYNTHETIC"?"SYN-":"LOC-"),"OPAQUE_PROJECT_ID");
  requireThat(m.mode==="TEXT_ONLY"||m.mode==="VOICE","MODE");
  requireThat(locale(m.source_locale)&&list(m.target_locales,locale,1,16)&&!m.target_locales.includes(m.source_locale),"LOCALE_SCOPE");
  requireThat(validId(m.source_revision)&&list(m.line_ids,validId,1,128),"SOURCE_SCOPE");
  requireThat(m.operator_declared_local_access===true&&m.rights_status==="NOT_ASSESSED_BY_TOOL"&&m.publication==="NOT_AUTHORIZED"&&m.reviewer_signoff==="NOT_VERIFIED_BY_TOOL","NO_APPROVAL_OR_PUBLICATION");
  const voice=m.mode==="VOICE";
  const key=(kind,line,loc)=>JSON.stringify([kind,line,loc]);
  const expected=new Map();
  function add(kind,line,loc,parents){
    const k=key(kind,line,loc);
    requireThat(!expected.has(k),"INTERNAL_DUPLICATE_SCOPE");
    expected.set(k,{parents,kind,line,loc});
  }
  for(const l of m.line_ids)add("SOURCE",l,m.source_locale,[]);
  for(const loc of m.target_locales){
    const g=key("GLOSSARY",null,loc), p=key("PRONUNCIATION",null,loc);
    add("GLOSSARY",null,loc,[]);
    if(voice)add("PRONUNCIATION",null,loc,[g]);
    for(const l of m.line_ids){
      const k=kind=>key(kind,l,loc);
      add("TARGET",l,loc,[key("SOURCE",l,m.source_locale),g]);
      add("TEXT_REVIEW",l,loc,[k("TARGET"),g]);
      if(voice){
        add("SPOKEN",l,loc,[k("TARGET"),k("TEXT_REVIEW"),p]);
        add("TAKE",l,loc,[k("SPOKEN")]);
        add("MASTER",l,loc,[k("TAKE")]);
        add("VOICE_REVIEW",l,loc,[k("MASTER"),k("SPOKEN"),p]);
        add("TECH_REVIEW",l,loc,[k("MASTER")]);
      }
    }
  }
  requireThat(expected.size<=256&&Array.isArray(m.artifacts)&&m.artifacts.length===expected.size,"ARTIFACT_COVERAGE");
  const byKey=new Map(), byId=new Map(), usedPaths=new Set();
  let total=0;
  for(const a of m.artifacts){
    exactObject(a,["id","kind","line_id","locale","revision","file","size_bytes","sha256","parents"],"ARTIFACT_FIELDS");
    requireThat(validId(a.id)&&!byId.has(a.id)&&validId(a.revision)&&sha(a.sha256),"ARTIFACT_ID_REVISION_HASH");
    const k=key(a.kind,a.line_id,a.locale);
    requireThat(expected.has(k)&&!byKey.has(k),"ARTIFACT_KIND_LINE_LOCALE");
    requireThat(a.kind!=="SOURCE"||a.revision===m.source_revision,"SOURCE_REVISION_MISMATCH");
    requireThat(typeof a.file==="string"&&a.file.length<=240&&a.file.startsWith("assets/")&&a.file.split("/").length<=8&&a.file.split("/").every(p=>/^[a-z0-9][a-z0-9._-]{0,79}$/.test(p)&&!p.endsWith(".")&&!/^(con|prn|aux|nul|com[1-9]|lpt[1-9])(?:\.|$)/.test(p))&&!usedPaths.has(a.file),"UNSAFE_OR_DUPLICATE_PATH");
    requireThat(Number.isSafeInteger(a.size_bytes)&&a.size_bytes>=1&&a.size_bytes<=maxFile,"FILE_SIZE_LIMIT");
    total+=a.size_bytes;
    requireThat(total<=maxTotal,"TOTAL_SIZE_LIMIT");
    requireThat(Array.isArray(a.parents)&&a.parents.length===expected.get(k).parents.length,"PARENT_COUNT");
    byKey.set(k,a);byId.set(a.id,a);usedPaths.add(a.file);
  }
  for(const [k,e] of expected){
    const a=byKey.get(k);
    requireThat(Boolean(a),"MISSING_ARTIFACT");
    const parents=new Map();
    for(const p of a.parents){
      exactObject(p,["id","revision","sha256"],"PARENT_FIELDS");
      const b=byId.get(p.id);
      requireThat(b&&!parents.has(p.id)&&p.revision===b.revision&&p.sha256===b.sha256,"STALE_OR_UNKNOWN_PARENT");
      parents.set(p.id,p);
    }
    requireThat(e.parents.every(pk=>parents.has(byKey.get(pk)?.id)),"WRONG_PARENT_ROLE_LINE_OR_LOCALE");
  }
  return {classification:m.classification,mode:m.mode,lines:m.line_ids.length,locales:m.target_locales.length,artifacts:m.artifacts.length,total_bytes:total,declared_pair_count:m.line_ids.length*m.target_locales.length,manifest_structure:"VALID",byte_integrity:"NOT_EXECUTED",actual_source_completeness:"NOT_VERIFIED_BY_TOOL",linguistic_quality:"NOT_VERIFIED_BY_TOOL",recording_and_master_quality:"NOT_VERIFIED_BY_TOOL",reviewer_signoff:"NOT_VERIFIED_BY_TOOL",rights:"NOT_ASSESSED_BY_TOOL",customer_acceptance:"NOT_VERIFIED_BY_TOOL",site_publication:"NOT_AUTHORIZED",ready_to_publish:false,proof_of_completed_client_work:false};
}
export function caseGapAudit(atlas){
  requireThat(atlas?.schema==="studio/translation-localization-case-atlas/2"&&Array.isArray(atlas.entries)&&atlas.entries.length===18,"CASE_ATLAS_BASELINE");
  const ids=new Set(), leads=new Set(["TL-C001","TL-C002","TL-C005","TL-C006"]);
  const leadEvidence={
  "TL-C001": [
    "CLIENT_CASE_FIRST_PARTY",
    "STUDIO_SITE_DOCUMENTS_TRANSLATION_AND_ADAPTATION"
  ],
  "TL-C002": [
    "CLIENT_CASE_FIRST_PARTY",
    "STUDIO_EXPLICITLY_DESCRIBES_EN_TRANSLATION_OTHER_TARGET_TEXT_ORIGIN_UNKNOWN"
  ],
  "TL-C003": [
    "CLIENT_CASE_FIRST_PARTY",
    "FIRST_PARTY_HOME_LABEL_TRANSLATION_CASE_DETAILS_RECORDING_AND_DELIVERY"
  ],
  "TL-C005": [
    "CLIENT_CASE_FIRST_PARTY_EDITORIAL",
    "STUDIO_EDITORIAL_DOCUMENTS_RU_TO_EN_TRANSLATION"
  ],
  "TL-C006": [
    "HISTORICAL_STUDIO_TESTIMONY_ANONYMOUS_CLIENT",
    "STUDIO_EDITORIAL_DESCRIBES_TRANSLATION_ADAPTATION_AND_RECORDING"
  ]
};
  const rows=atlas.entries.map(c=>{
    requireThat(typeof c.id==="string"&&/^TL-C(?:00[1-9]|01[0-8])$/.test(c.id)&&!ids.has(c.id),"CASE_ID");
    ids.add(c.id);
    requireThat(typeof c.classification==="string"&&typeof c.translation_proof==="string"&&typeof c.limits==="string"&&Array.isArray(c.source_ids)&&c.source_ids.length>0&&c.source_ids.every(s=>/^TL-S\d{3}$/.test(s)),"CASE_PROVENANCE");
    if(Object.hasOwn(leadEvidence,c.id))requireThat(c.classification===leadEvidence[c.id][0]&&c.translation_proof===leadEvidence[c.id][1],"CASE_TRANSLATION_ROLE_CHANGED_REVIEW_REQUIRED");
    requireThat(c.project_body_or_audio_assets_verified==="NOT_EXECUTED"&&c.contract_or_client_corrob==="NOT_EXECUTED"&&c.rights_for_republication==="NOT_CHECKED"&&c.actual_stages_independently_verified==="NOT_EXECUTED"&&c.site_release==="NOT_AUTHORIZED","CASE_STATUS_CHANGED_REVIEW_REQUIRED");
    return {case_id:c.id,classification:c.classification,translation_proof:c.translation_proof,source_ids:c.source_ids,limits:c.limits,priority:leads.has(c.id)?"FIRST_PARTY_TRANSLATION_ROLE_LEAD":c.id==="TL-C003"?"PARTIAL_SCOPE_LEAD":"CONTEXT_OR_UNESTABLISHED_TRANSLATION_ROLE",actual_artifact_chain:"NOT_VERIFIED_IN_SOURCE_ATLAS",client_corroboration:"NOT_EXECUTED",rights:"NOT_CHECKED",publication:"NOT_AUTHORIZED"};
  });
  return {scope:"PINNED_ATLAS_METADATA_NOT_A_SEARCH_OF_PRIVATE_ARTIFACTS",case_records:rows.length,first_party_translation_role_leads:rows.filter(r=>r.priority==="FIRST_PARTY_TRANSLATION_ROLE_LEAD").length,partial_scope_leads:rows.filter(r=>r.priority==="PARTIAL_SCOPE_LEAD").length,other_context_records:rows.filter(r=>r.priority==="CONTEXT_OR_UNESTABLISHED_TRANSLATION_ROLE").length,verified_client_chains:0,gap_005:"OPEN",records:rows};
}

export const sha256=bytes=>createHash("sha256").update(bytes).digest("hex");
// Trusted, quiescent workspace only. Refuses symbolic links and multi-link files.
// No network or writes; never echoes private bytes, paths, IDs or digests.
function rootDir(root){
  const absolute=resolve(root);
  requireThat(lstatSync(absolute).isDirectory()&&!lstatSync(absolute).isSymbolicLink(),"INVALID_ROOT");
  return realpathSync(absolute);
}
function readRegular(root,relative,max,expected=null){
  let current=root;
  const parts=relative.split("/");
  for(let i=0;i<parts.length;i++){
    current=join(current,parts[i]);
    const info=lstatSync(current);
    requireThat(!info.isSymbolicLink(),"SYMLINK_REJECTED");
    if(i<parts.length-1)requireThat(info.isDirectory(),"NON_DIRECTORY_COMPONENT");
  }
  const before=lstatSync(current);
  requireThat(before.isFile()&&before.nlink===1,"NOT_SINGLE_LINK_REGULAR_FILE");
  requireThat(before.size>0&&before.size<=max&&(expected===null||before.size===expected),"BYTE_SIZE_MISMATCH");
  const fd=openSync(current,constants.O_RDONLY|(constants.O_NOFOLLOW??0));
  try{
    const st=fstatSync(fd);
    requireThat(st.isFile()&&st.nlink===1&&st.dev===before.dev&&st.ino===before.ino&&st.size===before.size,"FILE_CHANGED");
    const bytes=Buffer.alloc(st.size);
    let offset=0;
    while(offset<bytes.length){
      const n=readSync(fd,bytes,offset,bytes.length-offset,null);
      requireThat(n>0,"FILE_CHANGED");
      offset+=n;
    }
    requireThat(readSync(fd,Buffer.alloc(1),0,1,null)===0,"FILE_CHANGED");
    const after=fstatSync(fd);
    requireThat(after.size===st.size&&after.mtimeMs===st.mtimeMs&&after.ctimeMs===st.ctimeMs,"FILE_CHANGED");
    return bytes;
  }finally{closeSync(fd);}
}
export function verifyBundle(root,allowPrivate=false){
  let dir, m;
  try{dir=rootDir(root);m=JSON.parse(new TextDecoder("utf-8",{fatal:true}).decode(readRegular(dir,"manifest.json",1024*1024)));}catch{throw new Error("MANIFEST_UNREADABLE_OR_INVALID");}
  const summary=validateManifest(m,allowPrivate);
  for(const a of m.artifacts){
    let bytes;
    try{bytes=readRegular(dir,a.file,16*1024*1024,a.size_bytes);}catch{throw new Error("ARTIFACT_MISSING_UNSAFE_OR_SIZE_MISMATCH");}
    requireThat(sha256(bytes)===a.sha256,"BYTE_HASH_MISMATCH");
  }
  return {...summary,byte_integrity:"ALL_DECLARED_ARTIFACT_BYTES_MATCH_SHA256_AND_SIZE",verified_artifact_count:m.artifacts.length};
}
export function main(args=process.argv.slice(2)){
  try{
    let result;
    if(args.length===1&&args[0]==="--case-gaps")result=caseGapAudit(JSON.parse(readFileSync(join(ROOT,"knowledge/TRANSLATION_LOCALIZATION_CASE_ATLAS.v2.json"),"utf8")));
    else if((args.length===2||args.length===3&&args[2]==="--private-local")&&args[0]==="--verify")result=verifyBundle(args[1],args.length===3);
    else{console.error("Use --case-gaps or --verify WORKSPACE [--private-local].");return 2;}
    console.log(JSON.stringify(result,null,2));return 0;
  }catch(e){console.error("FAIL:",/^[A-Z_]+$/.test(e.message)?e.message:"INPUT_OR_FILESYSTEM_ERROR");return 1;}
}
if(process.argv[1]&&import.meta.url===pathToFileURL(resolve(process.argv[1])).href)process.exitCode=main();
