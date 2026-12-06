"use strict";
const data = window.TRAM_STUDIO;
const asset = path => "./assets/" + path;
const frame = document.querySelector("#exhibit");
const world = frame.querySelector(".scene-world");
const scene = data.views.close;
const params = new URLSearchParams(location.search);
const language = params.get("lang");
if (language === "en" || language === "ja") {
  const english = language === "en";
  document.documentElement.lang = language;
  document.title = english ? "Sapporo streetcar advertising" : "札幌市電の広告デザイン";
  frame.setAttribute("aria-label",document.title);
  document.querySelector("#weather").setAttribute("aria-label",english ? "Weather" : "天気");
  document.querySelector("[data-weather=snow]").textContent = english ? "Snow" : "雪";
  document.querySelector("[data-weather=rain]").textContent = english ? "Rain" : "雨";
}
let weather = params.get("weather") === "rain" ? "rain" : "snow";
let weatherRequest = 0;
let bag = [];
let current;
let currentLayer;
let pending;
let switching = false;
const cycleMs = 30000;

position(world,0,0,...data.size);
world.style.setProperty("--scene-y",(-scene.framing[1])+"px");
new ResizeObserver(([entry]) => frame.style.setProperty("--scene-scale",entry.contentRect.width/data.size[0])).observe(frame);
let background = sceneImage(scene.backdrops[weather],[0,0,...data.size]);
world.append(background);
// Move a feathered boundary in scene coordinates. Set each frame explicitly so
// browsers need not interpolate a compound CSS mask on the projected layers.
function reveal(layer, duration, valid = () => true) {
  const reduced = matchMedia("(prefers-reduced-motion: reduce)").matches;
  if (reduced) duration = 480;
  const start = performance.now();
  return new Promise(resolve => {
    function draw(now) {
      if (!valid()) return resolve(false);
      const progress = Math.min(1, (now-start)/duration);
      const edge = -12 + 124*progress;
      if (reduced) layer.style.opacity = String(progress);
      else layer.style.maskImage = `linear-gradient(to right, black ${edge-12}%, transparent ${edge+12}%)`;
      if (progress < 1) requestAnimationFrame(draw);
      else {
        layer.style.maskImage = "";
        layer.style.opacity = "";
        resolve(true);
      }
    }
    draw(start);
  });
}
function reflectWeather() {
  for (const button of document.querySelectorAll("[data-weather]")) {
    button.setAttribute("aria-pressed",String(button.dataset.weather===weather));
  }
}
reflectWeather();
document.querySelector("#weather").addEventListener("click",async e => {
  const next=e.target.closest("button")?.dataset.weather;
  if (!next) return;
  const request=++weatherRequest;
  if (weather===next) return;
  try {
    await preload(scene.backdrops[next]);
    if (request!==weatherRequest) return;
    const plate=sceneImage(scene.backdrops[next],[0,0,...data.size]);
    background.after(plate);
    if (!await reveal(plate,1800,()=>request===weatherRequest)) {
      plate.remove();
      return;
    }
    background.remove();
    background=plate;
    weather=next;
    reflectWeather();
  } catch { /* Keep the last loaded plate until the next request. */ }
});

function edition(brand) {
  const layer=document.createElement("div");
  layer.className="edition";
  layer.dataset.case=brand.id;
  const old=oldPrintSurface(layer);
  const rear=sceneImage(brand.rear,[0,0,150,226]);
  rear.className="rear-panel";
  rear.style.transform=projectPlane(scene.rearPanel,150,226);
  rear.style.zIndex=brand.restoredRear ? "1" : "auto";
  old.append(rear);
  addPanel(old,"close","old",brand);
  addPanel(layer,"close","new",brand);
  return layer;
}
const ordered=[...data.cases].sort((a,b)=>a.id.localeCompare(b.id,undefined,{numeric:true}));
function queueNext() {
  if (!bag.length) {
    bag=[...data.cases];
    for (let i=bag.length-1;i>0;i--) {
      const j=Math.floor(Math.random()*(i+1));
      [bag[i],bag[j]]=[bag[j],bag[i]];
    }
    if (bag.at(-1)===current) [bag[0],bag[bag.length-1]]=[bag.at(-1),bag[0]];
  }
  const brand=bag.pop();
  pending={brand,...prepare(brand)};
}
function prepare(brand) {
  const layer=edition(brand);
  const ready=Promise.all(Array.from(layer.querySelectorAll("img"),im=>im.decode())).then(()=>true,()=>false);
  return {layer,ready};
}
let heading=null;
async function show(brand,layer,ready,duration) {
  heading=brand;
  if (!(await ready)) return false;
  world.append(layer);
  await reveal(layer,duration);
  currentLayer.remove();
  current=brand;
  currentLayer=layer;
  announce();
  return true;
}
async function advance() {
  if (document.hidden || switching || paused) return;
  switching=true;
  try {
    const {brand,layer,ready}=pending;
    await show(brand,layer,ready,3600);
  } finally { queueNext(); switching=false; runRequested(); }
}
// Manual switching: the newest request wins; a running transition finishes first.
let requested=null;
function jump(brand) {
  if (!brand || brand===(requested || heading || current)) return;
  requested=brand;
  restartTimer();
  counter.textContent=`${String(ordered.indexOf(brand)+1).padStart(2,"0")} / ${ordered.length}`;
  runRequested();
}
async function runRequested() {
  if (switching || !requested) return;
  const brand=requested;
  requested=null;
  switching=true;
  try {
    const {layer,ready}=prepare(brand);
    await show(brand,layer,ready,3600);
    bag=bag.filter(b=>b!==brand);
  } finally { switching=false; runRequested(); }
}
function step(delta) {
  const base=requested || heading || current;
  const i=ordered.indexOf(base);
  jump(ordered[(i+delta+ordered.length)%ordered.length]);
}
let timer;
let paused=params.get("autoplay")==="0";
function restartTimer() {
  clearInterval(timer);
  timer=setInterval(advance,cycleMs);
}

