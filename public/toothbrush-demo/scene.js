import { T } from './i18n.js';
// 三维部分：牙模、头、手、牙刷，以及 16 个刷牙位置的姿势求解。单位毫米。
// 坐标：x = 刷牙者的左，y = 上，z = 前；原点在咬合面附近。
import * as THREE from 'three';
import { ZONES, LEDS, RING_N, GAP, ledColor, cvd } from './core.js';
const V = (x, y, z) => new THREE.Vector3(x, y, z);
export const EYE = V(-.8, 62, 16), EYE_X = 31, HINGE = V(0, 42, -63), LEN = 255, HEAD_Y = 247;  // 两眼在 x = ±31

function geo(d) {
  const b = s => Uint8Array.from(atob(s), c => c.charCodeAt(0)).buffer, q = new Uint16Array(b(d.v)), p = new Float32Array(q.length);
  for (let i = 0; i < q.length; i++) p[i] = d.lo[i % 3] + q[i] / 65535 * (d.hi[i % 3] - d.lo[i % 3]);
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.BufferAttribute(p, 3)); g.setIndex(new THREE.BufferAttribute(new Uint16Array(b(d.f)), 1));
  g.computeVertexNormals(); return g;
}

/* ---------- 牙刷 ---------- */
// 手柄是一根直圆柱，底端平齐。两圈灯在按钮和刷头接缝之间，同直径、同宽度，和外壳齐平。
export const R0 = 13.4, RINGS = { i: 159, o: 152 }, HALF = 1, BTN = 132, GRIP = 80;   // i 靠刷头 = 内侧，o 靠手 = 外侧；HALF = 透光环半宽
export function profile() {                       // 手柄轮廓（半径, 高度），0 = 底端
  return [[12.6, 0], [13.05, .1], [13.32, .4], [R0, .9], [R0, 1.4], [R0, 40], [R0, 100], [R0, 164], [13.2, 166.4], [12.3, 169.6], [10.4, 173.2], [7.8, 176.2], [6.3, 177.4]];
}
const C = p => new THREE.LatheGeometry(p.map(q => new THREE.Vector2(...q)), 96);
export const MAT = { body: { color: 0x2c2729, roughness: .56, metalness: .12 }, trim: { color: 0x3a3437, roughness: .45, metalness: .2 } };
export function buildBrush() {
  const g = new THREE.Group(), body = new THREE.MeshStandardMaterial(MAT.body), trim = new THREE.MeshStandardMaterial(MAT.trim);
  const P = profile(), pts = [...P.slice(0, 8), ...new THREE.SplineCurve(P.slice(7).map(p => new THREE.Vector2(...p))).getPoints(30).slice(1).map(p => [p.x, p.y])];
  g.add(new THREE.Mesh(C(pts), body), new THREE.Mesh(C([[0, 3], [4, 3], [4.4, 0], [12.6, 0]]), new THREE.MeshStandardMaterial({ ...MAT.body, side: 2 })));
  g.add(new THREE.Mesh(C([[6.1, 178.1], [5.7, 184], [4.2, 198], [3.4, 217], [3.2, 234], [3.3, 240]]), body), new THREE.Mesh(C([[5.6, 177.2], [5.6, 178.4]]), trim));
  // 刷头：椭圆底板 + 刷毛
  const head = new THREE.Mesh(new THREE.CapsuleGeometry(5.6, 13, 8, 24), body); head.scale.z = .42; head.position.set(0, HEAD_Y, 0); g.add(head);
  const br = new THREE.InstancedMesh(new THREE.CylinderGeometry(.85, .85, 9.5, 8), new THREE.MeshStandardMaterial({ roughness: .8 }), 60);
  let n = 0; const m = new THREE.Matrix4().makeRotationX(Math.PI / 2);
  for (let y = -9; y <= 9; y += 2.15) for (let x = -4.2; x <= 4.3; x += 2.1) {
    if ((x / 5.2) ** 2 + (Math.max(0, Math.abs(y) - 6) / 5) ** 2 > 1 || n >= 60) continue;
    m.setPosition(x, HEAD_Y + y, 6.6); br.setMatrixAt(n, m); br.setColorAt(n, new THREE.Color(Math.abs(y) > 6.5 ? 0xcfc6c3 : 0xffffff)); n++;
  } br.count = n; g.add(br);
  // 按键：唯一一颗，和外壳几乎齐平
  const btn = new THREE.Mesh(new THREE.CapsuleGeometry(3.6, 7, 6, 24), trim); btn.scale.z = .16; btn.position.set(0, BTN, 13.2); g.add(btn);
  const ring = new RingLight(); g.add(ring.group); g.userData.ring = ring; return g;
}

