// FrameTrace · 应用入口：首页、三种模式、拍摄流程、痕迹图库
import * as THREE from 'three';
import { FrameSolver, ASPECTS, LENSES, nearestLens, focalOf } from './solver.js';
import { DEVICES, deviceOf, lensInfo } from './lens.js';
import { FrameHUD, HandGlyph, TextLabel, basisQuat } from './hud.js';
import { captureFromScene, captureFromVideo, canvasToBlob, thumbOf } from './capture.js';
import { XRHands, CamHands, SimHands } from './sources.js';
import { buildScene, LOCATIONS, locationOf } from './scene.js';
import { store, newId, packGeometry, exportPack, importPack } from './traces.js';
import { TraceWorld } from './world.js';
import { t, setLang, getLang, applyI18n } from './i18n.js';

const $ = (s) => document.querySelector(s);
const EMBED = (() => { try { return window.self !== window.top; } catch { return true; } })();
const DEG = Math.PI / 180;
const UP = new THREE.Vector3(0, 1, 0);

// ---------------- 设置 ----------------
const siteLang = (() => { try { const q = new URLSearchParams(location.search).get('lang') || localStorage.getItem('lkd-language'); return ['zh', 'ja', 'en'].includes(q) ? q : null; } catch { return null; } })();
const DEF = { lang: siteLang || ((navigator.language || 'zh').startsWith('ja') ? 'ja' : (navigator.language || 'zh').startsWith('zh') ? 'zh' : 'en'), loc: 'p-odori', ghosts: true, device: 'xiaomi17u', dwell: 0.9, aspect: 'auto', thirds: true, sound: true, strict: true, camFov: 62, xrHfov: 73, xrOffX: -0.032, xrOffY: -0.02, xrPitch: 0, xrYaw: 0 };
const cfg = { ...DEF };
try { Object.assign(cfg, JSON.parse(localStorage.getItem('frametrace.cfg') || '{}')); } catch {}
try { const q = new URLSearchParams(location.search).get('lang'); if (['zh', 'ja', 'en'].includes(q)) cfg.lang = q; } catch {}
const saveCfg = () => { try { localStorage.setItem('frametrace.cfg', JSON.stringify(cfg)); } catch {} };

// ---------------- 状态 ----------------
const state = { traces: [], urls: new Map(), viewing: null };
let R = null; // 渲染器与常驻对象
let S = null; // 当前会话
const urlOf = (tr, key = 'blob') => { const b = tr[key]; if (!b) return null; const k = tr.id + key; if (!state.urls.has(k)) state.urls.set(k, URL.createObjectURL(b)); return state.urls.get(k); };
const dropUrls = (tr) => { for (const key of ['blob', 'thenBlob']) { const k = tr.id + key, u = state.urls.get(k); if (u) { URL.revokeObjectURL(u); state.urls.delete(k); } } };

// ---------------- 声音 ----------------
let actx = null;
function click(kind = 'shutter') {
  if (!cfg.sound) return;
  try {
    actx = actx || new (window.AudioContext || window.webkitAudioContext)();
    const now = actx.currentTime, mk = (f, t0, d, g, type = 'square') => { const o = actx.createOscillator(), a = actx.createGain(); o.type = type; o.frequency.value = f; a.gain.setValueAtTime(g, now + t0); a.gain.exponentialRampToValueAtTime(0.0001, now + t0 + d); o.connect(a).connect(actx.destination); o.start(now + t0); o.stop(now + t0 + d + 0.02); };
    if (kind === 'shutter') { mk(1800, 0, 0.03, 0.12); mk(900, 0.045, 0.05, 0.1); } else mk(660, 0, 0.08, 0.05, 'sine');
  } catch {}
}

// ---------------- 渲染器 ----------------
function ensureRenderer() {
  if (R) return R;
  const canvas = $('#gl');
  const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: true, powerPreference: 'high-performance' });
  renderer.setPixelRatio(Math.min(devicePixelRatio || 1, 2)); renderer.setClearColor(0x000000, 0);
  renderer.shadowMap.enabled = true; renderer.shadowMap.type = THREE.PCFSoftShadowMap;
  const scene = new THREE.Scene(), camera = new THREE.PerspectiveCamera(62, 1, 0.03, 700);
  const overlay = new THREE.Group(); scene.add(overlay);
  const hud = new FrameHUD(), glyphs = [new HandGlyph(), new HandGlyph()];
  overlay.add(hud, ...glyphs);
  R = { renderer, scene, camera, overlay, hud, glyphs, solver: new FrameSolver(), world: new TraceWorld(overlay, t) };
  const fit = () => { if (renderer.xr.isPresenting) return; renderer.setSize(innerWidth, innerHeight, false); camera.aspect = innerWidth / innerHeight; camera.updateProjectionMatrix(); S && S.resize && S.resize(); };
  addEventListener('resize', fit); R.fit = fit; fit();
  return R;
}

// ---------------- 取景框下方的标注 ----------------
const fmtM = (x) => (Math.abs(x) >= 1 ? Math.abs(x).toFixed(1) + ' m' : Math.round(Math.abs(x) * 100) + ' cm');
// 镜头那一行：原生（绿）/ 快到了（琥珀）/ 数码裁切（灰）/ 比最广还宽（红）
function lensText(f, li) {
  const dev = deviceOf(cfg.device), nm = (l) => `${t('k_' + l.k)} ${l.to ? l.f + '–' + l.to : l.f} mm`, zoom = dev.main ? ` · ${(f.focal / dev.main).toFixed(1)}×` : '';
  if (li.state === 'native') return { text: `${nm(li.lens)}${zoom} · ${t('native')}${li.mp ? ' ' + li.mp + ' MP' : ''} ✓`, color: '#7BD88F' };
  if (li.state === 'near') return { text: `${t('almost')} ${t('k_' + li.targetLens.k)} ${li.target} mm · ${t(li.hint === 'open' ? 'handsOpen' : 'handsClose')}`, color: '#FFC24A' };
  if (li.state === 'toowide') return { text: `${t('tooWide')} ${li.target} mm · ${t('handsClose')}`, color: '#FF8A75' };
  return { text: `${nm(li.lens)} ${t('cropped')}${zoom}${li.mp ? ` · ${t('approx')} ${Math.max(1, Math.round(li.mp))} MP` : ` · ${li.crop.toFixed(1)}×`}`, color: '#d9d6cd' };
}
function hudLines(f, st, subject) {
  const mm = Math.round(f.focal), deg = Math.round((f.rollRaw || 0) / DEG), li = f.lens;
  const lines = [{ text: `${mm} mm${f.aspect !== 'free' ? '  ·  ' + f.aspect : ''}`, size: 74, weight: 700, color: li && li.state === 'native' ? '#7BD88F' : '#fff' }];
  if (li) { const lt = lensText(f, li); lines.push({ text: lt.text, size: 40, color: lt.color, weight: 600 }); }
  lines.push({ text: `${t('level')} ${f.level ? '0° ✓' : (deg > 0 ? '+' : '') + deg + '°'}   ${t('stab')} ${Math.round(st.stability * 10) * 10}%`, size: 34, color: '#d9d6cd', weight: 500 });
  if (subject && li && li.state !== 'native') { // 不想数码变焦：走几步，让同样的构图落在原生镜头上
    const d = subject * (li.target / f.focal - 1), dd = Math.abs(d) < 10 ? Math.round(d * 10) / 10 : Math.round(d);
    if (Math.abs(d) >= 0.1) lines.push({ text: `${t('toLens')} ${li.target} mm：${d > 0 ? t('stepBack') : t('stepIn')} ${fmtM(dd)}`, size: 34, color: '#EEAF1C', weight: 600 });
  }
  return lines;
}

