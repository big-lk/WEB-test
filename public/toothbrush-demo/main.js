import * as THREE from 'three';
import { ZONES, ZI, HABITS, TARGET, targetOf, lack, plan, pathCost, newState, drawRing, cvd, COL, slide, UP_EYE, segXY, zoneXY } from './core.js';
import { Rig, EYE, EYE_X, GRIPS } from './scene.js';
import { Arch } from './arch.js';
import { PARTS, buildParts, sectionSVG } from './parts.js';
import { mountPhones } from './phone.js';
import { T, LANG, VIEW, list } from './i18n.js';
import VIS from './vis.js';
import { BUZZ, level, mountBuzz } from './buzz.js';

const $ = id => document.getElementById(id), calm = matchMedia('(prefers-reduced-motion:reduce)').matches;
const BASE = ['u-l-o', 'u-f-o', 'u-r-o', 'd-r-o', 'd-f-o', 'd-l-o', 'd-l-c', 'd-r-c', 'u-r-c', 'u-l-c', 'u-l-i', 'u-f-i', 'u-r-i', 'd-r-i', 'd-f-i', 'd-l-i'].map(k => ZI[k]);
const HOW = { o: T('刷毛朝牙龈斜 45°，贴着外侧走', '毛先を歯ぐきへ45°、外側に沿わせる', 'Bristles 45° to the gum, along the outside'), i: T('嘴张大一点，刷毛贴内侧', '口を少し大きく開け、内側に当てる', 'Open wider, bristles on the inner side'), c: T('刷毛垂直压在咬合面上', '毛先を噛む面に垂直に', 'Bristles straight onto the chewing surface') };

/* ---------- 载入 ---------- */
async function load() {
  const r = await fetch('models.json'), total = 1643283, rd = r.body.getReader(), ch = []; let n = 0;
  for (;;) { const { done, value } = await rd.read(); if (done) break; ch.push(value); n += value.length; $('pct').textContent = Math.min(99, Math.round(n / total * 100)) + '%'; }
  return JSON.parse(await new Blob(ch).text());
}
const rig = new Rig(await load());

/* ---------- 全局状态 ---------- */
export const S = { mode: 'plan', hand: 'right', grip: 'free', speed: 3, cvd: null, habit: 'typical', w: 4, sec: HABITS.typical.s.slice(), path: [], order: [], k: 0, el: 0, tr: 1, from: -1, play: !calm, t: 0, st: newState(), total: 0 };
const subs = []; export const on = f => subs.push(f); const emit = w => subs.forEach(f => f(w));
const weakOf = () => ZONES.map((_, i) => lack(S.sec, i));
export function replan() { S.path = plan(rig.cost, weakOf(), S.w); emit('route'); }
export function habitResult() { return ZONES.map((_, i) => Math.min(1, S.sec[i] / targetOf(i))); }
const need = i => S.fixing ? targetOf(i) * (1 - S.start[i]) : S.mode === 'habit' ? S.sec[i] : targetOf(i);
export function restart(at = 0) {
  S.fixing = false; S.order = (S.mode === 'plan' ? S.path : BASE).slice(); S.st = newState(); S.start = S.st.prog.slice(); S.total = 0;
  for (let q = 0; q < at; q++) { const i = S.order[q]; S.st.prog[i] = Math.min(1, need(i) / targetOf(i)); S.total += need(i); }
  S.buzz = null; S.k = at; S.el = 0; S.tr = 1; S.from = at ? S.order[at - 1] : -1; S.st.cur = S.order[at]; S.done = false; emit('order');
}
export function fix() {
  const miss = S.path.filter(i => S.st.prog[i] < .97); if (!miss.length) return;
  S.fixing = true; S.start = S.st.prog.slice(); S.order = miss; S.k = 0; S.el = 0; S.tr = 0; S.st.mode = 'live'; S.st.cur = miss[0]; S.done = false; S.play = true; emit('order');
}
// 仿真里的震动从敲击那一刻开始算（跳过前面的马达停顿）
function buzz(k) { S.buzz = { k, t: S.t - .5 }; }
function step(dt) {
  if (!S.play || S.done) return;
  if (S.tr < 1) { S.tr = Math.min(1, S.tr + dt / .75); return; }
  const i = S.order[S.k], nd = need(i); S.el += dt * S.speed; S.total += dt * S.speed;
  S.st.prog[i] = Math.min(1, S.start[i] + Math.min(S.el, nd) / targetOf(i)); if (S.st.prog[i] > .995) S.st.prog[i] = 1;
  if (S.el >= nd) {
    if (S.k + 1 < S.order.length) { if (S.st.prog[i] >= .97) buzz('one'); S.from = i; S.k++; S.el = 0; S.tr = 0; S.st.cur = S.order[S.k]; emit('zone'); }
    else { S.done = true; S.st.cur = -1; S.st.mode = 'recap'; S.last = i; buzz(S.st.prog.every(p => p >= .97) ? 'long' : 'two'); emit('done'); }
  }
}