const label = {
  zh:{prev:"上一组",next:"下一组",pause:"暂停轮播",play:"继续轮播",full:"全屏",exit:"退出全屏",group:"方案切换"},
  ja:{prev:"前の図案",next:"次の図案",pause:"自動切替を停止",play:"自動切替を再開",full:"全画面",exit:"全画面を終了",group:"図案の切替"},
  en:{prev:"Previous design",next:"Next design",pause:"Pause rotation",play:"Resume rotation",full:"Full screen",exit:"Exit full screen",group:"Switch designs"},
}[language==="en"||language==="ja"?language:"zh"];
const icon = {
  prev:'<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M15 5l-7 7 7 7"/></svg>',
  next:'<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M9 5l7 7-7 7"/></svg>',
  pause:'<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M9 5v14M15 5v14"/></svg>',
  play:'<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M8 5l11 7-11 7z" fill="currentColor"/></svg>',
  full:'<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 9V4h5M20 9V4h-5M4 15v5h5M20 15v5h-5"/></svg>',
  exit:'<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M9 4v5H4M15 4v5h5M9 20v-5H4M15 20v-5h5"/></svg>',
};
const bar=document.createElement("div");
bar.id="switcher";
bar.setAttribute("role","group");
bar.setAttribute("aria-label",label.group);
bar.innerHTML=`<button data-act="prev" aria-label="${label.prev}" title="${label.prev}">${icon.prev}</button>`+
  `<output aria-live="polite"></output>`+
  `<button data-act="next" aria-label="${label.next}" title="${label.next}">${icon.next}</button>`+
  `<button data-act="play"></button>`;
const counter=bar.querySelector("output");
const playButton=bar.querySelector("[data-act=play]");
function reflectPlay() {
  const text=paused?label.play:label.pause;
  playButton.innerHTML=paused?icon.play:icon.pause;
  playButton.setAttribute("aria-label",text);
  playButton.title=text;
}
bar.addEventListener("click",e=>{
  const act=e.target.closest("button")?.dataset.act;
  if (act==="prev") step(-1);
  if (act==="next") step(1);
  if (act==="play") { paused=!paused; reflectPlay(); restartTimer(); }
});
const fullButton=document.createElement("button");
fullButton.id="fullscreen";
function reflectFull() {
  const on=!!document.fullscreenElement;
  fullButton.innerHTML=on?icon.exit:icon.full;
  fullButton.setAttribute("aria-label",on?label.exit:label.full);
  fullButton.title=on?label.exit:label.full;
}
fullButton.addEventListener("click",()=>{
  if (document.fullscreenElement) document.exitFullscreen();
  else document.documentElement.requestFullscreen?.().catch(()=>{});
});
document.addEventListener("fullscreenchange",reflectFull);
frame.addEventListener("keydown",e=>{
  if (e.key==="ArrowLeft") step(-1);
  if (e.key==="ArrowRight") step(1);
});
if (params.get("ui")==="0") document.querySelector("#weather").remove();
else {
  frame.append(bar);
  if (document.fullscreenEnabled) frame.append(fullButton);
  reflectPlay();
  reflectFull();
}
function announce() {
  const n=ordered.indexOf(current)+1;
  counter.textContent=`${String(n).padStart(2,"0")} / ${ordered.length}`;
  if (parent!==window) parent.postMessage({type:"tram:case",id:current.id},location.origin);
}
window.addEventListener("message",e=>{
  if (e.origin!==location.origin) return;
  if (e.data?.type==="tram:show") jump(data.cases.find(b=>b.id===e.data.id));
});

current=data.cases.find(b=>b.id===params.get("case")) || data.cases[Math.floor(Math.random()*data.cases.length)];
currentLayer=edition(current);
world.append(currentLayer);
announce();
queueNext();
bag=bag.filter(b=>b!==current);
restartTimer();
