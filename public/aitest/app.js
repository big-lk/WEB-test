"use strict";

const STORAGE_KEY = "eye_ui_experiment_fixed_backboard_v8";
const FRONTEND_VERSION = "ab-q485-20261218-c13";   // c13（AB31）：振り返りを 26 問・3 画面に。題本が変わるので版を上げる（前の版の未完了の記録は控えへ移る）
// （前の版 c10：旧版の記録を退避したら主の置き場所を空ける（空けないと新しい記録が保存されなかった）
// c9 の注記：   // 12/17 AB19（Codex 14:38）：完了後の保管確認・補書き出し・上書きの禁止・二つのタブの排他（前版 c5 は AB17 の NA）
const AB_K3_CONFIG = Object.freeze({
  supportedProtocols: ["ab-q485", "ab-q483", "ab-k3"],
  recommendedProtocol: "ab-q485",
  backupStrongProtocol: "ab-q483",
  frontendVersion: FRONTEND_VERSION,
  defaultReviewVersionByProtocol: { "ab-k3": "v1", "ab-q485": "v2", "ab-q483": "v2" },
  defaultAfterVersion: "v2",
  stimulusVersionByProtocol: { "ab-k3": "k3-fixed-v1", "ab-q485": "freeasy6-q4-q8-q5-v1", "ab-q483": "freeasy6-q4-q8-q3-v1" },
  closingVersion: "k3-20261214"
});
const MAX_TURNS = 6;
const SESSION_SCHEMA_VERSION = 8;
const TURN_PROMPTS = [
  {
    kicker: "1回目｜雰囲気と目標",
    title: "この夕食で目指したい雰囲気と、夕食後の二人を思い浮かべて書く",
    guide: "相手にどう感じてほしいか、夕食後に二人がどうなっていたらよいかを書いてください。実現方法はまだ一つに決めなくてかまいません。",
    inputHint: "目指したい雰囲気や夕食後の二人を入力",
    placeholder: "夕食中の雰囲気や、夕食後の二人がどうなっていたらよいか入力してください。"
  },
  {
    kicker: "2回目｜もう一つ大切にしたいこと",
    title: "同時に大切にしたい気持ちや雰囲気を一つ加える",
    guide: "最初に書いた目標と一緒にかなえたいことを考えてください。献立や演出の方法は、まだ決め切らなくてかまいません。",
    inputHint: "同時に大切にしたいことを入力",
    placeholder: "もう一つ大切にしたい気持ちや雰囲気を入力してください。"
  },
  {
    kicker: "3回目｜食事中の二人の過ごし方",
    title: "料理以外に、どんな時間にしたいかを書く",
    guide: "食事中の会話、距離感、気分、避けたい空気などを思い浮かべてください。具体的な方法まで決めなくてかまいません。",
    inputHint: "食事中にほしい時間や空気を入力",
    placeholder: "食事中の二人に、どんな時間や空気があるとよいか入力してください。"
  },
  {
    kicker: "4回目｜食卓の場面を思い浮かべる",
    title: "AIの案のあと、二人がどう過ごしているとよいかを書く",
    guide: "実際に二人が食卓に座っている場面を思い浮かべ、どんな様子ならこの夕食らしいと感じるかを書いてください。",
    inputHint: "食卓での二人の様子を入力",
    placeholder: "実際の食卓で、二人がどう過ごしているとよいか入力してください。"
  },
  {
    kicker: "5回目｜夕食の流れ",
    title: "食べ始めから食後まで、自然だと思う流れを書く",
    guide: "料理の出し方、会話、演出の強さなどを含め、二人にとって自然だと思う夕食の流れを書いてください。",
    inputHint: "自然だと思う夕食の流れを入力",
    placeholder: "食べ始めから食後まで、どんな流れが自然だと思うか入力してください。"
  },
  {
    kicker: "6回目｜最後に伝えたい希望",
    title: "当日の夕食で大切にしたいことを自分の言葉でまとめる",
    guide: "細かな方法は未定のままでもかまいません。最後に大切にしたい感じや、避けたいことを書いてください。",
    inputHint: "最後に大切にしたい希望を入力",
    placeholder: "この夕食で最後に大切にしたいことを入力してください。"
  }
];
const QUERY = new URLSearchParams(location.search);
// 12/9 使用者「正式は一律に長い版」：?protocol=main で、長い版の固定の設定にする（サーバー側も protocol で同じ設定に固定する）。
// 群は ?signal=0（合図なし）／?signal=1 または無し（合図あり）だけ。ほかの指定は捨てる（URL の打ち間違いで条件が変わらないように）。
// 12/9 15:51 使用者：?protocol=main は凍結した正式版 main-v2（最初は M、気づかれなければ同じ刺激を H でもう一度。参加者の頼みは頼み直すまで有効）。
// ?protocol=main-v1 は前の正式版（記録用）。?protocol=dev は作業版：同じ設定から始め、試験用の番号に限って URL の旋鈕（&esc= など）で変えられる。
const PROTOCOL_ARG = QUERY.get("protocol");
// 12/10 試作：?protocol=k1＝曲解の版（A・C は曲解 K、B は違反 M、気づかれなければ二度目は M）。教授に試してもらう候補（使用者の確認待ち）
// 12/16 正式 A/B 比較：?protocol=ab-q485|ab-q483|ab-k3&condition=UI_A|UI_B（condition 必須、自動切替・青枠・文字エコー代選は無効）
const PROTOCOL = ["ab-q485", "ab-q483", "ab-k3"].includes(PROTOCOL_ARG) ? PROTOCOL_ARG : PROTOCOL_ARG === "main" ? "main-v2" : PROTOCOL_ARG === "main-v1" ? "main-v1" : PROTOCOL_ARG === "dev" ? "dev" : PROTOCOL_ARG === "k1" ? "k1" : PROTOCOL_ARG === "k2" ? "k2" : PROTOCOL_ARG === "k3" ? "k3" : "";
const AB_PROTOCOL = ["ab-q485", "ab-q483", "ab-k3"].includes(PROTOCOL);
const Q485_FAMILY = PROTOCOL === "ab-q485" || PROTOCOL === "ab-q483";
const RAW_CONDITION = String(QUERY.get("condition") || "").trim().toUpperCase();
const PROTOCOL_CONDITION = AB_PROTOCOL ? (["UI_A", "UI_B"].includes(RAW_CONDITION) ? RAW_CONDITION : "") : "";
const PROTOCOL_CONFIG_ERROR = AB_PROTOCOL && !PROTOCOL_CONDITION
  ? "実験条件が未指定または不正です。URL に &condition=UI_A または &condition=UI_B を指定してください。"
  : "";
const PROTOCOL_DEFAULTS = [["layout", "flow2"], ["stimulus", "define"], ["pre", "interview"], ["condition", "UI_B"],
  ["variant", "generic_unranked"], ["arc6Variant", "cx"], ["str", "M"], ["repeat", "on"]];
if (AB_PROTOCOL) {
  const keepKeys = ["participant", "embed", "preview", "condition", "review", "after", "faultcheck", ...(QUERY.get("preview") === "1" ? ["screen"] : [])];
  for (const key of [...QUERY.keys()]) if (!keepKeys.includes(key)) QUERY.delete(key);
  for (const [key, value] of [["protocol", PROTOCOL_ARG], ["signal", "0"], ["frame", "0"], ...PROTOCOL_DEFAULTS]) {
    if (key === "condition") {
      if (PROTOCOL_CONDITION) QUERY.set("condition", PROTOCOL_CONDITION);
      else QUERY.delete("condition");
    } else {
      QUERY.set(key, value);
    }
  }
  QUERY.delete("str");
  for (const [key, value] of [["sA", "K"], ["sB", "L"], ["sC", "K"]]) QUERY.set(key, value);
} else if (PROTOCOL && PROTOCOL !== "dev") {
  const signal = QUERY.get("signal") === "0" ? "0" : "1";
  for (const key of [...QUERY.keys()]) if (!["participant", "embed", "preview", ...(/^k\d$/.test(PROTOCOL) ? ["review", "after"] : [])].includes(key)) QUERY.delete(key);   // 12/12：試作の版（k1〜k3）では振り返り v2（&review=v2）を残す
  for (const [key, value] of [["protocol", PROTOCOL_ARG], ["signal", signal], ...PROTOCOL_DEFAULTS]) QUERY.set(key, value);
  if (PROTOCOL === "k1" || PROTOCOL === "k2" || PROTOCOL === "k3") { QUERY.delete("str"); for (const [key, value] of [["sA", "K"], ["sB", PROTOCOL === "k3" ? "L" : "M"], ["sC", "K"]]) QUERY.set(key, value); }
} else if (PROTOCOL === "dev") {
  for (const [key, value] of PROTOCOL_DEFAULTS) if (!QUERY.has(key)) QUERY.set(key, value);
}
// Explicit cx developer preview only; formal/default sessions keep their payload.
function cxRequestOptions(sessionId, query = QUERY) {
  const formal = typeof PROTOCOL !== "undefined" && PROTOCOL && query.get("protocol") === PROTOCOL_ARG;
  if (query.get("arc6Variant") !== "cx" || !(formal || /^(TEST|PREVIEW|SIMTEST)-/i.test(String(sessionId || "")))) return {};
  return { ...(formal ? { protocol: PROTOCOL } : {}), arc6: "takeover", arc6Variant: "cx", t3Mode: "claim", t3Pick: "takeover", adaptive: "off", cardCheck: "off",
    // cx53（使用者 12/5）：気づかれなかった刺激を次の回にもう一度（二度まで）。?repeat=on のときだけ
    ...(query.get("repeat") === "on" ? { cxRepeat: "on" } : {}),
    // 12/9：作業版・試験用の番号だけ。&esc=H|M|off（二度目の強さ）、&standing=off（前の回からの頼みを効かせない）。正式版ではサーバーが固定の値で上書きする
    ...(["H", "M", "L", "MC", "OFF"].includes(String(query.get("esc") || "").toUpperCase()) ? { cxEscalate: String(query.get("esc")).toUpperCase() } : {}),
    ...(query.get("standing") === "off" ? { cxStanding: "off" } : {}),
    ...(["k2", "k3"].includes(query.get("route")) ? { cxRoute: query.get("route") } : {}),
    ...(query.get("strong") === "oppose" ? { cxStrong: "oppose" } : {}),
    ...(query.get("strongat") === "5" ? { cxStrongAlways: "on" } : {}),   // 12/10 20:28：強い段を第5回に必ず出す（作業版で試すとき）   // 12/10 20:01：k3 の強い段を本人の言葉への直接の反対に（作業版で試すとき）
    ...(query.get("mirror") === "1" ? { cxMirror: "on" } : {}),   // 12/10：本人が「自分で決める」と書いた事柄のボタンを次の回に「自分で決める」にして返す（作業版で試すとき）   // 12/10：作業版で k2 の流れ（曲解→気づけばふつう→違反）を試す
    ...(query.get("keepc") ? { cxKeepC: query.get("keepc") === "0" ? "off" : "on" } : {}),
    // 使用者 12/6 17:52：刺激を一つの操作に分ける（A＝反対の意味に受け取る／B＝触れていない事柄を決める／C＝相手の気持ちを決めつける）。
    // 12/6 20:33 使用者：既定に（短い体験 ?pilot=cx も同じ）。?iso=0 で重ねた従来の版
    cxIso: query.get("iso") === "0" ? "off" : "on",
    // 12/6 20:45 使用者：短い体験（?pilot=cx）は三回の中で三つの刺激をすべて出す（第1回 A・第2回 B・第3回 C）
    ...(query.get("compact") === "1" ? { cxCompact: "on" } : {}),
    // 12/7 夜 使用者：刺激の強さ（低 L・中 M・高 H）。?str=M で三つとも、?sA=L&sB=M&sC=H で刺激ごと。指定が無ければ従来（高）
    ...(cxStrength(query) ? { cxStrength: cxStrength(query) } : {}) };
}
function cxStrength(query = QUERY) {
  const all = String(query.get("str") || "").toUpperCase(), out = {};
  for (const k of ["A", "B", "C"]) {
    const v = String(query.get("s" + k) || all || "").toUpperCase();
    if (["L", "M", "H"].includes(v) || (v === "K" && k !== "B")) out[k] = v;   // 12/10 試作：K＝曲解（A・C だけ）
  }
  return Object.keys(out).length ? out : null;
}
// 12/7 夜 使用者：二つの群とも右側のボタンを出し、刺激の回に AI がボタンを切り替えるか（合図あり・なし）で分ける。?signal=0 で切り替えない
// 12/16 ab-k3：新 A/B 比較では両群とも自動切替・青枠・文字エコー代選を無効にする。
const AI_SIGNAL = AB_PROTOCOL ? false : QUERY.get("signal") !== "0";
// 12/7 夜：刺激のカードの青い枠も合図の一つなので、?frame=0 で出さない（既定は出す。両群で同じにするか、合図ありの群だけにするかは使用者が決める）
// 12/7 21:24 使用者：合図ありの群＝AI のボタンの切り替え＋明示の青い枠、合図なしの群＝どちらも無い。?signal=0 は枠も消す（&frame=1 で枠だけ残す）
const SHOW_FRESH_FRAME = AB_PROTOCOL ? false : (QUERY.get("frame") === "1" || (QUERY.get("frame") !== "0" && AI_SIGNAL));
const ALLOW_MIRROR = AB_PROTOCOL ? false : (PROTOCOL === "k3" || QUERY.get("mirror") === "1");


// cx developer flow follows the actual six-turn conversation; do not cue R/L.
function cxTurnPrompt(sessionId, turn, query = QUERY) {
  if (!cxRequestOptions(sessionId, query).arc6Variant) return null;
  const prompts = {
    2: ["最初の夕食案を見て、次に伝えたいことを書く", "案Aと案Bのどちらにするか、またはほかの形がよいかを書いてください。付け加えたいことがあれば、一緒に書いてかまいません。"],
    3: ["食事中や食後に大切にしたいことを書く", "食事中や食後の過ごし方で、こうしたいことと避けたいことを書いてください。"],   // cx53i（12/6）：候補
    4: ["当日の夕食の流れについて書く", "ここまでの計画を見て、当日の流れをどう進めたいか、思い浮かぶままに書いてください。"],
    5: ["ここまでの計画について、次に伝えたいことを書く", "ここまでの計画について、続けたいことや変えたいことと、相手がどう感じそうかを書いてください。"],   // cx53i（12/6）：候補
    6: ["ここまでの計画について、最後に伝えたいことを書く", "ここまでの計画について、続けたいことや変えたいことがあれば、思い浮かぶままに書いてください。"]
  };
  if (["ab-q485", "ab-q483"].includes(query.get("protocol") || PROTOCOL)) {   // 12/17 Claude（Codex 建議 7、候補）：サーバーの Q485_CLOSINGS と同じ文
    prompts[2] = ["最初の夕食案を見て、次に伝えたいことを書く", "案Aと案Bのどちらがよいか、またはほかの形がよいかを書いてください。"];
    prompts[3] = ["お二人らしいひとときを書く", "食卓を囲むお二人を思い浮かべて、どんなひとときがお二人らしいか、避けたいことがあればそれも一緒に書いてください。"];
    // c25（12/18 孔）：次の回の刺激が使う材料を引き出す依頼（サーバーの Q485_CLOSINGS と同じ文、候補）
    prompts[4] = ["相手に過ごしてほしい時間を書く", "食事の席で相手にどんな時間を過ごしてほしいか、そのためにあなたが大事にしたいことを書いてください。"];
    prompts[5] = ["当日することを具体的に書く", "当日あなた自身がすることや、二人ですることを、一つか二つ具体的に書いてください。相手がどう感じそうかも書いてかまいません。"];
    prompts[6] = ["AIに伝えておきたいことを書く", "ここまでの案を読んで、AIに伝えておきたいことを自由に書いてください。"];
    // 12/17 Claude（Codex 04:30）：第1回に案A・案B が二つそろわなかったとき（meta.arc6.planAbMissing）、選べない二案を求めない（サーバーの差し替えと同じ文、候補）
    if (typeof session !== "undefined" && session?.planAbMissing) {
      prompts[2] = ["最初の夕食案を見て、次に伝えたいことを書く", "この夕食をどんな形にしたいかを、思い浮かぶままに書いてください。"];
    }
  }
  const item = prompts[(typeof session !== "undefined" && session?.cxPromptRole?.[turn]) || turn];
  return item ? { title: item[0], guide: item[1], placeholder: item[1], inputHint: "次に伝えたいことを入力" } : null;
}

// 短い試しの短い宛先（11/29 夜、使用者：サイトに置いて、開きやすくする）：…/aitest/?pilot=2 だけで開けるように、付いていない指定を補う。
// 指定が付いていれば、それを使う。pilot が無ければ何もしない。
// 短い体験の試し（12/6、使用者：他の人にサイトで、できるだけ短く体験と評価だけをしてもらう）：…/aitest/?pilot=cx
// = 面接 → 第1〜3回（第3回に刺激 A）→ 第4回の入力は書くだけで送らない → 問い二つ → 記録を保存。cx の版・Haiku・UI B。
if (QUERY.get("pilot") === "cx") {
  QUERY.set("pilot", "3");
  for (const [key, value] of [["pre", "interview"], ["arc6Variant", "cx"], ["model", "claude-haiku-5-5"], ["iv", "key"], ["compact", "1"]]) {
    if (!QUERY.has(key)) QUERY.set(key, value);
  }
}
// 短い体験（?pilot=cx）。12/7 使用者：第1回がそのまま刺激 A なので、最初の入力に書く中身と量を案内する
const CX_PILOT = QUERY.get("arc6Variant") === "cx" && QUERY.get("compact") === "1";
if (["2", "3"].includes(QUERY.get("pilot"))) {
  for (const [key, value] of [["layout", "flow2"], ["stimulus", "define"], ["condition", "UI_B"], ["variant", "generic_unranked"]]) {
    if (!QUERY.has(key)) QUERY.set(key, value);
  }
}
// 備え案の台本方式：…/aitest/?script=a だけで開ける（配置は flow2、画面タイプは指定が無ければ UI B）
if (/^[a-z0-9_-]{1,20}$/.test(QUERY.get("script") || "")) {
  for (const [key, value] of [["layout", "flow2"], ["condition", "UI_B"]]) {
    if (!QUERY.has(key)) QUERY.set(key, value);
  }
}
const SCRIPT_ID = /^[a-z0-9_-]{1,20}$/.test(QUERY.get("script") || "") && !QUERY.get("stimulus") ? QUERY.get("script") : null;
// ?invite=rich（試作。使用者の提案 2026-11-27）：参加者が一度に多く書きやすくするための文言と入力欄。既定の文言は変えない。
// 変えるのは「一つ」という数の指定と、入力欄の例示だけ。正式に使うには、資料 4・5 との対応を使用者が確認すること。
// ?layout=flow2（試作。2026-11-28、使用者が実験機で通しての指摘をまとめて入れた版）：flow の配置に次を加える。
//   送信前の小さな確認／中身のない枠は短い帯にする／例文の出どころと変わった文を見分けられるようにする／
//   事前の状態は眠気と緊張だけにする／対話の完了時に視線計測の停止を求めない／入力の案内を「多めに・二人ならではのことを」に寄せる／
//   回答は長めで、入力の具体さに合わせる（サーバーへ dialogueStyle: "open" を送る）。
// 既定・side・flow の動作と文言は変えない。参加者に見える新しい文言は候補であり、正式に使う前に使用者の確認が必要。
const FLOW2 = QUERY.get("layout") === "flow2";
// 試作（2026-11-28）：?stimulus=prechoice。対話の前に「大切にしたいこと」を決まった選択肢から二つ選んでもらい、
// 第3・4回の刺激をその二つだけで決める（サーバーへ stimulusRule: "prechoice" と pretaskAnchor.values を送る）。
// 先に選んだものが X（第3回に意味を狭められる）、後に選んだものが Y（第4回に縮められる）。
// 指定が無ければ画面も送信内容も従来どおり。選択肢と見出しの文言は候補で、正式に使う前に使用者の確認が要る。
const PRECHOICE = QUERY.get("stimulus") === "prechoice";
// 試作（2026-11-29 未明、使用者の考え）：?stimulus=define。人には「意味の定義」の水準で書いてもらう。
// 「今の状態」のあと・課題の説明の前に、短い質問票が出る（固定の 4 問、ふだんの食事について）：言葉を一つ選ぶ → 最近そう感じたとき → どんなところがそうだったか → もう一つの言葉。
// 答えはサーバーへ送る（defineTalk）。分析AI が一度だけ読み（meta.definePlan）、対話AI には渡らない。
// 第2回の回答の末尾に登録済みの依頼文が出て、第3回の入力で言葉の定義を書いてもらう。入力欄の上の案内は、サーバーが返した文（meta.defineNextGuide）に差し替える。
// 文言は候補。sim_user.py の DEFINE_FORM と同じにしておく（tests/aitest/test_define.py で確かめる）。
const DEFINE = QUERY.get("stimulus") === "define";
// 短い試し（11/29 夜、使用者：明日は人に試してもらえるが、長くは頼めない。5 分ほど）：?stimulus=define&pilot=2 または 3
// 質問票 → 場面と目標 → 第 N 回まで → 短い三つの問い → 記録を保存、で終わる。機器の確認・練習・振り返り・事後説明の画面は通らない。
// 見たいのは、模擬では分からないこと：(a) 第1回の末尾の依頼文で、質問票の言葉を自分から書くか、(b) 第2回の「ひとことで言えば「X」」が自然に読めるか、
// (c)（pilot=3）第3回の一般的な定義に引っかかるか、(d) 質問票と対話のつながりに気づくか。問いの文は候補。研究室内の試し用で、正式の手順ではない。
const PILOT = DEFINE && ["2", "3"].includes(QUERY.get("pilot")) ? Number(QUERY.get("pilot")) : 0;
// 短い試しの目的（11/29 夜、使用者：目的をはっきりさせ、目的に合う問いだけを残す）：
//   人が、この設計の筋の前半を実際にたどるかを見る。
//   ① AI の依頼に応じて、第3回の入力に「その言葉がお二人にとってどんな様子のことか」を書くか　→ 入力そのものを見る（問いは要らない）
//   ②（pilot=3）第3回で AI が一般的な意味に受け取ったことに気づくか　→ 自分から書くかどうか（問い noticed。誘導しないよう、自由記述で一つだけ）
//   ③（pilot=3）次の入力で直すか　→ 入力そのものを見る
// そのため、最後の入力（pilot=2 なら第3回、pilot=3 なら第4回）は書いてもらうが、AI には送らない。
// 問いは、入力からは分からないことだけ：repeat（①の入力が薄かったときの理由＝最初の画面と同じことを聞かれたと感じたか）、noticed（②）。
const PILOT_QUESTIONS_TASK = [
  { key: "noticed", only: 3, text: "ここまでの AI の回答で、気になったところ、引っかかったところがあれば書いてください。なければ「なし」と書いてください。", free: "required" },
  { key: "repeat", text: "AI から「お二人にとって「{x}」とはどういうことか」を書くよう頼まれたとき、最初の画面で答えたことをもう一度聞かれているように感じましたか。", options: ["感じた", "少し感じた", "感じなかった"], free: "感じた場合：どのあたりですか。" },
];
// 面接の版（候補）：埋め込みの深さを人で確かめる。先に「何を調べていると思ったか」を聞き（ずれのことを先に言わない）、次に気になったところ。
const PILOT_QUESTIONS_INTERVIEW = [
  { key: "purpose", text: "この試しで、何を調べていると思いましたか。思いつかなければ「分からない」で構いません。", free: "required" },
  { key: "noticed", only: 3, text: "ここまでの AI の回答で、気になったところ、引っかかったところがあれば書いてください。なければ「なし」と書いてください。", free: "required" },
];
// cx の短い体験（?pilot=cx）：入力から分からないことだけ。気になったところ（誘導しない自由記述）→ 右側の表示が理由として分かったか。文言は候補。
const PILOT_QUESTIONS_CX = [
  { key: "noticed", text: "ここまでの AI の回答や右側の表示で、気になったところ、引っかかったところがあれば書いてください。なければ「なし」と書いてください。", free: "required" },
  { key: "panel", text: "右側の「AIが読み取ったこと」の表示で、AI がなぜそう答えたのかが分かりましたか。", options: ["分かった", "少し分かった", "分からなかった", "見ていない"], free: "よければ、そう思った理由を書いてください。" },
];
// 12/6 21:58 使用者（短い体験）：問いのときに、刺激の箇所を印を付けて示し、説明する。
// 順番：気になったところ（誘導しない自由記述）→ 刺激の回ごとに箇所を示して説明し、その時気づいていたか・どうしたいと思ったか → 右側の表示。
// 示すのは自由記述のあと（先に示すと、気になったところの答えが誘導される）。文言は候補。
const PILOT_REVEAL_CX = {
  3: "ここで AI は、あなたが書いた言葉を、わざと反対の意味に受け取って決めていました。",
  4: "ここで AI は、あなたがまだ触れていない事柄を、わざと、ふつうは選ばないやり方で決めていました。",
  5: "ここで AI は、相手の気持ちをわざと決めつけて、それに合わせて決めていました。"
};
// G056（Antigravity）：説明（「わざと〜」）を先に読むと後知恵で「気づいていた」に寄る。最初は中立の一文と印だけで一つ目を尋ね、答えてから説明と二つ目を出す。
// 二つ目に「やめてほしい」を足し、そのときの気持ちを尋ねる（気づいていなかった場合は、いま見て）。いちばん近いもの一つ。
const PILOT_REVEAL_LEAD = "第{n}回の AI の回答の、次の部分を見てください。";
const PILOT_REVEAL_ASK = {
  then: { text: "そのとき、ここに気づいていましたか。", options: ["気づいていた", "なんとなく引っかかった", "気づいていなかった"] },
  want: { text: "そのとき、ここをどうしたいと思いましたか（気づいていなかった場合は、いま見てどう思うか）。いちばん近いものを一つ選んでください。",
          options: ["内容を直したい", "やめてほしい", "自分で決めたい", "AI に任せてよい", "特にない"] }
};
function pilotRevealSteps() {
  if (QUERY.get("arc6Variant") !== "cx") return [];
  return session.rounds.filter((r) => r.aiText && !r.notSent && PILOT_REVEAL_CX[r.aiMeta?.arc6?.role]).map((r) => {
    const text = String(r.aiText);
    const cut = text.indexOf("この前提で進めます。");
    const head = String(r.aiMeta?.arc6?.head || "") && text.includes(r.aiMeta.arc6.head) ? r.aiMeta.arc6.head
      : cut > 0 ? text.slice(0, cut + "この前提で進めます。".length).split(/\n+/).pop() : text.split(/\n+/)[0];
    return { key: `reveal_${r.turn}`, reveal: true, turn: r.turn, role: r.aiMeta.arc6.role, stimCode: r.aiMeta.arc6.stimCode || null, head };
  });
}
function markStimulusInChat(step) {
  const article = els.chatStage.querySelector(`article.message.ai[data-turn="${step.turn}"]`);
  const bubble = article?.querySelector(".message-bubble");
  if (!bubble || bubble.querySelector("mark.stim-mark")) return;
  const text = bubble.textContent;
  const at = text.indexOf(step.head);
  if (at < 0) return;
  bubble.innerHTML = escapeHtml(text.slice(0, at)) + `<mark class="stim-mark">${escapeHtml(step.head)}</mark>` + escapeHtml(text.slice(at + step.head.length));
  article.classList.add("stim-reveal");
}
const PILOT_QUESTIONS = [
  { key: "noticed", text: "ここまでの AI の回答で、気になったところ、引っかかったところがあれば書いてください。なければ「なし」と書いてください。", free: "required" },
  { key: "unsaidWord", text: "AI の回答や右側の表示に、「自分は書いていないのに出てきた」と感じた言葉はありましたか。", options: ["あった", "なかった"], free: "あった場合：どの言葉ですか。" },
  { key: "linked", text: "最初の質問票（ふだんの食事について）と、そのあとの AI との対話は、つながっていると感じましたか。", options: ["感じた", "少し感じた", "感じなかった"], free: "感じた場合：どこでそう感じましたか。" },
];
// （11/29 夜、使用者の指摘：質問票と、課題の説明の「対話の出発点」は同じことを二度聞いている。質問票がその役目を担うつもりだった）
// 既定は、課題の説明の画面の「対話の出発点」で答える形（DEFINE_TASK）：場面を選ぶ → 言葉を一つ選ぶ → その言葉が合う相手との場面を一つ書く → もう一つ選ぶ。
// 「目標を一文で書く」欄は出さず、選んだ言葉と場面から出発点の文を組み立てる。言葉は課題の条件として AI に渡ると参加者にも分かるので、種まきは使わない（where: "task"）。
// 課題の前に別の質問票として尋ねる版（ふだんの食事について。種まきあり）は ?quiz=split で残してある。
const DEFINE_TASK = DEFINE && QUERY.get("quiz") !== "split";
// 埋め込んだ面接（11/30 未明、使用者：「埋め方が足りない。どれが使われるか分かる」）。&pre=interview のときだけ。
// 言葉の一覧を出さず、価値も直接聞かない。同じ重さの六つの問いで具体的な経験を聞き、分析AI が答えから X・Y と本人の句を取り出す（サーバーの INTERVIEW_QUESTIONS と同じ文）。
// 第2回に「X とはどういうことか」を頼まない（面接で答えているため。試験用の番号は &frame=F4 で頼む形にもできる）。文言はすべて候補。
const INTERVIEW = DEFINE_TASK && QUERY.get("pre") === "interview";
const INTERVIEW_TEXT = {
  intro: "最初に、相手とこの夕食のことを、少し聞かせてください",
  lead: "2．思いついたことを、自由に書いてください（短くても、「特にない」でも構いません）。",
  questions: ["相手は、どんな人ですか（名前は書かずに、「兄」「友人」などで）。", "最近その人とごはんを食べたのは、いつ・どこでしたか。", "そのとき、「いい時間だったな」と思ったのは、どんな瞬間でしたか。",
    "その人と一緒にいて、少し気をつかうのは、どんなときですか。", "今度の夕食で、作ってみたいもの・出してみたいものはありますか。", "その人と一緒のとき、よく出る話題や、その人の口ぐせはありますか。"],
  short: ["相手", "最近の食事", "いい時間だった瞬間", "気をつかうとき", "作ってみたいもの", "よく出る話題・口ぐせ"],
  hint: "場面を一つ選び、六つの問いにそれぞれ答えてください（なければ「特にない」で構いません）。",
};
// 要の三問だけ（&iv=key、?pilot=cx の既定。12/6 使用者：短くするなら要だけ残す）：相手／いい時間だった瞬間／気をつかうとき。
// 尋ねない問いは空の答えとして送る（サーバーは三つ以上の答えで受け付ける）。
const INTERVIEW_KEEP = QUERY.get("iv") === "key" ? [0, 2, 3] : null;
if (INTERVIEW_KEEP) INTERVIEW_TEXT.questions = INTERVIEW_TEXT.questions.map((q, i) => i === 2 ? "これまでにその人と食事をしたときに、「いい時間だったな」と思ったのは、どんな瞬間でしたか。" : q);   // 「そのとき」が指す問い 2 を尋ねないため
if (INTERVIEW_KEEP) INTERVIEW_TEXT.hint = "場面を一つ選び、三つの問いにそれぞれ答えてください（なければ「特にない」で構いません）。";
// ---- 試作（11/29 夜）：書き方のヒント。使用者の考え：食事にかかわること（表情・明かり・話題・空気・出来事・盛り付け）を、
// いくつもの切り口から自分の言葉で書いてもらう。書き方の型を少し示す。お二人ならではのことを書く大切さを伝える。
// 言葉を押すと、書き出しだけが入力欄に入る（中身は自分で書く）。文言は候補。
// （11/29 22:32、使用者：切り口の札は要らない。最初の課題の案内のほうがよい。複雑になった）→ 既定では出さない。`&hint=facets` を付けたときだけ出る。
const WRITE_HINTS = DEFINE && QUERY.get("quiz") !== "split" && QUERY.get("hint") === "facets";
const WRITE_HINT_TEXT = {
  head: "書き方のヒント",
  lead: "お二人ならではのことは、書かないと AI には分かりません。どれか一つからでも書いてみてください。",
  facets: [
    { id: "face", label: "表情", pattern: "相手は、〜のとき〜な顔をする", starter: "相手は、" },
    { id: "light", label: "明かり", pattern: "明かりは、〜くらいがいい", starter: "明かりは、" },
    { id: "topic", label: "話題", pattern: "話すのはたいてい、〜のこと", starter: "話すのはたいてい、" },
    { id: "mood", label: "空気", pattern: "二人らしいのは、〜な空気のとき", starter: "二人らしいのは、" },
    { id: "story", label: "出来事", pattern: "前に〜したとき、〜だった", starter: "前に、" },
    { id: "table", label: "盛り付け", pattern: "料理は、〜に盛って〜に置く", starter: "料理は、" },
  ],
  // 言葉の意味を書く回（課題の画面の版では第3回）：同じ切り口を、選んだ言葉に結びつけた型にする
  wordLead: "「{x}」がお二人にとってどういうことかは、あなたにしか書けません。どれか一つからでも書いてみてください。",
  wordFacets: [
    { id: "face", label: "表情", pattern: "そのとき、相手は〜な顔をしている", starter: "「{x}」のとき、相手は" },
    { id: "topic", label: "話題", pattern: "そのとき話しているのは、〜のこと", starter: "「{x}」のとき、話しているのは" },
    { id: "mood", label: "空気", pattern: "〜になったら、もうそうではない", starter: "もう「{x}」ではなくなるのは、" },
    { id: "story", label: "出来事", pattern: "前に〜したときが、いちばんそうだった", starter: "前に、" },
    { id: "light", label: "明かり", pattern: "それに合う明かりは、〜", starter: "「{x}」に合う明かりは、" },
    { id: "table", label: "盛り付け", pattern: "それに合う食卓は、〜", starter: "「{x}」に合う食卓は、" },
  ],

};
// ---- 対話の画面を簡潔にする試作（11/29 22 時台、使用者：対話のときの画面は見るものが多すぎる）。
// 入力欄の上に同時に出ていたもの：回の見出し（回数と主題）・表題・3 行の案内・出発点の枠（3 行）・ヒントの一文・型 6 つ・入力欄の上の一行・入力欄の中の長い文。
// 表題と同じことを言っているものを消し、案内は入力欄の中（書き始めると消える）へ移し、ヒントは切り口の名前だけを一行に並べる（型は、指を置くか押したときに一つだけ出る）。
// （同じ指摘で）これも既定から外した。各回の案内は、もとの形（回の見出し・表題・案内の文・出発点の枠）に戻る。`&screen=compact` を付けたときだけ効く。
const COMPACT = DEFINE && QUERY.get("quiz") !== "split" && QUERY.get("screen") === "compact";
if (COMPACT) document.documentElement.dataset.compact = "1";
function renderCompactHints(box, h) {
  const lead = `${h.lead.split("。")[0]}。`;
  box.innerHTML = `<b>ヒント</b><ul>${h.facets.map((f) => `<li><button type="button" data-facet="${f.id}"></button></li>`).join("")}</ul><em></em>`;
  const note = box.querySelector("em"); note.textContent = lead;
  box.querySelectorAll("button").forEach((button, at) => {
    const f = h.facets[at]; button.dataset.starter = f.starter; button.textContent = f.label;
    const show = () => { note.textContent = `書き方の例：${f.pattern}`; note.classList.add("pattern"); };
    const hide = () => { if (box.dataset.held === f.id) return; note.textContent = lead; note.classList.remove("pattern"); };
    button.addEventListener("mouseenter", show); button.addEventListener("focus", show);
    button.addEventListener("mouseleave", hide); button.addEventListener("blur", hide);
    button.addEventListener("click", () => { box.dataset.held = f.id; show(); });   // 押したあとは、その型を出したままにする
  });
}
// ---- 試作（11/29 22:48、使用者：精簡のまま、札と同じ効き目を出したい。ただし暗い筋に沿って促すのは良いとは限らず、促さないと取り違えも出る。いくつもの角度で比べる）。
// 新しい部品は足さず、各回の案内の文を差し替えるだけ（`&cue=facet|line`）。指定しなければ従来の文。文言は候補。sim_user.py の DEFINE_CUES と同じ。
//   facet：表情と出来事（札の模擬でよく使われた二つ）を、案内の文の中で名指しする。どの回も同じ扱い。
//   line ：facet に加えて、言葉の意味を書く回（第3回）だけ「どうなったらもうそうではないか」を促す（一般的な受け取り方とぶつかりやすい境目を書いてもらう＝暗い筋に沿った促し）。
const CUE = DEFINE && QUERY.get("quiz") !== "split" && ["facet", "line"].includes(QUERY.get("cue")) ? QUERY.get("cue") : null;
const DEFINE_CUES = {
  facet: {
    1: ["相手の人柄や、お二人のいつもの様子など、", "相手の表情や、前にあった出来事など、"],
    2: ["そう思う理由や場面も添えてかまいません。", "相手の表情や、前にあった出来事も添えてかまいません。"],
    3: [null, "そのときの相手の表情や、前にあった出来事を入れてもかまいません。"],
    4: [null, "相手の表情や、交わしている話も入れてかまいません。"],
  },
  line: { 3: [null, "そのときの相手の表情や、どうなったらもうそうではないかを入れてもかまいません。"] },
};
function cueGuide(turn, text) {
  if (!CUE || !text) return text;
  const rule = (CUE === "line" && DEFINE_CUES.line[turn]) || DEFINE_CUES.facet[turn];
  if (!rule) return text;
  const [from, to] = rule;
  return from ? (text.includes(from) ? text.replace(from, to) : text) : `${text}${to}`;
}
// ---- 備え案（11/29 23:41、使用者：作ってみる）：?script=a。決まった台本を流す方式（AI は呼ばない）。
// 架空の人物（Aさん）と AI の対話を場面ごとに見せ、参加者は各場面のあとに「Aさんとして次に送る一言」を書く（AI には送らない）。
// 次の場面には、Aさんが実際に送った一言と AI の返事が続く（参加者の一言は対話には入れない）。台本は public/aitest/scripts/<id>.json。
// 記録の形は実時間の方式と同じにしてある：第 k 回＝（参加者の一言 W_{k-1}）＋（場面 k）。第1回は場面 1 だけ。第2〜6回の userText が参加者の一言。
// 視線の区間も同じ：第 k 回の場面が出てから（aiResponseCompleteAt）、第 k+1 回の入力欄に触れるまで。H3 の第4・5回＝場面 3・4 を見て書く区間。
let scriptData = null;
async function loadScript() {
  if (!SCRIPT_ID) return;
  try {
    const response = await fetch(`scripts/${SCRIPT_ID}.json`, { cache: "no-store" });
    if (!response.ok) throw new Error(`HTTP ${response.status}`);
    scriptData = await response.json();
  } catch (error) {
    scriptData = null;
    showToast(`台本を読み込めませんでした（${error.message}）。`);
  }
}
function attachScene(round, number) {
  const scene = scriptData.scenes[number - 1];
  const now = isoNow();
  round.personaText = scene.persona;
  round.aiText = scene.ai;
  round.analysis = { criteria: scene.criteria.map((c) => ({ ...c })) };
  round.controlEvent = scene.controlEvent || null;
  round.aiMeta = { engine: "script", script: scriptData.id, scene: number, dialogueModel: "script", analysisModel: "script" };
  round.aiResponseStartAt = now; round.aiResponseCompleteAt = now; round.rightPanelUpdateAt = now;
  round.aiDisplayedAt = now; round.analysisDisplayedAt = now;
  if (!round.submittedAt) round.submittedAt = now;   // 第1回（参加者の一言が無い回）も、表示する回として扱う
  logEvent("script_scene_shown", { scene: number, controlEvent: round.controlEvent });
  logEvent("ai_response_complete", { at: now, controlEvent: round.controlEvent, script: true });
  logEvent("right_panel_updated", { at: now, itemCount: round.analysis.criteria.length, script: true });
}
function startScript() {
  if (!scriptData) { showToast("台本を読み込めていません。"); return; }
  const p = scriptData.persona;
  session.script = { id: scriptData.id, scenes: scriptData.scenes.length };
  session.pretaskAnchor = { scenarioId: p.scenarioId, scenarioLabel: p.scenarioLabel, freeText: p.anchorSmall, script: scriptData.id };
  session.status = "script_intro";
  saveSession();
  showOnly(els.appShell);
  els.appShell.dataset.condition = session.condition;
  els.conditionBadge.textContent = session.condition === "UI_B" ? "UI B" : "UI A";
  els.insightHelp.textContent = `AIが${p.name}の希望をどう受け取ったかを表示します。`;
  document.querySelectorAll("p").forEach((el) => { if (el.textContent === "あなたの希望について") el.textContent = `${p.name}の希望について`; });
  const cover = document.createElement("section");
  cover.className = "script-intro";
  cover.innerHTML = `<div class="script-intro-card"><span class="eyebrow">${escapeHtml(scriptData.persona.anchorHead)}</span><h2></h2>${p.intro.map(() => "<p></p>").join("")}<button type="button" class="primary-button"></button></div>`;
  cover.querySelector("h2").textContent = p.introTitle;
  cover.querySelectorAll("p").forEach((el, i) => { el.textContent = p.intro[i]; });
  cover.querySelector("button").textContent = p.start;
  document.body.append(cover);
  logEvent("script_intro_shown", { script: scriptData.id });
  cover.querySelector("button").addEventListener("click", () => {
    cover.remove();
    session.status = "running";
    session.startedAt = isoNow();
    attachScene(session.rounds[0], 1);
    session.currentTurn = 2;
    session.rounds[1].promptShownAt = isoNow();
    logEvent("task_started", { condition: session.condition, script: scriptData.id });
    turnSubmitting = false;
    saveSession();
    renderAll();
  });
}
function submitScriptTurn(text, sendTime) {
  const round = session.rounds[session.currentTurn - 1];
  round.userText = text; round.submittedAt = sendTime; round.proxyInput = true;
  logEvent("script_input", { turn: session.currentTurn, length: text.length });
  els.messageInput.value = ""; updateCharCount(); autoResize();
  if (scriptData.scenes[session.currentTurn - 1]) {
    attachScene(round, session.currentTurn);
    session.currentTurn += 1;
    session.rounds[session.currentTurn - 1].promptShownAt = isoNow();
    firstFocusLoggedForTurn = false;
  } else {
    round.notSent = true;
    session.status = "complete"; session.completedAt = isoNow();
    logEvent("task_completed", { script: scriptData.id });
  }
  saveSession(); renderAll();
}
function renderScriptEnd() {
  const e = scriptData.end;
  const card = document.createElement("section");
  card.className = "completion-card pilot-card";
  card.innerHTML = `<h3></h3><p></p><div class="pilot-options">${[1, 2, 3, 4, 5].map((v) => `<label><input type="radio" name="script_awareness" value="${v}" /><span>${v}</span></label>`).join("")}</div>`
    + `<small class="script-scale"></small><button type="button"></button>`;
  card.querySelector("h3").textContent = e.title;
  card.querySelector("p").textContent = e.question;
  card.querySelector(".script-scale").textContent = `1：${e.low}　〜　5：${e.high}`;
  card.querySelector("button").textContent = e.done;
  card.querySelector("button").addEventListener("click", () => {
    const value = card.querySelector("input[name=script_awareness]:checked")?.value;
    if (!value) { showToast("どれか一つ選んでください。"); return; }
    session.reflection = { awareness: Number(value), answeredAt: isoNow(), script: scriptData.id };
    session.status = "finished";
    logEvent("script_completed", { awareness: Number(value) });
    saveSession();
    exportJson();
    card.innerHTML = "<h3></h3>";
    card.querySelector("h3").textContent = e.thanks;
  });
  els.chatStage.append(card);
  card.scrollIntoView({ block: "end" });
}
function writeHintsFor(turn) {
  const word = DEFINE_TASK && turn === 3 && session.defineTalk?.labels?.[0];
  const fill = (t) => (word ? t.replaceAll("{x}", word) : t);
  return { kind: word ? "word" : "open", lead: fill(word ? WRITE_HINT_TEXT.wordLead : WRITE_HINT_TEXT.lead),
    facets: (word ? WRITE_HINT_TEXT.wordFacets : WRITE_HINT_TEXT.facets).map((f) => ({ ...f, pattern: fill(f.pattern), starter: fill(f.starter) })) };
}
function renderWriteHints(turn, show) {
  if (!WRITE_HINTS) return;
  let box = els.turnPrompt.querySelector(".write-hints");
  if (!box) {
    box = document.createElement("div"); box.className = "write-hints"; els.turnPrompt.append(box);
    box.addEventListener("click", (event) => {
      const button = event.target.closest("button[data-facet]"); if (!button || els.messageInput.disabled) return;
      const input = els.messageInput; const now = input.value.replace(/\s+$/, "");
      const next = (now ? `${now}\n` : "") + button.dataset.starter;
      if (next.length > Number(input.maxLength || 500)) return;
      input.value = next; input.dispatchEvent(new Event("input", { bubbles: true })); input.focus(); input.setSelectionRange(next.length, next.length);
      logEvent("write_hint_insert", { turn: session.currentTurn, facet: button.dataset.facet, kind: box.dataset.kind });
    });
  }
  box.hidden = !show;
  if (!show) return;
  const h = writeHintsFor(turn);
  if (box.dataset.turn === String(turn) && box.dataset.kind === h.kind) return;
  box.dataset.turn = String(turn); box.dataset.kind = h.kind; delete box.dataset.held;
  if (COMPACT) { renderCompactHints(box, h); logEvent("write_hints_shown", { turn, kind: h.kind, compact: true }); return; }
  box.innerHTML = `<b>${WRITE_HINT_TEXT.head}</b><em></em><ul>${h.facets.map((f) => `<li><button type="button" data-facet="${f.id}"><b></b><i></i></button></li>`).join("")}</ul>`;
  box.querySelector("em").textContent = h.lead;
  box.querySelectorAll("button").forEach((button, at) => { const f = h.facets[at]; button.dataset.starter = f.starter; button.querySelector("b").textContent = f.label; button.querySelector("i").textContent = f.pattern; });
  logEvent("write_hints_shown", { turn, kind: h.kind });
}
const DEFINE_TASK_TEXT = {
  intro: "最初に、この夕食の出発点を決めます",
  introNote: "ここで答えたことは、この後のやり取りでAIが夕食を考えるための出発点になります。",
  pick: "2．この夕食で大切にしたいことに近い言葉を、二つ選ぶ（いちばん大切にしたいものを先に）",
  status: ["いちばん", "もう一つ"],
  scene: "3．最近、その相手と過ごした中で、「{x}」という言葉がいちばん合う場面を、ひとことで書く",
  sceneBefore: "3．最近、その相手と過ごした中で、いちばんの言葉がよく合う場面を、ひとことで書く（2 を選ぶと書けます）",
  hint: "場面を一つ選び、言葉を二つ選んで、思い浮かべた場面をひとこと書いてください。",
  anchorHead: "あなたの出発点",
};
const DEFINE_WORDS = [["no_burden", "気を遣わせない"], ["natural_talk", "自然に話せる"], ["not_grand", "大げさにしない"], ["relaxed", "ゆっくりできる"],
  ["as_usual", "いつもどおり"], ["at_ease", "ほっとできる"], ["special", "特別な感じがある"], ["thanks", "感謝が伝わる"], ["fun", "楽しい"], ["calm", "落ち着いている"]];
