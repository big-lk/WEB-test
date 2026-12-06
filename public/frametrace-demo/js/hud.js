// FrameTrace · 空间里的取景框与标注（MR / 摄像头 / 模拟三种模式共用）
import * as THREE from 'three';

export const GOLD = 0xEEAF1C, WHITE = 0xffffff, GREEN = 0x7BD88F;
const geo = new THREE.PlaneGeometry(1, 1);
const mat = (color, opacity = 1) => new THREE.MeshBasicMaterial({ color, transparent: true, opacity, depthTest: false, depthWrite: false, side: THREE.DoubleSide, toneMapped: false });
const bar = (m, order = 20) => { const b = new THREE.Mesh(geo, m); b.renderOrder = order; b.frustumCulled = false; return b; };
const place = (b, x, y, sx, sy, rot = 0) => { b.position.set(x, y, 0); b.scale.set(Math.max(1e-6, sx), Math.max(1e-6, sy), 1); b.rotation.z = rot; };
export const basisQuat = (right, up, normal) => new THREE.Quaternion().setFromRotationMatrix(new THREE.Matrix4().makeBasis(right, up, normal.clone().negate()));

// 画在 canvas 上的文字牌
export class TextLabel extends THREE.Mesh {
  constructor(pxW = 1024, pxH = 200) {
    const cv = document.createElement('canvas'); cv.width = pxW; cv.height = pxH;
    const tex = new THREE.CanvasTexture(cv); tex.colorSpace = THREE.SRGBColorSpace; tex.anisotropy = 4;
    super(geo, new THREE.MeshBasicMaterial({ map: tex, transparent: true, depthTest: false, depthWrite: false, toneMapped: false, side: THREE.DoubleSide }));
    this.cv = cv; this.tex = tex; this.key = ''; this.renderOrder = 30; this.frustumCulled = false; this.aspect = pxW / pxH;
  }
  // lines: [{ text, size, color, weight }]
  set(lines, opts = {}) {
    const key = JSON.stringify([lines, opts]); if (key === this.key) return; this.key = key;
    const { cv } = this, c = cv.getContext('2d'), W = cv.width, H = cv.height;
    c.clearRect(0, 0, W, H);
    c.textAlign = 'center'; c.textBaseline = 'middle';
    const font = (l) => `${l.weight || 600} ${l.size || 56}px ui-sans-serif, system-ui, "PingFang SC", "Hiragino Sans", "Noto Sans CJK SC", sans-serif`;
    let maxW = 0; for (const l of lines) { c.font = font(l); maxW = Math.max(maxW, c.measureText(l.text).width); }
    const total = lines.reduce((s, l) => s + (l.size || 56) * 1.3, 0), bw = Math.min(W, maxW + 80), bh = Math.min(H, total + 36);
    if (opts.bg !== false) {
      c.fillStyle = opts.bg || 'rgba(16,18,22,.72)';
      c.beginPath(); c.roundRect((W - bw) / 2, (H - bh) / 2, bw, bh, 28); c.fill();
    }
    let y = (H - total) / 2;
    for (const l of lines) { const lh = (l.size || 56) * 1.3; c.font = font(l); c.fillStyle = l.color || '#fff'; c.fillText(l.text, W / 2, y + lh / 2 + 2, W - 40); y += lh; }
    this.tex.needsUpdate = true;
  }
  size(width) { this.scale.set(width, width / this.aspect, 1); }
}