// ---------------- 主循环 ----------------
function tick(time, xrFrame) {
  if (!S || !R) return;
  const now = time / 1000, dt = Math.min(0.1, Math.max(0.001, now - (S.last ?? now))); S.last = now; S.now = now;
  S.pre(now, dt, xrFrame);
  const hands = (window.__ftHands && window.__ftHands(S)) || S.hands(xrFrame);
  const st = R.solver.update(hands, S.eye, dt);
  let frame = st.frame;
  const wr = S.useWorld ? R.world.update(S.eye, frame, dt, now) : null;
  if (frame && wr && wr.match != null && wr.match >= 0.8) { // 对得够准时吸附到旧框，方便做今昔对比
    const g = wr.ghost, n = g.center.clone().sub(S.eye.pos), dist = n.length(); n.divideScalar(dist);
    const right = g.right.clone().projectOnPlane(n).normalize(), up = new THREE.Vector3().crossVectors(right, n).normalize();
    frame = { ...frame, center: g.center.clone(), normal: n, right, up, w: g.w, h: g.h, dist, focal: focalOf(g.w, g.h, dist), snapped: true };
  }
  S.wr = wr; S.st = st;
  const subject = frame ? S.subject(frame, xrFrame) : null;
  R.hud.opts.thirds = cfg.thirds; R.hud.opts.labelInside = false; R.hud.opts.device = deviceOf(cfg.device);
  if (frame && S.mode !== 'xr') { // 平面屏幕上，标注会掉出画面底部时改放到框内
    const b = frame.center.clone().addScaledVector(frame.up, -frame.h / 2 - Math.min(Math.max(frame.w * 1.05, frame.dist * 0.62), frame.dist * 1.0) / 2.4).project(R.camera);
    R.hud.opts.labelInside = b.y < -0.97;
  }
  const ro = cfg.readout || 'full'; // 问卷刺激图用：none=只有框，focal=只有焦距数字
  if (ro !== 'full') R.hud.opts.device = null;
  const hf = frame && ro !== 'full' ? { ...frame, lens: null } : frame;
  R.hud.update(hf, st, frame ? (ro === 'none' ? [] : ro === 'focal' ? hudLines(hf, st, null).slice(0, 1) : hudLines(frame, st, subject)) : null, dt);
  const showGlyph = !frame;
  R.glyphs.forEach((g, i) => g.update(showGlyph ? st.infos[i] : null, S.eye.pos));
  if (S.phase !== st.phase || S.focusId !== (wr && wr.focus ? wr.focus.id : null) || (wr && wr.focus && now - (S.hintAt || 0) > 0.25)) { S.phase = st.phase; S.focusId = wr && wr.focus ? wr.focus.id : null; S.hintAt = now; S.onPhase && S.onPhase(st, wr); }
  if (st.fire && frame) shoot(frame, wr, subject, xrFrame);
  S.post && S.post(now, dt);
  R.renderer.render(R.scene, R.camera);
}

// ---------------- 拍摄 ----------------
function shoot(frame, wr, subject, xrFrame) {
  const eye = { pos: S.eye.pos.clone(), quat: S.eye.quat.clone() };
  let cv = null;
  try {
    if (S.mode === 'sim') { R.overlay.visible = false; cv = captureFromScene(R.renderer, R.scene, frame, eye.pos, 1600); R.overlay.visible = true; }
    else if (S.videoTex && S.video && S.video.readyState >= 2 && S.video.videoWidth) { // 输出尺寸跟着源画面里实际占的像素走，不做无意义的放大
      const px = S.video.videoWidth * 2 * Math.atan(Math.max(frame.w, frame.h) / 2 / frame.dist) / ((S.mode === 'xr' ? cfg.xrHfov : cfg.camFov) * DEG);
      cv = captureFromVideo(R.renderer, frame, { texture: S.videoTex, viewProj: S.videoVP(eye) }, Math.round(Math.min(1600, Math.max(480, px * 1.15))));
    }
  } catch (e) { console.warn('capture failed', e); R.overlay.visible = true; }
  R.hud.fire(); click('shutter');
  const parent = wr && wr.focus && wr.match != null && wr.match >= 0.6 ? wr.focus : null;
  const tr = { id: newId(), createdAt: Date.now(), mode: S.mode, author: 'me', shared: false, focal: Math.round(frame.focal), aspect: frame.aspect, roll: +((frame.rollRaw || 0) / DEG).toFixed(1), subject: subject ? +subject.toFixed(2) : null, geom: packGeometry(frame, eye), device: deviceOf(cfg.device).name, lensText: frame.lens ? lensText(frame, frame.lens).text : null, lensState: frame.lens ? frame.lens.state : null, season: S.mode === 'sim' ? S.sim.season : null, loc: S.mode === 'sim' ? S.loc.id : null, parentId: parent ? parent.id : null, alignScore: parent ? +wr.match.toFixed(2) : null };
  if (parent) { tr.thenBlob = parent.blob || null; tr.thenThumb = parent.thumb || null; tr.thenWho = parent.authorName || (parent.author === 'me' ? null : 'other'); tr.thenWhen = parent.when || new Date(parent.createdAt).toLocaleDateString(); }
  if (S.mode === 'xr' && xrFrame && xrFrame.createAnchor && S.refSpace) { // 空间锚点：下次进入时把痕迹放回原处
    try {
      xrFrame.createAnchor(new XRRigidTransform({ x: eye.pos.x, y: eye.pos.y, z: eye.pos.z, w: 1 }, { x: eye.quat.x, y: eye.quat.y, z: eye.quat.z, w: eye.quat.w }), S.refSpace)
        .then((a) => { S && S.anchors && S.anchors.set(tr.id, a); return a.requestPersistentHandle ? a.requestPersistentHandle() : null; })
        .then((h) => { if (h) { tr.anchorId = h; store.put(tr); } }).catch(() => {});
    } catch {}
  }
  const frameCopy = { ...frame, center: frame.center.clone(), right: frame.right.clone(), up: frame.up.clone(), normal: frame.normal.clone() };
  (async () => {
    if (cv) { tr.blob = await canvasToBlob(cv); tr.thumb = thumbOf(cv); }
    state.traces.unshift(tr); store.put(tr); // 先更新界面，写库不阻塞
    if (S) { if (!tr.parentId) R.world.suppress = tr.id; S.shots = (S.shots || 0) + 1; S.lastSaved = S.now; S.lastTrace = tr; refreshWorld(); if (tr.blob) R.world.addPrint(urlOf(tr), frameCopy, S.mode === 'xr' ? 4.5 : 3.2); S.onSaved && S.onSaved(tr); }
  })();
}