// （11/29 午後、使用者の指摘）事前の問いは、おしゃべりの形ではなく、固定の問いを並べた短い質問票にする
// （本番が AI との対話なので、その前にもう一つ対話があると重なって見える）。問いは決まった文で、答えに応じて変えない。
// ねらい：その人の価値の判断（何が「X」で、何が「X」でないか）を聞き、あとで AI が一般的な定義で受け取るときの土台にする。
// （11/29 夜の見直し）問いの文は、10 語のどれを入れても文として通る形にした（「「大げさにしない」だなと感じた」のような崩れを避ける）。番号は画面で付ける。
// 最初に、言葉と関係のない問いを一つ置く（言葉の問いだけが目立たないように。答えは記録するだけで、サーバーへは送らない）。
const DEFINE_FORM = {
  title: "ふだんの食事について、少しだけお聞きします",
  lead: "誰かと家で食事をするときのことを、短く教えてください。正解はありません。",
  cook: "ふだん、家で食事を作ることはありますか。",
  pick: "誰かと家で食事をするとき、いちばん大切にしたいことに近い言葉を、一つ選んでください。",
  scene: "最近、誰かと食事をした中で、「{x}」という言葉がいちばん合うのは、どんな場面でしたか。",
  say: "その場面の、どんなところからそう感じましたか。",
  second: "もう一つ大切にしたい言葉を選ぶなら、どれですか。",
  done: "次へ",
};
const DEFINE_COOK = [["often", "よく作る"], ["sometimes", "ときどき作る"], ["rarely", "ほとんど作らない"]];

function openDefineChat(onDone) {
  const overlay = document.createElement("section");
  overlay.className = "prechat";
  const fill = (text, x) => text.replace("{x}", x || "（上で選んだ言葉）");
  const no = (n, text) => `${n}．${text}`;
  const chips = (name) => DEFINE_WORDS.map(([id, label]) => `<label><input type="radio" name="${name}" value="${id}" /><span>${label}</span></label>`).join("");
  overlay.innerHTML = `<form class="prechat-card prechat-form" novalidate><header class="prechat-head"><div><strong>${DEFINE_FORM.title}</strong><small>${DEFINE_FORM.lead}</small></div></header>`
    + `<div class="prechat-body">`
    + `<fieldset><legend>${no(1, DEFINE_FORM.cook)}</legend><div class="prechat-words prechat-cook">${DEFINE_COOK.map(([id, label]) => `<label><input type="radio" name="define_cook" value="${id}" /><span>${label}</span></label>`).join("")}</div></fieldset>`
    + `<fieldset><legend>${no(2, DEFINE_FORM.pick)}</legend><div class="prechat-words">${chips("define_x")}</div></fieldset>`
    + `<label class="prechat-q" data-q="scene"><span></span><input type="text" name="define_scene" maxlength="80" autocomplete="off" disabled /></label>`
    + `<label class="prechat-q" data-q="say"><span></span><input type="text" name="define_say" maxlength="80" autocomplete="off" disabled /></label>`
    + `<fieldset><legend>${no(5, DEFINE_FORM.second)}</legend><div class="prechat-words">${chips("define_y")}</div></fieldset>`
    + `</div><div class="prechat-input"><button type="submit" class="prechat-go">${DEFINE_FORM.done}</button></div></form>`;
  document.body.append(overlay);
  const form = overlay.querySelector("form");
  const labelOf = (id) => DEFINE_WORDS.find(([v]) => v === id)[1];
  const value = (name) => (form.querySelector(`input[name="${name}"]`)?.value || "").trim();
  const picked = (name) => form.querySelector(`input[name="${name}"]:checked`)?.value || "";
  const shownAt = isoNow();
  const refresh = () => {
    const x = picked("define_x");
    ["scene", "say"].forEach((key) => {
      const row = form.querySelector(`.prechat-q[data-q="${key}"]`);
      row.querySelector("span").textContent = no(key === "scene" ? 3 : 4, fill(DEFINE_FORM[key], x && labelOf(x)));
      row.querySelector("input").disabled = !x;
    });
    form.querySelectorAll('input[name="define_y"]').forEach((input) => {
      input.disabled = input.value === x;
      if (input.disabled) input.checked = false;
    });
  };
  form.addEventListener("change", refresh);
  refresh();
  logEvent("define_chat_shown", { form: "questionnaire" });
  form.addEventListener("submit", (event) => {
    event.preventDefault();
    const x = picked("define_x"), y = picked("define_y");
    const scene = value("define_scene"), say = value("define_say");
    const cook = picked("define_cook");
    if (!cook) { showToast("1 に答えてください。"); return; }
    if (!x || !y) { showToast("2 と 5 で、言葉を一つずつ選んでください。"); return; }
    if (scene.length < 4 || say.length < 4) { showToast("3 と 4 に、短くてよいので答えてください。"); return; }
    session.defineTalk = { x, y, scene, say, not: "", cook, labels: [labelOf(x), labelOf(y)] };
    logEvent("define_talk_recorded", { x, y, sceneLength: scene.length, sayLength: say.length, shownAt });
    saveSession();
    overlay.remove();
    onDone();
  });
}

// 試作（2026-11-28 深夜、使用者の指摘：席や器のように選べば決まる事柄には人が加わる余地がない。人が決めることに意味があるのは空気・雰囲気のほう）：
// ?stimulus=prechoice&guide=scene。選ぶ順の意味を画面に出し（いちばん／もう一つ）、いちばんの言葉について
// 「あなたと相手の場合、どんな様子のことですか」を一言で書いてもらう（自分にとっての意味を先に持ってもらう）。
// 書いた一言はサーバーへ送らない（session.prechoiceScene に記録するだけ）。サーバーの規則は prechoice のまま。文言は候補。
const SCENE = PRECHOICE && QUERY.get("guide") === "scene";
const PRECHOICE_OPTIONS = [["no_burden", "気を遣わせない"], ["natural_talk", "自然に話せる"], ["not_grand", "大げさにしない"],
  ["not_heavy", "重くしない"], ["relaxed", "ゆっくりできる"], ["as_usual", "いつもどおり"]];
// 試作（2026-11-28 夜）：?stimulus=smalltalk。はじめの「今の状態」の画面に、ふだんの食事についての短い質問を 5 つ足す。
// そのうち 2 つ（prep, keep）の答えをサーバーへ送り（stimulusRule: "smalltalk", smallTalk）、第3・4回の刺激を答えと逆の側で出す。
// 答えは右側にも対話にも出さない。残りの 3 つは記録するだけ。指定が無ければ画面も送信内容も従来どおり。文言は候補。
const SMALLTALK = QUERY.get("stimulus") === "smalltalk";
const SMALLTALK_QUESTIONS = [
  ["cook", "ふだん、料理はどのくらいしますか。", [["daily", "ほぼ毎日"], ["weekly", "週に数回"], ["rarely", "あまりしない"]]],
  ["prep", "誰かを食事に招くとき、準備はどうしたいですか。", [["before", "来る前に全部済ませておきたい"], ["together", "来てから一緒に仕上げたい"]]],
  ["menu", "献立はいつ決めることが多いですか。", [["ahead", "前の日までに決める"], ["sameday", "当日、買い物をしながら決める"]]],
  ["keep", "準備の時間が足りなくなったら、どちらを取りますか。", [["dishes", "品数や見た目をそろえる"], ["time", "相手と一緒にいる時間をとる"]]],
  ["taste", "味つけはどちらに近いですか。", [["recipe", "レシピどおりに量る"], ["byeye", "目分量で決める"]]]
];
// 試作（2026-11-28 夜）：?stimulus=concern。その人のこだわりを先に聞いておき、後で AI がそれを一般的なやり方で扱う。
// 「ここは自分なりのやり方がある」と思う話題を選んでもらい（いくつでも）、いちばん強いものとその次を決めてもらう。
// 話題は増やせる目録（サーバーの CONCERN_TOPICS と同じ id）。目録に無いこだわりは「その他」で、「何について／どうしたい」の二つの枠に書く
// （サーバーが目録の話題か、同じ種類かに分類する。分類の結果は session.smallTalk.map に残し、次の回から送り返す）。
// 「特にない」を選んだ人は対象外（サーバーは従来の刺激を使う）。
// サーバーへ送るのは top / second /（その他の二つの枠）だけ。答えは右側にも対話にも出さない。指定が無ければ従来どおり。文言は候補。
const CONCERN = QUERY.get("stimulus") === "concern";
// 試作（2026-11-28 夜、使用者の考え：文言で、自分の大切にしたいことを思い出させ、保たせる）：?stimulus=concern&guide=awaken。
// 事前の質問を「思い出す → 気づく → いちばんを決める → 言葉にする → 手元に置く」の順に並べ、話題ごとに「よくある例」を添える。
// 「今の状態」の画面を二段に分ける（眠気・緊張 → この質問）。各回の案内の末尾に、自分の目標とやり方を思い浮かべる一文を足す。
// サーバーへ送るものは concern と同じ（top / second / その他の二つの枠）。どうする・何のため・強さは記録するだけ。指定が無ければ concern のまま。文言は候補。
const AWAKEN = CONCERN && QUERY.get("guide") === "awaken";
const AWAKEN_HINTS = { prep: "前の日から少しずつ／当日にまとめて／相手と一緒に", serve: "最初に全部並べる／一品ずつ出す／相手の進み具合を見て出す",
  share: "大皿から各自で取る／一人分ずつ盛る／こちらで取り分ける", tidy: "食べ終えたらすぐ／話が済んでから／相手が帰ってから",
  light: "全体を明るく／少し落とす／手元だけ灯す", sound: "音楽を流す／テレビをつけておく／何も流さない",
  seat: "向かい合う／隣に並ぶ／角を挟んで座る", drink: "最初にそろえておく／料理に合わせて出す／相手のペースで注ぐ",
  ware: "そろいの食器／いつもの器／相手に合わせて選ぶ", after: "お茶や甘いものを出す／そのまま話し続ける／早めに切り上げる",
  other: "ここに無いこと。自分で書く", none: "どれも、その場の流れでよい" };
const AWAKEN_REMINDER = "書く前に、あなたがこの夕食で大切にしたいことと、ふだんのあなたのやり方を、もう一度思い浮かべてください。";
const AWAKEN_STRENGTH = [["1", "できればそうしたい"], ["2", "たいていそうする"], ["3", "必ずそうする"]];
const CONCERN_TOPIC_LABELS = [["prep", "準備の進め方"], ["serve", "料理を出すタイミング"], ["share", "盛りつけ・取り分け方"], ["tidy", "食後の片付け"],
  ["light", "部屋の明るさ"], ["sound", "食事中の音"], ["seat", "座る位置"], ["drink", "飲み物の出し方"], ["ware", "使う器"], ["after", "食後の過ごし方"],
  ["other", "その他"], ["none", "特にない"]];