// 灯环：灯在里面，外面是乳白透光料，被机身的两处断口分成两个半圈，端头是圆的。光先散开，再从 2 mm 宽的环面均匀出来。
export class RingLight {
  constructor() {
    this.group = new THREE.Group(); this.cvd = null; this.U = { t0: { value: 0 }, sg: { value: 1 } };
    const tex = () => { const x = new THREE.DataTexture(new Float32Array(RING_N * 4), RING_N, 1, THREE.RGBAFormat, THREE.FloatType); x.wrapS = THREE.RepeatWrapping; x.minFilter = x.magFilter = THREE.LinearFilter; return x; };
    const vs = 'varying float y,f;varying vec3 q;void main(){q=position;y=uv.y*2.-1.;vec4 e=modelViewMatrix*vec4(position,1.);f=dot(normalize(normalMatrix*normal),normalize(-e.xyz));gl_Position=projectionMatrix*e;}';
    const head = `uniform sampler2D m;uniform float t0,sg;varying float y,f;varying vec3 q;float run(){float a=atan(q.x,q.z);return (abs(abs(a)-1.5707963)-${(GAP*Math.PI/180).toFixed(4)})*13.4;}vec4 at(float d){float a=sg*(atan(q.x,q.z)-t0)+d;return texture2D(m,vec2(a/6.2831853+.5+.5/80.,.5));}`;
    const cyl = (r, h, y) => new THREE.CylinderGeometry(r, r, h, 144, 1, true).translate(0, y, 0);
    this.parts = ['i', 'o'].map(jaw => {
      const core = tex(), wide = tex();
      const me = new THREE.Mesh(cyl(R0 + .03, HALF * 2, RINGS[jaw]), new THREE.ShaderMaterial({ uniforms: { ...this.U, m: { value: core } }, vertexShader: vs, fragmentShader: head + `void main(){float s=run();if(s<0.||(s<1.&&length(vec2(1.-s,y))>1.))discard;
        vec3 c=(at(0.).rgb*2.+at(.04).rgb+at(-.04).rgb)*.25;float e=1.-smoothstep(.72,1.,abs(y)),k=max(c.r,max(c.g,c.b));vec3 base=vec3(.066,.058,.06);gl_FragColor=vec4(base+c*(.62+.38*e)*1.25+vec3(k*k)*.045*e,1.);
        #include <colorspace_fragment>
        }` }));
      const halo = new THREE.Mesh(cyl(R0 + .16, 15, RINGS[jaw]), new THREE.ShaderMaterial({ transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, uniforms: { ...this.U, m: { value: wide } }, vertexShader: vs, fragmentShader: head + `void main(){
        float d=max(0.,abs(y)*7.5-.8);vec3 c=at(0.).rgb;gl_FragColor=vec4(c*(.42*exp(-d*d*.9)+.20*exp(-d*.75))*(1.-smoothstep(.75,1.,abs(y)))*smoothstep(-2.,.6,run())*smoothstep(.02,.3,abs(f)),1.);
        #include <colorspace_fragment>
        }` })); halo.renderOrder = 3;
      this.group.add(me, halo); return { jaw, core, wide, halo };
    });
  }
  update(st, t) {
    const n = RING_N;
    for (const { jaw, core, wide } of this.parts) {
      const a = core.image.data, b = wide.image.data;
      LEDS[jaw].forEach((l, i) => { let [R, G, B, A] = ledColor(l, st, t); if (this.cvd) [R, G, B] = cvd([R, G, B], this.cvd); [R, G, B].forEach((v, k) => a[i * 4 + k] = (v / 255) ** 2.2 * A ** 1.3); });
      for (let i = 0; i < n; i++) for (let k = 0; k < 3; k++) { let s = 0; for (let d = -3; d <= 3; d++) s += a[((i + d + n) % n) * 4 + k] * [.24, .2, .12, .06][Math.abs(d)]; b[i * 4 + k] = s; }
      core.needsUpdate = wide.needsUpdate = true;
    }
  }
  // 灯的位置固定在机身上。左手的姿势是右手的镜像，图案要翻回来；顺便记下眼睛在手柄的哪一侧
  face(brush, eye) { const l = eye.clone().applyMatrix4(brush.matrixWorld.clone().invert()); this.eyeAt = Math.atan2(l.x, l.z); const u = V(0, 1, 0).transformDirection(brush.matrixWorld.clone().invert()); this.upAt = Math.atan2(u.x, u.z) * 180 / Math.PI; this.U.sg.value = brush.scale.x < 0 ? -1 : 1; }
}