// 焦段尺：对数刻度，标出设备的原生镜头，指针是当前的框
export class ScaleBar extends THREE.Mesh {
  constructor() {
    const cv = document.createElement('canvas'); cv.width = 1024; cv.height = 132; const tex = new THREE.CanvasTexture(cv); tex.colorSpace = THREE.SRGBColorSpace; tex.anisotropy = 4;
    super(geo, new THREE.MeshBasicMaterial({ map: tex, transparent: true, depthTest: false, depthWrite: false, toneMapped: false, side: THREE.DoubleSide }));
    this.cv = cv; this.tex = tex; this.key = ''; this.renderOrder = 30; this.frustumCulled = false; this.aspect = 1024 / 132;
  }
  set(dev, f, li) {
    const key = dev.id + '|' + Math.round(f * 2) + '|' + li.state; if (key === this.key) return; this.key = key;
    const c = this.cv.getContext('2d'), W = 1024, H = 132, lo = Math.log(11), hi = Math.log(140), X = (v) => 70 + (Math.log(Math.min(140, Math.max(11, v))) - lo) / (hi - lo) * (W - 140);
    const G = '#7BD88F', A = '#FFC24A', col = li.state === 'native' ? G : li.state === 'near' ? A : li.state === 'toowide' ? '#FF8A75' : '#fff';
    c.clearRect(0, 0, W, H); c.fillStyle = 'rgba(16,18,22,.72)'; c.beginPath(); c.roundRect(0, 8, W, H - 16, 26); c.fill();
    c.strokeStyle = 'rgba(255,255,255,.4)'; c.lineWidth = 3; c.beginPath(); c.moveTo(X(11), 62); c.lineTo(X(140), 62); c.stroke();
    c.textAlign = 'center'; c.textBaseline = 'middle'; c.font = '600 27px ui-sans-serif, system-ui, sans-serif';
    for (const l of dev.lenses) {
      const on = li.state === 'native' && li.lens === l, near = li.state === 'near' && li.targetLens === l, k = on ? G : near ? A : 'rgba(255,255,255,.92)';
      c.strokeStyle = c.fillStyle = k; const x0 = X(l.f), x1 = X(l.to || l.f);
      if (l.to) { c.lineWidth = on ? 14 : 10; c.lineCap = 'round'; c.beginPath(); c.moveTo(x0, 62); c.lineTo(x1, 62); c.stroke(); c.lineCap = 'butt'; }
      else { c.beginPath(); c.arc(x0, 62, on ? 12 : 8, 0, 7); c.fill(); }
      c.fillText(l.to ? `${l.f}–${l.to}` : String(l.f), (x0 + x1) / 2, 98);
    }
    const x = X(f); c.fillStyle = col; c.beginPath(); c.moveTo(x, 50); c.lineTo(x - 15, 22); c.lineTo(x + 15, 22); c.closePath(); c.fill();
    this.tex.needsUpdate = true;
  }
}