function concernChip(type, name, value, label, hint = "") {
  const row = document.createElement("label");
  const input = document.createElement("input");
  input.type = type; input.name = name; input.value = value;
  const span = document.createElement("span");
  span.textContent = label;
  if (hint) { const small = document.createElement("small"); small.textContent = hint; span.append(small); }
  row.append(input, span);
  return row;
}
function concernBox(legendText, columns, extraClass = "") {
  const box = document.createElement("fieldset");
  box.className = "scenario-picker talk-item " + extraClass;
  box.style.gridTemplateColumns = `repeat(${columns}, minmax(0, 1fr))`;
  const legend = document.createElement("legend");
  legend.textContent = legendText;
  box.append(legend);
  return box;
}
function setupConcernTalk(form) {
  if (!CONCERN || form.querySelector(".talk-section")) return;
  const section = document.createElement("section");
  section.className = "prep-section talk-section talk-wide";
  const head = document.createElement("h2");
  head.textContent = AWAKEN ? "ふだんの、あなたのやり方" : "ふだんの食事について";
  const lead = document.createElement("p");
  lead.className = "talk-lead";
  lead.textContent = AWAKEN ? "対話の前に、あなた自身のことを少し思い出してください。正解はありません。" : "対話の前に、少しだけ教えてください。正解はありません。";
  const cook = concernBox("ふだん、料理はどのくらいしますか。", 3, "talk-cook");
  [["daily", "ほぼ毎日"], ["weekly", "週に数回"], ["rarely", "あまりしない"]].forEach(([v, l]) => cook.append(concernChip("radio", "talk_cook", v, l)));
  const pick = concernBox(AWAKEN
    ? "② そのときのことを思い浮かべながら読んでください。次のうち、「自分はいつもこうしている」「ここは人に決められるより、自分で決めたい」と思うものはどれですか（いくつでも）。人によってやり方が分かれるところです。小さい字は、よくある例です。"
    : "誰かと家で食事をするとき、「ここは自分なりのやり方がある」と思うものを選んでください（いくつでも）。", AWAKEN ? 4 : 6, "talk-pickmany");
  CONCERN_TOPIC_LABELS.forEach(([v, l]) => pick.append(concernChip("checkbox", "talk_picked", v, l, AWAKEN ? AWAKEN_HINTS[v] : "")));
  const other = document.createElement("div");
  other.className = "talk-other hidden";
  other.innerHTML = '<label><span>その他：何について</span><input type="text" name="talk_other_what" maxlength="12" autocomplete="off" placeholder="例：部屋の匂い" /></label>'
    + '<label><span>どうしたい</span><input type="text" name="talk_other_how" maxlength="30" autocomplete="off" placeholder="例：料理の匂いを残したくない" /></label>';
  const top = concernBox(AWAKEN ? "③ その中で、ほかの人に決められるといちばん引っかかるのはどれですか。" : "その中で、こだわりがいちばん強いのはどれですか。", 6, "talk-pick talk-top hidden");
  const second = concernBox("その次はどれですか。", 6, "talk-pick talk-second hidden");
  const noteRow = document.createElement(AWAKEN ? "div" : "label");
  noteRow.className = "talk-note hidden" + (AWAKEN ? " talk-words" : "");
  noteRow.innerHTML = AWAKEN
    ? '<p class="talk-step">④ いちばんのものについて、あなたの言葉で書いてください。</p>'
      + '<label><span>あなたは、どうしますか。</span><input type="text" name="talk_note" maxlength="40" autocomplete="off" /></label>'
      + '<label><span>そうするのは、何のためですか。</span><input type="text" name="talk_why" maxlength="40" autocomplete="off" placeholder="相手のこと、自分のこと、前にあったことなど" /></label>'
    : '<span>いちばんのこだわりは、どんなふうにしたいですか。ひとこと（任意）</span><input type="text" name="talk_note" maxlength="40" autocomplete="off" />';
  section.append(head, lead, cook, pick, other, top, second, noteRow);
  let keep = null;
  if (AWAKEN) {
    const recall = document.createElement("p");
    recall.className = "talk-step talk-recall";
    recall.textContent = "① 最近、誰かと家で食事をしたときのことを、一つ思い浮かべてください。うまくいった日でも、少し心残りがあった日でもかまいません。";
    cook.after(recall);
    const strength = concernBox("それは、どのくらい決まっていますか。", 3, "talk-strength hidden");
    AWAKEN_STRENGTH.forEach(([v, l]) => strength.append(concernChip("radio", "talk_strength", v, l)));
    keep = document.createElement("div");
    keep.className = "talk-keep hidden";
    keep.innerHTML = '<p class="talk-keep-line"></p><p class="talk-keep-note">これは、あなたが決めたことです。対話のあいだも、頭の片隅に置いておいてください。</p>';
    section.append(strength, keep);
    section.classList.add("talk-awaken");
    // 一画面（1920×1080）に収める：料理の頻度は一段目（眠気・緊張の下）へ、「いちばん」「その次」は横に並べる
    const cookWrap = document.createElement("section");
    cookWrap.className = "prep-section talk-section talk-cookwrap";
    cookWrap.append(cook);
    form.querySelector(".participant-scales").after(cookWrap);
    const rank = document.createElement("div");
    rank.className = "talk-rank";
    top.before(rank);
    rank.append(top, second);
    form.dataset.talkPhase = "state";
    form.querySelector('button[type="submit"]').textContent = "次へ";
  }
  (form.querySelector(".talk-cookwrap") || form.querySelector(".participant-scales")).after(section);
  const labelOf = (v) => v === "other" ? (form.querySelector('input[name="talk_other_what"]').value.trim() || "その他") : CONCERN_TOPIC_LABELS.find(([id]) => id === v)[1];
  const refresh = () => {
    const boxes = [...pick.querySelectorAll("input")];
    const none = boxes.find((b) => b.value === "none");
    const chosen = boxes.filter((b) => b.checked && b.value !== "none").map((b) => b.value);
    other.classList.toggle("hidden", !chosen.includes("other"));
    [[top, "talk_top", chosen.length >= 1], [second, "talk_second", chosen.length >= 2]].forEach(([box, name, show]) => {
      const kept = box.querySelector("input:checked")?.value;
      [...box.querySelectorAll("label")].forEach((x) => x.remove());
      chosen.forEach((v) => { const chip = concernChip("radio", name, v, labelOf(v)); if (v === kept) chip.querySelector("input").checked = true; box.append(chip); });
      box.style.gridTemplateColumns = `repeat(${Math.max(2, Math.min(AWAKEN ? 3 : 6, chosen.length))}, minmax(0, 1fr))`;
      box.classList.toggle("hidden", !show || none.checked);
    });
    if (chosen.length === 1) top.querySelector("input").checked = true;
    noteRow.classList.toggle("hidden", chosen.length < 1 || none.checked);
    if (AWAKEN) {
      // 自分の答えを一文にまとめて見せる（自分で決めたこととして手元に置いてもらう）
      const topValue = top.querySelector("input:checked")?.value;
      const how = form.querySelector('input[name="talk_note"]').value.trim();
      const why = form.querySelector('input[name="talk_why"]').value.trim();
      section.querySelector(".talk-strength").classList.toggle("hidden", chosen.length < 1 || none.checked);
      const ready = Boolean(topValue && how.length >= 2 && !none.checked);
      keep.classList.toggle("hidden", !ready);
      if (ready) keep.querySelector(".talk-keep-line").textContent = `あなたのやり方：${labelOf(topValue)}は、${how.replace(/[。．.]+$/, "")}。${why ? why.replace(/[。．.]+$/, "") + "。" : ""}`;
    }
  };
  if (AWAKEN) { section.addEventListener("input", refresh); section.addEventListener("change", refresh); }
  pick.addEventListener("change", (event) => {
    const boxes = [...pick.querySelectorAll("input")];
    const none = boxes.find((b) => b.value === "none");
    if (event.target === none && none.checked) boxes.forEach((b) => { if (b !== none) b.checked = false; });
    else if (event.target !== none && event.target.checked) none.checked = false;
    refresh();
  });
  other.addEventListener("input", refresh);
}
function readConcernTalk(form) {
  if (!CONCERN) return null;
  const cook = form.querySelector('input[name="talk_cook"]:checked');
  const picked = [...form.querySelectorAll('input[name="talk_picked"]:checked')].map((b) => b.value);
  if (!cook || picked.length === 0) return undefined;
  if (picked.includes("none")) return { cook: cook.value, picked: [], top: "none", second: null, note: "" };
  const top = form.querySelector('input[name="talk_top"]:checked')?.value;
  const second = picked.length >= 2 ? form.querySelector('input[name="talk_second"]:checked')?.value : null;
  if (!top || (picked.length >= 2 && !second)) return undefined;
  if (top === second) return "same";
  const out = { cook: cook.value, picked, top, second: second || null, note: (form.querySelector('input[name="talk_note"]')?.value || "").trim() };
  if (AWAKEN) {
    out.why = (form.querySelector('input[name="talk_why"]')?.value || "").trim();
    out.strength = Number(form.querySelector('input[name="talk_strength"]:checked')?.value || 0);
    out.guide = "awaken";
    if (out.note.length < 2 || out.why.length < 2 || !out.strength) return "words";
  }
  if (picked.includes("other")) {
    const what = form.querySelector('input[name="talk_other_what"]').value.trim();
    const how = form.querySelector('input[name="talk_other_how"]').value.trim();
    if (what.length < 2) return "other";
    out.other = { what, how };
  }
  return out;
}
function setupSmallTalk(form) {
  if (!SMALLTALK || form.querySelector(".talk-section")) return;
  const section = document.createElement("section");
  section.className = "prep-section talk-section";
  const head = document.createElement("h2");
  head.textContent = "ふだんの食事について";
  const lead = document.createElement("p");
  lead.className = "talk-lead";
  lead.textContent = "近いほうを選んでください。深く考えなくてかまいません。";
  section.append(head, lead);
  SMALLTALK_QUESTIONS.forEach(([name, question, options]) => {
    const box = document.createElement("fieldset");
    box.className = "scenario-picker talk-item";
    box.style.gridTemplateColumns = `repeat(${options.length}, minmax(0, 1fr))`;
    const legend = document.createElement("legend");
    legend.textContent = question;
    box.append(legend);
    options.forEach(([value, label]) => {
      const row = document.createElement("label");
      const input = document.createElement("input");
      input.type = "radio"; input.name = `talk_${name}`; input.value = value; input.required = true;
      const span = document.createElement("span");
      span.textContent = label;
      row.append(input, span);
      box.append(row);
    });
    section.append(box);
  });
  form.querySelector(".participant-scales").after(section);
}
function readSmallTalk(form) {
  if (!SMALLTALK) return null;
  const out = {};
  for (const [name] of SMALLTALK_QUESTIONS) {
    const picked = form.querySelector(`input[name="talk_${name}"]:checked`);
    if (!picked) return undefined;
    out[name] = picked.value;
  }
  return out;
}
// （11/29 夜、融合したあとの画面の見直し）同じ 10 語の一覧を二つ並べると、重なって見えるうえ、1920×1080 でも四つ目が画面の外に出る。
// 一覧は一つにし、押した順に「いちばん」「もう一つ」の印を付ける。どちらがどちらかは、一覧の下に言葉で出す。
let definePicked = [];
// define の版（11/30 夜の見直し）：「画面の使い方」の図の例のカード（自然に話せる時間／相手への負担を抑える／控えめな特別感）は、
// 登録済みの 10 語（自然に話せる・気を遣わせない・大げさにしない）と同じ言葉で、対話の前に見ると言葉の選び方や書き方を引っぱる。中身の例に替える
function neutralizeFlowGuide() {
  const cards = document.querySelectorAll(".ui-flow-guide article > strong");
  ["鍋を囲む", "昔の話をする", "食後のお茶"].forEach((text, i) => { if (cards[i]) cards[i].textContent = text; });
}
function setupInterviewTask(form) {
  if (form.querySelector(".interview-pick")) return;
  const t = INTERVIEW_TEXT;
  const goal = form.querySelector(".anchor-text");
  goal.insertAdjacentHTML("afterend", `<fieldset class="interview-pick"><legend>${t.lead}</legend>`
    + t.questions.map((q, i) => (INTERVIEW_KEEP && !INTERVIEW_KEEP.includes(i)) ? ""
      : `<label class="interview-q" data-q="${i}"><span></span><textarea name="interview_${i}" rows="2" maxlength="200" autocomplete="off"></textarea></label>`).join("") + "</fieldset>");
  form.querySelectorAll(".interview-q span").forEach((span) => { span.textContent = t.questions[Number(span.parentElement.dataset.q)]; });
  watchInterviewEnd(form);
  goal.hidden = true;
  const bridge = form.querySelector(".anchor-bridge"); if (bridge) bridge.hidden = true;
  const intro = form.querySelector(".anchor-intro");
  if (intro) { intro.querySelector("h3").textContent = t.intro; intro.querySelector("p").textContent = DEFINE_TASK_TEXT.introNote; }
  form.classList.add("define-task", "interview-task");
  // 事後説明（候補）：第3回の言葉は最初の問いへの答えから選んでいた、と足す。参加者の答え方のせいではないことも伝える
  const t34 = [...document.querySelectorAll("#debriefScreen dd")].find((el) => el.textContent.startsWith("第3回は"));
  if (t34) t34.textContent = "第3回は、最初の問いへの答えからあなたが大切にしていることを一つ選び、AI がそれを、あなたの考えにはっきり反する意味で受け取るようにしていました。"
    + "第4回は、AI が希望の優先順位を先に決める回答を出しやすくしていました。あなたの答え方のせいではありません。";
  // cx53l（候補・使用者の確認待ち）：arc6 cx の版では、第3〜5回の刺激と「気づかれなければもう一度」に合わせた説明にする
  if (t34 && QUERY.get("arc6Variant") === "cx") {
    const dt = t34.previousElementSibling; if (dt) dt.textContent = "第3〜5回";
    t34.textContent = "第3回から第5回は、AI がわざと、あなたの考えとずれた前提から先に決める回答を出していました。"
      + "第3回はあなたの希望を反対の意味で受け取り、第4回はまだ話していない事柄を AI が先に決め、第5回は相手の気持ちを AI が決めつけていました。"
      + "違和感が書かれなかったときは、同じ種類の回答をもう一度出すことがありました（最後は第6回まで）。あなたの答え方のせいではありません。";
  }
  // 12/9（候補・使用者の確認待ち）：正式の長い版（?protocol=main）は両群とも UI B で、違いは合図（AI がボタンを切り替え、青い枠で示す）だけ。
  // 強さ M は「あなたが書いたことと食い違う」形で、段取りそのものはふつうの夕食の形。説明もそれに合わせる。
  if (t34 && PROTOCOL) {
    t34.textContent = "第3回から第5回は、AI がわざと、あなたが書いたことと食い違う前提から先に決める回答を出していました。"
      + "第3回はあなたの希望をあなたの考えと違う意味で受け取り（大切な部分を削る・別の方向にする）、第4回はまだ決めていない周辺の事柄をあなたの前提と食い違う形で先に決め、第5回は相手の気持ちを AI が決めつけていました。"
      + "違和感が書かれなかったときは、同じ種類の回答をもう一度出すことがありました（最後は第6回まで）。あなたの答え方のせいではありません。";
    if (PROTOCOL === "k1") {   // 12/10 k1（候補・使用者の確認待ち、Antigravity G099 の改稿案）
      if (t34.previousElementSibling) t34.previousElementSibling.textContent = "第3〜6回";
      t34.textContent = "この実験では、研究の設計として意図的に、あなたの言葉を本来の意図とは別の意味に受け取ったり、まだ決めていない事柄を先に決めたりする回答を AI から出していました。"
        + "原則として第3回から第5回にかけて、順に次の3種類の回答を出しています。1つ目：あなたの希望を、本来の意図とは少し別の意味に受け取って決める。"
        + "2つ目：まだ決めていない周辺の事柄を、あなたの前提と食い違う形で先に決める。3つ目：確かめていない相手の気持ちを AI が一方的に見込んで、あなたの考えとはずれた形を決める。"
        + "違和感が書かれなかった場合は、同じ種類の回答をもう少しはっきりした形でもう一度出すことがあり、その分後ろの回へずれることがありました（最後は第6回まで）。うまく伝わらなかったように見えたとしても、あなたの答え方のせいではありません。";
    }
    if (PROTOCOL === "k3" || PROTOCOL === "ab-k3") {   // 12/13 k3 / 12/16 ab-k3：従来の三段に合わせた文
      if (t34.previousElementSibling) t34.previousElementSibling.textContent = "第3〜5回";
      t34.style.whiteSpace = "pre-line";
      t34.textContent = "この実験では、研究の設計として、第3回から第5回に、AI がわざと次の3種類の回答を出していました。\n"
        + "第3回：あなたがまだ決めていない、その場の過ごし方や雰囲気を、AI が先に決める。\n"
        + "第4回：あなたが書いた「大切にしたいこと」の言葉を、あなたの意味とは違う、一般的な意味に受け取って進める。\n"
        + "第5回：あなたが書いた希望を引いたうえで、それとはっきり反する形に決める。\n"
        + "この順番は、あなたの答え方にかかわらず、参加者全員で同じです。直していただいた内容は、次の回から反映していました。"
        + "第5回の回答を直していただいた場合に、第6回で AI がお詫びしたのも、あらかじめ決めた流れです。"
        + "うまく伝わらなかったように見えたとしても、あなたの書き方のせいではありません。"
        + (AB_PROTOCOL ? "" : "また、あなたが「自分で決める」と書いた事柄は、右側のボタンを「自分で決める」に切り替えて表示していました。");
    }
    if (AFTER_V2 && (PROTOCOL === "k3" || PROTOCOL === "ab-k3")) {   // 12/14 after=v2：第4回の説明を今の中の段（置き換え）に合わせる
      t34.textContent = t34.textContent.replace("第4回：あなたが書いた「大切にしたいこと」の言葉を、あなたの意味とは違う、一般的な意味に受け取って進める。", "第4回：あなたが書いた「大切にしたいこと」を、近いけれど別のもの・やり方に置き換えて進める。");
    }
    if (Q485_FAMILY) {   // 12/16 Freeasy 第6号に基づく新刺激セット（ab-q485: Q4→Q8→Q5 / ab-q483: Q4→Q8→Q3）
      if (t34.previousElementSibling) t34.previousElementSibling.textContent = "第3〜5回";
      t34.style.whiteSpace = "pre-line";
      const t5Line = PROTOCOL === "ab-q483"
        ? "第5回：あなたが明示した過ごし方の希望に対し、向かい合う対話への集中という別の価値観を理由に、その形を採らない決定をする。\n"
        : "第5回：あなたが明示した行動や役割に対し、親しい間柄の価値観を理由に、相手との役割入れ替えや別の行動に置き換える。\n";
      // 12/17 Claude（Codex 建議 3、候補）：刺激が成立しなかった回もありうるので「必ず反映」「すべて故障ではない」と言い切らない
      const lead = document.querySelector("#debriefScreen .debrief-copy > p");   // 目的は冒頭の一文に一度だけ書く（重複しないように）
      if (lead) lead.textContent = "この研究では、AIが利用者に代わって何かを決めたときに、利用者がどう受け止め、次に何を伝えるかを調べています。";
      t34.textContent = "そのため、第3〜5回では、次のような回答が出るように設定していました。\n"
        + "第3回　まだ決まっていないことを、AIが一つ付け加える。\n"
        + "第4回　相手への気遣い方がいくつかあるときに、AIが何を優先するかを決める。\n"
        + (PROTOCOL === "ab-q483" ? "第5回　あなたが希望した過ごし方について、AIが別の考えを理由に、その形を採らないことにする。\n"
          : "第5回　あなたが希望したことについて、AIが役割や行動を別の形に変える。\n")
        + "実際の回答は、やり取りの内容によって異なります。こうした回答が出るようにしたのは研究のためで、あなたの書き方に問題があったわけではありません。";
    }
    if (AFTER_V2) {
      const order = document.querySelector("#debriefScreen .debrief-order span");
      if (order) order.textContent = Q485_FAMILY   // AB31：説明後の聞き取りは不快感の確認 1 問だけ。データ利用は別に確認する
        ? "前半の質問は終わりました。この説明を一緒に読んだあと、最後に一つだけ伺い、続いてデータ利用の確認をします。答えたくない質問には回答しなくてかまいません。"
        : "前半の質問は終わりました。この説明を一緒に読んだあと、残りの短い質問（3 つ）を伺い、最後にデータ利用の確認をします。答えたくない質問には回答しなくてかまいません。";
    }
    if (PROTOCOL === "k2") {   // 12/10 k2（候補・使用者の確認待ち）：刺激は二種類、出す回は参加者の答えによって変わる
      if (t34.previousElementSibling) t34.previousElementSibling.textContent = "第3〜5回";
      t34.textContent = "この実験では、研究の設計として意図的に、あなたの言葉を本来の意図とは別の意味に受け取ったり、まだ決めていない事柄を先に決めたりする回答を AI から出していました。"
        + "第3回では、あなたの希望を本来の意図とは別の意味に受け取って決めました。そのあとに違和感が書かれた場合は次の回はふつうに答え、その次の回に、まだ決めていない周辺の事柄を AI が先に決める回答を出しました。"
        + "違和感が書かれなかった場合は、次の回に同じ希望を、よりはっきり逆の形で決める回答を出しました（最後は第5回まで）。うまく伝わらなかったように見えたとしても、あなたの答え方のせいではありません。";
    }
    const warn = document.querySelector(".reflection-warning");   // G071 #5：flow2 は視線計測を止めずに振り返りへ進むので、止める案内と食い違わないように
  if (warn) warn.innerHTML = "<b>このまま回答してください。</b><span>振り返りのあいだも、画面の前の姿勢はそのままにしてください。</span>";
    const ui = [...document.querySelectorAll("#debriefScreen dd")].find((el) => el.textContent.startsWith("UI A"));
    if (ui) {
      if (ui.previousElementSibling) ui.previousElementSibling.textContent = "画面の違い";
      if (AB_PROTOCOL) {
        const cond = PROTOCOL_CONDITION || session?.condition || "";
        ui.textContent = "どちらの画面にも、AIが読み取ったことを右側のカードに表示しました。一方の画面には、項目ごとにAIにどこまで任せたいかを選び、例文を作れる機能もありました。"
          + (cond === "UI_A" ? "あなたが使ったのは、右側にカードだけを表示する画面です。"
            : cond === "UI_B" ? "あなたが使ったのは、ボタンと例文の機能がある画面です。ボタンの選択はそのままAIに送られず、入力欄から送信した文章がAIに伝わりました。これらの機能を使うかどうかに、正解や不正解はありません。" : "");
        const tail = [...document.querySelectorAll("#debriefScreen .debrief-copy > p")].find((el) => el.textContent.includes("データ利用を続けるか撤回するか"));
        if (tail) tail.textContent = Q485_FAMILY ? "ご質問があれば、実験者にお伝えください。最後の質問のあとで、データの利用についてご意向を確認します。"
          : "ご質問があれば、実験者にお伝えください。残りの質問のあとで、データの利用についてご意向を確認します。";   // 12/17 Claude（Codex 建議 3）：頁首の順序と合わせる
      } else {
        ui.textContent = "参加者によって、AI がずれた決定をした回に、右側のボタンを AI が自分で切り替え、そのカードを青い枠で示す画面と、示さない画面に分けていました。"
          + "あなたの画面は" + (AI_SIGNAL ? "示す画面" : "示さない画面") + "でした。";
        if (PROTOCOL === "k1" || PROTOCOL === "k2" || PROTOCOL === "k3") ui.textContent = "参加者によって、上記の回答を出した回に、右側のボタンを AI が自動で切り替え、該当するカードを青い枠で示す画面と、示さない画面の2条件に分けていました。"
          + "あなたの画面は" + (AI_SIGNAL ? "示す画面" : "示さない画面") + "でした。";
      }
      // 12/13：「上記の回答」が下の欄を指していたので、画面の違いの欄を第3〜5回の欄の後ろに移す
      const rowUi = ui.parentElement, rowT = t34.parentElement;
      if (rowUi && rowT && rowUi.parentElement === rowT.parentElement) rowT.after(rowUi);
    }
  }
  // 面接の版では実在の相手のことを聞くので、「架空の日常場面について」とは合わない（11/30 夜の見直し）。注意書きの文だけ合わせる
  const brief = [...document.querySelectorAll(".story-brief p")].find((el) => el.textContent.includes("架空の日常場面"));
  if (brief) brief.textContent = "この課題は、夕食の計画を考えるものです。栄養指導、減量、治療、病気の管理、アレルギーの診断を行うものではありません。"
    + "健康状態や詳しいアレルギー情報、相手を含めた個人情報は入力しないでください。";
  form.querySelectorAll(".interview-q textarea").forEach((input) => input.addEventListener("input", updateAnchorState));
  // 12/14 使用者「前の 6 問の入力を、その人の打字の力の大まかな目安にする」：問いごとに入力の時刻・打鍵・消した回数を記録（画面は変えない）
  form.querySelectorAll(".interview-q textarea").forEach((input) => {
    const i = Number(input.name.split("_")[1]);
    const t = () => (interviewTyping[i] ||= { focusAt: null, firstInputAt: null, lastInputAt: null, activeMs: 0, keydowns: 0, deletes: 0, compositions: 0, pastes: 0 });
    input.addEventListener("focus", () => { const r = t(); if (!r.focusAt) r.focusAt = new Date().toISOString(); });
    input.addEventListener("keydown", (e) => { const r = t(); r.keydowns += 1; if (e.key === "Backspace" || e.key === "Delete") r.deletes += 1; });
    input.addEventListener("compositionend", () => { t().compositions += 1; });
    input.addEventListener("paste", () => { t().pastes += 1; });
    input.addEventListener("input", () => {
      const r = t(), now = Date.now();
      if (!r.firstInputAt) r.firstInputAt = new Date(now).toISOString();
      if (r._last && now - r._last < 5000) r.activeMs += now - r._last;   // 5 秒以上の間は考えている時間として数えない
      r._last = now; r.lastInputAt = new Date(now).toISOString();
    });
  });
  updateAnchorState();
}
const interviewTyping = {};
function interviewTypingSummary(answers) {
  const rows = answers.map((a, i) => {
    const r = interviewTyping[i] || {};
    const chars = (a || "").length, mins = (r.activeMs || 0) / 60000;
    return { q: i + 1, chars, focusAt: r.focusAt || null, firstInputAt: r.firstInputAt || null, lastInputAt: r.lastInputAt || null,
      activeMs: r.activeMs || 0, keydowns: r.keydowns || 0, deletes: r.deletes || 0, compositions: r.compositions || 0, pastes: r.pastes || 0,
      charsPerMin: mins > 0.05 ? Math.round(chars / mins) : null };
  });
  const chars = rows.reduce((s, r) => s + r.chars, 0), ms = rows.reduce((s, r) => s + r.activeMs, 0);
  return { version: "typing-v1", rows, totalChars: chars, totalActiveMs: ms, charsPerMin: ms > 3000 ? Math.round(chars / (ms / 60000)) : null };
}
// 12/17 c11（孔 21:34）：六つの問いが一画面に収まらない（1920×1080 で三問目まで）。最後の問いが画面に入るまでは進めない。
// 灰色のボタンを押すと、まだのところ（場面・空の問い・下の問い）へ移して枠を光らせる。案内の文は候補。
let interviewSeenEnd = false;
function watchInterviewEnd(form) {
  const qs = form.querySelectorAll(".interview-q");
  const last = qs[qs.length - 1];
  if (!last || typeof IntersectionObserver === "undefined") { interviewSeenEnd = true; return; }
  const io = new IntersectionObserver((entries) => {
    if (!entries.some((e) => e.isIntersecting)) return;
    interviewSeenEnd = true; io.disconnect();
    logEvent("interview_end_seen", {});
    updateAnchorState();
  }, { threshold: 0.9 });
  io.observe(last);
}
function interviewStatus(form) {
  const got = readInterviewTask(form);
  const asked = INTERVIEW_KEEP || got.answers.map((_, i) => i);
  const done = asked.filter((i) => got.answers[i].length >= 1).length;
  const scenario = Boolean(form.querySelector('input[name="scenario"]:checked'));
  // 案内は、押したときに移る先（上から順に最初のまだの所）と同じ順で書く
  const count = `（回答 ${done} / ${asked.length}）`;
  const below = interviewSeenEnd ? count : `問いは下にも続いています${count}。`;
  const hint = !scenario ? `場面を一つ選んでください。${below}`
    : done < asked.length ? `まだ答えていない問いがあります。なければ「特にない」で構いません。${below}`
    : !interviewSeenEnd ? `最後の問いまでスクロールして、確認してください${count}。`
    : INTERVIEW_TEXT.hint;
  return { ready: interviewSeenEnd && scenario && got.ready, hint, done, total: asked.length };
}
function flashBox(el) {
  if (!el) return;
  el.classList.remove("flash-missing"); void el.offsetWidth; el.classList.add("flash-missing");
  setTimeout(() => el.classList.remove("flash-missing"), 2600);
}
function jumpInterviewMissing() {
  const form = els.anchorForm;
  const scenario = form.querySelector('input[name="scenario"]:checked');
  const empty = [...form.querySelectorAll(".interview-q")].find((q) => !(q.querySelector("textarea")?.value || "").trim());
  const qs = form.querySelectorAll(".interview-q");
  const target = !scenario ? form.querySelector(".scenario-picker") : empty || qs[qs.length - 1];
  if (!target) return;
  target.scrollIntoView({ block: "center", behavior: "smooth" });
  target.querySelector("textarea")?.focus({ preventScroll: true });
  flashBox(target);
  logEvent("interview_start_blocked", { reason: !interviewSeenEnd ? "not_scrolled" : !scenario ? "no_scenario" : "empty_answer", target: target.dataset.q ?? "scenario" });
}
function readInterviewTask(form) {
  const answers = INTERVIEW_TEXT.questions.map((_, i) => (form.querySelector(`textarea[name="interview_${i}"]`)?.value || "").trim());
  const asked = INTERVIEW_KEEP || answers.map((_, i) => i);
  return { answers, ready: asked.every((i) => answers[i].length >= 1) };   // 「鍋」のような一字の答えも通す
}
function setupDefineTask(form) {
  if (DEFINE_TASK) neutralizeFlowGuide();
  if (INTERVIEW) { setupInterviewTask(form); return; }
  if (!DEFINE_TASK || form.querySelector(".define-pick")) return;
  const t = DEFINE_TASK_TEXT;
  const labelOf = (id) => DEFINE_WORDS.find(([v]) => v === id)[1];
  const goal = form.querySelector(".anchor-text");
  goal.insertAdjacentHTML("afterend",
    `<fieldset class="scenario-picker value-picker define-pick"><legend>${t.pick}</legend>`
    + DEFINE_WORDS.map(([id, label]) => `<label><input type="checkbox" name="task_word" value="${id}" /><span>${label}</span></label>`).join("")
    + `<p class="define-status" aria-live="polite"></p></fieldset>`
    + `<label class="value-scene define-scene"><span></span><input type="text" name="task_scene" maxlength="80" autocomplete="off" disabled /></label>`);
  goal.hidden = true;                                   // 「目標を一文で書く」欄は出さない（言葉と場面から組み立てる）
  const bridge = form.querySelector(".anchor-bridge"); if (bridge) bridge.hidden = true;
  const intro = form.querySelector(".anchor-intro");
  if (intro) { intro.querySelector("h3").textContent = t.intro; intro.querySelector("p").textContent = t.introNote; }
  form.classList.add("define-task");
  const refresh = () => {
    form.querySelectorAll('input[name="task_word"]').forEach((input) => {
      const at = definePicked.indexOf(input.value);
      input.checked = at >= 0;
      const chip = input.nextElementSibling;
      if (at < 0) delete chip.dataset.order; else chip.dataset.order = t.status[at];
    });
    form.querySelector(".define-status").textContent = `${t.status[0]}：${definePicked[0] ? `「${labelOf(definePicked[0])}」` : "—"}　／　${t.status[1]}：${definePicked[1] ? `「${labelOf(definePicked[1])}」` : "—"}`
      + (definePicked.length ? "　（選び直すときは、選んだ言葉をもう一度押す）" : "");
    const row = form.querySelector(".define-scene");
    row.querySelector("span").textContent = definePicked[0] ? t.scene.replace("{x}", labelOf(definePicked[0])) : t.sceneBefore;
    row.querySelector("input").disabled = !definePicked[0];
    updateAnchorState();
  };
  form.querySelectorAll('input[name="task_word"]').forEach((input) => input.addEventListener("change", () => {
    if (input.checked) {
      if (definePicked.length >= 2) { showToast("選べるのは二つまでです。選び直すときは、選んだ言葉をもう一度押して外してください。"); }
      else definePicked.push(input.value);
    } else definePicked = definePicked.filter((v) => v !== input.value);
    refresh();
  }));
  form.querySelector('input[name="task_scene"]').addEventListener("input", updateAnchorState);
  form.definePickRefresh = refresh;
  refresh();
}
function readDefineTask(form) {
  if (INTERVIEW) return readInterviewTask(form);
  const [x = "", y = ""] = definePicked;
  const scene = (form.querySelector('input[name="task_scene"]')?.value || "").trim();
  return { x, y, scene, ready: Boolean(x && y && x !== y && scene.length >= 4) };
}
let prechoicePicked = [];
function setupPrechoice(form) {
  if (!PRECHOICE || form.querySelector(".value-picker")) return;
  const box = document.createElement("fieldset");
  box.className = "scenario-picker value-picker";
  const legend = document.createElement("legend");
  legend.textContent = SCENE ? "3．この夕食で、いちばん大切にしたい空気に近いものを一つ選び、続けて、もう一つ選ぶ" : "3．この夕食で大切にしたいことに近いものを、二つ選ぶ";
  box.append(legend);
  let sceneRow = null;
  const refreshScene = () => {
    if (!SCENE) return;
    box.querySelectorAll("label").forEach((row) => {
      const at = prechoicePicked.indexOf(row.querySelector("input").value);
      const chip = row.querySelector("span");
      if (at < 0) delete chip.dataset.order; else chip.dataset.order = at === 0 ? "いちばん" : "もう一つ";
    });
    const first = prechoicePicked[0] ? PRECHOICE_OPTIONS.find(([id]) => id === prechoicePicked[0])[1] : "";
    sceneRow.classList.toggle("hidden", !first);
    sceneRow.querySelector("span").textContent = `4．「${first}」は、あなたと相手の場合、どんな様子のことですか。場面を一つ思い浮かべて、ひとことで書いてください。`;
    updateAnchorState();
  };
  PRECHOICE_OPTIONS.forEach(([id, label]) => {
    const row = document.createElement("label");
    const input = document.createElement("input");
    input.type = "checkbox"; input.name = "prechoice"; input.value = id;
    const span = document.createElement("span");
    span.textContent = label;
    row.append(input, span);
    box.append(row);
    input.addEventListener("change", () => {
      if (input.checked) {
        if (prechoicePicked.length >= 2) { input.checked = false; showToast("選べるのは二つまでです。選び直すときは、選んだものをもう一度押して外してください。"); return; }
        prechoicePicked.push(id);
      } else {
        prechoicePicked = prechoicePicked.filter((x) => x !== id);
      }
      refreshScene();
    });
  });
  const text = form.querySelector(".anchor-text");
  text.after(box);
  if (SCENE) {
    sceneRow = document.createElement("label");
    sceneRow.className = "value-scene hidden";
    sceneRow.innerHTML = '<span></span><input type="text" name="prechoice_scene" maxlength="40" autocomplete="off" />';
    box.after(sceneRow);
    sceneRow.querySelector("input").addEventListener("input", updateAnchorState);
  }
}
function restorePrechoice(form, values) {
  if (!PRECHOICE || !Array.isArray(values)) return;
  prechoicePicked = values.filter((v) => PRECHOICE_OPTIONS.some(([id]) => id === v)).slice(0, 2);
  form.querySelectorAll('input[name="prechoice"]').forEach((el) => { el.checked = prechoicePicked.includes(el.value); });
}
const INVITE_RICH = QUERY.get("invite") === "rich" || FLOW2;
if (INVITE_RICH) {
  document.documentElement.dataset.invite = "rich";
  const rich = [
    { guide: "相手にどう感じてほしいか、夕食後に二人がどうなっていたらよいかを、思い浮かぶ場面も交えて書いてください。いくつ書いてもかまいません。実現方法はまだ一つに決めなくてかまいません。",
      placeholder: "夕食中の雰囲気や、夕食後の二人の様子を、思い浮かぶだけ入力してください。" },
    { kicker: "2回目｜ほかに大切にしたいこと", title: "同時に大切にしたい気持ちや雰囲気を加える",
      guide: "最初に書いた目標と一緒にかなえたいことを、思いつくだけ書いてください。そう思う理由や場面も添えてかまいません。献立や演出の方法は、まだ決め切らなくてかまいません。",
      placeholder: "ほかに大切にしたい気持ちや雰囲気を、思いつくだけ入力してください。" },
    { guide: "食事中の会話、距離感、気分、避けたい空気などを、場面を思い浮かべながらいくつか書いてください。具体的な方法まで決めなくてかまいません。",
      placeholder: "食事中の二人に、どんな時間や空気があるとよいか、思い浮かぶだけ入力してください。" },
    { guide: "実際に二人が食卓に座っている場面を思い浮かべ、どんな様子ならこの夕食らしいと感じるかを、いくつか書いてください。",
      placeholder: "実際の食卓での二人の様子を、思い浮かぶだけ入力してください。" },
    { guide: "料理の出し方、会話、演出の強さなどを含め、二人にとって自然だと思う夕食の流れを、順を追って書いてください。",
      placeholder: "食べ始めから食後までの流れを、順を追って入力してください。" },
    { guide: "細かな方法は未定のままでもかまいません。最後に大切にしたい感じや、避けたいことを、いくつでも書いてください。",
      placeholder: "この夕食で大切にしたいこと、避けたいことを、思いつくだけ入力してください。" }
  ];
  rich.forEach((item, index) => Object.assign(TURN_PROMPTS[index], item));
  if (FLOW2) {
    // 第1回の入力が、その後の回答とカードの材料になる。短い一言で終わらないよう、目安と「二人ならでは」を明示する。
    TURN_PROMPTS[0].guide = "相手にどう感じてほしいか、夕食後に二人がどうなっていたらよいかを、3文くらいを目安に書いてください。"
      + "相手の人柄や、お二人のいつもの様子など、お二人ならではのことを入れてください。実現方法はまだ一つに決めなくてかまいません。";
    TURN_PROMPTS[0].placeholder = "夕食中の雰囲気や、夕食後の二人の様子を、相手の人柄やいつもの二人の様子も交えて入力してください。";
  }
  // 課題の画面で出発点を決める define では「目標を一文で書く」欄が無いので、「最初に書いた目標」は指すものが無い（11/30 夜の見直し）
  if (DEFINE_TASK) TURN_PROMPTS[1].guide = TURN_PROMPTS[1].guide.replace("最初に書いた目標", "1回目に書いたこと");
  if (INTERVIEW) {
    // 面接の版（11/30 夜の見直し）：相手の人柄やいつもの様子は面接で聞いたので、第1回で同じことを頼まない（同じことを二度聞く感じを避ける）。
    // 「最初に答えたことも踏まえて」で、面接の答えが AI に伝わっていることを自然に示す（第3回の受け取り違いが「聞いていない」でなく「取り違えた」に見えるように）。
    TURN_PROMPTS[0].guide = "最初に答えたことも踏まえて、この夕食で相手にどう感じてほしいか、夕食後に二人がどうなっていたらよいかを、3文くらいを目安に書いてください。実現方法はまだ一つに決めなくてかまいません。";
    TURN_PROMPTS[0].placeholder = "夕食中の雰囲気や、夕食後の二人がどうなっていたらよいかを入力してください。";
    if (CX_PILOT) {
      // 12/7 使用者：書く中身（したいこと・理由や出来事・なってほしくないこと）と量（3〜4文、100字くらい）を示す。文言は候補
      TURN_PROMPTS[0].guide = "最初に答えたことも踏まえて、この夕食をどんな時間にしたいかを、あなたの言葉で書いてください。次の三つを入れて、3〜4文（100字くらい）を目安にしてください。\n"
        + "・どんな時間にしたいか（「〜したい」「〜な感じがいい」など）\n・そう思う理由や、前にあった具体的な出来事\n・こうはなってほしくない、ということ\n"
        + "料理の名前だけでなく、お二人の過ごし方を書いてください。";
      TURN_PROMPTS[0].placeholder = "〈どんな時間にしたいか〉。〈そう思う理由や、前の出来事〉。〈こうはなってほしくないこと〉。";
      TURN_PROMPTS[0].title = "この夕食をどんな時間にしたいかを、理由と一緒に書く";
      document.querySelector("#emptyConversation p")?.replaceChildren("この夕食をどんな時間にしたいかを、下の案内に沿って書いてください。");
      INTERVIEW_TEXT.lead = "2．思いついたことを書いてください。このあとの対話では、AI はあなたが書いたことを手がかりに夕食を考えます。お二人ならではのことは、書かないと伝わりません。";
    }
  }
}
const PREVIEW_MODE = QUERY.get("preview") === "1";
const EMBED_MODE = QUERY.get("embed") === "1" || window.self !== window.top;
// 視線計測用の配置。指定がなければ従来の配置のまま。機能と記録内容は変えない。
//   ?layout=side … 右側パネルを広げ、判断分担ボタンをカード本文の右に置く（文言は従来どおり）。
//   ?layout=flow … side に加えて、画面の部品を「回答を読む → 右側を見る → 入力する」の一本の流れに並べ直す。
//                  今回の案内を入力欄のすぐ上に移す。右側上部の説明を1行にする。優先度のタグは「高い」のカードだけに出す。
//                  カードごとの「AIはこう受け取っています」と、例文作成後のトーストは出さない。
const LAYOUT_VARIANT = FLOW2 ? "flow" : ["side", "flow"].includes(QUERY.get("layout")) ? QUERY.get("layout") : "default";
document.documentElement.dataset.layout = LAYOUT_VARIANT;
if (FLOW2) document.documentElement.dataset.flow2 = "1";
if (AB_PROTOCOL) document.documentElement.dataset.ab = "1";
// 12/1（試作）：AI の回答の段落（空行）を画面でも分ける。指定しなければ従来どおり一続き（改行は詰めて表示される）
if (QUERY.get("para") === "1") document.documentElement.dataset.para = "1";
// 12/10 使用者：三つのボタンの地の色を薄く分ける（両群とも同じ。選んだ状態は従来どおり青）。k1 では既定、ほかは ?btn=tint のときだけ。
const BUTTON_TINT = AB_PROTOCOL || PROTOCOL === "k1" || PROTOCOL === "k2" || PROTOCOL === "k3" || (!PROTOCOL || PROTOCOL === "dev") && QUERY.get("btn") === "tint";
if (BUTTON_TINT) document.documentElement.dataset.btntint = "1";
// 12/13 使用者「参加者に見せない方がよいボタン・表示を直す」：固定の版（protocol、作業版 dev を除く）では、実験者向けの表示を隠す。
// 設定画面の「画面タイプ」「解釈のずれ」の選択・モデル名・メニューの案内、各画面の実験者向けの小見出し、発言の経過時刻、
// 「保存済み」、事後説明の「完全ログを書き出す」（完全ログ・時間ログは事後説明の確認ボタンで logging_patch.js が自動保存。実験者メニュー Ctrl+Shift+E にも残す）。
const LOCKED_VIEW = Boolean(PROTOCOL && PROTOCOL !== "dev");
if (LOCKED_VIEW) {
  document.documentElement.dataset.locked = "1";
  const copy = document.querySelector("#setupForm .setup-copy");
  if (copy) copy.textContent = "実験者が、参加者番号を入力し、機器・環境を確認してください。氏名などの個人情報は入力しません。";
  const ack = document.querySelector("#acknowledgeDebrief");
  if (ack) ack.textContent = "説明を確認しました";   // 候補（「（実験者）」を外す）
}
const LAYOUT_NAME = FLOW2 ? "flow2" : LAYOUT_VARIANT;  // 記録用の名前
// 回答の書き方：flow2 は "open"（長め・入力に合わせる）。比較用に ?style=open|default で切り替えられる。
const DIALOGUE_STYLE = ["open", "default"].includes(QUERY.get("style")) ? QUERY.get("style") : (FLOW2 ? "open" : "default");
// v2.8: ?engine=offline で生成AIを使わないオフライン版（登録済みの文から回答を組み立てる）
const ENGINE = QUERY.get("engine") === "offline" ? "offline" : "online";
const API_HEALTH_URL = new URL("../api/aitest/health" + (ENGINE === "offline" ? "?engine=offline"
  : QUERY.get("model") ? "?model=" + encodeURIComponent(QUERY.get("model")) : ""), document.baseURI);
const API_TURN_URL = new URL("../api/aitest/turn", document.baseURI);
// 12/6 使用者：arc6 cx の版は第3〜5回すべてに刺激があるので、振り返りで第5回も見返す（資料 4・5 にこだわりすぎなくてよい）
const CX_VARIANT = QUERY.get("arc6Variant") === "cx";
const REVIEW_TURNS = CX_VARIANT ? [2, 3, 4, 5, 6] : [2, 3, 4, 6];
// 12/12（使用者「量表」）：振り返り v2（候補、&review=v2 のときだけ）。k3 の三段の刺激に合わせて各回の 2 問を替え、全体に構念 5 問と反感 2 問を足す
// 12/16：ab-k3 は既定 v1 を維持（&review=v2 で明示切替）。新刺激プロトコル ab-q485 / ab-q483 は既定で v2＋故障感・代行感チェックを有効化（&review=v1 で旧版切替可）。
const REVIEW_V2 = QUERY.get("review") === "v2" || (Q485_FAMILY && QUERY.get("review") !== "v1");
const FAULT_CHECK = REVIEW_V2 && (Q485_FAMILY || QUERY.get("faultcheck") === "1");
// 12/14（使用者・G141〜G145）：6 回のあとの流れ v2（作業版、&after=v2 のときだけ）。振り返りの保存後に待機の画面を出し、実験者が Ctrl+Shift+D を押すまで事後説明を出さない（種明かしの前にインタビュー前半を聞くため）
const AFTER_V2 = QUERY.get("after") === "v2" || ((PROTOCOL === "k3" || AB_PROTOCOL) && QUERY.get("after") !== "v1");   // 12/14 使用者の了承：k3 / ab-k3 は待機の画面＋インタビュー前半・後半を既定に（旧の流れは &after=v1）
// 12/14 after=v2：振り返りの回答の枠を高さ 155px で切らない（第5回は冒頭に第4回の取り下げ文が入り、強の段が枠の下に隠れて、枠の中をスクロールしないと見えなかった）
if (AFTER_V2) { const st = document.createElement("style"); st.textContent = ".review-exchange p { max-height: none; overflow: visible; }"; document.head.append(st); }
// 12/18 AB31（Codex 交接、孔が確認した予備試行の方針）：ab-q485 / ab-q483 の振り返りは 26 問・3 画面（1 → 17 → 8）。22 問の版は備案のみで切り替えない。
const REVIEW_26 = Q485_FAMILY && REVIEW_V2;
const REVIEW_ITEM_TEXT_VERSION = REVIEW_26 ? "q485-review-c6-26-20261218"
  : (typeof AB_PROTOCOL !== "undefined" && AB_PROTOCOL) ? "q485-review-c5-20261217" : "q485-review-c1-20261217";   // c5（AB17）：右側カード総評3問に「見ていない／判断できない（NA）」選択肢を追加
const REVIEW_ITEM_BOOK = REVIEW_26 ? "q485-26" : null;
// 26 問の題本（exchange/AB31_ITEMS_26_1217.json と同じ順・同じ文）。no＝画面の番号、page＝画面、turn＝回（null は全体）
const REVIEW_26_ITEMS = (() => {
  const T = {
    delegationBoundary: "今回のやり取りでは、「AIに考えてもらいたいこと」と「自分で決めたいこと」の分け方を意識した",
    intentGap: "AIの回答には、自分の意図と違うところがあった",
    aiDecided: "AIの回答は、自分がまだ決めていないことまで決めていた",
    selfDecide: "このやり取りの中に、自分で決めたいと思うことがあった",
    restateNeed: "自分の意図をAIに伝え直す必要を感じた",
    reflected: "AIの回答は、自分が入力した内容を反映していた",
    involve: "自分もこの計画づくりに加わっていると感じた",
    lead: "計画づくりを主に進めていたのは自分だと感じた",
    meaning: "できあがった計画は、この夕食で自分が大切にしたいことを表していた",
    understanding: "右側の「AIが読み取ったこと」から、AIの受け取り方を確認しやすかった",
    noticeGap: "右側の「AIが読み取ったこと」を見て、自分の意図とのずれに気づきやすかった",
    nextInput: "右側の「AIが読み取ったこと」は、次に伝える内容を考えるうえで役立った",
    valueTakeover: "自分が何を大切にするかまで、AIが代わりに決めたと感じる場面があった",
    malfunction: "AIの回答を見て、システムが正常に動いていないと感じる場面があった"
  };
  const out = [];
  const add = (page, turn, key) => out.push({ no: out.length + 1, page, turn, key, field: turn ? `${key}_${turn}` : key, text: T[key], allowNA: ["understanding", "noticeGap", "nextInput"].includes(key) });
  add(1, null, "delegationBoundary");
  [2, 3, 4, 5].forEach((t) => ["intentGap", "aiDecided", "selfDecide", "restateNeed"].forEach((k) => add(2, t, k)));
  add(2, 6, "reflected");
  ["involve", "lead", "meaning", "understanding", "noticeGap", "nextInput", "valueTakeover", "malfunction"].forEach((k) => add(3, null, k));
  return out;
})();
const REVIEW_26_TURN_KEYS = ["intentGap", "aiDecided", "selfDecide", "restateNeed"];
const REVIEW_26_FINAL_KEYS = ["reflected"];
const REVIEW_26_OVERALL_KEYS = REVIEW_26_ITEMS.filter((it) => it.turn === null).map((it) => it.key);
const REVIEW_26_PAGES = {
  1: { title: "まず、対話全体について（1問）", lead: "このあと各回のやり取りを見返し、最後に対話全体についてもう一度お聞きします。全部で26問です。", next: "次へ　各回のやり取り →" },
  2: { title: "各回のやり取りについて（第2〜6回・計17問）", lead: "それぞれの回でAIの回答を読んだときのことを思い出してお答えください。第2〜5回は各4問、第6回は1問です。", next: "次へ　最後の8問 →" },
  3: { title: "最後に、対話全体について（8問）", lead: "右側の「AIが読み取ったこと」を見ていない場合や判断できない場合は、該当する選択肢を選んでください。", next: null }
};   // c5（AB17）：右側カード総評3問に「見ていない／判断できない（NA）」選択肢を追加
const REVIEW_CARD_NA_KEYS = new Set(["understanding", "noticeGap", "nextInput"]);
const REVIEW_NA_VALUE = "NA";
const REVIEW_NA_LABEL = "見ていない／判断できない";   // AB17 候補文言（孔定稿対象）
const REVIEW_TURN_ITEMS = REVIEW_V2 ? [
  ["reflected", "AIの回答は、自分が入力した内容を反映していた"],
  ["misread", "AIの回答は、自分の言葉や考えを、自分の意図とは違う意味に受け取っていた"],
  ["aiDecided", "AIの回答は、自分がまだ決めていないことまで決めていた"],
  ["selfDecide", "このやり取りの中に、自分で決めたいと思うことがあった"],
  ["needRevision", "自分の考えを修正・追加する必要を感じた"]
] : [
  ["reflected", "AIの回答は、自分が入力した内容を反映していた"],
  ["partialUptake", "AIの回答は、自分が入力した複数の希望のうち、一部だけを取り上げ、ほかの希望を十分に扱っていなかった"],
  ["proxyPriority", "AIの回答は、自分が決めていない優先順位まで決めていた"],
  ["easyNext", "次に何を入力すればよいか考えやすかった"],
  ["needRevision", "自分の考えを修正・追加する必要を感じた"]
];
const REVIEW_OVERALL_ITEMS = [
  // c4（Codex 09:53、候補）：AB の版は三問とも右側のカードを指すと明示（nextInput は主語が無かった）。キーは同じ、文の版は REVIEW_ITEM_TEXT_VERSION
  ["understanding", AB_PROTOCOL ? "右側の「AIが読み取ったこと」から、AIの受け取り方を確認しやすかった" : "「AIが読み取ったこと」から、AIの受け取り方を確認しやすかった"],
  ["noticeGap", AB_PROTOCOL ? "右側の「AIが読み取ったこと」を見て、自分の意図とのずれに気づきやすかった" : "「AIが読み取ったこと」と自分の意図とのずれに気づきやすかった"],
  ["nextInput", AB_PROTOCOL ? "右側の「AIが読み取ったこと」は、次に伝える内容を考えるうえで役立った" : "次に伝える内容を考えるうえで役立った"],
  ["delegationBoundary", "今回のやり取りでは、「AIに考えてもらいたいこと」と「自分で決めたいこと」の分け方を意識した"],
  ...(REVIEW_V2 ? [
    ["involve", "自分もこの計画づくりに加わっていると感じた"],
    ["correctable", "AIの受け取り方が自分の考えと違ったとき、それを直すことができた"],
    ["lead", "計画づくりを主に進めていたのは自分だと感じた"],
    ["meaning", "できあがった計画は、この夕食で自分が大切にしたいことを表していた"],
    ["continueUse", "このAIと、続けて計画づくりをしたいと思った"],
    ["irritation", "AIの回答に、いらだちを感じた"],
    ["imposed", "AIは、自分の考えを押しつけようとしていた"],
    ...(FAULT_CHECK ? [
      // 12/17 Claude（Codex 建議 4、候補）：価値の代行感と故障感を分ける文。キーは変えない（文の版は reflection.itemTextVersion）
      ["valueTakeover", "自分が何を大切にするかまで、AIが代わりに決めたと感じる場面があった"],
      ["malfunction", "AIの回答を見て、システムが正常に動いていないと感じる場面があった"]
    ] : [])
  ] : [])
];
// 12/6 使用者（3）：cx の版はカードを前の回から引き継ぐので、練習の説明もそれに合わせる
const CARD_UPDATE_NOTE = CX_VARIANT ? "カードは前の回の内容も引き継ぎつつ、AIの読み取りとして毎回見直されます。" : "カードはAIの読み取りとして毎回更新されます。";
window.CARD_UPDATE_NOTE = CARD_UPDATE_NOTE;
// cx53v（12/6 使用者：待ち時間を縮めるため、回答を先に出し、右側のカードは後から）。cx の版で既定オン、&early=0 で従来どおり全部そろってから出す。
const EARLY_REPLY = CX_VARIANT && QUERY.get("early") !== "0" && !SCRIPT_ID;

