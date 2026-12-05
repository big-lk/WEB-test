// FrameTrace · 姿势虚影：在现场描出「当时拍照的人」的蓝色轮廓，旁边的小框是他拍下的那张
// 轮廓是由骨架画出的通用人形，不含任何人的影像；站 / 蹲两种姿势可以只由记录的眼睛高度区分。
import * as THREE from 'three';
import { TextLabel } from './hud.js';

export const BLUE = 0x4da3ff;
const POSES = {
  stand: { eye: 0.93, hand: [0.305, 0.82], frame: [0.25, 0.74, 0.36, 0.90], parts: [
    [[[0.0, 0.80], [-0.01, 0.50]], 0.17], [[[0.03, 0.925], [0.03, 0.925]], 0.135],
    [[[0.0, 0.50], [0.035, 0.26], [0.01, 0.03]], 0.085], [[[0.01, 0.02], [0.09, 0.015]], 0.05],
    [[[-0.02, 0.50], [-0.05, 0.26], [-0.085, 0.03]], 0.08], [[[-0.085, 0.02], [-0.01, 0.015]], 0.05],
    [[[0.0, 0.79], [0.13, 0.74], [0.25, 0.86]], 0.055], [[[0.0, 0.77], [0.12, 0.68], [0.25, 0.76]], 0.055]] },
  squat: { eye: 0.65, hand: [0.275, 0.525], frame: [0.22, 0.45, 0.33, 0.60], parts: [
    [[[-0.13, 0.24], [-0.03, 0.53]], 0.17], [[[0.01, 0.65], [0.01, 0.65]], 0.135],
    [[[-0.13, 0.24], [0.13, 0.30], [0.07, 0.03]], 0.085], [[[0.06, 0.015], [0.15, 0.015]], 0.05],
    [[[-0.13, 0.22], [0.02, 0.20], [-0.09, 0.03]], 0.08], [[[-0.10, 0.015], [-0.02, 0.015]], 0.05],
    [[[-0.03, 0.52], [0.10, 0.45], [0.22, 0.56]], 0.055], [[[-0.03, 0.50], [0.09, 0.40], [0.22, 0.47]], 0.055]] },
};
// 记录的眼睛离地高度 → 姿势
export const poseFromEyeHeight = (h) => (h < 1.15 ? 'squat' : 'stand');
export const unitFor = (pose, eyeH) => eyeH / POSES[pose].eye; // 让轮廓的眼睛落在记录的高度上

const CW = 560, CH = 700, PX = 560, OX = 250, OY = 650; // 画布：1 个单位（约一人高）= 560 px，脚在 (OX, OY)
function poseTexture(kind, flip) {
  const P = POSES[kind], cv = document.createElement('canvas'); cv.width = CW; cv.height = CH; const c = cv.getContext('2d');
  const X = (x) => OX + (flip ? -x : x) * PX, Y = (y) => OY - y * PX;
  const limbs = (extra) => { for (const [pts, w] of P.parts) { c.lineWidth = w * PX + extra; c.lineCap = c.lineJoin = 'round'; c.beginPath(); pts.forEach((p, i) => (i ? c.lineTo(X(p[0]), Y(p[1])) : c.moveTo(X(p[0]), Y(p[1])))); if (pts.length === 2 && pts[0][0] === pts[1][0] && pts[0][1] === pts[1][1]) c.lineTo(X(pts[0][0]) + 0.01, Y(pts[0][1])); c.stroke(); } };
  c.strokeStyle = 'rgba(77,163,255,.9)'; c.lineWidth = 5; c.beginPath(); c.ellipse(OX, OY + 4, 105, 22, 0, 0, 7); c.stroke(); c.fillStyle = 'rgba(77,163,255,.16)'; c.fill(); // 脚下的站位圈
  c.shadowColor = 'rgba(77,163,255,.9)'; c.shadowBlur = 18; c.strokeStyle = '#8cc6ff'; limbs(12); c.shadowBlur = 0; // 外轮廓
  c.globalCompositeOperation = 'destination-out'; c.strokeStyle = '#000'; limbs(0); c.globalCompositeOperation = 'source-over';
  c.strokeStyle = 'rgba(64,146,255,.34)'; limbs(0); // 半透明的身体
  const f = P.frame, x0 = Math.min(X(f[0]), X(f[2])), x1 = Math.max(X(f[0]), X(f[2])); c.strokeStyle = '#ffffff'; c.lineWidth = 5; c.shadowColor = 'rgba(77,163,255,1)'; c.shadowBlur = 10; c.strokeRect(x0, Y(f[3]), x1 - x0, Y(f[1]) - Y(f[3])); // 手里的取景框
  const t = new THREE.CanvasTexture(cv); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 4; return t;
}
const flat = (o) => new THREE.MeshBasicMaterial({ transparent: true, depthTest: false, depthWrite: false, toneMapped: false, side: THREE.DoubleSide, ...o });
const quad = new THREE.PlaneGeometry(1, 1);