function refreshWorld() {
  if (!S || !S.useWorld) return;
  const own = state.traces.filter((x) => x.mode === S.mode && !x.parentId && x.geom && (S.mode !== 'sim' || (x.loc || 'odori') === S.loc.id)).map((x) => ({ ...x, src: urlOf(x) }));
  S.worldList = [...(S.samples || []), ...own]; R.world.setTraces(S.worldList); S.onWorld && S.onWorld();
}

// ---------------- 会话的开始与结束 ----------------
function showStage(on) { $('#home').hidden = on; $('#stage').hidden = !on; if (on) R.fit(); }
function busy(msg) { const b = $('#busy'); b.hidden = !msg; if (msg) b.querySelector('p').textContent = msg; }
function setHint(text, gold = false) { const h = $('#hint'); h.textContent = text; h.classList.toggle('gold', gold); }
function toast(tr) {
  const el = $('#toast'); el.hidden = false; el.querySelector('img').src = tr.thumb || ''; el.querySelector('img').hidden = !tr.thumb;
  const sp = el.querySelector('span'); sp.textContent = '';
  const a = document.createElement('div'); a.textContent = `${tr.blob ? t('saved') : t('savedPose')} · ${tr.focal} mm${tr.aspect !== 'free' ? ' · ' + tr.aspect : ''}`; sp.append(a);
  if (tr.parentId) { const b = document.createElement('b'); b.textContent = `${t('alignment')} ${Math.round(tr.alignScore * 100)}% · ${t('compare')} →`; sp.append(b); }
  el.onclick = () => openViewer(tr);
  clearTimeout(toast.h); toast.h = setTimeout(() => (el.hidden = true), tr.parentId ? 9000 : 4500);
  el.style.animation = 'none'; void el.offsetWidth; el.style.animation = '';
}
function endSession() {
  if (!S) return;
  const s = S; S = null;
  try { s.end && s.end(); } catch (e) { console.warn(e); }
  R.renderer.setAnimationLoop(null); R.solver.reset(); R.hud.visible = false; R.world.setTraces([]); R.world.ghost.visible = false; R.world.arrow.visible = false;
  $('#toast').hidden = true; $('#credit').hidden = true; $('#side').hidden = true; $('#pad').hidden = true; $('#btnFlip').hidden = true; busy(null);
  showStage(false); renderGallery();
}
function begin(session) {
  S = session; R.solver.reset(); R.solver.cfg.dwell = cfg.dwell; R.solver.cfg.aspect = cfg.aspect; R.solver.cfg.strict = cfg.strict; R.solver.cfg.device = deviceOf(cfg.device); R.world.showGhosts = cfg.ghosts; R.world.suppress = null;
  refreshWorld(); R.renderer.setAnimationLoop(tick);
}