/* ---------- 舞台渲染 ---------- */
const GL = (id, on) => on ? new THREE.WebGLRenderer({ canvas: $(id), antialias: true, alpha: true }) : null, rnd = GL('gl', VIEW === 'sim'), scene = new THREE.Scene(); if (rnd) { rnd.setPixelRatio(Math.min(2, devicePixelRatio)); rnd.setScissorTest(true); }
rig.root.traverse(o => o.frustumCulled = false); scene.add(rig.root, new THREE.HemisphereLight(0xffffff, 0xb9aca6, 1.9));
const key = new THREE.DirectionalLight(0xffffff, 1.7); key.position.set(-200, 420, 300); const rim = new THREE.DirectionalLight(0xfff1e8, .7); rim.position.set(420, 60, -320); scene.add(key, rim);
const grad = (a, b, c) => { const k = document.createElement('canvas'); k.width = k.height = 256; const x = k.getContext('2d'), g = x.createRadialGradient(128, 100, 10, 128, 128, 200); g.addColorStop(0, a); g.addColorStop(.55, b); g.addColorStop(1, c); x.fillStyle = g; x.fillRect(0, 0, 256, 256); const q = new THREE.CanvasTexture(k); q.colorSpace = THREE.SRGBColorSpace; return q; };
const BG = { third: grad('#e9e2dd', '#ddd3cd', '#c9bcb5'), eye: grad('#b3a59e', '#a19289', '#8a7c75') }; BG.zoom = BG.eye;
const cam = new THREE.PerspectiveCamera(), orb = { a: .55, b: .1, r: 640 }, eyeX = { v: 0 }; let views = ['eye', 'third'];
const CAP = { third: T('旁观，可拖动旋转', '外から見る（ドラッグで回転）', 'From outside, drag to rotate'), eye: T('第一视角，眼睛往下看', '本人の視点、目を下へ', 'First person, eyes down') };
function draw(kind, el, H) {
  const c = $('stage').getBoundingClientRect(), b = el.getBoundingClientRect(), x = b.left - c.left, y = b.top - c.top, w = b.width, h = b.height, asp = w / h, E = kind === 'third';
  rig.gumU.visible = rig.lower.visible = rig.face.visible = E; for (const k in rig.teeth) rig.teeth[k].visible = E; scene.background = BG[kind];
  cam.near = 5; cam.far = 3000; cam.aspect = asp;
  if (E) { cam.fov = asp < 1 ? 46 : 34; cam.position.set(Math.sin(orb.a) * Math.cos(orb.b) * orb.r, Math.sin(orb.b) * orb.r - 10, Math.cos(orb.a) * Math.cos(orb.b) * orb.r + 50); cam.lookAt(rig.handed === 'left' ? 14 : -14, 2, 62); }
  else { cam.position.set(EYE.x + eyeX.v * EYE_X, EYE.y, EYE.z); cam.fov = kind === 'zoom' ? (asp > 1.4 ? 15 : 18) : asp < 1 ? 58 : 42; cam.lookAt(kind === 'zoom' ? look2 : look); }
  cam.updateProjectionMatrix(); rnd.setViewport(x, H - y - h, w, h); rnd.setScissor(x, H - y - h, w, h); rnd.render(scene, cam);
}
const look = new THREE.Vector3(), look2 = new THREE.Vector3(), lt = new THREE.Vector3(); let W = 0, Hh = 0;
function frame(snap) {
  const c = $('stage'); if (c.clientWidth !== W || c.clientHeight !== Hh) { W = c.clientWidth; Hh = c.clientHeight; rnd.setSize(W, Hh, false); }
  const i = S.done ? S.last : S.order[S.k], p = S.done ? 1 : Math.min(1, S.el / Math.max(.1, need(i))), s = Math.min(1, Math.max(0, p + (S.play && S.tr >= 1 && !S.done && !calm ? .035 * Math.sin(S.t * 14) : 0)));
  rig.apply(i, S.tr < 1 ? 0 : s, S.from, S.tr);
  const bz = S.buzz && !calm ? level(BUZZ[S.buzz.k], S.t - S.buzz.t) : 0; if (bz) { const x = Math.sin(S.t * 190) * .7 * bz, y = Math.cos(S.t * 230) * .5 * bz; for (const o of [rig.brush, rig.grip]) { o.position.x += x; o.position.y += y; } rig.brush.updateMatrixWorld(true); }
  { const rg = rig.brush.userData.ring, sg = S.hand === 'left' ? -1 : 1; slide(S.st, S.done ? null : sg * (rg.upAt + UP_EYE[rig.mir(i)]), snap ? 1 : .16); }
  rig.brush.userData.ring.cvd = S.cvd; rig.brush.userData.ring.update(S.st, S.t); rig.paint(S.st, S.t, true, S.cvd);
  const e = VIS[S.hand].eye[i]; eyeX.v += (e - eyeX.v) * (snap ? 1 : .06);
  lt.set(0, 139, 0).applyMatrix4(rig.brush.matrixWorld); look.lerp(lt, snap ? 1 : .09); { const a = rig.brush.userData.ring.eyeAt; lt.set(Math.sin(a) * 9, 155, Math.cos(a) * 9); } lt.applyMatrix4(rig.brush.matrixWorld); look2.lerp(lt, snap ? 1 : .2);
  rnd.setScissor(0, 0, W, Hh); rnd.setViewport(0, 0, W, Hh); rnd.setClearColor(0xcbc3ba, 1); rnd.clear();
  views.forEach((k, q) => draw(k, $('v' + q), Hh)); draw('zoom', $('v2'), Hh);
}

