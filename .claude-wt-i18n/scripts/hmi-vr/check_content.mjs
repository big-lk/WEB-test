// 检查三个方案说的内容和线索、车的动作是否对得上（静态检查 config.js；给了数据目录时再对照日志里实际说出的语音）
// 用法：node check_content.mjs [数据目录 被试编号]
import { CONFIG, CUE_TYPES } from '../../public/hmi-vr/config.js';
import fs from 'fs';
let ok = true; const fail = (m) => { ok = false; console.log('  失败 ' + m); };
const SIDE_CH = { 'left': ['左'], 'right': ['右'], 'front-left': ['左'], 'front-right': ['右'] };
const ACT_WORD = { slow: '减速', left: '向左', right: '向右' };
const E = CONFIG.explain, V = CONFIG.voice, keys = new Set();
for (const c of CONFIG.cues) {
  const k = `${c.type}|${c.side}`; keys.add(k);
  const reason = E.reason[k], line = V.lines[k], act = E.action[c.action];
  if (!act || !act.includes(ACT_WORD[c.action])) fail(`${c.id} A 动作文字与动作 ${c.action} 不符：${act}`);
  if (!reason) fail(`${c.id} 缺 A 的原因文字 ${k}`); else {
    if (!SIDE_CH[c.side].some(ch => reason.startsWith(ch))) fail(`${c.id} A 原因文字方位不符（${c.side}）：${reason}`);
    if (reason.length > 10) fail(`${c.id} A 原因文字超过 10 字：${reason}`);
  }
  if (!line) fail(`${c.id} 缺 C 的语音 ${k}`); else {
    if (!SIDE_CH[c.side].some(ch => line.startsWith(ch))) fail(`${c.id} C 语音方位不符（${c.side}）：${line}`);
    if (line.replace(/[，。]/g, '').length > 13) fail(`${c.id} C 语音超过 13 字：${line}`);
    if (/(减速|让|刹一脚|慢点|靠边)/.test(line) && !/急刹/.test(line)) fail(`${c.id} C 语音在指挥车的动作（应只说哪里、可能出什么事）：${line}`);
  }
}
for (const t of CUE_TYPES) if (![...keys].some(k => k.startsWith(t + '|'))) fail(`类型 ${t} 没有出现在线索里`);
console.log(`静态检查：${keys.size} 种「类型|方位」，${CONFIG.cues.length} 条线索`);
// 对照日志
const [dir, pid] = process.argv.slice(2);
if (dir) {
  const f = fs.readdirSync(dir).filter(n => n.startsWith(pid + '_') && n.endsWith('_events.csv')).sort().pop();
  const rows = fs.readFileSync(`${dir}/${f}`, 'utf8').trim().split('\n').map(l => l.split(','));
  const h = rows[0], col = n => h.indexOf(n), byId = Object.fromEntries(CONFIG.cues.map(c => [c.id, c]));
  let n = 0;
  for (const r of rows.slice(1)) if (r[col('type')] === 'cue_voice') {
    const c = byId[r[col('hazard_id')]], note = r.slice(col('note')).join(','), text = (note.match(/text=([^;]*)/) || [])[1];
    const want = r[col('value')] === 'ack' ? V.ack : V.lines[`${c.type}|${c.side}`];
    if (text !== want) fail(`${c.id} 日志里的语音「${text}」与该线索应说的「${want}」不符`); n++;
  }
  console.log(`日志检查：${n} 次语音`);
}
console.log('结果：' + (ok ? '全部通过' : '有失败项')); process.exit(ok ? 0 : 1);
