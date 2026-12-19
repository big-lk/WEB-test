// FrameTrace · 模拟体验用的场景（程序生成的低多边形街景，取材自札幌的四个地点）
// 每个地点可以切换季节 / 时段，用来表现「别人在另一个时间拍下的同一处」。
// 这些是示意模型，不是实测或实拍：比例、细节和周边建筑都做了简化。
import * as THREE from 'three';
import { makeGhost } from './ghost.js';

const PAL = {
  autumn: { sky: [0x4f78ad, 0xf4c79b], fog: 0xe9c9a8, sun: 0xffe0b0, sunI: 2.3, sunPos: [-30, 38, 24], hemi: [0xbfd4ee, 0x8a7a5a], hemiI: 0.95, grass: 0x8f9448, path: 0xcdbfa6, road: 0x55575c, carpet: 0xdcb23a, leaves: [0xd97f2a, 0xe6b63a, 0xb4472a, 0xcf9a33], ginkgo: [0xe9bd2c, 0xf2cf45, 0xdca51f], pine: 0x4b6a45, mtn: 0x8a8794 },
  winter: { sky: [0x93aec9, 0xf1f3f6], fog: 0xe8edf2, sun: 0xf2f6ff, sunI: 1.6, sunPos: [-34, 30, 26], hemi: [0xdfe9f5, 0xb8c2cc], hemiI: 1.25, grass: 0xf1f4f7, path: 0xe2e7ec, road: 0x9aa1a9, carpet: 0xeef2f5, leaves: [0xf4f6f8, 0xe9eef2, 0xdfe6ec, 0xf8f9fb], ginkgo: [0xf4f6f8, 0xe9eef2, 0xdfe6ec], pine: 0xdfe8ea, mtn: 0xe3e9ee, snow: 1, roof: 1, bare: 1 },
  spring: { sky: [0x5c9bd8, 0xdcecf7], fog: 0xdcebf5, sun: 0xfff3dc, sunI: 2.0, sunPos: [-26, 40, 22], hemi: [0xcfe4fa, 0x86a070], hemiI: 1.0, grass: 0x7fb56b, path: 0xd8cdb8, road: 0x5b5d62, carpet: 0xd8cdb8, leaves: [0xf4b5c8, 0xf8cbd8, 0xf09db8, 0x9cc77a], ginkgo: [0x9cc77a, 0xa9d184, 0x8dbb6c], pine: 0x4f7f4d, mtn: 0x7f9aa6 },
  summer: { sky: [0x3f8fe0, 0xcfe6f8], fog: 0xd4e8f6, sun: 0xfffbea, sunI: 2.5, sunPos: [20, 46, 30], hemi: [0xcfe6ff, 0x7c9a66], hemiI: 1.0, grass: 0x6fae5c, path: 0xd3cbbb, road: 0x5a5c61, carpet: 0xd3cbbb, leaves: [0x4f9a4c, 0x63ab57, 0x3f8746, 0x76b862], ginkgo: [0x5fa64f, 0x70b55b, 0x4f9646], pine: 0x3f7446, mtn: 0x6f8f9c },
  night: { sky: [0x070a16, 0x2a2244], fog: 0x15131f, sun: 0x8fa3d8, sunI: 0.28, sunPos: [-20, 40, 20], hemi: [0x5a6390, 0x24222c], hemiI: 0.6, grass: 0x23301f, path: 0x3a3b44, road: 0x1f2026, carpet: 0x3a3b44, leaves: [0x2c3b2a, 0x34452f, 0x263424, 0x3a4a33], ginkgo: [0x4a4a2a, 0x54532e, 0x414126], pine: 0x22321f, mtn: 0x14141f, night: 1 },
  snownight: { sky: [0x0b0f1e, 0x3a3150], fog: 0x26243a, sun: 0xa9b8e6, sunI: 0.3, sunPos: [-20, 40, 20], hemi: [0x7f8ab8, 0x3c3a48], hemiI: 0.8, grass: 0x9aa3b8, path: 0x8c94aa, road: 0x4a4e5e, carpet: 0x8c94aa, leaves: [0x9aa3b8, 0xa6aec2, 0x8e97ad, 0xb0b8ca], ginkgo: [0x9aa3b8, 0xa6aec2, 0x8e97ad], pine: 0x8e97ad, mtn: 0x1c1c2a, night: 1, snow: 1, roof: 1, bare: 1 },
};

