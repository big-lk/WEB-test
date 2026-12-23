import { T, T as tr } from './i18n.js';
// 分区、灯环编码、路线规划。纯逻辑，不依赖三维。
// 方向一律以「刷牙的人自己」的左右为准。

const JAW = { u: T('上', '上', 'Upper'), d: T('下', '下', 'Lower') }, SIDE = { l: T('左', '左奥', 'left'), f: T('前', '前歯', 'front'), r: T('右', '右奥', 'right') };
export const FACE = { o: T('外侧', '外側', 'outer'), i: T('内侧', '内側', 'inner'), c: T('咬合面', '噛む面', 'chewing') };
export const ZONES = ['u-l-o', 'u-f-o', 'u-r-o', 'u-l-i', 'u-f-i', 'u-r-i', 'u-l-c', 'u-r-c', 'd-l-o', 'd-f-o', 'd-r-o', 'd-l-i', 'd-f-i', 'd-r-i', 'd-l-c', 'd-r-c']
  .map((id, i) => ({ id, i, jaw: id[0], side: id[2], face: id[4], name: T(JAW[id[0]] + SIDE[id[2]] + FACE[id[4]], `${JAW[id[0]]}の${SIDE[id[2]]}・${FACE[id[4]]}`, `${JAW[id[0]]} ${SIDE[id[2]]}, ${FACE[id[4]]}`), short: T(JAW[id[0]] + SIDE[id[2]], JAW[id[0]] + SIDE[id[2]], (id[0] === 'u' ? 'Up ' : 'Low ') + SIDE[id[2]]) }));
export const ZI = Object.fromEntries(ZONES.map(z => [z.id, z.i]));

// 灯环在按钮上方。靠刷头的一圈 i = 牙齿内侧，靠手的一圈 o = 牙齿外侧；后牙咬合面占用两圈的同一段。
// 按钮左右两侧各有一处断口（±90°），把每圈分成两个半圈：按钮这一侧 = 上牙，背面 = 下牙。
// a = 绕手柄的角度，0 是按钮方向，正数是按钮朝上时「自己的左手边」。每圈 80 个灯位，断口处 3 个空着。
export const RING_N = 80, STEP = 360 / RING_N, GAP = 9;      // GAP = 断口半宽（度），约 4.2 mm 宽
const ROW = [['l', ''], ['l', 'c'], ['f', ''], ['r', 'c'], ['r', '']], WT = [9, 5, 9, 5, 9]; // 半圈内从左到右五段：左后牙、左咬合、前牙、右咬合、右后牙
const SEG = Object.fromEntries(['u', 'd'].map(j => [j, Object.fromEntries(['i', 'o'].map(r => [r, ROW.map(([s, c]) => ZI[`${j}-${s}-${c || r}`])]))]));
const spread = (hi, lo, w = WT) => { const t = w.reduce((a, b) => a + b); let c = 0; return [hi, ...w.map(v => hi - (hi - lo) * (c += v) / t)]; };
// 每个半圈的分段边界。x = 离半圈正中的角度，左端 +83，右端 -83。平时就是 HOME，左在左、右在右。
export const HOME = spread(83, -83), wrap = a => ((a + 180) % 360 + 360) % 360 - 180;
export const LEDS = Object.fromEntries(['i', 'o'].map(ring => [ring, Array.from({ length: RING_N }, (_, i) => {
  const a = (i - RING_N / 2) * STEP, jaw = Math.abs(a) < 90 ? 'u' : 'd'; return { a, ring, x: wrap(jaw === 'u' ? a : a - 180), jaw, on: Math.abs(Math.abs(a) - 90) > 8.9 };
})]));
const at = (e, x) => { for (let i = 0; i < 4; i++) if (x > e[i + 1]) return i; return 4; };
export const zoneAt = (ring, a, st) => { const jaw = Math.abs(wrap(a)) < 90 ? 'u' : 'd'; return SEG[jaw][ring][at(st?.map?.[jaw] || HOME, wrap(jaw === 'u' ? a : a - 180))]; };
export function segOf(z, st) { const { jaw, side, face } = ZONES[z], i = { l: 0, f: 2, r: 4 }[side] + (face === 'c' ? (side === 'l' ? 1 : -1) : 0), e = st?.map?.[jaw] || HOME; return { ring: face, a: (e[i] + e[i + 1]) / 2 + (jaw === 'u' ? 0 : 180) }; }