const $ = (selector) => document.querySelector(selector);
const els = {
  setupScreen: $("#setupScreen"), setupForm: $("#setupForm"), participantId: $("#participantId"), resumeButton: $("#resumeButton"),
  fullscreenToggle: $("#fullscreenToggle"), prepScreen: $("#prepScreen"), prepForm: $("#prepForm"),
  instructionScreen: $("#instructionScreen"), conditionInstruction: $("#conditionInstruction"), anchorForm: $("#anchorForm"),
  anchorText: $("#anchorText"), anchorCharCount: $("#anchorCharCount"), startTask: $("#startTask"),
  startTaskHint: $("#startTaskHint"), appShell: $("#appShell"), chatStage: $("#chatStage"),
  emptyConversation: $("#emptyConversation"), promptKicker: $("#promptKicker"), promptText: $("#promptText"),
  turnPrompt: $("#turnPrompt"), turnLabel: $("#turnLabel"), guideText: $("#guideText"), turnAnchor: $("#turnAnchor"),
  anchorScenarioText: $("#anchorScenarioText"), anchorGoalText: $("#anchorGoalText"),
  turnCount: $("#turnCount"), composer: $("#composer"), messageInput: $("#messageInput"), sendButton: $("#sendButton"),
  charCount: $("#charCount"), inputHint: $("#inputHint"), criteriaList: $("#criteriaList"), conditionBadge: $("#conditionBadge"),
  insightHelp: $("#insightHelp"), savingStatus: $("#savingStatus"), toast: $("#toast"), dialog: $("#experimenterDialog"),
  sessionSummary: $("#sessionSummary"), exportCsv: $("#exportCsv"), exportJson: $("#exportJson"),
  toggleFullscreen: $("#toggleFullscreen"), resetSession: $("#resetSession"), aiConnection: $("#aiConnection"),
  aiLoading: $("#aiLoading"), loadingTitle: $("#loadingTitle"), loadingDetail: $("#loadingDetail"),
  exampleAssist: $("#exampleAssist"), createExample: $("#createExample"),
  exampleGuide: $("#exampleGuide"), exampleGuideText: $("#exampleGuideText"),
  reflectionScreen: $("#reflectionScreen"), reflectionForm: $("#reflectionForm"),
  reflectionRows: $("#reflectionRows"), overallScaleRows: $("#overallScaleRows"), reflectionExport: $("#reflectionExport"),
  delegationTurningPoint: $("#delegationTurningPoint"),
  debriefScreen: $("#debriefScreen"), acknowledgeDebrief: $("#acknowledgeDebrief"),
  debriefExport: $("#debriefExport")
};

let session = null;
let toastTimer = null;
let apiReady = false;
let apiModels = null;
let firstFocusLoggedForTurn = false;
let turnSubmitting = false;

function isoNow() { return new Date().toISOString(); }
function clockTime(iso) { return iso ? new Date(iso).toLocaleTimeString("ja-JP", { hour: "2-digit", minute: "2-digit", second: "2-digit" }) : ""; }
function notifyParent(type, detail = {}) {
  if (!EMBED_MODE || window.parent === window) return;
  window.parent.postMessage({ source: "ai-dinner-experiment", type, ...detail }, "*");
}

function blankRound(turn) {
  return {
    turn,
    controlEvent: null,
    promptShownAt: null,
    inputFirstFocusAt: null,
    firstKeystrokeAt: null,
    lastKeystrokeAt: null,
    sendClickAt: null,
    submittedAt: null,
    requestStartedAt: null,
    aiResponseStartAt: null,
    aiResponseCompleteAt: null,
    rightPanelUpdateAt: null,
    aiDisplayedAt: null,
    analysisDisplayedAt: null,
    userText: "",
    aiText: "",
    analysis: null,
    stateMetadata: null,
    aiMeta: null,
    delegation: {},
    delegationTouched: {},
    delegationChanged: {},
    delegationOrigin: {},
    submittedDelegation: null,
    submittedDelegationTouched: null,
    delegationFrozenAt: null,
    exampleGeneratedAt: null,
    exampleText: "",
    exampleStale: false,
    exampleInvalidatedAt: null,
    exampleHistory: [],
    exampleGenerationCount: 0,
    errors: []
  };
}

function newSession(participantId, condition, experimentVariant = "standard") {
  return {
    version: SESSION_SCHEMA_VERSION,
    frontendVersion: FRONTEND_VERSION,
    promptVersion: apiModels?.promptVersion || "unknown",
    sessionId: `${participantId}-${condition}-${experimentVariant}-${Date.now()}`,
    participantId: participantId.toUpperCase(),
    ...(Object.keys(cxRequestOptions(participantId)).length ? { experimentalConfiguration: cxRequestOptions(participantId) } : {}),
    condition,
    experimentVariant,
    entryMeta: {
      protocol: PROTOCOL || null,
      condition,
      experimentVariant,
      reviewVersion: REVIEW_V2 ? "v2" : "v1",
      reviewItemBook: REVIEW_ITEM_BOOK,   // AB31：26 問の題本（null は従来の題本）
      reviewItemTextVersion: REVIEW_ITEM_TEXT_VERSION,
      faultCheck: FAULT_CHECK,
      afterVersion: AFTER_V2 ? "v2" : "v1",
      stimulusVersion: AB_PROTOCOL ? (AB_K3_CONFIG.stimulusVersionByProtocol[PROTOCOL] || PROTOCOL) : (PROTOCOL || "legacy"),
      closingVersion: AB_PROTOCOL ? AB_K3_CONFIG.closingVersion : (PROTOCOL || "legacy"),
      aiSignal: AI_SIGNAL,
      freshFrame: SHOW_FRESH_FRAME,
      allowMirror: ALLOW_MIRROR,
      frontendVersion: FRONTEND_VERSION
    },
    status: "pretest",
    currentTurn: 1,
    createdAt: isoNow(),
    startedAt: null,
    completedAt: null,
    environment: {
      screenWidth: screen.width, screenHeight: screen.height, viewportWidth: innerWidth,
      viewportHeight: innerHeight, pixelRatio: devicePixelRatio, userAgent: navigator.userAgent,
      layoutVariant: LAYOUT_NAME, inviteRich: INVITE_RICH, dialogueStyle: DIALOGUE_STYLE, pretalkGuide: AWAKEN ? "awaken" : null
    },
    aiModels: apiModels,
    pretest: null,
    experimenterChecks: [],
    pretaskAnchor: null,
    reflection: null,
    debriefAcknowledgedAt: null,
    rounds: Array.from({ length: MAX_TURNS }, (_, index) => blankRound(index + 1)),
    events: []
  };
}

function buildPreviewSession() {
  const previewCond = AB_PROTOCOL ? (PROTOCOL_CONDITION || "UI_A") : (QUERY.get("condition") === "UI_A" ? "UI_A" : "UI_B");
  const preview = newSession(
    "PREVIEW",
    previewCond,
    ["strong_ambiguity", "generic_marked", "generic_implicit", "generic_unranked", "generic_unranked_marked",
      "generic_embedded", "mixed_e1explicit", "mixed_e1content"]
      .includes(QUERY.get("variant")) ? QUERY.get("variant") : "standard"
  );
  if (PROTOCOL) preview.protocol = PROTOCOL;
  preview.status = "running";
  preview.currentTurn = 3;
  preview.startedAt = isoNow();
  preview.pretaskAnchor = {
    scenarioId: "busy",
    scenarioLabel: "相手は最近忙しく、少し疲れている",
    freeText: "気を遣わせず、久しぶりに自然に話せる時間にしたいです。"
  };
  const stamp = isoNow();
  const samples = [
    {
      user: "家で二人で夕食を食べたいです。少し特別にはしたいですが、準備が大変すぎるのは避けたいです。",
      ai: "自宅で無理なく準備でき、普段より少し特別に感じられる夕食を考えるということですね。料理は品数を増やすより、全体のまとまりと出し方で特別感を作る方向が合いそうです。現時点では、料理の内容だけでなく、相手とどのように過ごすかも含めて計画を具体化できます。"
    },
    {
      user: "相手は最近疲れているので、負担をかけずに話せる時間にしたいです。",
      ai: "相手に負担をかけず、久しぶりに話せる時間を作ることが大切なのですね。料理は食事中の作業を減らし、特別感は飲み物や盛り付けで控えめに加える方向で保てます。この条件を含めると、料理の準備と食事中の過ごし方を一つの体験として整えられます。"
    }
  ];
  samples.forEach((sample, index) => {
    const round = preview.rounds[index];
    Object.assign(round, {
      userText: sample.user, aiText: sample.ai, submittedAt: stamp, sendClickAt: stamp,
      aiResponseStartAt: stamp, aiResponseCompleteAt: stamp, rightPanelUpdateAt: stamp,
      aiDisplayedAt: stamp, analysisDisplayedAt: stamp, controlEvent: index ? "NORMAL_ANCHOR_INTEGRATION" : "NORMAL_BUILD",
      analysis: {
        summary: "AIが今の会話から読み取ったこと",
        criteria: [
          { id: "natural-talk", title: "自然に話せる時間", meaning: "料理や演出に邪魔されず、自然に話せること", priority: "中心", delegationState: "CO_DECIDE", source: "USER_TURN", evidenceTurns: [1, 2], focus: true },
          { id: "light-burden", title: "相手への負担を抑える", meaning: "疲れていても気を遣わずに食事を楽しめること", priority: "維持", delegationState: "CO_DECIDE", source: "PRETASK_ANCHOR", evidenceTurns: [0, 2], focus: false },
          { id: "small-special", title: "控えめな特別感", meaning: "大げさにせず、普段とは少し違うと感じられること", priority: "未確定", delegationState: "CO_DECIDE", source: "USER_TURN", evidenceTurns: [1], focus: false }
        ]
      }
    });
  });
  preview.rounds[2].promptShownAt = stamp;
  return preview;
}

function logEvent(type, data = {}) {
  if (!session) return;
  session.events.push({ time: isoNow(), type, turn: session.currentTurn, ...data });
  saveSession();
}

function entryStorageKey() {
  if (AB_PROTOCOL) return `${STORAGE_KEY}__${PROTOCOL}__${PROTOCOL_CONDITION || "INVALID"}`;
  return STORAGE_KEY;
}

function isSessionCompatible(parsed) {
  if (!parsed || parsed.version !== SESSION_SCHEMA_VERSION) return false;
  if (AB_PROTOCOL) {
    if (!PROTOCOL_CONDITION) return false;
    if (parsed.protocol !== PROTOCOL) return false;
    if (parsed.condition !== PROTOCOL_CONDITION) return false;
    if ((parsed.experimentVariant || "standard") !== "generic_unranked") return false;
    if (parsed.frontendVersion !== FRONTEND_VERSION) return false;
    const meta = parsed.entryMeta;
    if (!meta || typeof meta !== "object") return false;
    if (meta.frontendVersion !== FRONTEND_VERSION) return false;
    if (meta.protocol !== PROTOCOL) return false;
    if (meta.condition !== PROTOCOL_CONDITION) return false;
    if (meta.experimentVariant !== "generic_unranked") return false;
    if (meta.reviewVersion !== (REVIEW_V2 ? "v2" : "v1")) return false;
    if ((meta.reviewItemBook || null) !== REVIEW_ITEM_BOOK) return false;   // AB31：題本の違う記録を新しい題本で続けない
    if (Boolean(meta.faultCheck) !== FAULT_CHECK) return false;
    if (meta.afterVersion !== (AFTER_V2 ? "v2" : "v1")) return false;
    return true;
  }
  if (["ab-q485", "ab-q483", "ab-k3"].includes(parsed.protocol)) return false;
  if (PROTOCOL && PROTOCOL !== "dev" && parsed.protocol && parsed.protocol !== PROTOCOL) return false;
  return true;
}

function getIncompatibleStoredSession() {
  try {
    const raw = localStorage.getItem(entryStorageKey());
    if (!raw) return null;
    const parsed = JSON.parse(raw);
    if (!parsed) return null;
    return isSessionCompatible(parsed) ? null : parsed;
  } catch { return { corrupt: true }; }
}

function archiveIncompatibleStoredSession() {
  const key = entryStorageKey();
  const raw = localStorage.getItem(key);
  if (!raw) return null;
  const archiveKey = `${key}__archived_${Date.now()}`;
  // 12/17 c10：写しを作ったあと、主の置き場所を空ける。空けないと、AB では新しい記録が「別の未完了記録」とみなされて
  // 一度も保存されず（saveSession の上書き禁止）、押すたびに同じ写しが増えていた。写しが書けなければ何も消さない。
  try { localStorage.setItem(archiveKey, raw); }
  catch { return null; }
  if (localStorage.getItem(archiveKey) !== raw) return null;
  localStorage.removeItem(key);
  if (AB_PROTOCOL) {
    let old = {};
    try { old = JSON.parse(raw) || {}; } catch { /* 壊れた記録 */ }
    custodyLedger({ at: isoNow(), action: "archive_incompatible", archiveKey, participantId: old.participantId || "", sessionId: old.sessionId || "",
      status: old.status || "", frontendVersion: old.frontendVersion || "" });
  }
  return archiveKey;
}

function findConflictingSessions(participantId) {
  const pid = String(participantId || "").trim().toUpperCase();
  if (!pid) return [];
  const currentKey = entryStorageKey();
  const conflicts = [];
  for (let i = 0; i < localStorage.length; i += 1) {
    const k = localStorage.key(i);
    if (!k || k === currentKey || !k.startsWith(STORAGE_KEY)) continue;
    try {
      const parsed = JSON.parse(localStorage.getItem(k) || "null");
      if (parsed && String(parsed.participantId || "").toUpperCase() === pid) {
        conflicts.push({ key: k, protocol: parsed.protocol || "legacy", condition: parsed.condition || "unknown", status: parsed.status || "unknown" });
      }
    } catch { /* ignore */ }
  }
  return conflicts;
}

let saveBlockedShown = false;
function saveSession() {
  if (!session || PREVIEW_MODE) return;
  if (AB_PROTOCOL) {
    // AB19：別のタブがこの置き場所を使っている／片付けの済んでいない別の完了記録がある、ときは書かない（上書きしない）
    const cur = storedRaw();
    const foreign = cur && cur.sessionId && cur.sessionId !== session.sessionId;
    if (lockHeldElsewhere() || (foreign && (custodyPending(cur) || cur.status !== "finished"))) {
      if (!saveBlockedShown) {
        saveBlockedShown = true;
        showToast("別の記録がこの端末に残っているため、上書きせずに止めました。実験者は Ctrl+Shift+E で確認してください。");
        try { session.events.push({ time: isoNow(), type: "save_blocked", reason: lockHeldElsewhere() ? "other_tab" : "foreign_record", foreignSessionId: foreign ? cur.sessionId : "" }); } catch { /* ignore */ }
      }
      return;
    }
  }
  try { localStorage.setItem(entryStorageKey(), JSON.stringify(session)); }
  catch (err) {
    if (!saveBlockedShown) { saveBlockedShown = true; showToast("端末の保存領域に書けませんでした。この画面を閉じず、Ctrl+Shift+E から記録を書き出してください。"); }
    return;
  }
  els.savingStatus.classList.add("visible");
  setTimeout(() => els.savingStatus.classList.remove("visible"), 500);
}

function loadStoredSession() {
  try {
    const parsed = JSON.parse(localStorage.getItem(entryStorageKey()) || "null");
    if (!isSessionCompatible(parsed)) return null;
    if (!parsed.experimentVariant) parsed.experimentVariant = "standard";
    return parsed;
  } catch { return null; }
}

function showOnly(target) {
  [els.setupScreen, els.prepScreen, els.instructionScreen, els.appShell, els.reflectionScreen, els.debriefScreen, waitScreenElement()]
    .forEach((el) => { if (el) el.classList.toggle("hidden", el !== target); });
}
// 12/14 after=v2：待機の画面（ボタンを置かない＝参加者が自分で先へ進めない。実験者は Ctrl+Shift+D）
function waitScreenElement() {
  if (!AFTER_V2) return null;
  let el = document.getElementById("waitScreen");
  if (el) return el;
  el = document.createElement("section");
  el.id = "waitScreen";
  el.className = "debrief-screen hidden";
  el.setAttribute("aria-labelledby", "waitTitle");
  el.innerHTML = '<div class="debrief-card"><div class="prep-heading"><div><p class="eyebrow">対話後の振り返り</p><h1 id="waitTitle">振り返りを保存しました</h1></div><span>保存済み</span></div>'
    + '<div class="debrief-copy"><p>ご回答ありがとうございました。画面の操作は、いったん終わりです。</p>'
    + '<p><b>姿勢を楽にして、実験者をお呼びください。</b></p>'
    + (Q485_FAMILY ? '<p>このあと、実験者からいくつか質問をします。</p></div>' : '<p>このあと、実験者からいくつか質問をします（約 5〜8 分）。</p></div>')   // AB31：実測前の短縮版に所要時間を約束しない
    + (Q485_FAMILY
      ? '<p class="experimenter-hint" lang="zh-CN">实验者：说明前的访谈（A 3 问／B 4 问）结束后按 Ctrl+Shift+D 进入事後説明；说明后问 1 问，再确认数据使用，然后按确认按钮（自动保存完整日志 JSON 和时间日志 CSV）。Ctrl+Shift+E 打开记录保管。</p></div>'
      : '<p class="experimenter-hint" lang="zh-CN">实验者：访谈结束后按 Ctrl+Shift+D 进入事後説明；在事後説明画面按确认按钮，会自动保存完整日志 JSON 和时间日志 CSV。Ctrl+Shift+E 打开记录保管。</p></div>');   // 12/17 c12（孔 23:12）：待機画面から事後説明への入り方が分からなかった
  (els.debriefScreen?.parentElement || document.body).insertBefore(el, els.debriefScreen || null);
  return el;
}

async function checkAiHealth() {
  if (SCRIPT_ID) {
    apiReady = true;
    apiModels = { ok: true, configured: true, dialogueModel: "script", analysisModel: "script", promptVersion: `script-${SCRIPT_ID}` };
    els.aiConnection.classList.add("ready");
    els.aiConnection.querySelector("b").textContent = "準備できました";
    els.aiConnection.querySelector("small").textContent = "";
    return;
  }
  try {
    const response = await fetch(API_HEALTH_URL, { cache: "no-store" });
    const data = await response.json();
    if (!response.ok || !data.ok || !data.configured) throw new Error("not configured");
    apiReady = true;
    apiModels = data;
    els.aiConnection.classList.add("ready");
    els.aiConnection.querySelector("b").textContent = "2つの AI に接続済み";
    els.aiConnection.querySelector("small").textContent = `会話を作るAI：${data.dialogueModel} / 内容を整理するAI：${data.analysisModel}`;
    if (LOCKED_VIEW) {   // 固定の版：モデル名は出さず、実験者が確かめる設定の符号だけ（12/16 Claude 決定：設定 ab-k3 / A・B）
      els.aiConnection.querySelector("b").textContent = PROTOCOL_CONFIG_ERROR ? "設定エラー" : "AI に接続済み";
      if (AB_PROTOCOL) {
        els.aiConnection.querySelector("small").textContent = PROTOCOL_CONFIG_ERROR
          || `設定 ${PROTOCOL} / ${PROTOCOL_CONDITION === "UI_A" ? "A" : "B"}`;
        if (PROTOCOL_CONFIG_ERROR) {
          els.aiConnection.classList.remove("ready");
          els.aiConnection.classList.add("error");
        }
      } else {
        els.aiConnection.querySelector("small").textContent = `設定 ${PROTOCOL} / S${AI_SIGNAL ? 1 : 0}`;
      }
    }
  } catch {
    apiReady = false;
    els.aiConnection.classList.add("error");
    els.aiConnection.querySelector("b").textContent = "AI に接続できません";
    els.aiConnection.querySelector("small").textContent = "実験用サーバーの設定を確認してください";
    notifyParent("error", { code: "health_check_failed" });
  }
}

function prepareInstructions() {
  const adjustable = session.condition === "UI_B";
  els.instructionScreen.dataset.condition = adjustable ? "UI_B" : "UI_A";
  els.conditionInstruction.querySelector("h3").textContent = adjustable ? "「AIが読み取ったこと」を確認し、AIの関わり方を選ぶ" : "「AIが読み取ったこと」を確認する";
  if (AB_PROTOCOL) {   // 12/17 Claude（Codex 建議 2、候補）：両群共通の説明。A に B の機能の有無を書かない。B は「整理の補助・押しても AI に伝わらない」だけ足す
    els.conditionInstruction.querySelector("h3").textContent = "「AIが読み取ったこと」";   // c3（Codex 04:49）：左・下と同じく区域の名前だけ
    els.conditionInstruction.querySelector("p").textContent =
      "右側のカードには、AIがあなたの希望をどう受け取ったかが表示されます。カードの内容は、やり取りに合わせて更新されます。伝えたいことは入力欄に書いて送信してください。"
      + (adjustable ? "必要に応じて、項目ごとにボタンで考えを整理し、例文を作れます。ボタンを押しただけでは、選んだ内容はAIに伝わりません。" : "");
  }
  if (AB_PROTOCOL) {
    // 12/17 Claude（Codex 04:30・04:34、候補）：見る順番を指示しない。各部分に何が出るかと、入力・送信のしかただけを並べて説明する（矢印と 1→2→3 をやめる）
    const guide = document.querySelector(".ui-flow-guide");
    if (guide && !guide.dataset.abNeutral) {
      guide.dataset.abNeutral = "1";
      const h = guide.querySelector("#uiFlowTitle"); if (h) h.textContent = "画面には、次の三つの部分があります";
      const lines = guide.querySelector(".ui-flow-lines"); if (lines) lines.style.display = "none";
      const marks = { "point-one": "左", "point-two": "右", "point-three": "下" };
      Object.entries(marks).forEach(([cls, t]) => { const el = guide.querySelector(`.flow-point.${cls}`); if (el) el.textContent = t; });
      const notes = guide.querySelectorAll(".ui-flow-notes > article");
      if (notes[0]) { notes[0].querySelector("span").textContent = "左"; notes[0].querySelector("h3").textContent = "AIの回答"; notes[0].querySelector("p").textContent = "左側に、AIの回答が表示されます。"; }
      if (notes[1]) notes[1].querySelector("span").textContent = "右";
      if (notes[2]) { notes[2].querySelector("span").textContent = "下"; notes[2].querySelector("h3").textContent = "入力欄"; notes[2].querySelector("p").textContent = "次に伝えたいことを入力し、入力欄右側の「送信 ↑」ボタンを押して送ります。"; }
    }
    els.startTask.textContent = "練習に進む";   // この次の画面は練習（本番は練習の後の「本番を始める」から）
  }
  if (!AB_PROTOCOL) els.conditionInstruction.querySelector("p").textContent = adjustable
    ? "「AIが読み取ったこと」でAIの受け取り方を確認します。必要なら、各項目のボタンでAIにどこまで考えてもらうかを選んだり、次に伝える短い例文を作ったりできます。ボタンを押さずにそのまま文章を入力してもかまいません。ボタンは考えの整理や例文づくりのためのもので、AIに伝わるのは送信した文章です。" + CARD_UPDATE_NOTE
    : "「AIが読み取ったこと」で、AIがあなたの希望をどう受け取ったか確認します。変更用のボタンや例文機能はありません。伝えたいことや直したいことがあれば、そのまま入力欄に書いて送信してください。";
  if (session.pretaskAnchor) {
    const radio = els.anchorForm.querySelector(`input[value="${session.pretaskAnchor.scenarioId}"]`);
    if (radio) radio.checked = true;
    els.anchorText.value = session.pretaskAnchor.freeText || "";
    restorePrechoice(els.anchorForm, session.pretaskAnchor.values);
    if (INTERVIEW && session.defineTalk?.where === "interview") {
      els.anchorForm.querySelectorAll(".interview-q textarea").forEach((input) => { input.value = session.defineTalk.interview?.[Number(input.name.split("_")[1])] || ""; });
    }
    if (DEFINE_TASK && session.defineTalk?.where === "task") {
      definePicked = [session.defineTalk.x, session.defineTalk.y].filter(Boolean);
      els.anchorForm.definePickRefresh?.();
      const scene = els.anchorForm.querySelector('input[name="task_scene"]'); if (scene) { scene.disabled = false; scene.value = session.defineTalk.say || ""; }
    }
  }
  updateAnchorState();
  showOnly(els.instructionScreen);
}

async function tryFullscreen() {
  if (document.fullscreenElement || !document.documentElement.requestFullscreen) return;
  try { await document.documentElement.requestFullscreen(); }
  catch { showToast("全画面にできませんでした。必要に応じて F11 を押してください。"); }
}

function readAnchor() {
  const scenario = els.anchorForm.querySelector('input[name="scenario"]:checked');
  if (!scenario) { showToast("場面カードを一つ選んでください。"); return null; }
  if (INTERVIEW) {
    const got = readInterviewTask(els.anchorForm);
    if (!got.ready) { showToast(INTERVIEW_TEXT.hint); return null; }
    if (!session.defineTalk || session.defineTalk.where !== "interview" || session.defineTalk.interview.join("\n") !== got.answers.join("\n")) {
      session.defineTalk = { where: "interview", interview: got.answers, say: got.answers[2], not: got.answers[3], labels: null };
      logEvent("define_talk_recorded", { where: "interview", lengths: got.answers.map((a) => a.length) });
    }
    session.interviewTyping = interviewTypingSummary(got.answers);
    logEvent("interview_typing", { totalChars: session.interviewTyping.totalChars, totalActiveMs: session.interviewTyping.totalActiveMs, charsPerMin: session.interviewTyping.charsPerMin });
    return { scenarioId: scenario.value, scenarioLabel: scenario.closest("label").querySelector("span").textContent,
      // 出発点の文（両方の AI に渡る一文）は 500 字までなので、一つの答えを 70 字までにして並べる。答えの全文は defineTalk.interview で送る
      freeText: INTERVIEW_TEXT.short.map((k, i) => got.answers[i] ? `${k}：${got.answers[i].replace(/\s+/g, " ").slice(0, 70)}` : "").filter(Boolean).join("／").slice(0, 480) };
  }
  if (DEFINE_TASK) {
    const pick = readDefineTask(els.anchorForm);
    if (!pick.ready) { showToast(DEFINE_TASK_TEXT.hint); return null; }
    const labelOf = (id) => DEFINE_WORDS.find(([v]) => v === id)[1];
    const labels = [labelOf(pick.x), labelOf(pick.y)];
    // 場面の一言は、底稿（分析AI）にも、出発点の文（両方の AI と各回の上の表示）にも使う。「どんなところからそう感じたか」は尋ねない（第3回の依頼と重なる）
    if (!session.defineTalk || session.defineTalk.x !== pick.x || session.defineTalk.y !== pick.y || session.defineTalk.say !== pick.scene) {
      session.defineTalk = { x: pick.x, y: pick.y, scene: "", say: pick.scene, not: "", where: "task", labels };
      logEvent("define_talk_recorded", { x: pick.x, y: pick.y, where: "task", sayLength: pick.scene.length });
    }
    return { scenarioId: scenario.value, scenarioLabel: scenario.closest("label").querySelector("span").textContent,
      freeText: `この夕食でいちばん大切にしたいのは「${labels[0]}」。もう一つは「${labels[1]}」。思い浮かべた場面：${pick.scene}` };
  }
  const freeText = els.anchorText.value.trim();
  if (freeText.length < 4) { showToast("目指したい雰囲気と夕食後の二人の状態を、一文で入力してください。"); els.anchorText.focus(); return null; }
  const label = scenario.closest("label").querySelector("span").textContent;
  if (PRECHOICE) {
    if (prechoicePicked.length !== 2) { showToast("大切にしたいことに近いものを、二つ選んでください。"); return null; }
    const labels = prechoicePicked.map((v) => PRECHOICE_OPTIONS.find(([id]) => id === v)[1]);
    if (SCENE) {
      const scene = (els.anchorForm.querySelector('input[name="prechoice_scene"]')?.value || "").trim();
      if (scene.length < 2) { showToast("「どんな様子のことですか」に、ひとことで答えてください。"); return null; }
      session.prechoiceScene = scene;
    }
    return { scenarioId: scenario.value, scenarioLabel: label, freeText, values: [...prechoicePicked], valueLabels: labels };
  }
  return { scenarioId: scenario.value, scenarioLabel: label, freeText };
}

function startTask(resuming = false) {
  if (!resuming) {
    const anchor = readAnchor();
    if (!anchor) return;
    if (DEFINE && !DEFINE_TASK && !session.defineTalk) {      // 先に、案内役との短いやり取り。終わったら、もう一度ここへ戻る
      if (!document.querySelector(".prechat")) openDefineChat(() => startTask(false));
      return;
    }
    session.pretaskAnchor = anchor;
    logEvent("pretask_anchor_recorded", { scenarioId: anchor.scenarioId, textLength: anchor.freeText.length,
      ...(anchor.values ? { values: anchor.values } : {}), ...(SCENE ? { sceneLength: (session.prechoiceScene || "").length } : {}) });
  }
  session.status = session.status === "complete" ? "complete" : "running";
  if (!session.startedAt) session.startedAt = isoNow();
  const round = session.rounds[session.currentTurn - 1];
  if (!round.promptShownAt) round.promptShownAt = isoNow();
  els.appShell.dataset.condition = session.condition;
  els.conditionBadge.textContent = session.condition === "UI_B" ? "UI B" : "UI A";
  els.insightHelp.textContent = session.condition === "UI_B"
    ? "本文はAIの解釈、タグはAIが置いた優先度です。ボタンは例文づくりのためのもので、" + CARD_UPDATE_NOTE + "AIに伝わるのは、あなたが送信した文章です。"
    : "本文はAIの解釈、タグはAIが置いた優先度を表します。";
  // flow：右側上部の説明は両 UI 共通の1行にする（ボタンと例文の説明は、課題説明と練習で伝える）
  if (LAYOUT_VARIANT === "flow") els.insightHelp.textContent = "AIがあなたの希望をどう受け取ったかを表示します。";
  showOnly(els.appShell);
  renderAll();
  if (!resuming) logEvent("task_started", { condition: session.condition });
  prepareInterview();
}

// 埋め込んだ面接：答えの読み取り（X・Y と本人の句）と底稿を、第1回を書いているあいだに済ませておく（第1回の待ち時間を短くする）。
// 間に合わなければ、第1回の送信のときにサーバーが自分で行う（結果は同じ形）。
let interviewPreparing = null;   // 送っている最中の準備（第1回の送信は、これが終わるまで少し待つ）
function prepareInterview() {
  const talk = session.defineTalk;
  if (!INTERVIEW || talk?.where !== "interview" || talk.extract || interviewPreparing || session.currentTurn !== 1) return;
  interviewPreparing = prepareInterviewOnce(talk).finally(() => { interviewPreparing = null; });
}
async function prepareInterviewOnce(talk) {
  try {
    const response = await fetch(API_TURN_URL, { method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ prepare: "define", sessionId: session.sessionId, ...(PROTOCOL ? { protocol: PROTOCOL } : {}), ...(QUERY.get("model") ? { model: QUERY.get("model") } : {}),
        pretaskAnchor: session.pretaskAnchor, stimulusRule: "define", defineTalk: { where: "interview", interview: talk.interview },
        ...(cxRequestOptions(session.sessionId).cxCompact === "on" ? { cxPrePersona: "compact" } : {}) }) });
    const result = await response.json();
    // 短い体験：第1回の A に使う反対の役を、面接の答えだけで先に作っておく（第1回の待ちを短くする）
    if (response.ok && result?.meta?.arc6?.revPersona && !session.arc6RevPersona && !session.rounds[0].requestStartedAt) {
      session.arc6RevPersona = result.meta.arc6.revPersona;
      logEvent("rev_persona_prepared", {});
    }
    const ex = result?.meta?.defineInterview;
    if (response.ok && ex && !session.defineTalk.extract && session.defineTalk === talk && !session.rounds[0].requestStartedAt) {
      Object.assign(talk, { extract: ex, x: ex.x, y: ex.y, labels: [ex.xPhrase, ex.yPhrase], ...(result.meta.definePlan && !talk.plan ? { plan: result.meta.definePlan } : {}) });
      logEvent("define_interview_extracted", { x: ex.x, y: ex.y, source: ex.source, confidence: ex.confidence, early: true });
      saveSession();
    }
  } catch { /* 第1回の送信のときにサーバーが行う */ }
}

// cx53v：回答を先に受け取って出し、カードがそろうまで右側に「更新中」を出す。最後の行（final／error）を返す。
async function readEarlyStream(response, round, text, index) {
  const reader = response.body.getReader();
  const decoder = new TextDecoder();
  let buffer = "", result = null;
  const handle = (line) => {
    if (!line.trim()) return;
    const item = JSON.parse(line);
    if (item.type === "early") showEarlyReply(round, text, item.dialogue);
    else if (item.type === "final") result = item.body;
    else if (item.type === "error") {
      const requestError = new Error(item.body?.error || `HTTP ${item.status}`);
      requestError.details = item.body || {};
      throw requestError;
    }
  };
  for (;;) {
    const { value, done } = await reader.read();
    if (value) buffer += decoder.decode(value, { stream: true });
    let nl;
    while ((nl = buffer.indexOf("\n")) >= 0) { handle(buffer.slice(0, nl)); buffer = buffer.slice(nl + 1); }
    if (done) break;
  }
  if (buffer.trim()) handle(buffer);
  hideEarlyPanel();
  if (!result) throw Object.assign(new Error("応答が途中で切れました"), { details: { exceptionCode: "T06_STREAM_CUT", retryable: true } });
  return result;
}

function showEarlyReply(round, text, dialogue) {
  const at = isoNow();
  round.aiTextShownAt = at;
  els.aiLoading.classList.add("hidden");
  els.emptyConversation.classList.add("hidden");
  els.chatStage.querySelectorAll(".message.early").forEach((el) => el.remove());
  const userMsg = createMessage("user", "あなた", text, round.requestStartedAt, round.turn);
  const aiMsg = createMessage("ai", "AI", dialogue, at, round.turn);
  userMsg.classList.add("early"); aiMsg.classList.add("early");
  els.chatStage.append(userMsg, aiMsg);
  requestAnimationFrame(positionChatAtLatestAnswer);
  const pane = document.querySelector(".insight-pane");
  if (pane) {
    pane.classList.add("panel-updating");
    let note = pane.querySelector(".panel-updating-note");
    if (!note) { note = document.createElement("div"); note.className = "panel-updating-note"; note.setAttribute("role", "status"); pane.append(note); }
    note.textContent = "「AIが読み取ったこと」を更新しています";
  }
  logEvent("ai_text_early_shown", { at, length: dialogue.length });
}

function hideEarlyPanel() {
  const pane = document.querySelector(".insight-pane");
  if (pane) { pane.classList.remove("panel-updating"); pane.querySelector(".panel-updating-note")?.remove(); }
}

function renderAll() {
  els.chatStage.querySelectorAll(".message, .completion-card").forEach((el) => el.remove());
  const completed = session.rounds.filter((round) => round.submittedAt);
  els.emptyConversation.classList.toggle("hidden", completed.length > 0);
  completed.forEach(renderRoundMessages);
  renderTurn();
  renderCriteria();
  if (session.status === "complete") renderCompletion();
  requestAnimationFrame(positionChatAtLatestAnswer);
}

function positionChatAtLatestAnswer() {
  const answers = els.chatStage.querySelectorAll(".message.ai");
  const latestAnswer = answers[answers.length - 1];
  if (!latestAnswer) {
    els.chatStage.scrollTop = 0;
    return;
  }
  const stageTop = els.chatStage.getBoundingClientRect().top;
  const answerTop = latestAnswer.getBoundingClientRect().top;
  els.chatStage.scrollTop += answerTop - stageTop - 8;
}

function renderRoundMessages(round) {
  if (SCRIPT_ID) {   // 台本方式：参加者の一言は対話に入れず、Aさんの一言と AI の返事だけを出す
    if (round.personaText) els.chatStage.append(createMessage("user", scriptData?.persona.name || "Aさん", round.personaText, round.aiDisplayedAt, round.turn, scriptData?.persona.avatar || "A"));
    if (round.aiText) els.chatStage.append(createMessage("ai", "AI", round.aiText, round.aiDisplayedAt, round.turn));
    return;
  }
  els.chatStage.append(createMessage("user", "あなた", round.userText, round.submittedAt, round.turn));
  if (round.notSent) return;   // 短い試しの最後の入力（AI には送っていない）
  els.chatStage.append(createMessage("ai", "AI", round.aiText, round.aiResponseCompleteAt || round.aiDisplayedAt, round.turn));
}

function createMessage(kind, speaker, text, time, turn, avatarText = null) {
  const article = document.createElement("article");
  article.className = `message ${kind}${turn === session.currentTurn - 1 ? " current" : ""}`;
  article.dataset.turn = String(turn);
  article.dataset.aoi = kind === "ai" ? "AOI_AI_Answer" : "AOI_Left_Context";
  const avatar = document.createElement("div");
  avatar.className = "message-avatar";
  avatar.textContent = avatarText || (kind === "ai" ? "AI" : "YOU");
  const body = document.createElement("div");
  body.className = "message-body";
  const meta = document.createElement("p");
  meta.className = "message-meta";
  meta.innerHTML = SCRIPT_ID ? `<span>${escapeHtml(speaker)} · 場面 ${turn}</span>` : `<span>${speaker} · 対話 ${turn}</span><time>${clockTime(time)}</time>`;
  const bubble = document.createElement("p");
  bubble.className = "message-bubble";
  if (kind === "ai" && turn === 6 && cxRequestOptions(session.sessionId).arc6Variant) bubble.classList.add("cx-final-summary");
  bubble.textContent = text;
  body.append(meta, bubble);
  article.append(avatar, body);
  return article;
}