// 地点表：名字、可切换的时间、起始位置、活动范围，以及「别人留下的」示例痕迹
export const LOCATIONS = [
  { id: 'odori', name: ['大通公园 · 电视塔', '大通公園 · テレビ塔', 'Odori Park · TV Tower'], variants: ['autumn', 'winter', 'spring'], start: { x: 0, z: 6, yaw: 0, pitch: 0.06, variant: 'autumn' }, bounds: [-21, 21, -40, 14],
    presets: [
      { variant: 'winter', tram: -30, eye: [1.3, 1.62, -15.2], look: [0, 17.5, -46], focal: 32, aspect: [2, 3], who: 'A', year: 2025 },
      { variant: 'spring', tram: 1.5, eye: [-6.2, 1.55, -1.6], look: [0.6, 2.4, -9], focal: 30, aspect: [3, 2], who: 'B', year: 2025 },
      { variant: 'winter', tram: 40, eye: [0.4, 1.6, 2.6], look: [0, 10.5, -46], focal: 50, aspect: [3, 2], who: 'C', year: 2024 }] },
  { id: 'tokeidai', name: ['札幌市钟楼', '札幌市時計台', 'Sapporo Clock Tower'], variants: ['summer', 'winter'], start: { x: 5.2, z: 8.6, yaw: 0.36, pitch: 0.36, variant: 'summer' }, bounds: [-16, 16, 0.6, 20.6],
    presets: [
      { variant: 'winter', eye: [8.6, 1.92, 1.1], look: [0.2, 10.6, -4], focal: 24, aspect: [2, 3], who: 'D', year: 2024 },
      { variant: 'winter', eye: [0.3, 6.2, 19.2], look: [0, 8.6, -4], focal: 35, aspect: [3, 2], who: 'E', year: 2025 }] },
  { id: 'susukino', name: ['薄野十字路口', 'すすきの交差点', 'Susukino Crossing'], variants: ['night', 'snownight'], start: { x: 7.2, z: -5.2, yaw: 0.66, pitch: 0.2, variant: 'night' }, bounds: [-22, 22, -44, 20],
    presets: [
      { variant: 'snownight', tram: -4, eye: [6.9, 1.6, -6.2], look: [-7, 6.2, -22], focal: 28, aspect: [3, 2], who: 'F', year: 2025 },
      { variant: 'snownight', tram: 60, eye: [-9.4, 1.6, -4.2], look: [-12.5, 17, -24], focal: 35, aspect: [2, 3], who: 'G', year: 2024 }] },
  { id: 'ginkgo', name: ['北大银杏大道', '北大イチョウ並木', 'Hokudai Ginkgo Avenue'], variants: ['winter', 'autumn', 'summer'], start: { x: 5.7, z: 12, yaw: 0.05, pitch: 0.12, variant: 'winter' }, bounds: [-6.2, 6.2, -360, 16],
    presets: [
      { variant: 'autumn', eye: [5.8, 1.6, 9.5], look: [1.2, 5.2, -110], focal: 40, aspect: [3, 2], who: 'H', year: 2025 },
      { variant: 'autumn', eye: [5.9, 1.6, -22], look: [1.6, 8.0, -62], focal: 28, aspect: [2, 3], who: 'I', year: 2024 }] },
  // 实拍照片（Unsplash 许可，可修改与再发布）：只能原地转头取景，没有可走动的空间和示例痕迹
  { id: 'p-odori', photo: 'assets/photo-odori.jpg', credit: 'Photo: Tunafish / Unsplash', name: ['实拍 · 大通公园', '実写 · 大通公園', 'Photo · Odori Park'], variants: [],
    // 姿势虚影（位置与姿势为手工摆放的示意）：at = 脚在照片里的位置，h = 一人高占照片高度的比例，shot = 他拍下的范围
    ghosts: [{ pose: 'stand', at: [0.655, 0.835], h: 0.215, shot: [0.425, 0.06, 0.575, 0.60], who: 'A', year: 2025, season: 'winter', focal: 50, card: { w: 0.62, dx: 0.62, dy: 0.42 } },
             { pose: 'squat', flip: true, at: [0.385, 0.85], h: 0.2, shot: [0.20, 0.50, 0.50, 0.80], who: 'B', year: 2024, season: 'summer', focal: 28, card: { w: 0.95, dx: 0.75, dy: 0.62 } }], start: { x: 0, z: 0, yaw: 0, pitch: 0 }, bounds: [0, 0, 0, 0], presets: [] },
  { id: 'p-tokeidai', photo: 'assets/photo-tokeidai.jpg', credit: 'Photo: Da-shika / Unsplash', name: ['实拍 · 钟楼', '実写 · 時計台', 'Photo · Clock Tower'], variants: [], start: { x: 0, z: 0, yaw: 0, pitch: 0 }, bounds: [0, 0, 0, 0], presets: [] },
  { id: 'p-susukino', handTint: 0x9aa0b4, photo: 'assets/photo-susukino.jpg', credit: 'Photo: Chen Jack / Unsplash', name: ['实拍 · 薄野', '実写 · すすきの', 'Photo · Susukino'], variants: [], start: { x: 0, z: 0, yaw: 0, pitch: 0 }, bounds: [0, 0, 0, 0], presets: [] },
];
export const locationOf = (id) => LOCATIONS.find((l) => l.id === id) || LOCATIONS[0];

// ---------- 贴图 ----------
function canvasTex(w, h, draw) { const c = document.createElement('canvas'); c.width = w; c.height = h; draw(c.getContext('2d'), w, h); const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; return t; }
function facadeTextures(base, win, lit, rnd, litRate = 0.2) { // 返回 [外墙, 只含亮窗的发光图]
  const cells = []; for (let y = 10; y < 244; y += 22) for (let x = 10; x < 118; x += 20) cells.push([x, y, rnd() < litRate]);
  const map = canvasTex(128, 256, (g) => { g.fillStyle = base; g.fillRect(0, 0, 128, 256); for (const [x, y, on] of cells) { g.fillStyle = on ? lit : win; g.fillRect(x, y, 12, 14); } });
  const em = canvasTex(128, 256, (g) => { g.fillStyle = '#000'; g.fillRect(0, 0, 128, 256); for (const [x, y] of cells) { g.fillStyle = rnd() < 0.55 ? lit : '#151515'; g.fillRect(x, y, 12, 14); } });
  for (const t of [map, em]) t.wrapS = t.wrapT = THREE.RepeatWrapping;
  return [map, em];
}
const digitalTex = (text) => canvasTex(256, 96, (g) => { g.fillStyle = '#1a1c1f'; g.fillRect(0, 0, 256, 96); g.fillStyle = '#ff8a2a'; g.font = '700 70px ui-monospace, Menlo, monospace'; g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillText(text, 128, 52); });
const dialTex = (hour, min) => canvasTex(256, 256, (g) => {
  g.fillStyle = '#f7f4ea'; g.beginPath(); g.arc(128, 128, 122, 0, 7); g.fill(); g.strokeStyle = '#22252a'; g.lineWidth = 8; g.stroke();
  for (let i = 0; i < 12; i++) { const a = i * Math.PI / 6; g.lineWidth = i % 3 ? 4 : 9; g.beginPath(); g.moveTo(128 + Math.sin(a) * 96, 128 - Math.cos(a) * 96); g.lineTo(128 + Math.sin(a) * 112, 128 - Math.cos(a) * 112); g.stroke(); }
  const hand = (a, l, w) => { g.lineWidth = w; g.lineCap = 'round'; g.beginPath(); g.moveTo(128, 128); g.lineTo(128 + Math.sin(a) * l, 128 - Math.cos(a) * l); g.stroke(); };
  hand((hour % 12 + min / 60) * Math.PI / 6, 58, 11); hand(min * Math.PI / 30, 90, 7);
});
function signTex(text, bg, fg, tall) { // 虚构的招牌文字，不对应任何真实店铺或品牌
  return canvasTex(tall ? 96 : 256, tall ? 320 : 112, (g, w, h) => {
    g.fillStyle = bg; g.fillRect(0, 0, w, h); g.strokeStyle = fg; g.lineWidth = 5; g.strokeRect(6, 6, w - 12, h - 12); g.fillStyle = fg; g.textAlign = 'center'; g.textBaseline = 'middle';
    const font = (px) => `800 ${px}px ui-sans-serif, system-ui, "Hiragino Sans", "Noto Sans CJK JP", "PingFang SC", sans-serif`;
    if (tall) { const ch = [...text], px = Math.min(62, (h - 30) / ch.length); g.font = font(px); ch.forEach((c, i) => g.fillText(c, w / 2, 22 + px * (i + 0.5) * ((h - 40) / (px * ch.length)))); }
    else { let px = 68; g.font = font(px); while (g.measureText(text).width > w - 30 && px > 20) { px -= 4; g.font = font(px); } g.fillText(text, w / 2, h / 2 + 3); }
  });
}
function gable(w, h, d) { const s = new THREE.Shape(); s.moveTo(-w / 2, 0); s.lineTo(w / 2, 0); s.lineTo(0, h); s.closePath(); const g = new THREE.ExtrudeGeometry(s, { depth: d, bevelEnabled: false }); g.translate(0, 0, -d / 2); return g; }
const lam = (color, o = {}) => new THREE.MeshLambertMaterial({ color, flatShading: true, ...o });
const basic = (color, o = {}) => new THREE.MeshBasicMaterial({ color, ...o });

