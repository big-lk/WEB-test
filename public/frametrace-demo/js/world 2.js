// FrameTrace · 空间里的痕迹：机位标记、对齐引导、旧照窗口、拍完的相纸
import * as THREE from 'three';
import { GOLD, WHITE, GhostFrame, PhotoPlane, TextLabel } from './hud.js';
import { unpackFrame, } from './traces.js';
import { frameCorners } from './solver.js';
import { makeGhost, poseFromEyeHeight, unitFor } from './ghost.js';

const clamp01 = (x) => Math.min(1, Math.max(0, x));
const flat = (color, opacity = 1) => new THREE.MeshBasicMaterial({ color, transparent: true, opacity, depthTest: false, depthWrite: false, side: THREE.DoubleSide, toneMapped: false });

class Marker extends THREE.Group {
  constructor(trace) {
    super(); this.trace = trace;
    this.ring = new THREE.Mesh(new THREE.RingGeometry(0.2, 0.26, 40), flat(GOLD, 0.95)); this.ring.rotation.x = -Math.PI / 2; this.ring.renderOrder = 8;
    this.disc = new THREE.Mesh(new THREE.CircleGeometry(0.2, 40), flat(GOLD, 0.18)); this.disc.rotation.x = -Math.PI / 2; this.disc.renderOrder = 7;
    this.pole = new THREE.Mesh(new THREE.CylinderGeometry(0.006, 0.006, 1, 6), flat(GOLD, 0.55)); this.pole.renderOrder = 8;
    this.cam = new THREE.Group();
    const body = new THREE.Mesh(new THREE.BoxGeometry(0.11, 0.075, 0.05), flat(GOLD, 1)); body.renderOrder = 9;
    const lens = new THREE.Mesh(new THREE.CylinderGeometry(0.028, 0.034, 0.05, 14), flat(0x2a2416, 1)); lens.rotation.x = Math.PI / 2; lens.position.z = 0.045; lens.renderOrder = 10;
    this.cam.add(body, lens);
    this.card = new PhotoPlane(1); this.card.setImage(trace.thumb);
    this.add(this.ring, this.disc, this.pole, this.cam, this.card); this.ghost = null;
    [this.ring, this.disc, this.pole, body, lens].forEach((m) => (m.frustumCulled = false));
  }
  place(f, eye, focused) {
    const p = f.eyePos, fl = p.y > 2.6 ? p.y - 1.6 : 0; // 机位在高处（露台等）时，圆环画在那一层的地面
    this.ring.position.set(p.x, fl + 0.03, p.z); this.disc.position.copy(this.ring.position);
    this.pole.position.set(p.x, (p.y + fl) / 2, p.z); this.pole.scale.y = Math.max(0.1, p.y - fl - 0.1);
    this.cam.position.copy(p); this.cam.quaternion.copy(f.eyeQuat); this.cam.lookAt(f.center);
    const d = eye.pos.distanceTo(p), w = Math.min(2.4, Math.max(0.3, d * 0.075)), h = w * f.h / f.w;
    this.card.setSize(w, h, w * 0.035); this.card.position.set(p.x, p.y + 0.3 + h / 2, p.z); this.card.quaternion.copy(eye.quat);
    this.card.visible = !focused || d > 1.6; this.cam.visible = d > 0.45; this.pole.visible = d > 0.45;
    const s = focused ? 1.25 : 1; this.ring.scale.setScalar(s); this.disc.scale.setScalar(s);
    // 姿势虚影：由记录的眼睛高度推断站 / 蹲，轮廓朝向当时拍摄的方向
    const eyeH = p.y - fl; if (!this.ghost && eyeH > 0.5 && eyeH < 2.2) { const pose = poseFromEyeHeight(eyeH); this.ghost = makeGhost({ pose, unit: unitFor(pose, eyeH), feet: new THREE.Vector3() }); this.add(this.ghost); }
    if (this.ghost) {
      const to = new THREE.Vector3(eye.pos.x - p.x, 0, eye.pos.z - p.z), dd = to.length(); this.ghost.visible = this.showGhost !== false && dd > 0.7; this.ghost.position.set(p.x, fl, p.z);
      if (dd > 1e-3) { to.divideScalar(dd); this.ghost.rotation.set(0, Math.atan2(to.x, to.z), 0); const right = new THREE.Vector3(to.z, 0, -to.x), look = f.center.clone().sub(p).setY(0); this.ghost.scale.x = look.dot(right) >= 0 ? 1 : -1; }
    }
  }
}

export class TraceWorld {
  constructor(root, t) {
    this.root = root; this.t = t; this.markers = new Map(); this.override = new Map(); this.selected = null; this.focus = null; this.prints = [];
    this.ghost = new GhostFrame(); root.add(this.ghost);
    this.arrow = new THREE.Mesh(new THREE.ConeGeometry(0.07, 0.2, 3), flat(GOLD, 0.95)); this.arrow.renderOrder = 9; this.arrow.visible = false; root.add(this.arrow);
  }
  setTraces(list) {
    for (const [id, m] of this.markers) { this.root.remove(m); this.markers.delete(id); }
    for (const tr of list) { if (!tr.geom) continue; const m = new Marker(tr); this.markers.set(tr.id, m); this.root.add(m); }
    if (this.selected && !this.markers.has(this.selected)) this.selected = null;
  }
  setPose(id, eye) { this.override.set(id, eye); }
  frameOf(tr) { return unpackFrame(tr.geom, this.override.get(tr.id)); }
  select(id) { this.selected = id; }

