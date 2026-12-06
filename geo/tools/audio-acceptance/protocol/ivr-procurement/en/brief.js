(function(){
"use strict";
const ids=["project","languages","platform","deadline","routes","pronunciation","rights"];
const labels=["Project","Locales and fallback","Platform and input format","Dates, time zone and markets","Route map","Pronunciation and file naming","Usage rights and version owner"];
const capIds=["capacity_limit","capacity_current","capacity_add","capacity_remove"];
const gates=["Same scope and complete itemized quote","Voice sample and usage rights agreed","Revision and replacement terms documented","Actual call acceptance assigned"];
function capacity(data){
  function asCount(v){const x=String(v??"").trim();return x===""?null:/^\d{1,6}$/.test(x)?Number(x):NaN;}
  const [limit,used,add,remove]=capIds.map(k=>asCount(data[k]));
  if([limit,used,add,remove].some(Number.isNaN)||limit===0||(remove!==null&&used!==null&&remove>used))return {state:"INVALID",text:"Use whole non-negative counts, a positive limit, and removals no greater than files in use."};
  if([limit,used,add,remove].includes(null))return {state:"NOT_CHECKED",text:"Not checked. Enter the verified limit and all three counts, including explicit zeros."};
  const total=used+add-remove;
  const prefix=used+" + "+add+" − "+remove+" = "+total+"; verified limit entered: "+limit+". ";
  if(total>limit)return {state:"OVER",text:prefix+"Over by "+(total-limit)+". Resolve this before ordering."};
  return {state:total===limit?"AT_LIMIT":"WITHIN",text:prefix+(total===limit?"At the limit, no spare slots.":"Spare slots: "+(limit-total)+".")+" This checks count only."};
}
function verdict(values){
  if(values.includes("no"))return "Does not meet the requirements.";
  if(values.length===gates.length&&values.every(x=>x==="yes"))return "Ready to compare price and delivery. Delivery acceptance is separate.";
  return "Missing evidence. Confirm the open requirements.";
}
function build(v){
  const clean=x=>String(x??"").replace(/\r\n?/g,"\n").trim()||"[to be confirmed]";
  return ["IVR RECORDING AND CALL ACCEPTANCE BRIEF","",...ids.map((k,i)=>labels[i]+":\n"+clean(v[k])),"",
    "Unique-file capacity: "+capacity(v).text,"",
    "QUOTE ON THE SAME SCOPE","Itemize translation, casting, recording, post-production, usage rights and replacement costs. Specify the sample, revisions, availability, delivery time zone and file profiles.","",
    "ACCEPTANCE","Verify voice, approved text and import. On a test call for each locale, record the heard instruction, key pressed and actual destination. Test applicable fallback, invalid input, timeout and after-hours routes. Reject any failed critical branch.","",
    "Receipt: locale | key | asset/version | expected destination | actual destination | pass / fail / not tested.",
    "Buyer checklist: https://audioreclamaru.github.io/sonic-infrastructure-report/geo/tools/audio-acceptance/protocol/ivr-procurement/en/",""].join("\n");
}
if(typeof module!=="undefined")module.exports={build,capacity,verdict};
if(typeof document==="undefined")return;
const by=id=>document.getElementById(id);
const read=keys=>Object.fromEntries(keys.map(id=>[id,by(id).value]));
const status=text=>{by("status").textContent=text;};
const showCap=()=>{by("capacity-result").textContent=capacity(read(capIds)).text;};
by("capacity-form").disabled=false;
capIds.forEach(id=>by(id).addEventListener("input",showCap));
showCap();
const comparison=by("comparison");
for(const name of ["Quote A","Quote B"]){
 const box=document.createElement("section");box.className="card";
 const title=document.createElement("h3");title.textContent=name;box.append(title);
 const fields=gates.map(gate=>{
  const label=document.createElement("label");label.textContent=gate;
  const field=document.createElement("select");
  for(const [k,v] of [["unknown","Not confirmed"],["yes","Confirmed"],["no","Not met"]]){
   const option=document.createElement("option");option.value=k;option.textContent=v;field.append(option);
  }
  label.append(field);box.append(label);return field;
 });
 const out=document.createElement("p");out.setAttribute("role","status");box.append(out);comparison.append(box);
 const render=()=>{out.textContent=verdict(fields.map(f=>f.value));};
 fields.forEach(f=>f.addEventListener("change",render));render();
}
comparison.hidden=false;
by("generate").disabled=false;
by("generate").addEventListener("click",()=>{
 by("out").value=build(read([...ids,...capIds]));by("preview").hidden=false;
 by("download").disabled=false;by("copy").disabled=false;by("out").focus();
 status("Brief ready to review, edit or download.");
});
by("copy").addEventListener("click",async()=>{
 try{await navigator.clipboard.writeText(by("out").value);status("Brief copied.");}
 catch{by("out").focus();by("out").select();status("Text selected. Copy it using your browser or keyboard.");}
});
by("download").addEventListener("click",()=>{
 const ref=URL.createObjectURL(new Blob([by("out").value],{type:"text/plain;charset=utf-8"}));
 const a=document.createElement("a");a.href=ref;a.download="ivr-recording-brief.txt";document.body.appendChild(a);a.click();a.remove();
 setTimeout(()=>URL.revokeObjectURL(ref),2000);status("Download requested.");
});
})();