// 眼睛在手柄的哪一侧：重力方向加上这一区的平均偏差（度，来自全姿势仿真，右手）
export const UP_EYE = [-24, -12, 26, 2, 4, 5, -7, 13, -21, -7, 23, 3, 5, 5, -5, 11];
// 当前这一段如果本来就露在外面，图不动；转到背面时，五段一起滑到眼睛看得见的 120° 里，左右次序不变，当前段放宽
export function slide(st, eye, k = 1) {
  st.map ||= { u: HOME.slice(), d: HOME.slice() }; const c = st.mode === 'live' && st.cur >= 0 && eye != null ? ZONES[st.cur] : null;
  for (const jaw of 'ud') {
    let to = HOME; if (c && c.jaw === jaw) {
      const x = wrap(eye - (jaw === 'u' ? 0 : 180)), lo = Math.min(51, Math.max(-81, x - 60)), hi = Math.max(lo + 30, Math.min(81, x + 60)), i = SEG[jaw][c.face === 'c' ? 'o' : c.face].indexOf(st.cur);
      if (HOME[i] > hi + 6 || HOME[i + 1] < lo - 6) to = spread(hi, lo, WT.map((w, q) => q === i ? w * 1.8 : w));
    }
    const m = st.map[jaw]; for (let i = 0; i < 6; i++) m[i] += (to[i] - m[i]) * k;
  }
}

export const COL = { todo: [255, 74, 20], done: [22, 214, 138], hot: [255, 255, 255], press: [255, 30, 60], off: [58, 46, 48] };
// 色觉模拟（Machado 等 2009，重度，线性 RGB）
const CVD = {
  d: [[.367322, .860646, -.227968], [.280085, .672501, .047413], [-.011820, .042940, .968881]],
  p: [[.152286, 1.052583, -.204868], [.114503, .786281, .099216], [-.003882, -.048116, 1.051998]],
};
const toL = v => (v /= 255) <= .04045 ? v / 12.92 : ((v + .055) / 1.055) ** 2.4;
const toS = v => 255 * (v <= .0031308 ? 12.92 * v : 1.055 * Math.max(0, v) ** (1 / 2.4) - .055);
export function cvd(rgb, type) {
  const M = CVD[type]; if (!M) return rgb;
  const l = rgb.map(toL);
  return M.map(r => Math.min(255, Math.max(0, toS(Math.min(1, Math.max(0, r[0] * l[0] + r[1] * l[1] + r[2] * l[2]))))));
}

// 一颗灯的颜色和亮度 [r, g, b, 亮度]
// 正在刷：只有对应的那一段最亮并闪烁，刷够了变绿。其余各段照常显示进度，压暗。
export function ledColor(led, st, t) {
  const pulse = .5 + .5 * Math.sin(t * Math.PI * 2 * 1.4), slow = .5 + .5 * Math.sin(t * Math.PI * .9);
  if (!led.on) return [0, 0, 0, 0];
  if (st.mode === 'press') return [...COL.press, .12 + .88 * pulse];
  if (st.mode === 'recap' && st.prog.every(p => p >= .97)) return [...COL.done, .45 + .4 * slow];
  const e = st.map?.[led.jaw] || HOME, i = at(e, led.x), z = SEG[led.jaw][led.ring][i], p = st.prog[z], done = p >= .97;
  if (st.mode === 'recap') return done ? [...COL.done, .14] : [...COL.todo, .5 + .4 * slow];
  if (z === st.cur) return st.unsure ? [...COL.hot, .12 + .6 * pulse] : [...(done ? COL.done : COL.todo), .45 + .55 * pulse];
  return done ? [...COL.done, .24] : [...COL.todo, .15];
}

