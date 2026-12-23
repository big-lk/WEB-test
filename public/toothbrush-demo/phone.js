import { T, list } from './i18n.js';
// 手机 App：六屏，和仿真共用同一份状态
import { FACE, ZONES, HABITS, targetOf, lack, drawRing, newState } from './core.js';
import { Arch } from './arch.js';
const st = (t, dark) => `<div class="st"><span>${t}</span><span>100%</span></div>`;
const tab = n => `<div class="tab">${[T('今天', '今日', 'Today'), T('记录', '記録', 'Log'), T('路线', '順番', 'Route'), T('牙刷', 'ブラシ', 'Brush')].map((x, i) => `<span class="${i === n ? 'on' : ''}">${x}</span>`).join('')}</div>`;
export function mountPhones(el, A) {
  const { S, on, rig } = A, P = (t, cls, b) => `<div class="ph"><h3>${t}</h3><div class="scr ${cls}">${b}</div></div>`;
  el.innerHTML =
    P(T('今天', '今日', 'Today'), '', `${st('21:40')}<div class="bd"><h4 id="p1h"></h4><p class="d" id="p1d"></p><canvas id="p1c" width="520" height="320" style="width:236px;margin:14px auto 6px"></canvas><div class="card"><b>${T('今晚的路线', '今夜の順番', 'Tonight’s route')}</b><p id="p1r"></p></div><button class="go" id="p1go">${T('开始刷牙', 'はじめる', 'Start')}</button></div>${tab(0)}`) +
    P(T('刷牙中', '歯みがき中', 'Brushing'), 'nt', `${st('21:41')}<div class="bd"><div style="display:flex;justify-content:space-between;align-items:end"><div><p class="d">${T('正在刷', 'いま磨いている所', 'Now')}</p><h4 id="p2n"></h4></div><div class="big" id="p2t"></div></div><div id="p2a" class="arch" style="max-width:222px;margin-top:6px"></div><p class="d" id="p2x" style="text-align:center;min-height:42px;font-size:15px"></p><button class="go or" id="p2b"></button></div>`) +
    P(T('刷完', '終わったあと', 'After'), '', `${st('21:44')}<div class="bd"><h4 id="p3h"></h4><p class="d" id="p3d"></p><div id="p3a" class="arch" style="max-width:190px;margin-top:8px"></div><div id="p3l"></div><button class="go or" id="p3b"></button></div>`) +
    P(T('记录', '記録', 'Log'), '', `${st('21:45')}<div class="bd"><h4 id="p4h"></h4><p class="d">${T('最近 14 天，颜色越橙刷得越少', '直近14日。オレンジほど不足', 'Last 14 days; more orange, less brushed')}</p><div class="heat" id="p4g"></div></div>${tab(1)}`) +
    P(T('路线', '順番', 'Route'), '', `${st('21:46')}<div class="bd"><h4>${T('先刷常漏的', '抜けやすい所から', 'Often-missed first')}</h4><p class="d">${T('共 2 分钟，点一区可以调到最前', '約2分。タップで先頭へ', 'About 2 min; tap to move one first')}</p><div id="p5l" style="margin-top:8px"></div></div>${tab(2)}`) +
    P(T('牙刷', 'ブラシ', 'Brush'), '', `${st('21:47')}<div class="bd"><h4>${T('灯环', '光のリング', 'Light rings')}</h4><canvas id="p6c" width="520" height="320" style="width:210px;margin:10px auto"></canvas>
      <p class="d" style="margin-bottom:6px">${T('颜色预览', '色の見え方', 'Color preview')}</p><div class="seg" id="p6s"><button data-v="">${T('橙和绿', '通常', 'Default')}</button><button data-v="d">${T('绿色弱', '2型色覚', 'Deutan')}</button><button data-v="p">${T('红色弱', '1型色覚', 'Protan')}</button></div>
      <p class="d" style="margin:12px 0 6px">${T('常用手', '利き手', 'Hand')}</p><div class="seg" id="p6h"><button data-v="right">${T('右手', '右手', 'Right')}</button><button data-v="left">${T('左手', '左手', 'Left')}</button></div>
      <div class="li" style="margin-top:8px"><span>${T('夜间调暗灯环', '夜は暗くする', 'Dim at night')}</span><button class="tg" id="tg1" aria-pressed="true" aria-label="${T('夜间调暗灯环', '夜は暗くする', 'Dim at night')}"></button></div><div class="li"><span>${T('刷够一区短震', '区画ごとに振動', 'Tap per zone')}</span><button class="tg" id="tg2" aria-pressed="true" aria-label="${T('刷够一区短震', '区画ごとに振動', 'Tap per zone')}"></button></div><div class="li"><span>${T('底座上提示漏刷', '台座で抜けを表示', 'Show misses on dock')}</span><b>${T('1 分钟', '1分', '1 min')}</b></div><div class="li"><span>${T('电量', '電池', 'Battery')}</span><b>${T('约 18 天', '約18日', '~18 days')}</b></div><div class="li"><span>${T('刷头', 'ブラシヘッド', 'Head')}</span><b>${T('还能用 41 天', 'あと41日', '41 days left')}</b></div></div>${tab(3)}`);
  const $ = i => document.getElementById(i), a2 = new Arch($('p2a'), rig.crown, { dark: true }), a3 = new Arch($('p3a'), rig.crown), c1 = $('p1c').getContext('2d'), c6 = $('p6c').getContext('2d');
  let first = null; const order = () => first == null ? S.path : [first, ...S.path.filter(i => i !== first)], jump = () => {};
  const rng = i => { const x = Math.sin(i * 127.1 + 3.7) * 43758.5; return x - Math.floor(x); };
  const mix = p => p >= .97 ? '#12b877' : `color-mix(in srgb,#ff4a14 ${Math.round((1 - p) * 90 + 10)}%,#ffe3da)`;
  function stat() {
    const r = A.habitResult(), miss = S.path.filter(i => r[i] < .97), names = miss.slice(0, 3).map(i => ZONES[i].name);
    $('p1h').textContent = miss.length ? T(`早上有 ${miss.length} 区没刷够`, `今朝は${miss.length}区画が不足`, `${miss.length} zones short this morning`) : T('早上 16 区都刷够了', '今朝は16区画すべて完了', 'All 16 zones done this morning'); $('p1d').textContent = T('今天 7:32，', '今日 7:32、', 'Today 7:32, ') + Math.round(S.sec.reduce((a, b) => a + b, 0)) + T(' 秒', '秒', ' s');
    $('p1r').textContent = T(`从${ZONES[order()[0]].name}开始，先刷常漏的，约 2 分钟。`, `${ZONES[order()[0]].name}から。抜けやすい所を先に、約2分。`, `Start at ${ZONES[order()[0]].name}. Often-missed zones first, about 2 min.`);
    $('p3h').textContent = miss.length ? T(`还差 ${miss.length} 区`, `あと${miss.length}区画`, `${miss.length} zones to go`) : T('都刷够了', 'すべて完了', 'All done'); const need = Math.round(miss.reduce((s, i) => s + targetOf(i) * (1 - r[i]), 0)); $('p3d').textContent = miss.length ? `${list(names)}${miss.length > 3 ? T(' 等', ' ほか', ' …') : ''}` : T('这次没有漏刷', '磨き残しなし', 'Nothing missed');
    $('p3l').innerHTML = `<div class="li" style="margin-top:6px"><span>${T('用时', '時間', 'Time')}</span><b>${Math.floor(S.sec.reduce((a, b) => a + b, 0) / 60)}${T(' 分 ', '分', ' min ')}${Math.round(S.sec.reduce((a, b) => a + b, 0) % 60)}${T(' 秒', '秒', ' s')}</b></div><div class="li"><span>${T('刷够的区', '完了した区画', 'Zones done')}</span><b>${16 - miss.length} / 16</b></div><div class="li"><span>${T('用力过大', '押しつけ', 'Too hard')}</span><b>${T('2 次，都在下左外侧', '2回、下の左奥・外側', '2×, lower left')}</b></div>`;
    $('p3b').textContent = miss.length ? T(`补刷 ${need} 秒`, `あと${need}秒みがく`, `Brush ${need} s more`) : T('完成', '完了', 'Done'); a3.paint({ ...newState(), prog: r, mode: 'recap' }, 0, S.cvd);
    const face = Object.fromEntries(Object.entries(FACE).map(([k, v]) => [k, v[0].toUpperCase() + v.slice(1)])), low = miss.length ? miss.reduce((a, b) => r[a] < r[b] ? a : b) : null; const all = miss.length >= 5 && miss.every(i => ZONES[i].face === 'i');
    $('p4h').textContent = low == null ? T('最近没有常漏的区', '最近、抜けやすい所はなし', 'No often-missed zones') : all ? T('内侧一直刷得不够', '内側がいつも足りない', 'Inner surfaces keep falling short') : T(`最常漏的是${ZONES[low].name}`, `抜けやすいのは${ZONES[low].name}`, `Missed most: ${ZONES[low].name}`);
    $('p4g').innerHTML = ['o', 'i', 'c'].map(f => `<span class="hg">${face[f]}</span>` + ZONES.filter(z => z.face === f).map(z => `<span>${z.short}</span>` + Array.from({ length: 14 }, (_, d) => `<i style="background:${mix(Math.min(1, Math.max(.05, r[z.i] * (.86 + .34 * rng(z.i * 14 + d)) * (r[z.i] >= .97 ? 1.2 : 1))))}"></i>`).join('')).join('')).join('');
    $('p5l').innerHTML = order().map((i, k) => `<div class="li" data-z="${i}" style="cursor:pointer"><em class="${lack(S.sec, i) > .02 ? 'w' : ''}">${k + 1}</em><span>${ZONES[i].name}</span><b>${targetOf(i)}${T(' 秒', '秒', ' s')}</b></div>`).join('');
  }
  const segs = () => { $('p6s').querySelectorAll('button').forEach(b => b.setAttribute('aria-pressed', b.dataset.v === (S.cvd || ''))); $('p6h').querySelectorAll('button').forEach(b => b.setAttribute('aria-pressed', b.dataset.v === S.hand)); };
  on(w => { if (w === 'route') { first = null; stat(); } if (w === 'cvd') stat(); segs(); });
  $('p1go').onclick = () => { S.mode = 'plan'; S.play = true; A.restart(); A.emit('mode'); jump(); };
  $('p2b').onclick = () => { if (S.done) A.restart(); else S.play = !S.play; };
  $('p3b').onclick = () => { const r = A.habitResult(); if (r.every(p => p >= .97)) return; S.mode = 'habit'; A.restart(); S.st.prog = r.slice(); S.st.mode = 'recap'; A.emit('mode'); A.fix(); jump(); };
  $('p5l').onclick = e => { const b = e.target.closest('[data-z]'); if (!b) return; first = +b.dataset.z; const p = order(); S.path = p; stat(); if (S.mode === 'plan') { A.restart(); } };
  $('p6s').onclick = e => { const b = e.target.closest('button'); if (b) A.setCvd(b.dataset.v); }; $('p6h').onclick = e => { const b = e.target.closest('button'); if (b) A.setHand(b.dataset.v); };
  ['tg1', 'tg2'].forEach(k => $(k).onclick = e => e.target.setAttribute('aria-pressed', e.target.getAttribute('aria-pressed') !== 'true'));
  return {
    live(t) {
      const r = A.habitResult(); drawRing(c1, 520, 320, { ...newState(), prog: r, mode: 'recap' }, t, { cv: S.cvd }); drawRing(c6, 520, 320, { ...S.st, map: null }, t, { cv: S.cvd }); a2.paint(S.st, t, S.cvd);
      const s = Math.floor(S.total), nx = S.order[S.k + 1]; $('p2n').textContent = S.done ? T('刷完了', '完了', 'Finished') : ZONES[S.st.cur].name; $('p2t').textContent = `${Math.floor(s / 60)}:${String(s % 60).padStart(2, '0')}`;
      $('p2x').textContent = S.done ? (S.st.prog.some(p => p < .97) ? T('还有橙色的没刷够，放回嘴里就能补', 'オレンジの所が不足。口に戻せば続けられる', 'Orange zones fall short; put it back in to finish them') : T('16 区都刷够了', '16区画すべて完了', 'All 16 zones done')) : nx != null ? T(`下一区：${ZONES[nx].name}`, `次：${ZONES[nx].name}`, `Next: ${ZONES[nx].name}`) : T('最后一区', '最後の区画', 'Last zone'); $('p2b').textContent = S.done ? T('再来一次', 'もう一度', 'Again') : S.play ? T('暂停', '一時停止', 'Pause') : T('继续', '再開', 'Resume');
    }
  };
}
