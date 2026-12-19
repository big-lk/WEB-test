// FrameTrace · 手势取景解算
// 输入：两只手的关节（世界坐标）+ 眼睛位姿；输出：取景框（世界坐标的矩形）、等效焦距、稳定度、快门。
import * as THREE from 'three';
import { lensInfo } from './lens.js';

export const J = { WRIST: 0, THUMB_MCP: 1, THUMB_TIP: 2, INDEX_MCP: 3, INDEX_PIP: 4, INDEX_TIP: 5, MIDDLE_MCP: 6, MIDDLE_TIP: 7, RING_TIP: 8, PINKY_TIP: 9 };
export const ASPECTS = [['3:2', 1.5], ['4:3', 4 / 3], ['16:9', 16 / 9], ['1:1', 1], ['3:4', 0.75], ['2:3', 2 / 3], ['9:16', 9 / 16]];
export const LENSES = [24, 35, 50, 70];
const UP = new THREE.Vector3(0, 1, 0);
const DEG = Math.PI / 180;
const v = () => new THREE.Vector3();
const clamp01 = (x) => Math.min(1, Math.max(0, x));

// 单手是否成 L 形：食指伸直、拇指张开、两指夹角接近直角；strict 时还要求其余手指收起（防止放松张开的手被误认）
export function analyzeHand(hand, strict = true) {
  const j = hand.j;
  const palm = j[J.INDEX_MCP].distanceTo(j[J.WRIST]);
  if (!(palm > 1e-4)) return { ok: false, side: hand.side };
  const dirI = v().subVectors(j[J.INDEX_TIP], j[J.INDEX_MCP]);
  const dirT = v().subVectors(j[J.THUMB_TIP], j[J.THUMB_MCP]);
  const lenI = dirI.length() / palm, lenT = dirT.length() / palm;
  const seg1 = v().subVectors(j[J.INDEX_PIP], j[J.INDEX_MCP]).normalize();
  const seg2 = v().subVectors(j[J.INDEX_TIP], j[J.INDEX_PIP]).normalize();
  const straight = seg1.dot(seg2);
  const ang = dirI.angleTo(dirT) / DEG;
  const curled = j[J.MIDDLE_TIP].distanceTo(j[J.WRIST]) / Math.max(1e-4, j[J.MIDDLE_MCP].distanceTo(j[J.WRIST])) < 1.5;
  const ok = lenI > 0.55 && straight > 0.5 && lenT > 0.3 && ang > 38 && ang < 128;
  const corner = v().addVectors(j[J.INDEX_MCP], j[J.THUMB_MCP]).multiplyScalar(0.5);
  return { ok: ok && (curled || !strict), side: hand.side, corner, dirI: dirI.normalize(), dirT: dirT.normalize(), curled, ang };
}

export function focalOf(w, h, dist) { return 43.27 * dist / Math.hypot(w, h); }
export function nearestLens(f, lenses = LENSES) { return lenses.reduce((a, b) => (Math.abs(Math.log(b / f)) < Math.abs(Math.log(a / f)) ? b : a)); }