/* ---------- 习惯与路线 ---------- */
// 典型时间分布：外侧 72.1 s、内侧 27.1 s（Winterfeld 等 2015，101 名 18 岁青年）。
// 咬合面没有同一口径的数值，按总时长 156 s 减去两者的差额估计。
const base = { o: 72.1 / 6, i: 27.1 / 6, c: (156 - 72.1 - 27.1) / 4 };
export const HABITS = {
  typical: { name: T('典型习惯', '典型的な癖', 'Typical'), note: T('外侧刷得多，内侧常常带过', '外側が多く、内側は軽く済ませがち', 'Mostly outer surfaces; inner ones get a quick pass'), s: ZONES.map(z => base[z.face]) },
  outer: { name: T('几乎不刷内侧', '内側をほぼ磨かない', 'Skips inner'), note: T('外侧和咬合面来回刷，内侧只碰到前牙', '外側と噛む面を往復し、内側は前歯だけ', 'Outer and chewing surfaces only; inner side just at the front'), s: ZONES.map(z => z.face === 'i' ? (z.side === 'f' ? 2 : .6) : z.face === 'c' ? 13 : 13.5) },
  right: { name: T('右后方总漏', '右奥が抜ける', 'Misses back right'), note: T('右手握持，右侧后牙要折手腕', '右手持ちでは右奥で手首が曲がる', 'Right-handed: the back right needs a bent wrist'), s: ZONES.map(z => z.side === 'r' ? base[z.face] * .35 : base[z.face] * 1.1) },
};
export const TARGET = { o: 7.5, i: 8, c: 7 };           // 每区目标秒数，合计 121 s 左右
export const targetOf = i => TARGET[ZONES[i].face];
export const lack = (s, i) => Math.min(1, Math.max(0, 1 - s[i] / targetOf(i)));

// 精确求解：在 16! 种顺序里找总代价最低的一条（Held–Karp 动态规划）
// 代价 = 换手势的转动量 + 让薄弱区越早越好
export function plan(cost, weak, wWeak = 1, pairs = null) {
  const N = 16, F = 1 << N, dp = new Float32Array(F * N).fill(1e9), pre = new Int8Array(F * N).fill(-1);
  const pop = new Uint8Array(F); for (let m = 1; m < F; m++) pop[m] = pop[m >> 1] + (m & 1);
  for (let i = 0; i < N; i++) dp[(1 << i) * N + i] = 0;
  for (let m = 1; m < F; m++) {
    const k = pop[m]; if (k === N) break;
    for (let i = 0; i < N; i++) {
      const v = dp[m * N + i]; if (v > 9e8) continue;
      for (let j = 0; j < N; j++) {
        if (m >> j & 1) continue;
        const nv = v + cost[i][j] + wWeak * weak[j] * k / 15, q = (m | 1 << j) * N + j;
        if (nv < dp[q]) { dp[q] = nv; pre[q] = i; }
      }
    }
  }
  let m = F - 1, b = 0; for (let i = 1; i < N; i++) if (dp[m * N + i] < dp[m * N + b]) b = i;
  const path = []; while (b >= 0) { path.unshift(b); const p = pre[m * N + b]; m ^= 1 << b; b = p; }
  return path;
}
export const pathCost = (path, cost) => path.slice(1).reduce((s, z, i) => s + cost[path[i]][z], 0);

// 平面图上的位置（画布中心为原点，单位 = 画布短边）
export const RINGR = { i: 8.7 / 32.4, o: 12.7 / 32.4, c: 10.7 / 32.4 };
export function segXY(z, st) { const { ring, a } = segOf(z, st), t = (-90 - (ZONES[z].jaw === 'd' ? -a : a)) * Math.PI / 180; return [Math.cos(t) * RINGR[ring], Math.sin(t) * RINGR[ring]]; }
export function zoneXY(x, y, st) { const r = Math.hypot(x, y); return r < 6.5 / 32.4 || r > .5 ? -1 : zoneAt(r < RINGR.c ? 'i' : 'o', (y > 0 ? -1 : 1) * (-90 - Math.atan2(y, x) * 180 / Math.PI), st); }
export function newState() { return { prog: new Array(16).fill(0), cur: -1, mode: 'live', unsure: false, fix: -1 }; }

