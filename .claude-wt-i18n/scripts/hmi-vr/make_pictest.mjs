// 生成「接下来看哪里」图片测试的素材：跳到指定线索前、在预防动作开始之前暂停并截图，同时算出线索参考点在图上的位置。
// 用法：先开 server.py，再 node make_pictest.mjs 输出目录 [到达前秒数=1.7]   （需要 Playwright；PW_CHROME 可指定浏览器路径）
// A 套取第一段、B 套取第三段的线索（这两段没有提示，也不出现在第二段的录像里），每套六种类型各一题。
import { createRequire } from 'module';
import fs from 'fs';
const require = createRequire(import.meta.url);
const { chromium } = require(process.env.PW_MODULE || 'playwright');
const [outDir = 'public/hmi-vr/pictest', ttaArg = '1.7'] = process.argv.slice(2);
const TTA = +ttaArg, PORT = process.env.PORT || 8000, W = 1280, H = 720, CLIP_Y = 150, CLIP_H = 420;   // 出图时隐藏座舱（A 柱会挡住左侧的线索），只截地平线上下这一条
const SETS = { A: ['C01', 'C09', 'C03', 'C04', 'C05', 'C10'], B: ['C44', 'C38', 'C37', 'C39', 'C42', 'C41'] };   // 两套里「右前近处」的题各 3 道，位置分的难度对齐
// 与 cues.js 的 REF 相同：该看的那个位置（相对线索物体原点，米）
const REF = {
  parked_front: s => (s.includes('right') ? [1.9, 0.9, -0.6] : [-2.4, 0.9, -1.6]),
  bus_stop: s => (s.includes('right') ? [1.9, 0.9, -0.8] : [-12.9, 1.0, 0]),
  blind_junction: s => (s === 'right' ? [5, 1.0, 0] : [-15.5, 1.0, 0]),
  door_zone: () => [1.95, 1.0, 0.4], cyclist: () => [1.35, 1.1, 0], lead_brake: () => [-3.5, 0.9, -9.5],
};
fs.mkdirSync(outDir, { recursive: true });
const browser = await chromium.launch({ executablePath: process.env.PW_CHROME || undefined, args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
const page = await browser.newPage({ viewport: { width: W, height: H } });
page.on('pageerror', e => console.log('ERR', String(e)));
await page.goto(`http://localhost:${PORT}/index.html?sim=1&speed=1&pid=PIC&cond=A&simLook=0,0,0`);
await page.waitForFunction(() => window.HMI && HMI.cues && HMI.S.phase === 'drive', null, { timeout: 60000 });
await page.evaluate(() => { HMI.CONFIG.cue.actionLeadSec = 0; HMI.CONFIG.cue.hintLeadSec = 0; });   // 出图时不做预防动作：图里是动作之前的样子
const items = [];
const order = [...SETS.A.map(id => ['A', id]), ...SETS.B.map(id => ['B', id])].sort((a, b) => a[1].localeCompare(b[1]));
for (const [set, id] of order) {
  await page.evaluate(([id, lead]) => {            // 跳到这个线索前 lead 秒的位置
    const c = HMI.cues.cues.find(c => c.id === id), v = HMI.S.egoSpeed || HMI.CONFIG.cruiseKmh / 3.6;
    HMI.S.timeScale = 1; HMI.S.s = Math.max(HMI.S.s, c.sEff - v * lead);
  }, [id, TTA + 5]);
  await page.waitForFunction(([id, tta]) => {
    const c = HMI.cues.cues.find(c => c.id === id);
    if (c.state === 'open' && c.tta <= tta) { HMI.S.timeScale = 0; return true; }
    return c.state === 'done' || c.state === 'gone';
  }, [id, TTA], { timeout: 120000, polling: 'raf' });
  const info = await page.evaluate(([id, ref]) => {
    const c = HMI.cues.cues.find(c => c.id === id), cam = HMI.camera;
    cam.rotation.set(-0.06, 0, 0, 'YXZ'); cam.updateMatrixWorld(true); document.getElementById('ui').style.display = 'none';
    let cab = null; cam.parent.traverse(o => { if (o.isGroup && Math.abs(o.position.y - 0.86) < 1e-6 && Math.abs(o.position.z + 0.45) < 1e-6) cab = o.parent; });   // 方向盘所在的座舱组
    if (cab) { cab.visible = false; window.__cab = cab; }
    if (!c.obj) return { id, state: c.state };
    c.obj.updateMatrixWorld(true);
    const V = cam.position.constructor, p = new V(ref[0], ref[1], ref[2]).applyMatrix4(c.obj.matrixWorld);
    const camPos = new V().setFromMatrixPosition(cam.matrixWorld), dist = p.distanceTo(camPos);
    const edge = p.clone().add(new V(0, 1.6, 0)).project(cam); p.project(cam);     // 上方 1.6 m 处，用来估计这个距离下的像素尺度
    return { id, type: c.type, side: c.side, state: c.state, tta: +c.tta.toFixed(2), seg: HMI.S.segment, dist: +dist.toFixed(1),
      x: +((p.x + 1) / 2).toFixed(4), y: +((1 - p.y) / 2).toFixed(4), r: +Math.abs((edge.y - p.y) / 2).toFixed(4), speed: +(HMI.S.egoSpeed * 3.6).toFixed(1) };
  }, [id, REF[(await page.evaluate(id => HMI.cues.cues.find(c => c.id === id).type, id))]((await page.evaluate(id => HMI.cues.cues.find(c => c.id === id).side, id)))]);
  await page.waitForTimeout(500);
  const n = (set === 'A' ? SETS.A : SETS.B).indexOf(id) + 1, file = `${set}${n}.jpg`;
  await page.screenshot({ path: `${outDir}/${file}`, type: 'jpeg', quality: 86, clip: { x: 0, y: CLIP_Y, width: W, height: CLIP_H } });
  info.y = +((info.y * H - CLIP_Y) / CLIP_H).toFixed(4); info.r = +(info.r * H / CLIP_H).toFixed(4);   // 换算到裁剪后的图
  items.push({ set, n, file, cue: id, ...info }); console.log(JSON.stringify(items.at(-1)));
  await page.evaluate(() => { document.getElementById('ui').style.display = ''; if (window.__cab) window.__cab.visible = true; });
}
await browser.close();
items.sort((a, b) => (a.set + a.n).localeCompare(b.set + b.n));
fs.writeFileSync(`${outDir}/items.json`, JSON.stringify({ width: W, height: CLIP_H, tta: TTA, items }, null, 1));
