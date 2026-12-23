import { T } from './i18n.js';
// 震动：四种节奏。时间单位秒；motor = 马达随时间的强弱，taps = [开始, 时长, 强度, 是否渐弱]
import { drawRing, newState, ZI, ZONES, HABITS, targetOf } from './core.js';
const step = (...k) => t => { let v = k[0][1]; for (const [a, b] of k) if (t >= a) v = b; return v; };
export const BUZZ = {
  one: { name: T('一下', '1回', 'One tap'), when: T('这一区刷够了', 'この区画は完了', 'This zone is done'), act: T('换下一区', '次の区画へ', 'Move to the next zone'), len: 1.6, motor: step([0, 1], [.4, 0], [.86, 1]), taps: [[.6, .09, 1]] },
  two: { name: T('两下', '2回', 'Two taps'), when: T('牙刷离嘴，还有漏刷', '口から離したが磨き残しあり', 'Out of the mouth, zones missed'), act: T('看灯，回去补', '光を見て磨き直す', 'Check the light, go back'), len: 1.6, motor: step([0, 1], [.4, 0]), taps: [[.6, .09, 1], [.86, .09, 1]] },
  fast: { name: T('连着震', '連続', 'Rapid taps'), when: T('按得太用力', '押しつけすぎ', 'Pressing too hard'), act: T('松一点，马上停', '力を抜くとすぐ止まる', 'Ease off and it stops'), len: 1.6, motor: step([0, 1], [.4, .35], [1.3, 1]), taps: [[.5, .06, .9], [.64, .06, .9], [.78, .06, .9], [.92, .06, .9], [1.06, .06, .9]] },
  long: { name: T('一长', '長く1回', 'One long'), when: T('16 区都刷够了', '16区画すべて完了', 'All 16 zones done'), act: T('可以收工', 'これで終わり', 'You are finished'), len: 1.6, motor: step([0, 1], [.4, 0]), taps: [[.6, .75, .9, 1]] },
};
export const level = (b, t) => { for (const [a, d, g, f] of b.taps) if (t >= a && t < a + d) return g * (f ? 1 - (t - a) / d : 1); return 0; };
const rec = () => HABITS.typical.s.map((v, i) => Math.min(1, v / targetOf(i)));
function light(id, t) { // 同一时刻灯环的样子
  const s = newState(), z = ZI['u-f-o'];
  if (id === 'one') { s.prog = ZONES.map((_, i) => i < 1 ? 1 : 0); s.prog[z] = t < .4 ? .7 : 1; s.cur = t < .4 ? z : t < .86 ? -1 : ZI['u-r-o']; }
  if (id === 'two') { s.prog = rec(); if (t >= .4) s.mode = 'recap'; }
  if (id === 'fast') { s.prog = ZONES.map((_, i) => i < 4 ? 1 : 0); s.cur = ZI['d-l-o']; if (t >= .4 && t < 1.3) s.mode = 'press'; }
  if (id === 'long') { s.prog = s.prog.map(() => 1); if (t >= .4) s.mode = 'recap'; else { s.prog[z] = .7; s.cur = z; } }
  return s;
}
export function mountBuzz(el, S) {
  el.innerHTML = Object.entries(BUZZ).map(([k, b]) => `<div class="bz" data-k="${k}"><button aria-label="${T('试一下', '試す', 'Try')}: ${b.name}"><svg viewBox="0 0 24 24"><path d="M7 4l13 8-13 8z" fill="currentColor"/></svg></button><div><b>${b.name}</b><span>${b.when}</span><span class="act">${b.act}</span></div><canvas class="tl"></canvas><canvas class="rg" width="360" height="222"></canvas></div>`).join('');
  const rows = [...el.children].map(r => ({ k: r.dataset.k, r, tl: r.querySelector('.tl'), rg: r.querySelector('.rg'), t0: -9 })); let ac = null, now = 0;
  function sound(b) {
    ac ||= new (window.AudioContext || window.webkitAudioContext)(); ac.resume(); const t = ac.currentTime + .03, o = ac.createOscillator(), g = ac.createGain(), lp = ac.createBiquadFilter(); o.type = 'sawtooth'; o.frequency.value = 130; lp.frequency.value = 420;
    for (let x = 0; x <= b.len; x += .02) g.gain.setTargetAtTime(b.motor(x) * .035, t + x, .008); g.gain.setTargetAtTime(0, t + b.len, .05); o.connect(lp).connect(g).connect(ac.destination); o.start(t); o.stop(t + b.len + .3);
    for (const [a, d, v, f] of b.taps) { const p = ac.createOscillator(), q = ac.createGain(); p.frequency.value = 82; q.gain.setValueAtTime(0, t + a); q.gain.linearRampToValueAtTime(.6 * v, t + a + .006); if (f) q.gain.linearRampToValueAtTime(.02, t + a + d); else q.gain.setValueAtTime(.6 * v, t + a + d - .015); q.gain.linearRampToValueAtTime(0, t + a + d + .015); p.connect(q).connect(ac.destination); p.start(t + a); p.stop(t + a + d + .05); }
  }
  function pattern(b) { const p = []; let c = 0; for (const [a, d] of b.taps) { p.push(Math.round((a - c) * 1000), Math.round(d * 1000)); c = a + d; } return [0, ...p]; }
  for (const w of rows) w.r.querySelector('button').onclick = () => { const b = BUZZ[w.k]; rows.forEach(q => q.t0 = -9); w.t0 = now; sound(b); navigator.vibrate?.(pattern(b)); };
  return t => {
    now = t; const ink = getComputedStyle(el).color, dpr = Math.min(2, devicePixelRatio);
    for (const w of rows) {
      const b = BUZZ[w.k], c = w.tl, W = Math.round(c.clientWidth * dpr), H = Math.round(c.clientHeight * dpr); if (c.width !== W || c.height !== H) { c.width = W; c.height = H; } const x = c.getContext('2d'), on = t - w.t0 < b.len, p = on ? t - w.t0 : -1; x.clearRect(0, 0, W, H); const mid = H / 2, X = s => s / b.len * W;
      x.fillStyle = ink; x.globalAlpha = .32; const g = 5 * dpr; for (let i = 0; i < W; i += g) { const s = i / W * b.len, m = b.motor(s); if (m) { const h = m * H * (.17 + .03 * Math.sin(i * 2.1)); x.beginPath(); x.roundRect(i, mid - h, 2 * dpr, h * 2, dpr); x.fill(); } } x.globalAlpha = .2; x.fillRect(0, mid - dpr / 2, W, dpr); x.globalAlpha = 1;
      x.fillStyle = ink; for (const [a, d, v, f] of b.taps) { const x0 = X(a), x1 = X(a + d), h = H * .46 * v; x.beginPath(); if (f) { x.moveTo(x0, mid - h); x.quadraticCurveTo((x0 + x1) / 2, mid - h * .55, x1, mid - 1); x.lineTo(x1, mid + 1); x.quadraticCurveTo((x0 + x1) / 2, mid + h * .55, x0, mid + h); } else x.roundRect(x0, mid - h, x1 - x0, h * 2, Math.min(6 * dpr, (x1 - x0) / 2)); x.fill(); }
      if (on) { x.fillStyle = '#ff4a14'; x.fillRect(X(p) - dpr, 0, 2 * dpr, H); }
      const q = on ? p : { one: .3, two: 1.5, fast: .72, long: 1.5 }[w.k], v = on ? level(b, p) : 0; w.rg.style.transform = v ? `translate(${(Math.sin(t * 190) * 3 * v).toFixed(1)}px,${(Math.cos(t * 230) * 2 * v).toFixed(1)}px)` : ''; drawRing(w.rg.getContext('2d'), 360, 222, light(w.k, q), on ? t : t, { cv: S.cvd });
      w.r.classList.toggle('on', on);
    }
  };
}