// ---------- 共用的搭建工具 ----------
function makeKit(seedInit) {
  const root = new THREE.Group(); let seed = seedInit; const rnd = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
  const M = { grass: lam(0), path: lam(0), road: lam(0), carpet: lam(0), trunk: lam(0x5a4636), pine: lam(0), leaves: [lam(0), lam(0), lam(0), lam(0)], ginkgo: [lam(0), lam(0), lam(0)], roofSnow: lam(0xf6f8fa), rail: lam(0x2c2d30), iron: lam(0x33363a), wood: lam(0x8a6a4a), stone: lam(0xc4c0b8), glow: basic(0xfff1c9), white: lam(0xf2efe8), dark: lam(0x2a2c30) };
  const K = { root, rnd, M, facadeMats: [], roofs: [], foliage: [], branches: [], nightOnly: [], dayOnly: [], lights: [], hooks: [], noRay: new Set() };
  const add = K.add = (geo, m, x, y, z, parent = root) => { const o = new THREE.Mesh(geo, m); o.position.set(x, y, z); parent.add(o); return o; };
  K.flat = (m, w, d, x, y, z) => { const o = add(new THREE.PlaneGeometry(w, d), m, x, y, z); o.rotation.x = -Math.PI / 2; return o; };

  const skyMat = new THREE.ShaderMaterial({ side: THREE.BackSide, depthWrite: false, fog: false, uniforms: { top: { value: new THREE.Color() }, bot: { value: new THREE.Color() } },
    vertexShader: 'varying vec3 p; void main(){ p = position; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.); }',
    fragmentShader: 'varying vec3 p; uniform vec3 top, bot; void main(){ float h = clamp(normalize(p).y * 1.6 + .08, 0., 1.); gl_FragColor = vec4(mix(bot, top, pow(h, .7)), 1.);\n#include <colorspace_fragment>\n}' });
  K.noRay.add(add(new THREE.SphereGeometry(480, 24, 12), skyMat, 0, 0, 0));
  K.mtn = lam(0x7d8b9c);
  K.mountains = (z = -250) => { for (let i = 0; i < 9; i++) add(new THREE.ConeGeometry(60 + rnd() * 50, 38 + rnd() * 34, 5), K.mtn, -260 + i * 62 + rnd() * 30, 14, z - rnd() * 40).rotation.y = rnd() * 3; };

  const FAC = [['#b9b2a6', '#55606b', '#ffd98a'], ['#8e98a3', '#3d4650', '#ffe2a0'], ['#c9bfb0', '#6a6f78', '#ffd27a'], ['#9aa08f', '#4a5258', '#ffe9b0'], ['#d6d0c6', '#5d6670', '#ffd98a'], ['#7f8791', '#39414b', '#fff0c0']].map((a) => facadeTextures(a[0], a[1], a[2], rnd));
  let fi = 0;
  K.building = (x, z, w, d, h, snowRoof = true) => { // w 沿 x，d 沿 z
    const [map, em] = FAC[fi++ % FAC.length].map((t) => { const c = t.clone(); c.repeat.set(Math.max(1, Math.round(Math.max(w, d) / 4)), Math.max(1, Math.round(h / 9))); c.needsUpdate = true; return c; });
    const m = new THREE.MeshLambertMaterial({ map, emissive: 0xffffff, emissiveMap: em, emissiveIntensity: 0 }); K.facadeMats.push(m);
    const b = add(new THREE.BoxGeometry(w, h, d), m, x, h / 2, z);
    if (snowRoof) K.roofs.push(add(new THREE.BoxGeometry(w + 0.3, 0.35, d + 0.3), M.roofSnow, x, h + 0.17, z));
    return b;
  };
  K.tree = (x, z, s, kind = 'leaf') => {
    add(new THREE.CylinderGeometry(0.1 * s, 0.16 * s, 2.2 * s, 5), M.trunk, x, 1.1 * s, z);
    if (kind === 'pine') { for (let k = 0; k < 3; k++) add(new THREE.ConeGeometry((1.5 - k * 0.38) * s, 1.9 * s, 6), M.pine, x, (2.2 + k * 1.15) * s, z).rotation.y = rnd() * 3; return; }
    if (kind === 'ginkgo') { // 高而窄的树形；冬天只留枝干
      add(new THREE.CylinderGeometry(0.07 * s, 0.13 * s, 5.2 * s, 5), M.trunk, x, 4.6 * s, z);
      for (let k = 0; k < 4; k++) { const m = M.ginkgo[Math.floor(rnd() * 3)], f = add(new THREE.IcosahedronGeometry((1.75 - k * 0.3) * s, 0), m, x + (rnd() - 0.5) * 0.5 * s, (3.0 + k * 1.55) * s, z + (rnd() - 0.5) * 0.5 * s); f.rotation.set(rnd() * 3, rnd() * 3, 0); f.scale.y = 1.15; K.foliage.push(f); }
      for (let k = 0; k < 6; k++) { const b = add(new THREE.CylinderGeometry(0.015 * s, 0.05 * s, 2.6 * s, 4), M.trunk, x, (3.2 + k * 0.75) * s, z); const a = k * 2.4 + rnd(); b.rotation.set(Math.cos(a) * 0.75, 0, Math.sin(a) * 0.75); b.position.x += Math.sin(a) * -0.75 * s; b.position.z += Math.cos(a) * 0.75 * s; K.branches.push(b); }
      return;
    }
    const m = M.leaves[Math.floor(rnd() * 4)], c = add(new THREE.IcosahedronGeometry(1.5 * s, 0), m, x, 3.2 * s, z); c.rotation.set(rnd() * 3, rnd() * 3, 0);
    add(new THREE.IcosahedronGeometry(1.0 * s, 0), m, x + 0.8 * s, 2.6 * s, z + 0.3 * s).rotation.set(rnd() * 3, rnd() * 3, 0);
  };
  K.lamp = (x, z, h = 3.6, light = false) => { add(new THREE.CylinderGeometry(0.05, 0.07, h, 6), M.iron, x, h / 2, z); add(new THREE.SphereGeometry(0.2, 8, 6), M.glow, x, h + 0.1, z); if (light) { const p = new THREE.PointLight(0xffd9a0, 0, 26, 1.6); p.position.set(x, h, z); root.add(p); K.lights.push(p); } };
  K.bench = (x, z, r) => { const b = new THREE.Group(); b.position.set(x, 0, z); b.rotation.y = r * Math.PI / 2; root.add(b); add(new THREE.BoxGeometry(1.7, 0.08, 0.5), M.wood, 0, 0.48, 0, b); add(new THREE.BoxGeometry(1.7, 0.5, 0.07), M.wood, 0, 0.8, -0.24, b); for (const lx of [-0.7, 0.7]) add(new THREE.BoxGeometry(0.07, 0.48, 0.45), M.iron, lx, 0.24, 0, b); };
  K.tram = (z, len = 240) => { // 沿 x 方向行驶的路面电车，连同轨道与架线
    const tram = new THREE.Group(); tram.position.set(-14, 0, z); root.add(tram);
    const cream = lam(0xe9e2cf), green = lam(0x2f6b4f), glass = lam(0x9fc4d6, { emissive: 0xffe6b0, emissiveIntensity: 0 }), dark = M.dark; K.tramGlass = glass;
    add(new THREE.BoxGeometry(9.4, 1.5, 2.3), green, 0, 1.15, 0, tram); add(new THREE.BoxGeometry(9.4, 1.25, 2.3), cream, 0, 2.5, 0, tram); add(new THREE.BoxGeometry(9.0, 0.22, 2.1), dark, 0, 3.22, 0, tram);
    for (let k = -3; k <= 3; k++) for (const sz of [-1, 1]) add(new THREE.BoxGeometry(0.95, 0.8, 0.05), glass, k * 1.25, 2.5, sz * 1.16, tram);
    for (const sx of [-1, 1]) { add(new THREE.BoxGeometry(0.05, 0.85, 1.7), glass, sx * 4.71, 2.5, 0, tram); add(new THREE.SphereGeometry(0.13, 8, 6), M.glow, sx * 4.72, 1.2, 0.6, tram); add(new THREE.BoxGeometry(2.4, 0.5, 2.0), dark, sx * 2.9, 0.3, 0, tram); }
    add(new THREE.BoxGeometry(0.06, 1.3, 0.06), dark, 0.6, 3.9, 0, tram).rotation.z = 0.5; add(new THREE.BoxGeometry(0.06, 0.06, 1.5), dark, 0.28, 4.48, 0, tram);
    for (const dz of [0.7, -0.7]) add(new THREE.BoxGeometry(len, 0.05, 0.09), M.rail, 0, 0.05, z + dz);
    add(new THREE.BoxGeometry(len, 0.03, 0.03), dark, 0, 4.52, z);
    return tram;
  };
  // 雪
  const N = 1600, pos = new Float32Array(N * 3); for (let i = 0; i < N; i++) { pos[i * 3] = (rnd() - 0.5) * 70; pos[i * 3 + 1] = rnd() * 22; pos[i * 3 + 2] = (rnd() - 0.5) * 70; }
  const snowGeo = new THREE.BufferGeometry(); snowGeo.setAttribute('position', new THREE.BufferAttribute(pos, 3));
  const snow = new THREE.Points(snowGeo, new THREE.PointsMaterial({ color: 0xffffff, size: 0.11, transparent: true, opacity: 0.9, depthWrite: false })); snow.frustumCulled = false; root.add(snow); K.noRay.add(snow);

  const hemi = new THREE.HemisphereLight(0xffffff, 0x888888, 1), sun = new THREE.DirectionalLight(0xffffff, 2);
  sun.castShadow = true; sun.shadow.mapSize.set(2048, 2048); sun.shadow.bias = -0.0005; sun.shadow.normalBias = 0.06;
  Object.assign(sun.shadow.camera, { left: -60, right: 60, top: 60, bottom: -60, near: 1, far: 220 }); sun.shadow.camera.updateProjectionMatrix(); root.add(hemi, sun, sun.target);
  const fog = new THREE.Fog(0xffffff, 60, 330);

  K.finish = (loc, extra = {}) => {
    root.traverse((o) => { if (o.isMesh && o.material.isMeshLambertMaterial && !o.material.transparent) { o.castShadow = true; o.receiveShadow = true; } });
    const solids = []; root.traverse((o) => { if (o.isMesh && !K.noRay.has(o)) solids.push(o); });
    const ray = new THREE.Raycaster(); ray.far = 400;
    const api = {
      root, fog, loc, season: null, tram: K.tramObj || null, tramMode: 'run', groundAt: extra.groundAt || (() => 0),
      setSeason(name) {
        const s = PAL[name]; api.season = name; api.night = !!s.night;
        skyMat.uniforms.top.value.setHex(s.sky[0]); skyMat.uniforms.bot.value.setHex(s.sky[1]); fog.color.setHex(s.fog); fog.near = s.night ? 30 : 60; fog.far = s.night ? 220 : 330;
        sun.color.setHex(s.sun); sun.intensity = s.sunI; hemi.color.setHex(s.hemi[0]); hemi.groundColor.setHex(s.hemi[1]); hemi.intensity = s.hemiI; api.sunDir = new THREE.Vector3(...s.sunPos);
        M.grass.color.setHex(s.grass); M.path.color.setHex(s.path); M.road.color.setHex(s.road); M.carpet.color.setHex(s.carpet); M.pine.color.setHex(s.pine); K.mtn.color.setHex(s.mtn);
        M.leaves.forEach((m, i) => m.color.setHex(s.leaves[i])); M.ginkgo.forEach((m, i) => m.color.setHex(s.ginkgo[i]));
        K.roofs.forEach((r) => (r.visible = !!s.roof)); snow.visible = !!s.snow;
        K.foliage.forEach((f) => (f.visible = !s.bare)); K.branches.forEach((b) => (b.visible = !!s.bare));
        K.facadeMats.forEach((m) => (m.emissiveIntensity = s.night ? 0.95 : 0)); if (K.tramGlass) K.tramGlass.emissiveIntensity = s.night ? 1.1 : 0;
        K.nightOnly.forEach((o) => (o.visible = !!s.night)); K.dayOnly.forEach((o) => (o.visible = !s.night)); K.lights.forEach((l) => (l.intensity = s.night ? 46 : 0));
        M.glow.color.setHex(s.night ? 0xfff1c9 : 0xf3eee0);
        K.hooks.forEach((h) => h(name, s));
      },
      update(t, dt, eye) {
        if (api.tram && api.tramMode === 'run') { const p = (t * 0.035) % 2; api.tram.position.x = -60 + 120 * (p < 1 ? p : 2 - p); }
        if (eye) { sun.target.position.set(eye.x, 0, eye.z); sun.position.copy(sun.target.position).add(api.sunDir); snow.position.set(eye.x, 0, eye.z); } // 阴影与雪跟着人走
        if (snow.visible) { const a = snowGeo.attributes.position; for (let i = 0; i < N; i++) { let y = a.getY(i) - dt * (1.1 + (i % 5) * 0.2); if (y < 0) y += 22; a.setY(i, y); a.setX(i, a.getX(i) + Math.sin(t + i) * dt * 0.25); } a.needsUpdate = true; }
        extra.update && extra.update(t, dt);
      },
      distanceAlong(origin, dir) { ray.set(origin, dir); const hit = ray.intersectObjects(solids, false)[0]; return hit ? hit.distance : null; },
    };
    api.setSeason(loc.start.variant); api.update(0, 0, new THREE.Vector3(loc.start.x, 0, loc.start.z));
    return api;
  };
  return K;
}