// 双手之间的实时取景框
export class FrameHUD extends THREE.Group {
  constructor() {
    super();
    this.mEdge = mat(WHITE, 0.9); this.mCorner = mat(WHITE, 1); this.mThird = mat(WHITE, 0.38); this.mProg = mat(GOLD, 1); this.mLevel = mat(WHITE, 0.95); this.mFlash = mat(WHITE, 0); this.mDim = mat(0x000000, 0.0);
    this.edges = [0, 1, 2, 3].map(() => bar(this.mEdge));
    this.corners = [...Array(8)].map(() => bar(this.mCorner, 22));
    this.thirds = [0, 1, 2, 3].map(() => bar(this.mThird, 19));
    this.cross = [bar(this.mThird, 19), bar(this.mThird, 19)];
    this.prog = bar(this.mProg, 24); this.level = bar(this.mLevel, 23); this.levelBase = bar(this.mThird, 21);
    this.flash = bar(this.mFlash, 26);
    this.label = new TextLabel(1024, 300); this.fbar = new ScaleBar();
    this.add(...this.edges, ...this.corners, ...this.thirds, ...this.cross, this.prog, this.levelBase, this.level, this.flash, this.label, this.fbar);
    this.visible = false; this.flashT = 0; this.opts = { thirds: true };
  }
  // f: solver 的取景框；st: { progress, stability, phase }；lines: 标签文字
  update(f, st, lines, dt) {
    if (this.flashT > 0) { this.flashT = Math.max(0, this.flashT - dt); this.mFlash.opacity = Math.pow(this.flashT / 0.35, 2) * 0.85; }
    if (!f) { this.visible = this.flashT > 0; if (!this.visible) return; f = this.last; if (!f) { this.visible = false; return; } }
    else this.last = f;
    this.visible = true;
    this.position.copy(f.center); this.quaternion.copy(basisQuat(f.right, f.up, f.normal));
    const w = f.w, h = f.h, t = f.dist * 0.0032, tc = t * 2.6, cl = Math.min(w, h) * 0.16;
    const stable = st && (st.phase === 'stable' || st.phase === 'shot');
    const native = f.lens && f.lens.state === 'native'; // 落在原生焦段：亮绿灯
    this.mCorner.color.setHex(native ? GREEN : stable ? GOLD : WHITE); this.mEdge.color.setHex(native ? GREEN : WHITE);
    this.mEdge.opacity = st && st.held ? 0.45 : 0.9;
    place(this.edges[0], 0, -h / 2, w, t); place(this.edges[1], 0, h / 2, w, t); place(this.edges[2], -w / 2, 0, t, h); place(this.edges[3], w / 2, 0, t, h);
    let i = 0;
    for (const sx of [-1, 1]) for (const sy of [-1, 1]) {
      place(this.corners[i++], sx * (w / 2 - cl / 2 + tc / 2), sy * h / 2, cl + tc, tc);
      place(this.corners[i++], sx * w / 2, sy * (h / 2 - cl / 2 + tc / 2), tc, cl + tc);
    }
    const th = this.opts.thirds;
    this.thirds.forEach((b) => (b.visible = th)); this.cross.forEach((b) => (b.visible = th));
    place(this.thirds[0], -w / 6, 0, t * 0.7, h); place(this.thirds[1], w / 6, 0, t * 0.7, h); place(this.thirds[2], 0, -h / 6, w, t * 0.7); place(this.thirds[3], 0, h / 6, w, t * 0.7);
    place(this.cross[0], 0, 0, cl * 0.5, t * 0.7); place(this.cross[1], 0, 0, t * 0.7, cl * 0.5);
    const p = st ? st.progress : 0;
    this.prog.visible = p > 0.01; place(this.prog, -w / 2 + (w * p) / 2, -h / 2, w * p, tc * 1.3);
    // 水平仪：一条始终与地平线平行的短线
    const lw = w * 0.22, ly = h / 2 + tc * 5;
    place(this.levelBase, 0, ly, lw, t * 0.7); place(this.level, 0, ly, lw * 0.6, tc, -(f.rollRaw || 0));
    this.mLevel.color.setHex(f.level ? GREEN : WHITE);
    place(this.flash, 0, 0, w, h);
    const lwid = this.opts.labelInside ? Math.min(w * 0.66, f.dist * 1.05) : Math.min(Math.max(w * 1.05, f.dist * 0.62), f.dist * 1.0); // 框很宽时标注不跟着无限变大
    const lh = lwid / this.label.aspect, dev = this.opts.device, sh = dev && f.lens ? lwid / this.fbar.aspect : 0, top = this.opts.labelInside ? h / 2 - tc * 3 : -h / 2 - tc * 3;
    this.fbar.visible = sh > 0; if (sh) { this.fbar.scale.set(lwid, sh, 1); this.fbar.position.set(0, top - sh / 2, 0); this.fbar.set(dev, f.focal, f.lens); }
    this.label.size(lwid); this.label.position.set(0, top - sh - lh / 2, 0);
    this.label.visible = !lines || lines.length > 0;
    if (lines && lines.length) this.label.set(lines);
  }
  fire() { this.flashT = 0.35; }
}