/* ---------- 姿势 ---------- */
// 四种握法：手的模型，和拇指相对按钮允许转到哪里（弧度）
const TH = -.157; export const GRIPS = { free: { name: T('自然握', '自然に握る', 'Natural'), lo: -3.2, hi: 3.2 }, thumb: { name: T('拇指压按钮', '親指をボタンに', 'Thumb on button'), lo: TH - .27, hi: TH + .27 }, back: { name: T('拇指在背面', '親指を裏側に', 'Thumb behind'), lo: TH + 2.8, hi: TH + 3.5 }, pen: { name: T('执笔握', 'ペン持ち', 'Pen grip'), pen: 1, lo: -.6, hi: .6 } };
export class Rig {
  constructor(data) {
    this.root = new THREE.Group(); this.lower = new THREE.Group(); this.root.add(this.lower);
    this.enamel = new THREE.MeshStandardMaterial({ color: 0xffffff, roughness: .28 });
    this.gum = new THREE.MeshStandardMaterial({ color: 0xf0a19c, roughness: .5 });
    this.teeth = {};
    for (const k in data) if (/^t\d\d$/.test(k)) {
      const me = new THREE.Mesh(geo(data[k]), this.enamel.clone()), up = +k[1] < 3; me.userData.fdi = +k.slice(1);
      (up ? this.root : this.lower).add(me); this.teeth[k.slice(1)] = me;
    }
    this.root.add(this.gumU = new THREE.Mesh(geo(data.gumU), this.gum)); this.lower.add(this.gumL = new THREE.Mesh(geo(data.gumL), this.gum));
    this.tongue = new THREE.Mesh(new THREE.SphereGeometry(1, 32, 20), new THREE.MeshStandardMaterial({ color: 0xee8f8c, roughness: .6 })); this.tongue.scale.set(13, 5.5, 25); this.tongue.updateMatrix(); this.tongue.geometry.applyMatrix4(this.tongue.matrix); this.tongue.scale.set(1, 1, 1); this.tongue.updateMatrix(); this.tongue.geometry.translate(-.5, -9, -14); this.lower.add(this.tongue);
    for (const g of this.lower.children) g.geometry.translate(-HINGE.x, -HINGE.y, -HINGE.z); this.lower.position.copy(HINGE);
    const U = this.headU = { open: { value: 0 }, skin: { value: new THREE.Color(0xd9d0cb) }, edge: { value: new THREE.Color(0xffffff) } };
    // 无五官的人台头：只留轮廓和边缘光。下巴跟着下颌转，嘴只是一个柔和的开口
    const vs = `uniform float open;varying vec3 n,p,e;varying float dr;void main(){vec3 r=position;float w=smoothstep(3.,-12.,r.y)*smoothstep(-62.,-5.,r.z)*smoothstep(-110.,-40.,r.y);float a=open*w;vec2 d=vec2(r.y-42.,r.z+63.);r.y=42.+d.x*cos(a)-d.y*sin(a);r.z=-63.+d.x*sin(a)+d.y*cos(a);p=r;dr=92.*sin(open);n=normalMatrix*normal;vec4 m=modelViewMatrix*vec4(r,1.);e=-m.xyz;gl_Position=projectionMatrix*m;}`;
    this.headMat = new THREE.ShaderMaterial({ transparent: true, uniforms: U, vertexShader: vs, fragmentShader: `uniform vec3 skin,edge;varying vec3 n,p,e;varying float dr;
      void main(){vec2 c=vec2(0.,1.-dr*.48),h=vec2(25.+dr*.08,7.+dr*.48);vec2 q=(p.xy-c)/h;float d=pow(pow(abs(q.x),2.3)+pow(abs(q.y),2.3),1./2.3),fr=smoothstep(-20.,0.,p.z);if(fr>.5&&d<1.)discard;
      vec3 N=normalize(n);float f=1.-abs(dot(N,normalize(e))),l=.86+.16*dot(N,normalize(vec3(-.35,.7,.6)));
      float mouth=1.-smoothstep(.55,1.75,length(vec3(p.x*.9,p.y-c.y-4.,(p.z-6.)*.55)/vec3(44.,30.+dr*.45,50.)));
      float body=mix(.93,.10,mouth),a=clamp(body+pow(f,2.)*.85+fr*.35*(1.-smoothstep(1.,1.14,d)),0.,1.);
      a*=smoothstep(-205.,-120.,p.y);vec3 col=mix(skin*l,edge,smoothstep(.45,1.,f)*.75);gl_FragColor=vec4(col,a);
      #include <colorspace_fragment>
      }` });
    this.head = new THREE.Mesh(geo(data.head), this.headMat); this.head.renderOrder = 5; this.face = new THREE.Group(); this.face.add(this.head); this.root.add(this.face);
    this.brush = buildBrush(); this.root.add(this.brush);
    this.skin = new THREE.MeshStandardMaterial({ color: 0xd8cdc7, roughness: .78 });
    this.hand = new THREE.Mesh(geo(data.hand).translate(0, GRIP - 116, 0), this.skin); this.grip = new THREE.Group(); this.grip.add(this.hand); this.root.add(this.grip);
    const set = (k, dy) => ({ g: k === 'hand' ? this.hand.geometry : geo(data[k]), w: V(...data[k].wrist).add(V(0, dy, 0)), f: V(...data[k].forearm).normalize() });
    this.sets = [set('hand', GRIP - 116), set('pen', 0)]; this.style = 'free'; this.wrist = this.sets[0].w; this.fore = this.sets[0].f;
    this.sleeve = new THREE.MeshStandardMaterial({ color: 0xd8cdc7, roughness: .78, vertexColors: true, transparent: true, alphaTest: .02 });
    this.arm = new THREE.Mesh(this.tube(48, 40), this.sleeve); this.root.add(this.arm);
    this.arm.frustumCulled = false;
    this.measure(); this.paintSetup(); this.solve('right');
  }
  tube(n, m) {
    const g = new THREE.BufferGeometry(), ix = []; g.setAttribute('position', new THREE.BufferAttribute(new Float32Array(n * m * 3), 3));
    for (let i = 0; i < n - 1; i++) for (let j = 0; j < m; j++) { const a = i * m + j, b = i * m + (j + 1) % m; ix.push(a, b, a + m, b, b + m, a + m); }
    g.setIndex(ix); g.userData = { n, m };
    const c = new Float32Array(n * m * 4).fill(1), S = (a, b, x) => { x = Math.min(1, Math.max(0, (x - a) / (b - a))); return x * x * (3 - 2 * x); }; // 前臂往肘部渐隐，人只留必要的部分
    for (let i = 0; i < n * m; i++) c[i * 4 + 3] = 1 - S(.3, .56, (i / m | 0) / (n - 1)); g.setAttribute('color', new THREE.BufferAttribute(c, 4)); return g;
  }
  loft(mesh, P, rad) {               // 沿曲线放样
    const { n, m } = mesh.geometry.userData, pos = mesh.geometry.attributes.position, c = new THREE.CatmullRomCurve3(P, false, 'centripetal');
    let u = V(0, 1, 0);
    for (let i = 0; i < n; i++) {
      const s = i / (n - 1), p = c.getPoint(s), t = c.getTangent(s); u.addScaledVector(t, -u.dot(t)).normalize(); const w = t.clone().cross(u), r = rad(s);
      for (let j = 0; j < m; j++) { const a = j / m * Math.PI * 2, x = Math.cos(a) * r, y = Math.sin(a) * r; pos.setXYZ(i * m + j, p.x + u.x * x + w.x * y, p.y + u.y * x + w.y * y, p.z + u.z * x + w.z * y); }
    } pos.needsUpdate = true; mesh.geometry.computeVertexNormals();
  }
  // 从真实牙模量出每颗牙冠的中心、朝外方向和厚度
  measure() {
    this.crown = {}; const order = { u: [17, 16, 15, 14, 13, 12, 11, 21, 22, 23, 24, 25, 26, 27], d: [47, 46, 45, 44, 43, 42, 41, 31, 32, 33, 34, 35, 36, 37] };
    for (const jaw of 'ud') {
      const C = order[jaw].map(t => {
        const p = this.teeth[t].geometry.attributes.position, off = jaw === 'd' ? HINGE : V(0, 0, 0), a = [];
        let e = jaw === 'u' ? 1e9 : -1e9; for (let i = 0; i < p.count; i++) e = jaw === 'u' ? Math.min(e, p.getY(i)) : Math.max(e, p.getY(i));
        const c = V(0, 0, 0); for (let i = 0; i < p.count; i++) if (Math.abs(p.getY(i) - e) < 7) { const q = V().fromBufferAttribute(p, i).add(off); a.push(q); c.add(q); }
        return { t, a, c: c.divideScalar(a.length), e: e + off.y };
      });
      C.forEach((q, i) => {
        const T = C[Math.min(13, i + 1)].c.clone().sub(C[Math.max(0, i - 1)].c).setY(0).normalize(), o = V(-T.z, 0, T.x);
        if (o.dot(q.c.clone().setY(0).sub(V(0, 0, -25))) < 0) o.negate();
        q.o = o; q.wo = Math.max(...q.a.map(v => v.clone().sub(q.c).dot(o))); q.wi = Math.max(...q.a.map(v => -v.clone().sub(q.c).dot(o))); q.T = T; q.wt = Math.max(...q.a.map(v => Math.abs(v.clone().sub(q.c).dot(T)))); delete q.a; this.crown[q.t] = q;
      });
    }
  }
  // 牙面按 16 区分类，之后随进度着色
  paintSetup() {
    for (const t in this.teeth) {
      const me = this.teeth[t], g = me.geometry, p = g.attributes.position, nn = g.attributes.normal, C = this.crown[t], up = +t[0] < 3, off = up ? V(0, 0, 0) : HINGE;
      const side = +t[1] < 4 ? 'f' : (t[0] === '2' || t[0] === '3') ? 'l' : 'r', jaw = up ? 'u' : 'd', id = new Int8Array(p.count), wt = new Float32Array(p.count);
      for (let i = 0; i < p.count; i++) {
        const v = V().fromBufferAttribute(p, i).add(off), h = Math.abs(v.y - C.e), ny = nn.getY(i) * (up ? -1 : 1), d = v.sub(C.c).dot(C.o);
        id[i] = ZONES.findIndex(z => z.id === `${jaw}-${side}-${side !== 'f' && ny > .55 && h < 5 ? 'c' : d > 0 ? 'o' : 'i'}`); wt[i] = Math.max(0, 1 - Math.max(0, h - 6) / 3);
      }
      g.setAttribute('color', new THREE.BufferAttribute(new Float32Array(p.count * 3).fill(1), 3)); me.material.vertexColors = true; me.material.needsUpdate = true; me.userData.id = id; me.userData.wt = wt;
    }
  }
  paint(st, t, on = true, cv = null) {
    const E = [.96, .92, .84], pulse = .5 + .5 * Math.sin(t * Math.PI * 2.8), Z = ZONES.map((z, i) => {
      if (!on) return [E, 0]; const p = st.prog[i], c = cv ? cvd(p >= .97 ? [22, 214, 138] : [255, 74, 20], cv) : p >= .97 ? [22, 214, 138] : [255, 74, 20];
      return [c.map(v => (v / 255) ** 2.2), i === st.cur ? .25 + .6 * pulse : p >= .97 ? .6 : st.mode === 'recap' ? .8 : .3];
    });
    for (const k in this.teeth) { const me = this.teeth[k], c = me.geometry.attributes.color, { id, wt } = me.userData;
      for (let i = 0; i < id.length; i++) { const [q, a0] = Z[id[i]], a = a0 * wt[i]; c.setXYZ(i, E[0] + (q[0] - E[0]) * a, E[1] + (q[1] - E[1]) * a, E[2] + (q[2] - E[2]) * a); } c.needsUpdate = true; }
  }
  open(z) { return z.face === 'o' ? (z.side === 'f' ? .06 : .1) : z.face === 'c' ? .42 : z.side === 'f' ? .5 : .44; }
  target(z, s) {                      // z 区内走到 s(0..1) 时刷毛对着哪里
    const row = z.side === 'f' ? (z.jaw === 'u' ? [13, 12, 11, 21, 22, 23] : [43, 42, 41, 31, 32, 33]) : ({ ul: [24, 25, 26, 27], ur: [14, 15, 16, 17], dl: [34, 35, 36, 37], dr: [44, 45, 46, 47] })[z.jaw + z.side];
    const f = s * (row.length - 1), i = Math.min(row.length - 2, f | 0), k = f - i, A = this.crown[row[i]], B = this.crown[row[i + 1]], L = (a, b) => a + (b - a) * k;
    const c = A.c.clone().lerp(B.c, k), o = A.o.clone().lerp(B.o, k).normalize(), gum = z.jaw === 'u' ? 1 : -1; let p, b;
    if (z.face === 'c') { p = c.clone().setY(L(A.e, B.e)); b = V(0, gum, 0); }
    else { const w = z.face === 'o' ? L(A.wo, B.wo) : L(A.wi, B.wi), sg = z.face === 'o' ? 1 : -1; p = c.clone().addScaledVector(o, sg * w); p.y += gum * 1.2; b = o.clone().multiplyScalar(-sg).add(V(0, gum * .35, 0)).normalize(); }
    if (z.jaw === 'd') { const q = new THREE.Quaternion().setFromAxisAngle(V(1, 0, 0), this.open(z)); p.sub(HINGE).applyQuaternion(q).add(HINGE); b.applyQuaternion(q); }
    return { p, b };
  }
  exit(z) {                          // 手柄从嘴里出来经过的点（右手）
    const u = z.jaw === 'u', S = z.side === 'l' ? 1 : -1;
    if (z.side === 'f') return z.face === 'o' ? null : u ? V(-6, -42, 44) : V(-8, 14, 66);
    const y = u ? -9 : z.face === 'o' ? -4 : -16;
    if (z.face === 'o') return V(S * 31, u ? -6 : -8, 27);
    if (z.face === 'c') return V(S * 9 - 4, y - (u ? 3 : 0), 40);
    return V(S * -1 - 5, y - 1, 40);
  }
  pose(z, s, tw = this.tilt?.[ZONES.indexOf(z)] || [0, 0]) {
    const { p, b } = this.target(z, s), c = p.clone().addScaledVector(b, -10.4), e = this.exit(z);
    const a = e ? c.clone().sub(e).normalize() : V(.9, .1, -.42).normalize(); // tw = 手柄左右、上下再偏多少（弧度）
    a.applyAxisAngle(V(0, 1, 0), tw[0]).applyAxisAngle(V(0, 1, 0).cross(a).normalize(), tw[1]); let bb = b.clone().addScaledVector(a, -b.dot(a)).normalize();
    const X = a.clone().cross(bb), q = new THREE.Quaternion().setFromRotationMatrix(new THREE.Matrix4().makeBasis(X, a, bb));
    return { q, p: c.clone().addScaledVector(a, -HEAD_Y) };
  }
  // 握姿：手绕手柄转一个角度，取手腕弯得最少、又不离开常用握法太远的那个
  armFor(ps, phi) {
    const Q = ps.q.clone().multiply(new THREE.Quaternion().setFromAxisAngle(V(0, 1, 0), phi)), w = this.wrist.clone().applyQuaternion(Q).add(ps.p), f = this.fore.clone().applyQuaternion(Q);
    const S = V(-172, -172, -70), U = 285, Fo = 245, d = S.clone().sub(w), D = Math.min(d.length(), U + Fo - 4), n = d.normalize();
    const x = (D * D + Fo * Fo - U * U) / (2 * D), r = Math.sqrt(Math.max(0, Fo * Fo - x * x)), side = f.clone().addScaledVector(n, -f.dot(n)).normalize();
    const E = w.clone().addScaledVector(n, x).addScaledVector(side, r), fd = E.clone().sub(w).normalize(), bend = Math.acos(Math.min(1, fd.dot(f)));
    let c = bend ** 2 + (this.style === 'back' ? 0 : .8 * (phi + .1) ** 2) + (E.x > -120 ? ((E.x + 120) / 90) ** 2 : 0) + (E.y > -150 ? ((E.y + 150) / 160) ** 2 : 0);
    return { c, w, E, S, f, Q, bend, phi };
  }
  solve(hand, style = this.style) {
    this.handed = hand; this.style = style; const G = GRIPS[style], st = this.sets[G.pen ? 1 : 0]; this.hand.geometry = st.g; this.wrist = st.w; this.fore = st.f; this.tilt = null; const T = [], D = Math.PI / 180;
    this.poses = ZONES.map((z, i) => {
      let b = null; for (let yw = -18; yw <= 18; yw += 6) for (let pt = -24; pt <= 12; pt += 6) {
        const ps = this.pose(z, .5, [yw * D, pt * D]); for (let k = 0, n = Math.ceil((G.hi - G.lo) / .175); k <= n; k++) { const r = this.armFor(ps, G.lo + (G.hi - G.lo) * k / n); r.c += (yw / 30) ** 2 + (pt / 30) ** 2; if (!b || r.c < b.c) b = { ...r, ps, tw: [yw * D, pt * D] }; } }
      T[i] = b.tw; return { phi: b.phi, bend: b.bend, elbow: b.E, q: b.ps.q, p: b.ps.p, Q: b.Q };
    }); this.tilt = T;
    // 换区代价：手和牙刷一起要转多少（弧度）+ 手挪多远
    this.cost = ZONES.map((_, i) => ZONES.map((_, j) => { const A = this.poses[i], B = this.poses[j]; return A.Q.angleTo(B.Q) + .5 * A.q.angleTo(B.q) + A.p.distanceTo(B.p) / 200; }));
    if (hand === 'left') { const m = ZONES.map(z => ZONES.findIndex(y => y.id === z.id.replace(/-[lr]-/, k => k === '-l-' ? '-r-' : '-l-'))); const c = this.cost; this.cost = c.map((_, i) => c.map((_, j) => c[m[i]][m[j]])); }
  }
  mir(i) { const z = ZONES[i]; return this.handed === 'left' ? ZONES.findIndex(y => y.id === z.id.replace(/-[lr]-/, k => k === '-l-' ? '-r-' : '-l-')) : i; }
  // 摆到第 i 区的 s 位置；from/k 用于两区之间过渡
  apply(i, s, from = -1, k = 1) {
    const L = this.handed === 'left', g = j => { const m = this.mir(j), z = ZONES[m], ps = this.pose(z, s); return { ps, phi: this.poses[m].phi, op: this.open(z) }; };
    let B = g(i), op = B.op, { ps, phi } = B;
    if (k < 1 && from >= 0) {
      const A = g(from), e = k * k * (3 - 2 * k), out = Math.sin(Math.PI * e), q = A.ps.q.clone().slerp(ps.q, e), hA = V(0, HEAD_Y, 0).applyQuaternion(A.ps.q).add(A.ps.p), hB = V(0, HEAD_Y, 0).applyQuaternion(ps.q).add(ps.p), h = hA.lerp(hB, e);
      h.z += out * 26; ps = { q, p: h.addScaledVector(V(0, 1, 0).applyQuaternion(q), -HEAD_Y) }; phi = A.phi + Math.atan2(Math.sin(phi - A.phi), Math.cos(phi - A.phi)) * e; op = A.op + (op - A.op) * e + out * .12;
    }
    this.jaw = op; this.lower.rotation.x = op; this.headU.open.value = op;
    const ar = this.armFor(ps, phi), M = p => L ? V(-p.x, p.y, p.z) : p;
    if (L) { this.brush.position.copy(M(ps.p)); this.brush.quaternion.set(ps.q.x, -ps.q.y, -ps.q.z, ps.q.w); this.brush.scale.x = -1; } else { this.brush.position.copy(ps.p); this.brush.quaternion.copy(ps.q); this.brush.scale.x = 1; }
    const H = this.grip; H.position.copy(this.brush.position); H.scale.x = L ? -1 : 1; const Q = ar.Q; L ? H.quaternion.set(Q.x, -Q.y, -Q.z, Q.w) : H.quaternion.copy(Q);
    const d = ar.E.clone().sub(ar.w).normalize(), w0 = ar.w.clone().addScaledVector(ar.f, -16), w1 = ar.w.clone().addScaledVector(ar.f, 28).addScaledVector(d, 6);
    this.loft(this.arm, [w0, w1, w1.clone().addScaledVector(d, 50), ar.E.clone().lerp(ar.w, .25), ar.E, ar.E.clone().lerp(ar.S, .4), ar.S].map(M), s => 13 + 15 * Math.min(1, s * 8) ** .7 + 14 * Math.min(1, s * 2));
    this.brush.updateMatrixWorld(true); this.brush.userData.ring.face(this.brush, EYE); return ar;
  }
}