/* ---------- 舞台控件 ---------- */
const ICON = { play: '<svg viewBox="0 0 24 24"><path d="M6 3l15 9-15 9z" fill="currentColor"/></svg>', pause: '<svg viewBox="0 0 24 24"><path d="M5 3h5v18H5zM14 3h5v18h-5z" fill="currentColor"/></svg>' };
function seg(id, get, set) { const el = $(id), up = () => el.querySelectorAll('button').forEach(b => b.setAttribute('aria-pressed', b.dataset.v === String(get() ?? ''))); el.addEventListener('click', e => { const b = e.target.closest('button'); if (b) { set(b.dataset.v); up(); } }); on(up); up(); return up; }
seg('segMode', () => S.mode, v => { S.mode = v; S.play = true; restart(); });
seg('segHand', () => S.hand, setHand); $('segGrip').innerHTML = Object.entries(GRIPS).map(([k, g]) => `<button data-v="${k}">${g.name}</button>`).join(''); seg('segGrip', () => S.grip, v => { S.grip = v; rig.solve(S.hand, v); replan(); restart(); }); seg('segSpeed', () => S.speed, v => S.speed = +v);
export function setHand(v) { if (v !== S.hand) orb.a = -orb.a; S.hand = v; rig.solve(v); replan(); restart(); }
export function setCvd(v) { S.cvd = v || null; emit('cvd'); }
seg('segCvd', () => S.cvd, setCvd);
$('play').onclick = () => { if (S.done) restart(); S.play = !S.play || S.tr === 1 && S.el === 0 && S.k === 0 && S.play; ui(); };
on(() => $('stage').classList.toggle('left', S.hand === 'left'));
function track() { $('track').innerHTML = S.order.map((i, k) => `<button data-k="${k}" aria-label="${ZONES[i].name}" title="${ZONES[i].name}"><i><b></b></i></button>`).join(''); }
function jump(k) { if (S.fixing || k < 0) return; const p = S.play; restart(k); S.el = need(S.st.cur) * .45; S.play = p; }
$('track').onclick = e => { const b = e.target.closest('button'); if (b) jump(+b.dataset.k); };
const side = (cv, b) => { const c = getComputedStyle(cv), f = k => parseFloat(c[k]) || 0; return Math.min((b.width - f('paddingLeft') - f('paddingRight')) / cv.width, (b.height - f('paddingTop') - f('paddingBottom')) / cv.height) * Math.min(cv.width, cv.height); }, home = st => ({ ...st, map: null });
const pickRing = (cv, st, f) => cv.addEventListener('click', e => { const b = cv.getBoundingClientRect(), m = side(cv, b), z = zoneXY((e.clientX - b.left - b.width / 2) / m, (e.clientY - b.top - b.height / 2) / m, st()); if (z >= 0) f(z); });
pickRing($('ringNow'), () => null, z => jump(S.order.indexOf(z)));
// 牙位和灯段之间的连线
function tie(svg, cv, arch, z, st) {
  if (z < 0) { svg.innerHTML = ''; return; } const o = svg.getBoundingClientRect(), c = cv.getBoundingClientRect(), m = side(cv, c), pd = getComputedStyle(cv), oy = ((parseFloat(pd.paddingTop) || 0) - (parseFloat(pd.paddingBottom) || 0)) / 2, [x, y] = segXY(z, st), A = [c.left + c.width / 2 + x * m - o.left, c.top + c.height / 2 + oy + y * m - o.top];
  const M = arch.el.querySelector('svg').getScreenCTM(), [u, v] = arch.ctr[z], B = [M.a * u + M.e - o.left, M.d * v + M.f - o.top], dx = B[0] - A[0], dy = B[1] - A[1], h = Math.abs(dx) > Math.abs(dy), P = h ? `${A[0] + dx * .5} ${A[1]} ${A[0] + dx * .5} ${B[1]}` : `${A[0]} ${A[1] + dy * .5} ${B[0]} ${A[1] + dy * .5}`;
  svg.innerHTML = `<path d="M${A}C${P} ${B}"/><circle cx="${A[0]}" cy="${A[1]}" r="4.5"/><circle cx="${B[0]}" cy="${B[1]}" r="4.5"/>`;
}
$('v1').onclick = () => { views.reverse(); views.forEach((k, j) => $('cap' + j).textContent = CAP[k]); $('v0').classList.toggle('orbit', views[0] === 'third'); };
{ let d = null; const v = $('v0'); v.onpointerdown = e => { d = [e.clientX, e.clientY]; v.setPointerCapture(e.pointerId); }; v.onpointermove = e => { if (!d || views[0] !== 'third') return; orb.a -= (e.clientX - d[0]) * .008; orb.b = Math.min(1.2, Math.max(-.6, orb.b + (e.clientY - d[1]) * .006)); d = [e.clientX, e.clientY]; }; v.onpointerup = v.onpointercancel = () => d = null; }
let shown = '';
function ui() {
  const missing = S.done ? ZONES.filter(z => S.st.prog[z.i] < .97) : [];
  const a = S.done ? (missing.length ? T(`还有 ${missing.length} 区没刷够`, `あと${missing.length}区画`, `${missing.length} zones to go`) : T('16 区都刷够了', '16区画すべて完了', 'All 16 zones done')) : ZONES[S.st.cur].name;
  const next = S.order[S.k + 1], b = S.done ? (missing.length ? list(missing.map(z => z.name)) : T('两圈全绿，几秒后熄灭', '両方のリングが緑、数秒で消灯', 'Both rings green, off in a few seconds')) : `${S.fixing ? T('补刷中。', '磨き直し中。', 'Second pass. ') : ''}${HOW[ZONES[S.st.cur].face]}${next != null ? T(`。下一区：${ZONES[next].name}`, `。次：${ZONES[next].name}`, `. Next: ${ZONES[next].name}`) : ''}`;
  if (a + b !== shown) { shown = a + b; $('nowName').textContent = a; $('nowHint').textContent = b; }
  const bz = S.buzz && S.t - S.buzz.t < 1.9 ? { one: T('震一下', '1回振動', 'One tap'), two: T('震两下', '2回振動', 'Two taps'), long: T('长震一下', '長く振動', 'One long') }[S.buzz.k] : ''; if ($('buzz').dataset.v !== bz) { $('buzz').dataset.v = bz; if (bz) $('buzz').textContent = bz; $('buzz').classList.toggle('on', !!bz); }
  const ic = S.play && !S.done ? 'pause' : 'play'; if ($('play').dataset.i !== ic) { $('play').dataset.i = ic; $('play').innerHTML = ICON[ic]; }
  [...$('track').children].forEach((el, k) => { const i = S.order[k]; el.firstChild.firstChild.style.width = S.st.prog[i] * 100 + '%'; el.setAttribute('aria-current', !S.done && k === S.k); });
}
on(w => { if (w === 'order') track(); });