// ================= 模拟体验 =================
function startSim(locId = cfg.loc) {
  ensureRenderer(); showStage(true);
  const loc = locationOf(locId); cfg.loc = loc.id; saveCfg();
  R.sims = R.sims || {}; if (!R.sims[loc.id]) R.sims[loc.id] = buildScene(loc.id, { label: (g) => [{ text: `${getLang() === 'en' ? 'Traveler' : '旅人'} ${g.who} · ${g.year} ${t(g.season)}`, size: 50, color: '#8cc6ff', weight: 700 }, { text: `${t(g.pose === 'squat' ? 'poseSquat' : 'poseStand')} · ${g.focal} mm`, size: 44 }] }); if (!R.simHands) R.simHands = new SimHands();
  const sim = R.sims[loc.id], cam = R.camera, simHands = R.simHands, li = ['zh', 'ja', 'en'].indexOf(getLang());
  R.scene.add(sim.root); R.scene.fog = sim.fog; if (sim.overlay) { R.overlay.add(sim.overlay); sim.overlay.visible = cfg.ghosts; } R.overlay.add(simHands.group);
  cam.fov = 62; cam.updateProjectionMatrix();
  const pose = { x: loc.start.x, z: loc.start.z, yaw: loc.start.yaw, pitch: loc.start.pitch, fly: null }, keys = new Set(), ptr = new Map();
  const apply = () => { cam.position.set(pose.x, 1.6 + sim.groundAt(pose.x, pose.z), pose.z); cam.rotation.set(pose.pitch, pose.yaw, 0, 'YXZ'); cam.updateMatrixWorld(true); };
  apply();
  const eye = { pos: cam.position, quat: cam.quaternion };
  const touch = matchMedia('(pointer: coarse)').matches;
  const canvas = $('#gl'), ndc = (e) => new THREE.Vector2((e.clientX / innerWidth) * 2 - 1, -(e.clientY / innerHeight) * 2 + 1);
  let look = null, mouseFrame = false;
  const down = (e) => {
    canvas.setPointerCapture(e.pointerId); ptr.set(e.pointerId, e);
    if (e.pointerType === 'touch') { if (ptr.size === 2) { const [a, b] = [...ptr.values()]; simHands.set(ndc(a), ndc(b)); look = null; } else if (ptr.size === 1) look = { x: e.clientX, y: e.clientY }; }
    else if (e.button === 0 && !e.shiftKey) { mouseFrame = true; const p = ndc(e); simHands.set(p, p.clone()); }
    else look = { x: e.clientX, y: e.clientY };
    e.preventDefault();
  };
  const move = (e) => {
    if (!ptr.has(e.pointerId)) return; ptr.set(e.pointerId, e);
    if (e.pointerType === 'touch' && ptr.size === 2) { const [a, b] = [...ptr.values()]; simHands.set(ndc(a), ndc(b)); }
    else if (mouseFrame) simHands.set(simHands.a, ndc(e));
    else if (look) { const k = e.pointerType === 'touch' ? 0.005 : 0.0032; pose.yaw += (e.clientX - look.x) * k; pose.pitch = Math.max(-1.2, Math.min(1.2, pose.pitch + (e.clientY - look.y) * k)); look = { x: e.clientX, y: e.clientY }; pose.fly = null; }
  };
  const up = (e) => { ptr.delete(e.pointerId); if (e.pointerType === 'touch') { simHands.clear(); look = ptr.size === 1 ? { x: [...ptr.values()][0].clientX, y: [...ptr.values()][0].clientY } : null; } else { mouseFrame = false; look = null; simHands.clear(); } };
  const noMenu = (e) => e.preventDefault();
  const kd = (e) => { if (e.target.closest && e.target.closest('dialog')) return; keys.add(e.key.toLowerCase()); }, ku = (e) => keys.delete(e.key.toLowerCase());
  canvas.addEventListener('pointerdown', down); canvas.addEventListener('pointermove', move); canvas.addEventListener('pointerup', up); canvas.addEventListener('pointercancel', up); canvas.addEventListener('contextmenu', noMenu);
  addEventListener('keydown', kd); addEventListener('keyup', ku);
  const pad = $('#pad'); pad.hidden = !touch;
  const padDown = (e) => { const k = e.target.dataset && e.target.dataset.k; if (k) { keys.add(k); e.preventDefault(); } }, padUp = (e) => { const k = e.target.dataset && e.target.dataset.k; if (k) keys.delete(k); };
  pad.addEventListener('pointerdown', padDown); pad.addEventListener('pointerup', padUp); pad.addEventListener('pointerleave', padUp, true); pad.addEventListener('pointercancel', padUp);

  // 示例痕迹：同一地点、另一个季节，由「别人」留下
  const samples = [];
  const presets = loc.presets;
  const keepSeason = sim.season; sim.tramMode = 'fixed'; R.overlay.visible = false;
  presets.forEach((p, i) => {
    sim.setSeason(p.variant); if (sim.tram && p.tram != null) sim.tram.position.x = p.tram; sim.update(0, 0, new THREE.Vector3(p.eye[0], 0, p.eye[2]));
    const pos = new THREE.Vector3(...p.eye), n = new THREE.Vector3(...p.look).sub(pos).normalize(), right = new THREE.Vector3().crossVectors(n, UP).normalize(), upv = new THREE.Vector3().crossVectors(right, n);
    const diag = 43.27 * 0.45 / p.focal, a = p.aspect[0] / p.aspect[1], h = diag / Math.hypot(a, 1), w = h * a;
    const f = { center: pos.clone().addScaledVector(n, 0.45), normal: n, right, up: upv, w, h, dist: 0.45 };
    const cv = captureFromScene(R.renderer, R.scene, f, pos, 1280);
    const tr = { id: `sample-${loc.id}-${i + 1}`, loc: loc.id, sample: true, author: 'other', authorName: `${getLang() === 'en' ? 'Traveler' : '旅人'} ${p.who}`, when: `${p.year} · ${t(p.variant)}`, createdAt: 0, mode: 'sim', focal: p.focal, aspect: p.aspect.join(':'), season: p.variant, geom: packGeometry(f, { pos, quat: basisQuat(right, upv, n) }), thumb: thumbOf(cv) };
    tr.src = cv.toDataURL('image/jpeg', 0.9); samples.push(tr);
    cv.toBlob((b) => (tr.blob = b), 'image/jpeg', 0.9);
  });
  sim.setSeason(keepSeason); sim.tramMode = 'run'; R.overlay.visible = true;

  const side = $('#side'), list = $('#nearList'); side.hidden = false;
  const seg = $('#seasonSeg'); seg.textContent = ''; loc.variants.forEach((v) => { const b = document.createElement('button'); b.dataset.s = v; b.textContent = t(v); seg.append(b); });
  const sel = $('#locSel'); sel.textContent = ''; LOCATIONS.forEach((l) => { const o = document.createElement('option'); o.value = l.id; o.textContent = l.name[li] || l.name[0]; o.selected = l.id === loc.id; sel.append(o); });
  sel.onchange = () => { const id = sel.value; endSession(); startSim(id); };
  seg.previousElementSibling.hidden = seg.hidden = !loc.variants.length; list.previousElementSibling.hidden = !!loc.photo; $('#credit').hidden = !loc.credit; $('#credit').textContent = loc.credit || '';
  const setSeasonUI = () => document.querySelectorAll('#seasonSeg button').forEach((b) => b.classList.toggle('on', b.dataset.s === sim.season));
  const seasonClick = (e) => { const s = e.target.dataset && e.target.dataset.s; if (s) { sim.setSeason(s); setSeasonUI(); } };
  $('#seasonSeg').addEventListener('click', seasonClick); setSeasonUI();
  const goTo = (tr) => {
    const f = R.world.frameOf(tr), dir = f.center.clone().sub(f.eyePos).setY(0).normalize();
    pose.fly = { t: 0, x0: pose.x, z0: pose.z, yaw0: pose.yaw, p0: pose.pitch, x1: f.eyePos.x - dir.x * 1.7 + dir.z * 0.5, z1: f.eyePos.z - dir.z * 1.7 - dir.x * 0.5, yaw1: Math.atan2(-dir.x, -dir.z), p1: 0.05 };
    R.world.select(tr.id);
  };
  const idleHint = touch ? 'hIdleTouch' : 'hIdleMouse';
  setHint(t(idleHint));
  begin({
    mode: 'sim', sim, loc, eye, useWorld: true, samples,
    hands: () => { simHands.setTint(loc.handTint || (sim.night ? 0x8a90aa : 0xffffff)); const h = simHands.get(cam); if (loc.photo && !simHands.spr) simHands.group.visible = false; return h; }, // 实拍照片上不画示意的手，只用真手贴图
    subject: (f) => { // 取框内五个点的中位距离；太远的（> 80 m）不给站位建议
      const ds = [[0, 0], [-0.25, -0.25], [0.25, -0.25], [0.25, 0.25], [-0.25, 0.25]].map(([a, b]) => sim.distanceAlong(eye.pos, f.center.clone().addScaledVector(f.right, a * f.w).addScaledVector(f.up, b * f.h).sub(eye.pos).normalize())).filter((d) => d != null).sort((a, b) => a - b);
      const d = ds.length >= 3 ? ds[Math.floor(ds.length / 2)] : null; return d != null && d < 80 ? d : null;
    },
    pre(now, dt) {
      if (pose.fly) { const f = pose.fly; f.t = Math.min(1, f.t + dt / 1.3); const k = f.t * f.t * (3 - 2 * f.t); let dy = f.yaw1 - f.yaw0; dy = Math.atan2(Math.sin(dy), Math.cos(dy)); pose.x = f.x0 + (f.x1 - f.x0) * k; pose.z = f.z0 + (f.z1 - f.z0) * k; pose.yaw = f.yaw0 + dy * k; pose.pitch = f.p0 + (f.p1 - f.p0) * k; if (f.t >= 1) pose.fly = null; }
      let mx = 0, mz = 0; if (keys.has('w') || keys.has('arrowup')) mz -= 1; if (keys.has('s') || keys.has('arrowdown')) mz += 1; if (keys.has('a') || keys.has('arrowleft')) mx -= 1; if (keys.has('d') || keys.has('arrowright')) mx += 1;
      if (keys.has('q')) pose.yaw += dt * 1.4; if (keys.has('e')) pose.yaw -= dt * 1.4;
      if (mx || mz) { pose.fly = null; const sp = 2.4 * dt / Math.hypot(mx, mz), c = Math.cos(pose.yaw), s = Math.sin(pose.yaw); pose.x += (mx * c + mz * s) * sp; pose.z += (-mx * s + mz * c) * sp; pose.x = Math.max(loc.bounds[0], Math.min(loc.bounds[1], pose.x)); pose.z = Math.max(loc.bounds[2], Math.min(loc.bounds[3], pose.z)); }
      apply(); sim.update(now, dt, cam.position);
    },
    onPhase(st, wr) {
      if (st.phase === 'idle' || st.phase === 'one') { if (wr && wr.focus) setHint(`${wr.focus.authorName || t('me')} · ${wr.focus.when || ''} — ${wr.guide}`, wr.posOK); else setHint(t(idleHint)); }
      else if (wr && wr.match != null) setHint(`${t('alignment')} ${Math.round(wr.match * 100)}%${st.phase === 'stable' ? ' · ' + t('hStable') : ''}`, wr.match >= 0.8);
      else setHint(t({ framing: 'hFraming', stable: 'hStable', shot: 'hShot' }[st.phase] || idleHint), st.phase === 'stable');
      list.querySelectorAll('.near').forEach((b) => b.classList.toggle('on', !!(wr && wr.focus && b.dataset.id === wr.focus.id)));
    },
    onWorld() {
      list.textContent = '';
      for (const tr of S.worldList.slice(0, 6)) {
        const b = document.createElement('button'); b.className = 'near'; b.dataset.id = tr.id;
        const im = document.createElement('img'); im.src = tr.thumb || ''; im.alt = '';
        const d = document.createElement('div'), n = document.createElement('b'), s = document.createElement('small');
        n.textContent = tr.authorName || t('me'); s.textContent = `${tr.when || new Date(tr.createdAt).toLocaleDateString()} · ${tr.focal} mm · ${t('takeMe')}`;
        d.append(n, s); b.append(im, d); b.onclick = () => goTo(tr); list.append(b);
      }
    },
    onSaved: (tr) => { toast(tr); R.world.select(null); },
    end() {
      canvas.removeEventListener('pointerdown', down); canvas.removeEventListener('pointermove', move); canvas.removeEventListener('pointerup', up); canvas.removeEventListener('pointercancel', up); canvas.removeEventListener('contextmenu', noMenu);
      removeEventListener('keydown', kd); removeEventListener('keyup', ku); pad.removeEventListener('pointerdown', padDown); pad.removeEventListener('pointerup', padUp); pad.removeEventListener('pointercancel', padUp);
      $('#seasonSeg').removeEventListener('click', seasonClick); simHands.clear(); simHands.group.visible = false;
      R.scene.remove(sim.root); if (sim.overlay) R.overlay.remove(sim.overlay); R.scene.fog = null; R.overlay.remove(simHands.group);
    },
  });
  S.pose = pose; S.goTo = goTo;
}