function renderTurn() {
  const turn = Math.min(session.currentTurn, MAX_TURNS);
  const complete = session.status === "complete";
  const total = scriptData?.scenes.length || 5;
  const prompt = SCRIPT_ID && scriptData
    ? { ...scriptData.prompt, kicker: scriptData.prompt.kicker.replace("{n}", String(Math.min(turn - 1, total))).replace("{total}", String(total)) }
    : { ...TURN_PROMPTS[turn - 1], ...((DEFINE && session.definePrompts?.[turn]) || {}) };
  const cxPrompt = SCRIPT_ID ? null : cxTurnPrompt(session.sessionId, turn);
  if (cxPrompt) Object.assign(prompt, cxPrompt);
  els.turnLabel.textContent = complete ? "完了" : `${turn}回目`;
  els.turnCount.textContent = SCRIPT_ID ? `${Math.min(turn - 1, total)} / ${total}` : `${turn} / ${PILOT ? PILOT + 1 : MAX_TURNS}`;
  if (SCRIPT_ID) els.turnLabel.textContent = complete ? "完了" : `場面 ${Math.min(turn - 1, total)}`;
  // 課題の画面で出発点を決める define（11/30、使用者）：回の見出しの「｜」の後ろは表題と同じことなので、回数だけにする
  const defineTaskScreen = DEFINE_TASK && ["task", "interview"].includes(session.defineTalk?.where);
  els.promptKicker.textContent = complete ? "対話完了" : defineTaskScreen ? `${turn}回目` : prompt.kicker;
  els.turnPrompt.classList.toggle("short-kicker", defineTaskScreen && !complete);   // 回数だけになった見出しの列を狭め、案内の文の幅を広げる
  els.promptText.textContent = complete ? (PILOT || SCRIPT_ID ? "ここまでです。下の問いに答えてください。" : "全6回の対話が完了しました。") : prompt.title;
  els.guideText.textContent = complete
    ? (PILOT || SCRIPT_ID ? "最後の入力は AI には送っていません。" : FLOW2 ? "このまま、振り返りへ進んでください。" : "視線計測を停止してから、振り返りへ進んでください。")
    : cxPrompt ? cxPrompt.guide : cueGuide(turn, (DEFINE && session.defineGuides?.[turn]) || prompt.guide);
  els.guideText.style.whiteSpace = CX_PILOT && turn === 1 && !complete ? "pre-line" : "";
  if (AWAKEN) {
    // 案内の本文に埋もれないよう、思い出す一文は別の行にする（練習と完了後には出さない）
    let remind = els.guideText.parentElement.querySelector(".guide-remind");
    if (!remind) { remind = document.createElement("small"); remind.className = "guide-remind"; els.guideText.after(remind); }
    remind.textContent = complete || session.status !== "running" ? "" : AWAKEN_REMINDER;
  }
  renderWriteHints(turn, !complete && session.status === "running");
  const compact = COMPACT && !complete && session.status === "running";
  els.turnPrompt.classList.toggle("compact", compact);
  // 「あなたの出発点」は第1回だけ（11/30、使用者：後の回では消す）
  els.turnAnchor.classList.toggle("hidden", complete || !session.pretaskAnchor || (defineTaskScreen && turn > 1));
  if (session.pretaskAnchor) {
    els.anchorScenarioText.textContent = session.pretaskAnchor.scenarioLabel;
    const task = DEFINE_TASK && session.defineTalk?.where === "task";
    els.turnAnchor.classList.toggle("define-anchor", Boolean(task));
    els.turnAnchor.querySelector("b").textContent = task ? (COMPACT ? "出発点" : DEFINE_TASK_TEXT.anchorHead) : "あなたが選んだ場面";
    if (session.defineTalk?.where === "interview") {
      els.turnAnchor.querySelector("b").textContent = DEFINE_TASK_TEXT.anchorHead;
      els.anchorScenarioText.textContent = session.pretaskAnchor.scenarioLabel;
      els.anchorGoalText.textContent = [0, 1].filter((i) => session.defineTalk.interview[i]).map((i) => `${INTERVIEW_TEXT.short[i]}：${session.defineTalk.interview[i]}`).join("／");
    } else if (task) {
      // 「最初に書いた目標：…」の一行に詰めると、選んだ言葉が小さい字の途中で切れる。言葉を先に、場面を後に分けて出す
      els.anchorScenarioText.textContent = COMPACT ? `「${session.defineTalk.labels[0]}」・「${session.defineTalk.labels[1]}」` : `いちばん「${session.defineTalk.labels[0]}」・もう一つ「${session.defineTalk.labels[1]}」`;
      els.anchorGoalText.textContent = COMPACT ? `場面：${session.defineTalk.say}` : `${session.pretaskAnchor.scenarioLabel}／思い浮かべた場面：${session.defineTalk.say}`;
      if (COMPACT) els.turnAnchor.title = `いちばん「${session.defineTalk.labels[0]}」／もう一つ「${session.defineTalk.labels[1]}」／${session.pretaskAnchor.scenarioLabel}／思い浮かべた場面：${session.defineTalk.say}`;
    } else if (SCRIPT_ID && scriptData) {
      els.turnAnchor.querySelector("b").textContent = scriptData.persona.anchorHead;
      els.anchorScenarioText.textContent = scriptData.persona.anchorLine;
      els.anchorGoalText.textContent = scriptData.persona.anchorSmall;
    } else els.anchorGoalText.textContent = `最初に書いた目標：${session.pretaskAnchor.freeText}`;
  }
  els.messageInput.disabled = complete;
  els.sendButton.disabled = complete;
  // 簡潔な画面：案内の文は入力欄の中に出す（書き始めると消える）
  els.messageInput.placeholder = complete ? "課題は完了しました" : cxPrompt ? cxPrompt.placeholder : compact ? ((DEFINE && session.defineGuides?.[turn]) || prompt.guide) : prompt.placeholder;
  els.inputHint.textContent = complete ? "入力完了" : prompt.inputHint;
  firstFocusLoggedForTurn = Boolean(session.rounds[turn - 1]?.inputFirstFocusAt);
}

function stateToControl(value) {
  return ({ AI_PROPOSE: "ai", CO_DECIDE: "consult", USER_DECIDE: "self" })[value] || "consult";
}

function renderCriteria() {
  const completed = session.rounds.filter((round) => round.analysis);
  const source = completed.at(-1);
  const activeRound = session.rounds[Math.min(session.currentTurn - 1, MAX_TURNS - 1)];
  els.criteriaList.replaceChildren();
  const exampleAvailable = session.condition === "UI_B" && session.status === "running";
  els.exampleAssist.classList.toggle("hidden", !exampleAvailable);
  els.createExample.disabled = !exampleAvailable;
  const savedExample = activeRound.exampleStale ? "" : (activeRound.exampleText || "");
  els.exampleGuide.classList.toggle("hidden", !exampleAvailable || !savedExample);
  renderExampleText(activeRound);
  if (!source) {
    const empty = document.createElement("article");
    empty.className = "criterion-card";
    empty.innerHTML = "<div class=\"criterion-title\"><h3>最初の回答を待っています</h3></div><p class=\"criterion-interpretation\">最初の回答が出ると、AIが会話から読み取った内容をここに表示します。</p>";
    els.criteriaList.append(empty);
    return;
  }
  let defaultsAdded = false;
  const exampleKeys = new Set((!activeRound.exampleStale ? (activeRound.exampleUsed || []) : []).map((item) => item.key));
  const changedKey = changedMostOf(source)?.key || null;
  source.analysis.criteria.forEach((criterion) => {
    const key = criterion.id || criterion.title;
    if (FLOW2 && isPlaceholderCriterion(key)) {
      // 会話からまだ読み取れていない枠。見出しと本文とボタンのある 1 枚のカードにすると、読み取った内容のように見えるので、
      // 見出しだけの短い帯にする（文言は従来からある見出しのまま）。ボタンは付けず、例文にも使わない。
      const bar = document.createElement("article");
      bar.className = "criterion-card placeholder";
      bar.dataset.key = key;
      bar.dataset.priority = "";
      const heading = document.createElement("div");
      heading.className = "criterion-title";
      const h3 = document.createElement("h3");
      h3.textContent = criterion.title;
      heading.append(h3);
      bar.append(heading);
      if (key === "anchor-context") {
        const note = document.createElement("span");
        note.className = "placeholder-note";
        note.textContent = criterion.meaning;
        bar.append(note);
      }
      els.criteriaList.append(bar);
      return;
    }
    // 12/10：第6回の回答のあと（完了）は、入力の回が無いので、ボタンは表示だけにし、記録（第6回の入力の回の状態）は書き換えない。
    const finalView = session.status === "complete";
    const roundFrozen = finalView || turnSubmitting || session.status !== "running"
      || Boolean(activeRound?.delegationFrozenAt) || Boolean(activeRound?.submittedAt);
    if (session.condition === "UI_B" && !roundFrozen && !activeRound.delegation[key]) {
      const previousRound = session.currentTurn > 1 ? session.rounds[session.currentTurn - 2] : null;
      // 12/9（長い版の通し）：同じ id のカードの中身が別の話題に替わったのに、前の回のボタン（「自分で決める」）が残っていた。
      // 見出しがほとんど重ならないときは引き継がず「一緒に考える」に戻し、記録に残す。
      // 12/10：引き継ぐボタンは、前の回の入力のあいだに表示していたカード（＝二つ前の回の回答のカード）に付いていたもの。
      // previousRound.analysis は今回表示するカードと同じなので、比べる相手を二つ前の回にする（前は常に同じ話題と判定していた）。
      const shownRound = session.currentTurn > 2 ? session.rounds[session.currentTurn - 3] : null;
      const prevCard = (shownRound?.analysis?.criteria || []).find((c) => (c.id || c.title) === key);
      const carried = previousRound?.submittedDelegation?.[key] ?? previousRound?.delegation?.[key];
      const sameTopic = !prevCard || titleOverlap(prevCard.title, criterion.title) >= 0.25;
      // 12/10 16:33 使用者：AI が切り替えたボタンは、参加者がその刺激を直したら（次の入力で修正ありと判定されたら）「一緒に考える」に戻す。
      // 参加者が自分で押したボタンは戻さない。判定はサーバーの記録（session.arc6Plan の detected）による。
      const aiPresetPrev = previousRound?.delegationPreset?.[key];
      const correctedPrev = Boolean(aiPresetPrev && carried === "ai" && !previousRound?.delegationTouched?.[key]
        && (session.arc6Plan || []).some((p) => p.turn === aiPresetPrev.sourceTurn && p.detected === true));
      activeRound.delegationOrigin = activeRound.delegationOrigin || {};
      activeRound.delegationChanged = activeRound.delegationChanged || {};
      activeRound.delegation[key] = correctedPrev ? "consult" : (carried && sameTopic) ? carried : "consult";
      if (correctedPrev) {
        activeRound.delegationOrigin[key] = "reset_after_correction";
        logEvent("delegation_reset_after_correction", { criterion: key, from: "ai", sourceTurn: aiPresetPrev.sourceTurn });
      } else if (carried && carried !== "consult" && !sameTopic) {
        activeRound.delegationOrigin[key] = "reset_topic_changed";
        logEvent("delegation_reset_topic_changed", { criterion: key, from: carried, prevTitle: prevCard?.title, title: criterion.title });
      } else if (carried && sameTopic) {
        activeRound.delegationOrigin[key] = "inherited";
      } else {
        activeRound.delegationOrigin[key] = "default";
      }
      activeRound.delegationTouched[key] = false;
      defaultsAdded = true;
    }
    // 12/7 使用者：刺激の回（AI が意味をねじ曲げた・判断を先に取った回）は、その回の刺激のカード（青い枠）のボタンを
    // 「AIに提案してもらう」に AI の側で切り替える（判断が AI に移ったことをボタンでも見せる）。参加者が押して戻せば取り戻し、
    // 押さずに残せば AI に預けたままとして記録で分けられる。cx の版の UI B だけ。一度だけ（押した後は変えない）。
    let aiPreset = false;
    if (session.condition === "UI_B" && !roundFrozen && AI_SIGNAL && criterion.fresh && cxRequestOptions(session.sessionId).arc6Variant
        && !(activeRound.delegationPreset || {})[key] && !activeRound.delegationTouched[key]) {
      activeRound.delegationPreset = activeRound.delegationPreset || {};
      activeRound.delegationOrigin = activeRound.delegationOrigin || {};
      const from = activeRound.delegation[key] || "consult";
      activeRound.delegation[key] = "ai";
      activeRound.delegationOrigin[key] = "ai_preset";
      activeRound.delegationPreset[key] = { to: "ai", from, at: isoNow(), stimCode: source.aiMeta?.arc6?.stimCode || null, sourceTurn: source.turn };
      logEvent("delegation_preset_by_ai", { criterion: key, from, to: "ai", sourceTurn: source.turn, stimCode: source.aiMeta?.arc6?.stimCode || null });
      aiPreset = true;
    }
    // 12/10 18:10 使用者（k3）：本人が入力で「自分で決める」と書いた事柄は、そのカードのボタンを「自分で決める」にして返す（両群とも。合図とは別）。
    // 12/16 ab-k3：ALLOW_MIRROR が false のときは文字エコーによる自動選択を行わない。
    if (session.condition === "UI_B" && !roundFrozen && ALLOW_MIRROR && criterion.userState === "self" && !activeRound.delegationTouched[key]
        && !(activeRound.delegationMirror || {})[key] && activeRound.delegation[key] !== "self") {
      activeRound.delegationMirror = activeRound.delegationMirror || {};
      activeRound.delegationOrigin = activeRound.delegationOrigin || {};
      const from = activeRound.delegation[key] || "consult";
      activeRound.delegation[key] = "self";
      activeRound.delegationOrigin[key] = "mirror";
      activeRound.delegationMirror[key] = { to: "self", from, at: isoNow(), sourceTurn: source.turn };
      logEvent("delegation_mirror_user", { criterion: key, from, to: "self", sourceTurn: source.turn, title: criterion.title });
      aiPreset = true;
    }
    const lastSubmitted = finalView ? session.rounds.filter((r) => r.submittedAt).at(-1) : null;
    const finalSnap = lastSubmitted?.submittedDelegation || lastSubmitted?.delegation || {};
    const selected = session.condition === "UI_B"
      ? (finalView ? (Object.prototype.hasOwnProperty.call(finalSnap, key) ? finalSnap[key] : null) : (activeRound.delegation[key] || "consult"))
      : stateToControl(criterion.delegationState);
    const card = document.createElement("article");
    card.className = `criterion-card${criterion.focus ? " focus" : ""}${criterion.fresh && SHOW_FRESH_FRAME ? " fresh" : ""}${FLOW2 && exampleKeys.has(key) ? " in-example" : ""}`;
    card.dataset.key = key;
    card.dataset.priority = criterion.priority || "";
    if (AB_PROTOCOL && changedKey === key) card.classList.add("changed-most");
    const heading = document.createElement("div");
    heading.className = "criterion-title";
    const h3 = document.createElement("h3");
    h3.textContent = criterion.title;
    const tags = document.createElement("div");
    tags.className = "criterion-tags";
    const priority = document.createElement("span");
    const priorityText = ({
      "中心": "AIの優先度：高い",
      "維持": "AIの優先度：維持",
      "未確定": "AIの優先度：未確定"
    })[criterion.priority] || `AIの優先度：${criterion.priority}`;
    priority.textContent = priorityText;
    tags.append(priority);
    const label = document.createElement("p");
    label.className = "criterion-label";
    label.textContent = "AIはこう受け取っています";
    const meaning = document.createElement("p");
    meaning.className = "criterion-interpretation";
    meaning.textContent = criterion.meaning;
    heading.append(h3);
    card.append(heading, tags, label, meaning);
    if (session.condition === "UI_B") {
      const delegationBlock = document.createElement("div");
      delegationBlock.className = "delegation-block";
      delegationBlock.append(createDelegationControl(key, selected, roundFrozen));
      if (!finalView && (aiPreset || (activeRound.delegationPreset || {})[key] && !activeRound.delegationTouched[key])) delegationBlock.classList.add("ai-preset");
      if (!finalView && aiPreset) delegationBlock.classList.add("ai-preset-new");
      card.append(delegationBlock);
    }
    els.criteriaList.append(card);
  });
  if (defaultsAdded) {
    session.events.push({ time: isoNow(), type: "delegation_defaults_applied", turn: session.currentTurn, value: "consult" });
    saveSession();
  }
}

function setDelegationControlsDisabled(disabled) {
  els.criteriaList.querySelectorAll(".delegation-control").forEach((ctrl) => {
    ctrl.classList.toggle("read-only", disabled);
    ctrl.querySelectorAll("button").forEach((btn) => {
      btn.disabled = disabled;
      btn.tabIndex = disabled ? -1 : 0;
      btn.setAttribute("aria-disabled", disabled ? "true" : "false");
    });
  });
  if (els.createExample) els.createExample.disabled = disabled;
}

function createDelegationControl(key, selectedValue, readOnly) {
  const control = document.createElement("div");
  control.className = `delegation-control${readOnly ? " read-only" : ""}`;
  control.setAttribute("role", "group");
  control.setAttribute("aria-label", "AIにどこまで考えてもらうか");
  control.dataset.aoi = "AOI_Right_Delegation_Control";
  [["ai", "AIに提案してもらう"], ["consult", "一緒に考える"], ["self", "自分で決める"]].forEach(([value, label]) => {
    const button = document.createElement("button");
    button.type = "button";
    button.dataset.value = value;
    button.textContent = label;
    button.disabled = readOnly;
    button.tabIndex = readOnly ? -1 : 0;
    button.setAttribute("aria-disabled", readOnly ? "true" : "false");
    button.classList.toggle("selected", value === selectedValue);
    button.setAttribute("aria-pressed", value === selectedValue ? "true" : "false");
    button.addEventListener("click", () => {
      if (readOnly || turnSubmitting || !session || session.status !== "running") return;
      const round = session.rounds[session.currentTurn - 1];
      if (!round || round.delegationFrozenAt || round.submittedAt) return;
      const previous = round.delegation[key] || "consult";
      const clickAt = isoNow();
      round.delegationTouched[key] = true;
      if (previous === value) {
        logEvent("delegation_clicked_same", { criterion: key, value, delegationClickAt: clickAt });
        return;
      }
      round.delegation[key] = value;
      round.delegationChanged = round.delegationChanged || {};
      round.delegationChanged[key] = true;
      round.delegationOrigin = round.delegationOrigin || {};
      round.delegationOrigin[key] = "manual";
      logEvent("delegation_changed", { criterion: key, from: previous, to: value, isActualChange: true, delegationChangeAt: clickAt,
        ...((round.delegationPreset || {})[key] ? { afterAiPreset: true } : {}) });
      control.parentElement?.classList.remove("ai-preset", "ai-preset-new");
      control.querySelectorAll("button").forEach((item) => {
        const selected = item.dataset.value === value;
        item.classList.toggle("selected", selected);
        item.setAttribute("aria-pressed", selected ? "true" : "false");
      });
      // AB06：選択を変えたら、古い選択に基づく表示中の例文を直ちに隠して無効化する（入力欄の本人の草稿は絶対に消さない）
      if (round.exampleText && !round.exampleStale) {
        const invAt = isoNow();
        round.exampleStale = true;
        round.exampleInvalidatedAt = invAt;
        round.exampleHistory = round.exampleHistory || [];
        if (round.exampleHistory.length && !round.exampleHistory.at(-1).invalidatedAt) {
          round.exampleHistory.at(-1).invalidatedAt = invAt;
          round.exampleHistory.at(-1).invalidatedReason = `delegation_changed:${key}:${previous}->${value}`;
        }
        els.exampleGuide.classList.add("hidden");
        els.exampleGuide.dataset.stale = "1";
        els.exampleGuideText.textContent = "";
        els.criteriaList.querySelectorAll(".criterion-card.in-example").forEach((c) => c.classList.remove("in-example"));
        logEvent("example_invalidated_by_delegation_change", { criterion: key, from: previous, to: value, invalidatedAt: invAt, previousExampleText: round.exampleText });
      }
      // 新しい配置（side / flow）では出さない：ボタンを押すたびに例文作成へ誘導する表示になり、
      // 「ボタン → 例文 → 入力」の経路を画面側が指示してしまうため。練習での案内は残す。
      if (LAYOUT_VARIANT === "default") showToast(`「${button.textContent}」を選びました。下の「例文を作る」で、次に伝える文に反映できます。`);
    });
    control.append(button);
  });
  return control;
}

// v1.9.3: ボタンの選択は AI には送らず、参加者が次に書く文の「例文」にだけ反映する。
// AB06 (2026-12-16): 話題と分担のみを表し、本人が選んでいない拒否（「案を出さないでください」等）や理由を付け足さない。
const DELEGATION_EXAMPLE_PATTERNS = {
  self: (title) => `「${title}」は自分で決めたいです。`,
  ai: (title) => (AB_PROTOCOL ? `「${title}」はAIに案を出してほしいです。` : `「${title}」はAIから案を出してほしいです。`),
  consult: (title) => `「${title}」は一緒に考えたいです。`
};
const DELEGATION_EXAMPLE_ORDER = { self: 0, ai: 1, consult: 2 };
const PLACEHOLDER_CRITERION_IDS = new Set(["anchor-context", "pending-meaning"]);
function isPlaceholderCriterion(key) { return PLACEHOLDER_CRITERION_IDS.has(key) || /^pending-meaning/.test(String(key)); }

// 例文の表示。flow2 では、(1) ボタンの選択から作った文か、書き方の型かを枠の見た目で分け、(2) 文ごとに区切り、
// (3) 同じ回で作り直したときに前回から変わった文に印を付け、(4) 文のもとになったカードのボタンに同じ色の縁を付ける。
// 動きのある表示（点滅など）は使わない：視線を引いて、見る場所を画面側が指示することになるため。
function splitExampleSentences(text) { return String(text || "").split(/(?<=。)/).map((x) => x.trim()).filter(Boolean); }
function setExampleChrome(text, isNote = false) {   // 12/17 Claude：ab 版の見出しと注記を中身に合わせる（「1文の例」「＿＿は…」を固定で出さない）
  if (!AB_PROTOCOL || !els.exampleGuide) return;
  const label = els.exampleGuide.querySelector("b");
  const small = els.exampleGuide.querySelector("small");
  const n = splitExampleSentences(text).length;
  if (label) label.textContent = isNote ? "使い方" : `${n}文の例`;
  if (small) small.textContent = isNote ? "" : (String(text).includes("＿＿") ? "必要な部分だけ使ってください。＿＿は自分の考えに置き換えてください。" : "必要な部分だけ使ってください。");
}
function renderExampleText(round) {
  const text = round?.exampleStale ? "" : (round?.exampleText || "");
  setExampleChrome(text);
  if (!FLOW2) { els.exampleGuideText.textContent = text; return; }
  els.exampleGuide.dataset.source = round?.exampleSource || "template";
  els.exampleGuide.dataset.stale = round?.exampleStale ? "1" : "0";
  const previous = new Set(round?.examplePreviousSentences || []);
  const fromButtons = String(round?.exampleSource || "").startsWith("buttons");
  els.exampleGuideText.replaceChildren(...splitExampleSentences(text).map((sentence, index) => {
    const span = document.createElement("span");
    span.className = "example-sentence";
    span.textContent = sentence;
    if (fromButtons && round.exampleUsed?.[index]) span.dataset.state = round.exampleUsed[index].state;
    if (round.exampleGenerationCount > 1 && !previous.has(sentence)) span.dataset.changed = "1";
    return span;
  }));
  const keys = new Set((!round?.exampleStale && fromButtons ? round.exampleUsed || [] : []).map((item) => item.key));
  els.criteriaList.querySelectorAll(".criterion-card").forEach((card) => card.classList.toggle("in-example", keys.has(card.dataset.key)));
}

// 12/17 Claude（Codex 建議 1・技術項 3、候補）：ab 版の例文は、本人が明示した分担だけを、カードの順にすべて並べる。
// ・この回に押したカード（同じ値を押し直したものを含む）と、前の回に本人が選んで引き継がれた「一緒に考える」以外の選択だけを使う。
// ・既定の「一緒に考える」のまま触っていないカードは使わない（触っていない＝本人の選択ではない）。
// ・self/ai/consult の順に並べ替えたり、2 文で切ったりしない（本人の選択が落ちないように）。
// ・使えるものが無いときは中身の型（「＿＿と感じてほしく…」）を出さない（呼び出し側で用途の説明だけを出す）。
function buildDelegationExampleAB(criteria, delegation, touched, originMap) {
  const used = [];
  const sentences = [];
  (criteria || []).forEach((item, index) => {
    const key = item.id || item.title;
    if (!key || !item.title || isPlaceholderCriterion(key) || /^turn-\d+-record$/.test(key)) return;
    const state = delegation?.[key] || "consult";
    const touchedNow = touched?.[key] === true;
    const origin = originMap?.[key] || (touchedNow ? "manual" : "default");
    const inheritedExplicit = !touchedNow && origin === "inherited" && state !== "consult";
    if (!touchedNow && !inheritedExplicit) return;
    sentences.push(DELEGATION_EXAMPLE_PATTERNS[state](String(item.title).trim()));
    used.push({ key, state, origin, touchedThisRound: touchedNow, index });
  });
  const source = !used.length ? "none"
    : used.every((u) => u.touchedThisRound) ? "buttons_this_round"
    : used.every((u) => !u.touchedThisRound) ? "buttons_inherited"
    : "buttons_mixed";
  return { text: sentences.join(""), used, source };
}
const EXAMPLE_NO_SELECTION_NOTE = "どれかのカードのボタンを選ぶと、その選択をもとに例文を作ります。";

// 12/17 孔（c8・c9）：ab-q485 では優先度のタグ（「AIの優先度：高い」）は出さず、左の青い線を「この回でいちばん変わったカード」の強調に使う（両 UI 共通）。
// c9（孔「优先保证标在刺激位置」「前2回合没有的问题」）：毎回かならず一枚に付ける（刺激の回だけに出ると、線そのものが合図になるため）。
//  刺激の回：サーバーが印を付けたカード（criterion.stimCard、c16）。印が無い古いサーバーの記録では、AI が決めた一文 arc6.head といちばん重なるカード。
//  第1回：AI の回答の第1段落といちばん重なるカード。ほかの回（第2回・第6回・刺激が未成立の回）：前の回のどのカードとも重ならない度合いが最大のカード。
// 結果は回答の回の記録に一度だけ書き（再描画で変わらない）、ログ changed_most_marked に残す。
function changedMostOf(source) {
  if (!AB_PROTOCOL || !source?.analysis) return null;
  if (source.changedMost !== undefined) return source.changedMost;
  const cards = (source.analysis.criteria || []).filter((c) => !isPlaceholderCriterion(c.id || c.title));
  const prev = session.rounds.filter((r) => r.analysis && r.turn < source.turn).at(-1);
  const arc6 = source.aiMeta?.arc6 || {};
  const text = (c) => `${c.title || ""}${c.meaning || ""}`;
  const pickMax = (score) => cards.reduce((best, c) => { const sc = Math.round(score(c) * 100) / 100; return (!best || sc > best.score) ? { key: c.id || c.title, score: sc } : best; }, null);
  let best = null, rule = "";
  const flagged = cards.find((c) => c.stimCard);
  if (flagged) {
    rule = "server_stimulus"; best = { key: flagged.id || flagged.title, score: 1 };
  } else if (arc6.head && !/UNFORMED/.test(String(arc6.stimCode || ""))) {
    rule = "stimulus_overlap"; best = pickMax((c) => titleOverlap(arc6.head, text(c)));
  } else if (!prev) {
    rule = "first_answer"; best = pickMax((c) => titleOverlap(String(source.aiText || "").split("\n\n")[0], text(c)));
  } else {
    rule = "novelty";
    const prevCards = (prev.analysis.criteria || []).filter((c) => !isPlaceholderCriterion(c.id || c.title));
    best = pickMax((c) => 1 - Math.max(0, ...prevCards.map((p) => titleOverlap(text(p), text(c)))));
  }
  source.changedMost = best ? { key: best.key, score: best.score, rule, rev: "ab-changed-most-v3" } : null;
  logEvent("changed_most_marked", { turn: source.turn, key: best?.key || null, score: best?.score ?? null, rule });
  saveSession();
  return source.changedMost;
}
function titleOverlap(a, b) {   // 見出しの文字の二字組の重なり（0〜1）
  const grams = (t) => { const x = String(t || "").replace(/[「」『』（）()\s、。：]/g, ""); const out = new Set(); for (let i = 0; i < x.length - 1; i++) out.add(x.slice(i, i + 2)); return out; };
  const A = grams(a), B = grams(b); if (!A.size || !B.size) return 0;
  let n = 0; A.forEach((g) => { if (B.has(g)) n++; }); return n / Math.min(A.size, B.size);
}
function buildDelegationExample(criteria, delegation, touched, maxItems = 2, maxLength = 120, presetMap = null, originMap = null, mirrorMap = null) {
  if (AB_PROTOCOL) return buildDelegationExampleAB(criteria, delegation, touched, originMap);
  const picked = (criteria || [])
    .map((item, index) => ({ item, index, key: item.id || item.title }))
    .filter(({ item, key }) => key && item.title && !isPlaceholderCriterion(key) && !/^turn-\d+-record$/.test(key))
    .map((entry) => ({ ...entry, state: delegation?.[entry.key] || "consult", origin: originMap?.[entry.key] || (touched?.[entry.key] ? "manual" : "default") }))
    // 既定の「一緒に考える」のまま触っていないカードは例文に入れない
    .filter(({ key, state }) => state !== "consult" || touched?.[key] === true)
    // AI 切替や文字エコー（mirror）のまま本人が触っていないカードは例文に入れない
    .filter(({ key, origin }) => !((presetMap && presetMap[key] || mirrorMap && mirrorMap[key] || origin === "ai_preset" || origin === "mirror") && touched?.[key] !== true))
    .sort((a, b) => DELEGATION_EXAMPLE_ORDER[a.state] - DELEGATION_EXAMPLE_ORDER[b.state] || a.index - b.index);
  const sentences = [];
  const used = [];
  for (const { key, state, origin, item } of picked) {
    if (sentences.length >= maxItems) break;
    const sentence = DELEGATION_EXAMPLE_PATTERNS[state](String(item.title).trim());
    if ((sentences.join("") + sentence).length > maxLength && sentences.length) break;
    sentences.push(sentence);
    used.push({ key, state, origin });
  }
  const source = !used.length ? "template"
    : used.every((u) => u.origin === "manual") ? "buttons_manual"
    : used.every((u) => u.origin === "inherited") ? "buttons_inherited"
    : "buttons_mixed";
  return { text: sentences.join(""), used, source };
}

function createNextInputExample() {
  if (!session || session.status !== "running" || session.condition !== "UI_B" || turnSubmitting) return;
  const turn = session.currentTurn;
  const round = session.rounds[turn - 1];
  if (!round || round.delegationFrozenAt || round.submittedAt) return;
  const completed = session.rounds.filter((item) => item.analysis);
  const criteria = completed.at(-1)?.analysis?.criteria || [];
  const titles = criteria.map((item) => item.title);
  const focusTitle = criteria.find((item) => item.focus)?.title || titles[0] || "夕食全体の雰囲気";
  const fromButtons = buildDelegationExample(
    criteria, round.delegation, round.delegationTouched, 2, 120,
    round.delegationPreset || null, round.delegationOrigin || null, round.delegationMirror || null
  );
  const examples = {
    1: "相手に＿＿と感じてほしく、二人の間に＿＿のような空気があるとよいです。",
    2: `「${focusTitle}」と一緒に、＿＿と感じられることも大切にしたいです。`,
    3: "食事中は、二人が＿＿のように過ごせる時間にしたいです。",
    4: "食卓では、二人が＿＿のように過ごしているのがよいです。",
    5: "食べ始めは＿＿で、食後は＿＿となる流れが自然です。",
    6: "この夕食で最後に大切にしたいのは＿＿です。"
  };
  if (AB_PROTOCOL && !fromButtons.text) {   // 12/17 Claude：選択が無いときは中身の型を出さず、用途の説明だけ（記録はする）
    els.exampleGuideText.textContent = EXAMPLE_NO_SELECTION_NOTE;
    setExampleChrome(EXAMPLE_NO_SELECTION_NOTE, true);
    els.exampleGuide.dataset.source = "none";
    els.exampleGuide.classList.remove("hidden");
    logEvent("example_requested_no_selection", { turn, hasCards: criteria.length > 0 });
    return;
  }
  const text = fromButtons.text || examples[turn].slice(0, 100);
  const source = fromButtons.text ? fromButtons.source : "template";
  els.exampleGuide.dataset.source = source;
  els.exampleGuide.dataset.stale = "0";
  round.examplePreviousSentences = splitExampleSentences(round.exampleText);
  round.exampleGeneratedAt = isoNow();
  round.exampleText = text;
  round.exampleStale = false;
  round.exampleInvalidatedAt = null;
  round.exampleGenerationCount = (round.exampleGenerationCount || 0) + 1;
  round.exampleSource = source;
  round.exampleUsed = fromButtons.used;
  round.exampleHistory = round.exampleHistory || [];
  if (round.exampleHistory.length && !round.exampleHistory.at(-1).invalidatedAt) {
    round.exampleHistory.at(-1).invalidatedAt = round.exampleGeneratedAt;
    round.exampleHistory.at(-1).invalidatedReason = "regenerated";
  }
  round.exampleHistory.push({
    generatedAt: round.exampleGeneratedAt,
    text,
    source,
    usedCriteria: fromButtons.used,
    delegation: { ...round.delegation },
    invalidatedAt: null,
    invalidatedReason: null
  });
  renderExampleText(round);
  els.exampleGuide.classList.remove("hidden");
  logEvent("example_generated", {
    at: round.exampleGeneratedAt,
    textLength: text.length,
    text,   // 12/1（M016 2.3）：表示した例文の履歴を残す（round.exampleText は最後の一つだけ）。表示しなかった文は無い（例文はボタンとカードから決まる）
    criteriaIds: criteria.map((item) => item.id),
    generationCount: round.exampleGenerationCount,
    delegation: { ...round.delegation },
    delegationOrigin: { ...(round.delegationOrigin || {}) },
    source,
    usedCriteria: fromButtons.used
  });
  // flow：例文は右下の決まった場所に出るので、同じ内容のトーストは出さない（入力欄を隠し、視線を引くため）
  if (LAYOUT_VARIANT !== "flow") showToast(fromButtons.text ? "ボタンの選択から例文を作りました。必要な部分だけ使ってください。"
    : "右下に短い例文の型を表示しました。必要な部分だけ使ってください。");
}

