// 预防性线索：路上的线索物体、时间窗与「看向」判定、预防动作、方案 C 的提示、cues.csv。
// 线索本身在 config.js 的 cues 数组里定义。
import { CUE_TYPES, CUE_NAMES } from './config.js';
import { drawGlyph, drawCheck, drawBadge } from './glyphs.js';

export const CUE_COLS = ['cue_id', 'type', 'segment', 'side', 'hint_shown', 'looked', 'first_look_rel_s', 'anticipated', 'faded',
  'driver_state', 'on_phone', 's_m', 'action', 'cond', 'check_shown', 'hazard_overlap', 't_arrive',
  'look_src', 'looked_head', 'looked_eye', 'first_look_eye_rel_s', 'eye_valid_share', 'eye_min_angle_deg'];

// 检查线索配置：方位合法且偏离正前方 ≥ 20°、动作合法、每段六种线索各至少一次、相邻线索的时间窗不重叠
export function validateCues(CONFIG, segBounds, lenScale, cruise) {
  const C = CONFIG.cue, warn = [];
  const segOf = s => (s < segBounds[0] ? 1 : s < segBounds[1] ? 2 : 3);
  const seen = { 1: new Set(), 2: new Set(), 3: new Set() };
  const list = CONFIG.cues.map(c => ({ ...c, sEff: c.s * lenScale })).sort((a, b) => a.sEff - b.sEff);
  const ids = new Set();
  list.forEach((c, i) => {
    if (ids.has(c.id)) warn.push(`${c.id}: id 重复`); ids.add(c.id);
    if (!CUE_TYPES.includes(c.type)) warn.push(`${c.id}: 未知类型 ${c.type}`);
    const b = C.bearings[c.side];
    if (b == null) warn.push(`${c.id}: 未知方位 ${c.side}`);
    else if (Math.abs(b) < 20) warn.push(`${c.id}: 方位 ${c.side} 偏离正前方不足 20°`);
    if (!['slow', 'left', 'right'].includes(c.action)) warn.push(`${c.id}: 未知预防动作 ${c.action}`);
    if (c.sEff <= 0 || c.sEff >= segBounds[2]) warn.push(`${c.id}: 里程 ${c.s} 超出路线`);
    else seen[segOf(c.sEff)].add(c.type);
    if (i > 0 && c.sEff - list[i - 1].sEff < (C.windowBeforeSec + 2) * cruise) warn.push(`${c.id}: 与 ${list[i - 1].id} 相距不足 ${Math.round((C.windowBeforeSec + 2) * cruise)} 米，时间窗会重叠`);
  });
  for (const seg of [1, 2, 3]) for (const t of CUE_TYPES) if (!seen[seg].has(t)) warn.push(`第 ${seg} 段缺少线索类型 ${t}`);
  return { list, warn, segOf };
}