// ================= 摄像头手势 =================
async function startCam(facing = 'user') {
  ensureRenderer(); showStage(true); busy(t('loadModel')); click('tick');
  const video = $('#camVideo'); let stream = null, src = null;
  try {
    stream = await navigator.mediaDevices.getUserMedia({ audio: false, video: { facingMode: facing, width: { ideal: 1280 }, height: { ideal: 720 } } });
    video.srcObject = stream; await video.play();
    src = new CamHands(); await src.init(video, facing === 'user');
  } catch (e) {
    stream && stream.getTracks().forEach((x) => x.stop()); busy(null); showStage(false);
    const m = $('#galMsg'); m.hidden = false; m.textContent = t('camFail') + (e && e.message ? e.message : e); return;
  }
  busy(null);
  const cam = R.camera, mirror = facing === 'user';
  cam.position.set(0, 0, 0); cam.rotation.set(0, 0, 0); cam.updateMatrixWorld(true);
  const tex = new THREE.VideoTexture(video); tex.colorSpace = THREE.SRGBColorSpace;
  const bg = new THREE.Mesh(new THREE.PlaneGeometry(1, 1), new THREE.MeshBasicMaterial({ map: tex, depthTest: false, depthWrite: false, side: THREE.DoubleSide, toneMapped: false })); bg.renderOrder = -5; bg.frustumCulled = false; R.scene.add(bg);
  let tanX = 1, tanY = 1;
  const resize = () => {
    const va = (video.videoWidth || 16) / (video.videoHeight || 9); tanX = Math.tan(cfg.camFov * DEG / 2); tanY = tanX / va;
    const ca = innerWidth / innerHeight; cam.fov = 2 * Math.atan(ca >= va ? tanX / ca : tanY) / DEG; cam.updateProjectionMatrix();
    bg.position.set(0, 0, -1); bg.scale.set(2 * tanX * (mirror ? -1 : 1), 2 * tanY, 1);
  };
  resize();
  const vcam = new THREE.PerspectiveCamera(), flipM = new THREE.Matrix4().makeScale(-1, 1, 1);
  const eye = { pos: new THREE.Vector3(), quat: new THREE.Quaternion() };
  $('#btnFlip').hidden = false; $('#btnFlip').onclick = () => { endSession(); startCam(facing === 'user' ? 'environment' : 'user'); };
  setHint(t('hIdleCam'));
  begin({
    mode: 'cam', eye, useWorld: false, video, videoTex: tex, resize,
    hands: () => src.get(tanX, tanY),
    subject: () => null,
    videoVP() { vcam.fov = 2 * Math.atan(tanY) / DEG; vcam.aspect = tanX / tanY; vcam.near = 0.05; vcam.far = 50; vcam.updateProjectionMatrix(); const m = vcam.projectionMatrix.clone(); return mirror ? flipM.clone().multiply(m) : m; },
    pre() { if (video.videoWidth && this.vw !== video.videoWidth) { this.vw = video.videoWidth; resize(); } },
    onPhase(st) { setHint(t({ idle: 'hIdleCam', one: 'hOne', framing: 'hFraming', stable: 'hStable', shot: 'hShot' }[st.phase]), st.phase === 'stable'); },
    onSaved: (tr) => toast(tr),
    end() { stream.getTracks().forEach((x) => x.stop()); video.srcObject = null; src.dispose(); R.scene.remove(bg); tex.dispose(); bg.material.dispose(); },
  });
}

