// FrameTrace · 痕迹的保存（浏览器本机 IndexedDB；不可用时退回内存）
// 一条痕迹 = 眼睛位姿 + 取景框（存成相对眼睛的局部坐标）+ 照片 + 元数据。新痕迹默认私密。
import * as THREE from 'three';

const DB = 'frametrace', STORE = 'traces';
let dbp = null; const mem = new Map();
function open() {
  if (dbp) return dbp;
  dbp = new Promise((res) => {
    try {
      const rq = indexedDB.open(DB, 1);
      rq.onupgradeneeded = () => rq.result.createObjectStore(STORE, { keyPath: 'id' });
      rq.onsuccess = () => res(rq.result); rq.onerror = () => res(null); rq.onblocked = () => res(null);
    } catch { res(null); }
  });
  return dbp;
}
async function tx(mode, fn) {
  const db = await open(); if (!db) return null;
  return new Promise((res) => { try { const t = db.transaction(STORE, mode), rq = fn(t.objectStore(STORE)); t.oncomplete = () => res(rq ? rq.result : true); t.onerror = t.onabort = () => res(null); } catch { res(null); } });
}
export const store = {
  persistent: true,
  async all() { const r = await tx('readonly', (s) => s.getAll()); if (!r) { this.persistent = false; return [...mem.values()].sort((a, b) => b.createdAt - a.createdAt); } return r.sort((a, b) => b.createdAt - a.createdAt); },
  async put(t) { mem.set(t.id, t); const r = await tx('readwrite', (s) => s.put(t)); if (!r) this.persistent = false; return t; },
  async del(id) { mem.delete(id); await tx('readwrite', (s) => s.delete(id)); },
  async clear() { mem.clear(); await tx('readwrite', (s) => s.clear()); },
};

export const newId = () => 't' + Date.now().toString(36) + Math.random().toString(36).slice(2, 6);
const arr = (v) => v.toArray().map((x) => +x.toFixed(5));

// 取景框（世界坐标）→ 可保存的几何：眼睛位姿 + 相对眼睛的框
export function packGeometry(frame, eye) {
  const inv = eye.quat.clone().invert();
  const loc = (v) => arr(v.clone().applyQuaternion(inv));
  return { eye: { p: arr(eye.pos), q: arr(eye.quat) }, local: { c: loc(frame.center.clone().sub(eye.pos)), r: loc(frame.right), u: loc(frame.up), w: +frame.w.toFixed(5), h: +frame.h.toFixed(5) } };
}
// 保存的几何 → 世界坐标的取景框。eyeOverride 用于空间锚点恢复后的位姿
export function unpackFrame(geom, eyeOverride) {
  const pos = eyeOverride ? eyeOverride.pos : new THREE.Vector3().fromArray(geom.eye.p), quat = eyeOverride ? eyeOverride.quat : new THREE.Quaternion().fromArray(geom.eye.q);
  const w = (a) => new THREE.Vector3().fromArray(a).applyQuaternion(quat);
  const center = w(geom.local.c).add(pos), right = w(geom.local.r).normalize(), up = w(geom.local.u).normalize();
  const normal = new THREE.Vector3().crossVectors(up, right).normalize(), dist = center.distanceTo(pos);
  return { center, right, up, normal, w: geom.local.w, h: geom.local.h, dist, eyePos: pos.clone(), eyeQuat: quat.clone() };
}

export const blobToDataURL = (b) => new Promise((res) => { const r = new FileReader(); r.onload = () => res(r.result); r.readAsDataURL(b); });
export const dataURLToBlob = async (u) => { const [head, b64] = u.split(','), bin = atob(b64), a = new Uint8Array(bin.length); for (let i = 0; i < bin.length; i++) a[i] = bin.charCodeAt(i); return new Blob([a], { type: (head.match(/data:([^;]+)/) || [])[1] || 'image/jpeg' }); };

// 分享包：只导出主动标记为「分享」的痕迹
export async function exportPack(traces) {
  const out = [];
  for (const t of traces.filter((x) => x.shared)) { const { blob, thenBlob, ...rest } = t; out.push({ ...rest, photo: blob ? await blobToDataURL(blob) : null }); }
  return JSON.stringify({ app: 'FrameTrace', version: 1, exportedAt: Date.now(), traces: out });
}
export async function importPack(text) {
  const data = JSON.parse(text); if (data.app !== 'FrameTrace' || !Array.isArray(data.traces)) throw new Error('format');
  const out = [];
  for (const t of data.traces) { const { photo, ...rest } = t; out.push({ ...rest, id: newId(), author: 'other', shared: false, imported: true, blob: photo ? await dataURLToBlob(photo) : null }); }
  return out;
}
