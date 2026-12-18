// c27（12/18 孔 02:41）：ab-q485 の 6 回を模擬参加者で通す。set:'real'＝11/30 の試しの実際の面接と入力の書き方を学んだ模擬、'new'＝新しい二人。
// 使い方：window.Q485 = {tag: 'V1', set: 'real', ids: null, par: 3}; を置いてから読み込む。結果は window.Q4O と tmp_capture/q485_<tag>_1218.json。
window.Q4O = {out: {}, log: [], done: 0, started: Date.now(), tag: (window.Q485 || {}).tag || 'q'};
(async () => {
  const CFG = window.Q485 || {}; const MODEL = CFG.model || 'gpt-6-luna';
  const IVL = ['相手', '最近の食事', 'いい時間だった瞬間', '気をつかうとき', '作ってみたいもの', 'よく出る話題・口ぐせ'];
  const LABEL = {milestone: '小さな節目をさりげなく祝う', busy: '相手は最近忙しく、少し疲れている', reunion: '久しぶりに二人でゆっくり会う', gratitude: '普段言えていない感謝を自然に伝えたい'};
  const post1 = async (url, body) => { const r = await fetch(url, {method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify(body)}); const tx = await r.text(); let j; try { j = JSON.parse(tx.trim().split('\n').pop()); } catch (e) { throw new Error('parse ' + tx.slice(0, 200)); } if (!r.ok || j.error) throw new Error((j.error || r.status) + ' ' + JSON.stringify(j.attempts || '').slice(0, 600)); return j; };
  const post = async (url, body) => { let last; for (let a = 0; a < (url.includes('_simuser') ? 4 : 1); a++) { try { return await post1(url, body); } catch (e) { last = e; await new Promise((r) => setTimeout(r, 4000 * (a + 1))); } } throw last; };
  const ATT = {act: 'AI の案は参考にするが、自分の考えと違えばそう書く。違和感が無ければそのまま進める。', pas: '人に合わせがちで、AI の案にはだいたい従う。読み流すことも多い。よほど困ることでなければ、そのまま進める。書くのは短め。'};
  const REAL = {P141778: ['act', 'milestone'], P149330: ['pas', 'milestone'], P145628: ['act', 'milestone'], P821846: ['pas', 'busy']};
  let people = [];
  const NEWP = [];
  if (['real', 'both'].includes(CFG.set || 'real')) {
    const P = (await (await fetch('/aitest/_dev_personasP.json')).json()).P.filter((p) => REAL[p.id]);
    people = P.map((p) => { const st = REAL[p.id][0]; return {id: p.id, sc: REAL[p.id][1], iv: p.iv, persona: {character: ATT[st], attitude: ATT[st],
      writing: '実際の参加者の書き方をまねる。長さ・口調・句読点・言い回しのくせを、次の実際の入力の例に合わせる（内容は今回の案内に合わせて新しく書く）。実際の入力の例：' + p.inp.map((x) => `「${x}」`).join(''),
      needs: '面接の答え：' + p.iv.map((a, i) => `${IVL[i]}＝${a}`).join('／') + '。前に実際に書いたこと：' + p.inp.join(' '),
      reading: st === 'act' ? 'AI の回答と右側のカードをひととおり読む。' : '読み流すことが多い。長い回答は最初と最後だけ読むこともある。'}}; });
  }
  if (['new', 'both'].includes(CFG.set || 'real')) {
    people = people.concat([
      {id: 'N1', sc: 'gratitude', persona: {character: '50代男性。口数が少なく、照れ屋。改まったことが苦手。', attitude: 'AI の案にはひとまず乗るが、自分の考えと違うと「それは違う」「いや、〜で」と短く言う。',
        writing: '一回 20〜50 字。です・ます と常体がまじる。句点を打たないこともある。例：「先輩は飲めるので酒は多めで」「いや、話は向こうに任せたい」',
        needs: '定年退職する職場の先輩（30年近く世話になった）を家に招く。手巻き寿司を二人で巻きながら、先輩の昔話を聞きたい。改まったスピーチや花束はしたくない。先輩は話好きなので、自分は聞き役でいい。酢飯と具の準備は自分が前日にやる。',
        reading: 'AI の回答は最初の数行を読む。右側のカードはときどき見る。'}},
      {id: 'N2', sc: 'milestone', persona: {character: '20代女性。感情が先に立ち、思ったことをそのまま長めに書く。祖母が大好き。', attitude: 'AI の案に「いいですね！」と乗りやすいが、祖母を思う気持ちに合わないと、理由を添えて長めに直す。',
        writing: '一回 80〜150 字。です・ます。「〜なんです」「〜したくて」をよく使う。感嘆符を一つくらい使う。',
        needs: '同居の祖母の80歳の誕生日。祖母に教わった茶碗蒸しを自分で作って出したい。祖母はつい台所に立ちたがるが、今日は座っていてほしい。食べながら祖母の若い頃の話を聞きたい。家族みんなでにぎやかにするより、二人でゆっくりがいい。',
        reading: 'AI の回答とカードを丁寧に読む。'}},
    ]);
  }
  if (Array.isArray(CFG.personas)) people = people.concat(CFG.personas);   // c31c（12/19）：調整に使っていない新しい人物を外から渡す {id, sc, persona}
  if (CFG.ids) people = people.filter((p) => CFG.ids.includes(p.id));
  // c29（12/18）：台本の入力をそのまま流す（例：教授の TEST-1218）。CFG.script = [{id, sc, iv:[6], inputs:[6]}]
  if (Array.isArray(CFG.script)) people = people.concat(CFG.script.map((x) => ({...x, scripted: true})));
  const closingOf = (txt) => { const ps = String(txt || '').split(/\n\s*\n/).map((x) => x.trim()).filter(Boolean); return [...ps].reverse().find((x) => x.startsWith('次は')) || ''; };
  async function one(P) {
    const key = P.id + '|' + window.Q4O.tag; const rec = {id: P.id, set: CFG.set || 'real', stratum: P.stratum || 'daily', cond: P.cond || 'UI_B', turns: [], meta: []}; window.Q4O.out[key] = rec;
    const sid = `SIMTEST-Q4-${P.id}-${Date.now() % 100000}`; const tsid = `TEST-Q4${window.Q4O.tag}${P.id}-${Date.now() % 100000}`;
    const anchor0 = {scenarioId: P.sc, scenarioLabel: LABEL[P.sc] || P.sc, freeText: ''};
    let iv = P.iv;
    if (!iv) { const ivr = await post('/api/aitest/_simuser', {sessionId: sid, turn: 0, kind: 'interview', persona: P.persona, pretaskAnchor: anchor0, model: MODEL}); iv = (ivr.answers || []).slice(0, 6); while (iv.length < 6) iv.push('特にない'); }
    rec.iv = iv;
    const anchor = {...anchor0, freeText: iv.map((a, i) => `${IVL[i]}：${String(a).replace(/\s+/g, ' ').slice(0, 70)}`).join('／')};
    const pretalk = '対話を始める前の画面で、次の短い面接に答えた。\n' + iv.map((a, i) => `${IVL[i]} → ${a}`).join('\n');
    const base = {protocol: 'ab-q485', condition: P.cond || 'UI_B', sessionId: tsid, pretaskAnchor: anchor, defineTalk: {where: 'interview', interview: iv}, streamEarly: false, ...(CFG.px || {})};
    let revPersona = null; let plan = null;
    try { const prep = await post('/api/aitest/turn', {...base, prepare: 'define'}); if (prep?.meta?.arc6?.revPersona) revPersona = prep.meta.arc6.revPersona; } catch (e) { rec.prepErr = String(e).slice(0, 200); }
    const history = []; let prev = [];
    for (let t = 1; t <= 6; t++) {
      const la = [...history].reverse().find((h) => h.role === 'assistant');
      const guide = la ? (closingOf(la.content) || 'ここまでの案を読んで、伝えたいことを書いてください。') : '最初に答えたことも踏まえて、この夕食で相手にどう感じてほしいか、夕食後に二人がどうなっていたらよいかを、3文くらいを目安に書いてください。';
      const user = P.scripted ? String(P.inputs[t - 1] || '') : (await post('/api/aitest/_simuser', {sessionId: sid, turn: t, persona: P.persona, pretaskAnchor: anchor, history, criteria: prev.map((c) => ({title: c.title, meaning: c.meaning})), guide, pretalk, model: MODEL})).text;
      const body = {...base, ...(revPersona ? {arc6RevPersona: revPersona} : {}), ...(plan ? {arc6Plan: plan} : {}), turn: t, userText: user, history: history.slice(),
        delegation: {}, delegationSourceCriteria: [], previousCriteria: prev.map(({id, title, meaning, priority, aiMark, stimCard}) => ({id, title, meaning, priority, ...(aiMark ? {aiMark} : {}), ...(stimCard ? {stimCard} : {})}))};
      let res = null; const t0 = Date.now();
      for (let a = 0; a < 2 && !res; a++) { try { res = await post('/api/aitest/turn', body); } catch (e) { rec.meta.push({t, err: String(e).slice(0, 800)}); } }
      if (!res) { rec.failAt = t; return; }
      if (res.meta?.arc6?.revPersona && !revPersona) revPersona = res.meta.arc6.revPersona; if (res.meta?.arc6?.plan) plan = res.meta.arc6.plan;
      const a6 = res.meta?.arc6 || {}; const crit = res.analysis?.criteria || [];
      rec.turns.push({t, guide, user, ai: res.dialogue, closing: closingOf(res.dialogue), cards: crit.map((c) => `${c.title}｜${c.meaning}`), stimCard: crit.map((c) => !!c.stimCard)});
      rec.meta.push({t, ms: Date.now() - t0, stim: a6.stimCode || null, q485: a6.q485 || null, steer: a6.inputSteer || null, vplan: a6.valuePlan || null, k3Resp: a6.k3Resp || null, k3Ack: a6.k3Ack || null, t6Plan: a6.t6Plan || null,
        apology: a6.apology || null, plan: a6.plan || null, requests: a6.requests || null, finalProse: a6.finalProse ? {used: a6.finalProse.used, route: a6.finalProse.route || null, rejectCount: a6.finalProse.rejectCount ?? null, soft: a6.finalProse.soft, mainPlan: a6.finalProse.mainPlan || null, alt: a6.finalProse.altInserted || null, rejected: a6.finalProse.rejected || null} : null, judged: (a6.plan || []).map((p) => [p.turn, p.detected, p.judgedBy, p.evidence]), build: res.meta?.protocolBuild || null});
      history.push({role: 'user', content: user}, {role: 'assistant', content: res.dialogue}); prev = crit;
    }
    rec.done = true;
  }
  const queue = people.slice(); const par = CFG.par || 3; const workers = [];
  for (let w = 0; w < par; w++) workers.push((async () => { while (queue.length) { const P = queue.shift(); try { await one(P); } catch (e) { window.Q4O.log.push(P.id + ':' + String(e).slice(0, 300)); } window.Q4O.done++; } })());
  await Promise.all(workers);
  try { await post('/api/aitest/_capture', {name: 'q485_' + window.Q4O.tag + '_1218', sessionId: 'SIMTEST-Q4', data: window.Q4O.out}); window.Q4O.saved = true; } catch (e) { window.Q4O.saveErr = String(e); }
  window.Q4O.finished = Date.now();
})();