// ================= MR（Quest 3 等头显） =================
const xr = { stream: null };
async function xrAllowCamera(deviceId) {
  const err = $('#xrErr'); err.hidden = true;
  try {
    xr.stream && xr.stream.getTracks().forEach((x) => x.stop());
    xr.stream = await navigator.mediaDevices.getUserMedia({ audio: false, video: deviceId ? { deviceId: { exact: deviceId }, width: { ideal: 1280 }, height: { ideal: 960 } } : { facingMode: 'environment', width: { ideal: 1280 }, height: { ideal: 960 } } });
    const pv = $('#xrPreview'); pv.hidden = false; pv.srcObject = xr.stream; pv.play().catch(() => {});
    const devs = (await navigator.mediaDevices.enumerateDevices()).filter((d) => d.kind === 'videoinput'), sel = $('#xrCamSel'), cur = xr.stream.getVideoTracks()[0].getSettings().deviceId;
    sel.textContent = ''; devs.forEach((d, i) => { const o = document.createElement('option'); o.value = d.deviceId; o.textContent = d.label || `${t('xrCamPick')} ${i + 1}`; o.selected = d.deviceId === cur; sel.append(o); });
    sel.hidden = devs.length < 2;
  } catch (e) { err.hidden = false; err.textContent = t('camFail') + (e && e.message ? e.message : e); }
}
function startXR() {
  ensureRenderer();
  const err = $('#xrErr'); err.hidden = true;
  // requestSession 必须直接在点击里调用
  navigator.xr.requestSession('immersive-ar', { requiredFeatures: ['hand-tracking', 'local-floor'], optionalFeatures: ['anchors', 'hit-test'] }).then(async (session) => {
    $('#xrSheet').close(); $('#xrPreview').srcObject = null;
    const { renderer } = R; renderer.xr.enabled = true; renderer.xr.setReferenceSpaceType('local-floor');
    await renderer.xr.setSession(session);
    if (!R.xrHands) R.xrHands = new XRHands(renderer, R.scene);
    const video = $('#camVideo'); let tex = null;
    if (xr.stream) { video.srcObject = xr.stream; try { await video.play(); tex = new THREE.VideoTexture(video); tex.colorSpace = THREE.SRGBColorSpace; } catch {} }
    const eye = { pos: new THREE.Vector3(0, 1.6, 0), quat: new THREE.Quaternion() }, scl = new THREE.Vector3();
    const panel = new TextLabel(1024, 240); panel.visible = false; R.overlay.add(panel);
    const anchors = new Map(); let hitSrc = null, hitDist = null;
    if (session.requestHitTestSource) session.requestReferenceSpace('viewer').then((vs) => session.requestHitTestSource({ space: vs })).then((h) => (hitSrc = h)).catch(() => {});
    if (session.restorePersistentAnchor) for (const tr of state.traces) if (tr.mode === 'xr' && tr.anchorId) session.restorePersistentAnchor(tr.anchorId).then((a) => anchors.set(tr.id, a)).catch(() => {});
    const vcam = new THREE.PerspectiveCamera(), m4 = new THREE.Matrix4(), off = new THREE.Matrix4(), rot = new THREE.Matrix4();
    const placePanel = () => { const f = new THREE.Vector3(0, 0, -1).applyQuaternion(eye.quat).setY(0).normalize(); panel.position.copy(eye.pos).addScaledVector(f, 1.1).setY(eye.pos.y - 0.38); panel.lookAt(eye.pos.x, panel.position.y, eye.pos.z); panel.size(0.62); };
    let framed = false, lastHands = 0;
    session.addEventListener('end', () => { renderer.xr.enabled = false; endSession(); });
    showStage(true);
    begin({
      mode: 'xr', eye, useWorld: true, video, videoTex: tex, anchors, refSpace: renderer.xr.getReferenceSpace(), t0: null,
      hands: () => R.xrHands.get(),
      subject: () => hitDist,
      videoVP(e) { // 头显相机 ≈ 头部位姿 + 固定偏移（设置里可调）
        const va = video.videoWidth / video.videoHeight, th = Math.tan(cfg.xrHfov * DEG / 2); vcam.fov = 2 * Math.atan(th / va) / DEG; vcam.aspect = va; vcam.near = 0.05; vcam.far = 100; vcam.updateProjectionMatrix();
        m4.compose(e.pos, e.quat, scl.set(1, 1, 1)); off.makeTranslation(cfg.xrOffX, cfg.xrOffY, 0); rot.makeRotationFromEuler(new THREE.Euler(cfg.xrPitch * DEG, cfg.xrYaw * DEG, 0, 'YXZ'));
        return vcam.projectionMatrix.clone().multiply(m4.multiply(off).multiply(rot).invert());
      },
      pre(now, dt, frame) {
        this.refSpace = renderer.xr.getReferenceSpace();
        const vp = frame && this.refSpace ? frame.getViewerPose(this.refSpace) : null; // 两眼中点的位姿
        if (vp) { const o = vp.transform.position, q = vp.transform.orientation; eye.pos.set(o.x, o.y, o.z); eye.quat.set(q.x, q.y, q.z, q.w); }
        if (this.t0 == null) { this.t0 = now; placePanel(); }
        if (frame && this.refSpace) {
          for (const [id, a] of anchors) { let p = null; try { p = frame.getPose(a.anchorSpace, this.refSpace); } catch {} if (p) { const o = p.transform.position, q = p.transform.orientation; R.world.setPose(id, { pos: new THREE.Vector3(o.x, o.y, o.z), quat: new THREE.Quaternion(q.x, q.y, q.z, q.w) }); } }
          if (hitSrc) { const hits = frame.getHitTestResults(hitSrc); const hp = hits.length ? hits[0].getPose(this.refSpace) : null; hitDist = hp ? eye.pos.distanceTo(new THREE.Vector3(hp.transform.position.x, hp.transform.position.y, hp.transform.position.z)) : null; if (hitDist != null && hitDist < 0.6) hitDist = null; }
        }
        // 提示牌：还没比出过框时显示用法；保存后短暂显示结果
        const saved = this.lastSaved != null && now - this.lastSaved < 3.2;
        if (this.st && this.st.frame) framed = true;
        if (this.st && this.st.phase !== 'idle') lastHands = now;
        const show = saved || (!framed && now - this.t0 > 0.6) || (now - lastHands > 20 && !(this.wr && this.wr.focus));
        if (show && !panel.visible) placePanel(); panel.visible = show;
        if (saved) panel.set([{ text: (this.lastTrace && this.lastTrace.blob ? t('saved') : t('savedPose')) + ' ✓', size: 64, color: '#EEAF1C', weight: 700 }, { text: this.lastTrace && this.lastTrace.parentId ? `${t('alignment')} ${Math.round(this.lastTrace.alignScore * 100)}%` : `${t('traces')} · ${state.traces.filter((x) => x.mode === 'xr').length}`, size: 44 }]);
        else if (show) panel.set([{ text: t('xrHint1'), size: 58, weight: 700 }, { text: t('xrHint2'), size: 38, color: '#d9d6cd', weight: 500 }]);
      },
      end() { R.overlay.remove(panel); if (xr.stream) { xr.stream.getTracks().forEach((x) => x.stop()); xr.stream = null; } video.srcObject = null; tex && tex.dispose(); try { hitSrc && hitSrc.cancel(); } catch {} try { session.end().catch(() => {}); } catch {} },
    });
  }).catch((e) => { err.hidden = false; err.textContent = t('xrFail') + (e && e.message ? e.message : e); });
}