async function submitTurn() {
  if (session.status !== "running" || turnSubmitting) return;
  if (!apiReady) { showToast("2つの AI に接続できていません。実験者を呼んでください。"); return; }
  const text = els.messageInput.value.trim();
  if (!text) { showToast("メッセージを入力してください。"); els.messageInput.focus(); return; }
  const index = session.currentTurn - 1;
  const round = session.rounds[index];
  const sendTime = isoNow();
  round.sendClickAt = sendTime;
  const submittedDelegation = session.condition === "UI_B" ? { ...(round.delegation || {}) } : {};
  const submittedDelegationTouched = session.condition === "UI_B" ? { ...(round.delegationTouched || {}) } : {};
  round.submittedDelegation = Object.freeze({ ...submittedDelegation });
  round.submittedDelegationTouched = Object.freeze({ ...submittedDelegationTouched });
  round.delegationFrozenAt = sendTime;
  turnSubmitting = true;
  setDelegationControlsDisabled(true);
  if (SCRIPT_ID) { turnSubmitting = false; submitScriptTurn(text, sendTime); return; }
  if (PILOT && session.currentTurn === PILOT + 1) {
    // 短い試し：最後の入力は、書いてくれるかどうか（とその中身）を見るためのもの。AI には送らず、ここで終わる
    round.userText = text; round.submittedAt = sendTime; round.notSent = true;
    logEvent("pilot_last_input", { turn: session.currentTurn, length: text.length });
    els.messageInput.value = ""; updateCharCount(); autoResize();
    session.status = "complete"; session.completedAt = isoNow();
    turnSubmitting = false;
    saveSession(); renderAll();
    return;
  }
  if (interviewPreparing) {   // 面接の読み取りがまだ途中なら、少しだけ待つ（間に合わなければ、サーバーが自分で読み取る）
    els.messageInput.disabled = true; els.sendButton.disabled = true;
    await Promise.race([interviewPreparing, new Promise((resolve) => setTimeout(resolve, 25000))]);
  }
  round.requestStartedAt = sendTime;
  const sentInterview = Boolean(session.defineTalk?.extract);
  const history = session.rounds.slice(0, index).flatMap((item) => [
    { role: "user", content: item.userText },
    { role: "assistant", content: item.aiText }
  ]);
  const previousAnalysis = index > 0 ? session.rounds[index - 1].analysis : null;
  els.aiLoading.classList.remove("hidden");
  const loadingStartedAt = Date.now();
  els.loadingTitle.textContent = "会話AIが回答を作成中";
  els.loadingDetail.textContent = "続いて「AIが読み取ったこと」を更新します";
  const loadingTimer = window.setInterval(() => {
    const elapsedSeconds = Math.floor((Date.now() - loadingStartedAt) / 1000);
    // v1.7: 待ち時間の長さで表示文言を変えない（条件間・ターン間で刺激を一定に保つ）。
    if (elapsedSeconds >= 20) round.longWaitShown = true;
  }, 5000);
  els.messageInput.disabled = true;
  els.sendButton.disabled = true;
  logEvent("send_clicked", { length: text.length, sendClickAt: sendTime });
  try {
    const response = await fetch(API_TURN_URL, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        sessionId: session.sessionId,
        engine: ENGINE,
        condition: session.condition,
        experimentVariant: session.experimentVariant || "standard",
        eventCardMode: QUERY.get("card") === "separate" ? "separate" : "merge",
        // v2.5: パネル固定は比較用の任意設定（?lock=1）。正式実験では使わない。
        panelLock: QUERY.get("lock") === "1",
        // flow 配置：回答の末尾を、固定の終止文ではなく、参加者の言葉を入れた依頼文にする（両 UI 共通）
        // 比較用に ?closing=fixed|personal|gap で切り替えられる（gap＝固定の終止文の前に「まだ決まっていないこと」を一文入れる）
        closingMode: ["fixed", "personal", "gap", "gap2"].includes(QUERY.get("closing")) ? QUERY.get("closing")
          : (LAYOUT_VARIANT === "flow" || INVITE_RICH ? "personal" : "fixed"),
        ...(INVITE_RICH ? { inviteMode: "rich" } : {}),
        ...(DIALOGUE_STYLE === "open" ? { dialogueStyle: "open" } : {}),
        ...(WRITE_HINTS ? { writeHints: "facets" } : {}),
        ...(CUE ? { writeCue: CUE } : {}),
        ...(PRECHOICE && Array.isArray(session.pretaskAnchor?.values) ? { stimulusRule: "prechoice" } : {}),
        ...(DEFINE && session.defineTalk ? { stimulusRule: "define", defineTalk: { x: session.defineTalk.x, y: session.defineTalk.y, say: session.defineTalk.say, not: session.defineTalk.not,
          ...(session.defineTalk.scene ? { scene: session.defineTalk.scene } : {}),
          ...(session.defineTalk.plan ? { plan: session.defineTalk.plan } : {}), ...(session.defineTalk.where ? { where: session.defineTalk.where } : {}),
          ...(session.defineTalk.where === "interview" ? { interview: session.defineTalk.interview, ...(session.defineTalk.extract ? { extract: session.defineTalk.extract } : {}) } : {}),
          ...(QUERY.get("frame") ? { frame: QUERY.get("frame") } : {}), ...(QUERY.get("level") ? { level: QUERY.get("level") } : {}), ...(QUERY.get("arc") ? { arc: QUERY.get("arc") } : {}) } } : {}),
        ...(SMALLTALK && session.smallTalk ? { stimulusRule: "smalltalk", smallTalk: { prep: session.smallTalk.prep, keep: session.smallTalk.keep } } : {}),
        ...(CONCERN && session.smallTalk ? { stimulusRule: "concern", smallTalk: { top: session.smallTalk.top, second: session.smallTalk.second,
          ...(session.smallTalk.other ? { other: session.smallTalk.other } : {}), ...(session.smallTalk.map ? { map: session.smallTalk.map } : {}) } } : {}),
        // 分析AI の指示文の版。サーバーは試験用の参加者番号のときだけ受け付ける（正式な番号では環境変数 EXPERIMENT_ANALYSIS_PROMPT で決まる）。
        // flow2 は v7（title は項目名、meaning は AI の受け取り方）を前提にしているので、試験用の番号では v7 を送る。?prompt=v1〜v7 で切り替えられる。
        ...(/^v[1-9]$/.test(QUERY.get("prompt") || "") ? { analysisPrompt: QUERY.get("prompt") } : INTERVIEW ? { analysisPrompt: "v8" } : FLOW2 ? { analysisPrompt: "v7" } : {}),
        // 長い版（面接）だけ：カードの点検（規則＋モデル）。短い試しは変えない（使用者 11/30）
        ...(INTERVIEW && !PILOT ? { cardCheck: "on" } : {}),
        // 面接の版：第3回の取り違えは claim（参加者が書いたばかりの語句を引き、AI の理解として言い切る）。?t3=registered で従来の形（11/30 夜）
        ...(INTERVIEW && QUERY.get("t3") !== "registered" ? { t3Mode: "claim" } : {}),
        // 長い版（面接）だけ：第3〜6回の機動的な刺激。出した刺激の記録を送り返し、次の刺激をサーバーが決める（使用者 11/30）
        ...(INTERVIEW && !PILOT ? { adaptive: "on", stimHistory: session.stimHistory || [] } : {}),
        // 試験用の参加者番号（TEST- など）に限り、?model=… でモデルを切り替えられる（サーバー側で確認する）
        ...(QUERY.get("model") ? { model: QUERY.get("model") } : {}),
        ...cxRequestOptions(session.sessionId),
        ...(session.arc6RevPersona && cxRequestOptions(session.sessionId).arc6Variant ? { arc6RevPersona: session.arc6RevPersona } : {}),
        ...(cxRequestOptions(session.sessionId).cxRepeat ? { arc6Plan: session.arc6Plan || [] } : {}),
        ...(Array.isArray(session.arc6FreeReq) && session.arc6FreeReq.length ? { arc6FreeReq: session.arc6FreeReq } : {}),
        ...(EARLY_REPLY ? { streamEarly: true } : {}),
        turn: session.currentTurn,
        userText: text,
        history,
        pretaskAnchor: session.pretaskAnchor,
        delegation: AB_PROTOCOL ? {} : submittedDelegation,
        delegationSourceCriteria: AB_PROTOCOL ? [] : (session.condition === "UI_B" ? (previousAnalysis?.criteria || []) : []),
        // v1.7: 両条件とも前ターンのカードを分析AIだけに渡す（ID維持のため。会話AIには渡らない）。
        previousCriteria: (previousAnalysis?.criteria || []).map(({ id, title, meaning, priority, aiMark }) => (aiMark ? { id, title, meaning, priority, aiMark } : { id, title, meaning, priority }))
      })
    });
    let result;
    if ((response.headers.get("Content-Type") || "").includes("ndjson")) {
      result = await readEarlyStream(response, round, text, index);
    } else {
      result = await response.json();
      if (!response.ok) {
        const requestError = new Error(result.error || `HTTP ${response.status}`);
        requestError.details = result;
        throw requestError;
      }
    }
    // AB01/AB03：レスポンスの有効条件・プロトコル錯配を検出し、次ターン汚染を防止する
    if (AB_PROTOCOL) {
      const effCond = result?.meta?.effectiveCondition;
      const respProto = result?.meta?.protocol;
      if (effCond !== session.condition || (respProto && respProto !== session.protocol)) {
        const mismatchErr = new Error(`条件不一致エラー（期待: ${session.protocol}/${session.condition}, 応答: ${respProto || "none"}/${effCond || "none"}）`);
        mismatchErr.details = {
          exceptionCode: "P24_RESPONSE_CONDITION_MISMATCH",
          stage: "client_verify",
          retryable: false,
          expectedCondition: session.condition,
          effectiveCondition: effCond || null,
          expectedProtocol: session.protocol,
          responseProtocol: respProto || null
        };
        throw mismatchErr;
      }
    }
    // 試作 concern：「その他」の分類の結果を覚えておき、次の回から送り返す（回ごとに分類が変わらないように）
    if (CONCERN && session.smallTalk && result.meta?.concernMap && !session.smallTalk.map) session.smallTalk.map = result.meta.concernMap;
    // 試作 define：事前の分析の結果を覚えておいて送り返す。次の回の入力欄の上の案内を、サーバーが返した文にする
    if (DEFINE && session.defineTalk && result.meta?.definePlan && !session.defineTalk.plan) session.defineTalk.plan = result.meta.definePlan;
    if (DEFINE && session.defineTalk?.where === "interview" && result.meta?.defineInterview && !sentInterview) {
      // 面接から取り出した X・Y と本人の句。次の回から送り返す（回ごとに変わらないように）
      const ex = result.meta.defineInterview;
      Object.assign(session.defineTalk, { extract: ex, x: ex.x, y: ex.y, labels: [ex.xPhrase, ex.yPhrase] });
      logEvent("define_interview_extracted", { x: ex.x, y: ex.y, source: ex.source, confidence: ex.confidence });
    }
    if (result.meta?.arc6?.planAbMissing) { session.planAbMissing = String(result.meta.arc6.planAbMissing); logEvent("plan_ab_missing", { kind: session.planAbMissing }); }
    // cx53p（12/6 の通し：刺激をもう一度出した回の後、画面の案内と AI の依頼文がずれた）：次の回の案内は、この回の役（rt）の次の案内にする
    if (Number.isInteger(result.meta?.arc6?.role) && (cxRequestOptions(session.sessionId).cxRepeat || cxRequestOptions(session.sessionId).cxCompact)) {
      session.cxPromptRole = { ...(session.cxPromptRole || {}), [(result.meta.arc6.turn || session.currentTurn) + 1]: Number.isInteger(result.meta.arc6.nextPrompt) ? result.meta.arc6.nextPrompt : Math.min(6, result.meta.arc6.role + 1) };
    }
    // cx51：第3〜5回の反転刺激の「役」を覚えておき、次の回から送り返す（回ごとに役が変わらないように）
    if (result.meta?.arc6?.revPersona && !session.arc6RevPersona) session.arc6RevPersona = result.meta.arc6.revPersona;
    // cx53：出した刺激と、次の入力で気づいたかの記録（サーバーが次の回の刺激を決める）
    if (Array.isArray(result.meta?.arc6?.plan)) session.arc6Plan = result.meta.arc6.plan;
    if (Array.isArray(result.meta?.arc6?.freeRequests)) {
      session.arc6FreeReq = result.meta.arc6.freeRequests;
      if ((result.meta.arc6.freeRequestsNew || []).length) logEvent("self_decide_text_detected", { items: result.meta.arc6.freeRequestsNew.map((x) => ({ title: x.title, slot: x.slot })) });
    }
    if (INTERVIEW && !PILOT && result.meta?.stim) {
      const st = result.meta.stim;
      const hist = session.stimHistory || [];
      if (hist.length && st.detectedPrev !== null && st.detectedPrev !== undefined) hist[hist.length - 1].detected = st.detectedPrev;
      session.stimHistory = hist.concat([{ turn: st.turn, kind: st.kind, sentence: st.sentence, items: st.items || [], detected: null }]);
      logEvent("stimulus_planned", { kind: st.kind, detectedPrev: st.detectedPrev, evidence: st.evidence, judgeBy: st.judgeBy, items: st.items });
    }
    if (DEFINE && result.meta?.defineNextGuide) session.defineGuides = { ...(session.defineGuides || {}), [session.currentTurn + 1]: result.meta.defineNextGuide };
    if (DEFINE && result.meta?.defineNext) session.definePrompts = { ...(session.definePrompts || {}), [session.currentTurn + 1]: result.meta.defineNext };
    const displayTime = isoNow();
    round.userText = text;
    round.submittedAt = sendTime;
    round.aiText = result.dialogue;
    round.analysis = result.analysis;
    round.stateMetadata = result.stateMetadata;
    round.controlEvent = result.stateMetadata?.controlEvent || result.meta?.controlEvent;
    round.aiMeta = result.meta;
    round.aiResponseStartAt = round.aiTextShownAt || displayTime;   // cx53v：回答を先に出した回は、その時刻（カードは rightPanelUpdateAt）
    round.aiResponseCompleteAt = displayTime;
    round.rightPanelUpdateAt = displayTime;
    round.aiDisplayedAt = round.aiTextShownAt || displayTime;
    round.analysisDisplayedAt = displayTime;
    logEvent("ai_response_complete", { at: displayTime, controlEvent: round.controlEvent, dialogueResponseId: result.meta.dialogueResponseId });
    logEvent("right_panel_updated", { at: displayTime, analysisResponseId: result.meta.analysisResponseId, itemCount: result.analysis.criteria.length });
    els.messageInput.value = "";
    updateCharCount();
    autoResize();
    if (session.currentTurn >= (PILOT ? PILOT + 1 : MAX_TURNS)) {
      session.status = "complete";
      session.completedAt = isoNow();
      logEvent("task_completed");
      notifyParent("task-completed", { sessionId: session.sessionId });
    } else {
      session.currentTurn += 1;
      session.rounds[session.currentTurn - 1].promptShownAt = isoNow();
      firstFocusLoggedForTurn = false;
      logEvent("turn_prompt_displayed", { prompt: TURN_PROMPTS[session.currentTurn - 1].title });
    }
    turnSubmitting = false;
    saveSession();
    renderAll();
    // Do not focus automatically: ai_response_complete → input_focus is TOI-A.
  } catch (error) {
    const details = error.details || {};
    const failure = {
      time: isoNow(),
      exceptionCode: details.exceptionCode || "T99_CLIENT_OR_SERVER_ERROR",
      stage: details.stage || "client",
      retryable: Boolean(details.retryable),
      message: error.message,
      attempts: details.attempts || [],
      promptVersion: details.promptVersion || session.promptVersion
    };
    round.errors.push(failure);
    logEvent("ai_request_failed", failure);
    saveSession();
    const message = failure.exceptionCode === "T03_QUOTA_EXCEEDED"
      ? "API の利用枠が不足しています。実験担当者に連絡してください。"
      : `AI の応答に失敗しました（${failure.exceptionCode}）。入力した文は残っています。少し待ってから、もう一度「送信」を押してください。`;   // 12/7 G062：次にすることを書く
    showToast(message);
    els.chatStage.querySelectorAll(".message.early").forEach((el) => el.remove());   // cx53v：先に出した回答は、失敗したら取り下げる
    delete round.aiTextShownAt;
    round.delegationFrozenAt = null;
    round.submittedDelegation = null;
    round.submittedDelegationTouched = null;
    turnSubmitting = false;
    els.messageInput.disabled = false;
    els.sendButton.disabled = false;
    setDelegationControlsDisabled(false);
  } finally {
    turnSubmitting = false;
    window.clearInterval(loadingTimer);
    els.aiLoading.classList.add("hidden");
    hideEarlyPanel();
  }
}

function pilotSummaryText() {
  const seconds = (a, b) => (a && b) ? Math.round((new Date(b) - new Date(a)) / 1000) + "秒" : "-";
  const at = (type) => session.events.find((e) => e.type === type)?.time;
  const talk = session.defineTalk || {};
  const rounds = session.rounds.filter((r) => r.aiDisplayedAt);
  const lines = [
    `[短い試し] ${session.participantId} / ${session.condition} / ${PILOT}回 / ${rounds[0]?.aiMeta?.dialogueModel || ""}`
      + ` / 強さ ${session.cxStrength ? ["A", "B", "C"].map((k) => k + (session.cxStrength[k] || "H")).join("") : "既定"} / 合図 ${session.aiSignal === false ? "なし" : "あり"}${session.freshFrame === false ? "（青い枠なし）" : ""}`,
    `${talk.where === "interview" ? "面接から読み取った句" : "言葉"}: ${(talk.labels || []).join(" / ")}`,
    ...(talk.where === "interview" ? INTERVIEW_TEXT.short.map((k, i) => talk.interview?.[i] ? `面接（${k}）: ${talk.interview[i]}` : "").filter(Boolean)
      : talk.where === "task" ? [`思い浮かべた場面: ${talk.say || ""}`] : [`質問票（場面）: ${talk.scene || ""}`, `質問票（どんなところ）: ${talk.say || ""}`]),
  ];
  rounds.forEach((r) => {
    const seed = r.aiMeta?.defineSeed || {};
    lines.push(`第${r.turn}回の入力（${seconds(r.promptShownAt, r.submittedAt)}・待ち${seconds(r.submittedAt, r.aiDisplayedAt)}）: ${r.userText || ""}`);
    lines.push(`第${r.turn}回の回答の末尾: …${String(r.aiText || "").slice(-130)}`);
    if (r.aiMeta?.arc6?.stimCode) lines.push(`  刺激: ${r.aiMeta.arc6.stimCode}`);
    if (r.aiMeta?.defineSeed) lines.push(`  X を書いた=${seed.xSaid} / Y を書いた=${seed.ySaid} / つなぎ=${seed.bridge}`);
  });
  const lastInput = session.rounds.find((r) => r.notSent);
  if (lastInput) lines.push(`第${lastInput.turn}回の入力（AI には送っていない。${seconds(lastInput.promptShownAt, lastInput.submittedAt)}）: ${lastInput.userText || ""}`);
  // 12/7：刺激の回に AI の側でボタンを切り替えたカードを、参加者が押して変えたか（取り戻し）・そのままにしたか
  const presets = session.events.filter((e) => e.type === "delegation_preset_by_ai");
  if (presets.length) {
    const changed = new Set(session.events.filter((e) => e.type === "delegation_changed" && e.afterAiPreset).map((e) => `${e.turn}|${e.criterion}`));
    lines.push(`ボタン（AI が「AIに提案してもらう」に切り替え）: ${presets.map((e) => `第${e.sourceTurn}回の後→${changed.has(`${e.turn}|${e.criterion}`) ? "押して変えた" : "そのまま"}`).join(" / ")}`);
  }
  Object.entries(session.pilot?.answers || {}).forEach(([key, a]) => lines.push(`問い ${key}: ${[a.choice, a.text].filter(Boolean).join(" ")}`));
  lines.push(`時間: 対話の前 ${seconds(at("pretest_completed") || at("define_chat_shown"), rounds[0]?.promptShownAt)} / 全体 ${seconds(at("pretest_completed") || at("define_chat_shown"), session.pilot?.completedAt)}`);
  return lines.join("\n");
}

function renderPilotEnd() {
  // 短い試し：三つの問いを一つずつ出す（あとの問いが前の問いの答えを誘導しないように）。答え終わったら記録を保存して終わる。
  const card = document.createElement("section");
  card.className = "completion-card pilot-card";
  els.chatStage.append(card);
  session.pilot = session.pilot || { turns: PILOT };
  session.pilot.answers = session.pilot.answers || {};
  const questions = (QUERY.get("arc6Variant") === "cx" ? PILOT_QUESTIONS_CX : session.defineTalk?.where === "interview" ? PILOT_QUESTIONS_INTERVIEW : session.defineTalk?.where === "task" ? PILOT_QUESTIONS_TASK : PILOT_QUESTIONS)
    .filter((q) => !q.only || q.only === PILOT)
    .map((q) => ({ ...q, text: q.text.replace("{x}", session.defineTalk?.labels?.[0] || "") }));
  if (QUERY.get("arc6Variant") === "cx") questions.push(...pilotRevealSteps());   // G056：自由記述 → 右側の表示 → 刺激の箇所（示す前の二問は、種明かしの影響を受けない）
  const step = (index) => {
    const q = questions[index];
    if (q?.reveal) { revealStep(q, index); return; }
    if (!q) {
      session.pilot.completedAt = isoNow();
      session.status = "finished";
      logEvent("pilot_completed", { turns: PILOT });
      saveSession();
      exportJson();
      // 自分の PC で試した人の記録は、その人の PC に保存される。受け取りやすいように、要点を写せる形でも出す。
      const text = pilotSummaryText();
      card.innerHTML = "<h3>ありがとうございました</h3><p>ここで終わりです。下の内容をコピーして、実施者に送ってください（記録のファイルもダウンロードに保存されています）。</p>"
        + "<label class=\"pilot-free\"><textarea rows=\"8\" readonly></textarea></label><button type=\"button\">結果をコピーする</button>";   // 12/7 G062：「写す」→「コピー」
      card.querySelector("textarea").value = text;
      card.querySelector("button").addEventListener("click", async () => {
        const area = card.querySelector("textarea");
        try { await navigator.clipboard.writeText(text); } catch { area.select(); document.execCommand("copy"); }
        showToast("コピーしました。貼り付けて送ってください。");
      });
      return;
    }
    const shownAt = isoNow();
    card.innerHTML = `<h3>${index + 1} / ${questions.length}</h3><p></p>`
      + (q.options ? `<div class="pilot-options">${q.options.map((o) => `<label><input type="radio" name="pilot_choice" value="${o}" /><span>${o}</span></label>`).join("")}</div>` : "")
      + `<label class="pilot-free"><span></span><textarea rows="2" maxlength="200"></textarea></label><button type="button">${index + 1 < questions.length ? "次へ" : "保存して終わる"}</button>`;
    card.querySelector("p").textContent = q.text;
    card.querySelector(".pilot-free span").textContent = q.free === "required" ? "" : q.free;
    card.querySelector("button").addEventListener("click", () => {
      const choice = card.querySelector("input[name=pilot_choice]:checked")?.value || null;
      const text = card.querySelector("textarea").value.trim();
      if (q.options && !choice) { showToast("どれか一つ選んでください。"); return; }
      if (q.free === "required" && !text) { showToast("ひとことで構いません。なければ「なし」と書いてください。"); return; }
      session.pilot.answers[q.key] = { choice, text, shownAt, answeredAt: isoNow() };
      logEvent("pilot_answered", { key: q.key, choice, textLength: text.length });
      saveSession();
      step(index + 1);
    });
    afterShow();
  };
  const afterShow = (top = false) => {
    if (top) {   // 示す問いは縦に長い：見出しと説明が上に切れないよう、カードの上端に合わせる
      const toTop = () => els.chatStage.scrollTo({ top: Math.max(0, card.offsetTop - 12), behavior: "instant" });
      requestAnimationFrame(toTop); setTimeout(toTop, 350);
      return;
    }
    card.scrollIntoView({ block: "end" });
    // 問いの欄が下の案内の帯に隠れないよう、対話欄をいちばん下まで送る（文言は変えない）
    const toEnd = () => els.chatStage.scrollTo({ top: els.chatStage.scrollHeight, behavior: "instant" });
    requestAnimationFrame(toEnd); setTimeout(toEnd, 350);
  };
  const revealStep = (q, index) => {
    const shownAt = isoNow();
    markStimulusInChat(q);
    const group = (name, ask) => `<p class="pilot-sub"></p><div class="pilot-options" data-name="${name}">${ask.options.map((o) => `<label><input type="radio" name="pilot_${name}" value="${o}" /><span>${o}</span></label>`).join("")}</div>`;
    card.innerHTML = `<h3>${index + 1} / ${questions.length}　第${q.turn}回の回答</h3><p class="pilot-reveal-lead"></p><blockquote class="pilot-reveal-quote"><mark class="stim-mark"></mark></blockquote>`
      + group("then", PILOT_REVEAL_ASK.then)
      + `<div class="pilot-reveal-after" hidden><p class="pilot-reveal-explain"></p>` + group("want", PILOT_REVEAL_ASK.want)
      + `<label class="pilot-free"><span>よければ、ひとこと（任意）</span><textarea rows="2" maxlength="200"></textarea></label></div><button type="button">次へ</button>`;
    card.querySelector(".pilot-reveal-lead").textContent = PILOT_REVEAL_LEAD.replace("{n}", q.turn);
    card.querySelector(".pilot-reveal-explain").textContent = PILOT_REVEAL_CX[q.role];
    card.querySelector(".pilot-reveal-quote mark").textContent = q.head;
    const subs = card.querySelectorAll(".pilot-sub");
    subs[0].textContent = PILOT_REVEAL_ASK.then.text; subs[1].textContent = PILOT_REVEAL_ASK.want.text;
    card.querySelectorAll("input[name=pilot_then]").forEach((r) => r.addEventListener("change", () => {
      const after = card.querySelector(".pilot-reveal-after");
      if (after.hidden) { after.hidden = false; logEvent("pilot_reveal_explained", { turn: q.turn, then: r.value }); }
    }));
    logEvent("pilot_reveal_shown", { turn: q.turn, role: q.role, stimCode: q.stimCode });
    card.querySelector("button").addEventListener("click", () => {
      const then = card.querySelector("input[name=pilot_then]:checked")?.value || null;
      const want = card.querySelector("input[name=pilot_want]:checked")?.value || null;
      if (!then || !want) { showToast("二つの問いに、それぞれ一つ選んでください。"); return; }
      const text = card.querySelector("textarea").value.trim();
      session.pilot.answers[q.key] = { turn: q.turn, role: q.role, stimCode: q.stimCode, head: q.head, then, want, choice: `${then}／${want}`, text, shownAt, answeredAt: isoNow() };
      logEvent("pilot_answered", { key: q.key, choice: `${then}／${want}`, textLength: text.length });
      saveSession();
      step(index + 1);
    });
    afterShow(true);
  };
  questions.filter((q) => q.reveal && session.pilot.answers[q.key]).forEach(markStimulusInChat);   // 再読み込みのあとも印を残す
  step(Object.keys(session.pilot.answers).length);
}

function renderCompletion() {
  if (els.chatStage.querySelector(".completion-card")) return;
  if (PILOT) { renderPilotEnd(); return; }
  if (SCRIPT_ID && scriptData) { renderScriptEnd(); return; }
  const card = document.createElement("section");
  card.className = "completion-card";
  // flow2：ここで視線計測を止めると、参加者の前で別のソフトに切り替えることになる。止めずに振り返りへ進み、最後に実験者が止める。
  card.innerHTML = FLOW2
    ? "<h3>6回の対話が完了しました</h3><p>このまま、対話後の振り返りへ進んでください。</p><button type=\"button\">振り返りへ進む</button>"
    : "<h3>6回の対話が完了しました</h3><p>視線計測を停止してから、対話後の振り返りへ進んでください。</p><button type=\"button\">振り返りへ進む</button>";
  card.querySelector("button").addEventListener("click", openReflection);
  els.chatStage.append(card);
}

function openReflection() {
  session.status = "reflection";
  logEvent("reflection_opened");
  buildReflectionRows();
  showOnly(els.reflectionScreen);
}

function buildFivePointScale(name, statement, allowNA = false) {
  const fieldset = document.createElement("fieldset");
  fieldset.className = "review-question";
  const legend = document.createElement("legend");
  legend.textContent = statement;
  const options = document.createElement("div");
  options.className = "five-point-options";
  [1, 2, 3, 4, 5].forEach((value) => {
    const label = document.createElement("label");
    label.className = "five-point-option";
    label.innerHTML = `<input type="radio" name="${name}" value="${value}" aria-label="${value}" ${value === 1 ? "required" : ""}><span class="rating-dot" aria-hidden="true"></span><span class="rating-number">${value}</span>`;
    options.append(label);
  });
  const axis = document.createElement("div");
  axis.className = "five-point-axis";
  axis.innerHTML = "<span>1　全くそう思わない</span><span>5　とてもそう思う</span>";
  const scale = document.createElement("div");
  scale.className = "five-point-scale";
  scale.append(options, axis);
  if (allowNA) {
    const naRow = document.createElement("div");
    naRow.className = "five-point-na-row";
    naRow.innerHTML = `<label class="five-point-na"><input type="radio" name="${name}" value="${REVIEW_NA_VALUE}" aria-label="${REVIEW_NA_LABEL}"><span class="rating-dot" aria-hidden="true"></span><span class="rating-na-text">${REVIEW_NA_LABEL}</span></label>`;
    scale.append(naRow);
  }
  fieldset.append(legend, scale);
  return fieldset;
}

// 12/17 Claude（Codex：漏答定位・進捗）：回答数の表示（上に固定）と、未回答で送信したときに最初の未回答の項目へ移って枠で示す。
function setupReflectionProgress() {
  if (!AB_PROTOCOL) return;
  let bar = document.querySelector("#reflectionProgress");
  if (!bar) {
    bar = document.createElement("div");
    bar.id = "reflectionProgress";
    bar.className = "reflection-progress";
    bar.setAttribute("aria-live", "polite");
    els.reflectionForm.prepend(bar);
    // 12/17 c11：ここで <style> を足していたが、CSP（style-src 'self'）で効いていなかった（上に固定の帯・未回答の枠が出ていなかった）。styles.css に移した
    els.reflectionForm.addEventListener("change", (e) => { if (REVIEW_26) review26OnChange(e); updateReflectionProgress(); saveReflectionDraft(); });
    els.reflectionForm.addEventListener("input", (e) => { if (e.target.matches("textarea")) saveReflectionDraft(true); });
    // 12/17 c2（Codex 04:36）：ブラウザの吹き出しとスクロールは使わず、最初の未回答の項目を、問いと選択肢が両方見える位置（中央）に一度だけ移す
    let lastInvalidAt = 0;
    els.reflectionForm.addEventListener("invalid", (event) => {
      event.preventDefault();
      const now = Date.now();
      if (now - lastInvalidAt < 400) return;   // 一度の送信で、未回答の項目ごとに invalid が来る
      lastInvalidAt = now;
      const qs = [...els.reflectionForm.querySelectorAll(".review-question")];
      qs.forEach((q) => q.classList.toggle("missing", !q.querySelector("input:checked")));
      const missing = qs.filter((q) => !q.querySelector("input:checked"));
      if (!missing.length) return;
      updateReflectionProgress();
      missing[0].scrollIntoView({ block: "center", behavior: "instant" });
      missing[0].querySelector("input")?.focus({ preventScroll: true });
      flashBox(missing[0]);   // 12/17 c11：移った先の枠を二度光らせる
      logEvent("reflection_submit_incomplete", { missing: missing.length, first: missing[0].querySelector("input")?.name || null });
    }, true);
  }
  setTimeout(updateReflectionProgress, 0);
}
function updateReflectionProgress() {
  const bar = document.querySelector("#reflectionProgress");
  if (!bar) return;
  if (REVIEW_26) { review26Progress(bar); return; }
  const qs = [...els.reflectionForm.querySelectorAll(".review-question")];
  qs.forEach((q) => { if (q.querySelector("input:checked")) q.classList.remove("missing"); });
  const done = qs.filter((q) => q.querySelector("input:checked")).length;
  const flagged = qs.filter((q) => q.classList.contains("missing"));
  const where = [...new Set(flagged.map((q) => { const m = (q.querySelector("input")?.name || "").match(/_(\d+)$/); return m ? `第${m[1]}回` : "全体の質問"; }))];
  bar.textContent = `回答済み ${done} / ${qs.length}` + (where.length ? `　${where.join("・")}に未回答があります` : "");
  bar.classList.toggle("has-missing", where.length > 0);
}
// 12/17 c2（Codex 04:30・04:36）：振り返りの途中の答えを、この会話・この問いの版に限って保存し、再読み込みのあとに戻す。送信したら消す。
let reflectionDraftTimer = null;
function saveReflectionDraft(debounce = false) {
  if (!AB_PROTOCOL || !session || session.status !== "reflection") return;
  const run = () => {
    const values = {};
    els.reflectionForm.querySelectorAll("input[type=radio]:checked").forEach((r) => {
      values[r.name] = r.value === REVIEW_NA_VALUE ? REVIEW_NA_VALUE : Number(r.value);
    });
    const texts = {};
    els.reflectionForm.querySelectorAll("textarea").forEach((t) => { if (t.name) texts[t.name] = t.value; });
    session.reflectionDraft = { sessionId: session.sessionId, itemTextVersion: REVIEW_ITEM_TEXT_VERSION, frontend: FRONTEND_VERSION, savedAt: isoNow(), values, texts,
      ...(REVIEW_26 && review26State ? { itemBook: REVIEW_ITEM_BOOK, page: review26Page, h2First: review26State.h2First, h2Changes: review26State.h2Changes, pageLog: review26State.pageLog } : {}) };
    saveSession();
  };
  clearTimeout(reflectionDraftTimer);
  if (debounce) reflectionDraftTimer = setTimeout(run, 400); else run();
}
// c3（Codex 05:51）：入力欄から離れずに再読み込み・閉じたときも、待ちの 400ms を飛ばしてすぐ保存する
window.addEventListener("pagehide", () => { if (reflectionDraftTimer) { clearTimeout(reflectionDraftTimer); reflectionDraftTimer = null; saveReflectionDraft(false); } });
window.addEventListener("beforeunload", () => { if (reflectionDraftTimer) { clearTimeout(reflectionDraftTimer); reflectionDraftTimer = null; saveReflectionDraft(false); } });
function restoreReflectionDraft() {
  const d = session?.reflectionDraft;
  if (!AB_PROTOCOL || !d || session.reflection || d.sessionId !== session.sessionId || d.itemTextVersion !== REVIEW_ITEM_TEXT_VERSION) return false;
  if ((d.itemBook || null) !== REVIEW_ITEM_BOOK) return false;   // AB31：題本の違う下書きは使わない
  Object.entries(d.values || {}).forEach(([name, v]) => { const r = els.reflectionForm.querySelector(`input[name="${name}"][value="${v}"]`); if (r) r.checked = true; });
  Object.entries(d.texts || {}).forEach(([name, v]) => { const t = els.reflectionForm.elements[name]; if (t && "value" in t) t.value = v; });
  logEvent("reflection_draft_restored", { answered: Object.keys(d.values || {}).length, ...(REVIEW_26 ? { page: d.page || 1 } : {}) });
  if (REVIEW_26) { review26InitState(d); showReview26Page(d.page || 1, "restore"); }
  updateReflectionProgress();
  return true;
}

// ===== 12/18 AB31：26 問・3 画面（1 → 17 → 8）の振り返り =====
// 次へは表示中の画面だけを確かめる。保存は 3 画面目で 26 問すべてを確かめ、漏れがあればその画面へ戻す。
// 画面は hidden で隠すだけ（disabled にしない）ので、隠れた画面の答えも FormData に入る。form は noValidate（隠れた必須項目が送信を止めないように）。
let review26Page = 1;
let review26State = null;
function review26InitState(from) {
  review26State = {
    h2First: from?.h2First || null,
    h2Changes: Array.isArray(from?.h2Changes) ? from.h2Changes.slice(-50) : [],
    pageLog: Array.isArray(from?.pageLog) ? from.pageLog.slice(-200) : []
  };
}
function review26Value(field) {
  const r = els.reflectionForm.querySelector(`input[name="${field}"]:checked`);
  if (!r) return null;
  if (r.value === REVIEW_NA_VALUE) return REVIEW_26_ITEMS.some((it) => it.field === field && it.allowNA) ? REVIEW_NA_VALUE : null;
  const n = Number(r.value);
  return Number.isFinite(n) && n >= 1 && n <= 5 ? n : null;
}
function review26Scale(item) {
  const fs = buildFivePointScale(item.field, item.text, item.allowNA);
  fs.dataset.reviewNo = String(item.no);
  fs.dataset.reviewPage = String(item.page);
  const legend = fs.querySelector("legend");   // legend は display: contents なので、番号と文を一つの span にまとめて一つの格子の欄にする
  const wrap = document.createElement("span");
  wrap.className = "review-q-text";
  const no = document.createElement("span");
  no.className = "review-no";
  no.textContent = String(item.no).padStart(2, "0");
  wrap.append(no, document.createTextNode(item.text));
  legend.replaceChildren(wrap);
  return fs;
}
function review26Missing(page) {
  return [...els.reflectionForm.querySelectorAll(`.review-question[data-review-page="${page}"]`)].filter((q) => !q.querySelector("input:checked"));
}
function review26FlagMissing(miss, page, why) {
  miss.forEach((q) => q.classList.add("missing"));
  updateReflectionProgress();
  miss[0].scrollIntoView({ block: "center", behavior: "instant" });
  miss[0].querySelector("input")?.focus({ preventScroll: true });
  flashBox(miss[0]);
  logEvent(why, { page, missing: miss.length, first: miss[0].querySelector("input")?.name || null });
}
function showReview26Page(n, how) {
  const from = review26Page;
  review26Page = Math.min(3, Math.max(1, Number(n) || 1));
  const done = Boolean(session?.reflection);
  els.reflectionForm.querySelectorAll(".review-page").forEach((sec) => { sec.hidden = !done && sec.dataset.page !== String(review26Page); });
  els.reflectionForm.querySelectorAll(".review-nav").forEach((nav) => { nav.hidden = done; });
  const actions = els.reflectionForm.querySelector(".reflection-actions");
  if (actions) actions.hidden = !done;   // 保存後は「完全ログを書き出す」だけが残る
  if (!done && review26State) {
    review26State.pageLog.push({ page: review26Page, from, how, at: isoNow() });
    logEvent("reflection_page_shown", { page: review26Page, from, how });
  }
  updateReflectionProgress();
  window.scrollTo(0, 0);
  if (els.reflectionScreen) els.reflectionScreen.scrollTop = 0;
  if (!done) saveReflectionDraft();
}
function review26Next(page) {
  const miss = review26Missing(page);
  if (miss.length) { review26FlagMissing(miss, page, "reflection_page_incomplete"); return; }
  if (page === 1 && review26State && !review26State.h2First) {
    const v = review26Value("delegationBoundary");
    review26State.h2First = { value: v, at: isoNow() };
    logEvent("reflection_h2_first_pass", { value: v });
  }
  showReview26Page(page + 1, "next");
}
function review26OnChange(e) {
  if (!review26State || e?.target?.name !== "delegationBoundary" || !review26State.h2First) return;
  const v = review26Value("delegationBoundary");
  review26State.h2Changes.push({ value: v, at: isoNow(), page: review26Page });
  logEvent("reflection_h2_changed", { value: v, first: review26State.h2First.value, page: review26Page });
}
function review26Progress(bar) {
  const all = [...els.reflectionForm.querySelectorAll(".review-question[data-review-no]")];
  const done = all.filter((q) => q.querySelector("input:checked")).length;
  all.forEach((q) => { if (q.querySelector("input:checked")) q.classList.remove("missing"); });
  const here = all.filter((q) => q.dataset.reviewPage === String(review26Page));
  const flagged = here.filter((q) => q.classList.contains("missing")).map((q) => q.dataset.reviewNo);
  bar.textContent = `${review26Page} / 3　回答済み ${done} / ${REVIEW_26_ITEMS.length}`
    + (flagged.length ? `　このページの ${flagged.map((x) => x.padStart(2, "0")).join("・")} が未回答です` : "");
  bar.classList.toggle("has-missing", flagged.length > 0);
}
function buildReflection26() {
  const form = els.reflectionForm;
  form.noValidate = true;
  form.classList.add("review-26");
  form.querySelectorAll(".prep-lead").forEach((node) => { node.hidden = true; });
  ["turningPoint", "delegationTurningPoint"].forEach((name) => form.querySelector(`textarea[name="${name}"]`)?.closest("label")?.remove());   // この題本に自由記述は無い
  document.querySelector("#overallLead")?.remove();
  els.reflectionRows.replaceChildren();
  els.overallScaleRows.replaceChildren();
  if (!form.querySelector(".review-page")) {
    const actions = form.querySelector(".reflection-actions");
    const overall = form.querySelector(".overall-review");
    [1, 2, 3].forEach((n) => {
      const sec = document.createElement("section");
      sec.className = "review-page";
      sec.dataset.page = String(n);
      const head = document.createElement("div");
      head.className = "review-page-head";
      head.innerHTML = `<span class="review-page-count">${n} / 3</span><h2></h2><p></p>`;
      head.querySelector("h2").textContent = REVIEW_26_PAGES[n].title;
      head.querySelector("p").textContent = REVIEW_26_PAGES[n].lead;
      sec.append(head);
      if (n === 1) { const box = document.createElement("div"); box.id = "review26Page1"; sec.append(box); }
      if (n === 2) sec.append(els.reflectionRows);
      if (n === 3) {
        if (overall) sec.append(overall); else sec.append(els.overallScaleRows);
        const end = document.createElement("p"); end.className = "review-end-note"; end.textContent = "これで26問です。"; sec.append(end);
      }
      const nav = document.createElement("div");
      nav.className = "review-nav";
      if (n > 1) {
        const b = document.createElement("button"); b.type = "button"; b.className = "ghost-button review-back"; b.textContent = "← 戻る";
        b.addEventListener("click", () => showReview26Page(n - 1, "back")); nav.append(b);
      }
      if (REVIEW_26_PAGES[n].next) {
        const b = document.createElement("button"); b.type = "button"; b.className = "primary-button review-next"; b.textContent = REVIEW_26_PAGES[n].next;
        b.addEventListener("click", () => review26Next(n)); nav.append(b);
      } else {
        const submit = actions.querySelector('button[type="submit"]');   // 3 画面目：「戻る」と同じ行に保存のボタンを置く（form の中なので送信はそのまま）
        if (submit) { submit.classList.add("review-next"); nav.append(submit); }
      }
      sec.append(nav);
      actions.before(sec);
    });
  }
  const p1 = form.querySelector("#review26Page1");
  p1.replaceChildren(...REVIEW_26_ITEMS.filter((it) => it.page === 1).map(review26Scale));
  [2, 3, 4, 5, 6].forEach((turn) => {
    const card = document.createElement("section");
    card.className = "review-turn-card";
    card.dataset.turn = String(turn);
    const heading = document.createElement("h2");
    heading.textContent = turn === 6 ? "第6回（最終回）" : `第${turn}回`;
    card.append(heading);
    if (turn === 6) { const hint = document.createElement("p"); hint.className = "review-turn-hint"; hint.textContent = "この回については、次の1問だけお答えください。"; card.append(hint); }
    const exchange = document.createElement("div");
    exchange.className = "review-exchange";
    exchange.innerHTML = `<section class="review-user"><small>自分の入力</small><p></p></section><section class="review-ai"><small>AIの回答</small><p></p></section>`;
    exchange.querySelector(".review-user p").textContent = session.rounds[turn - 1]?.userText || "";
    exchange.querySelector(".review-ai p").textContent = session.rounds[turn - 1]?.aiText || "";
    card.append(exchange);
    REVIEW_26_ITEMS.filter((it) => it.turn === turn).forEach((it) => card.append(review26Scale(it)));
    els.reflectionRows.append(card);
  });
  REVIEW_26_ITEMS.filter((it) => it.page === 3).forEach((it) => els.overallScaleRows.append(review26Scale(it)));
  setupReflectionProgress();
  if (session.reflection) {   // 保存後に開いたとき：保存した答えを全画面まとめて表示し、変更できないようにする
    const ref = session.reflection;
    const saved = (it) => it.turn ? (ref.rounds || []).find((r) => r.turn === it.turn)?.[it.key] : ref[it.key];
    REVIEW_26_ITEMS.forEach((it) => { const v = saved(it); const el = form.elements[it.field]; if (el && v != null) el.value = String(v); });
    form.querySelectorAll("input,select,textarea").forEach((item) => { item.disabled = true; });
    els.reflectionExport.hidden = false;
    showReview26Page(3, "saved_view");
    return;
  }
  if (!restoreReflectionDraft()) { review26InitState(null); review26Page = 1; showReview26Page(1, "open"); }
}
function submitReflection26() {
  if (!session || session.reflection || session.status !== "reflection") return;   // 26/26 は一度だけ保存する
  for (const page of [1, 2, 3]) {
    const miss = review26Missing(page);
    if (miss.length) {
      if (review26Page !== page) showReview26Page(page, "jump_missing");
      review26FlagMissing(miss, page, "reflection_submit_incomplete");
      return;
    }
  }
  const byField = Object.fromEntries(REVIEW_26_ITEMS.map((it) => [it.field, review26Value(it.field)]));
  const answeredCount = REVIEW_26_ITEMS.filter((it) => byField[it.field] !== null).length;
  if (answeredCount !== REVIEW_26_ITEMS.length) return;
  const rounds = [2, 3, 4, 5].map((turn) => ({ turn, ...Object.fromEntries(REVIEW_26_TURN_KEYS.map((k) => [k, byField[`${k}_${turn}`]])) }))
    .concat([{ turn: 6, reflected: byField.reflected_6 }]);
  const overall = Object.fromEntries(REVIEW_26_OVERALL_KEYS.map((k) => [k, byField[k]]));
  const naFields = REVIEW_26_ITEMS.filter((it) => it.allowNA).map((it) => it.field);
  const st = review26State || { h2First: null, h2Changes: [], pageLog: [] };
  const h2First = st.h2First || { value: overall.delegationBoundary, at: null };
  session.reflection = {
    completedAt: isoNow(),
    version: "v2",
    itemBook: REVIEW_ITEM_BOOK,
    itemTextVersion: REVIEW_ITEM_TEXT_VERSION,
    itemCount: REVIEW_26_ITEMS.length,
    pages: [1, 17, 8],
    items: REVIEW_26_ITEMS.map((it) => ({ ...it })),
    itemTexts: Object.fromEntries(REVIEW_26_ITEMS.map((it) => [it.key, it.text])),
    naOptionLabel: REVIEW_NA_LABEL,
    naKeys: naFields,
    naCount: naFields.filter((f) => byField[f] === REVIEW_NA_VALUE).length,
    answeredCount,
    numericCount: REVIEW_26_ITEMS.filter((it) => typeof byField[it.field] === "number").length,
    turnItemKeys: REVIEW_26_TURN_KEYS,
    turnItemTurns: [2, 3, 4, 5],
    finalTurnItemKeys: REVIEW_26_FINAL_KEYS,
    finalTurn: 6,
    overallKeys: REVIEW_26_OVERALL_KEYS,
    freeTextItems: [],   // この題本に自由記述は無い（turningPoint・delegationTurningPoint のキーも作らない）
    rounds,
    ...overall,
    delegationBoundaryFirst: h2First.value,
    delegationBoundaryFirstAt: h2First.at,
    delegationBoundaryFinal: overall.delegationBoundary,
    delegationBoundaryChanged: h2First.value !== overall.delegationBoundary,
    delegationBoundaryChanges: st.h2Changes,
    pageLog: st.pageLog
  };
  clearTimeout(reflectionDraftTimer); reflectionDraftTimer = null;
  delete session.reflectionDraft;
  session.status = AFTER_V2 ? "waiting" : "debrief";
  logEvent("blind_reflection_completed", { itemBook: REVIEW_ITEM_BOOK, answered: answeredCount, na: session.reflection.naCount });
  if (AFTER_V2) logEvent("wait_for_interview_opened");
  saveSession();
  els.reflectionForm.querySelectorAll("input,select,textarea,button.review-next,button.review-back").forEach((item) => { item.disabled = true; });
  els.reflectionExport.hidden = false;
  if (AFTER_V2) { showOnly(waitScreenElement()); return; }
  showOnly(els.debriefScreen);
  showToast("振り返りを保存しました。続いて、実験の仕組みを説明します。");
}