// 由两个对角点 + 滚转角 + 眼睛位置，得到垂直于视线的矩形取景框
export function buildFrame(c1, c2, roll, eyePos, eyeQuat, aspectMode) {
  const center = v().addVectors(c1, c2).multiplyScalar(0.5);
  const n = v().subVectors(center, eyePos);
  const dist = n.length();
  if (dist < 0.05) return null;
  n.divideScalar(dist);
  let right0 = v().crossVectors(n, UP);
  if (right0.lengthSq() < 0.03) right0 = v().set(1, 0, 0).applyQuaternion(eyeQuat).projectOnPlane(n); // 垂直俯仰时退回头部朝向
  right0.normalize();
  const up0 = v().crossVectors(right0, n).normalize();
  const right = right0.clone().multiplyScalar(Math.cos(roll)).addScaledVector(up0, Math.sin(roll));
  const up = v().crossVectors(right, n).normalize();
  const d = v().subVectors(c2, c1);
  let w = Math.abs(d.dot(right)), h = Math.abs(d.dot(up));
  const rawW = w, rawH = h;
  let aspect = 'free';
  if (aspectMode !== 'free' && w > 1e-4 && h > 1e-4) {
    let best = null;
    if (aspectMode === 'auto') {
      const r = Math.log(w / h);
      best = ASPECTS.reduce((a, b) => (Math.abs(Math.log(b[1]) - r) < Math.abs(Math.log(a[1]) - r) ? b : a));
    } else best = ASPECTS.find((a) => a[0] === aspectMode) || null;
    if (best) { aspect = best[0]; if (w / h > best[1]) w = h * best[1]; else h = w / best[1]; } // 取内接矩形
  }
  return { center, normal: n, right, up, right0, up0, w, h, rawW, rawH, roll, dist, aspect, focal: focalOf(w, h, dist) };
}

export function frameCorners(f) { // 左下、右下、右上、左上
  const hx = f.right.clone().multiplyScalar(f.w / 2), hy = f.up.clone().multiplyScalar(f.h / 2);
  return [f.center.clone().sub(hx).sub(hy), f.center.clone().add(hx).sub(hy), f.center.clone().add(hx).add(hy), f.center.clone().sub(hx).add(hy)];
}

export class FrameSolver {
  constructor(cfg = {}) {
    this.cfg = Object.assign({ dwell: 0.9, aspect: 'auto', levelSnapDeg: 3, stableSpeed: 0.09, autoShutter: true, strict: true, reach: [0.18, 0.95], maxOffAxisDeg: 55, device: null, lensSnap: true }, cfg);
    this.reset();
  }
  reset() { this.s = null; this.lost = 0; this.hold = 0; this.speed = 1; this.armed = true; this.shot = null; this.frame = null; }

  _raw(a, b, eye) {
    const center = v().addVectors(a.corner, b.corner).multiplyScalar(0.5);
    const n = v().subVectors(center, eye.pos); const dist = n.length(); if (dist < this.cfg.reach[0] || dist > this.cfg.reach[1]) return null; n.divideScalar(dist);
    if (n.angleTo(v().set(0, 0, -1).applyQuaternion(eye.quat)) > this.cfg.maxOffAxisDeg * DEG) return null; // 框要在手臂够得到、且大致在眼前的位置
    let right0 = v().crossVectors(n, UP);
    if (right0.lengthSq() < 0.03) right0 = v().set(1, 0, 0).applyQuaternion(eye.quat).projectOnPlane(n);
    right0.normalize(); const up0 = v().crossVectors(right0, n).normalize();
    const diag = v().subVectors(b.corner, a.corner);
    // 两只手的 L 要朝向对方（开口相对）
    const inA = v().addVectors(a.dirI, a.dirT).dot(diag), inB = v().addVectors(b.dirI, b.dirT).dot(diag);
    if (inA <= 0 || inB >= 0) return null;
    // 四根手指方向折叠到 90° 周期求平均，得到滚转角
    let S = 0, C = 0;
    for (const d of [a.dirI, a.dirT, b.dirI, b.dirT]) {
      const x = d.dot(right0), y = d.dot(up0), l = Math.hypot(x, y); if (l < 0.3) continue;
      const t = Math.atan2(y, x) * 4; S += Math.sin(t) * l; C += Math.cos(t) * l;
    }
    const roll = Math.atan2(S, C) / 4;
    return { c1: a.corner, c2: b.corner, roll, dist };
  }