// 单手已成 L 形时，在虎口处给一个小角标，告诉使用者「这只手认到了」
export class HandGlyph extends THREE.Group {
  constructor() { super(); this.m = mat(GOLD, 0.95); this.a = bar(this.m); this.b = bar(this.m); this.add(this.a, this.b); this.visible = false; }
  update(info, eyePos) {
    if (!info || !info.ok) { this.visible = false; return; }
    this.visible = true; this.position.copy(info.corner);
    const d = info.corner.distanceTo(eyePos), t = d * 0.006, l = d * 0.06;
    const n = new THREE.Vector3().subVectors(info.corner, eyePos).normalize();
    const x = info.dirT.clone().projectOnPlane(n).normalize(), y = new THREE.Vector3().crossVectors(x, n).normalize();
    if (y.dot(info.dirI) < 0) y.negate();
    this.quaternion.setFromRotationMatrix(new THREE.Matrix4().makeBasis(x, y, new THREE.Vector3().crossVectors(x, y)));
    place(this.a, l / 2, 0, l, t); place(this.b, 0, l / 2, t, l);
  }
}

// 一张停在空间里的照片（拍完后的「相纸」、别人留下的旧照）
export class PhotoPlane extends THREE.Group {
  constructor(opacity = 1) {
    super();
    this.m = new THREE.MeshBasicMaterial({ transparent: true, opacity, depthTest: false, depthWrite: false, side: THREE.DoubleSide, toneMapped: false });
    this.mesh = new THREE.Mesh(geo, this.m); this.mesh.renderOrder = 12; this.mesh.frustumCulled = false;
    this.border = bar(mat(WHITE, opacity), 11);
    this.add(this.border, this.mesh);
  }
  setImage(src) {
    if (this.src === src || !src) return; this.src = src;
    new THREE.TextureLoader().load(src, (t) => { t.colorSpace = THREE.SRGBColorSpace; this.m.map?.dispose(); this.m.map = t; this.m.needsUpdate = true; });
  }
  setSize(w, h, pad = 0) { this.mesh.scale.set(w, h, 1); this.border.scale.set(w + pad * 2, h + pad * 2, 1); this.border.visible = pad > 0; }
  setOpacity(o) { this.m.opacity = o; this.border.material.opacity = o; }
}

// 别人（或自己以前）留下的取景框：金色虚线框 + 半透明旧照
export class GhostFrame extends THREE.Group {
  constructor() {
    super();
    this.mLine = mat(GOLD, 0.95);
    this.dashes = [...Array(40)].map(() => bar(this.mLine, 15));
    this.photo = new PhotoPlane(0.5); this.label = new TextLabel(1024, 220);
    this.add(this.photo, ...this.dashes, this.label); this.visible = false;
  }
  set(f, src) {
    this.f = f; this.position.copy(f.center); this.quaternion.copy(basisQuat(f.right, f.up, f.normal));
    const { w, h } = f, t = f.dist * 0.004; let i = 0;
    const seg = (x0, y0, x1, y1, n) => { for (let k = 0; k < n; k++) { const a = (k + 0.2) / n, b = (k + 0.8) / n, hx = x1 === x0; place(this.dashes[i++], x0 + (x1 - x0) * (a + b) / 2, y0 + (y1 - y0) * (a + b) / 2, hx ? t : Math.abs(x1 - x0) * (b - a), hx ? Math.abs(y1 - y0) * (b - a) : t); } };
    seg(-w / 2, -h / 2, w / 2, -h / 2, 10); seg(-w / 2, h / 2, w / 2, h / 2, 10); seg(-w / 2, -h / 2, -w / 2, h / 2, 10); seg(w / 2, -h / 2, w / 2, h / 2, 10);
    this.photo.setSize(w, h); if (src) this.photo.setImage(src);
    const lw = Math.max(w * 0.72, f.dist * 0.5); this.label.size(lw); this.label.position.set(0, h / 2 + lw / this.label.aspect / 2 + t * 4, 0);
  }
}
