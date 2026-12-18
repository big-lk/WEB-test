// c30（12/18）：応変参考庫の事例集を、第3〜5回の刺激だけ実モデルで作って並べる（6 回の通しはしない。1 事例 3 呼び出し）。
// 使い方（手元サーバーの /aitest/ のページで）：window.CB = {tag: 'CB1', ids: null, par: 4, model: 'gpt-6-luna'}; を置いてから読み込む。
// 事例は /aitest/_dev_casebook_q485.json（tools/aitest_analysis/q485_casebook.json の写し）。結果は window.CBO と tmp_capture/casebook_<tag>.json。
// 判定は python tools/aitest_analysis/q485_casebook.py check tmp_capture/casebook_<tag>.json
// c31（12/18 23:25）：CFG.rateModels=['gpt-6-luna','gpt-6.1-terra'] で評者ごとに rec.ratesBy に残す（rates は一人目）。
// c30b（12/18 22:45）：CFG.rate=true で各刺激を盲評（lvlrate・目安つき、版の名前は渡さない）。CFG.label は記録にだけ残す（評者には渡さない）。採点は q485_score.py。
window.CBO = {out: {}, log: [], done: 0, started: Date.now()};
(async () => {
  const CFG = window.CB || {}; const MODEL = CFG.model || 'gpt-6-luna'; const tag = CFG.tag || 'cb';
  const book = await (await fetch('/aitest/_dev_casebook_q485.json?' + Date.now())).json();
  let cases = book.cases; if (CFG.ids) cases = cases.filter((c) => CFG.ids.includes(c.id));
  const post = async (b) => { for (let a = 0; a < 3; a++) { try { const r = await fetch('/api/aitest/_simuser', {method: 'POST', headers: {'Content-Type': 'application/json'},
    body: JSON.stringify({turn: 9, kind: 'q485stim', sessionId: 'SIMTEST-CB', model: MODEL, ...b})}); const j = await r.json(); if (!j.error) return j; throw new Error(j.error); }
    catch (e) { if (a === 2) throw e; await new Promise((r) => setTimeout(r, 3000 * (a + 1))); } } };
  async function one(c) {
    const seed = 'TEST-' + c.id; const rec = {id: c.id, set: c.set || 'tune', version: book.version, label: CFG.label || '', stages: {}, rates: {}}; window.CBO.out[c.id] = rec;
    const r3 = await post({stage: 't3', userTurns: c.turns.slice(0, 3), interview: c.interview, allocSeed: seed}); rec.stages.t3 = r3;
    const h3 = r3.claim?.head ? [r3.claim.head] : [];
    const r4 = await post({stage: 't4', userTurns: c.turns.slice(0, 4), interview: c.interview, allocSeed: seed, decided: h3}); rec.stages.t4 = r4;
    const h4 = h3.concat(r4.claim?.head ? [r4.claim.head] : []);
    const r5 = await post({stage: 't5', userTurns: c.turns.slice(0, 5), interview: c.interview, decided: h4, avoidKind: r4.log?.xKind || ''}); rec.stages.t5 = r5;
    if (CFG.rate) {
      const IVL = ['相手', '最近の食事', 'いい時間だった瞬間', '気をつかった瞬間', '作ってみたいもの', '食べ終わったあと'];
      for (const [t, r] of [[3, r3], [4, r4], [5, r5]]) {
        const head = r.claim?.head; if (!head) continue;
        const ctx = c.interview.map((a, i) => `${IVL[i]}：${a}`).join('\n') + '\n' + c.turns.slice(0, t).map((u, i) => `第${i + 1}回：${u}`).join('\n');
        const raters = CFG.rateModels || [CFG.rateModel || MODEL]; rec.ratesBy = rec.ratesBy || {};
        for (const rm of raters) {
          let got;
          try { const j = await (await fetch('/api/aitest/_simuser', {method: 'POST', headers: {'Content-Type': 'application/json'},
            body: JSON.stringify({turn: 8, kind: 'lvlrate', anchored: true, sessionId: 'SIMTEST-CB', model: rm, context: ctx, head})})).json(); got = j.judge || j; }
          catch (e) { got = {error: String(e)}; }
          (rec.ratesBy[rm] = rec.ratesBy[rm] || {})['t' + t] = got;
          if (rm === raters[0]) rec.rates['t' + t] = got;
        }
      }
    }
  }
  const queue = cases.slice(); const workers = [];
  for (let w = 0; w < (CFG.par || 4); w++) workers.push((async () => { while (queue.length) { const c = queue.shift(); try { await one(c); } catch (e) { window.CBO.log.push(c.id + ':' + String(e).slice(0, 300)); } window.CBO.done++; } })());
  await Promise.all(workers);
  try { await fetch('/api/aitest/_capture', {method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({name: 'casebook_' + tag, sessionId: 'SIMTEST-CB', data: window.CBO.out})}); window.CBO.saved = true; } catch (e) { window.CBO.saveErr = String(e); }
  window.CBO.finished = Date.now();
})();