// ---------- 大通公园 · 电视塔 ----------
function buildOdori(loc) {
  const K = makeKit(7), { add, M, rnd } = K;
  K.mountains(); K.flat(M.grass, 700, 700, 0, 0, 0); K.flat(M.path, 7, 70, 0, 0.01, -18); K.flat(M.road, 240, 9, 0, 0.02, -9);
  for (const x of [-15, 15]) K.flat(M.road, 9, 110, x, 0.015, -20);
  const tower = new THREE.Group(); tower.position.set(0, 0, -46); K.root.add(tower);
  const red = lam(0xc8372d), deck = lam(0x3f5a55);
  for (const [sx, sz] of [[-1, -1], [1, -1], [1, 1], [-1, 1]]) { const leg = add(new THREE.CylinderGeometry(0.28, 0.5, 21, 5), red, sx * 3.1, 10, sz * 3.1, tower); leg.rotation.z = -sx * 0.105; leg.rotation.x = sz * 0.105; }
  for (const y of [4, 9, 14]) { const s = 8.2 - y * 0.2; add(new THREE.BoxGeometry(s, 0.28, 0.28), red, 0, y, s / 2, tower); add(new THREE.BoxGeometry(s, 0.28, 0.28), red, 0, y, -s / 2, tower); add(new THREE.BoxGeometry(0.28, 0.28, s), red, s / 2, y, 0, tower); add(new THREE.BoxGeometry(0.28, 0.28, s), red, -s / 2, y, 0, tower); }
  add(new THREE.BoxGeometry(5.6, 3.2, 5.6), deck, 0, 21.5, 0, tower); add(new THREE.BoxGeometry(6.2, 0.3, 6.2), M.white, 0, 19.8, 0, tower);
  const clock = add(new THREE.PlaneGeometry(4.4, 1.65), basic(0xffffff, { map: digitalTex('16:42') }), 0, 21.6, 2.82, tower);
  add(new THREE.CylinderGeometry(0.5, 2.0, 12, 4), red, 0, 29, 0, tower).rotation.y = Math.PI / 4; add(new THREE.CylinderGeometry(0.12, 0.3, 9, 5), M.white, 0, 39.5, 0, tower);
  for (const side of [-1, 1]) for (let i = 0; i < 9; i++) { const w = 9 + rnd() * 5, h = 10 + rnd() * 20, d = 10 + rnd() * 4; K.building(side * (24 + d / 2), 2 - i * 12.5, d, w, h); }
  for (let i = 0; i < 12; i++) for (const side of [-1, 1]) { const z = 3 - i * 4.4; if (Math.abs(z + 9) < 5.5) continue; K.tree(side * (5.4 + rnd() * 0.8), z, 0.95 + rnd() * 0.5, i % 4 === 3 ? 'pine' : 'leaf'); K.tree(side * (9.6 + rnd() * 1.2), z - 2, 1 + rnd() * 0.6, i % 3 === 0 ? 'pine' : 'leaf'); }
  const water = new THREE.MeshLambertMaterial({ color: 0x8fc3dd, transparent: true, opacity: 0.85 });
  add(new THREE.CylinderGeometry(2.6, 2.8, 0.5, 14), M.stone, 0, 0.25, -24); const pool = add(new THREE.CylinderGeometry(2.3, 2.3, 0.1, 14), water, 0, 0.52, -24);
  add(new THREE.CylinderGeometry(0.25, 0.4, 1.6, 8), M.stone, 0, 1.0, -24); add(new THREE.CylinderGeometry(0.9, 0.3, 0.25, 10), M.stone, 0, 1.9, -24);
  const jets = []; for (let k = 0; k < 6; k++) { const j = add(new THREE.CylinderGeometry(0.03, 0.06, 1.5, 4), water, Math.cos(k) * 0.5, 2.6, -24 + Math.sin(k) * 0.5); j.rotation.set(Math.sin(k) * 0.35, 0, -Math.cos(k) * 0.35); jets.push(j); }
  for (const [x, z, r] of [[-2.9, -2, 1], [2.9, -15, -1], [-2.9, -30, 1], [2.9, -33, -1]]) K.bench(x, z, r);
  for (let i = 0; i < 6; i++) for (const side of [-1, 1]) K.lamp(side * 3.9, -i * 7.5);
  K.tramObj = K.tram(-9);
  for (let x = -100; x <= 100; x += 25) { add(new THREE.CylinderGeometry(0.08, 0.1, 5.2, 6), M.iron, x, 2.6, -13.8); add(new THREE.BoxGeometry(0.06, 0.06, 5), M.iron, x, 4.9, -11.4); }
  K.hooks.push((name) => { pool.visible = name !== 'winter'; jets.forEach((j) => (j.visible = name !== 'winter')); clock.material.map = digitalTex(name === 'winter' ? '08:15' : name === 'spring' ? '11:30' : '16:42'); });
  return K.finish(loc, { update: (t) => jets.forEach((j, k) => (j.scale.y = 0.85 + Math.sin(t * 5 + k) * 0.15)) });
}