// feet: 脚的位置（世界坐标）；unit: 一人高对应的世界尺寸；quat: 朝向观察者的朝向
// shot: { map（照片贴图，可带 offset / repeat）, aspect }；card: { w, dx, dy }（小框宽度与相对手的位置，单位同 unit）
export function makeGhost({ pose = 'stand', flip = false, feet, unit, quat, shot, card = {}, lines }) {
  const g = new THREE.Group(), P = POSES[pose], s = unit;
  const fig = new THREE.Mesh(quad, flat({ map: poseTexture(pose, flip) })); fig.renderOrder = 9; fig.frustumCulled = false;
  fig.scale.set(CW / PX * s, CH / PX * s, 1); fig.position.set((CW / 2 - OX) / PX * s, (OY - CH / 2) / PX * s, 0); g.add(fig);
  const hx = (flip ? -1 : 1) * P.hand[0] * s, hy = P.hand[1] * s;
  if (shot) {
    const cw = (card.w || 0.62) * s, ch = cw / shot.aspect, cx = hx + (flip ? -1 : 1) * (card.dx ?? 0.55) * s, cy = hy + (card.dy ?? 0.42) * s, b = cw * 0.035;
    const border = new THREE.Mesh(quad, flat({ color: 0xffffff })); border.scale.set(cw + b * 2, ch + b * 2, 1); border.position.set(cx, cy, 0.001); border.renderOrder = 10;
    const glow = new THREE.Mesh(quad, flat({ color: BLUE, opacity: 0.55 })); glow.scale.set(cw + b * 3.4, ch + b * 3.4, 1); glow.position.set(cx, cy, 0); glow.renderOrder = 9;
    const pic = new THREE.Mesh(quad, flat({ map: shot.map })); pic.scale.set(cw, ch, 1); pic.position.set(cx, cy, 0.002); pic.renderOrder = 11;
    // 从手里的框到小框的连线
    const ax = hx, ay = hy + 0.09 * s, bx = cx - (flip ? -1 : 1) * cw * 0.3, by = cy - ch / 2 - b, len = Math.hypot(bx - ax, by - ay);
    const line = new THREE.Mesh(quad, flat({ color: 0x8cc6ff, opacity: 0.95 })); line.scale.set(len, s * 0.012, 1); line.position.set((ax + bx) / 2, (ay + by) / 2, 0.001); line.rotation.z = Math.atan2(by - ay, bx - ax); line.renderOrder = 9;
    g.add(glow, border, pic, line);
    if (lines) { const lab = new TextLabel(1024, 190); lab.set(lines, { bg: 'rgba(12,28,52,.78)' }); const lw = Math.max(cw * 1.25, s * 0.8); lab.size(lw); lab.position.set(cx, cy + ch / 2 + lw / lab.aspect / 2 + b * 2, 0.002); g.add(lab); }
    [glow, border, pic, line].forEach((m) => (m.frustumCulled = false));
  }
  g.position.copy(feet); if (quat) g.quaternion.copy(quat);
  return g;
}
