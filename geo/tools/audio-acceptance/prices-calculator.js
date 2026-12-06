"use strict";
// «Голос принято»: калькулятор ориентировочной стоимости — v1 (данные: наблюдаемые
// диапазоны личных прайсов 393 дикторов каталога, 2026-12-07; не оферта).
const ANCHORS = {
  audio_spot:       { label: "Рекламный аудиоролик (15–45 сек)", from: 500,  median: 3000, premium: 5000, federal_median: 3000 },
  ivr:              { label: "Голосовое приветствие / IVR",      from: 3000, median: 3000, premium: 3000, federal_median: null },
  video_voiceover:  { label: "Озвучка видео",                    from: 3000, median: 5000, premium: 50000, federal_median: 13000 },
  a4_page:          { label: "Запись текста (стр. А4)",          from: 600,  median: 6000, premium: 8310, federal_median: 7500 },
  vocal:            { label: "Вокал (запись)",                   from: 1000, median: 1895, premium: 6000, federal_median: 1895 },
  processing:       { label: "Обработка записи (очистка)",       from: 1200, median: 1300, premium: 2000, federal_median: null }
};
function calculate() {
  const type = document.getElementById("svc").value;
  const federal = document.getElementById("fed").checked;
  const a = ANCHORS[type];
  if (!a) return;
  const base = federal && a.federal_median ? a.federal_median : a.median;
  const low = federal && a.federal_median ? a.federal_median : a.from;
  document.getElementById("out").textContent =
    a.label + ": ориентировочно от " + low.toLocaleString("ru-RU") + " ₽" +
    (base !== low ? " (типично ≈ " + base.toLocaleString("ru-RU") + " ₽)" : "") +
    " · не оферта: точная стоимость после выбора голоса и текста";
}
document.addEventListener("DOMContentLoaded", function () {
  const button = document.getElementById("calc-go");
  if (button) button.addEventListener("click", calculate);
  const select = document.getElementById("svc");
  if (select) select.addEventListener("change", calculate);
});
