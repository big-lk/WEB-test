import { T } from './i18n.js';
// 爆炸图与灯环剖面。所有零件从颈部装入，零件外半径小于外壳内径 11.9 mm。
import * as THREE from 'three';
import { profile, RingLight, R0, RINGS, HALF, MAT, HEAD_Y } from './scene.js';
const v2 = a => a.map(p => new THREE.Vector2(...p));
export const PARTS = [ // 从颈部往里装的顺序
  [T('刷头', 'ブラシヘッド', 'Brush head'), T('椭圆软毛，可替换', '交換式、やわらかめ', 'Soft, replaceable')], [T('传动轴与水封', '駆動軸と水封', 'Shaft and seal'), T('不锈钢轴，双唇密封', 'ステンレス、二重リップ', 'Steel, double lip')], [T('肩盖与 O 形圈', '肩カバーと O リング', 'Shoulder and O-ring'), T('全机唯一的装配缝', '唯一の組立の合わせ目', 'The only assembly seam')],
  [T('声波马达', '音波モーター', 'Sonic motor'), 'Ø18 × 34 mm'], [T('压力片', '圧力センサー', 'Pressure gauge'), T('应变片，测按压力', 'ひずみゲージ', 'Strain gauge')], [T('振动器', '振動子', 'Tap actuator'), T('独立线性马达，靠近掌心', '独立、手のひら側', 'Separate, near the palm')], [T('主板', '基板', 'Main board'), T('六轴传感器、蓝牙', '6軸センサー、Bluetooth', '6-axis sensor, Bluetooth')], [T('锂电芯', 'リチウム電池', 'Li-ion cell'), '14500, 800 mAh'],
  [T('充电线圈', '充電コイル', 'Charging coil'), T('绕在底座插柱外', '台座の軸を囲む', 'Around the dock post')], [T('柔性灯带', 'フレキ基板の LED', 'Flexible LED strip'), T('两排共 148 颗，绕在马达外', '2列148個、モーターを囲む', '148 LEDs around the motor')], [T('外壳', '外装', 'Body shell'), T('直筒，底端封死', '円筒、底は閉じている', 'Straight tube, closed end')], [T('四段透光弧', '透光アーク4本', 'Four light arcs'), T('与外壳双色注塑', '外装と二色成形', 'Two-shot with the shell')],
];
export function buildParts() {
  const S = (c, r = .5, m = 0) => new THREE.MeshStandardMaterial({ color: c, roughness: r, metalness: m, side: 2 });
  const body = new THREE.MeshStandardMaterial({ ...MAT.body, side: 2 }), white = S(0xf2eeec, .6), black = S(0x1c1517, .45), steel = S(0xc9c6c8, .28, .75), copper = S(0xc77b43, .35, .7), green = S(0x1f5a48, .6), blue = S(0x4b6fae, .5);
  const cyl = (r, h, y, m, z = 0, s = 40) => { const q = new THREE.Mesh(new THREE.CylinderGeometry(r, r, h, s), m); q.position.set(0, y, z); return q; };
  const box = (w, h, d, x, y, z, m) => { const q = new THREE.Mesh(new THREE.BoxGeometry(w, h, d), m); q.position.set(x, y, z); return q; };
  const ringG = (r0, r1, y0, y1, m) => new THREE.Mesh(new THREE.LatheGeometry(v2([[r0, y0], [r1, y0], [r1, y1], [r0, y1], [r0, y0]]), 72), m);
  const lathe = (p, m, a = 0, b = Math.PI * 2) => new THREE.Mesh(new THREE.LatheGeometry(v2(p), 96, a, b), m);
  const G = PARTS.map(() => new THREE.Group()), add = (i, ...o) => G[i].add(...o);
  const hd = new THREE.Mesh(new THREE.CapsuleGeometry(5.6, 13, 8, 24), body); hd.scale.z = .42; hd.position.y = HEAD_Y;
  add(0, lathe([[6.1, 178.1], [5.7, 184], [4.2, 198], [3.4, 217], [3.2, 234], [3.3, 240]], body), hd);
  for (let y = -8; y <= 8; y += 2.3) for (let x = -3.2; x <= 3.3; x += 2.1) { const b = cyl(.85, 9.5, HEAD_Y + y, white, 6.6, 8); b.position.x = x; b.rotation.x = Math.PI / 2; add(0, b); }
  add(1, cyl(1.7, 30, 178, steel), cyl(5.2, 4, 170, black), cyl(4.2, 2.4, 174, black));
  add(2, lathe([[13.25, 166], ...profile().filter(p => p[1] > 166)], body), ringG(10.4, 11.8, 162.5, 166, body), new THREE.Mesh(new THREE.TorusGeometry(11.6, .7, 10, 60).rotateX(Math.PI / 2).translate(0, 164.2, 0), S(0x8b7f80, .6)));
  add(3, cyl(9, 26, 141, steel), cyl(7.4, 4, 156, black), cyl(9.1, 5, 136, copper), cyl(9.1, 5, 145, copper));
  add(4, box(15, 1, 9, 0, 121, 0, steel), box(6, .8, 4, 0, 121.8, 0, copper));
  add(6, box(15, 66, 1.4, 0, 76, -6.6, green), box(7, 7, 1.4, 0, 96, -5.3, black), box(4, 4, 1.2, -4, 80, -5.4, black), box(9, 5, 1, 2, 66, -5.4, steel), box(3, 3, 1, 5, 84, -5.4, steel), box(10, 3, 1.2, 0, 47, -5.4, white));
  add(7, cyl(7, 47, 75, blue, 3.4), cyl(3, 1.6, 99, steel, 3.4), cyl(7.05, 4, 53, white, 3.4));
  add(5, cyl(5, 3, 110, steel), cyl(6.2, .8, 108, S(0x8b7f80, .7)), box(6, .6, 3, 0, 112, 0, copper));
  for (let i = 0; i < 7; i++) { const t = new THREE.Mesh(new THREE.TorusGeometry(5.5, .55, 8, 40), copper); t.rotation.x = Math.PI / 2; t.position.y = 8.5 + i * 1.15; add(8, t); } add(8, ringG(4.5, 4.95, 6, 18, black), ringG(4.5, 6.5, 17, 18, black));
  // 柔性灯带贴着外壳内壁，灯珠朝外
  add(9, ringG(10.5, 10.8, 149.5, 161.5, green), box(2.6, 9, .3, 0, 145, -10.6, green)); const ledM = S(0xfff3d6, .35);
  for (const y of Object.values(RINGS)) for (let i = 0; i < 80; i++) { const a = i / 80 * Math.PI * 2; if (Math.abs(Math.abs(Math.cos(a))) < .15) continue; const b = box(.55, .7, .4, Math.sin(a) * 11, y, Math.cos(a) * 11, ledM); b.rotation.y = a; add(9, b); }
  const cutA = Math.PI * .5, cutB = Math.PI * 1.36, P = profile().filter(p => p[1] <= 164).concat([[13.25, 166]]);
  add(10, lathe(P, body, cutA, cutB), lathe(P.map(([r, y]) => [11.9, Math.max(1.5, y)]), S(0x4a4245, .7), cutA, cutB), lathe([[11.9, 166], [13.25, 166]], S(0x5a5053, .6), cutA, cutB), lathe([[0, 3], [4, 3], [4.4, 0], [12.6, 0]], body));
  for (const y of Object.values(RINGS)) for (const a0 of [-1, 1]) add(11, new THREE.Mesh(new THREE.LatheGeometry(v2([[11.9, y - HALF], [R0, y - HALF], [R0, y + HALF], [11.9, y + HALF], [11.9, y - HALF]]), 48, (a0 < 0 ? 180 : 0) * Math.PI / 180 - 81 * Math.PI / 180, 162 * Math.PI / 180), S(0xe9e1dc, .35)));
  const rl = new RingLight(); rl.parts.forEach(p => p.halo.visible = false); add(11, rl.group); return { G, ring: rl };
}
// 左：过灯环的纵剖。右：横切一圈，看断口
export function sectionSVG() {
  const k = 11, cx = 170, y0 = 178, X = x => (cx + x * k).toFixed(1), Y = y => ((y0 - y) * k + 20).toFixed(1);
  const poly = (pts, f, e = '') => [1, -1].map(m => `<path d="M${pts.map(([x, y]) => X(x * m) + ' ' + Y(y)).join('L')}Z" fill="${f}" ${e || `stroke="${f}" stroke-width=".6"`}/>`).join(''), rect = (a, b, c, d, f, e) => poly([[a, b], [c, b], [c, d], [a, d]], f, e);
  const lab = (x0, y1, tx, ty, s, end) => `<path d="M${x0} ${y1}L${tx} ${ty}" stroke="currentColor" fill="none"/><circle cx="${x0}" cy="${y1}" r="2.6" fill="currentColor"/><text x="${tx + (end ? -6 : 6)}" y="${ty + 5}" text-anchor="${end ? 'end' : 'start'}">${s}</text>`;
  const ring = (y, id) => rect(11.9, y - 1, 13.4, y + 1, `url(#${id})`), led = y => rect(10.8, y - .35, 11.2, y + .35, '#fff3c4', 'stroke="#1e1416" stroke-width=".8"'), P = (r, a) => [(CX + Math.sin(a * Math.PI / 180) * r * k).toFixed(1), (CY - Math.cos(a * Math.PI / 180) * r * k).toFixed(1)], CX = 640, CY = 215;
  const band = (r0, r1, a, b, f) => { const L = b - a > 180 ? 1 : 0; return `<path d="M${P(r1, a)}A${r1 * k} ${r1 * k} 0 ${L} 1 ${P(r1, b)}L${P(r0, b)}A${r0 * k} ${r0 * k} 0 ${L} 0 ${P(r0, a)}Z" fill="${f}"/>`; };
  return `<svg viewBox="-90 0 990 420" role="img" aria-label="${T('灯环纵剖与横切：透光弧、断口、灯珠、马达和水封', 'リングの縦断面と横断面', 'Ring in lengthwise and cross section')}"><defs>${[['ga', '#ff4a14'], ['gb', '#12b877']].map(([i, c]) => `<radialGradient id="${i}" cx="50%" cy="50%" r="75%"><stop offset="0" stop-color="#fff"/><stop offset=".5" stop-color="${c}" stop-opacity=".85"/><stop offset="1" stop-color="${c}"/></radialGradient>`).join('')}</defs>
  ${poly([[13.4, 145], [13.4, 164], [13.25, 166], [11.9, 166], [11.9, 145]], '#6b5f62')}${poly([[13.25, 166.2], [13.2, 166.4], [12.3, 169.6], [10.4, 173.2], [7.8, 176.2], [6.3, 177.4], [5.2, 177.4], [5.2, 172], [10.4, 166.2], [10.4, 162.6], [11.8, 162.6], [11.8, 166.2]], '#85787b')}
  ${ring(RINGS.i, 'ga')}${ring(RINGS.o, 'gb')}${rect(10.8, 154.9, 11.9, 156.1, '#1e1416')}${rect(10.45, 149.5, 10.8, 161.5, '#2a7a62')}${led(RINGS.i)}${led(RINGS.o)}
  ${rect(0, 145, 9, 158, '#b9b5b8')}${rect(0, 158, 1.7, 177.4, '#d6d3d5')}${rect(1.8, 168, 5.1, 172, '#1e1416')}<ellipse cx="${X(11.75)}" cy="${Y(164.4)}" rx="6" ry="8" fill="#1e1416"/><ellipse cx="${X(-11.75)}" cy="${Y(164.4)}" rx="6" ry="8" fill="#1e1416"/>
  ${lab(+X(12.7), +Y(RINGS.i), 345, +Y(RINGS.i) - 14, T('内侧环', '内側', 'Inner ring'))}${lab(+X(12.7), +Y(RINGS.o), 345, +Y(RINGS.o) - 4, T('外侧环', '外側', 'Outer ring'))}${lab(+X(11.9), +Y(164.4), 345, +Y(166.5), T('O 形圈', 'O リング', 'O-ring'))}${lab(+X(3.5), +Y(170.4), 345, +Y(173.6), T('轴封', '軸シール', 'Shaft seal'))}${lab(+X(-11), +Y(RINGS.i), 5, +Y(RINGS.i) - 20, T('灯珠', 'LED', 'LED'), 1)}${lab(+X(-11.4), +Y(155.5), 5, +Y(155.5), T('遮光筋', '遮光リブ', 'Light rib'), 1)}${lab(+X(-10.6), +Y(150.2), 5, +Y(149), T('灯带', 'LED基板', 'LED strip'), 1)}
  ${band(11.9, 13.4, -99, -81, '#6b5f62')}${band(11.9, 13.4, 81, 99, '#6b5f62')}${band(11.9, 13.4, -81, 81, 'url(#ga)').replace('url(#ga)', '#ff6a3a')}${band(11.9, 13.4, 99, 261, '#2cc98d')}${band(10.45, 10.8, -178, 178, '#2a7a62')}<circle cx="${CX}" cy="${CY}" r="${9 * k}" fill="#b9b5b8"/><circle cx="${CX}" cy="${CY}" r="${1.7 * k}" fill="#d6d3d5"/>
  ${Array.from({ length: 80 }, (_, i) => i * 4.5 - 180).filter(a => Math.abs(Math.abs(a) - 90) > 8).map(a => { const p = P(11.1, a); return `<circle cx="${p[0]}" cy="${p[1]}" r="2" fill="#fff3c4" stroke="#1e1416" stroke-width=".5"/>`; }).join('')}
  <text x="${CX}" y="52" text-anchor="middle">${T('按钮一侧，上牙', 'ボタン側＝上の歯', 'Button side: upper teeth')}</text><text x="${CX}" y="388" text-anchor="middle">${T('背面，下牙', '裏側＝下の歯', 'Back: lower teeth')}</text><text x="${CX + 156}" y="${CY - 4}">${T('断口', '切れ目', 'Break')}</text><text x="${CX + 156}" y="${CY + 16}">4.2 mm</text><text x="${CX - 156}" y="${CY - 4}" text-anchor="end">${T('断口', '切れ目', 'Break')}</text><text x="${CX - 156}" y="${CY + 16}" text-anchor="end">4.2 mm</text><text x="${CX}" y="${CY + 48}" text-anchor="middle" fill="#1e1416" style="fill:#1e1416">${T('马达', 'モーター', 'Motor')}</text></svg>`;
}
