// FrameTrace · 三种手部输入：头显手部追踪（WebXR）、摄像头（MediaPipe）、鼠标 / 触屏模拟
import * as THREE from 'three';
import { J } from './solver.js';

const V = () => new THREE.Vector3();

// ---------- WebXR 手部追踪（Quest 3 等） ----------
const XR_JOINTS = ['wrist', 'thumb-phalanx-proximal', 'thumb-tip', 'index-finger-phalanx-proximal', 'index-finger-phalanx-intermediate', 'index-finger-tip', 'middle-finger-phalanx-proximal', 'middle-finger-tip', 'ring-finger-tip', 'pinky-finger-tip'];
export class XRHands {
  constructor(renderer, scene) {
    this.hands = [0, 1].map((i) => { const h = renderer.xr.getHand(i); h.userData.side = i ? 'right' : 'left'; h.addEventListener('connected', (e) => { if (e.data && e.data.handedness) h.userData.side = e.data.handedness; h.userData.on = !!(e.data && e.data.hand); }); h.addEventListener('disconnected', () => (h.userData.on = false)); scene.add(h); return h; });
  }
  get() {
    const out = [];
    for (const h of this.hands) {
      if (!h.userData.on || h.visible === false || !h.joints) continue;
      const j = []; let ok = true;
      for (const name of XR_JOINTS) { const o = h.joints[name]; if (!o || o.visible === false) { ok = false; break; } j.push(o.position.clone()); }
      if (ok) out.push({ side: h.userData.side, j });
    }
    return out;
  }
}

// ---------- 摄像头 + MediaPipe Hand Landmarker ----------
const MP_VER = '1.2.3';
const MP_BASE = `https://cdn.jsdelivr.net/npm/@mediapipe/tasks-vision@${MP_VER}`;
const MP_MODEL = 'https://storage.googleapis.com/mediapipe-models/hand_landmarker/hand_landmarker/float16/1/hand_landmarker.task';
const MP_IDX = [0, 2, 4, 5, 6, 8, 9, 12, 16, 20];
export class CamHands {
  async init(video, mirror) {
    this.video = video; this.mirror = mirror; this.lastT = -1; this.cache = [];
    const { FilesetResolver, HandLandmarker } = await import(/* @vite-ignore */ `${MP_BASE}/vision_bundle.mjs`);
    const fileset = await FilesetResolver.forVisionTasks(`${MP_BASE}/wasm`);
    const make = (delegate) => HandLandmarker.createFromOptions(fileset, { baseOptions: { modelAssetPath: MP_MODEL, delegate }, runningMode: 'VIDEO', numHands: 2, minHandDetectionConfidence: 0.5, minHandPresenceConfidence: 0.5, minTrackingConfidence: 0.5 });
    try { this.lm = await make('GPU'); } catch { this.lm = await make('CPU'); }
  }
  // tanX / tanY：摄像头半视场角的正切。把二维关键点放到相机前方，深度按手掌的表观大小估计
  get(tanX, tanY) {
    const v = this.video; if (!this.lm || v.readyState < 2) return this.cache;
    if (v.currentTime === this.lastT) return this.cache; this.lastT = v.currentTime;
    let res; try { res = this.lm.detectForVideo(v, performance.now()); } catch { return this.cache; }
    this.cache = (res.landmarks || []).map((lm, i) => {
      const p = (k) => [(lm[k].x * 2 - 1) * tanX * (this.mirror ? -1 : 1), -(lm[k].y * 2 - 1) * tanY];
      const a = p(0), b = p(5), s = Math.hypot(a[0] - b[0], a[1] - b[1]);
      const depth = Math.min(1.5, Math.max(0.15, 0.095 / Math.max(s, 1e-4)));
      const side = res.handedness && res.handedness[i] && res.handedness[i][0] ? res.handedness[i][0].categoryName.toLowerCase() : 'left';
      return { side, j: MP_IDX.map((k) => { const q = p(k); return V().set(q[0] * depth, q[1] * depth, -depth); }) };
    });
    return this.cache;
  }
  dispose() { try { this.lm && this.lm.close(); } catch {} this.lm = null; }
}