  // 手里的框与旧框的吻合程度（0–1）：四个角从当前眼睛看过去的夹角误差 × 站位误差
  static match(frame, g, eyePos) {
    const a = frameCorners(frame), b = frameCorners(g), dir = (p) => p.clone().sub(eyePos).normalize();
    let e = 0; for (let i = 0; i < 4; i++) e += dir(a[i]).angleTo(dir(b[i])); e /= 4;
    const diag = dir(b[0]).angleTo(dir(b[2])), fs = clamp01(1 - e / (0.3 * diag)), ps = clamp01(1 - eyePos.distanceTo(g.eyePos) / 0.6);
    return fs * (0.45 + 0.55 * ps);
  }

  update(eye, handFrame, dt, time) {
    const t = this.t; let best = null, bestD = 1e9;
    for (const m of this.markers.values()) {
      const f = this.frameOf(m.trace); m.f = f;
      const d = Math.hypot(f.eyePos.x - eye.pos.x, f.eyePos.z - eye.pos.z);
      if (m.trace.id === this.suppress) { if (d > 1.2) this.suppress = null; else continue; } // 刚拍下的痕迹，离开原地后才作为可对齐的机位出现
      if (m.trace.id === this.selected) { best = m; bestD = -1; } else if (d < 3 && d < bestD) { best = m; bestD = d; }
    }
    for (const m of this.markers.values()) { m.showGhost = this.showGhosts; m.place(m.f, eye, m === best); if (m.trace.id === this.suppress) m.card.visible = false; }
    // 相纸动画
    this.prints = this.prints.filter((p) => { p.age += dt; const k = p.age / p.life; if (k >= 1) { this.root.remove(p.obj); return false; }
      const pop = Math.min(1, p.age / 0.25), out = clamp01((k - 0.78) / 0.22), s = (0.6 + 0.4 * pop) * (1 - out * 0.85);
      p.obj.position.copy(p.from).lerp(p.to, out * out).addScaledVector(p.drift, Math.min(p.age, 1.2)); p.obj.scale.setScalar(s); p.obj.setOpacity(1 - out * 0.6); return true; });

    const res = { focus: null, lines: null, match: null, posOK: false, dist: null };
    this.focus = best;
    if (!best) { this.ghost.visible = false; this.arrow.visible = false; return res; }
    const tr = best.trace, g = best.f, delta = g.eyePos.clone().sub(eye.pos);
    const fwd = new THREE.Vector3(0, 0, -1).applyQuaternion(eye.quat).setY(0).normalize(), right = new THREE.Vector3(-fwd.z, 0, fwd.x);
    const dz = delta.dot(fwd), dx = delta.dot(right), dy = delta.y, hd = Math.hypot(dx, dz);
    const posOK = hd < 0.14 && Math.abs(dy) < 0.14; const posScore = clamp01(1 - delta.length() / 0.6);
    this.ghost.visible = true; this.ghost.set(g, tr.src || tr.thumb);
    this.ghost.photo.setOpacity((0.18 + 0.62 * posScore) * (handFrame ? 0.32 : 1));
    const m = (x) => (Math.abs(x) >= 1 ? x.toFixed(1) + ' m' : Math.round(Math.abs(x) * 100) + ' cm').replace('-', '');
    let guide;
    if (posOK) guide = t('standOK');
    else { const parts = []; if (Math.abs(dz) > 0.08) parts.push((dz > 0 ? t('goFwd') : t('goBack')) + ' ' + m(dz)); if (Math.abs(dx) > 0.08) parts.push((dx > 0 ? t('goRight') : t('goLeft')) + ' ' + m(dx)); if (hd < 0.5 && Math.abs(dy) > 0.1) parts.push((dy > 0 ? t('goUp') : t('goDown')) + ' ' + m(dy)); guide = parts.join(' · ') || t('standOK'); }
    let match = null;
    if (handFrame) match = TraceWorld.match(handFrame, g, eye.pos);
    const title = `${tr.authorName || (tr.author === 'me' ? t('me') : t('other'))} · ${tr.when || new Date(tr.createdAt).toLocaleDateString()}`;
    const lines = [{ text: title, size: 44, color: '#EEAF1C', weight: 700 }, { text: match != null ? `${t('alignment')} ${Math.round(match * 100)}%` + (match >= 0.8 ? ' ✓' : '') : guide, size: 52 }];
    this.ghost.label.set(lines);
    // 离得远时地面上有箭头指向机位
    this.arrow.visible = hd > 0.6; if (this.arrow.visible) { const dir = new THREE.Vector3(delta.x, 0, delta.z).normalize(); this.arrow.position.copy(eye.pos).addScaledVector(dir, Math.min(1.6, hd * 0.5)).setY(0.06 + Math.sin(time * 4) * 0.02); this.arrow.quaternion.setFromUnitVectors(new THREE.Vector3(0, 1, 0), dir); }
    Object.assign(res, { focus: tr, guide, match, posOK, dist: hd, ghost: g });
    return res;
  }

  addPrint(src, frame, life = 3.2) {
    const obj = new PhotoPlane(1); obj.setImage(src); obj.setSize(frame.w, frame.h, frame.w * 0.03);
    obj.position.copy(frame.center); obj.quaternion.setFromRotationMatrix(new THREE.Matrix4().makeBasis(frame.right, frame.up, frame.normal.clone().negate()));
    this.root.add(obj);
    this.prints.push({ obj, age: 0, life, from: frame.center.clone(), to: frame.center.clone().addScaledVector(frame.up, -frame.h * 0.9).addScaledVector(frame.normal, -frame.dist * 0.3), drift: frame.up.clone().multiplyScalar(0.012) });
  }
}
