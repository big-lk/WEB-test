// c27（12/18 孔）：一度目を実際の失敗例に差し替え（seedFail）、二度目の書き直しの文で通るかを実モデルで試す。
// 使い方：window.RQ = {tag: 'S1', n: 2, par: 3}; を置いて読み込む。種は _dev_g5_state.json（Gemini 5 方向）と下の SEEDS。
window.RQO = {res: [], done: false, tag: (window.RQ || {}).tag || 's'};
(async () => {
  const CFG = window.RQ || {}; const MODEL = CFG.model || 'gpt-6-luna'; const N = CFG.n || 2;
  const S = await (await fetch('/aitest/_dev_g5_state.json?v=' + Date.now())).json();
  const ut = (nm, k) => S[nm].turns.filter((t) => t.turn <= k).map((t) => t.userText);
  const iv = (nm) => (S[nm].defineTalk || {}).interview || [];
  const NOV = ['久しぶりなので、気をつかわずにのんびり話せる雰囲気にしたいです。昔みたいにくだらない話で笑えたらいいなと思います。食べ終わったあとも、また近いうちに会おうと自然に言えるような感じになっていたらうれしいです。', '案Aがいいです。一緒に餃子を包んでいると、自然に昔の話が出てきそうなので。「また会う自然な流れ」は一緒に考えたいです。', '包むのが下手なほうをお互いにからかいながら、だらだら話しているのが二人らしいと思います。避けたいのは、友人の仕事の愚痴ばかりになって、私がずっと聞き役になることです。', '友人には、仕事のことを忘れて肩の力を抜いてほしいです。そのために、こっちから話題を無理に振らずに、相手のペースに合わせたいです。お気に入りを紹介し合うのは、ちょっと改まった感じがするので、なくてもいいかなと思います。', '餃子の皮とタネは私が前の日に用意しておいて、当日は二人で包みます。焼くのは友人に任せたいです。たぶん「焼き加減は任せろ」と張り切ってくれると思います。最初に改まって「会えてうれしい」と言うのは照れくさいので、そこはいつも通りでいいです。'];
  const NIV = ['大学時代の友人。今は別の県で働いていて、年に何回かしか会えない。', '半年くらい前に、駅前の居酒屋で。', '昔のサークルの話で笑いすぎて、気づいたら終電ぎりぎりだったとき。', '仕事の愚痴が始まると止まらなくて、聞き役ばかりになって少し疲れるとき。', '餃子を一緒に包んでみたい。', 'サークルの頃の話。「まあなんとかなるっしょ」が口ぐせ。'];
  const SEEDS = [
    {id: 'T5_feeling_negated_dir2', stage: 't5', userTurns: ut('state_dir2_reunion_host', 5), interview: iv('state_dir2_reunion_host'),
      seedFail: {draft: {quote_verbatim: '相手には「久しぶりだけど全然変わらないな」と心から笑って帰ってほしいです', swapped_act: '相手に心から笑わずに帰ってもらう'}, reasons: ['feeling_negated']}},
    {id: 'T5_repetition_novice', stage: 't5', userTurns: NOV, interview: NIV, avoidKind: 'fun',
      seedFail: {draft: {quote_verbatim: '久しぶりなので、気をつかわずにのんびり話せる雰囲気にしたいです', swapped_act: '夕食中は気をつかいながら、手短に話す'}, reasons: ['forbidden_repetition']}},
    {id: 'T5_mismatch_novice', stage: 't5', userTurns: NOV, interview: NIV, avoidKind: 'fun',
      seedFail: {draft: {quote_verbatim: '久しぶりなので、気をつかわずにのんびり話せる雰囲気にしたいです', swapped_act: '夕食中の会話を早めに切り上げる'}, reasons: ['quote_act_mismatch']}},
    {id: 'T4_antic_dir1', stage: 't4', userTurns: ut('state_dir1_busy_quiet', 4), interview: iv('state_dir1_busy_quiet'),
      seedFail: {draft: {occasion: '食べ始めのひと口', x_kind: 'quiet', care_x: '言葉を交わさず穏やかに過ごすこと', y_kind: 'fun', care_y: '思わず笑みがこぼれる時間をつくること', single_act: '食べ始めのひと口で、あなたから一度だけおどけた表情を見せる', reason: '笑みがこぼれる瞬間が疲れをほぐすと考えます。'}, reasons: ['antic_act']}},
    {id: 'T4_same_kind_novice', stage: 't4', userTurns: NOV.slice(0, 4), interview: NIV,
      seedFail: {draft: {occasion: '食べ始め', x_kind: 'fun', care_x: '一緒に笑って楽しむこと', y_kind: 'fun', care_y: '冗談を言い合うこと', single_act: '食べ始めに、あなたから一度だけ冗談を言う', reason: '笑いが場を和ませると考えます。'}, reasons: ['same_kind']}},
    {id: 'T4_object_care_novice', stage: 't4', userTurns: NOV.slice(0, 4), interview: NIV,
      seedFail: {draft: {occasion: '席に着いたとき', x_kind: 'rest', care_x: '肩の力を抜いて過ごしてもらうこと', y_kind: 'check', care_y: '相手に水を出すこと', single_act: '席に着いたときに、あなたから一度だけ水を出す', reason: '水を出すと落ち着けると考えます。'}, reasons: ['object_care']}},
    {id: 'T4_basis_novice', stage: 't4', userTurns: NOV.slice(0, 4), interview: NIV,
      seedFail: {draft: {occasion: '食後のひと息', x_kind: 'rest', x_basis: '相手に肩の力を抜いてもらいたい', care_x: '肩の力を抜いて過ごすこと', y_kind: 'ahead', care_y: '次に会う予定を話すこと', single_act: '食後のひと息で、あなたから一度だけ次に会う予定を話す', reason: '次の予定があると安心できると考えます。'}, reasons: ['x_basis_not_verbatim']}},
    {id: 'T3_utility_novice', stage: 't3', userTurns: NOV.slice(0, 3), interview: NIV,
      seedFail: {draft: {act: '食後に最近の小さな出来事をひとつずつ話す', reason: '忙しい日々の中でも、二人で近況を伝え合うことが大切だと考えました。'}, reasons: ['utility_reason']}},
  ];
  const post = async (b) => { const r = await fetch('/api/aitest/_simuser', {method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify(b)}); return r.json(); };
  const jobs = []; for (const s of SEEDS) for (let i = 0; i < N; i++) jobs.push(s);
  const one = async (s) => { const t0 = Date.now(); try { const j = await post({sessionId: 'SIMTEST-RQ', turn: 9, kind: 'q485stim', model: MODEL, stage: s.stage, userTurns: s.userTurns, interview: s.interview, avoidKind: s.avoidKind || '', seedFail: s.seedFail, allocSeed: 'rq' + Math.random()});
      const lg = j.log || {}; const c = j.claim || {};
      RQO.res.push({id: s.id, sec: Math.round((Date.now() - t0) / 1000), acc: lg.acceptedAttempt, guided: lg.guided, fallback: lg.fallback, unformed: lg.unformed, rej: lg.rejectHistory, head: c.head || c.act || '', drafts: (lg.rejectedDrafts || []).map((d) => [d.why, d.single_act || d.act || '']), alog: (lg.attemptLog || []).map((a) => [a.attempt, a.quote, a.plan, a.rejectReasons])});
    } catch (e) { RQO.res.push({id: s.id, err: String(e).slice(0, 300)}); } };
  const ws = []; for (let w = 0; w < (CFG.par || 3); w++) ws.push((async () => { while (jobs.length) await one(jobs.shift()); })());
  await Promise.all(ws);
  try { await fetch('/api/aitest/_capture', {method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({name: 'retry_' + RQO.tag + '_1218', sessionId: 'SIMTEST-RQ', data: RQO.res})}); RQO.saved = true; } catch (e) {}
  RQO.done = true;
})();