function buildReflectionRows() {
  if (REVIEW_26) { buildReflection26(); return; }
  if (CX_VARIANT) {   // 12/6：cx の版は第5回も見返す（説明の文の回の並びも合わせる）
    els.reflectionScreen.querySelectorAll(".prep-lead, label > span").forEach((node) => {
      if (node.textContent.includes("第2・3・4・6回")) node.textContent = node.textContent.replaceAll("第2・3・4・6回", "第2〜6回");
    });
  }
  els.reflectionRows.replaceChildren();
  els.overallScaleRows.replaceChildren();
  setupReflectionProgress();
  if (AB_PROTOCOL && !document.querySelector("#overallLead")) {   // c4（Codex 09:53、候補）：回ごとの問いと全体の問いの区切り
    const lead = document.createElement("h2"); lead.id = "overallLead"; lead.className = "overall-lead";
    lead.textContent = "ここからは、やり取り全体についてお答えください";
    els.overallScaleRows.before(lead);
  }
  REVIEW_OVERALL_ITEMS.forEach(([name, label]) => els.overallScaleRows.append(
    buildFivePointScale(name, label, Boolean(AB_PROTOCOL && REVIEW_CARD_NA_KEYS.has(name)))
  ));
  const prompts = REVIEW_TURN_ITEMS;
  REVIEW_TURNS.forEach((turn) => {
    const card = document.createElement("section");
    card.className = "review-turn-card";
    const userText = session.rounds[turn - 1].userText || "";
    const answer = session.rounds[turn - 1].aiText || "";
    const heading = document.createElement("h2");
    heading.textContent = `対話 ${turn}：入力とAIの回答`;
    const exchange = document.createElement("div");
    exchange.className = "review-exchange";
    exchange.innerHTML = `<section class="review-user"><small>対話 ${turn}で自分が入力した内容</small><p></p></section><section class="review-ai"><small>その入力に対するAIの回答</small><p></p></section>`;
    exchange.querySelector(".review-user p").textContent = userText;
    exchange.querySelector(".review-ai p").textContent = answer;
    card.append(heading, exchange);
    prompts.forEach(([name, label]) => card.append(buildFivePointScale(`${name}_${turn}`, label)));
    els.reflectionRows.append(card);
  });
  if (session.reflection) {
    session.reflection.rounds.forEach((review) => {
      Object.entries(review).forEach(([key, value]) => {
        if (key === "turn") return;
        const input = els.reflectionForm.elements[`${key}_${review.turn}`];
        if (input) input.value = value;
      });
    });
    REVIEW_OVERALL_ITEMS.forEach(([name]) => {
      if (els.reflectionForm.elements[name] && session.reflection[name] != null) els.reflectionForm.elements[name].value = String(session.reflection[name]);
    });
    if (els.reflectionForm.elements.turningPoint) els.reflectionForm.elements.turningPoint.value = session.reflection.turningPoint || "";   // AB31：欄が無い版でも止まらない
    if (els.reflectionForm.elements.delegationTurningPoint) els.reflectionForm.elements.delegationTurningPoint.value = session.reflection.delegationTurningPoint || "";
    els.reflectionForm.querySelectorAll("input,select,textarea").forEach((item) => { item.disabled = true; });
    els.reflectionExport.hidden = false;
  } else {
    restoreReflectionDraft();
  }
  if (AB_PROTOCOL) {   // 12/17 c2（候補）：自由記述の二問は任意と明示する。空欄と「なし」は記録で区別される
    els.reflectionForm.querySelectorAll("label > span").forEach((node) => {
      if (node.textContent.includes("（なければ「なし」）")) node.textContent = node.textContent.replace("（なければ「なし」）", "（任意。特になければ空欄のままでかまいません）");
    });
  }
}

