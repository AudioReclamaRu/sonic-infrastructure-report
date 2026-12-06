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
function build(values) {
  function value(input){return String(input || "").replace(/\r\n?/g,"\n").trim() || "[уточнить]";}
  return ["ТЕХНИЧЕСКОЕ ЗАДАНИЕ · ГОЛОСОВОЕ МЕНЮ IVR","","1. Исходные данные",
    ...labels.map((label,i)=>label+(i>4?":\n":": ")+value(values[ids[i]])),
    "","2. Смета, сдача и приёмка",...acceptance.map((s,i)=>(i+1)+". "+s),
    "","Критерии: https://audioreclamaru.github.io/sonic-infrastructure-report/geo/tools/audio-acceptance/protocol/ivr-procurement/",""].join("\n");
}
if (typeof module !== "undefined") module.exports = { build, verdict };
if (typeof document === "undefined") return;
const by = (id) => document.getElementById(id);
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
  by("out").value=build(Object.fromEntries(ids.map((id)=>[id,by(id).value])));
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

