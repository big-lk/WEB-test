// 图片测试「接下来看哪里」：每题一张路况图，点一下最想看的地方，再写一句那里可能出现什么。
// 网址参数：pid 编号；set=A 或 B（哪一套图）；phase=pre 或 post（前测 / 后测，决定保存的表名 pic_pre / pic_post）；next=做完后跳转的地址（可选）。
// 位置分自动算（点在线索参考点附近记 1）；文字分由人工评（保存的 *_text 列），两项各 0–1，每题 0–2。
// 保存方式与问卷页相同：先发给 server.py（…/survey?pid=&form=pic_pre），发不出去时下载 JSON。
const qs = new URLSearchParams(location.search), $ = id => document.getElementById(id);
const set = (qs.get('set') || 'A').toUpperCase() === 'B' ? 'B' : 'A';
const phase = qs.get('phase') === 'post' ? 'post' : 'pre', form = `pic_${phase}`;
const HIT_MIN = 0.05, HIT_K = 1.0;            // 命中半径：参考点周围约 1.6 m 在图上的大小，且不小于图高的 5%。保存了 *_dist，事后可以换阈值重算
$('pid').value = qs.get('pid') || localStorage.getItem('hmi_pid') || '';

const data = await (await fetch('./pictest/items.json')).json();
const items = data.items.filter(it => it.set === set);
function rng(seedStr) {                       // 按编号固定的出题顺序，同一个人重开页面顺序不变
  let h = 2166136261; for (const ch of seedStr) { h ^= ch.charCodeAt(0); h = Math.imul(h, 16777619); }
  return () => { h ^= h << 13; h ^= h >>> 17; h ^= h << 5; return ((h >>> 0) % 1e6) / 1e6; };
}
let order = [], i = 0, click = null, shownAt = 0, pid = '';
const answers = {}, started = new Date().toISOString();

$('start').addEventListener('click', () => {
  pid = $('pid').value.trim(); if (!pid) { $('msg0').textContent = '请先填写编号。'; $('pid').focus(); return; }
  const r = rng(pid + set + phase); order = items.map(it => [r(), it]).sort((a, b) => a[0] - b[0]).map(x => x[1]);
  $('intro').hidden = true; $('task').hidden = false; show();
});
function show() {
  const it = order[i]; click = null; $('mark').hidden = true; $('what').value = ''; $('msg').textContent = '';
  $('step').textContent = `第 ${i + 1} / ${order.length} 张`; $('next').textContent = i === order.length - 1 ? '完成' : '下一张';
  $('pic').onload = () => { shownAt = performance.now(); }; $('pic').src = `./pictest/${it.file}`;
}
$('stage').addEventListener('click', e => {
  const b = $('pic').getBoundingClientRect(); if (!b.width) return;
  click = { x: (e.clientX - b.left) / b.width, y: (e.clientY - b.top) / b.height, ms: Math.round(performance.now() - shownAt) };
  $('mark').style.left = `${click.x * 100}%`; $('mark').style.top = `${click.y * 100}%`; $('mark').hidden = false; $('msg').textContent = '';
});
$('next').addEventListener('click', async () => {
  const it = order[i], text = $('what').value.trim();
  if (!click) { $('msg').textContent = '请先在图上点一下。'; return; }
  if (!text) { $('msg').textContent = '请写一句那里可能出现什么。'; $('what').focus(); return; }
  const aspect = data.width / data.height;     // 距离按图高归一，横向乘以宽高比
  const d = Math.hypot((click.x - it.x) * aspect, click.y - it.y), rad = Math.max(HIT_MIN, it.r * HIT_K), k = `pt_${it.file.replace('.jpg', '')}`;
  Object.assign(answers, { [`${k}_x`]: +click.x.toFixed(4), [`${k}_y`]: +click.y.toFixed(4), [`${k}_dist`]: +d.toFixed(4), [`${k}_hit`]: d <= rad ? 1 : 0,
    [`${k}_ms`]: click.ms, [`${k}_pos`]: i + 1, [`${k}_type`]: it.type, [`${k}_text`]: text });
  if (++i < order.length) return show();
  answers.pt_hits = order.reduce((n, it) => n + answers[`pt_${it.file.replace('.jpg', '')}_hit`], 0);
  const cond = qs.get('cond') || localStorage.getItem('hmi_cond') || '';
  const rec = { pid, form, cond, set, started_at: started, submitted_at: new Date().toISOString(), answers };
  localStorage.setItem('hmi_pid', pid); localStorage.setItem(`hmi_survey_${form}_${pid}`, JSON.stringify(rec));
  let saved = false;
  try {
    const r = await fetch(`./survey?pid=${encodeURIComponent(pid)}&form=${form}`, { method: 'POST', body: JSON.stringify(rec), headers: { 'Content-Type': 'application/json' } });
    saved = r.ok && (await r.json()).ok === true;
  } catch (e) { /* 没有连电脑端服务 */ }
  if (!saved) {
    const a = document.createElement('a'); a.href = URL.createObjectURL(new Blob([JSON.stringify(rec, null, 2)], { type: 'application/json' })); a.download = `${pid}_survey_${form}.json`; a.click();
    $('doneMsg').textContent = '没能发送到电脑端，已把回答下载为文件，请交给实验者。';
  }
  $('task').hidden = true; $('done').hidden = false; document.body.dataset.saved = saved ? 'server' : 'download';
  const next = qs.get('next'); if (next) setTimeout(() => { location.href = next; }, 800);
});
