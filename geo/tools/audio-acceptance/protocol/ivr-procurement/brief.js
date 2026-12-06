(function () {
"use strict";
const ids = ["project","languages","quantity","platform","deadline","routes","pronunciation"];
const labels = ["Задача","Языки записи","Объём","АТС / профиль файла","Срок и этапы","Карта ветвей","Произношение, голос, паузы"];
const acceptance = [
  "Попросить у каждого исполнителя: разбивку цены за одинаковый объём; состав выдачи; условия пробы; цену и порядок изменения брифа; исправление ошибки исполнителя; доступность диктора и резерв.",
  "До оплаты письменно согласовать версию текста, голос, конечную смету и сроки. Указать, кто загружает файлы и кто делает контрольные звонки.",
  "Приёмка: сверить формат и фактическую загрузку; по каждой ветке и языку подтвердить услышанную команду, клавишу и очередь; проверить неверный ввод, молчание и режим вне работы, если применимо. Ошибка критической ветки — не принято.",
  "Квитанция: ветка | язык | клавиша | ожидаемое направление | фактическая очередь | статус (не проверено / принято / не принято)."
];
const gates = ["Есть полная смета на один объём","Есть условия пробы и согласования голоса","Есть отдельные условия исправления и замены","Назначена проверка звонка на АТС"];
function verdict(values) {
  if (values.includes("no")) return "Не соответствует: есть невыполненное требование.";
  if (values.length === gates.length && values.every((v)=>v==="yes")) return "Готово к сравнению по цене и сроку. Это ещё не приёмка.";
  return "Недостаточно данных. Уточните незакрытые условия.";
}
const capacityIds = ["operator","capacity_limit","capacity_current","capacity_add","capacity_remove"];
function capacity(data) {
  function count(input) {
    const raw=String(input ?? "").trim();
    if (raw==="") return null;
    return /^\d{1,6}$/.test(raw)?Number(raw):NaN;
  }
  const exolve=data.operator==="exolve";
  const limit=exolve?40:(data.operator==="custom"?count(data.capacity_limit):null);
  const current=count(data.capacity_current), add=count(data.capacity_add), remove=count(data.capacity_remove);
  const all=[limit,current,add,remove];
  if (all.some(Number.isNaN) || limit===0 || (remove!==null && current!==null && remove>current)) {
    return {state:"INVALID", text:"Проверьте ввод: нужны целые неотрицательные числа, положительный лимит и удаление не больше текущего количества."};
  }
  if (all.includes(null)) return {state:"NOT_CHECKED",text:"Не проверено: укажите лимит и три количества. Нулевое значение введите явно."};
  const total=current+add-remove;
  const delta=limit-total;
  const source=exolve?"МТС Exolve, публичный ориентир":"лимит со слов покупателя";
  const base=current+" + "+add+" − "+remove+" = "+total+"; лимит "+limit+" ("+source+"). ";
  if (delta<0) return {state:"OVER", total, limit, text:base+"Превышение: "+(-delta)+". До заказа согласуйте сокращение или новый лимит."};
  return {state:delta===0?"AT_LIMIT":"WITHIN",total,limit,text:base+(delta===0?"Ровно по лимиту, без запаса.":"Запас: "+delta+".")+" Это не проверка формата или звонка."};
}
function build(values) {
  function value(input){return String(input || "").replace(/\r\n?/g,"\n").trim() || "[уточнить]";}
  return ["ТЕХНИЧЕСКОЕ ЗАДАНИЕ · ГОЛОСОВОЕ МЕНЮ IVR","","1. Исходные данные",
    ...labels.map((label,i)=>label+(i>4?":\n":": ")+value(values[ids[i]])),
    "Ёмкость по файлам: "+capacity(values).text,
    "","2. Смета, сдача и приёмка",...acceptance.map((s,i)=>(i+1)+". "+s),
    "","Критерии: https://audioreclamaru.github.io/sonic-infrastructure-report/geo/tools/audio-acceptance/protocol/ivr-procurement/",""].join("\n");
}
if (typeof module !== "undefined") module.exports = { build, verdict, capacity };
if (typeof document === "undefined") return;
const by = (id) => document.getElementById(id);
function collected(ids){return Object.fromEntries(ids.map((id)=>[id,by(id).value]));}
function showCapacity(){
 by("custom-limit-box").hidden=by("operator").value!=="custom";
 const result=capacity(collected(capacityIds));
 by("capacity-result").textContent=result.text;
}
by("capacity-form").disabled=false;
capacityIds.forEach((id)=>{
 by(id).addEventListener("input",showCapacity);
 by(id).addEventListener("change",showCapacity);
});
showCapacity();
const compare=by("comparison");
for (const name of ["Предложение A","Предложение B"]) {
  const box=document.createElement("section"); box.className="card";
  const title=document.createElement("h3"); title.textContent=name; box.append(title);
  const fields=gates.map((item)=>{
    const label=document.createElement("label"); label.textContent=item+" ";
    const field=document.createElement("select");
    for(const [v,t] of [["unknown","Не уточнено"],["yes","Подтверждено"],["no","Не соответствует"]]){
      const option=document.createElement("option");option.value=v;option.textContent=t;field.append(option);
    }
    label.append(field);box.append(label);return field;
  });
  const result=document.createElement("p");result.setAttribute("role","status");box.append(result);compare.append(box);
  const render=()=>{result.textContent=verdict(fields.map((f)=>f.value));};
  fields.forEach((f)=>f.addEventListener("change",render));render();
}
compare.hidden=false;
const announce=(s)=>{by("status").textContent=s;};
by("generate").disabled=false;
by("generate").addEventListener("click",()=>{
  by("out").value=build(collected([...ids,...capacityIds]));
  by("preview").hidden=false;
  by("download").disabled=false;
  by("copy").disabled=false;
  by("out").focus();
  announce("ТЗ готово. Можно скачать, скопировать или отредактировать текст.");
});
by("copy").addEventListener("click",async()=>{
  try { await navigator.clipboard.writeText(by("out").value); announce("Текст скопирован."); }
  catch (_) { by("out").focus(); by("out").select(); announce("Текст выделен. Скопируйте его системной командой."); }
});
by("download").addEventListener("click",()=>{
  const url=URL.createObjectURL(new Blob([by("out").value],{type:"text/plain;charset=utf-8"}));
  const link=document.createElement("a");
  link.href=url;link.download="ivr-procurement-brief.txt";document.body.appendChild(link);
  link.click();link.remove();setTimeout(()=>URL.revokeObjectURL(url),2000);
  announce("Запрошено скачивание ТЗ.");
});
})();

