import { T } from './i18n.js';
// 平面牙弓图：形状来自三维牙模的牙冠位置。你的左边画在左边，上牙在上。
import { ZONES, ZI, cvd } from './core.js';
const O = { u: [17, 16, 15, 14, 13, 12, 11, 21, 22, 23, 24, 25, 26, 27], d: [47, 46, 45, 44, 43, 42, 41, 31, 32, 33, 34, 35, 36, 37] };
const css = c => `rgb(${c.map(Math.round)})`;
export class Arch {
  constructor(el, crown, { dark = false, route = false, onPick = null } = {}) {
    this.parts = ZONES.map(() => []); this.ctr = ZONES.map(() => [0, 0, 0]); this.empty = dark ? '#4a3438' : 'light-dark(#efdcd6,#4d3a3c)'; let s = '';
    for (const j of 'ud') for (const t of O[j]) {
      const c = crown[t], sg = j === 'u' ? -1 : 1, x = -c.c.x, y = sg * (c.c.z + 24) + sg * 5, ox = -c.o.x, oy = sg * c.o.z, a = Math.atan2(oy, ox) * 180 / Math.PI;
      const side = +String(t)[1] < 4 ? 'f' : -c.c.x < 0 ? 'l' : 'r', w = c.wt * 1.8, D = c.wo + c.wi, fr = side === 'f', q = (f, d0, d1) => {
        const z = ZI[`${j}-${side}-${f}`], m = c.wo - (d0 + d1) / 2, X = x + ox * m, Y = y + oy * m; this.ctr[z][0] += X; this.ctr[z][1] += Y; this.ctr[z][2]++;
        return `<rect data-z="${z}" x="${-(d1 - d0) / 2}" y="${-w / 2}" width="${d1 - d0 - .5}" height="${w}" rx="1.3" transform="translate(${X.toFixed(2)} ${Y.toFixed(2)}) rotate(${a.toFixed(1)})"/>`;
      };
      s += fr ? q('o', 0, D / 2) + q('i', D / 2, D) : q('o', 0, D * .3) + q('c', D * .3, D * .7) + q('i', D * .7, D);
    }
    this.ctr = this.ctr.map(([a, b, n]) => [a / n, b / n]);
    el.innerHTML = `<svg viewBox="-42 -64 84 128" role="img" aria-label="${T('牙弓图', '歯列の図', 'Dental arch map')}">${s}<g class="rt"></g>${route ? '' : '<text x="-40" y="1.8">' + T('左', '左', 'L') + '</text><text x="35" y="1.8">' + T('右', '右', 'R') + '</text>'}</svg>`;
    this.el = el; el.querySelectorAll('[data-z]').forEach(r => this.parts[r.dataset.z].push(r));
    if (onPick) el.addEventListener('click', e => { const z = e.target.dataset?.z; if (z != null) onPick(+z); });
  }
  paint(st, t, cv) {
    const pulse = .5 + .5 * Math.sin(t * Math.PI * 2.8);
    this.parts.forEach((rs, i) => {
      const p = st.prog[i], k = p >= .97, c = k ? [22, 200, 130] : [255, 74, 20], col = css(cv ? cvd(c, cv) : c);
      const f = i === st.cur ? col : k ? col : p > 0 || st.mode === 'recap' ? col : this.empty, o = i === st.cur ? .35 + .65 * pulse : k ? 1 : p > 0 ? .45 + .4 * (1 - p) : 1;
      for (const r of rs) { r.style.fill = f; r.style.opacity = o; }
    });
  }
  weak(w) { this.parts.forEach((rs, i) => { for (const r of rs) { r.style.fill = w[i] > .02 ? '#ff4a14' : this.empty; r.style.opacity = w[i] > .02 ? .35 + .6 * w[i] : 1; } }); }
  route(path) {
    const P = path.map(i => { const [x, y] = this.ctr[i], z = ZONES[i], k = z.face === 'o' ? 5 : z.face === 'i' ? -5 : 0; return z.side === 'f' ? [x, y + (z.jaw === 'u' ? -k : k) * .8] : [x + Math.sign(x) * k, y]; }); let d = '';
    P.forEach(([x, y], k) => { if (!k) d = `M${x} ${y}`; else { const [a, b] = P[k - 1], mx = (a + x) / 2 * .72, my = (b + y) / 2 * .86; d += `Q${mx} ${my} ${x} ${y}`; } });
    this.el.querySelector('.rt').innerHTML = `<path d="${d}" fill="none" stroke="currentColor" stroke-width=".7" stroke-dasharray="1.6 1.2"/>` + P.map(([x, y], k) => `<circle cx="${x}" cy="${y}" r="3.1" fill="var(--ink)" pointer-events="none"/><text x="${x}" y="${y + 1.35}" text-anchor="middle" style="font-size:3.8px;font-weight:700;fill:var(--bg)" pointer-events="none">${k + 1}</text>`).join('');
  }
}
