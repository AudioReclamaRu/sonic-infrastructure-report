(function() {
"use strict";
const LANGS=[["en","Английский","English"],["de","Немецкий","German"],["fr","Французский","French"],["es","Испанский","Spanish"],["pl","Польский","Polish"],["am","Амхарский","Amharic"],["kk","Казахский","Kazakh"],["uz","Узбекский","Uzbek"],["ar","Арабский","Arabic"],["zh","Китайский","Chinese"],["ru","Русский","Russian"],["other","Другие, уточнить рынок","Other, confirm locale"]], CFG={"type":[["training","Обучение / инструкции","Training / instructions"],["product","Технический ролик или презентация","Technical video / product presentation"],["announcements","Оповещения / интерфейс / IVR","Announcements / interface / IVR"],["other","Иной материал","Other material"]],"minutes":[["u10","до 10 минут","under 10 minutes"],["10_30","10–30 минут","10–30 minutes"],["30_120","31–120 минут","31–120 minutes"],["120p","более 120 минут","more than 120 minutes"]],"voices":[["one","Один голос на язык","One voice per language"],["multi","Несколько ролей или голосов","Multiple roles or voices"],["large","Большой кастинг с резервом","Large cast with backup"]],"materials":[["source","Перевод + языковая проверка + запись","Translation + language review + recording"],["review","Готовый перевод; нужна проверка и запись","Translation provided; review and recording needed"],["record","Утверждённый текст; запись и сдача","Approved copy; recording and delivery"]],"usage":[["internal","Внутреннее использование","Internal use"],["owned","Публичное размещение на своих площадках","Public use on owned channels"],["paid","Платная реклама, эфир или дистрибуция","Paid media, broadcast or distribution"],["mixed","Несколько способов использования","Multiple use types"]],"timing":[["flex","Гибкий срок","Flexible schedule"],["date","Есть дата запуска; уточнить приватно","Fixed launch date; disclose privately"],["staged","Несколько этапов или регулярные обновления","Staged release or recurring updates"]]}, LANG={"ru":{"title":"Запросить предварительную смету без исходного текста","labels":["Тип материала","Длительность исходника","Объём кастинга","Что нужно произвести","Как используем запись","Срок","Языки"],"unknown":"Не указано","ready":"Достаточно для первичного обсуждения. Попросите диапазон с допущениями, не финальную цену.","open":"Черновик: для сопоставимой первичной оценки уточните тип материала, объём, языки, кастинг, состав работ и использование.","notice":"Предварительный запрос; не заказ и не подтверждение прав. Точные локали, сроки, материалы и условия использования согласуются отдельно.","msg":["Запрос готов. Данные не отправлены.","Текст скопирован.","Текст выделен; скопируйте вручную.","Запрошено скачивание."],"rows":["Перевод и отраслевая проверка","Кастинг и резерв","Запись, монтаж и форматы","Права, редакции и повторная запись","Сроки, допущения и исключения"]},"en":{"title":"Request a scoping estimate without sending the script","labels":["Content type","Source runtime","Casting scope","Production scope","Intended use","Timing","Languages"],"unknown":"Not specified","ready":"Enough for an initial discussion. Ask for a range with assumptions, not a final price.","open":"Draft: confirm content type, scope, volume, languages, casting and intended use for an initial estimate.","notice":"Preliminary estimate request, not an order or rights confirmation. Confirm exact locales, deadlines, materials and permissions separately.","msg":["Request is ready. Nothing has been sent.","Text copied.","Text selected; copy it manually.","Download requested."],"rows":["Translation and subject-matter review","Casting and backup voices","Recording, editing and formats","Usage rights, revisions and pickups","Schedule, assumptions and exclusions"]}};
const keys=Object.keys(CFG);
const FB_PHOTO=[["utm_source","facebook"],["utm_medium","organic_social"],["utm_campaign","braun_localization"],["utm_content","photo"]];
const one=(p,k,v)=>{const a=p.getAll(k);return a.length===1&&a[0]===v;};
const isPhotoArrival=search=>{const p=new URLSearchParams(search);return FB_PHOTO.every(([k,v])=>one(p,k,v));};
function quoteRoute(search){
 const p=new URLSearchParams(search);
 return one(p,"ref","braun")?(one(p,"channel","fb_photo")?"braun_fb_photo":"braun"):"";
}
function preservePhotoLinks(doc,loc){
 if(!isPhotoArrival(loc.search))return;
 for(const link of doc.querySelectorAll("a[data-braun-photo-route]")){
  const url=new URL(link.href,loc.href);
  if(url.origin!==loc.origin)continue;
  if(link.dataset.braunPhotoRoute==="quote"&&one(url.searchParams,"ref","braun"))url.searchParams.set("channel","fb_photo");
  else if(link.dataset.braunPhotoRoute==="language")for(const [k,v] of FB_PHOTO)url.searchParams.set(k,v);
  else continue;
  link.href=url.href;
 }
}

function summarize(d,rawLang,route){
 const lang=rawLang==="en"?"en":"ru", i=lang==="en"?2:1, t=LANG[lang];
 const valid=Array.isArray(d.locales)?[...new Set(d.locales)].filter(k=>LANGS.some(l=>l[0]===k)):[];
 const fields=keys.map(k=>CFG[k].find(item=>item[0]===d[k])?.[i]||null);
 const ready=valid.length>0&&!valid.includes("other")&&fields.slice(0,5).every(Boolean);
 const marker=route==="braun_fb_photo"?(lang==="en"?"Source tag: BRAUN-LOCALIZATION / FACEBOOK-PHOTO.":"Метка источника: BRAUN-LOCALIZATION / FACEBOOK-PHOTO."):route==="braun"?(lang==="en"?"Source: BRAUN-LOCALIZATION case study.":"Источник: разбор BRAUN-LOCALIZATION."):"";
 return {ready,text:[t.title,marker,"",...fields.map((v,j)=>t.labels[j]+": "+(v||t.unknown)),t.labels[6]+": "+(valid.map(k=>LANGS.find(x=>x[0]===k)[i]).join(", ")||t.unknown),"",ready?t.ready:t.open,t.notice,"",...t.rows.map(x=>"- "+x),""].join("\n")};
}
if(typeof module!=="undefined")module.exports={summarize,quoteRoute,isPhotoArrival,preservePhotoLinks};
if(typeof document==="undefined")return;
preservePhotoLinks(document,location);
const get=id=>document.getElementById(id);
const scope=get("quote-scope"),loc=document.documentElement.lang==="en"?"en":"ru", lang=LANG[loc];
if(!scope)return;
scope.disabled=false;get("quote-build").disabled=false;
const status=x=>{get("quote-status").textContent=x;};
get("quote-build").addEventListener("click",()=>{
 const d=Object.fromEntries([...scope.querySelectorAll("[data-scope-key]")].map(x=>[x.dataset.scopeKey,x.value]));
 d.locales=[...scope.querySelectorAll('input[name="quote-locale"]:checked')].map(x=>x.value);
 const result=summarize(d,loc,quoteRoute(location.search));get("quote-out").value=result.text;get("quote-preview").hidden=false;get("quote-out").focus();
 status(lang.msg[0]+" "+(result.ready?lang.ready:lang.open));
});
get("quote-copy").addEventListener("click",async()=>{
 try{await navigator.clipboard.writeText(get("quote-out").value);status(lang.msg[1]);}
 catch{get("quote-out").focus();get("quote-out").select();status(lang.msg[2]);}
});
get("quote-download").addEventListener("click",()=>{
 const ref=URL.createObjectURL(new Blob([get("quote-out").value],{type:"text/plain;charset=utf-8"}));
 const a=document.createElement("a");a.href=ref;a.download="localization-estimate-request.txt";document.body.appendChild(a);a.click();a.remove();
 setTimeout(()=>URL.revokeObjectURL(ref),2000);status(lang.msg[3]);
});
})();