// ---------- 札幌市钟楼：被写字楼围住，好机位只有两处（右前角的拍照台、对面二楼露台） ----------
function buildTokeidai(loc) {
  const K = makeKit(11), { add, M, rnd } = K;
  K.flat(M.path, 700, 700, 0, 0, 0); K.flat(M.grass, 30, 27, 0, 0.02, -12.5); K.flat(M.road, 240, 12, 0, 0.02, 11); K.flat(M.road, 10, 120, -22, 0.02, -20); K.flat(M.road, 10, 120, 22, 0.02, -20);
  for (let x = -100; x <= 100; x += 6) K.flat(M.white, 2.6, 0.16, x, 0.03, 11);
  const wall = lam(0xf1ecd9), roofR = lam(0xa93a2e), frame = lam(0x41594c), trim = lam(0xfbf8ee);
  add(new THREE.BoxGeometry(13, 7, 18), wall, 0, 3.5, -13); // 演武场主体
  const roof = add(gable(14.2, 4.2, 19.2), roofR, 0, 7, -13); K.roofSnowTk = add(gable(14.4, 4.3, 19.4), M.roofSnow, 0, 7.12, -13); K.roofSnowTk.scale.set(1, 1, 1);
  for (const sx of [-1, 1]) for (let k = 0; k < 5; k++) for (const y of [2.0, 5.0]) add(new THREE.BoxGeometry(0.08, 1.7, 1.1), frame, sx * 6.52, y, -6 - k * 3.4);
  for (const x of [-4.6, -2.9, 2.9, 4.6]) for (const y of [2.0, 5.0]) add(new THREE.BoxGeometry(1.0, 1.7, 0.08), frame, x, y, -3.98);
  add(new THREE.BoxGeometry(4.6, 14.2, 4.6), wall, 0, 7.1, -3.2); // 钟塔
  for (const y of [7.2, 10.2, 14.2]) add(new THREE.BoxGeometry(5.1, 0.3, 5.1), trim, 0, y, -3.2);
  const dials = []; for (const [dx, dz, ry] of [[0, 2.33, 0], [0, -2.33, Math.PI], [2.33, 0, Math.PI / 2], [-2.33, 0, -Math.PI / 2]]) { const d = add(new THREE.CircleGeometry(1.45, 28), basic(0xffffff, { map: dialTex(10, 10) }), dx, 12.2, -3.2 + dz); d.rotation.y = ry; dials.push(d); }
  add(new THREE.BoxGeometry(1.2, 2.0, 0.08), frame, 0, 8.6, -0.88);
  const cap = add(new THREE.ConeGeometry(3.7, 3.4, 4), roofR, 0, 16.05, -3.2); cap.rotation.y = Math.PI / 4; const capSnow = add(new THREE.ConeGeometry(3.8, 3.5, 4), M.roofSnow, 0, 16.14, -3.2); capSnow.rotation.y = Math.PI / 4;
  add(new THREE.CylinderGeometry(0.05, 0.09, 1.8, 5), M.iron, 0, 18.6, -3.2); add(new THREE.OctahedronGeometry(0.28), lam(0xd9b34a), 0, 19.5, -3.2);
  add(new THREE.BoxGeometry(3.4, 3.1, 1.6), wall, 0, 1.55, -0.3); add(gable(3.9, 1.3, 2.0), roofR, 0, 3.1, -0.3); add(new THREE.BoxGeometry(1.5, 2.3, 0.08), frame, 0, 1.2, 0.52); // 门廊
  for (let x = -14; x <= 14; x += 0.9) { if (Math.abs(x) < 2.2) continue; add(new THREE.BoxGeometry(0.1, 0.8, 0.1), trim, x, 0.4, 1.4); } add(new THREE.BoxGeometry(11.6, 0.08, 0.08), trim, -8.2, 0.7, 1.4); add(new THREE.BoxGeometry(11.6, 0.08, 0.08), trim, 8.2, 0.7, 1.4);
  for (const [x, z, s] of [[-10.5, -3, 1.5], [10.8, -8, 1.7], [-11, -15, 1.6], [11, -19, 1.4], [-9.5, -23, 1.3], [-12.5, 3.4, 1.0], [13, 3.4, 1.1]]) K.tree(x, z, s, 'leaf');
  add(new THREE.BoxGeometry(2.0, 0.3, 1.6), M.wood, 8.6, 0.15, 1.1); add(new THREE.BoxGeometry(1.0, 0.15, 0.6), M.wood, 8.6, 0.08, 2.2); // 拍照台
  add(new THREE.BoxGeometry(0.08, 1.1, 0.08), M.wood, 9.7, 0.55, 0.4); add(new THREE.BoxGeometry(0.7, 0.45, 0.05), trim, 9.7, 1.2, 0.4);
  // 四周的写字楼
  K.building(0, -42, 40, 16, 52); K.building(-36, -14, 16, 40, 44); K.building(36, -16, 16, 44, 58); K.building(-34, 34, 22, 20, 36); K.building(36, 32, 22, 18, 30);
  const opp = K.building(0, 29, 26, 16, 34); // 对面的大楼与二楼露台
  add(new THREE.BoxGeometry(19, 0.4, 4.2), M.stone, 0, 4.4, 19.2); for (const x of [-9, -3, 3, 9]) add(new THREE.BoxGeometry(0.4, 4.2, 0.4), M.stone, x, 2.1, 17.5);
  add(new THREE.BoxGeometry(19, 0.07, 0.07), M.iron, 0, 5.7, 17.2); for (let x = -9.4; x <= 9.4; x += 1.34) add(new THREE.BoxGeometry(0.06, 1.1, 0.06), M.iron, x, 5.15, 17.2);
  for (let k = 0; k < 8; k++) add(new THREE.BoxGeometry(1.6, 0.28, 0.5), M.stone, 10.6, 0.3 + k * 0.56, 17.6 + k * 0.42);
  for (const x of [-13, -6.5, 6.5, 13]) K.lamp(x, 4.4, 4.2); for (const x of [-16, 16]) K.tree(x, 17.6, 1.2, 'leaf');
  K.hooks.push((name, s) => { K.roofSnowTk.visible = capSnow.visible = !!s.roof; const tm = name === 'winter' ? [15, 40] : [10, 10]; dials.forEach((d) => (d.material.map = dialTex(...tm))); });
  return K.finish(loc, { groundAt: (x, z) => (z > 17.1 && z < 21.2 && Math.abs(x) < 9.6 ? 4.6 : Math.abs(x - 8.6) < 1.0 && Math.abs(z - 1.1) < 0.8 ? 0.3 : 0) });
}