/* ---------- 对应关系 ---------- */
const R = { st: newState(), z: ZI['u-l-o'], s: 'on' };
const STATES = [
  ['on', T('正在刷', '磨いている', 'Brushing'), T('只有对应的这一段在闪橙光，别的段都压暗。它变绿，手上震一下，就换下一区。', '対応する一区間だけがオレンジで点滅し、ほかは暗い。緑に変わって手に1回振動が来たら次へ。', 'Only the matching segment blinks orange; the rest are dimmed. When it turns green and you feel one tap, move on.')],
  ['todo', T('没刷', '未完了', 'Not yet'), T('橙红，连成一条，亮度压低，不抢正在刷的那一段。', 'つながったオレンジ。明るさを抑え、いまの区間より目立たせない。', 'A continuous orange-red line, kept dim so it does not compete with the current segment.')],
  ['done', T('刷够了', '完了', 'Done'), T('绿色，常亮，比没刷的亮一档。', '緑で点灯。未完了より一段明るい。', 'Steady green, one step brighter than the unfinished parts.')],
  ['press', T('用力过大', '押しつけ', 'Too hard'), T('四个半圈一起闪红，马达降速。松一点就恢复原来的画面。', '4つの半円がそろって赤く点滅し、モーターが減速。力を抜くと元に戻る。', 'All four half-rings blink red and the motor slows. Ease off and the previous state returns.')],
  ['unsure', T('认不准', '判定できない', 'Not sure'), T('当前这一段变白，这段时间不计入。稳住一两秒，或者按一下按键手动确认。', 'いまの区間が白になり、その間は数えない。1〜2秒止めるか、ボタンで確定する。', 'The current segment turns white and the time is not counted. Hold still for a second or two, or press the button to confirm.')],
  ['recap', T('刷完回看', '終わったあと', 'Recap'), T('绿的退下去，只留没刷够的牙位。这里是按“典型习惯”刷完的结果：内侧一圈几乎都欠着。', '緑は引き、足りない所だけが残る。これは「典型的な癖」で磨いた結果で、内側のリングはほぼ不足。', 'Green fades; only the missed positions stay. This is the result of the “typical” habit: almost the whole inner ring falls short.')],
];
$('states').innerHTML = STATES.map(([k, n]) => `<button data-s="${k}">${n}</button>`).join('');
const where = i => { const { jaw, side, face } = ZONES[i]; return T(`${{ i: '靠刷头那圈', o: '靠手那圈', c: '两圈一起' }[face]}，${jaw === 'u' ? '按钮这面' : '背面'}，${{ l: '左', f: '中间', r: '右' }[side]}${face === 'c' ? '边靠中间' : side === 'f' ? '' : '边靠断口'}`, `${{ i: 'ブラシ側のリング', o: '手元側のリング', c: '両方のリング' }[face]}、${jaw === 'u' ? 'ボタン面' : '裏面'}、${{ l: '左', f: '中央', r: '右' }[side]}${face === 'c' ? '寄りの中ほど' : side === 'f' ? '' : '端'}`, `${{ i: 'ring near the head', o: 'ring near the hand', c: 'both rings' }[face]}, ${jaw === 'u' ? 'button side' : 'back'}, ${{ l: 'left', f: 'middle', r: 'right' }[side]}${face === 'c' ? ' of center' : side === 'f' ? '' : ' end'}`); };
function setR() {
  const s = R.s, st = R.st = newState();
  st.prog = ZONES.map((_, i) => s === 'todo' ? 0 : s === 'done' ? 1 : [0, 1, 2, 6].includes(i) && i !== R.z ? 1 : 0); st.cur = ['on', 'unsure', 'press'].includes(s) ? R.z : -1; st.prog[R.z] = s === 'done' ? 1 : s === 'todo' ? 0 : .4;
  if (s === 'press') st.mode = 'press'; if (s === 'unsure') st.unsure = true; if (s === 'recap') { st.mode = 'recap'; st.prog = HABITS.typical.s.map((v, i) => Math.min(1, v / targetOf(i))); }
  $('states').querySelectorAll('button').forEach(b => b.setAttribute('aria-pressed', b.dataset.s === s)); const X = STATES.find(x => x[0] === s); $('stateSay').textContent = (st.cur >= 0 ? T(`${ZONES[R.z].name}：${where(R.z)}。`, `${ZONES[R.z].name}：${where(R.z)}。`, `${ZONES[R.z].name}: ${where(R.z)}. `) : '') + X[2];
}
$('states').onclick = e => { const b = e.target.closest('button'); if (b) { R.s = b.dataset.s; setR(); } };
const pickArch = new Arch($('archPick'), rig.crown, { onPick: pickZ }); function pickZ(i) { R.z = i; R.s = 'on'; setR(); } pickRing($('ringBig'), () => R.st, pickZ); setR();