  update(hands, eye, dt) {
    const infos = hands.map((h) => analyzeHand(h, this.cfg.strict));
    const Ls = infos.filter((i) => i.ok);
    let raw = null;
    if (Ls.length >= 2) {
      const ex = v().set(1, 0, 0).applyQuaternion(eye.quat);
      Ls.sort((p, q) => p.corner.dot(ex) - q.corner.dot(ex));
      raw = this._raw(Ls[0], Ls[Ls.length - 1], eye);
    }
    const out = { infos, frame: null, stability: 0, progress: 0, fire: false, held: false, phase: Ls.length === 0 ? 'idle' : Ls.length === 1 ? 'one' : 'framing' };
    if (raw) {
      if (!this.s) this.s = { c1: raw.c1.clone(), c2: raw.c2.clone(), roll: raw.roll };
      else {
        const move = (this.s.c1.distanceTo(raw.c1) + this.s.c2.distanceTo(raw.c2)) / 2 / raw.dist / Math.max(dt, 1e-3); // rad/s
        const rate = 7 + 30 * clamp01(move / 0.6); // 动得快就跟得紧，静止时压抖
        const a = 1 - Math.exp(-dt * rate);
        this.s.c1.lerp(raw.c1, a); this.s.c2.lerp(raw.c2, a);
        this.s.roll += (raw.roll - this.s.roll) * (1 - Math.exp(-dt * 9));
        this.speed += (move - this.speed) * (1 - Math.exp(-dt / 0.12));
      }
      this.lost = 0;
    } else {
      this.lost += dt;
      if (this.lost > 0.25) { this.s = null; this.hold = 0; this.speed = 1; }
      if (this.lost > 0.45) { this.armed = true; this.shot = null; }
    }
    if (!this.s) { this.frame = null; return out; }

    const snap = this.cfg.levelSnapDeg * DEG, ar = Math.abs(this.s.roll);
    const k = clamp01((ar - snap * 0.6) / (snap * 0.8));
    const roll = this.s.roll * k * k * (3 - 2 * k); // 接近水平时吸附到 0
    const f = buildFrame(this.s.c1, this.s.c2, roll, eye.pos, eye.quat, this.cfg.aspect);
    if (!f) return out;
    const diagAng = Math.hypot(f.rawW, f.rawH) / f.dist, ratio = f.rawH / Math.max(1e-5, f.rawW);
    if (diagAng < 0.12 || ratio < 0.28 || ratio > 3.6) { this.hold = 0; this.frame = null; out.phase = 'framing'; return out; }
    f.rollRaw = this.s.roll; f.level = roll === 0;
    if (this.cfg.device) { // 镜头适配：框落在设备的原生焦段附近时，吸附到那一档
      let li = lensInfo(f.focal, this.cfg.device);
      if (li.state === 'native' && this.cfg.lensSnap && Math.abs(li.target - f.focal) > 1e-3) { const k = f.focal / li.target; f.w *= k; f.h *= k; f.focal = li.target; li = lensInfo(f.focal, this.cfg.device); }
      f.lens = li;
    }
    out.frame = this.frame = f; out.held = !raw;
    out.stability = clamp01(1 - this.speed / (this.cfg.stableSpeed * 2.2));
    const stable = this.speed < this.cfg.stableSpeed && !!raw;

    if (!this.armed && this.shot) { // 拍完以后，框移开或变了大小才重新上膛
      const moved = this.shot.center.distanceTo(f.center) / Math.hypot(f.w, f.h);
      const scaled = Math.abs(Math.log(Math.hypot(f.w, f.h) / this.shot.diag));
      if (moved > 0.3 || scaled > 0.22) { this.armed = true; this.shot = null; }
    }
    if (stable && this.armed && this.cfg.autoShutter) this.hold += dt; else this.hold = Math.max(0, this.hold - dt * 3);
    out.progress = clamp01(this.hold / this.cfg.dwell);
    out.phase = !this.armed ? 'shot' : stable ? 'stable' : 'framing';
    if (this.hold >= this.cfg.dwell && this.armed) {
      out.fire = true; this.armed = false; this.hold = 0;
      this.shot = { center: f.center.clone(), diag: Math.hypot(f.w, f.h) };
    }
    return out;
  }
}