const FONT = '"Noto Sans SC","Noto Sans CJK SC","PingFang SC",system-ui,sans-serif';
export function initCues(ctx) {
  const { THREE, CONFIG, S, world, cockpit, head, gaze, eye, aoiOf, logEvent, makeCar, mat, box, canvasPanel, activeHazard, dms, CRUISE, EYE, LOG, AUDIO } = ctx;
  // 三个方案，各占价值层级的一级（三组共有：仪表上的预防动作图标，见 main.js drawManeuver）：
  //   A 系统解释：中控屏上的周围环境示意图 + 两行文字（车在做什么 + 因为什么）+ 两声提示音。每次都解释，不管人看没看到。（config.explain.where = 'cluster' 时改回仪表两行）
  //   B 注意引导：HUD 上线索类型图标 + 方位箭头，灯带对应方位亮起。每次都指，不管人看没看到；不出声、不说原因。
  //   C 老司机陪练：一句语音说「哪里、可能出什么事」+ 与 B 相同的 HUD 和灯带。人先看到 → 只给对勾和一句「嗯，看到了」；
  //     同一类连续 3 次先看到 → 这一类以后不再提示。
  // N（无提示）和 H（旧的危险方位带）只作备用。
  const isExplain = () => S.cond === 'A', isGuide = () => S.cond === 'B', isCoach = () => S.cond === 'C';
  const isAR = () => isGuide() || isCoach(), hasVoice = isCoach;
  const C = CONFIG.cue;
  const { list, warn, segOf } = validateCues(CONFIG, S.segBounds, S.lenScale, CRUISE);
  for (const w of warn) { console.warn('[cues]', w); logEvent('cue_config_warning', '', '', w, ''); }
  logEvent('cue_plan', '', '', list.length, [1, 2, 3].map(g => `seg${g}=${list.filter(c => segOf(c.sEff) === g).length}`).join(';'));
  LOG.cues.push(CUE_COLS.join(','));

  // ── 线索物体 ──（参考点在 z = 0：本车与它平齐时算「到达」）
  const dark = mat(0x2b3138), lamp = new THREE.MeshBasicMaterial({ color: 0xff2a1a, toneMapped: false });
  const bay = (len) => { const m = new THREE.Mesh(new THREE.PlaneGeometry(2.5, len), mat(0x4a4d51)); m.rotation.x = -Math.PI / 2; m.position.set(2.95, 0.13, len / 2 - 1.5); return m; };
  const person = (color = 0x3d6fb0) => {
    const g = new THREE.Group();
    const b = new THREE.Mesh(new THREE.CylinderGeometry(0.2, 0.22, 1.0, 8), mat(color)); b.position.y = 0.9; g.add(b);
    const h = new THREE.Mesh(new THREE.SphereGeometry(0.16, 10, 8), mat(0xe9c3a0)); h.position.y = 1.58; g.add(h); return g;
  };
  const tail = (car, on) => { for (const x of [-0.7, 0.7]) { const l = new THREE.Mesh(new THREE.BoxGeometry(0.3, 0.14, 0.06), on ? lamp : mat(0x6b1a14)); l.position.set(x, 0.8, 2.22); car.add(l); } };
  const builders = {
    parked_front(c) {                            // 停着的车头前：行人可能从车头前走出来
      const g = new THREE.Group();
      if (c.side.includes('right')) {            // 右侧停车位里的厢式车
        g.add(bay(8)); const van = box(1.95, 1.9, 4.8, mat(0xe9e6df)); van.position.set(2.95, 1.08, 2.6); g.add(van);
        const cab = box(1.9, 0.7, 0.9, dark); cab.position.set(2.95, 1.45, 0.45); g.add(cab);
      } else {                                   // 左侧车道上停在斑马线前的车
        const car = makeCar(0x7d8894); car.position.set(-3.5, 0, 2.4); tail(car, true); g.add(car);
        for (let i = 0; i < 9; i++) { const z = new THREE.Mesh(new THREE.PlaneGeometry(0.55, 3), mat(0xf2f2f2)); z.rotation.x = -Math.PI / 2; z.position.set(-11.6 + i * 1.6, 0.012, -3.2); g.add(z); }
      }
      return g;
    },
    bus_stop(c) {                                // 公交站：有人会从车前或对面跑过来
      const g = new THREE.Group(), right = c.side.includes('right'), x = right ? 4.5 : -13.7;
      const roof = box(1.5, 0.1, 4.2, mat(0x3f6f8a)); roof.position.set(x, 2.5, 0); g.add(roof);
      const back = box(0.08, 1.6, 4.2, mat(0xb9d3df, { transparent: true, opacity: 0.6 })); back.position.set(x + (right ? 0.7 : -0.7), 1.5, 0); g.add(back);
      for (const z of [-2, 2]) { const p = box(0.08, 2.4, 0.08, mat(0x6f7a80)); p.position.set(x - (right ? 0.6 : -0.6), 1.3, z); g.add(p); }
      const sign = new THREE.Mesh(new THREE.CircleGeometry(0.32, 16), new THREE.MeshLambertMaterial({ color: 0x2a6fd6, side: THREE.DoubleSide })); sign.position.set(right ? 2.2 : -12.6, 2.6, -2.8); g.add(sign);
      const pole = box(0.07, 2.6, 0.07, mat(0x6f7a80)); pole.position.set(right ? 2.2 : -12.6, 1.3, -2.8); g.add(pole);
      if (right) { g.add(bay(14)); const bus = box(2.5, 3.0, 10.5, mat(0x2e7d5b)); bus.position.set(3.05, 1.75, 5.6); g.add(bus); const win = box(2.52, 0.9, 9.6, dark); win.position.set(3.05, 2.3, 5.6); g.add(win); }
      else { const p1 = person(0xb0503d); p1.position.set(-12.9, 0.12, 0.6); g.add(p1); const p2 = person(); p2.position.set(-13.3, 0.12, -0.8); g.add(p2); }
      return g;
    },
    blind_junction(c) {                          // 视线被挡的路口：围挡挡住了横向来车
      const g = new THREE.Group(), right = c.side === 'right', sx = right ? 1 : -1;
      const road = new THREE.Mesh(new THREE.PlaneGeometry(34, 7), mat(0x55585c)); road.rotation.x = -Math.PI / 2;
      road.position.set(right ? 18.7 : -29.2, 0.125, 0); g.add(road);
      const wall = box(0.3, 2.7, 17, mat(0x9c8f7c)); wall.position.set(right ? 2.3 : -12.8, 1.45, 12.2); g.add(wall);
      const wall2 = box(9, 2.7, 0.3, mat(0x9c8f7c)); wall2.position.set((right ? 2.3 : -12.8) + sx * 4.5, 1.45, 3.8); g.add(wall2);
      const stop = new THREE.Mesh(new THREE.PlaneGeometry(0.4, 6.4), mat(0xf2f2f2)); stop.rotation.x = -Math.PI / 2; stop.position.set(right ? 2.2 : -12.7, 0.14, 0); g.add(stop);
      return g;
    },
    door_zone() {                                // 路边刚停下的车：车门可能打开
      const g = new THREE.Group(); g.add(bay(8));
      const car = makeCar(0x8f3b34); car.position.set(2.95, 0.13, 0.4); tail(car, true); g.add(car);
      const occ = new THREE.Mesh(new THREE.SphereGeometry(0.2, 10, 8), mat(0x1a1a1a)); occ.position.set(2.55, 1.35, 0.2); g.add(occ);
      return g;
    },
    cyclist() {                                  // 骑车的人：贴着本车道右侧同向骑行
      const g = new THREE.Group(), fm = mat(0x24282c);
      for (const z of [-0.55, 0.55]) { const w = new THREE.Mesh(new THREE.TorusGeometry(0.33, 0.035, 6, 18), fm); w.rotation.y = Math.PI / 2; w.position.set(1.35, 0.35, z); g.add(w); }
      const bar = box(0.05, 0.05, 1.1, fm); bar.position.set(1.35, 0.72, 0); g.add(bar);
      const r = person(0xd9a21b); r.position.set(1.35, 0.35, 0.1); r.scale.set(0.9, 0.85, 0.9); r.rotation.x = -0.25; g.add(r);
      return g;
    },
    lead_brake() {                               // 左侧车道上的两辆车，前面那辆在刹车
      const g = new THREE.Group();
      const rear = makeCar(0x51606b); rear.position.set(-3.5, 0, 0); tail(rear, false); g.add(rear);
      const front = makeCar(0xd0d4d8); front.position.set(-3.5, 0, -9.5); tail(front, true); g.add(front);
      return g;
    },
  };
  // 物体相对本车的接近速度比例：静止物体为 1；同向移动的物体小于 1（仍在里程 s 处与本车平齐）
  const RATIO = { cyclist: 1 - 4.5 / CRUISE, lead_brake: 1 - 9 / CRUISE };
  const PASS_M = 8;                              // 驶过参考点多少米算「通过」
  // 眼动判定用的参考点：该看的那个位置（相对线索物体原点，米）。视线与它的夹角 ≤ eye.tolDeg 算看向
  const REF = {
    parked_front: c => (c.side.includes('right') ? [1.9, 0.9, -0.6] : [-2.4, 0.9, -1.6]),
    bus_stop: c => (c.side.includes('right') ? [1.9, 0.9, -0.8] : [-12.9, 1.0, 0]),
    blind_junction: c => (c.side === 'right' ? [5, 1.0, 0] : [-15.5, 1.0, 0]),
    door_zone: () => [1.95, 1.0, 0.4], cyclist: () => [1.35, 1.1, 0], lead_brake: () => [-3.5, 0.9, -9.5],
  };
  const E = CONFIG.eye, _v = new THREE.Vector3();
  function refAngle(c) {                         // 视线与参考点的夹角，以及参考点的方位（度）
    const r = c.ref || (c.ref = REF[c.type](c));
    _v.set(r[0] + world.position.x, r[1], (c.obj ? c.obj.position.z : -1e3) + r[2]).sub(head.local);
    const yaw = Math.atan2(_v.x, -_v.z) * 180 / Math.PI, pitch = Math.atan2(_v.y, Math.hypot(_v.x, _v.z)) * 180 / Math.PI;
    _v.normalize(); return { ang: Math.acos(Math.max(-1, Math.min(1, _v.dot(gaze.dir)))) * 180 / Math.PI, yaw, pitch };
  }
  const useEye = c => E.lookBy === 'eye' || (E.lookBy === 'auto' && c.winN > 0 && c.eyeN > 0.5 * c.winN);

  const cues = list.map(c => ({ ...c, segment: segOf(c.sEff), state: 'wait', obj: null, dwell: 0, looked: false, tLook: null, tArrive: null,
    dwellEye: 0, lookedEye: false, tLookEye: null, eyeN: 0, winN: 0, minAng: 999, refYaw: 0, refPitch: 0,
    hintChecked: false, anticipated: 0, hint: 0, check: 0, faded: 0, driverState: '', onPhone: 0, hazardOverlap: 0, acting: false }));
  let idx = 0;                                   // 第一个还没结束的线索
  const center = side => C.bearings[side];
  const inSector = c => {
    const aoi = aoiOf(head.yaw, head.pitch);
    return Math.abs(head.yaw - center(c.side)) <= C.tolDeg && head.pitch >= C.pitchRange[0] && head.pitch <= C.pitchRange[1] && aoi !== 'phone' && aoi !== 'center_screen';
  };
  let current = null;                            // 时间窗打开着的线索

  // ── 方案 C 的提示：仪表台灯带上四个方位的显示位 + 视野下缘光带（HUD）──
  const COL = '#d6f5f9';                         // 白青色，静止，不闪
  const stripMat = new THREE.MeshBasicMaterial({ color: 0x1d4047, toneMapped: false });
  const SP = [[-0.54, 1.05, 0.10], [-0.54, 1.03, -0.30], [-0.54, 1.0, -0.80], [-0.5, 0.995, -1.08], [0.37, 0.995, -1.14], [1.24, 0.995, -1.08], [1.28, 1.0, -0.80], [1.28, 1.02, -0.30], [1.28, 1.03, 0.10]].map(p => new THREE.Vector3(...p));
  for (let i = 0; i < SP.length - 1; i++) {      // 灯带本体：沿风挡下沿和两侧窗台的一条暗线，三个方案都有
    const a = SP[i], b = SP[i + 1], seg = new THREE.Mesh(new THREE.CylinderGeometry(0.006, 0.006, a.distanceTo(b), 6), stripMat);
    seg.position.copy(a).add(b).multiplyScalar(0.5); seg.lookAt(b); seg.rotateX(Math.PI / 2); cockpit.add(seg);
  }
  const BADGE = { 'left': [[-0.52, 1.08, -0.19], 0.085], 'front-left': [[-0.52, 1.05, -0.74], 0.13], 'front-right': [[0.78, 1.07, -1.11], 0.19], 'right': [[1.26, 1.08, -0.46], 0.19] };
  const badges = {};
  for (const [side, [pos, w]] of Object.entries(BADGE)) {
    const b = canvasPanel(w, w * 0.6, 256, 154, { depthTest: false, renderOrder: 8 });
    b.mesh.position.set(...pos); b.mesh.lookAt(0, EYE, 0); b.mesh.visible = false; cockpit.add(b.mesh); badges[side] = b;
  }
  // 方位氛围灯（方案 B、C）：仪表台—窗台灯带上，线索方位那一段亮起白青色（量产车的「主动氛围灯」可在对应一侧点亮，如盲区提醒）
  const glows = {};
  for (const [side, [pos]] of Object.entries(BADGE)) {
    const p = new THREE.Vector3(...pos); let best = null;
    for (let i = 0; i < SP.length - 1; i++) {
      const a = SP[i], b = SP[i + 1], ab = b.clone().sub(a), t = Math.max(0, Math.min(1, p.clone().sub(a).dot(ab) / ab.lengthSq())), q = a.clone().add(ab.multiplyScalar(t)), d = q.distanceTo(p);
      if (!best || d < best.d) best = { d, q, dir: SP[i + 1].clone().sub(SP[i]).normalize() };
    }
    const g = new THREE.Mesh(new THREE.CylinderGeometry(0.011, 0.011, 0.42, 8), new THREE.MeshBasicMaterial({ color: 0xd6f5f9, toneMapped: false }));
    g.position.copy(best.q); g.quaternion.setFromUnitVectors(new THREE.Vector3(0, 1, 0), best.dir); g.visible = false; cockpit.add(g); glows[side] = g;
  }
  let disp = { mode: null, cue: null, until: 0 }, dispKey = '';
  const streak = {}, faded = new Set();
  function syncBadges() {
    const key = disp.mode ? `${disp.mode}|${disp.cue.id}` : '';
    if (key === dispKey) return key; dispKey = key;
    for (const [side, g] of Object.entries(glows)) g.visible = !!(disp.mode && C.ambient && isAR() && disp.cue.side === side);
    for (const [side, b] of Object.entries(badges)) {
      const on = disp.mode && C.sillBadges && isAR() && disp.cue.side === side; b.mesh.visible = !!on; if (!on) continue;
      const c = b.ctx; c.clearRect(0, 0, 256, 154); drawBadge(c, 128, 77, 240, 138, COL);
      if (disp.mode === 'glyph') drawGlyph(c, disp.cue.type, 128, 77, 44, COL); else drawCheck(c, 128, 77, 40, COL);
      b.tex.needsUpdate = true;
    }
    return key;
  }
  // ── 方案 A：系统解释。中控屏弹出周围环境示意图（俯视：车道、本车、线索物体，线索位置用琥珀色圈标出），右侧两行说明「车在做什么、因为什么」，
  //    同时响两声提示音；每次都解释。量产车的辅助驾驶可视化多在中控屏上，这是要人把视线移到屏幕上的做法 ──
  const SIDE_TXT = { left: '左侧', 'front-left': '左前方', 'front-right': '右前方', right: '右侧' };
  const SR = { cx: 138, egoY: 262, mPx: 13, zPx: 3.1, maxZ: 70 };       // 示意图的比例：横向每米 13 px，纵向每米 3.1 px
  const SR_BODY = {                                                      // 线索物体在示意图里的轮廓：[中心横向 m, 宽 m, 长 m, 相对参考点的纵向偏移 m]
    parked_front: c => (c.side.includes('right') ? [[3.0, 2.2, 5.6, 3.4]] : [[-3.5, 2.0, 4.6, 3.9]]),
    bus_stop: c => (c.side.includes('right') ? [[3.1, 2.6, 10, 5.8]] : [[-7.2, 2.4, 6, 0]]),
    blind_junction: c => (c.side === 'right' ? [[5.4, 5, 9, 7]] : [[-7.4, 3, 9, 7]]),
    door_zone: () => [[3.0, 1.9, 4.5, -0.4]], cyclist: () => [[1.35, 0.6, 1.8, 0]], lead_brake: () => [[-3.5, 1.9, 4.5, 0], [-3.5, 1.9, 4.5, -9.5]],
  };
  function drawOnCenter(c, W, H, cam) {
    if (disp.mode !== 'glyph' || !isExplain() || !disp.cue) return false;
    const q = disp.cue, r = q.ref || (q.ref = REF[q.type](q)), dist = Math.max(0, Math.min(SR.maxZ, q.dist ?? 0));
    if (cam && q.obj) {   // 中控屏是第三人称画面时：在画面里线索的位置画琥珀色圈，下方一条说明
      q.obj.updateMatrixWorld(); _w.set(r[0], r[1], r[2]).applyMatrix4(q.obj.matrixWorld).project(cam);
      const inFront = _w.z < 1, px = Math.max(22, Math.min(W - 22, (_w.x + 1) / 2 * W)), py = Math.max(22, Math.min(H - 122, (1 - _w.y) / 2 * H));
      c.save();
      if (inFront) {
        c.fillStyle = 'rgba(245,166,35,0.25)'; c.beginPath(); c.arc(px, py, 24, 0, Math.PI * 2); c.fill();
        c.strokeStyle = '#f5a623'; c.lineWidth = 4; c.beginPath(); c.arc(px, py, 16, 0, Math.PI * 2); c.stroke();
      }
      c.fillStyle = 'rgba(13,17,20,0.86)'; c.beginPath(); c.roundRect(12, H - 104, W - 24, 92, 14); c.fill();
      c.fillStyle = '#f5a623'; c.fillRect(28, H - 88, 5, 60);
      c.textAlign = 'left'; c.textBaseline = 'middle';
      c.fillStyle = '#e8eef2'; c.font = `bold 30px ${FONT}`; c.fillText(CONFIG.explain.action[q.action] || '车辆正在预防', 46, H - 74);
      c.fillStyle = '#c9d3da'; c.font = `24px ${FONT}`; c.fillText(CONFIG.explain.reason[`${q.type}|${q.side}`] || `${SIDE_TXT[q.side]}有${CUE_NAMES[q.type]}`, 46, H - 38);
      c.restore(); return true;
    }
    const X = m => SR.cx + Math.max(-9.6, Math.min(8.4, m)) * SR.mPx, Y = z => SR.egoY - z * SR.zPx;
    c.save(); c.fillStyle = '#0f1418'; c.fillRect(0, 0, W, H);
    c.beginPath(); c.rect(0, 0, 262, H); c.clip();
    c.fillStyle = '#1b2228'; c.fillRect(X(-5.25), 0, X(1.75) - X(-5.25), H);                           // 路面：本车道 + 左侧车道
    c.fillStyle = '#242c33'; c.fillRect(X(1.75), 0, X(4.4) - X(1.75), H);                              // 右侧停车带 / 人行道
    c.strokeStyle = '#5c6a75'; c.lineWidth = 2; c.setLineDash([12, 12]); c.lineDashOffset = -(S.s * SR.zPx) % 24;
    c.beginPath(); c.moveTo(X(-1.75), 0); c.lineTo(X(-1.75), H); c.stroke(); c.setLineDash([]);
    c.strokeStyle = '#8a7a35'; c.beginPath(); c.moveTo(X(-5.25), 0); c.lineTo(X(-5.25), H); c.stroke();
    c.strokeStyle = '#5c6a75'; c.beginPath(); c.moveTo(X(1.75), 0); c.lineTo(X(1.75), H); c.stroke();
    for (const [bx, bw, bl, dz] of SR_BODY[q.type](q)) {                                               // 线索物体：灰色轮廓
      c.fillStyle = '#56636e'; c.beginPath(); c.roundRect(X(bx) - bw * SR.mPx / 2, Y(dist + dz) - bl * SR.zPx / 2, bw * SR.mPx, bl * SR.zPx, 4); c.fill();
    }
    const px = X(r[0]), py = Y(dist - r[2]);                                                           // 该注意的位置：琥珀色圈
    c.fillStyle = 'rgba(245,166,35,0.22)'; c.beginPath(); c.arc(px, py, 20, 0, Math.PI * 2); c.fill();
    c.strokeStyle = '#f5a623'; c.lineWidth = 3; c.beginPath(); c.arc(px, py, 13, 0, Math.PI * 2); c.stroke();
    c.fillStyle = '#f5a623'; c.beginPath(); c.arc(px, py, 4, 0, Math.PI * 2); c.fill();
    c.fillStyle = '#e8eef2'; c.beginPath(); c.roundRect(X(0) - 12, SR.egoY - 6, 24, 44, 7); c.fill();      // 本车
    c.fillStyle = '#3cc6d6'; c.beginPath(); c.roundRect(X(0) - 8, SR.egoY + 2, 16, 12, 3); c.fill();
    c.restore(); c.save();
    c.fillStyle = '#12171b'; c.fillRect(262, 0, W - 262, H); c.strokeStyle = '#2b3a44'; c.lineWidth = 2; c.beginPath(); c.moveTo(262, 0); c.lineTo(262, H); c.stroke();
    c.textAlign = 'left'; c.textBaseline = 'middle';
    c.fillStyle = '#3cc6d6'; c.font = `bold 19px ${FONT}`; c.fillText('辅助驾驶', 278, 44);
    c.fillStyle = '#e8eef2'; c.font = `bold 27px ${FONT}`; c.fillText(CONFIG.explain.action[q.action] || '车辆正在预防', 278, 116);
    const why = CONFIG.explain.reason[`${q.type}|${q.side}`] || `${SIDE_TXT[q.side]}有${CUE_NAMES[q.type]}`;
    c.fillStyle = '#f5a623'; c.fillRect(278, 158, 4, 30);
    c.fillStyle = '#c9d3da'; c.font = `20px ${FONT}`; c.fillText(why.slice(0, 10), 290, 174);
    c.restore(); return true;
  }
  const centerKeyOf = () => (disp.mode === 'glyph' && isExplain() && disp.cue ? `${disp.cue.id}|${Math.round((disp.cue.dist ?? 0) / 1.5)}` : '');

  // ── 方案 B、C：车外 AR，显示的是智能驾驶系统自己的判断（不是导航）──
  // ① 看不见的区域：传感器被挡住的地方（淡紫半透明体，穿过遮挡物显示）
  // ② 可能出来的东西：人或车可能从哪里、往哪走（琥珀色虚线箭头，起点一个小圈）
  // ③ 车的应对：本车接下来的轨迹（青白色路面带；减速时画越来越密的横纹，让行时轨迹向一侧弯）
  // 线索上方挂一个类型图标，和 HUD 小卡对应。HUD 小卡只给「是什么 + 车在做什么」，不给距离。
  function drawOnHud(c, W, H) {
    if (!disp.mode || !isAR()) return;
    const q = disp.cue, left = q.side.includes('left'), sgn = left ? -1 : 1, cx = left ? 300 : W - 300, cy = H / 2 + 4;
    c.save();
    c.fillStyle = 'rgba(8,18,22,0.62)'; c.beginPath(); c.roundRect(cx - 150, cy - 112, 300, 224, 26); c.fill();
    c.strokeStyle = 'rgba(214,245,249,0.55)'; c.lineWidth = 3; c.stroke();
    if (disp.mode === 'glyph') drawGlyph(c, q.type, cx, cy, 62, '#ffd27a');   // 看什么：线索类型（琥珀色）。车的动作不在这里，在仪表上（三组共有）
    else drawCheck(c, cx, cy, 56, COL);                                         // 只有 C：人先看到了
    c.strokeStyle = COL; c.lineWidth = 9; c.lineCap = 'round'; c.lineJoin = 'round';    // 方位箭头：前方一道，侧方两道
    for (let k = 0; k < (q.side.startsWith('front') ? 1 : 2); k++) {
      const ax = cx + sgn * (182 + k * 26); c.beginPath(); c.moveTo(ax - sgn * 12, cy - 36); c.lineTo(ax + sgn * 12, cy); c.lineTo(ax - sgn * 12, cy + 36); c.stroke();
    }
    c.restore();
  }
  const SYS = 0xd6f5f9, ACTOR = 0xffc861, UNSEEN = 0xb9c2ff;
  const amat = (color, o, depthTest = true) => new THREE.MeshBasicMaterial({ color, transparent: true, opacity: o, depthTest, depthWrite: false, toneMapped: false, side: THREE.DoubleSide });
  // 每类线索的几何，线索物体本地坐标（米）：x 向右为正，z 向车头方向为负。hide = 看不见的区域，path = 可能的移动路线，zone = 地面上的危险范围
  const AR_GEO = {
    parked_front: c => c.side.includes('right') ? { hide: [[3.95, -1.2], [6, -1.2], [6, 5], [3.95, 5]], path: [[4.8, -0.7], [0.9, -0.7]] }
                                                : { hide: [[-4.6, -4.2], [-9, -4.2], [-9, 4.6], [-4.6, 4.6]], path: [[-7.5, -3.2], [-0.9, -3.2]] },
    bus_stop: c => c.side.includes('right') ? { hide: [[4.35, -0.2], [6.2, -0.2], [6.2, 10.8], [4.35, 10.8]], path: [[4.9, -0.8], [0.9, -0.8]] }
                                            : { path: [[-12.6, 0], [-1.2, 0]] },
    blind_junction: c => c.side === 'right' ? { hide: [[2.6, 3.4], [16, 3.4], [16, -3.4], [7, -3.4]], path: [[13, 1.6], [1.4, 1.6]] }
                                            : { hide: [[-13.1, 3.4], [-28, 3.4], [-28, -3.4], [-19, -3.4]], path: [[-25, -1.6], [-5.5, -1.6]] },
    door_zone: () => ({ zone: [[2.05, -0.4], [1.0, -0.2], [1.0, 1.3], [2.05, 1.3]], path: [[2.0, 0.6], [1.0, 0.6]] }),
    cyclist: () => ({ path: [[1.35, -0.2], [1.15, -2.5], [0.5, -5]] }),
    lead_brake: () => ({ path: [[-3.5, -2.7], [-2.7, -5.5], [-0.9, -8.5]] }),
  };
  const shapeOf = pts => { const sh = new THREE.Shape(); pts.forEach(([x, z], i) => (i ? sh.lineTo(x, -z) : sh.moveTo(x, -z))); return sh; };
  function buildAR(q) {                                                     // 每条线索第一次显示时建一次，挂在线索物体上
    const g = AR_GEO[q.type](q), grp = new THREE.Group();
    if (g.hide) {
      const vol = new THREE.Mesh(new THREE.ExtrudeGeometry(shapeOf(g.hide), { depth: 1.6, bevelEnabled: false }), amat(UNSEEN, 0.16, false));
      vol.rotation.x = -Math.PI / 2; vol.position.y = 0.14; vol.renderOrder = 7; grp.add(vol);
      const edge = new THREE.LineSegments(new THREE.EdgesGeometry(vol.geometry), new THREE.LineBasicMaterial({ color: UNSEEN, transparent: true, opacity: 0.75, depthTest: false, toneMapped: false }));
      edge.rotation.copy(vol.rotation); edge.position.copy(vol.position); edge.renderOrder = 7; grp.add(edge);
    }
    if (g.zone) {
      const z = new THREE.Mesh(new THREE.ShapeGeometry(shapeOf(g.zone)), amat(ACTOR, 0.35)); z.rotation.x = -Math.PI / 2; z.position.y = 0.2;
      z.material.polygonOffset = true; z.material.polygonOffsetFactor = -4; z.renderOrder = 6; grp.add(z);
    }
    const arrow = new THREE.Group(); arrow.position.y = 1.0; grp.add(arrow);   // 竖着的虚线箭头，远处按距离加粗
    const P = g.path, dm = amat(ACTOR, 0.95, false);
    for (let i = 0; i < P.length - 1; i++) {
      const [x0, z0] = P[i], [x1, z1] = P[i + 1], len = Math.hypot(x1 - x0, z1 - z0), ang = Math.atan2(-(z1 - z0), x1 - x0), last = i === P.length - 2;
      for (let d = 0; d < len - (last ? 0.7 : 0); d += 0.95) {
        const l = Math.min(0.6, len - (last ? 0.7 : 0) - d), m = new THREE.Mesh(new THREE.PlaneGeometry(l, 0.16), dm);
        const u = (d + l / 2) / len; m.position.set(x0 + (x1 - x0) * u, 0, z0 + (z1 - z0) * u); m.rotation.y = ang; m.renderOrder = 8; arrow.add(m);
      }
      if (last) {
        const tri = new THREE.Shape(); tri.moveTo(0, 0); tri.lineTo(-0.7, 0.32); tri.lineTo(-0.7, -0.32); tri.lineTo(0, 0);
        const h = new THREE.Mesh(new THREE.ShapeGeometry(tri), dm); h.position.set(x1, 0, z1); h.rotation.y = ang; h.renderOrder = 8; arrow.add(h);
      }
    }
    const ring = new THREE.Mesh(new THREE.RingGeometry(0.22, 0.32, 24), dm); ring.position.set(P[0][0], 0, P[0][1]); ring.renderOrder = 8; arrow.add(ring);
    q.ar = { grp, arrow, ring };
    return q.ar;
  }
  // 本车的应对：路面轨迹带，挂在座舱上（随车走），长度伸到线索处
  const plan = new THREE.Group(); plan.visible = false; cockpit.add(plan);
  const CAR_X = ctx.CAR_CX ?? 0.37;
  function carpet(shift) {                                                    // shift：轨迹末端横向偏移（米，0 = 直行减速）
    const g = new THREE.Group(), N = 24, xs = t => CAR_X + shift * (t * t * (3 - 2 * t)), fill = amat(SYS, 0.22), line = amat(SYS, 0.9);
    for (let i = 0; i < N; i++) {
      const t0 = i / N, t1 = (i + 1) / N, xm = (xs(t0) + xs(t1)) / 2;
      const f = new THREE.Mesh(new THREE.PlaneGeometry(1.8, 1 / N), fill); f.rotation.x = -Math.PI / 2; f.position.set(xm, 0, -(t0 + t1) / 2); g.add(f);
      for (const e of [-0.9, 0.9]) { const l = new THREE.Mesh(new THREE.PlaneGeometry(0.12, 1 / N), line); l.rotation.x = -Math.PI / 2; l.position.set(xm + e, 0.002, -(t0 + t1) / 2); g.add(l); }
    }
    if (!shift) for (const t of [0.18, 0.4, 0.56, 0.68, 0.77, 0.84, 0.9, 0.95, 0.99]) {   // 减速：横纹越来越密
      const b = new THREE.Mesh(new THREE.PlaneGeometry(1.5, 0.006), line); b.rotation.x = -Math.PI / 2; b.position.set(CAR_X, 0.003, -t); g.add(b);
    }
    g.traverse(m => { if (m.material) { m.material.polygonOffset = true; m.material.polygonOffsetFactor = -4; m.renderOrder = 6; } });
    g.visible = false; plan.add(g); return g;
  }
  const carpets = { slow: carpet(0), left: carpet(-0.8), right: carpet(0.8) };
  let arCue = null;
  function syncAR() {                                                                          // 每帧：把标注放到当前线索上
    const on = C.worldAR && disp.mode === 'glyph' && isAR() && disp.cue && disp.cue.obj;   // 车外 AR 体（概念演示，量产 AR-HUD 视场做不到，默认关）
    if (!on) { if (arCue) { if (arCue.ar && arCue.ar.grp.parent) arCue.ar.grp.parent.remove(arCue.ar.grp); arCue = null; } plan.visible = false; return; }
    const q = disp.cue, r = q.ref || REF[q.type](q);
    if (arCue !== q) {
      if (arCue && arCue.ar && arCue.ar.grp.parent) arCue.ar.grp.parent.remove(arCue.ar.grp);
      const a = q.ar || buildAR(q); q.obj.add(a.grp); a.grp.add(tag.mesh); arCue = q;
      const c = tag.ctx; c.clearRect(0, 0, 256, 154); drawBadge(c, 128, 77, 240, 138, '#ffd27a'); drawGlyph(c, q.type, 128, 77, 44, '#ffd27a'); tag.tex.needsUpdate = true;
      for (const [k, g] of Object.entries(carpets)) g.visible = k === q.action;
    }
    // 远处的箭头和图标按距离放大，让它们在视野里保持能看清的大小
    q.obj.updateMatrixWorld(); _w.set(r[0], r[1], r[2]).applyMatrix4(q.obj.matrixWorld);
    const d = Math.hypot(_w.x - head.local.x, _w.z - head.local.z), k = Math.max(1, d / 18);
    q.ar.arrow.scale.y = k; q.ar.ring.scale.setScalar(Math.min(k, 2.5));
    tag.mesh.position.set(r[0], 2.4 + 0.6 * k, r[2]); tag.mesh.scale.setScalar(Math.max(1, d / 28));
    tag.mesh.rotation.y = Math.atan2(head.local.x - _w.x, head.local.z - _w.z);
    q.ar.ring.rotation.y = tag.mesh.rotation.y;
    plan.visible = true; plan.position.set(0, 0.16, -7); plan.scale.set(1, 1, Math.max(2, (q.dist || 0) - 7));   // 从车头前 7 米伸到线索处
  }
  const tag = canvasPanel(0.9, 0.54, 256, 154, { depthTest: false, renderOrder: 9 });
  const _w = new THREE.Vector3();
  function cueSound(c, shown) {                                                                // 提示音、语音：只在实时速度下真的出声，日志照记
    const live = S.timeScale <= 1.01 && !S.sim;
    if (shown === 'glyph' && isExplain()) { if (live && AUDIO) AUDIO.chime(); logEvent('cue_sound', c.id, c.type, 'chime', ''); }
    if (!hasVoice()) return;
    const V = CONFIG.voice;
    const key = shown === 'glyph' ? `${c.type}_${c.side}` : shown === 'check' && V.ack ? 'ack' : '';
    if (!key) return;
    const text = key === 'ack' ? V.ack : V.lines[`${c.type}|${c.side}`];
    const src = live && AUDIO ? AUDIO.say(key, text) : 'muted';
    logEvent('cue_voice', c.id, c.type, key, `src=${src};text=${text};est_sec=${(text.length / 4.5 / V.rate).toFixed(1)}`);
  }

  function finish(c) {
    c.state = 'done';
    if (c.acting) { S.prevDv = 0; S.prevDx = 0; }   // 过后恢复原车速和位置
    if (disp.cue === c && disp.mode === 'glyph') disp = { mode: null, cue: null, until: 0 };
    const rel0 = (f, t) => (f && c.tArrive != null ? (t - c.tArrive).toFixed(2) : '');
    const byEye = useEye(c), lookedHead = c.looked, relEye = rel0(c.lookedEye, c.tLookEye);
    if (byEye) { c.looked = c.lookedEye; c.tLook = c.tLookEye; }   // 「是否看向」按这次用的判定方式；两种结果都另外记一列
    const rel = rel0(c.looked, c.tLook);
    LOG.cues.push([c.id, c.type, c.segment, c.side, c.hint, +c.looked, rel, c.anticipated, c.faded, c.driverState, c.onPhone,
      Math.round(c.sEff), c.action, S.cond, c.check, c.hazardOverlap, c.tArrive != null ? c.tArrive.toFixed(2) : '',
      byEye ? 'eye' : 'head', +lookedHead, +c.lookedEye, relEye, c.winN ? (c.eyeN / c.winN).toFixed(2) : '', c.minAng < 999 ? c.minAng.toFixed(1) : ''].join(','));
    logEvent('cue_pass', c.id, c.type, +c.looked, `seg=${c.segment};side=${c.side}`);
    if (current === c) current = null;
  }

  function step(dt) {
    if (disp.mode === 'check' && S.simT >= disp.until) disp = { mode: null, cue: null, until: 0 };
    while (idx < cues.length && cues[idx].state === 'gone') idx++;
    for (let i = idx; i < cues.length; i++) {
      const c = cues[i], dist = c.sEff - S.s, ratio = RATIO[c.type] ?? 1;
      if (dist > C.spawnAheadM) break;
      if (c.state === 'wait' && dist < 0) { c.state = 'gone'; continue; }   // 从中途开始（录像模式）时，已经过去的线索直接跳过
      if (!c.obj && c.state !== 'gone') { c.obj = builders[c.type](c); world.add(c.obj); }
      if (c.obj) {
        c.obj.position.z = -dist * ratio;
        if (c.obj.position.z > 45) { world.remove(c.obj); c.obj = null; c.state = c.state === 'done' ? 'gone' : c.state; if (c.state === 'gone') continue; }
      }
      if (c.state === 'gone' || c.state === 'done') continue;
      const tta = dist / Math.max(S.egoSpeed, 2);
      if (c.state === 'wait' && tta <= C.windowBeforeSec) {
        c.state = 'open'; current = c;
        if (S.egoSpeed < S.egoTarget - 0.5 || S.egoTarget < CRUISE - 0.01 || Math.abs(S.egoXBase) > 0.05) c.hazardOverlap = 1;   // 车还在从危险事件中恢复车速或回到原车道
        logEvent('cue_window', c.id, c.type, c.side, `seg=${c.segment};s=${Math.round(c.sEff)};action=${c.action}`);
      }
      if (c.state !== 'open') continue;
      c.tta = tta; c.dist = dist;
      if (activeHazard()) c.hazardOverlap = 1;   // 时间窗内出现「请接管」事件：分析时剔除
      // 「看向」：头部朝向在方位 ±tolDeg 内连续 dwellSec
      c.dwell = inSector(c) ? c.dwell + dt : 0;
      if (!c.looked && c.dwell >= C.dwellSec) { c.looked = true; c.tLook = S.simT - c.dwell; logEvent('cue_look', c.id, c.type, tta.toFixed(2), `src=head;yaw=${head.yaw.toFixed(1)}`); }
      // 眼动判定：视线落在线索参考点附近连续 eye.dwellSec（只在眼动数据有效时计）
      c.winN++; const ra = refAngle(c); c.refYaw = ra.yaw; c.refPitch = ra.pitch;
      if (eye.valid) {
        c.eyeN++; if (ra.ang < c.minAng) c.minAng = ra.ang;
        const ecc = Math.hypot(ra.yaw, ra.pitch);                       // 线索偏离正前方多少度
        c.dwellEye = ecc >= E.minEccDeg && ra.ang <= Math.min(E.tolDeg, ecc / 2) ? c.dwellEye + dt : 0;
        if (!c.lookedEye && c.dwellEye >= E.dwellSec) { c.lookedEye = true; c.tLookEye = S.simT - c.dwellEye; logEvent('cue_look', c.id, c.type, tta.toFixed(2), `src=eye;ang=${ra.ang.toFixed(1)}`); }
      } else c.dwellEye = 0;
      // 提示时刻（预防动作前 hintLeadSec 秒）：记下此刻的状态；只在 A、B、C 的第二段显示
      if (!c.hintChecked && tta <= C.actionLeadSec + C.hintLeadSec) {
        c.hintChecked = true; c.anticipated = +(useEye(c) ? c.lookedEye : c.looked); c.driverState = dms.state; c.onPhone = +(aoiOf(gaze.yaw, gaze.pitch) === 'phone');
        let shown = 'none';
        if ((isExplain() || isAR()) && S.segment === 2 && c.segment === 2 && CONFIG.confidence >= 0.8 && !c.hazardOverlap) {
          if (isExplain() || isGuide()) { c.hint = 1; shown = 'glyph'; disp = { mode: 'glyph', cue: c, until: 0 }; }   // A、B：不管看没看到，每次都提示
          else if (faded.has(c.type)) { c.faded = 1; shown = 'faded'; }                 // 这一类已经学会，不再提示
          else if (c.anticipated) {                                                // 人先看到了：不显示图形，只给对勾
            c.check = 1; shown = 'check'; disp = { mode: 'check', cue: c, until: S.simT + C.checkSec };
            streak[c.type] = (streak[c.type] || 0) + 1;
            if (streak[c.type] >= C.fadeAfter) { faded.add(c.type); logEvent('cue_faded', c.id, c.type, streak[c.type], ''); }
          } else { c.hint = 1; shown = 'glyph'; disp = { mode: 'glyph', cue: c, until: 0 }; streak[c.type] = 0; }
        }
        logEvent('cue_hint', c.id, c.type, shown, `anticipated=${c.anticipated};state=${c.driverState};phone=${c.onPhone};seg=${c.segment}`);
        cueSound(c, shown);
      }
      // 预防动作：三个方案都执行，与被试是否看向无关
      if (!c.acting && tta <= C.actionLeadSec) {
        c.acting = true;
        if (c.action === 'slow') S.prevDv = C.slowKmh / 3.6; else S.prevDx = (c.action === 'left' ? -1 : 1) * C.lateralM;
        logEvent('cue_action', c.id, c.type, c.action, `tta=${tta.toFixed(2)};looked=${+c.looked}`);
      }
      if (c.tArrive == null && dist <= 0) { c.tArrive = S.simT; logEvent('cue_arrive', c.id, c.type, c.side, ''); }
      if (dist <= -PASS_M) finish(c);
    }
  }

  return {
    step, cues, warn,
    now: () => (current ? { id: current.id, display: disp.mode || '', open: true, tta: current.tta ?? C.windowBeforeSec, side: current.side, segment: current.segment, type: current.type, action: current.action, refYaw: current.refYaw, refPitch: current.refPitch } : { id: '', display: disp.mode || '' }),
    display: () => { syncAR(); return { mode: disp.mode, key: syncBadges() }; },
    drawOnHud, drawOnCenter, centerKey: centerKeyOf, faded, streak, _ar: { plan, carpets },
  };
}