/* ---------- 路线 ---------- */
const routeArch = new Arch($('archRoute'), rig.crown, { route: true, onPick: i => { S.habit = 'custom'; S.sec[i] = lack(S.sec, i) > .02 ? targetOf(i) * 1.2 : targetOf(i) * .1; replan(); if (S.mode === 'plan') restart(); } });
$('segHabit').innerHTML = Object.entries(HABITS).map(([k, h]) => `<button data-v="${k}">${h.name}</button>`).join('');
export function setHabit(v) { S.habit = v; S.sec = HABITS[v].s.slice(); replan(); restart(); }
seg('segHabit', () => S.habit, setHabit);
$('w').oninput = e => { S.w = +e.target.value; replan(); if (S.mode === 'plan') restart(); };
on(w => {
  if (w !== 'route') return; const wk = weakOf(), isW = i => wk[i] > .02, W = ZONES.filter(z => isW(z.i)).map(z => z.i), avg = p => W.length ? W.reduce((s, i) => s + p.indexOf(i) + 1, 0) / W.length : 0;
  routeArch.weak(wk); routeArch.route(S.path); const a = pathCost(S.path, rig.cost), b = pathCost(BASE, rig.cost), bar = (n, v, m, t, me) => `<div class="${me ? 'me' : ''}"><span>${n}</span><i style="width:${v / m * 100}%"></i><b>${t}</b></div>`;
  $('habitSay').textContent = (HABITS[S.habit]?.note || T('你自己标的薄弱区', '自分で付けた弱点', 'Weak zones you marked')) + T(`。橙色的 ${W.length} 区没刷够。`, `。オレンジの${W.length}区画が不足。`, `. ${W.length} zones in orange fall short.`);
  $('bars').innerHTML = `<p>${T('换区动作量', '区画を移る動作の量', 'Movement between zones')}</p>${bar(T('这条路线', 'この順番', 'This route'), a, b, Math.round(a / b * 100) + '%', 1)}${bar(T('外、咬合、内', '外→噛む→内', 'Outer, chewing, inner'), b, b, '100%')}` + (W.length ? `<p>${T('薄弱区平均排在第几个', '弱点の平均順位', 'Average position of weak zones')}</p>${bar(T('这条路线', 'この順番', 'This route'), avg(S.path), 16, avg(S.path).toFixed(1), 1)}${bar(T('外、咬合、内', '外→噛む→内', 'Outer, chewing, inner'), avg(BASE), 16, avg(BASE).toFixed(1))}` : '');
  $('list').innerHTML = S.path.map((i, k) => `<li class="${isW(i) ? 'weak' : ''}"><b>${k + 1}</b>${ZONES[i].name}</li>`).join('');
  
});

