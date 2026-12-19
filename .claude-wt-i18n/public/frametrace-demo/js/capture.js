// FrameTrace · 成像：把取景框对应的画面取出来
// 视频源（摄像头 / 头显 passthrough 相机）用投影重采样；模拟场景直接用与框匹配的相机渲染。
import * as THREE from 'three';

const quad = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), new THREE.ShaderMaterial({
  depthTest: false, depthWrite: false,
  uniforms: { tex: { value: null }, uVP: { value: new THREE.Matrix4() }, uC: { value: new THREE.Vector3() }, uR: { value: new THREE.Vector3() }, uU: { value: new THREE.Vector3() }, uProj: { value: 0 }, uEncode: { value: 0 } },
  vertexShader: 'varying vec2 vUv; void main(){ vUv = uv; gl_Position = vec4(position.xy, 0., 1.); }',
  fragmentShader: `
    varying vec2 vUv; uniform sampler2D tex; uniform mat4 uVP; uniform vec3 uC, uR, uU; uniform float uProj, uEncode;
    vec3 oetf(vec3 c){ return mix(c * 12.92, 1.055 * pow(max(c, vec3(0.)), vec3(1. / 2.4)) - .055, step(.0031308, c)); }
    void main(){
      vec2 uv = vUv; float inside = 1.;
      if (uProj > .5) {
        vec4 p = uVP * vec4(uC + uR * (vUv.x - .5) + uU * (vUv.y - .5), 1.);
        uv = p.xy / p.w * .5 + .5;
        inside = step(0., p.w) * step(0., uv.x) * step(uv.x, 1.) * step(0., uv.y) * step(uv.y, 1.);
      }
      vec3 c = texture2D(tex, uv).rgb;
      if (uEncode > .5) c = oetf(c);
      gl_FragColor = vec4(mix(vec3(.07), c, inside), 1.);
    }`,
}));
quad.frustumCulled = false;
const quadScene = new THREE.Scene(); quadScene.add(quad);
const quadCam = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1);

function sizeFor(frame, longSide) {
  const a = frame.w / frame.h;
  return a >= 1 ? [longSide, Math.round(longSide / a)] : [Math.round(longSide * a), longSide];
}
function withPlainRenderer(renderer, fn) { // XR 会话中渲染到离屏目标时需要临时关掉 xr
  const xr = renderer.xr.enabled, rt = renderer.getRenderTarget();
  renderer.xr.enabled = false;
  try { return fn(); } finally { renderer.setRenderTarget(rt); renderer.xr.enabled = xr; }
}
function readToCanvas(renderer, rt, W, H) {
  const buf = new Uint8Array(W * H * 4);
  renderer.readRenderTargetPixels(rt, 0, 0, W, H, buf);
  const cv = document.createElement('canvas'); cv.width = W; cv.height = H;
  const ctx = cv.getContext('2d'), img = ctx.createImageData(W, H), row = W * 4;
  for (let y = 0; y < H; y++) img.data.set(buf.subarray((H - 1 - y) * row, (H - y) * row), y * row);
  ctx.putImageData(img, 0, 0);
  return cv;
}
function blit(renderer, tex, W, H, setup) {
  const out = new THREE.WebGLRenderTarget(W, H, { depthBuffer: false });
  const u = quad.material.uniforms; u.tex.value = tex; setup(u);
  renderer.setRenderTarget(out); renderer.render(quadScene, quadCam);
  const cv = readToCanvas(renderer, out, W, H);
  out.dispose(); u.tex.value = null;
  return cv;
}

// 视频源：source = { texture, viewProj(Matrix4: 世界 → 源相机裁剪空间) }
export function captureFromVideo(renderer, frame, source, longSide = 1600) {
  const [W, H] = sizeFor(frame, longSide);
  return withPlainRenderer(renderer, () => blit(renderer, source.texture, W, H, (u) => {
    u.uProj.value = 1; u.uEncode.value = 0; // 视频纹理采样出来已是 sRGB 编码
    u.uVP.value.copy(source.viewProj); u.uC.value.copy(frame.center);
    u.uR.value.copy(frame.right).multiplyScalar(frame.w); u.uU.value.copy(frame.up).multiplyScalar(frame.h);
  }));
}

// 模拟场景：在眼睛位置放一台与取景框完全匹配的相机
export function captureFromScene(renderer, scene, frame, eyePos, longSide = 1600) {
  const [W, H] = sizeFor(frame, longSide);
  const cam = new THREE.PerspectiveCamera(2 * Math.atan(frame.h / 2 / frame.dist) * 180 / Math.PI, W / H, 0.05, 600);
  cam.position.copy(eyePos);
  cam.quaternion.setFromRotationMatrix(new THREE.Matrix4().makeBasis(frame.right, frame.up, frame.normal.clone().negate()));
  cam.updateMatrixWorld(true);
  return withPlainRenderer(renderer, () => {
    const lin = new THREE.WebGLRenderTarget(W, H, { type: THREE.HalfFloatType, samples: 4 });
    renderer.setRenderTarget(lin); renderer.clear(); renderer.render(scene, cam);
    const cv = blit(renderer, lin.texture, W, H, (u) => { u.uProj.value = 0; u.uEncode.value = 1; });
    lin.dispose();
    return cv;
  });
}

export function canvasToBlob(cv, q = 0.9) { return new Promise((res) => cv.toBlob((b) => res(b), 'image/jpeg', q)); }
export function thumbOf(cv, long = 360) {
  const s = long / Math.max(cv.width, cv.height), t = document.createElement('canvas');
  t.width = Math.round(cv.width * s); t.height = Math.round(cv.height * s);
  t.getContext('2d').drawImage(cv, 0, 0, t.width, t.height);
  return t.toDataURL('image/jpeg', 0.8);
}