// ---------- 薄野十字路口：夜、霓虹、路面电车 ----------
function buildSusukino(loc) {
  const K = makeKit(23), { add, M, rnd } = K, CZ = -14;
  K.flat(M.road, 700, 700, 0, 0, 0);
  for (const [sx, sz] of [[-1, 1], [1, 1], [-1, -1], [1, -1]]) add(new THREE.BoxGeometry(60, 0.16, 60), M.path, sx * 37.5, 0.08, CZ + sz * 38.5); // 四角的人行道
  for (const s of [-1, 1]) { for (let k = -3; k <= 3; k++) { K.flat(M.white, 0.5, 3.2, k * 1.9, 0.03, CZ + s * 6.4); K.flat(M.white, 3.2, 0.5, s * 5.6, 0.03, CZ + k * 1.9 * 0.9); } }
  for (let z = 50; z > -130; z -= 7) { if (Math.abs(z - CZ) < 11) continue; K.flat(M.white, 0.14, 3, 0, 0.03, z); }
  K.tramObj = K.tram(CZ);
  const TXT = ['ラーメン', '酒場', 'カラオケ', 'BAR 北', '珈琲', 'すし', '24H', '焼鳥', 'SAPPORO NIGHT', 'ビリヤード', '居酒屋', 'ジンギスカン', 'ゲーム', 'ホテル', 'スナック', 'LIVE'];
  const COL = [['#e8372f', '#fff6e0'], ['#0f6fd6', '#ffffff'], ['#ffd21f', '#1a1a1a'], ['#12a35a', '#ffffff'], ['#f06aa5', '#ffffff'], ['#14161b', '#ffd21f'], ['#ff7a1a', '#1a1a1a'], ['#7d3fe0', '#ffffff'], ['#f4f1e8', '#d6242b'], ['#0fb3c4', '#10202a']];
  let si = 3;
  const sign = (x, y, z, w, h, ry) => { const c = COL[si % COL.length], tall = h > w * 1.6, m = basic(0xffffff, { map: signTex(TXT[si++ % TXT.length], c[0], c[1], tall) }); const p = add(new THREE.PlaneGeometry(w, h), m, x, y, z); p.rotation.y = ry; K.noRay.add(p); return p; };
  // 在一面墙上铺招牌：face = 'z+'（朝南）| 'x+'（朝东）| 'x-'（朝西）
  const wallSigns = (face, fixed, a0, a1, y0, y1) => {
    let a = a0 + 0.6; while (a < a1 - 1.4) {
      const tall = rnd() < 0.42, w = tall ? 1.5 + rnd() * 0.6 : Math.min(a1 - a - 0.6, 3.4 + rnd() * 3.2); let y = y0;
      while (y < y1 - 1.2) { const h = tall ? Math.min(y1 - y, 5 + rnd() * 5) : 1.5 + rnd() * 1.6, c = a + w / 2; if (face === 'z+') sign(c, y + h / 2, fixed + 0.07, w, h, 0); else if (face === 'x+') sign(fixed + 0.07, y + h / 2, c, w, h, Math.PI / 2); else sign(fixed - 0.07, y + h / 2, c, w, h, -Math.PI / 2); y += h + 0.35; if (rnd() < 0.18) y += 2.5; }
      a += w + 0.4;
    }
  };
  // 路口四角
  K.building(-19.5, CZ - 20, 21, 20, 36); wallSigns('z+', CZ - 10, -30, -9, 3.6, 34); wallSigns('x+', -9, CZ - 30, CZ - 10, 3.6, 34);
  K.building(19.5, CZ - 20, 21, 20, 27); wallSigns('z+', CZ - 10, 9, 30, 3.6, 25.5); wallSigns('x-', 9, CZ - 30, CZ - 10, 3.6, 25.5);
  K.building(-20, CZ + 21, 22, 20, 23); wallSigns('x+', -9, CZ + 11, CZ + 31, 3.6, 21);
  K.building(21, CZ + 22, 22, 22, 20); wallSigns('x-', 10, CZ + 11, CZ + 33, 3.6, 18);
  // 向北延伸的霓虹街
  for (let i = 0; i < 6; i++) for (const side of [-1, 1]) { const h = 16 + rnd() * 22, z0 = CZ - 32 - i * 17; K.building(side * 18.5, z0 - 8, 19, 16, h); wallSigns(side < 0 ? 'x+' : 'x-', side * 9, z0 - 16, z0, 3.6, Math.min(h - 1, 26)); }
  for (let i = 0; i < 3; i++) for (const side of [-1, 1]) K.building(side * (44 + i * 22), CZ - 22 - rnd() * 6, 20, 18, 14 + rnd() * 16);
  // 大屏（抽象色块，不是任何真实广告）
  const screen = add(new THREE.PlaneGeometry(9.5, 5.4), basic(0xffffff, { map: canvasTex(256, 144, (g) => { const gr = g.createLinearGradient(0, 0, 256, 144); gr.addColorStop(0, '#1b2a6b'); gr.addColorStop(0.5, '#e8437a'); gr.addColorStop(1, '#ffb23f'); g.fillStyle = gr; g.fillRect(0, 0, 256, 144); g.fillStyle = 'rgba(255,255,255,.9)'; g.beginPath(); g.arc(196, 54, 26, 0, 7); g.fill(); g.fillStyle = 'rgba(20,22,27,.55)'; g.beginPath(); g.moveTo(0, 144); g.lineTo(70, 82); g.lineTo(120, 118); g.lineTo(180, 70); g.lineTo(256, 126); g.lineTo(256, 144); g.fill(); }) }), -19.5, 27.5, CZ - 9.9);
  K.noRay.add(screen);
  // 信号灯、路灯、车
  for (const [sx, sz] of [[-1, 1], [1, 1], [-1, -1], [1, -1]]) { const x = sx * 8.2, z = CZ + sz * 9.2; add(new THREE.CylinderGeometry(0.09, 0.11, 6, 6), M.iron, x, 3, z); add(new THREE.BoxGeometry(0.1, 0.1, 5.4), M.iron, x, 5.9, z - sz * 2.7); const box = add(new THREE.BoxGeometry(0.4, 0.4, 1.3), M.dark, x, 5.5, z - sz * 4.6); for (const [k, c] of [[-0.42, 0x34d17a], [0, 0x4a3a12], [0.42, 0x4a1512]]) add(new THREE.SphereGeometry(0.13, 8, 6), basic(c), x - sx * 0.22, 5.5, z - sz * 4.6 + k); K.lamp(sx * 13.5, CZ + sz * 9.6, 5.2, true); }
  for (let i = 1; i < 6; i++) for (const side of [-1, 1]) K.lamp(side * 8.4, CZ - 14 - i * 16, 5.2);
  const cars = [];
  for (let i = 0; i < 5; i++) { const c = new THREE.Group(), dir = i % 2 ? 1 : -1; add(new THREE.BoxGeometry(1.8, 0.7, 4.2), lam([0xdadde2, 0x2a2c30, 0xb23a2e, 0xf0d24a, 0x2f4f8a][i]), 0, 0.65, 0, c); add(new THREE.BoxGeometry(1.6, 0.6, 2.2), M.dark, 0, 1.25, -0.1, c);
    for (const sx of [-0.6, 0.6]) { add(new THREE.SphereGeometry(0.12, 6, 5), basic(0xfff4d0), sx, 0.7, -dir * -2.1, c); add(new THREE.SphereGeometry(0.1, 6, 5), basic(0xff3b30), sx, 0.75, dir * -2.1, c); }
    c.position.set(dir * -2.4 + (i > 2 ? dir * -2.6 : 0), 0, 0); c.userData = { dir, off: i * 47, sp: 5 + i * 0.8 }; K.root.add(c); cars.push(c); }
  return K.finish(loc, { update: (t) => cars.forEach((c) => { c.position.z = (((t * c.userData.sp + c.userData.off) % 170) - 85) * c.userData.dir; }) });
}