/* ---------- 爆炸图 ---------- */
const r2 = GL('gl2', VIEW === 'inside'), sc2 = new THREE.Scene(), hold = new THREE.Group(), ex = buildParts(); r2?.setPixelRatio(Math.min(2, devicePixelRatio));
hold.add(...ex.G); sc2.add(hold, new THREE.HemisphereLight(0xffffff, 0xb08a84, 2)); { const l = new THREE.DirectionalLight(0xffffff, 2.4); l.position.set(-100, 300, 400); sc2.add(l); }
const CY = [217, 178, 170, 142, 121, 110, 72, 72, 12, 155.5, 83, 155.5], HT = [78, 30, 18, 32, 2, 4, 66, 48, 10, 13, 166, 9], c2 = new THREE.OrthographicCamera(); let exK = 1;
$('tags').innerHTML = PARTS.map(p => `<u></u><span>${p[0]}<small>${p[1]}</small></span>`).join('');
const Y1 = (() => { const y = []; let p = 336; const gap = [14, 14, 12, 14, 14, 14, 14, 14, 14, 16, 16, 16]; HT.forEach((h, i) => { y.push(p - h / 2); p -= h + gap[i]; }); return y; })();
function drawEx() {
  const w = $('explode').clientWidth, h = $('explode').clientHeight, vert = w < 760, k = exK * exK * (3 - 2 * exK); r2.setSize(w, h, false);
  ex.G.forEach((g, i) => g.position.y = (Y1[i] - CY[i]) * k); const top = 256 + (336 - 256) * k + 8, bot = (Y1[11] - 4) * k - 8, L = top - bot, mid = (top + bot) / 2;
  hold.rotation.set(0, 0, 0); if (!vert) hold.rotation.z = Math.PI / 2; hold.position.set(vert ? 0 : mid, vert ? -mid : 0, 0);
  const pad = 1.08, sx = vert ? Math.max(L * pad * w / h, 60) : L * pad, sy = sx * h / w; c2.left = -sx / 2; c2.right = sx / 2; c2.top = sy / 2; c2.bottom = -sy / 2; c2.near = -900; c2.far = 1800; const ox = vert ? sx * .26 : 0;
  c2.position.set(vert ? 130 : -110, vert ? -90 : 95, 330); c2.lookAt(0, 0, 0); c2.left += ox; c2.right += ox; c2.updateProjectionMatrix(); c2.updateMatrixWorld();
  ex.ring.update(exSt, .18); r2.render(sc2, c2); hold.updateMatrixWorld(true);
  const Q = $('tags').children, v = new THREE.Vector3(); const last = [-99, -99, -99, -99];
  PARTS.forEach((_, i) => { v.set(0, CY[i], 0).applyMatrix4(ex.G[i].matrixWorld).project(c2); const x = (v.x + 1) / 2 * w, y = (1 - v.y) / 2 * h, u = Q[i * 2], s = Q[i * 2 + 1], o = k > .85 ? (k - .85) / .15 : 0; u.style.opacity = s.style.opacity = o;
    if (vert) { let ty = Math.max(y, last[0] + 40); last[0] = ty; s.style.left = w * .5 + 'px'; s.style.top = ty + 'px'; u.style.cssText += `;left:${x + 34}px;top:${y}px;height:1px;width:${Math.max(0, w * .5 - x - 40)}px`; }
    else { const up = i % 2 === 0, lane = i % 4 < 2 ? 0 : 1, r = i === 10 ? 50 : 40, y1 = h / 2 + (up ? -1 : 1) * (h * .3 + lane * 48), half = s.offsetWidth / 2 + 8, xx = Math.min(w - half, Math.max(half, x)); s.style.left = xx + 'px'; s.style.top = (up ? y1 - 42 : y1) + 'px'; const a = up ? y1 : y + r, b = up ? y - r : y1; u.style.cssText += `;left:${x}px;top:${a}px;width:1px;height:${Math.max(0, b - a)}px`; } });
}
const exSt = newState(); exSt.prog = ZONES.map((_, i) => i < 7 ? 1 : 0); exSt.cur = 9;
$('ex').oninput = e => { exK = e.target.value / 100; drawEx(); }; if (r2) new ResizeObserver(drawEx).observe($('explode')); $('section').innerHTML = ['-90 0 518 420', '427 0 426 420'].map(v => sectionSVG().replace('-90 0 990 420', v)).join('');

