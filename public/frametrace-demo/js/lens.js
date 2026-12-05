// FrameTrace · 设备的镜头档案：把手里的框换算成「这台手机该用哪颗镜头、要不要数码变焦」
// 焦距为 35 mm 等效值，取自各厂商公布的规格；像素按传感器标称值估算。
export const DEVICES = [
  { id: 'xiaomi17u', name: 'Xiaomi 17 Ultra', main: 23, lenses: [{ f: 14, k: 'uw', mp: 50 }, { f: 23, k: 'main', mp: 50 }, { f: 75, to: 100, k: 'tele', mp: 200 }] },
  { id: 'xiaomi15u', name: 'Xiaomi 15 Ultra', main: 23, lenses: [{ f: 14, k: 'uw', mp: 50 }, { f: 23, k: 'main', mp: 50 }, { f: 70, k: 'tele', mp: 50 }, { f: 100, k: 'tele', mp: 200 }] },
  { id: 'iphone17pro', name: 'iPhone 17 Pro', main: 24, lenses: [{ f: 13, k: 'uw', mp: 48 }, { f: 24, k: 'main', mp: 48 }, { f: 100, k: 'tele', mp: 48 }] },
  { id: 'primes', name: '24 / 35 / 50 / 85', main: null, lenses: [{ f: 24, k: 'prime' }, { f: 35, k: 'prime' }, { f: 50, k: 'prime' }, { f: 85, k: 'prime' }] },
];
export const deviceOf = (id) => DEVICES.find((d) => d.id === id) || DEVICES[0];
export const NATIVE_TOL = 0.04, NEAR_TOL = 0.15;

// 返回 { state: 'native' | 'near' | 'crop' | 'toowide', lens, target, targetLens, crop, mp, hint: 'open' | 'close' }
export function lensInfo(f, dev) {
  const L = dev.lenses, hi = (l) => l.to || l.f;
  for (const l of L) if (f >= l.f * (1 - NATIVE_TOL) && f <= hi(l) * (1 + NATIVE_TOL)) return { state: 'native', lens: l, targetLens: l, target: Math.min(hi(l), Math.max(l.f, f)), crop: 1, mp: l.mp || null };
  if (f < L[0].f) return { state: 'toowide', lens: L[0], targetLens: L[0], target: L[0].f, crop: 1, mp: null, hint: 'close' };
  let base = L[0]; for (const l of L) if (hi(l) <= f) base = l;
  const crop = f / hi(base); let target = null, tl = null, best = 1e9;
  for (const l of L) for (const e of [l.f, hi(l)]) { const d = Math.abs(Math.log(f / e)); if (d < best) { best = d; target = e; tl = l; } }
  return { state: best < Math.log(1 + NEAR_TOL) ? 'near' : 'crop', lens: base, targetLens: tl, target, crop, mp: base.mp ? base.mp / (crop * crop) : null, hint: target < f ? 'open' : 'close' };
}