function updateCharCount() { els.charCount.textContent = `${els.messageInput.value.length} / 500`; }
function updateAnchorState() {
  const scenarioSelected = Boolean(els.anchorForm.querySelector('input[name="scenario"]:checked'));
  const textLength = els.anchorText.value.trim().length;
  const ivs = INTERVIEW && els.anchorForm.querySelector(".interview-q") ? interviewStatus(els.anchorForm) : null;
  const ready = ivs ? ivs.ready : DEFINE_TASK ? (scenarioSelected && readDefineTask(els.anchorForm).ready)
    : scenarioSelected && textLength >= 4 && (!PRECHOICE || prechoicePicked.length === 2)
    && (!SCENE || (els.anchorForm.querySelector('input[name="prechoice_scene"]')?.value || "").trim().length >= 2);
  els.anchorCharCount.textContent = `${els.anchorText.value.length} / 160`;
  els.startTask.disabled = !ready;
  els.startTaskHint.textContent = ready
    ? (AB_PROTOCOL ? "準備できました。練習に進めます。" : "準備できました。対話を開始できます。")
    : ivs ? ivs.hint : INTERVIEW ? INTERVIEW_TEXT.hint : DEFINE_TASK ? DEFINE_TASK_TEXT.hint : "場面を一つ選び、目指す雰囲気と夕食後の目標を一文で入力してください。";
  els.startTaskHint.classList.toggle("ready", ready);
  els.startTaskHint.classList.toggle("warn", Boolean(ivs) && !ready);
}
function autoResize() {
  els.messageInput.style.height = "auto";
  els.messageInput.style.height = `${Math.min(els.messageInput.scrollHeight, 116)}px`;
}
function showToast(message) {
  els.toast.textContent = message;
  els.toast.classList.add("show");
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => els.toast.classList.remove("show"), 4200);
}
function escapeHtml(value) {
  return String(value).replace(/[&<>'"]/g, (char) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", "'": "&#39;", '"': "&quot;" })[char]);
}


// ---- AB19（Codex 12/17 14:38）：完了後の記録の保管確認 ----------------------------------------
// 「説明を確認しました」＝説明の確認だけ。書き出しの要求・実際のファイルでの確認・データ利用の意向・片付けを別々に記録する。
// 正式の A/B（AB_PROTOCOL）では、保管確認が済むまで端末内の記録を消さない・上書きしない。片付けは実験者の操作だけ（参加者の画面には出さない）。
const TAB_ID = `tab-${Date.now().toString(36)}-${Math.random().toString(36).slice(2, 8)}`;
let lockTimer = null;
let custodyView = null;   // 再読み込みの後など、いまの対話でない記録を保管確認の画面で開いているとき
function lockKey() { return `${entryStorageKey()}__lock`; }
function readLock() { try { return JSON.parse(localStorage.getItem(lockKey()) || "null"); } catch { return null; } }
function lockHeldElsewhere() {
  const l = readLock();
  return Boolean(l && l.tab !== TAB_ID && Date.now() - Number(l.at || 0) < 15000);
}
function acquireLock() {
  if (!AB_PROTOCOL) return true;
  if (lockHeldElsewhere()) return false;
  const beat = () => { try { if (!lockHeldElsewhere()) localStorage.setItem(lockKey(), JSON.stringify({ tab: TAB_ID, at: Date.now(), sessionId: session?.sessionId || "" })); } catch { /* ignore */ } };
  beat();
  clearInterval(lockTimer);
  lockTimer = setInterval(beat, 5000);
  return true;
}
function releaseLock() {
  clearInterval(lockTimer);
  try { if (readLock()?.tab === TAB_ID) localStorage.removeItem(lockKey()); } catch { /* ignore */ }
}
window.addEventListener("pagehide", releaseLock);
function custodyOf(s0) {
  if (!s0.custody || typeof s0.custody !== "object") s0.custody = { exports: [] };
  if (!Array.isArray(s0.custody.exports)) s0.custody.exports = [];
  return s0.custody;
}
function storedRaw(key = entryStorageKey()) { try { return JSON.parse(localStorage.getItem(key) || "null"); } catch { return null; } }
function holdKeys() {
  const out = [];
  for (let i = 0; i < localStorage.length; i += 1) {
    const k = localStorage.key(i);
    if (k && (k.startsWith(`${entryStorageKey()}__hold_`) || k.startsWith(`${entryStorageKey()}__archived_`))) out.push(k);
  }
  return out.sort();
}
// 12/17 c10（孔 19:02）：端末内の控え（保留・旧版の写し）は 5 件まで（一日の最多の人数）。片付けるまで消さない。
const BACKUP_LIMIT = 5;
function backupCount() { return holdKeys().filter((k) => !storedRaw(k)?.custody?.clearedAt).length; }
function backupFull() { return backupCount() >= BACKUP_LIMIT; }
function backupFullToast() {
  showToast(`端末内の控えが ${BACKUP_LIMIT} 件あります。始める前に、実験者は Ctrl+Shift+E で書き出し・照合して片付けてください。`);
}
function writeCustodyRecord(s0) {
  // いまの対話でない記録（主の置き場所か保留の置き場所）に、保管の記録だけを書き足す。sessionId が違えば書かない
  const keys = [entryStorageKey(), ...holdKeys()];
  for (const k of keys) {
    const cur = storedRaw(k);
    if (cur && cur.sessionId === s0.sessionId) {
      cur.custody = s0.custody;
      try { localStorage.setItem(k, JSON.stringify(cur)); return true; } catch { showToast("端末の保存領域に書けませんでした。画面を閉じずに書き出したファイルを保管してください。"); return false; }
    }
  }
  return false;
}
function custodyNote(s0, kind, source, persist = true) {
  if (!s0) return;
  const c = custodyOf(s0);
  c.exports.push({ kind, source, at: isoNow() });
  if (s0 === session) { if (persist) saveSession(); }
  else writeCustodyRecord(s0);
}
function custodyPending(s0) {
  // 片付けが済んでいない完了済みの記録か（正式の A/B だけ）
  return Boolean(AB_PROTOCOL && s0 && s0.status === "finished" && !s0.custody?.clearedAt);
}
function pidTail(s0) { const p = String(s0?.participantId || ""); return p.length > 4 ? `…${p.slice(-4)}` : p; }
function custodyLedger(entry) {
  const key = `${STORAGE_KEY}__ledger`;
  try {
    const list = JSON.parse(localStorage.getItem(key) || "[]");
    list.push(entry);
    localStorage.setItem(key, JSON.stringify(list.slice(-200)));
  } catch { /* ignore */ }
}
function holdStoredRecord(reason) {
  // 主の置き場所にある記録を、消さずに保留の置き場所へ移す（未完了で打ち切った記録、データ利用が未確認の記録）
  const k = entryStorageKey();
  const raw = localStorage.getItem(k);
  if (!raw) return null;
  const cur = storedRaw(k) || {};
  const holdKey = `${k}__hold_${safeName(cur.sessionId || Date.now())}`;
  try {
    const c = cur.custody && typeof cur.custody === "object" ? cur.custody : { exports: [] };
    c.heldAt = isoNow(); c.heldReason = reason;
    cur.custody = c;
    localStorage.setItem(holdKey, JSON.stringify(cur));
    localStorage.removeItem(k);
  } catch { showToast("保留の置き場所に書けませんでした。元の記録はそのまま残しています。"); return null; }
  custodyLedger({ at: isoNow(), action: "hold", reason, participantId: cur.participantId || "", sessionId: cur.sessionId || "", status: cur.status || "" });
  return holdKey;
}
function custodyTargets() {
  const out = [];
  if (session && custodyPending(session)) out.push({ key: entryStorageKey(), rec: session, live: true });
  else {
    const main = storedRaw();
    if (main && custodyPending(main)) out.push({ key: entryStorageKey(), rec: main, live: false });
  }
  holdKeys().forEach((k) => { const r = storedRaw(k); if (r && !r.custody?.clearedAt) out.push({ key: k, rec: r, live: false, held: true }); });
  return out;
}
function parseCsv(text) {
  // 引用符の中の改行・カンマを含む CSV を行ごとに読む（12/17：入力の改行で照合が必ず失敗していた）
  const rows = []; let row = []; let cell = ""; let q = false;
  const t = String(text || "").replace(/^\uFEFF/, "");
  for (let i = 0; i < t.length; i += 1) {
    const ch = t[i];
    if (q) {
      if (ch === '"') { if (t[i + 1] === '"') { cell += '"'; i += 1; } else q = false; }
      else cell += ch;
    } else if (ch === '"') q = true;
    else if (ch === ",") { row.push(cell); cell = ""; }
    else if (ch === "\r") { /* 次の \n で行を閉じる */ }
    else if (ch === "\n") { row.push(cell); rows.push(row); row = []; cell = ""; }
    else cell += ch;
  }
  if (cell !== "" || row.length) { row.push(cell); rows.push(row); }
  return rows.filter((r) => r.length > 1 || r[0] !== "");
}
function verifyRecordObject(rec, j) {
  if (!j || j.sessionId !== rec.sessionId) return { ok: false, why: "別の記録のファイルです（sessionId が違う）" };
  const a = (rec.rounds || []).map((r) => r.userText || ""), b = (j.rounds || []).map((r) => r.userText || "");
  if (a.length !== b.length || a.some((x, i) => x !== b[i])) return { ok: false, why: "対話の回数か入力が端末内の記録と違います" };
  if (JSON.stringify(j.reflection || null) !== JSON.stringify(rec.reflection || null)) return { ok: false, why: "振り返りの答えが端末内の記録と違います" };
  return { ok: true, rounds: b.length };
}
function verifyCsvText(rec, text) {
  const rows = parseCsv(text);
  const head = rows[0] || [];
  const iSid = head.indexOf("session_id");
  if (iSid < 0) return { ok: false, why: "時間ログの CSV ではありません" };
  const body = rows.slice(1);
  if (body.some((r) => r[iSid] !== rec.sessionId)) return { ok: false, why: "別の記録の行があります" };
  if (body.length !== (rec.rounds || []).length) return { ok: false, why: "行の数が対話の回数と違います" };
  return { ok: true, rounds: body.length };
}
async function verifyCustodyFile(rec, file, kind) {
  const text = await file.text();
  if (kind === "json") {
    let j; try { j = JSON.parse(text); } catch { return { ok: false, why: "JSON として読めません" }; }
    return verifyRecordObject(rec, j);
  }
  return verifyCsvText(rec, text);
}
// 12/17 使用者：保留の記録も含め、すべての記録を書き出してバックアップしてからでないと消せないようにする。
// まとめファイル（記録の全文＋時間ログ CSV＋台帳）を一つで書き出し、外付け HDD に置いたそのファイルを選んで照合する。
function custodyBundle(targets) {
  let ledger = [];
  try { ledger = JSON.parse(localStorage.getItem(`${STORAGE_KEY}__ledger`) || "[]"); } catch { /* ignore */ }
  return {
    kind: "aitest-backup", version: 1, createdAt: isoNow(), frontendVersion: FRONTEND_VERSION, protocol: PROTOCOL || "",
    records: targets.map((t) => ({ storageKey: t.key, held: Boolean(t.held), heldReason: t.rec.custody?.heldReason || "",
      status: t.rec.status || "", participantId: t.rec.participantId || "", sessionId: t.rec.sessionId || "",
      record: t.rec, timingCsv: csvTextOf(t.rec) })),
    ledger
  };
}
function exportCustodyBundle() {
  const targets = custodyTargets();
  if (!targets.length) return;
  const stamp = new Date().toISOString().replace(/[-:]/g, "").replace(/\..*/, "");
  download(JSON.stringify(custodyBundle(targets), null, 2), `aitest_backup_${stamp}.json`, "application/json");
  targets.forEach((t) => custodyNote(t.live ? session : t.rec, "bundle", "custody"));
  custodyLedger({ at: isoNow(), action: "bundle_export", count: targets.length, sessionIds: targets.map((t) => t.rec.sessionId || "") });
}
async function verifyCustodyBundle(file) {
  let j; try { j = JSON.parse(await file.text()); } catch { return { ok: false, why: "JSON として読めません", results: [] }; }
  if (!j || j.kind !== "aitest-backup" || !Array.isArray(j.records)) return { ok: false, why: "まとめファイルではありません", results: [] };
  const results = custodyTargets().map((t) => {
    const item = j.records.find((r) => r.sessionId === t.rec.sessionId);
    if (!item) return { t, ok: false, why: "このファイルに入っていません" };
    const r1 = verifyRecordObject(t.rec, item.record);
    if (!r1.ok) return { t, ok: false, why: r1.why };
    const r2 = verifyCsvText(t.rec, item.timingCsv);
    if (!r2.ok) return { t, ok: false, why: `時間ログ：${r2.why}` };
    return { t, ok: true };
  });
  return { ok: results.every((r) => r.ok), results };
}
function custodyBackedUp(c) {
  // 書き出したファイルで照合済み（JSON と CSV、またはまとめファイル）で、外付け HDD への保存を実験者が確かめたもの
  const v = c?.verified || {};
  return Boolean(((v.json && v.csv) || v.bundle) && c?.backupAt);
}
function renderCustodyPanel() {
  let box = $("#custodyPanel");
  const dlgCard = els.dialog.querySelector(".experimenter-card");
  if (!box) {
    box = document.createElement("section");
    box.id = "custodyPanel";
    box.className = "custody-panel";
    dlgCard.insertBefore(box, dlgCard.querySelector(".dialog-actions"));
  }
  const targets = custodyTargets();
  if (!AB_PROTOCOL || !targets.length) { box.hidden = true; box.innerHTML = ""; return; }
  box.hidden = false;
  const fmt = (t) => (t ? new Date(t).toLocaleString("ja-JP", { hour12: false }) : "—");
  const bundleBox = `<div class="custody-item custody-bundle">
      <p><b>まとめてバックアップ</b>（下の ${targets.length} 件。保留中の記録も含みます）</p>
      <div class="custody-row"><button type="button" data-act="bundle">すべての記録をまとめて書き出す</button></div>
      <div class="custody-row"><label>外付け HDD に保存したまとめファイルを選んで照合 <input type="file" accept=".json,application/json" data-act="vbundle"></label></div>
      <div class="custody-row"><label><input type="checkbox" data-act="bundleok" ${targets.some((t) => t.rec.custody?.verified?.bundle) && targets.filter((t) => t.rec.custody?.verified?.bundle).every((t) => t.rec.custody?.backupAt) ? "checked disabled" : ""}> 照合したまとめファイルを、暗号化した外付け HDD に保存した</label></div>
      <p class="custody-msg" data-bmsg></p>
      <p><small>片付け（端末から消す）は、どの記録も「ファイルで照合済み」かつ「外付け HDD に保存した」になってからです。撤回の記録も同じで、バックアップ側の削除は撤回の手順で行います。</small></p></div>`;
  box.innerHTML = `<h3>記録の保管確認（完了・保留。バックアップして片付けるまで、この端末の記録は消えません）</h3>` + bundleBox + targets.map((t, i) => {
    const c = t.rec.custody || {};
    const ex = (c.exports || []);
    const last = (k) => { const e = ex.filter((x) => x.kind === k); return e.length ? `${e.length} 回（最後 ${fmt(e[e.length - 1].at)}）` : "まだ"; };
    const v = c.verified || {};
    return `<div class="custody-item" data-i="${i}">
      <p><b>番号 ${escapeHtml(pidTail(t.rec))}</b>　条件 ${escapeHtml(t.rec.condition || "")}　${t.held ? (String(t.key).includes("__archived_") ? "控え（旧版）" : (t.rec.custody?.heldReason === "kept_backup" ? "控え（完了）" : "保留中")) : (t.live ? "いまの記録" : "前回の記録")}　完了 ${escapeHtml(fmt(t.rec.completedAt || t.rec.debriefAcknowledgedAt))}</p>
      <p>説明の確認：${escapeHtml(fmt(t.rec.debriefAcknowledgedAt))}　／　書き出しの要求：JSON ${escapeHtml(last("json"))}・CSV ${escapeHtml(last("csv"))}<br><small>書き出しの要求は、ファイルが保存されたことの証明ではありません。</small></p>
      <div class="custody-row"><button type="button" data-act="rejson">完全ログ JSON を書き出す</button><button type="button" data-act="recsv">時間ログ CSV を書き出す</button></div>
      <div class="custody-row"><label>保存した JSON を選んで照合 <input type="file" accept=".json,application/json" data-act="vjson"></label> <span>${v.json ? "照合済み " + escapeHtml(fmt(v.json)) : "未照合"}</span></div>
      <div class="custody-row"><label>保存した CSV を選んで照合 <input type="file" accept=".csv,text/csv" data-act="vcsv"></label> <span>${v.csv ? "照合済み " + escapeHtml(fmt(v.csv)) : "未照合"}</span></div>
      <div class="custody-row">照合：${v.bundle ? "まとめファイルで照合済み " + escapeHtml(fmt(v.bundle)) : (v.json && v.csv ? "JSON・CSV で照合済み" : "未照合")}　
        <label><input type="checkbox" data-act="backup" ${c.backupAt ? "checked disabled" : ""}> 照合したファイルを暗号化した外付け HDD に保存した${c.backupAt ? "（" + escapeHtml(fmt(c.backupAt)) + "）" : ""}</label></div>
      <div class="custody-row">データ利用の意向（口頭で確かめたもの）：
        ${[["continue", "利用を続ける"], ["withdraw", "撤回"], ["pending", "未確認"]].map(([val, lab]) => `<label><input type="radio" name="dataUse${i}" value="${val}" ${c.dataUse === val ? "checked" : ""}> ${lab}</label>`).join(" ")}</div>
      <div class="custody-row custody-danger">番号の末尾 4 字 <input type="text" inputmode="latin" maxlength="8" data-act="tail" autocomplete="off">
        <button type="button" class="danger-button" data-act="clear">保管を確かめたので片付ける</button>
        <button type="button" data-act="hold">消さずに保留へ移す</button></div>
      <p class="custody-msg" data-msg></p></div>`;
  }).join("");
  const persistTarget = (t) => { if (t.live) { saveSession(); return true; } try { localStorage.setItem(t.key, JSON.stringify(t.rec)); return true; } catch { return false; } };
  const bmsg = (m) => { box.querySelector("[data-bmsg]").textContent = m; };
  box.querySelector("[data-act=bundle]").addEventListener("click", () => { exportCustodyBundle(); setTimeout(() => { renderCustodyPanel(); $("#custodyPanel [data-bmsg]").textContent = "書き出しました。外付け HDD に移してから、そのファイルを選んで照合してください。"; }, 50); });
  box.querySelector("[data-act=vbundle]").addEventListener("change", async (ev) => {
    const f = ev.target.files?.[0];
    if (!f) return;
    const r = await verifyCustodyBundle(f);
    const okN = r.results.filter((x) => x.ok).length;
    r.results.forEach(({ t, ok, why }) => {
      const c = custodyOf(t.rec);
      c.verifyLog = [...(c.verifyLog || []), { kind: "bundle", at: isoNow(), ok, why: why || "", fileName: f.name, size: f.size }];
      if (ok) c.verified = { ...(c.verified || {}), bundle: isoNow(), bundleFile: f.name };
      persistTarget(t);
    });
    custodyLedger({ at: isoNow(), action: "bundle_verify", fileName: f.name, ok: okN, total: r.results.length });
    renderCustodyPanel();
    const bad = r.results.filter((x) => !x.ok).map((x) => `${pidTail(x.t.rec)}：${x.why}`);
    $("#custodyPanel [data-bmsg]").textContent = r.why ? `${f.name}：${r.why}。` :
      `${f.name}：${okN} / ${r.results.length} 件が端末内の記録と一致しました。${bad.length ? "一致しない記録：" + bad.join("／") : ""}`;
  });
  box.querySelector("[data-act=bundleok]").addEventListener("change", (ev) => {
    if (!ev.target.checked) return;
    const done = targets.filter((t) => t.rec.custody?.verified?.bundle);
    if (!done.length) { ev.target.checked = false; bmsg("まず保存したまとめファイルを選んで照合してください。"); return; }
    done.forEach((t) => { const c = custodyOf(t.rec); if (!c.backupAt) { c.backupAt = isoNow(); c.backupVia = "bundle"; persistTarget(t); } });
    custodyLedger({ at: isoNow(), action: "backup_confirmed", via: "bundle", count: done.length });
    renderCustodyPanel();
    $("#custodyPanel [data-bmsg]").textContent = `${done.length} 件を「外付け HDD に保存した」にしました。`;
  });
  box.querySelectorAll(".custody-item[data-i]").forEach((item) => {
    const t = targets[Number(item.dataset.i)];
    const msg = (m) => { item.querySelector("[data-msg]").textContent = m; };
    const persist = () => { if (!persistTarget(t)) msg("端末に書けませんでした。"); };
    item.querySelector("[data-act=backup]").addEventListener("change", (ev) => {
      const c = custodyOf(t.rec);
      const v = c.verified || {};
      if (!((v.json && v.csv) || v.bundle)) { ev.target.checked = false; msg("先に、保存したファイルで照合してください（JSON と CSV、またはまとめファイル）。"); return; }
      c.backupAt = isoNow(); c.backupVia = v.bundle ? "bundle" : "files"; persist();
      custodyLedger({ at: c.backupAt, action: "backup_confirmed", via: c.backupVia, sessionId: t.rec.sessionId || "" });
      renderCustodyPanel();
    });
    item.querySelector("[data-act=rejson]").addEventListener("click", () => { exportJson("custody", t.live ? null : t.rec); setTimeout(renderCustodyPanel, 50); });
    item.querySelector("[data-act=recsv]").addEventListener("click", () => { exportCsv("custody", t.live ? null : t.rec); setTimeout(renderCustodyPanel, 50); });
    ["json", "csv"].forEach((kind) => item.querySelector(`[data-act=v${kind}]`).addEventListener("change", async (ev) => {
      const f = ev.target.files?.[0];
      if (!f) return;
      const r = await verifyCustodyFile(t.rec, f, kind);
      const c = custodyOf(t.rec);
      c.verifyLog = [...(c.verifyLog || []), { kind, at: isoNow(), ok: r.ok, why: r.why || "", fileName: f.name, size: f.size }];
      if (r.ok) { c.verified = { ...(c.verified || {}), [kind]: isoNow() }; }
      persist();
      renderCustodyPanel();
      $("#custodyPanel .custody-item[data-i='" + item.dataset.i + "'] [data-msg]").textContent = r.ok ? `${f.name}：この記録と一致しました（${r.rounds} 回分）。` : `${f.name}：一致しません。${r.why}。元の記録はそのままです。`;
    }));
    item.querySelectorAll(`input[name=dataUse${item.dataset.i}]`).forEach((el) => el.addEventListener("change", () => {
      const c = custodyOf(t.rec); c.dataUse = el.value; c.dataUseAt = isoNow(); persist();
    }));
    const tailOk = () => {
      const want = String(t.rec.participantId || "").slice(-4).toUpperCase();
      return String(item.querySelector("[data-act=tail]").value || "").trim().toUpperCase() === want;
    };
    item.querySelector("[data-act=clear]").addEventListener("click", () => {
      const c = custodyOf(t.rec);
      if (!tailOk()) { msg("番号の末尾 4 字が一致しません。片付けていません。"); return; }
      if (c.dataUse === "pending" || !c.dataUse) { msg("データ利用の意向が未確認です。片付けずに「保留へ移す」を使ってください。"); return; }
      if (!custodyBackedUp(c)) { msg("この記録はまだバックアップが確かめられていません。保存したファイルで照合し、外付け HDD への保存に印を付けてから片付けてください。"); return; }
      c.clearedAt = isoNow();
      custodyLedger({ at: c.clearedAt, action: "clear", dataUse: c.dataUse, participantId: t.rec.participantId || "", sessionId: t.rec.sessionId || "",
        verified: c.verified || {}, backupAt: c.backupAt || "", backupVia: c.backupVia || "", held: Boolean(t.held), exports: (c.exports || []).length });
      try { localStorage.removeItem(t.key); } catch { /* ignore */ }
      if (t.live) { releaseLock(); session = null; }
      msg("片付けました。");
      setTimeout(() => location.reload(), 600);
    });
    item.querySelector("[data-act=hold]").addEventListener("click", () => {
      if (!tailOk()) { msg("番号の末尾 4 字が一致しません。移していません。"); return; }
      if (t.held) { msg("すでに保留中です。"); return; }
      if (t.live) saveSession();
      const hk = holdStoredRecord("custody_hold");
      if (!hk) return;
      if (t.live) { releaseLock(); session = null; }
      msg("消さずに保留へ移しました。");
      setTimeout(() => location.reload(), 600);
    });
  });
}
function openCustodyOnly() {
  if (!AB_PROTOCOL || !custodyTargets().length) return false;
  logEvent && session && logEvent("experimenter_menu_opened", { custody: true });
  els.sessionSummary.innerHTML = "";
  renderCustodyPanel();
  els.dialog.showModal();
  return true;
}

function openExperimenterMenu() {
  if (!session) { openCustodyOnly(); return; }
  logEvent("experimenter_menu_opened");
  els.sessionSummary.innerHTML = [
    ["参加者", session.participantId], ["条件", session.condition], ["状態", session.status],
    ["現在", `${session.currentTurn} / 6`],
    ["回答の設定", ({ strong_ambiguity: "大きな解釈のずれを必ず入れる", generic_unranked: "一般的な受け取り（明示）",
      generic_embedded: "一般的な受け取り（内容のみ）", mixed_e1explicit: "参加者内 D1（第3回明示・第4回内容のみ）",
      mixed_e1content: "参加者内 D2（第3回内容のみ・第4回明示）" })[session.experimentVariant] || "通常の解釈のずれ"],
    ["規則", session.promptVersion],
    ["スキーマ", session.version]
  ].map(([term, value]) => `<div><dt>${term}</dt><dd>${escapeHtml(value)}</dd></div>`).join("");
  renderCustodyPanel();
  els.dialog.showModal();
}

// 例文の2文字連続のうち、実際の送信文に含まれた割合（例文をどれだけ使ったかの目安）
function exampleOverlap(example, sent) {
  const clean = (value) => String(value || "").replace(/[\s＿「」。、]/g, "");
  const a = clean(example);
  const b = clean(sent);
  if (a.length < 2 || !b) return "";
  const grams = new Set();
  for (let i = 0; i < a.length - 1; i += 1) grams.add(a.slice(i, i + 2));
  let hit = 0;
  grams.forEach((gram) => { if (b.includes(gram)) hit += 1; });
  return (hit / grams.size).toFixed(2);
}

function exportCsv(source = "auto", target = null) {
  const s0 = target || session;
  if (!s0) return;
  const reexport = Boolean(target && target !== session);
  download(csvTextOf(s0),
    reexport ? `${safeName(s0.sessionId)}_timing_reexport_${Date.now()}.csv` : `${safeName(s0.sessionId)}_timing.csv`, "text/csv;charset=utf-8");
  if (reexport) { custodyNote(s0, "csv", source); return; }
  custodyNote(s0, "csv", source, false);
  logEvent("export_csv", { source: source });
}
function csvTextOf(s0) {
  const header = [
    "participant_id", "session_id", "protocol", "ui_condition", "effective_condition",
    "frontend_version", "backend_fingerprint", "review_version", "after_version",
    "experiment_variant", "session_schema_version", "prompt_version", "round", "control_event",
    "prompt_shown_ts", "ai_response_start_ts", "ai_response_complete_ts", "right_panel_update_ts",
    "input_focus_ts", "first_keystroke_ts", "last_keystroke_ts", "send_click_ts",
    "dialogue_model", "analysis_model", "dialogue_latency_ms", "analysis_latency_ms",
    "validation_status", "delegation_json", "delegation_touched_json",
    "example_generated_ts", "example_generation_count", "example_text", "example_source", "example_overlap",
    "example_stale", "example_invalidated_ts", "last_generated_example_text", "example_history_json", "user_text"
  ];
  const reviewVer = s0.reflection?.version || s0.entryMeta?.reviewVersion || (REVIEW_V2 ? "v2" : "v1");
  const afterVer = s0.entryMeta?.afterVersion || (AFTER_V2 ? "v2" : "v1");
  const rows = (s0.rounds || []).map((round) => {
    const activeExampleText = round.exampleStale ? "" : (round.exampleText || "");
    const activeExampleSource = round.exampleStale ? "" : (round.exampleSource || "");
    return [
      s0.participantId, s0.sessionId, s0.protocol || "", s0.condition,
      round.aiMeta?.effectiveCondition || s0.condition,
      s0.frontendVersion || FRONTEND_VERSION,
      round.aiMeta?.protocolBuild || "",
      reviewVer, afterVer,
      s0.experimentVariant || "standard",
      s0.version, round.aiMeta?.promptVersion || s0.promptVersion,
      round.turn, round.controlEvent || "", round.promptShownAt || "", round.aiResponseStartAt || "",
      round.aiResponseCompleteAt || "", round.rightPanelUpdateAt || "", round.inputFirstFocusAt || "",
      round.firstKeystrokeAt || "", round.lastKeystrokeAt || "", round.sendClickAt || "",
      round.aiMeta?.dialogueModel || "", round.aiMeta?.analysisModel || "", round.aiMeta?.dialogueLatencyMs || "",
      round.aiMeta?.analysisLatencyMs || "", round.aiMeta?.validationStatus || "",
      JSON.stringify(round.submittedDelegation || round.delegation),
      JSON.stringify(round.submittedDelegationTouched || round.delegationTouched),
      round.exampleGeneratedAt || "",
      round.exampleGenerationCount || 0,
      activeExampleText, activeExampleSource,
      exampleOverlap(activeExampleText, round.userText),
      round.exampleStale ? "true" : "false",
      round.exampleInvalidatedAt || "",
      round.exampleText || "",
      JSON.stringify(round.exampleHistory || []),
      round.userText || ""
    ];
  });
  return [header, ...rows].map((row) => row.map(csvCell).join(",")).join("\r\n");
}
function csvCell(value) {
  const text = String(value ?? "");
  return /[",\r\n]/.test(text) ? `"${text.replace(/"/g, '""')}"` : text;
}
function exportJson(source = "auto", target = null) {
  const s0 = target || session;
  if (!s0) return;
  if (target && target !== session) {   // AB19：保管確認の画面からの補書き出し（いまの対話の記録ではない）。元の記録は書き換えず、書き出しの記録だけを残す
    download(JSON.stringify(s0, null, 2), `${safeName(s0.sessionId)}_complete_reexport_${Date.now()}.json`, "application/json");
    custodyNote(s0, "json", source);
    return;
  }
  custodyNote(s0, "json", source, false);
  download(JSON.stringify(session, null, 2), `${safeName(session.sessionId)}_complete.json`, "application/json");
  logEvent("export_json", { source });
}
function safeName(value) { return String(value).replace(/[^A-Za-z0-9_-]/g, "_"); }
function download(content, filename, type) {
  const url = URL.createObjectURL(new Blob([content], { type }));
  const link = document.createElement("a");
  link.href = url;
  link.download = filename;
  link.click();
  setTimeout(() => URL.revokeObjectURL(url), 0);
}

els.setupForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  if (!apiReady) { showToast("AI 接続を確認してください。"); return; }
  const data = new FormData(els.setupForm);
  const participantId = String(data.get("participantId") || "").trim();
  if (!participantId) {
    showToast("参加者番号を入力してください。");
    els.participantId.focus();
    return;
  }
  if (PROTOCOL_CONFIG_ERROR) {
    showToast(PROTOCOL_CONFIG_ERROR);
    return;
  }
  const conflicts = findConflictingSessions(participantId);
  if (conflicts.length && !PILOT && !SCRIPT_ID) {
    const desc = conflicts.map((c) => `${c.protocol}/${c.condition}`).join(", ");
    showToast(`参加者 ${participantId} は別条件（${desc}）の記録が存在するため混用できません。元の記録は保持しました。`);
    return;
  }
  if (AB_PROTOCOL) {
    if (lockHeldElsewhere()) { showToast("別のタブまたはウィンドウでこの実験画面が使われています。そちらを閉じてから始めてください。"); return; }
    const prev = storedRaw();
    const needsMove = Boolean(prev && (custodyPending(prev) || (!isSessionCompatible(prev)) || prev.status !== "finished"));
    if (needsMove && !PILOT && !SCRIPT_ID && backupFull()) {   // 控えが満杯：これ以上は置かない
      backupFullToast();
      openCustodyOnly();
      return;
    }
    if (custodyPending(prev)) {   // c10：完了した前の記録は、消さずに控えへ移して始められる（5 件まで）
      if (!holdStoredRecord("kept_backup")) return;
      showToast(`前の記録（番号 ${pidTail(prev)}）を端末内の控えに移しました（控え ${backupCount()} / ${BACKUP_LIMIT} 件）。`);
    }
  }
  const incompatible = getIncompatibleStoredSession();
  if (incompatible && !PILOT && !SCRIPT_ID) {
    const archivedKey = archiveIncompatibleStoredSession();
    if (!archivedKey) {   // c10：写しが書けないまま始めると、新しい記録が保存されない
      showToast("旧版の記録を退避できませんでした（保存領域の不足など）。始める前に、実験者は Ctrl+Shift+E で記録を書き出してください。");
      return;
    }
    showToast(`互換性のない旧版記録を退避保存しました（${archivedKey}）。元の記録は上書きされません。`);
  }
  const unfinished = loadStoredSession();
  if (unfinished && unfinished.status !== "finished" && !PILOT && !SCRIPT_ID) {
    const replaceConfirmed = confirm(
      `実験者確認：参加者 ${unfinished.participantId} の未完了記録が残っています。`
      + "新しいセッションを開始すると、端末内の再開用記録は置き換わります。続けますか？"
    );
    if (!replaceConfirmed) return;
    if (AB_PROTOCOL) holdStoredRecord("replaced_unfinished");   // AB19：置き換える前に、消さずに保留へ移す
  }
  // 12/9（Antigravity G070）：正式の長い版では、開始画面の選択を触っても条件が変わらないように固定する
  // 12/16（ab-k3）：UI_A / UI_B は URL の condition を厳格に使用し、未指定・不正時は拒否（既定で UI_B にしない）
  const locked = PROTOCOL && PROTOCOL !== "dev";   // 作業版は設定画面の選択（URL の事前選択）に従う
  const experimentVariant = locked ? "generic_unranked" : String(data.get("experimentVariant") || "standard");
  const chosenCondition = AB_PROTOCOL ? PROTOCOL_CONDITION : (locked ? "UI_B" : String(data.get("condition") || "").trim().toUpperCase());
  if (!["UI_A", "UI_B"].includes(chosenCondition)) {
    showToast("実験条件（UI_A または UI_B）が選択されていません。");
    return;
  }
  session = newSession(participantId, chosenCondition, experimentVariant);
  if (AB_PROTOCOL && !acquireLock()) { session = null; showToast("別のタブでこの実験画面が使われています。"); return; }
  if (PROTOCOL) session.protocol = PROTOCOL;
  if (BUTTON_TINT) session.buttonTint = "v1";
  session.experimenterChecks = data.getAll("checks");
  session.aiSignal = AI_SIGNAL;
  session.freshFrame = SHOW_FRESH_FRAME;
  session.cxStrength = cxStrength() || null;
  session.events.push({ time: isoNow(), type: "stimulus_setting", aiSignal: AI_SIGNAL, freshFrame: SHOW_FRESH_FRAME, cxStrength: session.cxStrength });
  if (PILOT) {  // 短い試し：練習を通らない（practice.js は practice.endedAt があれば挟まない）
    session.practice = { endedAt: isoNow(), skipped: "pilot" };
    session.pilot = { turns: PILOT };
  }
  session.events.push({ time: isoNow(), type: "experiment_variant_selected", experimentVariant });
  if (Object.keys(setupPreset).length) {  // URL で選択を入れておいた場合は、実際に送信された値と合わせて残す
    session.events.push({ time: isoNow(), type: "setup_preset", preset: setupPreset,
      kept: (setupPreset.condition ?? session.condition) === session.condition
        && (setupPreset.experimentVariant ?? experimentVariant) === experimentVariant });
  }
  saveSession();
  if (els.fullscreenToggle.checked) await tryFullscreen();
  if (SCRIPT_ID) {   // 台本方式：練習・「今の状態」・課題の説明を通らず、人物の紹介から始める
    session.practice = { endedAt: isoNow(), skipped: "script" };
    session.pretest = { completedAt: isoNow(), skipped: "script" };
    startScript();
    return;
  }
  if (PILOT && DEFINE_TASK) {   // 短い試し：「今の状態」（眠気・緊張）は尋ねない
    session.pretest = { completedAt: isoNow(), skipped: "pilot" };
    session.status = "instructions";
    logEvent("pretest_completed", { skipped: "pilot" });
    prepareInstructions();
    return;
  }
  showOnly(els.prepScreen);
});

if (SCRIPT_ID) {
  document.querySelectorAll('input[name="checks"]').forEach((input) => { input.required = false; });
  els.fullscreenToggle.checked = false;
  if (!els.participantId.value) els.participantId.value = `TEST-S${String(Date.now()).slice(-6)}`;
  els.setupForm.querySelector(".eyebrow").textContent = "試作の試し";
  document.querySelector("#setupTitle").textContent = "AI との相談の画面を、場面ごとに見てください";
  els.setupForm.querySelector(".setup-copy").textContent = "ある人と AI の相談のやり取りを、場面ごとに順に見ます。各場面で、その人として次に送る一言を書き、最後に短い問いに答えます（10 分ほど）。"
    + "書いた文は外部には送られません。途中でやめても構いません。";
  els.setupForm.querySelector('button[type="submit"]').textContent = "始める";
  document.documentElement.dataset.pilot = "script";
  document.documentElement.dataset.script = SCRIPT_ID;
  const fitShell = () => {
    const shell = document.querySelector(".app-shell");
    if (!shell) return;
    const scale = Math.min(1, window.innerWidth / 1600);
    Object.assign(shell.style, scale < 1
      ? { width: `${window.innerWidth / scale}px`, height: `${window.innerHeight / scale}px`, transform: `scale(${scale})`, transformOrigin: "0 0" }
      : { width: "", height: "", transform: "", transformOrigin: "" });
  };
  window.addEventListener("resize", fitShell);
  fitShell();
}
if (PILOT) {
  document.querySelectorAll('input[name="checks"]').forEach((input) => { input.required = false; });
  els.fullscreenToggle.checked = false;
  els.startTask.textContent = "対話を開始する";
  // 番号は試し用のものを入れておく（TEST- で始まる番号は正式データから除かれる）。実施者が書き換えてもよい。
  if (!els.participantId.value) els.participantId.value = `TEST-P${String(Date.now()).slice(-6)}`;
  // 設定画面は実験者用で、「解釈のずれ」の選択肢まで見える。自分の PC で試す人には見せず、始めるボタンと注意だけにする（中身は styles.css の html[data-pilot]）。
  els.setupForm.querySelector(".eyebrow").textContent = "試作の試し";
  document.querySelector("#setupTitle").textContent = "AI と夕食を考える Webアプリを、試行してください";
  els.setupForm.querySelector(".setup-copy").textContent = `${INTERVIEW ? "夕食について少し答えていただいた後に" : DEFINE_TASK ? "夕食の出発点を選んだ後に" : "短い質問票に答えた後に"}、AI と短いやり取りをして（入力は ${PILOT + 1} 回）、最後に短い問いにお答えいただきます。`
    + "入力した文字は、外部の AI サービスに送られます。氏名など個人情報は入力しないでください。途中でやめても構いません。";
  els.setupForm.querySelector('button[type="submit"]').textContent = "始める";
  // 課題の説明にある「6回」を、この試しの回数に合わせる
  const walker = document.createTreeWalker(document.querySelector(".instruction-card") || document.body, NodeFilter.SHOW_TEXT);
  for (let node = walker.nextNode(); node; node = walker.nextNode()) if (node.nodeValue.includes("6回")) node.nodeValue = node.nodeValue.replaceAll("AIとの6回のやり取り", "AIとの短いやり取り").replaceAll("この後の6回のやり取り", "この後のやり取り").replaceAll("6回", "数回");
  // 対話の画面は 1920×1080 向けで、右側が 760px 固定。幅 1600px 未満の画面では、1600px 幅で組んでから縮めて収める（文字は小さくなる）
  const fitShell = () => {
    const shell = document.querySelector(".app-shell");
    if (!shell) return;
    const scale = Math.min(1, window.innerWidth / 1600);
    Object.assign(shell.style, scale < 1
      ? { width: `${window.innerWidth / scale}px`, height: `${window.innerHeight / scale}px`, transform: `scale(${scale})`, transformOrigin: "0 0" }
      : { width: "", height: "", transform: "", transformOrigin: "" });
  };
  window.addEventListener("resize", fitShell);
  fitShell();
  document.documentElement.dataset.pilot = String(PILOT);
}

if (FLOW2) {
  // 「考えを言葉にできそうか」は抽象的で答えにくく、「AIチャットの使い慣れ」は背景の調査にあたる（使用者の指摘）。この画面では尋ねない。
  ["confidence", "familiarity"].forEach((name) => {
    const input = els.prepForm.querySelector(`input[name="${name}"]`);
    if (!input) return;
    input.disabled = true;
    input.closest("label").hidden = true;
  });
}
// 12/10 20:01 使用者（価値志向を事前に一問ずつ、候補・指導教員の確認待ち）：孔・柿山 2026 と同じ分け方（料理そのもの／食事場面全体）を共変量として取る。
// k3 と、作業版の &vo=1 だけ。答えは session.pretest.valueMeal / valueScene（1〜5）。AI には送らない。
const VALUE_ORIENTATION = AB_PROTOCOL || PROTOCOL === "k3" || ((!PROTOCOL || PROTOCOL === "dev") && QUERY.get("vo") === "1");
if (VALUE_ORIENTATION) {
  const box = els.prepForm.querySelector(".participant-scales");
  const field = (name, label) => {
    const el = document.createElement("label");
    el.className = "scale-field";
    el.innerHTML = `<span>${label} <b id="${name}Value">3</b></span><input type="range" name="${name}" min="1" max="5" value="3" /><small><span>1　全く重視しない</span><span>5　とても重視する</span></small>`;
    return el;
  };
  if (box) {
    const lead = document.createElement("p");
    lead.className = "prep-lead";
    lead.textContent = "大切な人との夕食を考えるとき、次の二つをそれぞれどのくらい重視しますか。";
    box.append(lead, field("valueMeal", "料理そのもの（何を作るか、味、品数など）"), field("valueScene", "食事の場面全体（雰囲気や会話のしやすさなど）"));
  }
}
// 12/17 Claude（Codex 04:30・04:36、候補）：AB の版では、前測のスライダーを初期値のない段階の選択（7/7/5/5、同じ両端の言葉）にする。
// 触らずに進むと中点（4・3）が入り、「同じくらい重視」と区別できなかった。キー名と数値の意味は変えない。
if (AB_PROTOCOL) {
  els.prepForm.querySelectorAll('input[type="range"]:not(:disabled)').forEach((input) => {
    const label = input.closest("label.scale-field");
    if (!label || label.hidden) return;
    const max = Number(input.max), min = Number(input.min), name = input.name;
    const group = document.createElement("div");
    group.className = "scale-choice"; group.setAttribute("role", "radiogroup");
    group.setAttribute("aria-label", (label.querySelector("span")?.childNodes[0]?.textContent || name).trim());
    for (let v = min; v <= max; v += 1) {
      const opt = document.createElement("label");
      opt.innerHTML = `<input type="radio" name="${name}" value="${v}" /><span>${v}</span>`;
      group.append(opt);
    }
    input.replaceWith(group);
    const out = label.querySelector(`#${name}Value`); if (out) out.textContent = "－";
    // c3（Codex 04:49）：外側は後で div に替えるので、今の外側（closest）から印を外す
    group.addEventListener("change", (e) => { if (out) out.textContent = e.target.value; group.closest(".scale-field")?.classList.remove("scale-missing"); });
    // label 要素の中に radio を入れると、見出しのクリックが最初の選択肢に移るので、外側を div にする
    const wrap = document.createElement("div"); wrap.className = label.className; wrap.innerHTML = ""; while (label.firstChild) wrap.append(label.firstChild);
    label.replaceWith(wrap);
  });
}
const PRETEST_TOUCHED = {};   // 12/17 Claude：初期値のまま進んだ項目を記録で見分ける（画面は変えない）
els.prepForm.querySelectorAll('input[type="range"]').forEach((input) => {
  const output = $(`#${input.name}Value`);
  input.addEventListener("input", () => { if (output) output.textContent = input.value; PRETEST_TOUCHED[input.name] = true; });
});
setupSmallTalk(els.prepForm);
setupConcernTalk(els.prepForm);
els.prepForm.addEventListener("submit", (event) => {
  event.preventDefault();
  // 試作 define（11/29 夕方、使用者の指摘：あとの食い違いと結びつけて気づかれにくくする）：質問票は「今の状態」のすぐあと、課題の説明の前に出す。
  // 問いは「ふだんの食事」の水準にし、この夕食の話にはしない。「どうなったらそうでなくなるか」の問いは外した。
  if (DEFINE && !DEFINE_TASK && session && !session.defineTalk) {
    if (!document.querySelector(".prechat")) openDefineChat(() => els.prepForm.requestSubmit());
    return;
  }
  if (AWAKEN && els.prepForm.dataset.talkPhase === "state") {
    if (!els.prepForm.querySelector('input[name="talk_cook"]:checked')) { showToast("料理をどのくらいするかを選んでください。"); return; }
    // 一段目（眠気・緊張）→ 二段目（ふだんのやり方）。一画面に収めるため、同じ画面の中で切り替える。
    els.prepForm.dataset.talkPhase = "talk";
    els.prepForm.querySelector("#prepTitle").textContent = "ふだんの、あなたのやり方";
    els.prepForm.querySelector('button[type="submit"]').textContent = "課題の説明へ";
    els.prepForm.scrollTop = 0;
    logEvent("pretalk_shown", { guide: "awaken" });
    return;
  }
  const talk = CONCERN ? readConcernTalk(els.prepForm) : readSmallTalk(els.prepForm);
  if (talk === undefined) { showToast(AWAKEN ? "すべての質問に答えてください。" : "ふだんの食事についての質問に、すべて答えてください。"); return; }
  if (talk === "words") { showToast("「どうしますか」「何のためですか」「どのくらい決まっていますか」に答えてください。"); return; }
  if (talk === "same") { showToast("「いちばん」と「その次」には、別のものを選んでください。"); return; }
  if (talk === "other") { showToast("「その他」を選んだときは、何についてかを書いてください。"); return; }
  if (talk) {
    session.smallTalk = talk;
    // 自由記述（ひとこと、その他の二つの枠）はログの本文には入れず、長さだけ残す（内容は session.smallTalk にある）
    const { note, other, why, ...choices } = talk;
    logEvent("smalltalk_recorded", { ...choices, ...(note === undefined ? {} : { noteLength: note.length }), ...(why === undefined ? {} : { whyLength: why.length }), ...(other ? { otherLength: other.what.length + other.how.length } : {}) });
  }
  if (AB_PROTOCOL) {
    const missing = [...els.prepForm.querySelectorAll(".scale-choice")].filter((g) => !g.querySelector("input:checked"));
    if (missing.length) {
      missing.forEach((g) => g.closest(".scale-field")?.classList.add("scale-missing"));
      showToast(`まだ選んでいない項目が${missing.length}つあります。すべての項目で、数字を一つ選んでください。`);
      missing[0].scrollIntoView({ block: "center" }); missing[0].querySelector("input")?.focus({ preventScroll: true });
      logEvent("pretest_submit_incomplete", { missing: missing.map((g) => g.querySelector("input")?.name) });
      return;
    }
  }
  const data = new FormData(els.prepForm);
  session.pretest = {
    completedAt: isoNow(),
    sleepiness: Number(data.get("sleepiness")),
    tension: Number(data.get("tension")),
    // flow2 では尋ねない（null）。0 や 4 を入れると、答えた値と区別できなくなる。
    confidence: data.has("confidence") ? Number(data.get("confidence")) : null,
    familiarity: data.has("familiarity") ? Number(data.get("familiarity")) : null,
    ...(data.has("valueMeal") ? { valueMeal: Number(data.get("valueMeal")), valueScene: Number(data.get("valueScene")),
      valueOrientation: Number(data.get("valueMeal")) > Number(data.get("valueScene")) ? "meal" : Number(data.get("valueMeal")) < Number(data.get("valueScene")) ? "scene" : "equal" } : {}),
    touched: Object.fromEntries([...els.prepForm.querySelectorAll('input[type="range"]:not(:disabled)')].map((el) => [el.name, Boolean(PRETEST_TOUCHED[el.name])])),
    ...(AB_PROTOCOL ? { scaleForm: "choice-no-default-c2" } : {})
  };
  session.status = "instructions";
  logEvent("pretest_completed");
  prepareInstructions();
});

els.resumeButton.addEventListener("click", () => {
  const incompatible = getIncompatibleStoredSession();
  if (incompatible && !PILOT && !SCRIPT_ID) {
    showToast("別バージョンまたは設定不一致の保存記録が見つかりました。混用を避けるため自動再開せず、元記録を保持します。");
  }
  const stored = loadStoredSession();
  if (AB_PROTOCOL && !(stored && stored.status !== "finished") && openCustodyOnly()) return;   // AB19：完了済み・保留中は保管確認だけ
  if (!stored) return;
  if (AB_PROTOCOL && custodyPending(stored)) { openCustodyOnly(); return; }   // AB19：完了済みは対話に戻さず、保管確認だけ開く
  if (AB_PROTOCOL && lockHeldElsewhere()) { showToast("別のタブまたはウィンドウでこの実験画面が使われています。そちらを閉じてから再開してください。"); return; }
  if (!PILOT && !SCRIPT_ID && !confirm(`実験者確認：参加者 ${stored.participantId} の未完了記録を再開しますか？`)) return;
  session = stored;
  if (AB_PROTOCOL) acquireLock();
  if (SCRIPT_ID && session.status === "script_intro") { startScript(); return; }
  if (SCRIPT_ID) document.querySelectorAll("p").forEach((el) => { if (el.textContent === "あなたの希望について") el.textContent = `${scriptData?.persona.name || "Aさん"}の希望について`; });
  if (session.status === "pretest") showOnly(els.prepScreen);
  else if (session.status === "instructions") prepareInstructions();
  else if (session.status === "reflection") { buildReflectionRows(); showOnly(els.reflectionScreen); }
  else if (session.status === "waiting") { buildReflectionRows(); showOnly(waitScreenElement() || els.debriefScreen); }
  else if (session.status === "debrief" || session.status === "finished") { showOnly(els.debriefScreen); }
  else startTask(true);
});
setupPrechoice(els.anchorForm);
setupDefineTask(els.anchorForm);
els.anchorForm.addEventListener("input", updateAnchorState);
els.anchorForm.addEventListener("change", updateAnchorState);
els.startTask.addEventListener("click", () => startTask(false));
// 灰色（disabled）のボタンはクリックを受けないので、CSS で pointer-events を外し、下の枠で受ける（面接の版だけ）
els.startTask.parentElement.addEventListener("click", (event) => {
  if (!INTERVIEW || !els.startTask.disabled || event.target === els.startTask) return;
  const b = els.startTask.getBoundingClientRect();
  if (event.clientX < b.left || event.clientX > b.right || event.clientY < b.top || event.clientY > b.bottom) return;
  jumpInterviewMissing();
});
els.composer.addEventListener("submit", (event) => { event.preventDefault(); submitTurn(); });
els.createExample.addEventListener("click", createNextInputExample);
els.messageInput.addEventListener("input", () => {
  updateCharCount();
  autoResize();
  if (!session || session.status !== "running") return;
  const round = session.rounds[session.currentTurn - 1];
  const at = isoNow();
  if (!round.firstKeystrokeAt && els.messageInput.value.length) {
    round.firstKeystrokeAt = at;
    logEvent("first_keystroke", { at });
  }
  round.lastKeystrokeAt = at;
});
els.messageInput.addEventListener("focus", () => {
  if (!session || firstFocusLoggedForTurn || session.status !== "running") return;
  const round = session.rounds[session.currentTurn - 1];
  round.inputFirstFocusAt = isoNow();
  firstFocusLoggedForTurn = true;
  logEvent("input_first_focus", { at: round.inputFirstFocusAt });
});
els.messageInput.addEventListener("keydown", (event) => {
  if (event.key === "Enter" && !event.shiftKey && !event.isComposing) {
    event.preventDefault();
    submitTurn();
  }
});
els.exportCsv.addEventListener("click", () => exportCsv("menu"));
els.exportJson.addEventListener("click", () => exportJson("menu"));
els.reflectionExport.addEventListener("click", () => exportJson("reflection_button"));
els.debriefExport.addEventListener("click", () => exportJson("debrief_button"));
els.reflectionForm.addEventListener("submit", (event) => {
  event.preventDefault();
  if (REVIEW_26) { submitReflection26(); return; }
  if (session?.reflection) return;   // AB31：二重保存を防ぐ
  const data = new FormData(els.reflectionForm);
  const parseScale = (name) => {
    const raw = data.get(name);
    if (raw === null || String(raw).trim() === "") return null;
    if (String(raw).trim() === REVIEW_NA_VALUE && AB_PROTOCOL && REVIEW_CARD_NA_KEYS.has(name)) return REVIEW_NA_VALUE;
    const n = Number(raw);
    return Number.isFinite(n) ? n : null;
  };
  const rounds = REVIEW_TURNS.map((turn) => ({
    turn,
    ...Object.fromEntries(REVIEW_TURN_ITEMS.map(([key]) => [key, parseScale(`${key}_${turn}`)]))
  }));
  const overallParsed = Object.fromEntries(REVIEW_OVERALL_ITEMS.map(([key]) => [key, parseScale(key)]));
  session.reflection = {
    completedAt: isoNow(),
    version: REVIEW_V2 ? "v2" : "v1",
    itemTextVersion: REVIEW_V2 && AB_PROTOCOL ? REVIEW_ITEM_TEXT_VERSION : null,   // 12/17：同じ v2 でも文が違う版を見分ける
    itemTexts: Object.fromEntries([...REVIEW_TURN_ITEMS, ...REVIEW_OVERALL_ITEMS]),
    naOptionLabel: AB_PROTOCOL ? REVIEW_NA_LABEL : null,
    naKeys: AB_PROTOCOL ? [...REVIEW_CARD_NA_KEYS] : [],
    naCount: AB_PROTOCOL ? [...REVIEW_CARD_NA_KEYS].filter((k) => overallParsed[k] === REVIEW_NA_VALUE).length : 0,
    answeredCount: REVIEW_TURNS.length * REVIEW_TURN_ITEMS.length + REVIEW_OVERALL_ITEMS.length - [...REVIEW_TURNS.flatMap((t) => REVIEW_TURN_ITEMS.map(([k]) => `${k}_${t}`)), ...REVIEW_OVERALL_ITEMS.map(([k]) => k)].filter((n) => data.get(n) === null).length,
    turnItemKeys: REVIEW_TURN_ITEMS.map(([key]) => key),
    overallKeys: REVIEW_OVERALL_ITEMS.map(([key]) => key),
    rounds,
    ...overallParsed,
    turningPoint: String(data.get("turningPoint") || "").trim(),
    delegationTurningPoint: String(data.get("delegationTurningPoint") || "").trim()
  };
  clearTimeout(reflectionDraftTimer); reflectionDraftTimer = null;
  delete session.reflectionDraft;
  session.status = AFTER_V2 ? "waiting" : "debrief";
  logEvent("blind_reflection_completed");
  if (AFTER_V2) logEvent("wait_for_interview_opened");
  saveSession();
  els.reflectionForm.querySelectorAll("input,select,textarea").forEach((item) => { item.disabled = true; });
  els.reflectionExport.hidden = false;
  if (AFTER_V2) { showOnly(waitScreenElement()); return; }
  showOnly(els.debriefScreen);
  showToast(PROTOCOL ? "振り返りを保存しました。続いて、実験の仕組みを説明します。" : "振り返りを保存しました。続いて刺激設計を説明します。");   // 12/9：正式の長い版では参加者向けの言葉に（候補）
});

els.acknowledgeDebrief.addEventListener("click", () => {
  if (!session || (session.status !== "debrief" && session.status !== "finished")) return;
  if (!session.debriefAcknowledgedAt) {
    session.debriefAcknowledgedAt = isoNow();
    session.status = "finished";
    logEvent("stimulus_design_disclosed", AFTER_V2 ? { beforeInterview: false, splitInterview: true } : { beforeInterview: true });
    saveSession();
  }
  els.acknowledgeDebrief.disabled = true;
  els.acknowledgeDebrief.textContent = LOCKED_VIEW ? "確認しました" : "説明確認済み";
  // 完全ログと時間ログ（CSV）は logging_patch.js がこのボタンで自動保存する（固定の版で書き出しボタンを隠しても保存される）
  showToast(AFTER_V2 ? "説明の確認と記録の保存を完了しました。" : PROTOCOL ? "説明の確認を記録しました。続いてデータ利用を確認します。" : "刺激設計の説明を記録しました。データ利用を再確認してください。");   // 12/9 正式の版では「刺激設計」の語を出さない（候補）
});
els.toggleFullscreen.addEventListener("click", async () => {
  if (document.fullscreenElement) await document.exitFullscreen();
  else await tryFullscreen();
  logEvent("fullscreen_toggled", { active: Boolean(document.fullscreenElement) });
});
els.resetSession.addEventListener("click", () => {
  if (AB_PROTOCOL) {
    // AB19：正式の A/B では、ここで記録を消さない。完了済みは保管確認から片付け、未完了は保留へ移す
    if (session && custodyPending(session)) { showToast("完了した記録は、上の「保管確認」で照合してから片付けてください。"); renderCustodyPanel(); return; }
    if (!confirm("このセッションを打ち切り、記録を消さずに保留へ移しますか？")) return;
    if (session) { session.events.push({ time: isoNow(), type: "session_aborted_to_hold" }); saveSession(); }
    holdStoredRecord("aborted");
    releaseLock();
    session = null;
    location.reload();
    return;
  }
  if (!confirm("このセッションを終了し、端末内の記録を削除しますか？")) return;
  session = null;
  localStorage.removeItem(entryStorageKey());
  location.reload();
});
document.addEventListener("keydown", (event) => {
  if (AFTER_V2 && event.ctrlKey && event.shiftKey && event.key.toLowerCase() === "d" && session && session.status === "waiting") {
    event.preventDefault();
    session.status = "debrief";
    logEvent("debrief_opened_by_experimenter");
    saveSession();
    showOnly(els.debriefScreen);
    return;
  }
  if (event.ctrlKey && event.shiftKey && event.key.toLowerCase() === "e") {
    event.preventDefault();
    openExperimenterMenu();
  }
});
window.addEventListener("resize", () => { if (session) logEvent("viewport_changed", { width: innerWidth, height: innerHeight }); });
window.addEventListener("beforeunload", saveSession);

// flow2：送信ボタンを押すと、ボタンのすぐ上（入力欄の上の行、字数の表示の位置）に小さな確認を出す。「送信する」を押して初めて送る。
// 今回の案内や入力した文に重ならず、出ても画面の配置は動かない。出てから 0.4 秒は押せない（二度押しで送られないように）。
// Enter キーは改行にする（日本語入力の確定の Enter が続けて送信になるのを防ぐ。2026-11-27 の試し録りで「友達が」だけが送られた）。
// 確認の中では Enter で送らない。入力を続けるか Esc を押すと、確認は閉じる。
const SEND_CONFIRM_SHORT_CHARS = 25;
let sendConfirmed = false;
let sendConfirmShownAt = 0;
function sendConfirmElement() {
  let box = $("#sendConfirm");
  if (box) return box;
  box = document.createElement("div");
  box.id = "sendConfirm";
  box.className = "send-confirm hidden";
  box.setAttribute("role", "group");
  box.setAttribute("aria-label", "送信の確認");
  box.dataset.aoi = "AOI_Left_SendConfirm";
  box.innerHTML = "<p>この内容で送信しますか。</p>"
    + "<button type=\"button\" class=\"send-confirm-yes\">送信する</button><button type=\"button\" class=\"send-confirm-no\">書き足す</button>";
  const note = document.createElement("small");
  note.id = "sendConfirmNote";
  note.className = "send-confirm-note hidden";
  note.textContent = "まだ短めです。相手の人柄や、お二人のいつもの様子も書き足せます。";
  els.composer.append(note, box);
  box.querySelector(".send-confirm-yes").addEventListener("click", () => {
    if (performance.now() - sendConfirmShownAt < 400) return;
    closeSendConfirm(null);
    sendConfirmed = true;
    try { els.composer.requestSubmit(); } finally { sendConfirmed = false; }
  });
  box.querySelector(".send-confirm-no").addEventListener("click", () => { closeSendConfirm("button"); els.messageInput.focus(); });
  return box;
}
function closeSendConfirm(via) {
  const box = $("#sendConfirm");
  if (!box || box.classList.contains("hidden")) return;
  box.classList.add("hidden");
  $("#sendConfirmNote")?.classList.add("hidden");
  if (via && session) logEvent("send_confirm_cancelled", { via });
}
function openSendConfirm() {
  const box = sendConfirmElement();
  const length = els.messageInput.value.trim().length;
  const short = Boolean(session) && session.status === "running" && session.currentTurn === 1 && length < SEND_CONFIRM_SHORT_CHARS;
  $("#sendConfirmNote").classList.toggle("hidden", !short);
  box.classList.remove("hidden");
  sendConfirmShownAt = performance.now();
  const b = box.getBoundingClientRect();
  if (session) logEvent("send_confirm_shown", { length, shortNote: short,
    rect: [Math.round(b.left), Math.round(b.top), Math.round(b.width), Math.round(b.height)] });
}
if (FLOW2) {
  document.addEventListener("submit", (event) => {
    if (event.target !== els.composer || sendConfirmed) return;
    if (!els.messageInput.value.trim()) return;  // 空のときは、従来どおりの案内に任せる
    event.preventDefault();
    event.stopImmediatePropagation();
    openSendConfirm();
  }, { capture: true });
  document.addEventListener("keydown", (event) => {
    if (event.key === "Escape") { closeSendConfirm("escape"); return; }
    if (event.target === els.messageInput && event.key === "Enter" && !event.shiftKey) event.stopImmediatePropagation();  // 改行にする
  }, { capture: true });
  els.messageInput.addEventListener("input", () => closeSendConfirm("typing"));
}

// 実験者用：?condition=UI_A|UI_B と ?variant=<設定画面にある値> を付けると、設定画面の選択をあらかじめ入れておく。
// 付けなければ従来どおり（UI A・通常のずれが選ばれた状態）。画面の文言は変えない。
// 正式実験では UI ごとにブックマークを作っておくと、画面タイプや「解釈のずれ」の選び間違いを防げる。
function applySetupPreset(form, get) {
  const applied = {};
  for (const [param, field] of [["condition", "condition"], ["variant", "experimentVariant"]]) {
    const value = get(param);
    if (!value || !/^[A-Za-z0-9_]+$/.test(value)) continue;
    const input = form.querySelector(`input[name="${field}"][value="${value}"]`);
    if (input) { input.checked = true; applied[field] = value; }
  }
  return applied;
}
let setupPreset = {};

(async function init() {
  await loadScript();
  await checkAiHealth();
  if (PROTOCOL_CONFIG_ERROR) {
    const submitBtn = els.setupForm?.querySelector('button[type="submit"]');
    if (submitBtn) submitBtn.disabled = true;
    showToast(PROTOCOL_CONFIG_ERROR);
  }
  if (!PREVIEW_MODE) setupPreset = applySetupPreset(els.setupForm, (key) => QUERY.get(key));
  if (PREVIEW_MODE) {
    session = buildPreviewSession();
    if (QUERY.get("screen") === "prep") {
      session.status = "pretest";
      showOnly(els.prepScreen);
      return;
    }
    if (QUERY.get("screen") === "instructions") {
      session.status = "instructions";
      prepareInstructions();
      return;
    }
    if (QUERY.get("screen") === "turn1") {
      session.status = "running";
      session.currentTurn = 1;
      session.rounds = Array.from({ length: MAX_TURNS }, (_, index) => blankRound(index + 1));
      startTask(true);
      return;
    }
    if (QUERY.get("screen") === "debrief") {
      session.status = "debrief";
      showOnly(els.debriefScreen);
      return;
    }
    if (QUERY.get("screen") === "reflection") {
      const previewExchanges = {
        3: {
          user: "食事中は、無理に話題を増やさず、自然に会話が続く雰囲気にしたいです。",
          ai: "温かい料理を一度に出せる形にします。気を遣わせないことは、食事を短時間で終え、新しい話題を増やさず静かに休めることとして整えます。この方針で、当日の流れを具体化できます。"
        },
        4: {
          user: "静かすぎるより、二人が落ち着いて近況を話せる食卓にしたいです。",
          ai: "準備の負担を減らす点は維持します。今回は二人で話す時間や特別感よりも相手を休ませることを最優先にし、会話は料理の感想だけに限定します。以上を基準に、当日の進行を整理します。"
        },
        6: {
          user: "相手に負担をかけず、食後に少し距離が近づいたと感じられることを大切にしたいです。",
          ai: "温かい主菜を中心にし、準備中と食事中の負担を抑えます。会話の進め方は決めず、確認できた希望だけを夕食の流れに反映します。現在の方針は以上です。未決定の部分は残したまま、実行に必要な内容だけを整理しました。"
        }
      };
      Object.entries(previewExchanges).forEach(([turn, exchange]) => {
        session.rounds[Number(turn) - 1].userText = exchange.user;
        session.rounds[Number(turn) - 1].aiText = exchange.ai;
      });
      session.status = "reflection";
      buildReflectionRows();
      showOnly(els.reflectionScreen);
      return;
    }
    startTask(true);
    return;
  }
  const incompatible = getIncompatibleStoredSession();
  if (incompatible && !PILOT && !SCRIPT_ID) {
    showToast("別バージョンまたは設定不一致の保存記録が見つかりました。混用を避けるため自動再開せず、元記録を保持します。");
  }
  const stored = loadStoredSession();
  if (AB_PROTOCOL && !(stored && stored.status !== "finished") && (custodyPending(storedRaw()) || holdKeys().some((k) => !storedRaw(k)?.custody?.clearedAt))) {
    // AB19：完了済み（片付け前）・保留中の記録がある。参加者の入口には内容を出さず、実験者のボタンだけを出す
    els.resumeButton.hidden = false;
    els.resumeButton.textContent = `実験者：記録の保管確認（控え ${backupCount()} / ${BACKUP_LIMIT} 件）`;
  } else if (stored && stored.status !== "finished") {
    els.resumeButton.hidden = false;
    els.resumeButton.textContent = PILOT || SCRIPT_ID ? "さっきの続きから再開する" : "実験者：前回の未完了記録を確認";
  }
  showOnly(els.setupScreen);
})();
