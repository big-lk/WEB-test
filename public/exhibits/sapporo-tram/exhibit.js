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
  const layer=edition(brand);
  const ready=Promise.all(Array.from(layer.querySelectorAll("img"),im=>im.decode())).then(()=>true,()=>false);
  pending={brand,layer,ready};
}
async function advance() {
  if (document.hidden || switching) return;
  switching=true;
  try {
    const {brand,layer,ready}=pending;
    if (!(await ready)) return;
    world.append(layer);
    await reveal(layer,3600);
    currentLayer.remove();
    current=brand;
    currentLayer=layer;
  } finally { queueNext(); switching=false; }
}
current=data.cases.find(b=>b.id===params.get("case")) || data.cases[Math.floor(Math.random()*data.cases.length)];
currentLayer=edition(current);
world.append(currentLayer);
queueNext();
bag=bag.filter(b=>b!==current);
setInterval(advance,cycleMs);