// ================= 首页与图库 =================
const fmtDate = (ms) => new Date(ms).toLocaleString(getLang() === 'zh' ? 'zh-CN' : getLang() === 'ja' ? 'ja-JP' : 'en-US', { year: 'numeric', month: 'numeric', day: 'numeric', hour: '2-digit', minute: '2-digit' });
function tag(text, gold) { const s = document.createElement('span'); s.className = 'tag' + (gold ? ' gold' : ''); s.textContent = text; return s; }
function renderGallery() {
  const grid = $('#grid'); grid.textContent = '';
  $('#galEmpty').hidden = state.traces.length > 0; $('#galCount').textContent = state.traces.length ? String(state.traces.length).padStart(2, '0') : '';
  $('#persistNote').hidden = store.persistent;
  for (const tr of state.traces) {
    const b = document.createElement('button'); b.className = 'card';
    const ph = document.createElement('div'); ph.className = 'ph';
    if (tr.parentId && tr.thenThumb && tr.thumb) { ph.classList.add('pair'); for (const u of [tr.thenThumb, tr.thumb]) { const i = document.createElement('i'); i.style.backgroundImage = `url(${u})`; ph.append(i); } }
    else if (tr.thumb) ph.style.backgroundImage = `url(${tr.thumb})`; else ph.textContent = t('noPhoto');
    const meta = document.createElement('div'); meta.className = 'meta';
    const f = document.createElement('span'); f.className = 'f'; f.textContent = `${tr.focal} mm`;
    const d = document.createElement('span'); d.className = 'd'; d.textContent = fmtDate(tr.createdAt);
    meta.append(f, tag(tr.mode === 'sim' ? (locationOf(tr.loc).name[['zh', 'ja', 'en'].indexOf(getLang())] || '').split(' · ')[0] : t('mode_' + tr.mode)), ...(tr.parentId ? [tag(`${t('retake')} ${Math.round((tr.alignScore || 0) * 100)}%`, true)] : []), ...(tr.shared ? [tag(t('shared'), true)] : []), ...(tr.imported ? [tag(t('other'))] : []), d);
    b.append(ph, meta); b.onclick = () => openViewer(tr); grid.append(b);
  }
}
function openViewer(tr) {
  state.viewing = tr; const box = $('#vImg'); box.textContent = '';
  const now = urlOf(tr), then = urlOf(tr, 'thenBlob');
  if (now && then) {
    const c = document.createElement('div'); c.className = 'cmp';
    const a = document.createElement('img'); a.src = now; a.alt = t('now');
    const over = document.createElement('div'); over.className = 'over'; const bimg = document.createElement('img'); bimg.src = then; bimg.alt = t('then'); over.append(bimg);
    const bar = document.createElement('div'); bar.className = 'bar';
    const rg = document.createElement('input'); rg.type = 'range'; rg.min = 0; rg.max = 100; rg.value = 50; rg.setAttribute('aria-label', `${t('then')} / ${t('now')}`);
    const l = document.createElement('span'); l.className = 'lb l'; l.textContent = `${t('then')} · ${tr.thenWho && tr.thenWho !== 'other' ? tr.thenWho + ' · ' : ''}${tr.thenWhen || ''}`;
    const r = document.createElement('span'); r.className = 'lb r'; r.textContent = t('now');
    const set = () => { over.style.clipPath = `inset(0 ${100 - rg.value}% 0 0)`; bar.style.left = rg.value + '%'; }; rg.oninput = set; set();
    c.append(a, over, bar, l, r, rg); box.append(c);
  } else if (now) { const i = document.createElement('img'); i.src = now; i.alt = ''; box.append(i); }
  else { const p = document.createElement('p'); p.style.color = '#8d8a80'; p.textContent = t('noPhoto'); box.append(p); }
  const badges = $('#vBadges'); badges.textContent = ''; badges.append(tag(t('mode_' + tr.mode)), ...(tr.parentId ? [tag(`${t('retake')} · ${t('alignment')} ${Math.round((tr.alignScore || 0) * 100)}%`, true)] : []));
  const info = $('#vInfo'); info.textContent = '';
  const row = (k, v) => { const dt = document.createElement('dt'), dd = document.createElement('dd'); dt.textContent = k; dd.textContent = v; info.append(dt, dd); };
  row('mm', `${tr.focal} mm`); row(t('aspect'), tr.aspect === 'free' ? t('aspectFree') : tr.aspect); row(t('level'), `${tr.roll > 0 ? '+' : ''}${tr.roll ?? 0}°`);
  if (tr.lensText) row(tr.device || t('lensRow'), tr.lensText);
  if (tr.subject) row('↔', fmtM(tr.subject)); row('⏱', fmtDate(tr.createdAt));
  $('#vShare').checked = !!tr.shared;
  const dl = $('#vDl'); dl.hidden = EMBED || !now; if (now) { dl.href = now; dl.download = `frametrace-${tr.id}.jpg`; }
  const v = $('#viewer'); if (!v.open) v.showModal();
}
function initHome() {
  setLang(cfg.lang); applyI18n();
  document.querySelectorAll('#langSeg button').forEach((b) => { b.classList.toggle('on', b.dataset.lang === cfg.lang); b.onclick = () => { cfg.lang = b.dataset.lang; saveCfg(); setLang(cfg.lang); applyI18n(); document.querySelectorAll('#langSeg button').forEach((x) => x.classList.toggle('on', x === b)); fillAspect(); renderGallery(); }; });
  if (EMBED) { $('#embedNote').hidden = false; document.querySelectorAll('.dl').forEach((e) => (e.hidden = true)); }
  // 能力检测
  const mXR = $('#mXR'), mCam = $('#mCam');
  mXR.disabled = true; mCam.disabled = true;
  const xrOK = !EMBED && navigator.xr && navigator.xr.isSessionSupported ? navigator.xr.isSessionSupported('immersive-ar').catch(() => false) : Promise.resolve(false);
  xrOK.then((ok) => { mXR.disabled = !ok; $('#xrState').textContent = ok ? '' : t('xrNo'); $('#xrState').dataset.t = ok ? '' : 'xrNo'; });
  const camOK = !EMBED && isSecureContext && navigator.mediaDevices && !!navigator.mediaDevices.getUserMedia;
  mCam.disabled = !camOK; if (!camOK) { $('#camState').textContent = t('camNo'); $('#camState').dataset.t = 'camNo'; }
  $('#mSim').onclick = () => { click('tick'); startSim(); };
  mCam.onclick = () => startCam('user');
  mXR.onclick = () => { $('#xrErr').hidden = true; $('#xrSheet').showModal(); };
  $('#xrAllow').onclick = () => xrAllowCamera(); $('#xrCamSel').onchange = (e) => xrAllowCamera(e.target.value);
  $('#xrCancel').onclick = () => { xr.stream && xr.stream.getTracks().forEach((x) => x.stop()); xr.stream = null; $('#xrPreview').hidden = true; $('#xrSheet').close(); };
  $('#xrGo').onclick = () => { click('tick'); startXR(); };
  $('#btnBack').onclick = endSession;
  // 查看器
  $('#vClose').onclick = () => $('#viewer').close();
  $('#vShare').onchange = async (e) => { const tr = state.viewing; if (!tr) return; tr.shared = e.target.checked; await store.put(tr); renderGallery(); };
  $('#vDel').onclick = async () => { const tr = state.viewing; if (!tr) return; await store.del(tr.id); dropUrls(tr); state.traces = state.traces.filter((x) => x !== tr); $('#viewer').close(); renderGallery(); refreshWorld(); };
  // 导入导出
  $('#btnExport').onclick = async () => {
    const msg = $('#galMsg'); if (!state.traces.some((x) => x.shared)) { msg.hidden = false; msg.textContent = t('exportNone'); return; } msg.hidden = true;
    const a = document.createElement('a'); a.href = URL.createObjectURL(new Blob([await exportPack(state.traces)], { type: 'application/json' })); a.download = `frametrace-pack-${new Date().toISOString().slice(0, 10)}.json`; a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 4000);
  };
  $('#fileImport').onchange = async (e) => { const f = e.target.files[0]; if (!f) return; const msg = $('#galMsg'); try { const list = await importPack(await f.text()); for (const tr of list) { await store.put(tr); state.traces.unshift(tr); } msg.hidden = true; renderGallery(); } catch (er) { msg.hidden = false; msg.textContent = 'Import: ' + er.message; } e.target.value = ''; };
  let armed = 0; $('#btnClear').onclick = async (e) => { if (Date.now() - armed > 3000) { armed = Date.now(); e.target.textContent = t('confirmClear'); setTimeout(() => (e.target.textContent = t('clearAll')), 3000); return; } armed = 0; state.traces.forEach(dropUrls); state.traces = []; await store.clear(); e.target.textContent = t('clearAll'); renderGallery(); };
  // 设置
  const fillAspect = () => { const sel = $('#sAspect'); sel.textContent = ''; [['auto', t('aspectAuto')], ['free', t('aspectFree')], ...ASPECTS.map((a) => [a[0], a[0]])].forEach(([v, l]) => { const o = document.createElement('option'); o.value = v; o.textContent = l; o.selected = cfg.aspect === v; sel.append(o); }); };
  fillAspect(); $('#sAspect').onchange = (e) => { cfg.aspect = e.target.value; saveCfg(); if (R) R.solver.cfg.aspect = cfg.aspect; };
  const bind = (id, key, unit, digits = 0) => { const el = $(id), out = el.parentElement.querySelector('output'); el.value = cfg[key]; const show = () => (out.textContent = (+el.value).toFixed(digits) + unit); show(); el.oninput = () => { cfg[key] = +el.value; show(); saveCfg(); if (R) R.solver.cfg.dwell = cfg.dwell; S && S.resize && S.resize(); }; };
  bind('#sDwell', 'dwell', ' s', 1); bind('#sCamFov', 'camFov', '°'); bind('#sXrHfov', 'xrHfov', '°'); bind('#sXrOffX', 'xrOffX', ' m', 3); bind('#sXrOffY', 'xrOffY', ' m', 3); bind('#sXrPitch', 'xrPitch', '°', 1); bind('#sXrYaw', 'xrYaw', '°', 1);
  const chk = (id, key) => { const el = $(id); el.checked = cfg[key]; el.onchange = () => { cfg[key] = el.checked; saveCfg(); }; };
  const fillDev = () => document.querySelectorAll('#sDevice, #devSel').forEach((sel) => { sel.textContent = ''; DEVICES.forEach((d) => { const o = document.createElement('option'); o.value = d.id; o.textContent = d.id === 'primes' ? `${t('k_prime')} ${d.name}` : d.name; o.selected = cfg.device === d.id; sel.append(o); }); sel.onchange = () => { cfg.device = sel.value; saveCfg(); if (R) R.solver.cfg.device = deviceOf(cfg.device); fillDev(); }; });
  fillDev();
  chk('#sThirds', 'thirds'); chk('#sSound', 'sound'); chk('#sStrict', 'strict'); chk('#sGhosts', 'ghosts');
  $('#btnSettings').onclick = () => $('#settings').showModal();
  store.all().then((list) => { state.traces = list; renderGallery(); });
}
initHome();
window.__ft = { get R() { return R; }, get S() { return S; }, state, cfg, startSim, endSession, LENSES, LOCATIONS, urlOf };