// ---------- 鼠标 / 触屏模拟：两个对角点 = 两只手的虎口 ----------
export class SimHands {
  constructor() {
    this.group = new THREE.Group(); this.a = null; this.b = null; this.depth = 0.45;
    const skin = new THREE.MeshBasicMaterial({ color: 0xf0c8a4, transparent: true, opacity: 0.94, depthTest: false, depthWrite: false, toneMapped: false });
    const shade = new THREE.MeshBasicMaterial({ color: 0xd9a984, transparent: true, opacity: 0.94, depthTest: false, depthWrite: false, toneMapped: false });
    this.vis = [0, 1].map(() => { const g = new THREE.Group(); const mk = (r, l, m) => { const o = new THREE.Mesh(new THREE.CapsuleGeometry(r, l, 4, 10), m); o.renderOrder = 6; g.add(o); return o; }; const palm = new THREE.Mesh(new THREE.SphereGeometry(0.04, 18, 12), shade); palm.renderOrder = 5; g.add(palm); const kn = [0, 1, 2].map(() => { const k = new THREE.Mesh(new THREE.SphereGeometry(0.0115, 10, 8), skin); k.renderOrder = 6; g.add(k); return k; }); const v = { g, index: mk(0.0085, 0.07, skin), thumb: mk(0.0105, 0.048, skin), palm, kn }; this.group.add(g); return v; });
    this.group.visible = false; this._lines();
    // 真手贴图（可选）：assets/hand-tl.png = 左上角那只手（食指向右、拇指向下），hand-br.png = 右下角那只手。两张都加载成功就用贴图代替示意的手
    this.spr = null; const L = new THREE.TextureLoader(), got = {};
    const SPEC = { tl: ['assets/hand-tl.png', 592 / 1160, 468 / 1000], br: ['assets/hand-br.png', 512 / 920, 748 / 1220] }, PX = 0.00036; // 每像素对应的米数（按食指长度估）
    for (const k in SPEC) L.load(SPEC[k][0], (t) => { t.colorSpace = THREE.SRGBColorSpace; got[k] = { mat: new THREE.MeshBasicMaterial({ map: t, transparent: true, depthTest: false, depthWrite: false, toneMapped: false, side: THREE.DoubleSide }), w: t.image.width * PX, h: t.image.height * PX, ax: SPEC[k][1], ay: SPEC[k][2] };
      if (got.tl && got.br && !this.spr) { this.spr = got; this.sprMesh = [0, 1].map(() => { const m = new THREE.Mesh(new THREE.PlaneGeometry(1, 1), got.tl.mat); m.renderOrder = 6; m.frustumCulled = false; this.group.add(m); return m; }); } }, undefined, () => {});
  }
  _lines() { // 手边缘的描边层（可选）：assets/hand-tl-line.png、hand-br-line.png
    const L = new THREE.TextureLoader(); this.line = {};
    for (const k of ['tl', 'br']) L.load(`assets/hand-${k}-line.png`, (t) => { this.line[k] = new THREE.MeshBasicMaterial({ map: t, transparent: true, depthTest: false, depthWrite: false, toneMapped: false, side: THREE.DoubleSide });
      if (this.line.tl && this.line.br) this.lineMesh = [0, 1].map(() => { const m = new THREE.Mesh(new THREE.PlaneGeometry(1, 1), this.line.tl); m.renderOrder = 7; m.frustumCulled = false; this.group.add(m); return m; }); }, undefined, () => {});
  }
  setTint(hex) { if (this.spr) { this.spr.tl.mat.color.setHex(hex); this.spr.br.mat.color.setHex(hex); } }
  set(a, b) { this.a = a; this.b = b; }
  clear() { this.a = this.b = null; }
  get(camera) {
    if (!this.a || !this.b) { this.group.visible = false; return []; }
    this.group.visible = true;
    const fwd = V().set(0, 0, -1).applyQuaternion(camera.quaternion), right = V().set(1, 0, 0).applyQuaternion(camera.quaternion), up = V().set(0, 1, 0).applyQuaternion(camera.quaternion);
    { const ty = Math.tan(camera.fov * Math.PI / 360), dg = Math.hypot((this.b.x - this.a.x) * ty * camera.aspect, (this.b.y - this.a.y) * ty); this.depth = Math.min(0.45, Math.max(0.22, 0.5 / Math.max(dg, 1e-3))); } // 框越宽，手离眼睛越近（手臂张不了那么开）
    const P = (n) => { const d = V().set(n.x, n.y, 0.5).unproject(camera).sub(camera.position).normalize(); return camera.position.clone().addScaledVector(d, this.depth / d.dot(fwd)); };
    const pa = P(this.a), pb = P(this.b), hands = [];
    [[pa, pb, this.a, this.b], [pb, pa, this.b, this.a]].forEach(([c, o, nc, no], i) => {
      const sx = no.x >= nc.x ? 1 : -1, sy = no.y >= nc.y ? 1 : -1;
      const h = right.clone().multiplyScalar(sx), v = up.clone().multiplyScalar(sy), out = h.clone().add(v).multiplyScalar(-Math.SQRT1_2);
      const e = v.clone().sub(h).multiplyScalar(0.011);
      const iM = c.clone().add(e), tM = c.clone().sub(e), wrist = c.clone().addScaledVector(out, 0.085).addScaledVector(fwd, -0.01);
      const j = []; j[J.WRIST] = wrist; j[J.THUMB_MCP] = tM; j[J.THUMB_TIP] = tM.clone().addScaledVector(h, 0.055); j[J.INDEX_MCP] = iM; j[J.INDEX_PIP] = iM.clone().addScaledVector(v, 0.04); j[J.INDEX_TIP] = iM.clone().addScaledVector(v, 0.078);
      j[J.MIDDLE_MCP] = iM.clone().addScaledVector(out, 0.02); j[J.MIDDLE_TIP] = c.clone().addScaledVector(out, 0.05); j[J.RING_TIP] = c.clone().addScaledVector(out, 0.06); j[J.PINKY_TIP] = c.clone().addScaledVector(out, 0.07);
      hands.push({ side: nc.x <= no.x ? 'left' : 'right', j });
      if (this.spr) { // 上面的角用 tl，下面的角用 br；另一条对角线时左右镜像
        const g = sy < 0 ? this.spr.tl : this.spr.br, flip = sy < 0 ? sx < 0 : sx > 0, m = this.sprMesh[i], sw = g.w * (flip ? -1 : 1);
        m.material = g.mat; m.scale.set(sw, g.h, 1); m.quaternion.copy(camera.quaternion);
        m.position.copy(c).addScaledVector(right, -sw * (g.ax - 0.5)).addScaledVector(up, -g.h * (0.5 - g.ay)); this.vis[i].g.visible = false;
        if (this.lineMesh) { const l = this.lineMesh[i]; l.material = sy < 0 ? this.line.tl : this.line.br; l.position.copy(m.position); l.scale.copy(m.scale); l.quaternion.copy(m.quaternion); }
        return;
      }
      const vis = this.vis[i], cap = (mesh, p0, p1) => { mesh.position.copy(p0).add(p1).multiplyScalar(0.5); mesh.quaternion.setFromUnitVectors(V().set(0, 1, 0), p1.clone().sub(p0).normalize()); };
      cap(vis.index, iM.clone().addScaledVector(v, -0.012), j[J.INDEX_TIP]); cap(vis.thumb, tM.clone().addScaledVector(h, -0.012), j[J.THUMB_TIP]);
      vis.palm.position.copy(c).addScaledVector(out, 0.05); vis.palm.quaternion.copy(camera.quaternion); vis.palm.scale.set(1, 1.05, 0.45);
      vis.kn.forEach((k, n) => k.position.copy(iM).addScaledVector(out, 0.026 + n * 0.021).addScaledVector(v, 0.014 - n * 0.012).addScaledVector(h, -0.004 - n * 0.006));
    });
    return hands;
  }
}