// ---------- 北大银杏大道：约 380 m，两侧共 70 棵 ----------
function buildGinkgo(loc) {
  const K = makeKit(31), { add, M, rnd } = K;
  K.mountains(-420); K.flat(M.grass, 700, 900, 0, 0, -150); K.flat(M.road, 6.6, 420, 0, 0.02, -170); for (const s of [-1, 1]) { K.flat(M.carpet, 3.2, 420, s * 4.9, 0.03, -170); add(new THREE.BoxGeometry(0.16, 0.14, 420), M.stone, s * 3.3, 0.07, -170); }
  for (let i = 0; i < 35; i++) for (const s of [-1, 1]) K.tree(s * (4.5 + (rnd() - 0.5) * 0.3), 6 - i * 10.9 + (rnd() - 0.5) * 0.8, 1.25 + rnd() * 0.35, 'ginkgo');
  for (let i = 0; i < 9; i++) for (const s of [-1, 1]) { const z = -6 - i * 44 - rnd() * 10, w = 18 + rnd() * 14; K.building(s * (16 + w / 2 + rnd() * 6), z, w, 16 + rnd() * 10, 9 + rnd() * 8); if (i % 2) K.tree(s * (9 + rnd() * 3), z + 14, 1.3 + rnd() * 0.5, 'pine'); }
  K.building(0, -392, 46, 14, 16); add(new THREE.BoxGeometry(8, 22, 8), M.white, 0, 11, -392);
  for (let i = 0; i < 12; i++) K.lamp((i % 2 ? 1 : -1) * 3.0, -8 - i * 31, 4.2);
  for (const [x, z] of [[-5.6, -4], [5.6, -40], [-5.6, -92]]) K.bench(x, z, x < 0 ? 1 : -1);
  return K.finish(loc);
}

