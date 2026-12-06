(function () {
"use strict";
const src="https://rutube.ru/play/embed/4c60409f5003d6d07af92c615ba4a8cf";
if(typeof document==="undefined")return;
const button=document.getElementById("case-player"),target=document.getElementById("case-player-target");
if(!button||!target)return;
const note=document.getElementById("case-player-note");
if(note)note.hidden=false;
button.hidden=false;
button.addEventListener("click",()=>{
 if(button.getAttribute("aria-expanded")==="true"){
  target.replaceChildren();button.setAttribute("aria-expanded","false");button.textContent=button.dataset.show;
  return;
 }
 const frame=document.createElement("iframe");frame.title=button.dataset.title;
 frame.referrerPolicy="strict-origin-when-cross-origin";frame.allow="encrypted-media; fullscreen; picture-in-picture";frame.allowFullscreen=true;
 frame.src=src;target.replaceChildren(frame);
 button.setAttribute("aria-expanded","true");button.textContent=button.dataset.hide;
});
})();