/* ---------- 启动 ---------- */
const phones = mountPhones($('phones'), { S, on, rig, habitResult, setHand, setCvd, restart, fix, emit, stage: $('stage') });
replan(); restart(Math.max(0, S.path.findIndex((i, k) => k > 4 && ZONES[i].face === 'o'))); S.el = 3; document.body.classList.add('ready'); ui(); $('stage').classList.add('ready');
const drawBuzz = mountBuzz($('bz'), S);
const vis = new Set(), io = new IntersectionObserver(es => es.forEach(e => e.isIntersecting ? vis.add(e.target.id) : vis.delete(e.target.id)), { rootMargin: '80px' }); ['stage', 'read', 'buzzsec', 'app'].forEach(i => io.observe($(i)));
const mini = new Arch($('archNow'), rig.crown, { onPick: z => jump(S.order.indexOf(z)) }), cN = $('ringNow').getContext('2d'), cB = $('ringBig').getContext('2d'); let last = performance.now(), n = 0;
function tick(dt, snap) {
  if (!calm || S.play) S.t += dt; step(dt);
  if (vis.has('stage')) { frame(snap); drawRing(cN, 480, 400, home(S.st), S.t, { cv: S.cvd }); mini.paint(S.st, S.t, S.cvd); tie($('tieNow'), $('ringNow'), mini, S.st.cur, null); ui(); }
  if (n++ % 2 === 0 || snap) { if (vis.has('read')) { drawRing(cB, 1000, 1000, R.st, S.t, { cv: S.cvd, label: true }); pickArch.paint(R.st, S.t, S.cvd); tie($('tieBig'), $('ringBig'), pickArch, R.st.cur, R.st); } if (vis.has('buzzsec')) drawBuzz(performance.now() / 1000); if (vis.has('app')) phones.live(S.t); }
}
function loop(now) { tick(Math.min(.05, (now - last) / 1000)); last = now; requestAnimationFrame(loop); }
window.__t = { S, tick, vis, drawEx, frame, stop: 0, set: (k, el) => { restart(k); S.el = el; }, swap: () => $('v1').click() };
if (!location.search.includes('hold')) requestAnimationFrame(loop);