const BUILDERS = { odori: buildOdori, tokeidai: buildTokeidai, susukino: buildSusukino, ginkgo: buildGinkgo };
// ---------- 实拍照片：一张铺满视野的平面 ----------
function buildPhoto(loc, opts = {}) {
  const overlay = new THREE.Group(), root = new THREE.Group(), D = 40, mat = new THREE.MeshBasicMaterial({ color: 0x222222 }), plane = new THREE.Mesh(new THREE.PlaneGeometry(1, 1), mat);
  plane.position.set(0, 1.6, -D); root.add(plane);
  new THREE.TextureLoader().load(loc.photo, (t) => { t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8; mat.map = t; mat.color.setHex(0xffffff); mat.needsUpdate = true; const a = t.image.width / t.image.height, w = 2 * D * Math.tan((a >= 1 ? 100 : 66) * Math.PI / 360), h = w / a; plane.scale.set(w, h, 1);
    for (const g of loc.ghosts || []) { // 虚影放在照片前面一点；小框里是同一张照片上他拍下的那一块
      const [u0, v0, u1, v1] = g.shot, m = t.clone(); m.offset.set(u0, 1 - v1); m.repeat.set(u1 - u0, v1 - v0); m.needsUpdate = true;
      overlay.add(makeGhost({ pose: g.pose, flip: g.flip, unit: g.h * h, feet: new THREE.Vector3((g.at[0] - 0.5) * w, 1.6 + (0.5 - g.at[1]) * h, -D + 0.2), shot: { map: m, aspect: (u1 - u0) * w / ((v1 - v0) * h) }, card: g.card,
        lines: opts.label ? opts.label(g) : null }));
    } });
  return { root, overlay, fog: null, loc, season: null, tram: null, tramMode: 'fixed', groundAt: () => 0, setSeason() {}, update() {}, distanceAlong: () => null };
}
export function buildScene(id = 'odori', opts = {}) { const loc = locationOf(id); return loc.photo ? buildPhoto(loc, opts) : BUILDERS[loc.id](loc); }
