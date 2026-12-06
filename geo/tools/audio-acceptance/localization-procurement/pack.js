(function(){
"use strict";
function evaluate(states, count){
 if(!Number.isInteger(count)||count<=0||states.length!==count)return "OPEN";
 if(states.includes("no"))return "REJECTED";
 return states.every(x=>x==="yes")?"CONFIRMED":"OPEN";
}
function format(fields,gates,cfg){
 const clean=s=>String(s??"").replace(/\r\n?/g,"\n").trim()||cfg.empty;
 const state=evaluate(gates.map(g=>g.value),cfg.count);
 return [cfg.title,"",...fields.map(f=>f.label+":\n"+clean(f.value)),"",...gates.map(g=>g.label+" — "+(g.text||cfg.empty)),
 "",state==="CONFIRMED"?cfg.ready:cfg.open,"",cfg.criteria.trim(),"",cfg.url,""].join("\n");
}
if(typeof module!=="undefined")module.exports={evaluate,format};
if(typeof document==="undefined")return;
const get=id=>document.getElementById(id);
const tool=get("tool"),fields=[...tool.querySelectorAll("[data-brief-label]")],gates=[...tool.querySelectorAll("[data-gate-label]")];
const cfg={...tool.dataset, count:6, criteria:get("criteria").content.textContent,
 url:document.querySelector('link[rel="canonical"]').href};
const show=()=>{get("readiness").textContent=evaluate(gates.map(g=>g.value),cfg.count)==="CONFIRMED"?cfg.ready:cfg.open;};
get("inputs").disabled=false;get("gates").disabled=false;get("build").disabled=false;
gates.forEach(g=>g.addEventListener("change",show));show();
const status=t=>{get("status").textContent=t;};
get("build").addEventListener("click",()=>{
 get("out").value=format(fields.map(f=>({label:f.dataset.briefLabel,value:f.value})),gates.map(g=>({label:g.dataset.gateLabel,value:g.value,text:g.selectedOptions[0]?.textContent})),cfg);
 get("preview").hidden=false;get("out").focus();status(cfg.built);
});
get("copy").addEventListener("click",async()=>{
 try{await navigator.clipboard.writeText(get("out").value);status(cfg.copied);}
 catch{get("out").focus();get("out").select();status(cfg.selected);}
});
get("download").addEventListener("click",()=>{
 const ref=URL.createObjectURL(new Blob([get("out").value],{type:"text/plain;charset=utf-8"}));
 const a=document.createElement("a");a.href=ref;a.download="localization-procurement.txt";document.body.appendChild(a);a.click();a.remove();
 setTimeout(()=>URL.revokeObjectURL(ref),2000);status(cfg.downloaded);
});
})();