// 平面灯环：里圈 = 内侧，外圈 = 外侧；上半 = 按钮这面看到的上牙，下半 = 翻过来看到的下牙，两半都是左在左。和三维灯环用同一套数据。
export function drawRing(ctx, w, h, st, t, { cv = null, body = '#262123', rest = '#4a4143', label = false } = {}) {
  const S = Math.min(w, h) / 32.4, T = Math.PI / 180; ctx.clearRect(0, 0, w, h); ctx.save(); ctx.translate(w / 2, h / 2); ctx.lineCap = 'round';
  if (body) { ctx.fillStyle = body; ctx.beginPath(); ctx.arc(0, 0, 16 * S, 0, 7); ctx.fill(); ctx.save(); ctx.clip(); }
  const W = 1.05, seg = (r, a, b) => { ctx.beginPath(); ctx.arc(0, 0, r * S, (-90 - a) * T, (-90 - b) * T); ctx.stroke(); };
  for (const [ring, r] of [['i', 8.7], ['o', 12.7]]) {
    const L = LEDS[ring], n = RING_N, pad = W / 2 / r / T, e = 90 - GAP * 12.7 / r * .8 - pad, col = l => { const [R, B, Q, A] = ledColor(l, st, t); return [...(cv ? cvd([R, B, Q], cv) : [R, B, Q]).map(Math.round), A]; };
    const G = ctx.createConicGradient(-Math.PI / 2, 0, 0), C = L.map(col); for (let i = 0; i <= n; i++) { let k = ((i > n / 4 && i < n * 3 / 4 ? n / 2 + i : n / 2 - i) + n) % n; if (!L[k].on) { const d = [1, -1, 2, -2].find(d => L[(k + d + n) % n].on); k = (k + d + n) % n; } const [R, B, Q, A] = C[k]; G.addColorStop(i / n, `rgba(${R},${B},${Q},${Math.min(1, A * 1.15)})`); }
    ctx.lineWidth = .5 * S; let run = null; // 向四周散开的柔光：同色相邻的灯连成一段一起散
    const put = () => { if (!run) return; ctx.strokeStyle = `rgb(${run.q})`; for (const [b, al] of [[1.6, .8], [4.2, .5]]) { ctx.shadowColor = `rgba(${run.q},${run.A * al})`; ctx.shadowBlur = b * S; const c = run.a > 90 || run.a < -90 ? 1 : 0, f = a => c ? (a > 0 ? Math.max(a, 180 - e) : Math.min(a, e - 180)) : Math.max(-e, Math.min(e, a)); seg(r, f(run.b), f(run.a)); } run = null; };
    for (const [k, l] of L.entries()) { const [R, B, Q, A] = C[k], q = [R, B, Q] + '', v = l.jaw === 'd' ? -l.a : l.a; if (!run || run.q !== q || run.A !== A) { put(); if (A > .05) run = { q, A, a: v, b: v }; } else { run.a = Math.min(run.a, v); run.b = Math.max(run.b, v); } }
    put(); ctx.shadowBlur = 0; ctx.lineWidth = W * S; for (const c of [body ?? '#262123', rest, G]) { ctx.strokeStyle = c; seg(r, e, -e); seg(r, 180 + e, 180 - e); }
  }
  if (label) { ctx.fillStyle = '#b9aeb0'; ctx.font = `500 ${1.7 * S}px system-ui,sans-serif`; ctx.textAlign = 'center'; ctx.textBaseline = 'middle'; ctx.fillText(tr('上牙', '上の歯', 'Upper'), 0, -3 * S); ctx.fillText(tr('下牙', '下の歯', 'Lower'), 0, 3 * S); ctx.fillText(tr('左', '左', 'L'), -4.8 * S, 0); ctx.fillText(tr('右', '右', 'R'), 4.8 * S, 0); }
  if (body) ctx.restore(); ctx.restore();
}
