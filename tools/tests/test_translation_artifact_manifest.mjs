// Synthetic byte-level and dependency fixtures only; no client data or actual sound.
import assert from "node:assert/strict";
import {test} from "node:test";
import {mkdtempSync,mkdirSync,writeFileSync,readFileSync,unlinkSync,symlinkSync,linkSync,rmSync} from "node:fs";
import {join} from "node:path";
import {tmpdir} from "node:os";
import {validateManifest,caseGapAudit,verifyBundle,sha256,ROOT} from "../translation_artifact_manifest.mjs";
function requireThat(ok, code){if(!ok)throw new Error(code);}
function makeFixture(mode,digest,lines=["L1"],locales=["en","fr"]){
  const m={schema:"studio-kb/translation-artifact-manifest/1",classification:"SYNTHETIC",project_id:"SYN-EXAMPLE",mode,source_locale:"ru",target_locales:locales,source_revision:"R1",line_ids:lines,operator_declared_local_access:true,rights_status:"NOT_ASSESSED_BY_TOOL",publication:"NOT_AUTHORIZED",reviewer_signoff:"NOT_VERIFIED_BY_TOOL",artifacts:[]};
  const payloads={};
  function add(kind,line,loc,parents=[]){
    const id="A"+String(m.artifacts.length+1),file="assets/"+id.toLowerCase()+".dat";
    const content="SYNTHETIC OPAQUE FIXTURE "+kind+" "+String(line)+" "+loc+"\n";
    const a={id,kind,line_id:line,locale:loc,revision:"R1",file,size_bytes:content.length,sha256:digest(content),parents:parents.map(x=>({id:x.id,revision:x.revision,sha256:x.sha256}))};
    payloads[file]=content;m.artifacts.push(a);return a;
  }
  const sources=new Map(lines.map(l=>[l,add("SOURCE",l,"ru")]));
  for(const loc of locales){
    const g=add("GLOSSARY",null,loc);
    const p=mode==="VOICE"?add("PRONUNCIATION",null,loc,[g]):null;
    for(const l of lines){
      const t=add("TARGET",l,loc,[sources.get(l),g]),r=add("TEXT_REVIEW",l,loc,[t,g]);
      if(mode==="VOICE"){
        const s=add("SPOKEN",l,loc,[t,r,p]),take=add("TAKE",l,loc,[s]),master=add("MASTER",l,loc,[take]);
        add("VOICE_REVIEW",l,loc,[master,s,p]);add("TECH_REVIEW",l,loc,[master]);
      }
    }
  }
  return {manifest:m,payloads};
}
function graphRegressions(digest){
  const checks=[];
  const base=makeFixture("VOICE",digest,["L1","L2"],["en","fr"]).manifest;
  const text=makeFixture("TEXT_ONLY",digest,["L1","L2"],["en","fr"]).manifest;
  const clone=x=>JSON.parse(JSON.stringify(x));
  const ok=(name,fn)=>{requireThat(fn(),name);checks.push(name);};
  const bad=(name,mutate,code,which=base)=>{
    const x=clone(which);mutate(x);let e=null;
    try{validateManifest(x);}catch(err){e=err.message;}
    requireThat(e===code,name+" expected "+code+" got "+e);checks.push(name);
  };
  ok("text-only exact coverage",()=>validateManifest(text).artifacts===12&&validateManifest(text).declared_pair_count===4);
  ok("voice exact coverage",()=>validateManifest(base).artifacts===34&&validateManifest(base).declared_pair_count===4);
  ok("structure cannot be called byte verification",()=>validateManifest(base).byte_integrity==="NOT_EXECUTED"&&validateManifest(base).ready_to_publish===false);
  ok("explicit private-local scope still not approved",()=>{const x=clone(text);x.classification="PRIVATE_LOCAL";x.project_id="LOC-EXAMPLE";return validateManifest(x,true).proof_of_completed_client_work===false;});
  ok("parent order and artifact order do not imply chronology",()=>{const x=clone(base);x.artifacts.reverse();x.artifacts.forEach(a=>a.parents.reverse());return validateManifest(x).artifacts===34;});
  bad("reject hidden personal data fields",x=>x.client_name="unapproved","MANIFEST_FIELDS");
  bad("reject hidden artifact fields",x=>x.artifacts[0].reviewer="unapproved","ARTIFACT_FIELDS");
  bad("reject private without explicit flag",x=>{x.classification="PRIVATE_LOCAL";x.project_id="LOC-EXAMPLE";},"PRIVATE_LOCAL_REQUIRES_EXPLICIT_FLAG");
  bad("reject synthetic claiming actual case",x=>x.project_id="TL-C001","OPAQUE_PROJECT_ID");
  bad("reject invalid mode",x=>x.mode="OTHER","MODE");
  bad("reject same source locale",x=>x.target_locales=["ru","fr"],"LOCALE_SCOPE");
  bad("reject duplicate locale",x=>x.target_locales=["en","en"],"LOCALE_SCOPE");
  bad("reject duplicate line",x=>x.line_ids=["L1","L1"],"SOURCE_SCOPE");
  bad("reject unknown classification",x=>x.classification="CLIENT_VERIFIED","CLASSIFICATION");
  bad("reject no local access declaration",x=>x.operator_declared_local_access=false,"NO_APPROVAL_OR_PUBLICATION");
  bad("reject rights overclaim",x=>x.rights_status="CLEARED","NO_APPROVAL_OR_PUBLICATION");
  bad("reject site release",x=>x.publication="AUTHORIZED","NO_APPROVAL_OR_PUBLICATION");
  bad("reject signoff overclaim",x=>x.reviewer_signoff="APPROVED","NO_APPROVAL_OR_PUBLICATION");
  bad("reject missing file record",x=>x.artifacts.pop(),"ARTIFACT_COVERAGE");
  bad("reject extra voice file in text-only",x=>x.artifacts.push(clone(base.artifacts.find(a=>a.kind==="TAKE"))),"ARTIFACT_COVERAGE",text);
  bad("reject duplicate artifact id",x=>x.artifacts[1].id=x.artifacts[0].id,"ARTIFACT_ID_REVISION_HASH");
  bad("reject invalid SHA",x=>x.artifacts[0].sha256="123","ARTIFACT_ID_REVISION_HASH");
  bad("reject duplicate segment-role",x=>x.artifacts[1].line_id=x.artifacts[0].line_id,"ARTIFACT_KIND_LINE_LOCALE");
  bad("reject replaced source revision",x=>x.source_revision="R2","SOURCE_REVISION_MISMATCH");
  bad("reject traversal",x=>x.artifacts[0].file="assets/../secret","UNSAFE_OR_DUPLICATE_PATH");
  bad("reject absolute path",x=>x.artifacts[0].file="/tmp/secret","UNSAFE_OR_DUPLICATE_PATH");
  bad("reject reserved path",x=>x.artifacts[0].file="assets/con.txt","UNSAFE_OR_DUPLICATE_PATH");
  bad("reject duplicate path",x=>x.artifacts[1].file=x.artifacts[0].file,"UNSAFE_OR_DUPLICATE_PATH");
  bad("reject oversized file",x=>x.artifacts[0].size_bytes=17*1024*1024,"FILE_SIZE_LIMIT");
  bad("reject oversized bundle",x=>x.artifacts.forEach(a=>a.size_bytes=16*1024*1024),"TOTAL_SIZE_LIMIT");
  bad("reject zero byte file",x=>x.artifacts[0].size_bytes=0,"FILE_SIZE_LIMIT");
  bad("reject omitted parent",x=>x.artifacts.find(a=>a.kind==="TARGET").parents.pop(),"PARENT_COUNT");
  bad("reject stale parent revision",x=>x.artifacts.find(a=>a.kind==="TARGET").parents[0].revision="OLD","STALE_OR_UNKNOWN_PARENT");
  bad("reject stale parent digest",x=>x.artifacts.find(a=>a.kind==="TARGET").parents[0].sha256="f".repeat(64),"STALE_OR_UNKNOWN_PARENT");
  bad("reject unknown parent",x=>x.artifacts.find(a=>a.kind==="TARGET").parents[0].id="A999","STALE_OR_UNKNOWN_PARENT");
  bad("reject another locale glossary",x=>{const a=x.artifacts.find(a=>a.kind==="TARGET"&&a.locale==="en");const g=x.artifacts.find(a=>a.kind==="GLOSSARY"&&a.locale==="fr");a.parents[1]={id:g.id,revision:g.revision,sha256:g.sha256};},"WRONG_PARENT_ROLE_LINE_OR_LOCALE");
  bad("reject wrong line source",x=>{const a=x.artifacts.find(a=>a.kind==="TARGET"&&a.line_id==="L1");const s=x.artifacts.find(a=>a.kind==="SOURCE"&&a.line_id==="L2");a.parents[0]={id:s.id,revision:s.revision,sha256:s.sha256};},"WRONG_PARENT_ROLE_LINE_OR_LOCALE");
  bad("reject take linked to untranslated source",x=>{const a=x.artifacts.find(a=>a.kind==="TAKE"),s=x.artifacts.find(a=>a.kind==="SOURCE");a.parents[0]={id:s.id,revision:s.revision,sha256:s.sha256};},"WRONG_PARENT_ROLE_LINE_OR_LOCALE");
  bad("reject missing review dependency",x=>x.artifacts.find(a=>a.kind==="SPOKEN").parents.splice(1,1),"PARENT_COUNT");
  bad("reject obsolete master after take changed",x=>{x.artifacts.find(a=>a.kind==="TAKE").revision="R2";},"STALE_OR_UNKNOWN_PARENT");
  return checks;
}
const digest=s=>sha256(Buffer.from(s,"utf8"));
test("40 graph checks, including invalid dependency and release states",()=>{const x=graphRegressions(digest);assert.equal(x.length,40);});
function withBundle(mode,fn){
 const root=mkdtempSync(join(tmpdir(),"tl-evidence-"));
 try{
  const {manifest,payloads}=makeFixture(mode,digest,["L1","L2"],["en","fr"]);
  mkdirSync(join(root,"assets"));
  for(const [p,bytes] of Object.entries(payloads))writeFileSync(join(root,p),bytes);
  const save=()=>writeFileSync(join(root,"manifest.json"),JSON.stringify(manifest));
  save();return fn(root,manifest,payloads,save);
 }finally{rmSync(root,{recursive:true,force:true});}
}
test("text-only byte verification does not require audio",()=>withBundle("TEXT_ONLY",(root)=>{const r=verifyBundle(root);assert.equal(r.verified_artifact_count,12);assert.equal(r.byte_integrity,"ALL_DECLARED_ARTIFACT_BYTES_MATCH_SHA256_AND_SIZE");assert.equal(r.ready_to_publish,false);}));
test("voice byte verification does not claim playback or linguistic quality",()=>withBundle("VOICE",(root)=>{const r=verifyBundle(root);assert.equal(r.verified_artifact_count,34);assert.equal(r.recording_and_master_quality,"NOT_VERIFIED_BY_TOOL");assert.equal(r.linguistic_quality,"NOT_VERIFIED_BY_TOOL");assert.equal(r.proof_of_completed_client_work,false);}));
test("same-length changed bytes fail digest",()=>withBundle("VOICE",(root,m)=>{const a=m.artifacts.find(a=>a.kind==="TAKE");const p=join(root,a.file);const data=readFileSync(p);data[0]^=1;writeFileSync(p,data);assert.throws(()=>verifyBundle(root),/BYTE_HASH_MISMATCH/);}));
test("different length fails",()=>withBundle("TEXT_ONLY",(root,m)=>{writeFileSync(join(root,m.artifacts[0].file),"short");assert.throws(()=>verifyBundle(root),/ARTIFACT_MISSING_UNSAFE_OR_SIZE_MISMATCH/);}));
test("missing artifact fails",()=>withBundle("TEXT_ONLY",(root,m)=>{unlinkSync(join(root,m.artifacts[0].file));assert.throws(()=>verifyBundle(root),/ARTIFACT_MISSING_UNSAFE_OR_SIZE_MISMATCH/);}));
test("rehashed source but stale parent fails",()=>withBundle("VOICE",(root,m,p,save)=>{const a=m.artifacts[0];const b="changed source";writeFileSync(join(root,a.file),b);a.size_bytes=b.length;a.sha256=digest(b);save();assert.throws(()=>verifyBundle(root),/STALE_OR_UNKNOWN_PARENT/);}));
test("symlink artifact fails even when target has same bytes",()=>withBundle("TEXT_ONLY",(root,m,p)=>{const a=m.artifacts[0],file=join(root,a.file),copy=join(root,"copy.dat");writeFileSync(copy,p[a.file]);unlinkSync(file);symlinkSync(copy,file);assert.throws(()=>verifyBundle(root),/ARTIFACT_MISSING_UNSAFE_OR_SIZE_MISMATCH/);}));
test("hard link artifact fails",()=>withBundle("TEXT_ONLY",(root,m)=>{linkSync(join(root,m.artifacts[0].file),join(root,"copy.dat"));assert.throws(()=>verifyBundle(root),/ARTIFACT_MISSING_UNSAFE_OR_SIZE_MISMATCH/);}));
test("symlink directory fails",()=>withBundle("TEXT_ONLY",(root,m,p)=>{const a=m.artifacts[0],orig=join(root,a.file);mkdirSync(join(root,"other"));writeFileSync(join(root,"other","x.dat"),p[a.file]);symlinkSync(join(root,"other"),join(root,"assets","link"));a.file="assets/link/x.dat";writeFileSync(join(root,"manifest.json"),JSON.stringify(m));assert.throws(()=>verifyBundle(root),/ARTIFACT_MISSING_UNSAFE_OR_SIZE_MISMATCH/);}));
test("malformed manifest fails without exposing contents",()=>withBundle("TEXT_ONLY",root=>{writeFileSync(join(root,"manifest.json"),"not json secret");assert.throws(()=>verifyBundle(root),/MANIFEST_UNREADABLE_OR_INVALID/);}));
test("private-local requires explicit authorization flag and never approves rights",()=>withBundle("TEXT_ONLY",(root,m,p,save)=>{m.classification="PRIVATE_LOCAL";m.project_id="LOC-SYNTHETIC";save();assert.throws(()=>verifyBundle(root),/PRIVATE_LOCAL_REQUIRES_EXPLICIT_FLAG/);const r=verifyBundle(root,true);assert.equal(r.rights,"NOT_ASSESSED_BY_TOOL");assert.equal(r.proof_of_completed_client_work,false);}));
const atlas=JSON.parse(readFileSync(join(ROOT,"knowledge/TRANSLATION_LOCALIZATION_CASE_ATLAS.v2.json"),"utf8"));
test("18 historical records are not 18 completed artifact chains",()=>{const r=caseGapAudit(atlas);assert.deepEqual([r.case_records,r.first_party_translation_role_leads,r.partial_scope_leads,r.other_context_records,r.verified_client_chains],[18,4,1,13,0]);assert.equal(r.gap_005,"OPEN");});
test("case evidence status changed requires review, not silent promotion",()=>{const a=JSON.parse(JSON.stringify(atlas));a.entries[0].rights_for_republication="CLEARED";assert.throws(()=>caseGapAudit(a),/CASE_STATUS_CHANGED_REVIEW_REQUIRED/);});
test("case audit rejects duplicated IDs",()=>{const a=JSON.parse(JSON.stringify(atlas));a.entries[1].id=a.entries[0].id;assert.throws(()=>caseGapAudit(a),/CASE_ID/);});

test("translation role lead cannot survive a changed evidence classification",()=>{const a=JSON.parse(JSON.stringify(atlas));a.entries.find(c=>c.id==="TL-C002").translation_proof="TRANSLATION_ROLE_UNKNOWN";assert.throws(()=>caseGapAudit(a),/CASE_TRANSLATION_ROLE_CHANGED_REVIEW_REQUIRED/);});
