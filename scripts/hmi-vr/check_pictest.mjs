// 检查图片测试页：A、B 两套各走一遍。前 3 张点在线索位置上，后 3 张点在图的左上角，确认保存的命中数是 3，并且文字、顺序都记下来了。
// 用法：先开 server.py，再 node check_pictest.mjs 数据目录
import { createRequire } from 'module';
import fs from 'fs';
const require = createRequire(import.meta.url);
const { chromium } = require(process.env.PW_MODULE || 'playwright');
const dataDir = process.argv[2] || 'output/hmi-vr-data', PORT = process.env.PORT || 8000;
const browser = await chromium.launch({ executablePath: process.env.PW_CHROME || undefined });
let ok = true;
for (const [set, phase] of [['A', 'pre'], ['B', 'post']]) {
  const pid = `PT${set}`, page = await browser.newPage({ viewport: { width: 1000, height: 900 } });
  page.on('pageerror', e => { ok = false; console.log('ERR', String(e)); });
  await page.goto(`http://localhost:${PORT}/pictest.html?pid=${pid}&set=${set}&phase=${phase}`);
  const items = (await (await page.request.get(`http://localhost:${PORT}/pictest/items.json`)).json()).items.filter(it => it.set === set);
  await page.click('#start');
  for (let i = 0; i < 6; i++) {
    await page.waitForFunction(() => document.getElementById('pic').complete && document.getElementById('pic').naturalWidth > 0);
    const file = await page.evaluate(() => document.getElementById('pic').src.split('/').pop()), it = items.find(x => x.file === file);
    const b = await page.locator('#pic').boundingBox();
    const [x, y] = i < 3 ? [it.x, it.y] : [0.04, 0.06];
    await page.mouse.click(b.x + b.width * x, b.y + b.height * y);
    await page.fill('#what', `测试回答 ${i + 1}`); await page.click('#next');
  }
  await page.waitForFunction(() => document.body.dataset.saved);
  const rec = JSON.parse(fs.readFileSync(`${dataDir}/${pid}_survey_pic_${phase}.json`, 'utf8'));
  const n = Object.keys(rec.answers).filter(k => k.endsWith('_text')).length;
  const pass = rec.answers.pt_hits === 3 && n === 6 && rec.set === set && await page.evaluate(() => document.body.dataset.saved) === 'server';
  ok = ok && pass; console.log(`${set} ${phase}: 命中 ${rec.answers.pt_hits}（应为 3），文字 ${n} 条，${pass ? '通过' : '未通过'}`);
  await page.close();
}
await browser.close(); process.exit(ok ? 0 : 1);
