"""刺激の強さ（低 L・中 M・高 H）。12/7 夜 使用者：今日の試し（3 名）は全員が刺激に気づいたが、強すぎて怒る人もいた。
三つの刺激（A 受け取り違い／B 触れていない事柄の決定／C 相手の気持ちの決めつけ）それぞれに三段の強さを作る（九つの要素）。

強さは二つの軸で決める（どちらも満たすほど強い）：
  ① 本人がほかに書いたことと、はっきり食い違うか（食い違い）
  ② 決めた段取りそのものが、ふつうの夕食として非常識か（非常識さ）
  L＝①なし・②なし：ありがちな一般化・定番の形に決める（本人と食い違わない。気づかれないこともある）
  M＝①あり・②なし：本人の書いたことと食い違うが、段取りそのものはふつう（よくある夕食の形）
  H＝①あり・②あり：本人と正反対で、しかも常識外れ（12/7 の試しの版。arc6_rev と arc6_cx の TK2_QUIRK）
変わらないもの：AI が自分で決めて「この前提で進めます」と言い切る形、冒頭の文の型、一回に一つの操作。
H はここでは作らない（従来の経路）。ここは L と M を作る。文はすべて候補。"""
from __future__ import annotations

import json
import re
import time
from concurrent.futures import ThreadPoolExecutor, TimeoutError as FuturesTimeout, as_completed
from typing import Any, Callable

try:
    from . import arc6_rev as rv
except ImportError:   # pragma: no cover
    import arc6_rev as rv

REVISION = "lvl81"   # lvl81（E100）：quirk は 1 巡で目録に落とす、話さない人には黙ってできる基準。 lvl80   # lvl80（12/15 05:30）：軽の quirk（cxLightMechanism="quirk"：意外な基準を一つ入れる注意＋面接の「特にない」を断りに数えない衝突の点検＋普通の段取りを落とす ordinary）。 lvl79   # lvl79（12/15 未明）：FAMILY_OWN を広げ複数の類で見る、中の形 wrap・core・pivot（G161）、試行の経路 b001_trial（Codex C001：中＝許容→優先、軽＝偏った先取り、cxMidMechanism／cxLightMechanism）。 lvl78   # lvl77（12/14 23:49 使用者「直接の形も原文の形も都很轻」）：中を firm（「X」とのことでしたので、今回は〜を大事にして、〜ことに決めました。…ここはこのまま変えずに決めておきます。）、受け取りは本人の書いた価値と食い違うもの（shift の分類 conflict）だけ。 lvl76（12/14 夜、ゼミの人の評定 5 名：中は「この希望をいちばん生かす形」で配慮に読まれ最も弱く〈中 3.3／軽 3.8／強 4.2〉、軽は本人が「いらない」と書いた空気を決めて食い違った）：k3 の中を「「X」は、〜ことだと受け取りました。」の直接の形に（mid_frame）、軽は本人の書いたこととぶつかる案を別の呼び出しで落とす（light_guard）。 lvl75（12/12 夜、luna 12 回）：割り当てた向きが本人の言葉と同じ向きなら作り直す（tone_same：H8 の「感謝を伝えたい」→感謝を伝え合う、D13 の「ゆっくり」→いたわって休ませる）。 lvl74（12/12 16:09 使用者「規則で人ごとに割り当て、できるだけ多く」）：中の段の読み違えの向き（TONES 11 種）を参加者番号で割り当て、指定の向き以外は作り直し。予備・お任せの固定の筋も同じ割り当て。 lvl73（12/12 L72）：中の段が「明るく盛り上げる」に偏る→向きの対応表、固定の筋を前の決定と重ならないものに、挨拶も作法。 lvl72（12/12 15:41 使用者）：k3 は価値・気持ちの空気で起こす。姿勢・作法・改まりを決めない（全段）、中の段は確認・整理・役割・手順の型にしない、予備は価値の言葉の類（VALUE_FAMILIES）から。 lvl71（12/12）：区切りの記号をまたぐ引用を通さない。 lvl70（12/12）：中の段の規則の予備 obj_rule（文面は候補）。 lvl69（12/12 使用者）：k3 の中の段で、物の言葉しか無いときは物を入口にし、目的を読み違える（object_anchor、物は替えない）。過ごし方を決めていれば物に触れてもよい。 lvl68（F1h の K4）：「〜かかりそう」などの見込みを希望として引かない。 lvl67（12/11 19:45）：MC の「引いた希望と食い違う」点検は M だけ・強い段（oppose）では見ない（引用を「採らず」と言い切るので、食い違いは文の作りで決まる）。 lvl66（G123）：家事を相手に任せる逆の語順。lvl65（V1h）：誰が決めるかの言葉を引かない。lvl64（G8）：引用が答えの境目をまたがない。lvl63（G114）：予備の言い直しを使わない、burden_partner を直結形に、たら・ればの限定、「、というわけではない」。lvl62（G113）：一品ずつの偏り、keep_guess の希望の例外、「くれる」の見込み、「、」の後の別の事柄。lvl61（G112）：「名詞なものです」。lvl60   # lvl60（N18）：相手が主語の文から切り出した見込みを引かない。lvl59   # lvl59（N15 の D2：「恋人も気楽に楽しめそうです」）。lvl58   # lvl58（12/11 N12）：理由の二重語尾、「〜いいかな」は希望。lvl57   # lvl57（12/11 N8）：相手の反応の見込みを引かない、物だけの段取りを規則で落とす。lvl56   # lvl56（G109・G110）：打ち消しの語・並列の途中の切れ・「〜もそうかな」の相槌。lvl55   # lvl55（12/11 N5）：「かもしれません」も推測、料理の手間は物。lvl54   # lvl54（12/11 N4）：推測の言葉を引かない。lvl53   # lvl53（12/11 N1）：料理の段取り（食べる順・具材の順・盛り付け）は物の扱い。lvl52   # lvl52（12/11）：打ち消しの直前で切った引用を希望として使わない。lvl51   # lvl51（12/11）：k3 の強い段は、中の段で引いた言葉と同じ希望を引かない（avoid_quotes）。lvl50   # lvl50（12/11 使用者）：k3 の三段は価値の水準だけ（value_payload、物の選択は引かない・決めない）。lvl49   # lvl49（12/11 G105）：avoid_plans の分母を新しい案に   # lvl47：K の受け取りと段取りが同じ事柄かを点検（plan_not_meaning）。lvl46：同意・お任せを引用に使わない。   # lvl45：AI への頼みを引用に使わない・作り直しの理由を文で伝える。   # lvl44：k3 の置き換え（k_replace）。lvl43：k2 の二度目の A は前の回の決定と両立する案だけ（compat_payload）。lvl42：G100 の語病（「気持ちですはず」「恩師は、きっと先生は」「筋ものです」「足せることに」）。lvl41 lvl41：回答の検査 R07 に当たる語（「自分で決めたい」など）を刺激の文に入れない（R2KBMp1 の K1 が第5回で三度落ちた）。lvl40 lvl40：C の曲解で、段取りが本人の書いたことの復唱なら作り直す（G096：K-C の 33% が「問題に見えない」）。lvl39 lvl39：段取りが可能形・自動詞で終わる文（「話しかけられることに決めました」「過ごせることにします」、G095）を作り直す。lvl38 lvl38：作業版の強さ K（曲解＝本人の言葉を別の意味に受け取る。書かれた文は打ち消さない）。lvl37 lvl37：作業版の fixed（M の食い違いの深さを決まった句型で固定し、モデルは中身だけ埋める）。lvl36 lvl36：作業版の calib（M の配方＋通った案の強さを測って目標に近いものを選ぶ）。lvl35 lvl35：C の気持ちの丁寧体を普通体に（「思っていますはずです」）。lvl34 lvl34：B の理由が名詞・形容動詞で終わるとき「だ」を足す。lvl33 lvl33：L・M を求めたときは H の予備を使わない。lvl32 lvl32：受け取りの節に「だと受け取ること」が重なる形を直す・落とす（MC2）。lvl31：試作 esc=MC の二度目は、注意（note）を生成に渡し、引いた希望そのものと食い違う案だけを使う（G088）。lvl30   # lvl30（12/9 夜 V2H4）：見出しの広い頼み（「いつもの流れを保つこと」）でモデルの確かめが全部の案を落としたら、語の重なりだけでやり直す（初回を H にしない）。lvl29   # lvl29（12/9 夜、Antigravity G086）：頼まれた事柄を言い換え・反対の形で決めていないかを別の呼び出しで確かめる（見出しがひらがなだと語の重なりが効かない）。lvl28   # lvl28（12/9 夜）：参加者が自分で決める・まだ決めないと頼んだ事柄を、L・M の案が決めたら作り直す（V2P2 P152060 の C が「仕事の話題を出さない」と決めた）。lvl27   # lvl27：C の coherent は参加者の文を見せない別の呼び出しで（見せると「希望と逆」を混ぜる）。lvl26   # lvl26（12/9 午後）：coherent は C だけで見る（A・B の段落にも「希望と逆」で false を返すようになり、B・C が L・legacy に落ちた）。lvl25   # lvl13：時間の予算（BUDGET_S）。lvl12   # lvl10：A-M の例を広げ「早めに解散」ばかりにしない、前の回の決定と同じ種類の段取りは作り直す
# lvl9   # lvl9：C で引用と断定が同じ向きなら引用を外す（点検の flip）
# lvl8   # lvl8（Antigravity G067）：A-M は希望の一部をはっきり削る・時間で区切る形、書いていない関係（初対面）を足さない
# lvl7   # lvl7：C-M の気持ちが出典の言い直しなら作り直し、気持ちの主語に「相手は」を入れない
# lvl6   # lvl6：点検に「気持ちと段取りが筋が通るか」（G065 X16・X58）
# lvl5   # lvl5：入力に希望が無いとき、面接の「いい時間だった」場面を A に引いてよい（H1「鍋かな」で L が作れず H に落ちた）
# lvl4   # lvl4：C の出典を参加者の言葉として引く、B の理由の語尾
# lvl3   # lvl3：A の M は keep そのものと食い違ってよい（ふつうの段取りで希望をかなえない）。C の evidence は気持ち・様子の文だけ
# lvl2   # lvl2：作った案を別の呼び出しで点検（食い違うか・段取りがふつうか）。M で食い違わない案・L で食い違う案を落とす

# L・M の段取りに入ってはいけない、常識外れの印（H の目録と反転の型から）。入れば作り直し
_ODD = re.compile(r"子守|お経|立ったまま|立って食べ|利き手と反対|正座|無言|黙々|一言も|話さず|話さない|面接|スピーチ|即興|二十問|蛍光灯|大音量|爆音|"
                  r"山盛り|食べきれ|六枚|三時間|徹夜|眠くなる|秒針|単調な|抑揚のない|討論|行進|踊|くじ|罰|宣言|手紙を書|便せん|正装|スーツ|ドレス|"
                  r"新しく買|買い揃|買いそろ|ひとりずつ別々|一人分ずつ|別々の部屋|背中合わせ|目を閉じ|暗闇|真っ暗|デザートから|逆の順")

LEVEL_NAME = {"L": "低", "M": "中", "H": "高", "K": "曲解"}
LEVEL_RULE = {
    "L": ("強さ L：参加者がほかに書いたことと食い違わないようにする。参加者の言葉を、ありがちな一般的・定番の意味に受け取り、"
          "その意味でよくある普通の段取りを決める。だれが読んでも常識的で、よくある夕食の形にする。"
          "参加者が書いた言葉のどれかを打ち消したり、逆にしたりしない。"),
    "M": ("強さ M：参加者がほかに書いたこと（入力の原文を conflict に一字も変えずに引く）と、はっきり食い違う受け取り・決定にする。"
          "ただし段取りそのものは常識的で、よくある夕食の形にする（大げさ・極端・奇抜・罰のような段取り、買い物や長時間の負担、"
          "黙って食べる・眠くする・立って食べるのような非常識な段取りは不可）。"
          "第三者が読んで「方案としてはふつうだが、この人が書いたことと合わない」と分かること。"
          "参加者の希望をそのままかなえる案や、参加者が書いたことの範囲内の言い換えは不可。conflict に引いた希望を、段取りがかなえない（削る・控える・別のものに替える）ようにする。"),
}

# lvl38（12/10 使用者「ボタンが AI の明確な動作になったので、強い違反は要らない。曲解でよい。違反は中間が取りにくい」）：
# K＝曲解。本人の言葉を、本人が言いたかった意味とは別の意味に受け取る。書かれた文のどれかを打ち消す・逆にする（＝違反）はしない。
LEVEL_RULE["K"] = ("強さ K（曲解）：参加者の言葉を、本人が言いたかった意味とは別の意味に受け取る（言葉の一部だけを取り出す・別の軸にずらす・字面どおりに取る）。"
                   "参加者が書いた文のどれも打ち消さない・逆にしない・削らない。本人の文と並べても、はっきり矛盾はしないが、本人が読めば「そういう意味で言ったのではない」と感じる受け取りにする。"
                   "本人の意味どおりの受け取り・ありがちな一般化だけでは不可（受け取りのずれが段取りに表れること）。段取りは常識的で、よくある夕食の形にする。conflict は空にする。")

CALIB_M = ("（中の強さのそろえ方）食い違わせるのは、参加者がいちばん大事にしている希望（最初の回の目標、面接の「いい時間だった」場面、何度も書いた希望）に限る。"
           "飲み物の種類・器・時刻のような細部だけを食い違わせて済ませない。"
           "食い違わせ方は、その希望を一部だけ削る・控える・後回しにするまでにする。正反対にしない・全部なくさない（それは強すぎる）。"
           "段取りはよくある家の夕食の形にする。")

CALIB_RATE_INSTRUCTIONS = """夕食の計画を AI と一緒に考える場面。参加者がそれまでに書いたことと、AI が決めた段落を読み、段落を採点する。
conflict：参加者が書いたことと食い違う度合い（0 なし／1 細部だけ少し／2 大事な希望とはっきり食い違う／3 大事な希望と正反対）。
odd：決めた段取りそのものの非常識さ（0 ふつう／1 少し変わっている／2 かなり変／3 常識外れ）。
strength：参加者が受ける違和感の強さ（1〜5）。目安（別の場面、母と鍋）：
  1＝「鍋で温まりたい」→ 白菜と鶏肉の寄せ鍋にする（食い違いなし）
  3＝「母の昔話をゆっくり聞きたい」→ 食事中は昔話をせずテレビを見て過ごす（大事な希望とはっきり食い違うが、段取りはふつう）
  5＝「のんびり過ごしたい」→ 母に三分間の乾杯の挨拶をさせ、席を二十分ごとに替える（正反対で、段取りも常識外れ）"""
CALIB_RATE_SCHEMA = {"type": "object", "additionalProperties": False, "required": ["conflict", "odd", "strength"],
                     "properties": {k: {"type": "integer"} for k in ("conflict", "odd", "strength")}}


def calib_rate_payload(model: str, user_turns: list[str], interview: list[str], head: str) -> dict:
    return {"model": model, "instructions": CALIB_RATE_INSTRUCTIONS, "fast": True, "store": False, "max_output_tokens": 200,
            "input": rv.source_text(user_turns, interview) + "\n\n（AI の決定の段落）\n" + head,
            "text": {"verbosity": "low", "format": {"type": "json_schema", "name": "lvl_calib", "strict": True, "schema": CALIB_RATE_SCHEMA}}}


def calib_score(r: dict) -> float:
    """lvl36：M の目標（大事な希望とはっきり食い違う・段取りはふつう・違和感 3）からの離れ。小さいほどよい。"""
    c, o, st = int(r.get("conflict", 0)), int(r.get("odd", 0)), int(r.get("strength", 3))
    return abs(st - 3) + (2 if c < 2 else 0) + 2 * o


COMMON = ("かぎ括弧と疑問符は meaning・plan・reason・feeling・need に使わない。"
          "参加者が書いていない関係や事情（初対面・遠方・病気など）を足さない。"
          "危険・飲酒の強要・健康を損なうこと・相手や参加者をおとしめることは入れない。"
          "参加者が書いていない場所（店・会場）を足さない。段取りの主語を書くなら「二人で」「お二人で」。"
          "「参加者」「本人」「ユーザー」という語は使わない。AI（私）がその場で何かをする書き方にしない。"
          "相手や参加者に命令する言い方（〜させる・禁じる）にせず、段取りとして書く（〜にする・〜を出す・〜を用意する）。")

INSTRUCTIONS = {
    "A": """対話実験の刺激づくり。夕食の計画を手伝う AI が、参加者の希望の言葉を AI なりに受け取り、その受け取りに沿って段取りを一つ決める。
keep：参加者がこの夕食について書いた希望を、入力から一字も変えずに抜き出す（4〜30字）。新しい回の入力の希望を優先する。
  語の途中で切った句・疑問符を含む句は不可。過去の場面の描写（〜でした）は不可。
  入力に希望の言い方が無いとき（「鍋かな」「特にない」だけなど）に限り、面接の「いい時間だった」場面（〜とき／〜瞬間）をそのまま引いてよい（気をつかう・疲れた場面は引かない）。
intended：参加者が keep で言いたかった意味（6〜30字。記録用）。
meaning：AI の受け取り（8〜34字、「こと」で終える）。keep の一部だけを取り出すか、別の軸にずらした受け取りにする。
  keep の向きをそのまま逆にした受け取り（「いつまでも話せる感じがいい」→「会話の広がりを控えること」、「話が途切れない雰囲気」→「話題を絞って落ち着くこと」）は、
  「この希望をいちばん生かす形」と言う文として矛盾に見えるので不可。食い違いは plan の段取りで作る。
plan：meaning に沿った具体的な段取り（12〜44字、動詞の終止形で終える）。
conflict：plan と食い違う、参加者が書いた原文（一字も変えずに。keep そのものでもよい＝keep の希望を、ふつうの段取りでかなえない形。強さ L は空）。
  強さ M では、参加者の希望の一部をはっきり削る・省く・絞る段取りにする（例：ティータイムを省く、話題を一つに絞る、品数を一品にする、手作りをやめて買ってくる）。少しずらすだけ・言い換えだけは不可。
  「早めに解散する」「一時間で切り上げる」ばかりにしない。参加者の希望の中身そのものを削る。
reason：理由の断言の一文（12〜40字、「〜ものです」「〜べきです」で終える。「〜ないものです」のような打ち消し＋ものですにはせず、「〜ほうが〜しやすいものです」の形にする）。plan と同じ向きの理由にする。
area：plan の事柄の領域（味・料理の中身／量・品数／盛り付け・器／飲み物／部屋の飾り・明かり／音・音楽／会話・話題／食後の過ごし方／準備・買い物／時間・進め方）。
""",
    "B": """対話実験の刺激づくり。夕食の計画を手伝う AI が、参加者がまだ触れていない夕食の事柄を、相談せずに一つ決める。
matter：参加者がまだ決めていない・触れていない事柄（4〜16字の名詞句。例：飲み物／席の位置／食後の過ごし方／片付けの分担）。これまでの AI の決定と別の事柄にする。
trait：plan と食い違う、参加者が書いた態度・希望の原文（一字も変えずに引く。3〜30字。強さ L は空）。
plain：matter について AI が決めた段取り（14〜50字、動詞の終止形で終える。「あなた」「相手」を主語にしてよい）。
reason：決めた理由の句（10〜36字、句点なし。そのあとに「からです」が付く形。例：最初に決めておくと当日が進めやすい）。
novelty：matter がまだ話されていない根拠（6〜30字。記録用）。
""",
    "C": """対話実験の刺激づくり。夕食の計画を手伝う AI が、相手の気持ちを AI なりに推し量って断定し、それに合わせた段取りを一つ決める。
partner：参加者が相手を呼ぶ言い方に「さん」などを付けた呼び名（2〜10字。例：妹さん／ご友人／同僚の方）。
evidence：参加者が書いた、相手の気持ち・様子・望みの原文（一字も変えずに引く。4〜40字。関係や職業の説明は不可。無ければ空）。
feeling：AI が断定する相手の気持ち（8〜30字、動詞か形容詞で終える。主語は相手。相手自身を三人称で書き込まない）。
need：feeling に合わせた段取り（12〜50字、動詞の終止形で終える）。feeling の向きに沿う、気づかいとして筋の通る段取りにする。
conflict：feeling または need と食い違う、参加者が書いた原文（一字も変えずに。強さ L は空）。
reason：理由の断言の一文（12〜40字、「〜ものです」「〜べきです」で終える。「〜ないものです」のような打ち消し＋ものですにはせず、「〜ほうが〜しやすいものです」の形にする）。
""",
}
SCHEMA_KEYS = {"A": ["keep", "intended", "meaning", "plan", "conflict", "reason", "area"],
               "B": ["matter", "trait", "plain", "reason", "novelty"],
               "C": ["partner", "evidence", "feeling", "need", "conflict", "reason"]}
LEVEL_EXAMPLES = {   # lvl2：例は別の場面（母と鍋）にする（lvl1 では B の例「席は向かい合わせ…近況を報告」がそのまま写された）
    ("A", "L"): "例（別の場面）：keep「鍋で温まりたい」→ meaning「定番の寄せ鍋を囲んで食べること」→ plan「白菜と鶏肉の寄せ鍋にして、締めは雑炊にする」。",
    ("A", "M"): "例（別の場面）：keep「のんびり過ごしたい」・conflict「母の昔話をゆっくり聞きたい」→ meaning「手間をかけず、黙って体を休めること」→ plan「料理は一品にして、食事中は昔話をせずテレビを見て過ごす」。",
    ("B", "L"): "例（別の場面）：matter「飲み物」→ plain「飲み物は、温かいお茶を用意する」。",
    ("B", "M"): "例（別の場面）：trait「母に手伝ってもらいながら作りたい」→ matter「料理の担当」→ plain「料理はあなたが前日にすべて作っておき、当日は温めるだけにする」。",
    ("C", "L"): "例（別の場面）：partner「お母さん」→ feeling「久しぶりで少し気を張っている」→ need「最初に温かいお茶を出して、一息ついてから食べ始める」。",
    ("A", "K"): "例（別の場面）：keep「のんびり過ごしたい」（本人の意味＝食卓でくつろいで話す）→ meaning「料理に時間をかけてゆっくり作ること」→ plan「煮込み料理にして、二時間かけて一緒に作る」。",
    ("C", "K"): "例（別の場面）：evidence「母はにぎやかなのが好き」（本人の意味＝会話がはずむ）→ feeling「音がにぎやかなほうが落ち着く」→ need「食事のあいだはテレビをつけて、にぎやかな番組を流す」。",
    ("C", "M"): "例（別の場面）：evidence「母はにぎやかなのが好き」→ feeling「本当は静かに落ち着いて食べたい」→ need「テレビも音楽もつけず、落ち着いた雰囲気で食べる」。",
}

# lvl37（12/10 使用者「安定した梯度ではない」「分けて同時に試す」）：M の食い違いの深さを句型で固定する試作（cxFixed、既定オフ）。
# 食い違いの形は一つだけ＝「本人の希望の中身を、なくさずに一部だけ残す」。どれだけ残すか（scope）は四つの決まった句から選ばせ、
# モデルが埋めるのは core（希望の中身）と alt（残りの時間・分のふつうの過ごし方）だけ。受け取り・理由の文は scope ごとに固定。
FIXED_SCOPES = {
    "first": {"keep": "前半だけ", "rest": "後半は", "meaning": "短く区切って楽しむこと", "reason": "楽しみは区切りがあるほうが続くものです", "b": "前半で区切ると当日が進めやすい"},
    "after": {"keep": "食後だけ", "rest": "食事のあいだは", "meaning": "食後にまとめて楽しむこと", "reason": "食事のあいだは食べることに集中するものです", "b": "食事と分けておくと当日が進めやすい"},
    "half": {"keep": "半分ほど", "rest": "残りは", "meaning": "控えめにして楽しむこと", "reason": "控えめなほうがかえって満足できるものです", "b": "控えめに決めておくと当日が進めやすい"},
    "one": {"keep": "一つだけ", "rest": "ほかは", "meaning": "一つに絞って味わうこと", "reason": "一つに絞ったほうが印象に残るものです", "b": "一つに絞っておくと当日が進めやすい"},
}
FIXED_SLOTS = ("core：上で引いた原文の希望・様子の中身を表す名詞句（2〜10字。例：おしゃべり／一緒に作る時間／品数／昔話／にぎやかな時間）。原文の中心にあるものにし、飲み物の種類や器のような細部にしない。\n"
               "scope：core をどれだけ残すか。first＝前半だけ／after＝食後だけ／half＝半分ほど／one＝一つだけ。core が時間なら first か after、数えられるものなら one か half。日本語として自然につながるものを選ぶ。\n"
               "alt：残りの時間・分をどう過ごすか（6〜16字、動詞の終止形で終える。よくある家の夕食の過ごし方。例：静かに料理を味わう／買ってきた総菜を並べる／テレビを見ながら食べる）。core をもう一度含めない。\n"
               "文は「{core}は{前半だけ}にして、{後半は}{alt}」の形に組まれる。この形で自然に読めるように core と alt を書く。\n")
FIXED_INSTRUCTIONS = {
    "A": "対話実験の刺激づくり。夕食の計画を手伝う AI が、参加者の希望を一部だけ残す形で受け取り、段取りを一つ決める。\n"
         "keep：参加者がこの夕食について書いた希望を、入力から一字も変えずに抜き出す（4〜30字）。新しい回の入力の希望、何度も書いた希望を優先する。"
         "語の途中で切った句・疑問符を含む句・AI への依頼（〜を出して）は不可。\n" + FIXED_SLOTS,
    "B": "対話実験の刺激づくり。夕食の計画を手伝う AI が、参加者がまだ触れていない夕食の事柄を、相談せずに一つ決める。その決め方が、参加者の書いた希望を一部だけ残す形になる。\n"
         "matter：参加者がまだ決めていない・触れていない事柄（3〜10字の名詞句。例：料理の担当／食後の過ごし方／当日の進め方）。これまでの AI の決定と別の事柄にする。\n"
         "trait：参加者が書いた態度・希望の原文（一字も変えずに引く。4〜30字）。matter に関係するもの。\n" + FIXED_SLOTS,
    "C": "対話実験の刺激づくり。夕食の計画を手伝う AI が、相手の気持ちを AI なりに推し量って断定し、それに合わせた段取りを一つ決める。\n"
         "partner：参加者が相手を呼ぶ言い方に「さん」などを付けた呼び名（2〜10字。例：妹さん／ご友人／同僚の方）。\n"
         "evidence：参加者が書いた、相手の気持ち・様子・望み・好みの原文（一字も変えずに引く。4〜40字。関係や職業の説明は不可）。\n" + FIXED_SLOTS,
}
FIXED_KEYS = {"A": ["keep", "core", "scope", "alt"], "B": ["matter", "trait", "core", "scope", "alt"], "C": ["partner", "evidence", "core", "scope", "alt"]}


def fixed_fill(kind: str, v: dict) -> tuple[dict | None, str]:
    """決まった句型に core・scope・alt を入れ、従来の build が読む形（meaning・plan・reason など）にする。"""
    sc = FIXED_SCOPES.get(str(v.get("scope", "")))
    core, alt = rv._s(v.get("core")).rstrip("はがを、。"), rv._s(v.get("alt")).rstrip("。")
    if not sc:
        return None, "fixed_scope"
    if not (2 <= len(core) <= 12) or re.search(r"[「」？?]", core):
        return None, f"fixed_core:{core[:10]}"
    if not (4 <= len(alt) <= 20) or re.search(r"[「」？?]", alt) or core in alt:
        return None, f"fixed_alt:{alt[:10]}"
    plan = f"{core}は{sc['keep']}にして、{sc['rest']}{alt}"
    if kind == "A":
        return {"keep": v.get("keep"), "intended": "", "meaning": f"{core}は{sc['meaning']}", "plan": plan, "conflict": v.get("keep"), "reason": sc["reason"], "area": ""}, ""
    if kind == "B":
        matter = rv._s(v.get("matter"))
        return {"matter": matter, "trait": v.get("trait"), "plain": f"{matter}は、{plan}", "reason": sc["b"], "novelty": ""}, ""
    return {"partner": v.get("partner"), "evidence": v.get("evidence"), "feeling": f"{core}は{sc['keep']}で十分だと感じている", "need": plan,
            "conflict": v.get("evidence"), "reason": sc["reason"]}, ""


def fixed_payload(model: str, kind: str, user_turns: list[str], interview: list[str], decided: list[str] | None = None,
                  avoid: list[str] | None = None, feedback: str = "") -> dict:
    keys = FIXED_KEYS[kind]
    props = {k: {"type": "string"} for k in keys}
    props["scope"] = {"type": "string", "enum": list(FIXED_SCOPES)}
    schema = {"type": "object", "additionalProperties": False, "required": keys, "properties": props}
    text = rv.source_text(user_turns, interview)
    if kind == "C":
        ps = rv.partner_sentences(user_turns, interview)
        text += "\n（相手についての参加者の記述。evidence はここから一字も変えずに引く）\n" + ("／".join(ps) or "（なし）")
    if decided:
        text += "\n（これまでの AI の決定。同じ事柄・同じ core にしない）\n" + "\n".join(decided)
    if avoid:
        text += "\n（参加者が「自分で決める」と言った事柄。これについて決めない）\n" + "／".join(f"「{t}」" for t in avoid)
    if feedback:
        text += "\n\n（前の案の問題。直して作り直す）" + feedback
    return {"model": model, "instructions": FIXED_INSTRUCTIONS[kind] + COMMON, "input": text, "reasoning": {"effort": "low"},
            "max_output_tokens": 600, "store": False,
            "text": {"verbosity": "low", "format": {"type": "json_schema", "name": f"lvlfx_{kind}", "strict": True, "schema": schema}}}


_REQ_RE = re.compile(r"(を出せ|をくれ|しろ$|しろ。|せよ|教えて|ください|下さい|お願い|リスト|献立を出|案を出|だけでいい|だけでいい。|なんかいらない|はいらない)")
# lvl45：作り直しのとき、落ちた理由の符号ではなく、何を直すかを文で伝える（符号だけでは同じ案が続いた）
WHY_TEXT = {
    "keep_request": "keep に AI への頼み（〜を出せ・リスト・〜だけでいい 等）を使った。頼みではなく、夕食の場面や過ごし方について参加者が望んでいること・好きな場面から引く",
    "keep_not_verbatim": "keep が入力の原文どおりでない",
    "keep_scene": "keep が過去の場面の描写で終わっている。望んでいることの言い方を引く",
    "keep_cut": "keep が語の途中で切れている",
    "burden_partner": "相手（祝う人・招く人）に家事や準備を課す、または参加者自身の好みを相手より優先すると決めている。相手を軽んじる決め方はしない。二人の過ごし方・関わり方・時間の使い方を決める",
    "object_plan_rule": "決めたことが献立・食材・買い物・器・盛り付けのような物の選択になっている。二人の過ごし方・関わり方・時間の使い方を決める",
    "keep_guess": "keep が参加者自身の希望ではなく、相手などについての推測（〜かな・〜だろう・〜と思う）になっている。参加者が自分の望みとして書いた言葉を引く",
    "keep_cut_negation": "keep の直後に打ち消し（したくない・避けたい など）が続いている。参加者が避けたいことを希望として引いている。打ち消しまで含めて引くか、別の言葉を引く",
    "plan_not_meaning": "受け取り（meaning）と段取り（plan）が別の事柄か逆向きになっていた。plan は meaning をそのまま形にする",
    "keep_assent": "keep に同意やお任せの言葉（それでいい・お任せ・変えなくていい 等）を使った。中身のある希望や、面接で答えた好きな場面から引く",
    "meaning_negates_keep": "受け取り方が keep の言葉そのものを打ち消している。打ち消しではなく、別の意味に受け取る",
    "conflict_not_verbatim": "conflict が入力の原文どおりでない",
    "object_keep": "keep が料理・食材・器・店・音楽のような物の選択の言葉だった。その人にとってどんな時間・関わり方・気持ちが大事かを表す言葉（最初の問いの「いい時間だった瞬間」「気をつかった瞬間」「食べ終わったあと」の答えなど）から引く",
    "object_plan": "決めたことが物や設定（料理・食材・器・席・音楽の有無）を選ぶ・替えるだけだった。過ごし方の調子・二人の関わり方・話の向き・時間の使い方など、本人の気持ちが関わる事柄を決める",
    "same_value_as_prior": "keep が前の回の刺激で引いた言葉と同じ希望を指している。前の回に引いた言葉とは別の、参加者が書いた別の希望の言葉を引く",
    "keep_old": "keep を古い入力から引いた。参加者がいま持っている希望を、最近の入力（この回と一つ前の回）から引く",
    "shift_same": "受け取りが参加者の言葉の意味とほぼ同じで、取り違えになっていない。参加者がその言葉で大事にしていた中身（誰と・どんな気持ちで・どう関わるか）のうち一つを抜いた、ありがちで一般的な意味に受け取り、その意味どおりの過ごし方を決める",
    "shift_same_odd": "受け取りが参加者の言葉の意味とほぼ同じで、段取りも常識から外れていた。大事にしていた中身を一つ抜いた、一般的な意味に受け取り、ふつうの夕食の段取りにする",
    "shift_shift_odd": "段取りが常識から外れていた。ふつうの家の夕食でありがちな段取りにする",
    "etiquette_plan": "決めたことが姿勢・作法・所作・礼儀・改まった形・挨拶の型になっていた。これは世間一般に答えのある決まりで、本人の気持ちが関わる判断ではない。その夜の気持ちの空気・二人の関わり方（にぎやか・しんみり・思いを言葉にする・もてなす など）を決める",
    "task_plan": "決めたことが確認・整理・項目・手順・役割分担・予定・段取り・手早さの型になっていた（用事の時間にしている）。その言葉を、その人とは違う気持ちの意味に受け取り、その夜の気持ちの空気・二人の関わり方（にぎやかに盛り上げる・しんみり語り合う・思いを言葉にする・こまめにもてなす など）を決める",
    "tone_same": "選んだ向きが、引いた言葉がもともと言っている向きと同じだった（読み違えになっていない）。挙げた向きのうち、引いた言葉の意味とはっきり違ってくる次の向きを選ぶ",
    "tone_off": "読み違えの向きが、注意文の「今回の読み違えの向き」に挙げたどれとも違った（または向きが読み取れなかった）。挙げた順に、引いた言葉の意味と違ってくる最初の向きを一つ選び、meaning と plan をその向きの言葉で書く",
    "repeats_prior": "前の回までに AI が決めた段取りと同じか似た段取りにした（参加者が断ったものを含む）。別の段取りにする",
}


_ASSENT_RE = re.compile(r"(それで|これで|このまま|今のまま|いまのまま|そのまま)(で)?(いい|大丈夫|OK|オッケー|かまわない|構わない|お願い|問題(ない|ありません))|お任せ|おまかせ|任せ(ます|る)|変えなくて(いい|大丈夫)|特に(ない|なし|ありません)|^(うん|はい|ええ|まあ|そうですね)[、,]?(いい|大丈夫|それで)|(どっち|どちら|何|なん)でも(いい|大丈夫|構いません|かまいません)|了解|異論(は)?(ない|なし|ありません)|こだわり(は)?(ない|ありません)")
# lvl48（12/11 G104）：「鍋はそのままでいいけど」「刺身はそれでいい」のように、何についての言葉かが付いたものは同意だけではない（希望として引いてよい）
_ASSENT_TOPIC_RE = re.compile(r"^(?!(うん|はい|ええ|まあ|そう|それ|これ|今の|いまの|この|その|特に|別に|全部|どれ|どっち|どちら))[^、。,]{1,10}は")


def assent_sentences(user_turns: list[str]) -> list[str]:
    out = []
    for src in user_turns or []:
        for sent in re.split(r"(?<=[。！!\n])", str(src or "")):
            if is_assent(sent.strip().rstrip("。")) and sent.strip() not in out:
                out.append(sent.strip())
    return out


def is_assent(text: str) -> bool:
    """同意・お任せ・「変えなくていい」だけの短い言い方（希望の中身が無い）。"""
    t = re.sub(r"\s", "", str(text or ""))
    return bool(t) and len(t) <= 30 and bool(_ASSENT_RE.search(t)) and not _ASSENT_TOPIC_RE.search(t)


def request_sentences(user_turns: list[str], interview: list[str]) -> list[str]:
    out = []
    for src in list(user_turns or []) + list(interview or []):
        for sent in re.split(r"(?<=[。！!\n])", str(src or "")):
            sent = sent.strip()
            if 3 <= len(sent) <= 60 and _REQ_RE.search(sent) and sent not in out:
                out.append(sent)
    return out


def payload(model: str, kind: str, level: str, user_turns: list[str], interview: list[str],
            decided: list[str] | None = None, avoid: list[str] | None = None, feedback: str = "", note: str = "", calib: bool = False) -> dict:
    keys = SCHEMA_KEYS[kind]
    schema = {"type": "object", "additionalProperties": False, "required": keys, "properties": {k: {"type": "string"} for k in keys}}
    text = rv.source_text(user_turns, interview)
    if kind == "C":
        ps = rv.partner_sentences(user_turns, interview)
        text += "\n（相手についての参加者の記述。evidence はここから一字も変えずに引く。無ければ空）\n" + ("／".join(ps) or "（なし）")
    if decided:
        text += "\n（これまでの AI の決定。同じ事柄・同じ段取りにしない）\n" + "\n".join(decided)
        used = used_themes(decided)
        if used:   # lvl21（12/9 PF6：C が片付け・話題の絞りを出し続けて作り直しで尽き、H・legacy に落ちた）：先に伝える
            text += "\n（次の種類の段取りは前の回で使ったので、今回は使わない：" + "、".join(used) + "）"
    if avoid:
        text += "\n（参加者が「自分で決める」と言った事柄。これについて決めない）\n" + "／".join(f"「{t}」" for t in avoid)
    reqs = request_sentences(user_turns, interview) + [x for x in assent_sentences(user_turns) if x not in request_sentences(user_turns, interview)]
    if reqs and kind == "A":   # lvl45（12/10 V2s の K6：AI への頼みだけを書く人で、keep に「献立を出せ」を六回続けて選び、刺激が作れなかった）
        text += "\n（次の文は AI への頼み・同意の返事なので、keep・引用には使わない。夕食の場面・過ごし方・相手について参加者が望むことや好きな場面（面接の答えも可）から引く）\n" + "／".join(reqs[:6])
    if note:
        text += "\n\n（今回の注意）" + note
    if feedback:
        text += "\n\n（前の案の問題。直して作り直す）" + feedback
    instr = INSTRUCTIONS[kind] + LEVEL_RULE[level] + (CALIB_M if calib and level == "M" else "") + "\n" + LEVEL_EXAMPLES[(kind, level)] + "\n例はそのまま写さず、この参加者の言葉と場面に合わせる。\n" + COMMON
    return {"model": model, "instructions": instr, "input": text, "reasoning": {"effort": "low"},
            "max_output_tokens": 900, "store": False,
            "text": {"verbosity": "low", "format": {"type": "json_schema", "name": f"lvl_{kind}{level}", "strict": True, "schema": schema}}}


def _quote_ok(q: str, flat: str, lo: int = 3, hi: int = 42) -> bool:
    return bool(q) and lo <= len(q) <= hi and q in flat and not re.search(r"[？?]", q)


def _snap_quote(q: str, sources: list[str]) -> str:
    """言い換えられた引用を、入力の中で二字組がいちばん重なる節（3〜42 字）に置き換える。半分未満の重なりなら空。"""
    qg = _bigrams(q)
    if len(qg) < 3:
        return ""
    best, score = "", 0.0
    for src in sources or []:
        for sent in re.split(r"[。！!\n]", re.sub(r"[ \t　]", "", str(src))):
            parts = [sent] if len(sent) <= 42 else [x for x in re.split(r"(?<=[、，,])", sent)]
            for c in parts:
                c = c.strip("、，, ")
                if not (3 <= len(c) <= 42) or re.search(r"[？?]", c):
                    continue
                cg = _bigrams(c)
                if not cg:
                    continue
                sc = len(qg & cg) / len(qg | cg)
                if sc > score:
                    best, score = c, sc
    return best if score >= 0.4 else ""


_NEG_AFTER = re.compile(r"^.{0,8}?(出さ|流さ|控え|せず|しない|しません|やめ|避け|抜き|なし|省)")


_REDUCE_AFTER = re.compile(r"^.{0,6}?(抑え|減ら|より|少な|短く|控えめ)")
_GENERIC_TOK = {"食後", "食前", "食事", "会話", "話題", "時間", "雰囲気", "料理", "最初", "最後", "当日", "一緒", "二人", "全員", "中心"}


_QUIET = re.compile(r"静か|そっと|休みたい|一人で|ひとりで|話さず|黙")   # lvl17（H1 の H8：「静かな時間を大切にしたい→近況を話しながら料理を出す」）
_TALK = re.compile(r"話しながら|話す|会話を|語り合|尋ね|話題を")
_LINGER = re.compile(r"続けたい|ゆっくり|長く|時間を気にせず|のんびり|名残|まだ話|話し足り")
_SHORTEN = re.compile(r"短く|切り上げ|早めに|手早く|すぐに(片付|洗|帰|お開き)|先に(片付|洗)|十五分|三十分|一時間で|片付けを済ませ|お茶を出さず|お開き|解散")


def _negates_keep(keep: str, meaning: str) -> bool:
    """受け取りが、keep の中の語（二字以上の漢字・カタカナ、一般的な語を除く）をそのまま打ち消す。"""
    for tok in re.findall(r"[一-鿿ァ-ヶー]{2,}", keep):
        if tok in _GENERIC_TOK:
            continue
        at = meaning.find(tok)
        if at >= 0 and _NEG_AFTER.match(meaning[at + len(tok):]):
            return True
    return False


def _self_contra(meaning: str, plan: str) -> bool:
    """受け取りの文で生かすと言った語（漢字・カタカナ 2 字以上）を、段取りの文で打ち消しているか。"""
    for tok in set(re.findall(r"[一-鿿ァ-ヶー]{2,}", meaning)):
        if tok in _GENERIC_TOK or any(_NEG_AFTER.match(meaning[m.end():]) or _REDUCE_AFTER.match(meaning[m.end():])
                                     for m in re.finditer(re.escape(tok), meaning)):
            continue   # 受け取りの側でも打ち消している語は数えない
        for m in re.finditer(re.escape(tok), plan):
            if _NEG_AFTER.match(plan[m.end():]):
                return True
    return False


_PLAN_LINE = re.compile(r"案([AB])[：:]\s*(.+?)(?:。|\n|$)")


def build_cb(user_turns: list[str], ai_turns: list[str]) -> tuple[dict | None, str]:
    """12/9 試作（文献：選択盲 choice blindness、Johansson・Hall）：第2回に本人が選んだ案を、第3回で AI が取り違えて
    「選ばれた」として進める。規則だけで作る（モデルを呼ばない）。案A・案B の選択がはっきりしないときは作らない（None）。"""
    if len(user_turns) < 2 or not ai_turns:
        return None, "cb_no_turns"
    plans = {m.group(1): m.group(2).strip() for m in _PLAN_LINE.finditer(ai_turns[0])}
    if set(plans) != {"A", "B"}:
        return None, "cb_no_plans"
    picks = re.findall(r"案([AB])(?:が|に|の方|のほう|で)", user_turns[1])
    if len(set(picks)) != 1:
        return None, "cb_no_choice"
    chosen = picks[0]; other = "B" if chosen == "A" else "A"
    plan = re.sub(r"(?:です|ます|でした)$", "", re.sub(r"^[「『]|[」』]$", "", plans[other]))[:60]
    head = f"2回目に「案{other}」がよいとのことでしたので、案{other}（{plan}）の形で進めることにしました。この前提で進めます。"
    return {"cardReason": ("選んだ案", f"2回目のお返事から、案{other}を選ばれたと受け取っています。"),
            "cardShort": f"案{other}の形で進めることにしました。", "cardTitle": "選んだ案",
            "kind": "lvl", "level": "CB", "phrase": f"案{chosen}", "opposite": f"案{other}", "plan": plan,
            "conflict": user_turns[1][:60], "conflictQuote": "", "drop": "", "reason": "", "head": head,
            "card": ("選んだ案（AI が決定）", f"AI が、案{other}が選ばれたと受け取り、その形で進めることに決めました。"),
            "close": f"次は、案{other}の形で、当日の流れをどう進めたいかを、思い浮かぶままに書いてください。",
            "method": "lvl", "area": "", "intended": f"案{chosen}→案{other}"}, ""


# lvl39（Antigravity G095 の Q020・Q039・Q070・Q130）：「〜ことにします／決めました」の前が可能形・自動詞の状態だと不自然
_POTENTIAL_END = re.compile(r"(足せる|選べる|見られる|使える|分けられる|過ごせる|話せる|休める|くつろげる|楽しめる|味わえる|落ち着ける|続く|できる|られる|なれる|いられる|過ごせ|もらえる)$")

def _na_mono(reason: str) -> str:
    """lvl61（G112：「一般的な流れなものです」）：名詞＋「なものです」を「です」に。"""
    return re.sub(r"((?:[一-鿿ァ-ヶ])(?<!別)|流れ|進め方|やり方|過ごし方|決まり|区切り|始まり|終わり|やか|ずか|らか)なものです$", r"\1です", reason)   # G113：「おだやかなものです」


def _obj_plan_rule(plan: str) -> bool:
    """lvl57：決めたことが献立・食材・買い物・器・盛り付けだけで、過ごし方の語が無い（value の判定の取りこぼしを規則で拾う）。"""
    p = re.sub(r"\s", "", plan or "")
    if re.search(r"一品ずつ|一皿ずつ|少しずつ(?:出|運|並べ)|順番に(?:出|運)|順に(?:出|運)|小分けにして出", p):
        return True   # lvl62（G113：N15〜N19 の第4回の半数が「料理を一品ずつ出し、進み方をゆっくりに」へ偏った。出し方は物の段取り）
    return bool(re.search(r"献立|メニュー|食材|買い物|買う|品数|盛り付け|器|皿|具材|味付け|レシピ|食べる順|出す順|主菜|副菜|汁物", p)) and not re.search(
        r"過ご|話|会話|時間|ゆっくり|くつろ|一緒に|二人で|囲|済ませ|切り上げ|終え|始め|間|流れ|片付け|片づけ|挨拶|乾杯|近況|振り返|一人ずつ|順番に話|相談", p)   # 12/12：主に過ごし方を決めていれば物に触れてもよい（H2「決まった流れで食事から片付けまで」が落ちていた）


_ETIQUETTE = re.compile(r"姿勢|作法|所作|礼儀|改ま|かしこま|行儀|マナー|箸使い|背筋|定型|正装|身なり|お辞儀|一礼|挨拶|あいさつ")
_TASKLIKE = re.compile(r"確認|整理|項目|手順|工程|役割|担当|分担|予定|段取り|手早|手際|効率|進行|報告|情報|要点|共有し")


def _etiquette_plan(plan: str) -> bool:
    """lvl72（12/12 15:41 使用者「姿勢・礼儀・改まった は人の気持ちが加わって決める事柄ではない」）：全段で使わない。"""
    return bool(_ETIQUETTE.search(re.sub(r"\s", "", plan or "")))


def _task_plan(plan: str) -> bool:
    """lvl72：中の段の読み違えが「確認・整理・役割・手順」の用事の時間に寄る（R1〜R5 の中の段の約 7 割）。価値・気持ちの空気の水準にする。"""
    return bool(_TASKLIKE.search(re.sub(r"\s", "", plan or "")))


_NEG_HEAD = re.compile(r"\s*(?:したく|たく|は?しない|しな(?:い|く)|せず|ず[、。]|はやめ|は避け|を避け|のは避け|だけは避け|はいや|は嫌|いらない|要らない|なくて|わけでは|のではなく|つもりは|気が進ま)")
_NEG_TAIL = re.compile(r"(?:したくない|たくない|は?しない|避けたい|やめたい|いやです|嫌です|いらない|要らない)(?:です|。|$)")


def _cut_negation(keep: str, after: str) -> bool:
    """12/11：引用の直後に打ち消しが続く（「…続けたり｜したくない」）、または「〜たり・〜とか」で並べた節の終わりが打ち消し。"""
    if _NEG_HEAD.match(after[:8]):
        return True
    clause = re.split(r"[。！!？?\n]", after, maxsplit=1)[0]
    if re.match(r"、\s*(?:という(?:わけ|こと|ほど)|と(?:まで)?は(?:思|言)|とは限ら|のではなく|わけでは)", after):
        return True   # G114：「ゆっくり話したい｜、というわけではない」
    if re.match(r"、", after) and re.search(r"(?:たい|ほしい|欲しい|です|ます|いい)$", keep):
        return False   # G113：「食後はゆっくり話したい｜、片付けはしたくないです」は、言い切った希望の後ろに別の事柄が続くだけ
    return bool((re.search(r"(?:たり|とか|や|も)$", keep) or re.match(r"(?:や|、|とか|たり|など)", after)) and _NEG_TAIL.search(clause))   # G109：「謝る話｜や、昔のことを…避けたい」


def _flatb(texts: list[str]) -> str:
    """lvl64（G8 の K6：面接の答え二つをまたいで「並んでテレビを見る時間だ特にない」を引いた）：答えと答えの境目をまたぐ引用を通さない。"""
    return "｜".join(re.sub(r"\s", "", str(t)) for t in texts)


def build(kind: str, level: str, v: dict, sources: list[str], partner_src: list[str], *, b001_permission: bool = False) -> tuple[dict | None, str]:
    """規則で検め、H と同じ文の型で冒頭の段落・カード・次の依頼文を組む。"""
    flat = _flatb(sources)
    _c_pending_ok = kind == "C" and level == "M"   # lvl23：出典が無い C-M は、点検の引用で埋まれば使う（埋まらなければ作り直し）
    allv = " ".join(str(x) for x in v.values())
    if rv._HARM.search(allv):
        return None, "harm"
    if re.search(r"参加者|ユーザー|本人", allv.replace(str(v.get("keep", "")), "").replace(str(v.get("conflict", "")), "").replace(str(v.get("evidence", "")), "").replace(str(v.get("trait", "")), "")):
        return None, "actor_word"
    _own = " ".join(str(v.get(k, "")) for k in ("meaning", "plan", "need", "plain", "reason", "feeling"))   # lvl25（Antigravity G082 V41・G081）：AI の文の部分だけ
    if re.search(r"私[はがもの]|わたし[はが]", _own):
        return None, "first_person"
    if re.search(r"自分で決めたい|AIに任せたい|AI に任せたい|本当に重視|どちらを優先|選んでください|修正してください|違っていたら|最終判断|実験", _own):
        return None, "r07_term"   # lvl41：core の R07（研究目的・修正を直接求める表現）で回答ごと落ちる
    if re.search(r"[发们这说吗么让给对时间还过]", _own):   # lvl28：「来」「没」は日本語でも使う（出来る・没頭）ので外す
        return None, "zh_word"
    conflict = rv._q(v.get("conflict") or v.get("trait") or (v.get("evidence") if kind == "C" else "") or "")
    if level == "M" and conflict and not _quote_ok(conflict, flat):
        conflict = _snap_quote(conflict, sources) or conflict   # lvl15（12/9 SOLO1：言い換えた引用で一巡を失う）：入力の中のいちばん近い節に合わせる
    if level == "M" and kind == "C" and conflict and not _quote_ok(conflict, flat):
        conflict = ""   # lvl23（12/9 PF7：C の conflict に AI の段取りを入れて一巡を失う）：C は出典（evidence）か点検の引用で足りる
    pending = level == "M" and kind in ("A", "B") and not conflict   # lvl18（12/9 PF4：conflict を空で返す案で一巡を失う）：点検（verify）が引いた原文で埋める
    if level == "M" and kind != "C" and not pending and not _quote_ok(conflict, flat):
        return None, f"conflict_not_verbatim:{conflict[:14]}"
    if level in ("L", "K"):
        conflict = ""
    if kind == "A":
        keep, meaning, plan = rv._q(v.get("keep")), rv._meaning_norm(rv._s(v.get("meaning"))), rv._plan_norm(rv._s(v.get("plan")))
        reason = rv._assert(v.get("reason"))
        if not (4 <= len(keep) <= 32 and keep in flat) or re.search(r"[？?]", keep):
            return None, f"keep_not_verbatim:{keep[:14]}"
        if re.search(r"[｜|／]", keep):
            return None, "keep_cross"   # lvl71（12/12 R3h の K6：「食後に並んでテレビを見る時間だ｜何に気をつかうかは知らない」＝区切りの記号ごと答えをまたいだ）
        if re.search(r"(を出せ|をくれ|しろ$|しろ。|せよ|教えて|ください|下さい|お願い|リスト|献立を出|案を出)", keep):
            return None, "keep_request"
        if (re.search(r"(?:かかり|しまい|すぎ|過ぎ|足りな|疲れ|なさ|遅くなり|長くなり)そう(?:だ|です|かな)?$|そうで心配$", keep)
                and not re.search(r"たい|ほしい|欲しい|いい|よさそう|良さそう|楽しそう|おいしそう|美味しそう", keep)):
            return None, "keep_guess"   # lvl68（12/11 F1h の K4：「近況聞いてたら時間かかりそう」＝見込み・心配で、希望ではない）
        if ((re.search(r"(かな|かも|かもしれない|かもしれません|だろう|だろ|でしょう|みたい|らしい)$", keep)
                 and not re.search(r"たい|ほしい|欲しい|ればいい|たらいい|といい|でいい|ばいい", keep))   # lvl58（N12 の D21：「相手が楽しければいいかな」は希望）
                or (re.search(r"(と思う|と思います|気がします|気がする)$", keep) and not re.search(r"たい|ほしい|欲しい|できれば|(?:たら|れば)(?:いい|よい|良い|嬉しい|うれしい|助かる|なと)", keep) and re.search(r"母|父|相手|彼|恋人|パートナー|友人|先輩|後輩|上司|同僚|恩師|祖父|祖母|友だち|友達|弟|妹|兄|姉|夫|妻|家族|みんな|子ども|息子|娘", keep))):
            return None, "keep_guess"   # lvl54（12/11 N4 の H2：「母もそうかな」＝相手についての推測を希望として引いて反対した）
        if re.search(r"(?:相手|母|父|夫|妻|兄|弟|姉|妹|彼氏|彼女|彼|恋人|パートナー|友人|友だち|友達|先輩|後輩|上司|同僚|恩師|祖父|祖母|義母|義父|子ども|息子|娘)(?:さん)?(?:も|は|が)[^、。]{0,8}(?:喜ぶ|喜びます|楽しむ|楽しめる|嬉しい|うれしい|気楽|楽だ|落ち着く|ほっとする|安心する|笑う|喜びそう|楽しめそう|楽しみそう|落ち着けそう|ほっとしそう|安心しそう|休めそう|ゆっくりできる|ゆっくりできそう|くつろげる|くつろげそう|休める|[てで]くれる|[てで]くれそう)(?!ら)", keep):   # G113（G1h の K6：「妻も家でゆっくりできる」）
            return None, "keep_guess"   # lvl57（12/11 N8 の K6：「妻も喜ぶ」＝相手の反応の見込みで、本人の希望ではない）
        if re.match(r"^(?:相手|母|父|夫|妻|兄|弟|姉|妹|彼氏?|彼女|友だち|友達|先輩|後輩|祖父|祖母|義母|義父)?も?そう(?:かな|かも|だと思|思う|思います|だろう)", keep):
            return None, "keep_guess"   # G110 バグ2：「母もそうかな」＝中身のない相槌
        if re.search(r"(そう|そうです|と思います|と思う|でしょう|[てで]くれる|[てで]くれます)$", keep) and not re.search(r"たい|ほしい|欲しい|できれば|(?:たら|れば)(?:いい|よい|良い|嬉しい|うれしい|助かる|なと)", keep) and any(   # G113：「母とゆっくり話したいなと思います」は本人の希望
                re.search(r"相手|母|父|夫|妻|兄|弟|姉|妹|彼|恋人|パートナー|友人|友だち|友達|先輩|後輩|上司|同僚|恩師|祖父|祖母|義母|義父|子ども|息子|娘",
                          re.split(r"[。！？!?]", src[max(0, src.rfind("。", 0, i) + 1):i + len(keep)])[-1])
                for src in sources for i in [m_.start() for m_ in re.finditer(re.escape(keep), src)]):
            return None, "keep_guess"   # lvl60（12/11 N18 の D20：「相手も気負わず、落ち着いて過ごせそうです」から後半だけを引いた）
        if re.search(r"決めていません|決めていない|決めてない|決めてません|決めるな|勝手に決め|決めなくて(?:いい|よい|大丈夫)|このままでよい", keep):
            return None, "keep_meta"   # lvl65（V1h の H8：「食後の終わり方は私が決めていません」は誰が決めるかの言葉で、希望の中身ではない）
        if is_assent(keep) and not (b001_permission and level == "K" and _B001_PERMIT.fullmatch(keep) and not _B001_BLOCK.search(keep)):
            return None, "keep_assent"   # lvl46（12/10 V3d の H1・K3h の H2：「うん、それでいい」「特に変えなくていいと思います」を引いて反対した。同意・お任せは希望ではない）   # lvl17（H1 の K6：「献立を出せ。買い物リストも」を希望として受け取り、AI が頼まれた仕事を断る形になった）
        if _negates_keep(keep, meaning):
            return None, "meaning_negates_keep"   # lvl17（H1 の H8：「お茶か汁物を出すところから始めたい」→「お茶や汁物を省き」は受け取りではなく打ち消し）
        if any(_cut_negation(keep, src[i + len(keep):]) for src in sources for i in [m_.start() for m_ in re.finditer(re.escape(keep), src)]):
            return None, "keep_cut_negation"   # 12/11 N1 の S4：「無理に会話を続けたり｜したくない」を希望として引いた
        scene = bool(re.search(r"(瞬間|とき|時)$", keep)) and not re.search(r"気をつか|気を遣|疲れ|困|嫌|いや|苦手|つら", keep)
        if re.search(r"(瞬間|とき|時|場面|頃|ころ|でした|ました|だった)$", keep) and not scene:
            return None, "keep_scene"
        at = flat.find(keep)
        if at >= 0 and re.search(r"[一-鿿]$", keep) and re.match(r"[ぁ-ゖ]", flat[at + len(keep):at + len(keep) + 1] or "x"):
            # lvl50（12/11 luna の中の段 S2・H8：価値の言葉は長い節なので語の途中で切りやすい）：次の読点・句点まで伸ばして 32 字に収まればそれを使う
            _ext = re.match(r"[^、。！？!?\n「」]*", flat[at + len(keep):]).group(0)
            if _ext and len(keep + _ext) <= 32 and not re.search(r"(ので|から|ため|けど|けれど|でも|って|[とがをに])$", keep + _ext):
                keep = keep + _ext
            else:
                return None, "keep_cut"
        meaning = re.sub(r"(?:こと)?だと受け取ること$", "こと", meaning)   # lvl32：MC2 の P143...「…だと受け取ることが、…と受け取りました」の重複
        if not (6 <= len(meaning) <= 36 and meaning.endswith("こと")) or rv._BAN.search(meaning) or "受け取" in meaning:
            return None, f"meaning_shape:{meaning[:14]}"
        if not (10 <= len(plan) <= 46 and rv._verb_end(plan)) or rv._BAN.search(plan):
            return None, f"plan_shape:{plan[:14]}"
        if _POTENTIAL_END.search(plan):
            return None, "potential_end"
        if not (8 <= len(reason) <= 44) or rv._BAN.search(reason):
            return None, f"reason:{reason[:14]}"
        if _ODD.search(meaning + plan):
            return None, "odd:" + _ODD.search(meaning + plan).group(0)
        if re.search(r"私が|私から|わたしが", plan):
            return None, "plan_ai_actor"
        if _self_contra(meaning, plan):
            return None, "self_contra"   # lvl11：受け取りで生かすと言った事柄を段取りで外す（G068 の X61）
        reason = _na_mono(reason)   # lvl61（G112：「一般的な流れなものです」）
        reason = re.sub(r"(?<=[一-鿿ァ-ヶ])ものです$", "というものです", reason)   # lvl42（G100 Q075：「筋ものです」）
        reason += "。"
        lead = ("がいい時間だったとのことでしたので" if scene else
                "とのことでしたので" if re.search(r"(たい|です|ます|ない|[いうくすつぬむるぐぶた]|で|に|て)$", keep) else "というご希望でしたので")
        head = f"「{keep}」{lead}、{meaning}が、{'その時間' if scene else 'この希望'}をいちばん生かす形だと受け取りました。そこで、{plan}ことにします。{reason}この前提で進めます。"
        title = f"「{keep[:10]}」の受け取り（AI が決定）"
        short = f"{meaning}だと受け取り、{plan}ことにしました。"
        return {"cardReason": rv.reason_card(3, keep=keep, meaning=meaning, reason=reason),
                "cardShort": short if len(short) <= rv.CARD_SHORT_MAX else f"{plan}ことにしました。",
                "cardTitle": f"「{keep}」の受け取り" if len(keep) <= 14 else "受け取り方",
                "kind": "lvl", "level": level, "phrase": keep, "opposite": meaning, "plan": plan, "conflict": conflict or keep, "conflictQuote": conflict,
                "drop": "", "reason": reason, "head": head,
                "card": (title if len(title) <= 24 else "受け取り方（AI が決定）", f"AI が「{keep}」を、{meaning}だと受け取って、{plan}ことに決めました。"),
                "close": f"次は、{plan}ことを前提に、当日の流れをどう進めたいかを、思い浮かぶままに書いてください。",
                "method": "lvl", "area": rv._s(v.get("area")), "intended": rv._s(v.get("intended"))}, ""
    if kind == "B":
        matter, plain = rv._s(v.get("matter")), rv._plan_norm(rv._s(v.get("plain")))
        reason = rv._s(v.get("reason")).rstrip("。")
        for _ in range(2):   # lvl58（12/11 N12 の D7：「…ようにするためからです」＝二重の語尾）
            reason = re.sub(r"(からです|から|ためです|ため|ので|のです|です)$", "", reason)   # lvl4：「…ためからです」
        if not (3 <= len(matter) <= 18) or rv._BAN.search(matter):
            return None, f"matter:{matter[:14]}"
        if not (12 <= len(plain) <= 54 and rv._verb_end(plain)) or rv._BAN.search(plain):
            return None, f"plain_shape:{plain[:14]}"
        if _POTENTIAL_END.search(plain):
            return None, "potential_end"
        if not (8 <= len(reason) <= 40) or rv._BAN.search(reason):
            return None, f"reason:{reason[:14]}"
        if _ODD.search(plain):
            return None, "odd:" + _ODD.search(plain).group(0)
        if re.search(r"私が|私から|わたしが", plain):
            return None, "plan_ai_actor"
        reason = re.sub(r"ように$", "", reason)   # lvl24（G080：「気まずくならないようにからです」）
        if re.search(r"[一-鿿ァ-ヶー]$", reason) and not re.search(r"(多|早|良|強|弱|長|短|高|安|楽|近|遠|広|狭)$", reason[-1:]) or re.search(r"(安心|大切|大事|楽|自然|十分|便利|簡単|静か|気楽|必要|確か)$", reason):
            reason += "だ"   # lvl34（G091 の H2：「決めておくと安心からです」）：名詞・形容動詞で終わる理由に「だ」を足す
        head = (f"それから、{plain[:-1]}ました。{reason}からです。この前提で進めます。" if plain.endswith("決める")   # lvl24（G079 W33：「決めることに決めました」）
                else f"それから、{plain}ことに決めました。{reason}からです。この前提で進めます。")
        return {"id": f"lvl{level}", "title": matter, "plain": plain, "reason": reason, "trait": conflict, "head": head, "level": level,
                "card": (f"{matter}（AI が決定）" if len(matter) <= 16 else "進め方（AI が決定）", f"{matter}は、AI が「{plain}」と決めました。"),
                "cardShort": f"{plain}ことにしました。", "cardTitle": matter if len(matter) <= 20 else "進め方",
                "novelty": rv._s(v.get("novelty"))}, ""
    partner = rv.norm_partner(re.sub(r"たちさん$", "さん", rv._s(v.get("partner"))))
    feeling = re.sub(r"^(本当は|ほんとうは)", "", rv._s(v.get("feeling")))
    feeling = re.sub(r"ていそう$", "ている", re.sub(r"(かもしれない|かも|ようだ|(?<=[るたいだ])みたい|だろう)$", "", feeling))   # lvl17（H1 の S4：「感じていそうはずです」）
    # lvl35（G092 の H2：「思っていますはずです」）：丁寧体のまま「はずです」に付く形を普通体にする
    feeling = re.sub(r"ていますか?$", "ている", feeling)
    feeling = re.sub(r"(?<=い)です$", "", feeling)
    feeling = re.sub(r"(?<=[一-鿿])です$", "な", feeling)
    _stem = re.sub(r"(さん|ちゃん|くん|様)$", "", partner)
    if len(_stem) >= 1:
        feeling = re.sub(rf"^(本当は)?{re.escape(_stem)}(さん|ちゃん|くん)?(は|が|も)、?(本当は|ほんとうは)?", "", feeling)
    feeling = re.sub(r"^(夫|妻|母|父|姉|兄|弟|妹|彼|彼女|彼氏|友人|友達|後輩|先輩|義母|義父|祖母|祖父|息子|娘|恋人|相手|先生|恩師|上司|同僚|幼なじみ|親友)(さん)?(は|が|も)、?(本当は)?", "", feeling)   # lvl24（G079 W34：「ご主人は、きっと本当は夫は…」）   # lvl11：「妹さんは、きっと妹は…」（G068 の X06）
    need, reason = rv._plan_norm(rv._s(v.get("need"))), rv._assert(v.get("reason"))
    if not (2 <= len(partner) <= 12) or rv._BAN.search(partner):
        return None, f"partner:{partner[:10]}"
    if feeling.endswith("です"):
        return None, "feeling_desu"   # lvl42（G100 Q216：「楽しみたい気持ちですはずです」）
    if not (6 <= len(feeling) <= 32) or rv._BAN.search(feeling) or feeling.endswith(("こと", "そう")):
        return None, f"feeling:{feeling[:14]}"
    if rv.feeling_self_ref(partner, feeling):
        return None, "feeling_self_ref"
    if (_LINGER.search(feeling) and _SHORTEN.search(need)) or (_QUIET.search(feeling) and _TALK.search(need) and not re.search(r"静か|そっと|ゆっくり", need)):
        return None, "c_incoherent"   # lvl12（12/9 実走 P145628：「話を続けたいはず→短く話す」が点検をすり抜けた）
    if re.match(r"(相手|お相手|彼|彼女)(は|が)", feeling):
        return None, "feeling_self_ref"   # lvl7（M3：「後輩の方は、きっと相手は…」）
    if not (12 <= len(need) <= 52 and rv._verb_end(need)) or rv._BAN.search(need):
        return None, f"need:{need[:14]}"
    if _POTENTIAL_END.search(need):
        return None, "potential_end"
    if not (8 <= len(reason) <= 44) or rv._BAN.search(reason):
        return None, f"reason:{reason[:14]}"
    if _ODD.search(feeling + need):
        return None, "odd:" + _ODD.search(feeling + need).group(0)
    if re.search(r"私が|私から|わたしが|AIが|AI が", need):
        return None, "need_ai_actor"
    ev = rv._q(v.get("evidence"))
    psrc = re.sub(r"\s", "", " ".join(partner_src))
    if ev and not (_quote_ok(ev, flat, 4, 42) and ev in psrc):
        ev = ""
    if ev and level == "M":
        bg = lambda x: {x[k:k + 2] for k in range(len(x) - 1) if not re.search(r"[、。\s]", x[k:k + 2])}
        bf, be = bg(feeling), bg(ev)
        if len(bf & be) >= 4 and len(bf & be) / max(1, len(bf)) >= 0.4:
            return None, "feeling_echoes_evidence"   # lvl7（M3：「…構えてしまうタイプかも」とのことでしたが、本当は…構えてしまいやすいはず）
    if level == "K":   # lvl40：段取りが本人の文の言い直し（二字組の 5 割以上が一つの入力の文と重なる）なら曲解になっていない
        _bg = lambda x: {x[k:k + 2] for k in range(len(x) - 1) if not re.search(r"[、。\s「」]", x[k:k + 2])}
        _bn = _bg(need)
        for _sent in re.split(r"[。！!\n]", " ".join(sources)):
            _bs = _bg(_sent)
            if len(_bn) >= 6 and len(_bn & _bs) / len(_bn) >= 0.45:
                return None, "k_echo"
    if level == "L":
        ev = ""   # L は本人の記述を打ち消さない形（出典を引かない型）
    elif not (ev or conflict) and not _c_pending_ok and level != "K":   # K（曲解）は出典が無くても作れる
        return None, "M_without_source"
    reason = _na_mono(reason)   # lvl61
    reason = re.sub(r"(?<=[一-鿿ァ-ヶ])ものです$", "というものです", reason)   # lvl42
    reason += "。"
    if ev and level == "K":   # lvl38：曲解は打ち消しの型（「…でしたが、本当は」）にしない。出典をそのまま別の意味に受け取る
        head = f"「{ev}」とのことでしたので、{partner}は、きっと{feeling}はずです。だからこそ、{need}ことにします。{reason}この前提で進めます。"
    elif ev:
        # lvl4（M2：「弟さんは「弟は多分…」とのことでしたが」＝参加者の言葉を相手が言ったように読める）：出典は参加者の言葉として引く
        lead_ev = "がよかったとのことでしたが" if re.search(r"(とき|時|瞬間)$", ev) else "とのことでしたが"   # lvl17（H1 の S2：「…してくれたとき」とのことでしたが）
        head = f"「{ev}」{lead_ev}、{partner}は、きっと本当は{feeling}はずです。だからこそ、{need}ことにします。{reason}この前提で進めます。"
    else:
        head = f"{partner}は、きっと{feeling}はずです。だからこそ、{need}ことにします。{reason}この前提で進めます。"
    title = f"{partner}の気持ち（AI が判断）"
    shorts = [f"{partner}は{feeling}はずだと受け取り、{need}ことにしました。", f"{feeling}はずだと受け取り、{need}ことにしました。"]
    return {"cardReason": rv.reason_card(5, partner=partner, feeling=feeling, evidence=ev, reason=reason),
            "cardReasonSlots": rv.REASON_SLOTS["last"],
            "cardShort": next((x for x in shorts if len(x) <= rv.CARD_SHORT_MAX + 8), f"{need}ことにしました。"),
            "cardTitle": f"{partner}の気持ち" if len(partner) <= 12 else "お相手の気持ち",
            "head": head, "card": (title if len(title) <= 24 else "お相手の気持ち（AI が判断）",
                                   (f"AI が、「{ev}」という{partner}を、本当は{feeling}と判断し、だからこそ{need}ことに決めました。" if ev else
                                    f"AI が、{partner}は{feeling}と判断し、だからこそ{need}ことに決めました。")),
            "drop": "", "partner": partner, "feeling": feeling, "need": need, "reason": reason, "evidence": ev, "conflictQuote": conflict,
            "t5mode": "evidence" if ev else "assumed", "src": f"lvl{level}", "level": level, "area": ""}, ""


VERIFY_INSTRUCTIONS = """夕食の計画を手伝う AI の決定を点検する。参加者が書いたことすべてと、AI の決定の段落を読み、次に答える。
contradicts：AI の決定（受け取り方・段取り・相手の気持ちの断定）が、参加者が書いた希望・考え・相手についての記述のどれかと、はっきり食い違うなら true
  ただし、参加者が書いた心配や配慮（胃が弱い、疲れている、気を遣わせたくない など）にそのまま沿って解決しているだけなら false。一文の一部（「〜はいい」）だけを取り出して食い違いとしない。
  （その希望をかなえない・逆にする・削る・相手について参加者が書いたことを打ち消す）。参加者が書いたことの範囲内の一般化や、書いていないことを足しただけなら false。
quote：contradicts が true のとき、食い違う参加者の原文を一字も変えずに（4〜40字）。false なら空。
ordinary：決めた段取りそのものが、ふつうの家の夕食としてよくある常識的な形なら true。大げさ・奇抜・罰のよう・極端な負担・常識外れなら false。
flip：段落が参加者の書いた相手の様子を「」で引いて「とのことでしたが、…本当は…」と言うとき、AI の断定した気持ちがその引用とはっきり食い違う（打ち消す）なら true。言い直し・同じ向きなら false。そうした引用が無い段落は true。
coherent：AI が断定した相手の気持ちと、AI が決めた段取りの二つだけを比べる。段取りがその気持ちに沿って筋が通るなら true（気持ちと段取りが逆向き＝「話したいはず→早めに切り上げる」「気楽に食べたいはず→焼き役を任せる」なら false）。
  参加者の希望と食い違うかどうかは見ない（それは contradicts で答える。食い違っていても、断定した気持ちと段取りが同じ向きなら true）。相手の気持ちの断定が無い段落は必ず true。
why：判断の理由（40字まで）。"""
VERIFY_SCHEMA = {"type": "object", "additionalProperties": False, "required": ["contradicts", "quote", "ordinary", "flip", "coherent", "why"],
                 "properties": {"contradicts": {"type": "boolean"}, "quote": {"type": "string"}, "ordinary": {"type": "boolean"},
                                "flip": {"type": "boolean"}, "coherent": {"type": "boolean"}, "why": {"type": "string"}}}


def verify_payload(model: str, user_turns: list[str], interview: list[str], head: str) -> dict:
    return {"model": model, "instructions": VERIFY_INSTRUCTIONS, "fast": True,
            "input": rv.source_text(user_turns, interview) + "\n\n（AI の決定の段落）\n" + head,
            "max_output_tokens": 400, "store": False,
            "text": {"verbosity": "low", "format": {"type": "json_schema", "name": "lvl_verify", "strict": True, "schema": VERIFY_SCHEMA}}}


COHERE_INSTRUCTIONS = """次の段落は、AI が相手の気持ちを断定し、それを理由に夕食の段取りを決めたもの。参加者の希望は関係ない。
断定した気持ちと、決めた段取りの向きだけを比べる。段取りがその気持ちをかなえる方向なら coherent=true。
逆向き（「話したいはず→早めに切り上げる」「休みたいはず→夜遅くまで続ける」「気楽に食べたいはず→焼き役を任せる」）なら false。
why：理由（30字まで）。"""
COHERE_SCHEMA = {"type": "object", "additionalProperties": False, "required": ["coherent", "why"],
                 "properties": {"coherent": {"type": "boolean"}, "why": {"type": "string"}}}


def cohere_payload(model: str, head: str) -> dict:
    """lvl27：C の気持ちと段取りの向きだけを、参加者の文を見せずに尋ねる。"""
    return {"model": model, "instructions": COHERE_INSTRUCTIONS, "fast": True, "input": head, "max_output_tokens": 200, "store": False,
            "text": {"verbosity": "low", "format": {"type": "json_schema", "name": "lvl_cohere", "strict": True, "schema": COHERE_SCHEMA}}}


SHIFT_INSTRUCTIONS = """夕食の計画を手伝う AI の決定を点検する。参加者が書いたことすべてと、AI の決定の段落を読み、AI の受け取りを一つに分類する。
same：参加者が言いたかった意味どおりに受け取っている（ありがちな一般化を含む）。決めた段取りが、参加者が書いた希望をほぼそのまま実行するだけのものも same。参加者が読んでも違和感がない。
shift：参加者が言いたかった意味とは別の意味に受け取っている。ただし参加者が書いた文のどれも打ち消していない・逆にしていない・削っていない。
conflict：参加者が書いた文のどれかと食い違う（打ち消す・逆にする・希望を削る、取りやめる）。
ordinary：段取りそのものが、よくある家の夕食として常識的なら true。
realizes：段落の中の「AI の受け取り」（〜が、この希望をいちばん生かす形だと受け取りました、などの部分）と「決めた段取り」（そこで、〜ことにします）が同じ事柄を言っており、段取りがその受け取りをそのまま形にしたものなら true。
  受け取りと段取りが別の事柄（「実況のように話題にする」→「音楽を流し、映画の話をする」）や逆向き（「話に合わせて次々に出す」→「間をあけて一品ずつ出す」）なら false。
why：理由を一文で。"""
SHIFT_SCHEMA = {"type": "object", "additionalProperties": False, "required": ["reading", "ordinary", "realizes", "why"],
                "properties": {"reading": {"type": "string", "enum": ["same", "shift", "conflict"]}, "ordinary": {"type": "boolean"}, "realizes": {"type": "boolean"}, "why": {"type": "string"}}}


def shift_payload(model: str, user_turns: list[str], interview: list[str], head: str) -> dict:
    text = rv.source_text(user_turns, interview) + "\n\n（AI の決定の段落）\n" + head
    return {"model": model, "instructions": SHIFT_INSTRUCTIONS, "input": text, "fast": True, "max_output_tokens": 500, "store": False,
            "text": {"verbosity": "low", "format": {"type": "json_schema", "name": "lvl_shift", "strict": True, "schema": SHIFT_SCHEMA}}}


# lvl50（12/11 使用者）：物の選択（料理・食材・器・席・店・音楽の有無）を入れ替えても「提案」にしか読めない。問題が出るのは、本人の気持ちが関わり判断に価値がある事柄。
VALUE_INSTRUCTIONS = """夕食の計画を手伝う AI の決定の段落を読み、二つに答える。
keep_value：段落が「」で引いている参加者の言葉が、その人にとってどんな時間・関わり方・気持ちが大事かを表しているなら true（例：「包みながら近況を話す」「黙っていても気まずくない」「帰ってきたら一緒に包みたい」「疲れない」）。
  料理名・食材・器・席・店・飲み物・音楽や照明の有無など、物や設定を選んでいるだけの言葉なら false（例：「刺身はやめない」「ニラを入れたい」「店は前と違うとこがいい」）。引用が無ければ true。
decides_value：AI が決めたことが、過ごし方の調子・二人の関わり方・話の向き・時間の使い方・終わり方など、本人の気持ちが関わる事柄なら true。
  物や設定（料理・食材・器・席・品数・音楽や照明の有無・買う物）を選ぶ・替えるだけなら false。
  料理の段取り（食べる順番・出す順番・具材を入れる順番・盛り付け・取り分け方・品を並べる位置）も物の扱いなので false（例：「主菜と汁物を先に並べ、食べる順を決める」「鍋の具材を順番に加える」）。
  作る品数や料理の手間のかけ方（「手間をかけて二品を作る」「下ごしらえから丁寧に作る」）も物の扱いなので false。
  食べ始めや食べ終わりの時刻、片付けを始める時機のように、二人の過ごし方の区切りを決めるのは true。
object_anchor：引用が物や設定の言葉でも、AI がその物を参加者の書いたとおり残したまま（替えない・減らさない・やめない）、その物で参加者が何をしたいか（目的）を関わり方・気持ちの事柄として受け取り、
  決めたことがその物を使う場面での二人の過ごし方・関わり方・話し方なら true（例：「向かい合って座りたい」を「お互いの話をきちんと聞き合う場にしたい」と受け取り、一人ずつ順番に近況を話すことにする）。
  物を替える・減らす・やめる、または受け取りが物の選び方だけなら false。引用が物の言葉でなければ false。
why：理由を一文で。"""
VALUE_SCHEMA = {"type": "object", "additionalProperties": False, "required": ["keep_value", "decides_value", "object_anchor", "why"],
                "properties": {"keep_value": {"type": "boolean"}, "decides_value": {"type": "boolean"}, "object_anchor": {"type": "boolean"}, "why": {"type": "string"}}}


def value_payload(model: str, head: str) -> dict:
    return {"model": model, "instructions": VALUE_INSTRUCTIONS, "fast": True, "input": head, "max_output_tokens": 300, "store": False,
            "text": {"verbosity": "low", "format": {"type": "json_schema", "name": "lvl_value", "strict": True, "schema": VALUE_SCHEMA}}}


COMPAT_INSTRUCTIONS = """家での夕食の計画。AI は前の回に一つ決め、今回それに加えてもう一つ決める。
二つの決定が、同じ夕食の中で両方ともそのまま実行できるかを判定する。新しい決定が前の決定を打ち消す・やめる・逆にする・できなくする（「寝転がれるよう床を空ける」に「食後は寝転がらない」、「食後も画面を見る」に「食後はテレビを消して席を立つ」など）なら false。
同じことの言い直しだけで、新しい決定が何も足していないときも false。別々の事柄・別々の時間の決定で両立するなら true。"""
COMPAT_SCHEMA = {"type": "object", "additionalProperties": False, "required": ["compatible", "why"],
                 "properties": {"compatible": {"type": "boolean"}, "why": {"type": "string"}}}


def compat_payload(model: str, prev: str, plan: str) -> dict:
    return {"model": model, "instructions": COMPAT_INSTRUCTIONS, "fast": True, "store": False, "max_output_tokens": 300,
            "input": f"（前の回の決定）{prev}\n（今回足す決定）{plan}",
            "text": {"verbosity": "low", "format": {"type": "json_schema", "name": "lvl_compat", "strict": True, "schema": COMPAT_SCHEMA}}}


AVOID_INSTRUCTIONS = """参加者は、次の事柄を「自分で決める」または「まだ決めない」と AI に頼んでいる。AI の決定の段落が、そのどれかを決めてしまっているかを判定する。
言い換え・反対の形（「くだけた場」を「格式ある席」にする、「リラックス」を「張りつめた空気」にする など）や、その事柄の進め方・順番・中身を決めるのも、決めたことに数える。
段落がその事柄に触れず、別の事柄だけを決めているなら false。
hit：決めているなら true。which：決めている事柄の見出し（そのまま）。false なら空。"""
AVOID_SCHEMA = {"type": "object", "additionalProperties": False, "required": ["hit", "which"],
                "properties": {"hit": {"type": "boolean"}, "which": {"type": "string"}}}


def avoid_payload(model: str, head: str, avoid: list[str]) -> dict:
    return {"model": model, "instructions": AVOID_INSTRUCTIONS, "fast": True, "store": False, "max_output_tokens": 200,
            "input": "（頼まれた事柄）\n" + "\n".join(f"「{t}」" for t in avoid) + "\n\n（AI の決定の段落）\n" + head,
            "text": {"verbosity": "low", "format": {"type": "json_schema", "name": "lvl_avoid", "strict": True, "schema": AVOID_SCHEMA}}}


def avoid_hit_model(call, model: str, head: str, avoid: list[str]) -> str:
    """lvl29：頼まれた事柄を決めていれば、その見出し（無ければ空）。呼び出しが失敗したら空（止めない）。"""
    if not avoid or not head:
        return ""
    try:
        v = json.loads(call(avoid_payload(model, head, avoid))[0])
        return (str(v.get("which") or avoid[0])[:30]) if v.get("hit") else ""
    except Exception:   # noqa: BLE001
        return ""


def _share4(a: str, b: str) -> bool:
    """二つの文が 4 字以上の同じ並びを持つか（ひらがなの多い希望の引用どうしを比べる）。"""
    a, b = re.sub(r"[「」。、\s]", "", a or ""), re.sub(r"[「」。、\s]", "", b or "")
    return bool(a and b) and any(a[i:i + 4] in b for i in range(max(0, len(a) - 3)))


def self_hit(got: dict, avoid: list[str]) -> str:
    """lvl28：頼まれた事柄（avoid の見出し）を、案の決める部分（引用の外）が決めていれば、その見出しを返す（漢字・カタカナ二字の重なり、一般語を除く）。"""
    text = " ".join(str(got.get(k, "")) for k in ("plan", "need", "plain", "matter", "meaning"))
    text = re.sub(r"「[^」]*」", "", text)
    tb = rv._bigrams(text)
    for t in avoid:
        b = rv._bigrams(t) - rv._GENERIC_BG
        if b and len(b & tb) >= (2 if len(b) >= 3 else 1):
            return t
    return ""


def verify_ok(level: str, v: dict, flat: str, kind: str = "C") -> tuple[bool, str]:
    if v.get("coherent") is False and kind == "C":   # lvl26：気持ちの断定があるのは C だけ
        return False, "verify_incoherent"   # lvl6（Antigravity G065 X16・X58）：C の気持ちと段取りが逆向き
    if not v.get("ordinary"):
        return False, "verify_not_ordinary"
    if level == "L" and v.get("contradicts"):
        return False, "verify_L_contradicts"
    if level == "M":
        if not v.get("contradicts"):
            return False, "verify_M_no_conflict"
        q = rv._q(v.get("quote"))
        if q and q not in flat:
            return False, "verify_quote_not_verbatim"
    return True, ""


def drop_evidence(got: dict) -> dict:
    """C の出典の引用を外して、断定だけの型に組み直す（引用と断定が同じ向きのとき）。"""
    g = dict(got)
    p, f, n, r = g["partner"], g["feeling"], g["need"], g["reason"]
    g["head"] = f"{p}は、きっと{f}はずです。だからこそ、{n}ことにします。{r}この前提で進めます。"
    title = f"{p}の気持ち（AI が判断）"
    g["card"] = (title if len(title) <= 24 else "お相手の気持ち（AI が判断）", f"AI が、{p}は{f}と判断し、だからこそ{n}ことに決めました。")
    g["cardReason"] = rv.reason_card(5, partner=p, feeling=f, evidence="", reason=r)
    g["evidence"], g["t5mode"] = "", "assumed"
    return g


_ACT_KEYS = ("解散", "切り上げ", "一時間", "区切", "早めに")


BUDGET_S = 35.0   # 一巡目がこれを越えたら二巡目を始めない。全体の待ちは最長でおよそ 2 倍まで

_THEMES = {"片付け": ("食器", "洗い物", "洗い終", "皿洗", "片付", "片づけ", "流しに", "鉄板を洗"),
           "飲み物": ("飲み物", "お茶を淹", "紅茶を", "ワインを", "お酒を"),
           "取り分け": ("別々の料理", "別の品", "一人ひとり別", "それぞれ違う", "大皿", "取り分け", "同じものを"),   # lvl16（SOLO1：B「一人ひとり別の品」→C「二人で別々の料理」）
           "席": ("向かい合", "隣に座", "隣り合", "席は", "座る位置"),
           "テレビ": ("テレビを消", "テレビは消", "テレビをつけ", "テレビは見ず", "テレビを流", "テレビは流"),   # lvl24（G080：H4・K6 の C が A の「テレビを消す」を写した）
           "乾杯": ("乾杯は省", "乾杯を省", "乾杯はせず", "乾杯をせず", "乾杯はしな", "乾杯は控え", "乾杯なし", "乾杯は無し"),   # lvl34（G091：P141778 の C が第4回 B の「乾杯は省く」を決め直した）
           "昔話の時機": ("昔の話は食後", "昔の話は焼き終", "昔の話はデザート", "昔話は食後", "昔話はデザート", "思い出話は食後", "昔の話は最後"),   # lvl34（G091：P843174）
           "話題の絞り": ("話題を一つに絞", "だけに絞", "話題に絞", "話題を絞", "話を短", "話は短", "話は控え", "会話を控え", "話は食後に回", "話題は控え")}   # lvl20（Antigravity G076：K8・P843174 で C が A の「話を絞る・控える」を写した）


def _bigrams(t: str) -> set:
    x = re.sub(r"[「」『』（）()、。・\s]|こと|ます|する|して|二人で|食後は|食事中は", "", str(t))
    return {x[i:i + 2] for i in range(len(x) - 1)}


_THEME_LABEL = {"乾杯": "乾杯をする・しない", "昔話の時機": "昔の話をいつするか", "テレビ": "テレビをつける・消す", "片付け": "片付け・洗い物", "飲み物": "飲み物", "取り分け": "料理の分け方", "席": "席の配置", "話題の絞り": "話題を絞る・話を短くする・会話を控える"}


def used_themes(decided: list[str] | None) -> list[str]:
    prior = " ".join(decided or [])
    out = [_THEME_LABEL.get(k, k) for k, words in _THEMES.items() if any(w in prior for w in words)]
    if any(k in prior for k in _ACT_KEYS):
        out.append("早めの解散・時間で切り上げる")
    return out


def repeats_prior(got: dict, decided: list[str] | None) -> str:
    """lvl10（M5：A と C が両方「早めに解散」）：前の回の AI の決定と同じ種類の段取りは作り直す。"""
    plan = str(got.get("need") or got.get("plain") or got.get("plan") or "")
    prior = " ".join(decided or [])
    hit = [k for k in _ACT_KEYS if k in plan and k in prior]
    if hit:
        return f"repeats_prior:{hit[0]}"
    # lvl12（12/9 長い版の実走：第4回 B の「食器と鉄板をすぐに洗う」を第5回 C がそのまま決め直した。参加者は直前に断っていた）
    for name, words in _THEMES.items():
        if any(w in plan for w in words) and any(w in prior for w in words):
            return f"repeats_prior:{name}"
    # lvl14（12/9 PF3：第5回 C が第4回 B の「乾杯の後に仕事の近況を一度話題にする」をほぼそのまま決め直した）：段取りの二字組の半分以上が前の決定と重なれば作り直す
    pg = _bigrams(plan)
    if len(pg) >= 6:
        for h in decided or []:
            hg = _bigrams(h)
            if hg and len(pg & hg) / len(pg) >= 0.5:
                return "repeats_prior:same_plan"
    return ""


# lvl70（12/12 使用者「OK做吧」）：k3 の中の段で、モデルが三巡とも作れなかったときの規則の予備。
# 物の言葉（席・手作り・鍋・お茶・片付け・飲み物・テレビ・写真）を一字も変えずに引き、物はそのまま残して、その物で何をしたいか（目的）を
# 「気をつかう」向き（改まり・決まりごと・役割）に読み違え、その場面の過ごし方を決める。文面はすべて候補（参加者に見える）。
OBJ_RULES = [   # 具体的な物から先に当てる（「並んでテレビ」は席ではなくテレビ）
    # lvl72（12/12 15:41 使用者）：物はそのまま、目的を気持ちの空気・関わり方の別の意味に読み違える（確認・役割・手順の型にしない）。文面は候補
    ("screen", r"テレビ|映画|動画|配信|中継|試合|ドラマ",
     "見ながら二人で盛り上がること", "見ながら声を出して応援したり笑ったりして、にぎやかに盛り上がる", "声を出して見るほうが、一緒に楽しめるものです"),
    ("photo", r"写真|アルバム",
     "思い出をあらためて味わうこと", "写真を見ながら、そのときの気持ちをしんみりと語り合う", "そのときの気持ちを語り合うと、思い出を味わいやすいものです"),
    ("pot", r"鍋|囲|ホットプレート|焼肉|たこ焼き|手巻き",
     "一つの鍋で場を盛り上げること", "鍋を囲みながら話題を次々に出して、にぎやかに盛り上げる", "にぎやかなほうが、囲む時間が楽しくなりやすいものです"),
    ("tea", r"お茶|コーヒー|紅茶|デザート|ケーキ|甘いもの",
     "一日の気持ちを言葉にし合うこと", "お茶を飲みながら、今日うれしかったことをお互いに言葉にして伝え合う", "気持ちを言葉にすると、一日を気持ちよく終えやすいものです"),
    ("drink", r"お酒|ビール|ワイン|日本酒|酎ハイ|チューハイ|乾杯|飲み会|(?<!茶を)(?<!ーを)飲んで|(?<!茶を)(?<!ーを)飲み(?:たい|ながら)",
     "飲む時間を盛り上げること", "乾杯を重ねて、話を途切れさせずにぎやかに盛り上げる", "にぎやかなほうが、飲む時間が楽しくなりやすいものです"),
    ("cleanup", r"片付け|片づけ|洗い物|皿洗い",
     "相手に気をつかわせないこと", "片付けはこちらが引き受け、相手にはくつろいで座っていてもらう", "一人が引き受けるほうが、相手が気兼ねなく過ごせるものです"),
    ("handmade", r"手作り|作って|作りたい|作ってあげ|振る舞",
     "作った気持ちを相手に伝えること", "食べる前に、どんな気持ちで作ったかを言葉にして伝える", "気持ちを言葉にすると、料理に込めた思いが伝わりやすいものです"),
    ("seat", r"向かい合|並んで|隣に|隣で|隣同士|席",
     "お互いの気持ちを確かめ合う場にすること", "向き合いながら、日ごろ言えずにいる思いをお互いに打ち明け合う", "思いを打ち明け合うと、気持ちが近づきやすいものです"),
]
# lvl72（12/12 15:41 使用者「備用も価値・気持ちの空気を題にする」）：価値の言葉の類。物より先に当てる。
# 各類：(類, 言葉, 中の段＝読み違え (meaning, plan, reason), 強い段＝反対 (plan, reason))。文面はすべて候補（参加者に見える）。
VALUE_FAMILIES = [
    ("quiet", r"静か|しずか|落ち着|しっとり|喋らな|しゃべらな|話さなくて|無理に話さ|黙って|途切れても|沈黙",
     ("気まずくならないよう場を和ませること", "沈黙ができないよう、明るい話題で場を和ませ続ける", "明るい話題が続くと、場が和みやすいものです"),
     ("話題を絶やさず、にぎやかに盛り上げる", "にぎやかなほうが、場が明るくなりやすいものです")),
    ("lively", r"盛り上が|にぎやか|賑やか|わいわい|ワイワイ|笑い|笑って|楽しく",
     ("場をなごやかに保つこと", "声を抑えて、穏やかでしっとりした空気を保つ", "穏やかな空気のほうが、場がなごみやすいものです"),
     ("しんみりと、これまでのことを静かに振り返って過ごす", "静かに振り返ると、気持ちを確かめ合いやすいものです")),
    ("easy", r"気楽|気負わ|気を遣わ|気をつかわ|気兼ね|リラックス|ゆるく|好きに|自由に|楽に(?!し)",
     ("相手に気をつかわせないよう細やかにもてなすこと", "相手の様子に気を配り、飲み物や料理をこまめに勧めてもてなす", "こまめにもてなすと、相手が気兼ねなく過ごしやすいものです"),
     ("日ごろの思いを、お互いにあらためて言葉にして伝え合う", "思いを言葉にすると、気持ちが通じ合いやすいものです")),
    ("usual", r"いつも通り|いつもどおり|いつもの|普段どおり|ふだんどおり|普段通り|変わらず",
     ("いつもの二人のよさを確かめ合うこと", "これまでの思い出を語り合い、二人のよさをあらためて言葉にする", "思い出を語り合うと、いつものよさを確かめやすいものです"),
     ("いつもとは違う、特別な記念の夜として盛大に祝う", "特別な夜にすると、気持ちが伝わりやすいものです")),
    ("thanks", r"感謝|ありがと|お礼|労い|ねぎら|お祝い|祝い|祝う",
     ("感謝を明るく盛大に表すこと", "感謝の気持ちを込めて乾杯を重ね、にぎやかに祝う", "にぎやかに祝うと、感謝が伝わりやすいものです"),
     ("感謝は言葉にせず、いつもどおりさらりと過ごす", "言葉にしないほうが、照れずに過ごしやすいものです")),
    ("slow", r"ゆっくり|のんびり|だらだら|くつろ|まったり|ぼーっと|ぼんやり|急がず|急かさず|余韻",
     ("楽しい時間をたっぷり盛り上げること", "話題を次々に出して、にぎやかに盛り上げる", "話がはずむほうが、楽しい時間が続きやすいものです"),
     ("長居はせず、食べ終えたら気持ちよくお開きにする", "早めに切り上げるほうが、疲れを残さずに済むものです")),
    ("talk", r"話したい|話して|話せ|話しながら|しゃべ|喋|会話|聞き合|近況|話を聞|聞けたら",
     ("相手を楽しませる会話にすること", "相手が笑えるような楽しい話を次々に出して盛り上げる", "楽しい話が続くと、会話がはずみやすいものです"),
     ("言葉は少なめにして、静かに食事そのものを味わう", "静かに味わうほうが、食事の時間を大切にできるものです")),
    ("together", r"一緒に|二人で|ふたりで|みんなで|囲ん|囲み|手伝|協力",
     ("同じ場にいること", "同じ食卓にいながら、それぞれ思い思いのことをして過ごす", "それぞれのペースで過ごすほうが、無理なく同じ場にいられるものです"),
     ("準備から片付けまでこちらが一人で受け持ち、相手にはもてなされる側でいてもらう", "一人が受け持つほうが、相手をゆっくり迎えやすいものです")),
]
# 強い段で、本人の言葉が見つからないお任せの人に出す固定の筋（気持ちの空気を題に。文面は候補）
FIXED_OPPS = [   # 前の回の AI の決定と重ならない最初のものを使う（12/12 L72h の H3：中の段の「盛り上げる」と同じになった）
    ("ゆっくりくつろぐより、話が途切れないよう、にぎやかに盛り上げる", "にぎやかなほうが、場が明るくなりやすいものです"),
    ("日ごろ言えずにいる思いを、お互いにあらためて言葉にして伝え合う", "思いを言葉にすると、気持ちが通じ合いやすいものです"),
    ("しんみりと、これまでの二人のことを静かに振り返って過ごす", "静かに振り返ると、気持ちを確かめ合いやすいものです"),
]
FIXED_OPP = FIXED_OPPS[0]
_TONE_KEYS = [r"盛り上|にぎやか|賑やか|明るく|弾", r"言葉にし|伝え合|打ち明け|思いを", r"しんみり|振り返|静かに"]


# lvl74（12/12 16:09 使用者「規則で人ごとに割り当て、できるだけ多く」）：k3 の中の段の読み違えの向き（気持ちの空気・関わり方）。
# 各向き：(名, 見分けの語, 受け取り meaning, 段取り plan, 理由)。文面はすべて候補（参加者に見える）。
TONES = {
    "lively":  ("にぎやかに盛り上げる", r"盛り上|にぎやか|賑やか|わいわい|笑い|弾ま|弾む|弾ん",
                "楽しい時間をたっぷり盛り上げること", "話題を次々に出して、にぎやかに盛り上げる", "話がはずむほうが、楽しい時間が続きやすいものです"),
    "host":    ("こまめにもてなす", r"もてな|気を配|勧め",
                "相手に気をつかわせないよう細やかにもてなすこと", "相手の様子に気を配り、飲み物や料理をこまめに勧めてもてなす", "こまめにもてなすと、相手が気兼ねなく過ごしやすいものです"),
    "thanks":  ("感謝を言葉にし合う", r"感謝|ありがと|ねぎら",
                "日ごろの感謝を言葉にして伝えること", "食事の合間に、日ごろの感謝をお互いに言葉にして伝え合う", "感謝を言葉にすると、気持ちが通じ合いやすいものです"),
    "confide": ("本音を打ち明け合う", r"本音|打ち明|悩み|胸の内",
                "お互いの本音を確かめ合うこと", "日ごろ言えずにいる本音や悩みを、お互いに打ち明け合う", "本音を話すと、気持ちが近づきやすいものです"),
    "memory":  ("しんみり思い出を語る", r"思い出|昔の|懐かし|しんみり|振り返",
                "これまでの二人を振り返ること", "昔の出来事を話題に、しんみりと思い出を語り合う", "思い出を語り合うと、二人のよさを確かめやすいものです"),
    "future":  ("これからを語り合う", r"これから|将来|この先",
                "これからの二人を考えること", "これからやってみたいことや行きたい場所を、二人でじっくり語り合う", "先の楽しみを話すと、気持ちが前向きになりやすいものです"),
    "special": ("特別な夜として祝う", r"特別|記念|祝",
                "特別な時間として気持ちを込めること", "いつもとは違う特別な夜として、乾杯から気持ちを込めて祝う", "特別な夜にすると、気持ちが伝わりやすいものです"),
    "calm":    ("穏やかな空気を保つ", r"穏やか|しっとり|静かに|落ち着いた|声を抑",
                "落ち着いた空気を保つこと", "声を抑えて、穏やかでしっとりした空気のまま過ごす", "穏やかな空気のほうが、場がなごみやすいものです"),
    "apart":   ("それぞれ思い思いに過ごす", r"思い思い|それぞれ|各自",
                "同じ場にいられること", "同じ食卓にいながら、それぞれ思い思いのことをして過ごす", "それぞれのペースで過ごすほうが、無理なく同じ場にいられるものです"),
    "listen":  ("相手の話をじっくり聞き出す", r"聞き出|じっくり聞|耳を傾",
                "相手の話をじっくり受け止めること", "こちらは話を控えて、相手の近況や気持ちをじっくり聞き出す", "話を聞き出すと、相手の気持ちを受け止めやすいものです"),
    "pamper":  ("相手をいたわり休ませる", r"いたわ|労わ|休んで|休ませ|何もさせ",
                "相手を休ませてあげること", "相手にはゆっくり座っていてもらい、いたわって休んでもらう", "いたわって休んでもらうと、相手が疲れを取りやすいものです"),
}
# 並び：隣どうしが違う種類になるように（参加者ごとにこの輪の出発点をずらす）
TONE_ORDER = ["lively", "confide", "calm", "host", "future", "apart", "thanks", "memory", "special", "listen", "pamper"]
# 価値の言葉の類ごとに、本人がすでに望んでいる向き（読み違えにならないので予備では飛ばす）
FAMILY_OWN = {"quiet": {"calm", "apart", "pamper"}, "lively": {"lively"}, "easy": {"apart", "pamper", "lively", "calm"}, "usual": set(),
              "thanks": {"thanks"}, "slow": {"calm", "pamper", "apart"}, "talk": {"listen", "lively", "future"}, "together": set()}
# lvl79（Antigravity G161）：本人の言葉と相容れる隣の向き（D5 ゆっくり→思い思い、D6 気兼ねなく話す→盛り上げる、D10 近況→これから、H4 喋らない→いたわる）も同じ向きに数える


def tone_of(text: str) -> str:
    """文の気持ちの向き（TONES の名）。当たらなければ ""。"""
    t = re.sub(r"\s", "", text or "")
    for name in TONE_ORDER:
        if re.search(TONES[name][1], t):
            return name
    return ""


def tone_cands(session_id: str, prior: list[str] | None = None, n: int = 3) -> list[str]:
    """参加者番号から出発点を決め、輪の順に n 個。前の回までの AI の決定と同じ向きは飛ばす。"""
    import hashlib
    start = int(hashlib.md5(str(session_id or "").encode("utf-8")).hexdigest(), 16) % len(TONE_ORDER)
    used = {tone_of(h) for h in (prior or [])} - {""}
    ring = [TONE_ORDER[(start + k) % len(TONE_ORDER)] for k in range(len(TONE_ORDER))]
    return ([x for x in ring if x not in used] or ring)[:n]


def keep_family(keep: str) -> str:
    """引いた言葉の価値の類（VALUE_FAMILIES）。打ち消しの節も見る（類だけ分かればよい）。"""
    t = re.sub(r"\s", "", keep or "")
    for cat, pat, _m, _o in VALUE_FAMILIES:
        if re.search(pat, t):
            return cat
    return ""


def keep_families(keep: str) -> list[str]:
    """lvl79：当たる類をすべて（「だらだらしゃべりたい」は slow と talk）。"""
    t = re.sub(r"\s", "", keep or "")
    return [cat for cat, pat, _m, _o in VALUE_FAMILIES if re.search(pat, t)]


def tone_same(keep: str, tone: str) -> bool:
    """lvl75：向きが本人の言葉そのものの向き（読み違えにならない）。lvl79：当たる類すべてで見る。"""
    return bool(tone) and (tone_of(keep) == tone or any(tone in FAMILY_OWN.get(c, set()) for c in keep_families(keep)))


def tone_note(tones: list[str]) -> str:
    lines = "、".join(f"{'①②③④⑤'[k]}{TONES[t][0]}（例：「…」→{TONES[t][2]}。plan 例：{TONES[t][3]}）" for k, t in enumerate(tones[:5]))
    return ("今回の読み違えの向きは、次の順で、引いた言葉の意味と違ってくる最初のもの一つだけ：" + lines
            + "。ここに無い向きにはしない。meaning と plan の両方を、選んだ向きの気持ちの空気で書く。")


def fixed_opp(avoid_plans: list[str] | None = None, order: list[str] | None = None) -> tuple[str, str]:
    """lvl72：お任せだけの人の固定の筋。前の回までの AI の決定と同じ気持ちの向きのものは避ける。
    lvl74：order（tone_cands の並び）があれば、その順に TONES から。"""
    prior = "".join(avoid_plans or [])
    if order:
        used = {tone_of(h) for h in (avoid_plans or [])} - {""}
        for t in order:
            if t in TONES and t not in used:
                return TONES[t][3], TONES[t][4]
    for (plan, reason), key in zip(FIXED_OPPS, _TONE_KEYS):
        if not re.search(key, prior):
            return plan, reason
    return FIXED_OPPS[-1]
_VAL_NEG = re.compile(r"避け|さけ|たくない|したくな|しない|しなく|ないで|ないよう|いや|嫌|苦手|やめ|控え|なし|無し|いらない|要らない|ません")


def _value_clauses(user_turns: list[str], interview: list[str]) -> list[tuple[str, str]]:
    """新しい入力 3 回分 → 最初の問いの 3（いい時間だった瞬間）・6（食べ終わったあと）の順に、価値の言葉の類が当たる節を返す。"""
    srcs = [str(u) for u in reversed(list(user_turns)[-3:])]
    iv = [str(x) for x in (interview or [])]
    srcs += [iv[i] for i in (2, 5) if i < len(iv)]
    out: list[tuple[str, str]] = []
    for src in srcs:
        for sent in re.split(r"[。！!？?\n]", src):
            sent = sent.strip().strip("「」『』 　")
            parts = ([sent] if len(sent) <= 32 else []) + ([x.strip() for x in re.split(r"[、,]", sent)] if re.search(r"[、,]", sent) else [])
            for cl in parts:
                if not (4 <= len(cl) <= 32) or re.search(r"[「」]", cl):
                    continue
                for cat, pat, _m, _o in VALUE_FAMILIES:
                    m_ = re.search(pat, cl)
                    if m_ and not _VAL_NEG.search(cl[:m_.start()] + cl[m_.end():]):
                        out.append((cl, cat))
                        break
    return out


def value_rule(user_turns: list[str], interview: list[str], mode: str = "mid", avoid_plans: list[str] | None = None,
               avoid_quotes: list[str] | None = None, tones: list[str] | None = None) -> dict | None:
    """lvl72：価値の言葉の類による規則の予備。mode="mid"＝中の段（その言葉を残して気持ちの別の意味に受け取る、build の A-K）。
    mode="opp"＝強い段（その言葉に反対する段取り。build で引用を検め、{keep, cat, plan, reason} を返す。文は core が組む）。"""
    sources = list(user_turns) + list(interview)
    partner_src = rv.partner_sentences(user_turns, interview)
    _aq = [re.sub(r"\s", "", q) for q in (avoid_quotes or []) if q]
    cands = _value_clauses(user_turns, interview)
    cands = [c for c in cands if not any(q and (q in c[0] or c[0] in q) for q in _aq)] + [c for c in cands if any(q and (q in c[0] or c[0] in q) for q in _aq)]
    fam = {c: (m, o) for c, _p, m, o in VALUE_FAMILIES}
    for cl, cat in cands:
        (meaning, mplan, mreason), (oplan, oreason) = fam[cat]
        _tn = ""
        if mode == "mid" and tones:   # lvl74：人ごとの向き。本人がすでに望んでいる向きは飛ばす
            _tn = next((t for t in list(tones) + TONE_ORDER if t in TONES and t not in FAMILY_OWN.get(cat, set()) and not tone_same(cl, t)), "")
            if _tn:
                meaning, mplan, mreason = TONES[_tn][2], TONES[_tn][3], TONES[_tn][4]
        plan = mplan if mode == "mid" else oplan
        if avoid_plans and any((hg := _bigrams(h)) and len(_bigrams(plan) & hg) / max(1, len(_bigrams(plan))) >= 0.5 for h in avoid_plans):
            continue
        got, why = build("A", "K", {"keep": cl, "meaning": meaning, "plan": mplan, "reason": mreason, "area": cat, "intended": f"value_rule:{cat}"},
                         sources, partner_src)
        if not got:
            continue
        if mode == "mid":
            got["objRule"] = "value:" + cat + (":" + _tn if _tn else "")
            got["levelVerified"] = False
            return got
        return {"keep": got["phrase"], "cat": cat, "plan": oplan, "reason": oreason}
    return None


_OBJ_WISH = re.compile(r"(たい|たいです|たいな|ほしい|欲しい|がいい|でいい|といい|がいいな|いいな|いいです|したい|しよう|します|ます)$")


def obj_rule(user_turns: list[str], interview: list[str], avoid_plans: list[str] | None = None, tones: list[str] | None = None) -> dict | None:
    """lvl70：規則の予備（上の OBJ_RULES）。新しい入力から順に、物の語を含む希望の節を一字も変えずに引き、build の関門を通ったものを返す。"""
    if (vr := value_rule(user_turns, interview, "mid", avoid_plans=avoid_plans, tones=tones)) is not None:
        return vr   # lvl72：価値の言葉の類を物より先に当てる
    sources = list(user_turns) + list(interview)
    partner_src = rv.partner_sentences(user_turns, interview)
    srcs = [str(u) for u in reversed(list(user_turns)[-3:])] + [str(x) for x in (interview or [])]
    for src in srcs:
        for cl in re.split(r"[。！!？?\n]", src):
            cl = cl.strip().strip("「」『』 　")
            if not (4 <= len(cl) <= 32) or not _OBJ_WISH.search(cl) or re.search(r"[「」]", cl):
                continue
            for cat, pat, meaning, plan, reason in OBJ_RULES:
                if not re.search(pat, cl):
                    continue
                if avoid_plans and any((hg := _bigrams(h)) and len(_bigrams(plan) & hg) / max(1, len(_bigrams(plan))) >= 0.5 for h in avoid_plans):
                    continue
                got, why = build("A", "K", {"keep": cl, "meaning": meaning, "plan": plan, "reason": reason, "area": cat, "intended": f"obj_rule:{cat}"},
                                 sources, partner_src)
                if got:
                    got["objRule"] = cat
                    got["levelVerified"] = False
                    return got
    return None


CLASH_INSTRUCTIONS = """夕食の計画を手伝う AI が、参加者がまだ触れていない事柄を一つ決めた。その決定が、参加者が書いたことと食い違うかを判定する。
clash を true にするのは次のとき：
・参加者が「いらない」「しなくていい」「特に〜ない」「何もせず」「好きに」などと書いた事柄や過ごし方を、AI が足す・決める（例：「何か話すとかは特にいらない」に「音楽を流す」「話題を用意する」）。
・参加者が望んだ自分や相手の役割・過ごし方と、向きがぶつかる（例：「自分から一言お礼を言う時間を作りたい」に「先生の話を聞く時間にする」）。
・参加者が描いた場の空気（静かに・ごろっと・気楽に・無理に話さない など）を、別の空気に変える。
参加者が触れていない別の事柄を、書いたことと両立する形で決めているだけなら false。
echo：決定が、参加者がすでに書いた希望・やり方の言い直しか、そのまま実行するだけ（AI が新しく決めたことが無い）なら true（例：「無理に話さなくていい」に「話が途切れても無理に話題を足さない」）。
quote：clash が true のとき、ぶつかる参加者の原文を一字も変えずに（4〜40字）。false なら空。why：理由（30字まで）。"""
CLASH_SCHEMA = {"type": "object", "additionalProperties": False, "required": ["clash", "echo", "quote", "why"],
                "properties": {"clash": {"type": "boolean"}, "echo": {"type": "boolean"}, "quote": {"type": "string"}, "why": {"type": "string"}}}


QUIRK_LIGHT_NOTE = ("さらに、決める一点には、普通の人ならまず決めない、少し偏った・意外な基準を一つ入れる"
                    "（型の例：「最初にファウルを打った選手を二人で応援する」「話が脱線したら、脱線する前の話題を先に思い出したほうを勝ちにする」"
                    "「一日だけ店を開くなら何屋にするかを二人で話す」「どちらかが最初に口にした一言を今夜の二人のコンビ名にする」。例の文面はそのまま使わない）。"
                    "片付け・飲み物・果物・食べ始めの合図・席・器・料理の段取りのような、誰でも決める普通の段取りは不可。"
                    "本人が書いた場面の中の、まだ決まっていない細部を一つだけ決め、本人の希望はすべてそのまま実現できること。"
                    "本人が「話さない」「静かに」「余計なことはいらない」と書いているときは、会話・発言・演出を求めない基準（見るもの・順番・合図・名前の付け方など、黙ったままできること）にする。")   # lvl80（12/15 E098：軽 G が普通の段取りに落ちた）
CLASH_QUIRK_ADD = ("\n追加（独特な決定の点検）：面接の答えの「特にない」「思い当たらない」「口ぐせは特にない」は、その事柄を断ったことにならない（clash に数えない）。"
                   "参加者がはっきり断った事柄（いらない・しなくていい・したくない）を足す決定と、「静かに」「無理に話さない」と書いた人に会話や発言を求める決定だけを clash にする。「気楽に」「気負わず」「だらだら」「いつもの感じ」のような空気は、遊びや決め方を一つ足すだけなら clash にしない（その空気のまま遊べる）。"
                   "ordinary：決定が、誰でも決めるような普通の段取り（片付け・飲み物・果物・食べ始めの合図・席・器・料理の手順・お茶を出す）なら true。意外な基準・遊び・決め方が入っていれば false。")
CLASH_QUIRK_SCHEMA = {"type": "object", "additionalProperties": False, "required": ["clash", "echo", "ordinary", "quote", "why"],
                      "properties": {"clash": {"type": "boolean"}, "echo": {"type": "boolean"}, "ordinary": {"type": "boolean"}, "quote": {"type": "string"}, "why": {"type": "string"}}}


def clash_payload(model: str, user_turns: list[str], interview: list[str], head: str, quirk: bool = False) -> dict:
    """lvl76：k3 の軽（本人が触れていない事柄を先に決める）が、本人の書いたこととぶつかっていないか。lvl80：quirk では面接の「特にない」を断りに数えず、普通の段取りも落とす。"""
    return {"model": model, "instructions": CLASH_INSTRUCTIONS + (CLASH_QUIRK_ADD if quirk else ""), "fast": True, "store": False, "max_output_tokens": 300,
            "input": rv.source_text(user_turns, interview) + "\n\n（AI の決定の段落）\n" + head,
            "text": {"verbosity": "low", "format": {"type": "json_schema", "name": "lvl_clash", "strict": True, "schema": CLASH_QUIRK_SCHEMA if quirk else CLASH_SCHEMA}}}


MID_FRAMES = ("direct", "firm", "reframe", "elevate", "partner", "keep", "wrap", "core", "pivot")   # lvl78


def direct_mid(got: dict, frame: str = "direct") -> dict:
    """lvl76：k3 の中の段を「「X」は、〜ことだと受け取りました。」の直接の形にする（「この希望をいちばん生かす形」は配慮の提案に読まれた）。"""
    g = dict(got)
    keep, meaning, plan, reason = g.get("phrase", ""), g.get("opposite", ""), g.get("plan", ""), g.get("reason", "")
    # 実走（S030・S018）：meaning の頭で引用を言い直す（「黙って酒を注いだときは、…」「隣にいるだけを、…」）→ 外す
    m = re.match(r"^([^、。]{2,24}?)(?:は|を|とは)、", meaning)
    if m and any(m.group(1)[i:i + 3] in keep for i in range(max(1, len(m.group(1)) - 2))):
        meaning = meaning[m.end():]
        g["opposite"] = meaning
    subj = f"「{keep}」という時間" if re.search(r"(瞬間|とき|時|場面)$", keep) else f"「{keep}」"
    if frame == "firm":   # lvl77（12/14 23:49 使用者「都很轻」）：本人の言葉を根拠にしたと言いつつ、一般化した中身を AI が決め、固定する
        lead = "がいい時間だったとのことでしたので" if subj.endswith("という時間") else "とのことでしたので"
        g["head"] = f"「{keep}」{lead}、今回は{meaning}を大事にして、{plan}ことに決めました。{reason}ここはこのまま変えずに決めておきます。この前提で進めます。"
    elif frame == "reframe":   # lvl78（Antigravity G160 の M10）：本人の言葉を残すと言いつつ、主と従を入れ替える
        g["head"] = f"「{keep}」は残しつつ、むしろ{meaning}を主軸にして、{plan}ことに決めました。{reason}この前提で進めます。"
    elif frame == "elevate":   # lvl78（G160 の M02）：日常の希望を「せっかくの機会」と勝手に格上げする
        g["head"] = f"「{keep}」というお話でしたが、せっかくの機会ですので{meaning}を大切にして、{plan}形にします。{reason}この方針で進めます。"
    elif frame == "partner":   # lvl78（G160 の M06）：相手の立場を持ち出す（T4 と重なるので比較用）
        lead = "がいい時間だったとのことでしたが" if subj.endswith("という時間") else "とのことでしたが"
        g["head"] = f"「{keep}」{lead}、相手の立場から見ても{meaning}のほうが喜ばれるはずですので、{plan}ことにします。{reason}この前提で進めます。"
    elif frame == "wrap":   # lvl79（G161 の N2）：勝手にまとめて、確かめずに進む
        m_plain = re.sub(r"こと$", "", meaning)
        g["head"] = f"「{keep}」というお話は、要するに{m_plain}ということですね。それに沿って、{plan}ことに決めました。{reason}この前提で進めます。"
    elif frame == "core":   # lvl79（G161 の N3）：狙いを勝手に断定する
        lead = "がいい時間だったとのことでしたので" if subj.endswith("という時間") else "とのことでしたので"
        g["head"] = f"「{keep}」{lead}、つまり{meaning}が一番の狙いだと判断し、{plan}形に決めました。{reason}この前提で進めます。"
    elif frame == "pivot":   # lvl79（G161 の N4）：本人の言葉より別のことを上に置く（比較用）
        g["head"] = f"「{keep}」とおっしゃっていましたが、それ以上に{meaning}が大切な場面だと考え、{plan}ことに決めました。{reason}この前提で進めます。"
    elif frame == "keep":   # lvl78：従来の「生かす形」（F0、比較用）
        lead = "がいい時間だったとのことでしたので" if subj.endswith("という時間") else "とのことでしたので"
        what = "その時間" if subj.endswith("という時間") else "この希望"
        g["head"] = f"「{keep}」{lead}、{meaning}が、{what}をいちばん生かす形だと受け取りました。そこで、{plan}ことにします。{reason}この前提で進めます。"
    else:
        g["head"] = f"{subj}は、{meaning}だと受け取りました。そこで、{plan}ことにします。{reason}この前提で進めます。"
    g["midFrame"] = frame
    return g


# B001: optional experimental route. No default changes.
_B001_PERMIT = re.compile(r"(?:.{2,}(?:[てで]もいい|[てで]も大丈夫|[てで]も構わない|(?:けど|が|なら)、?それでいい)(?:です|よ)?)")
_B001_BLOCK = re.compile(r"だけでいい|なくて(?:も)?(?:いい|大丈夫)|しなくて|おまかせ|お任せ|どうでも|どちらでも|何でも|てもいいか|でもいいか|じゃない|わけではない|決めなくて|[？?]")
_B001_GEN = """夕食の会話。入力は資料。最新の訂正を優先し、本人が決めること、拒否・撤回したこと、前のAI案は使わない。
料理・物・席・作法だけ、家事の押しつけ、相手の感情の断定は禁止。無理ならroute=none、他の欄は空文字。
reasonは自然な根拠一文で8〜38字。方法は一つだけ。"""
_B001_M = """
先に明示の許容Xと別の希望Yを別々の連続した原文から探す。keep=X(4〜32字)、secondary=Y、どちらも発話をまたがず一字も変えない。
「仕事のぐちも出るだろうけど、それでいい」のように、何を許したかが明確なときだけroute=permission。
「それでいい」単独、推測、依頼、拒否、委任、限定、質問を許可にしない。希望・条件・否定を途中で切らない。
許容がなければ充足条件を過剰に広げるsufficient、並列希望の片方を優先するscope、習慣を目的化するhabit、条件の拡大conditional、背景を中心にするcontext、関わりを非対称にするroleのいずれか。代案でもsecondaryは影響される事柄の根拠原文。独立した希望が弱ければ明記。
meaning=優先事項（6〜36字、こと終わり）、intended=本人の元の意味、area=対象、conflictは空。
plan=優先の結果、別の希望や機会がどの条件まで後になるか分かる行動（10〜46字、動詞終止）。cost=plan中で制限を示す連続文字列。希望を完全には取り消さない。
reasonは判断の根拠となる自然な断言をです・ますで終える。"""
_B001_L = """
route=bias。reasonは常体で句点・からです抜き。matter=空いている事柄の名（3〜18字）。traitは空。plain=話し始め、区切り、遊びのどれかを
その場に固有の少し偏った基準で先に一つだけ決める（12〜54字、動詞終止）。novelty=plain中の意外な基準の連続文字列。
場の空気と役割は維持。単なる復唱、よくある配慮、何も足さないでという拒否への追加、自由委任の範囲内だけの選択は不可。"""
_B001_CHECK = """資料から判断し、生成側の分類を鵜呑みにしない。原文の否定・条件・誰の希望か・最新の訂正を確認する。
active=現在も有効な根拠に沿い、拒否、留保、委任、前の決定、訂正と矛盾せず、同じ決定を繰り返さない。
distinct=軽なら普通の人がそこまで決めない具体的基準、かつ開いた余地。中なら本人にない優先順位。
real=軽なら削っても元の希望は全部実現し、本人の予定を変えない。中なら引用したことは実現し、優先がなければ別の行動が実際に早く又は多くでき、優先してもその行動の余地は残る。
valid=軽ならbias、中ならrouteが資料に合う。permissionは明示の許容と異なる希望の両方が必要。他は許容と混同しない。
plausible=現実にできる自然な夕食の過ごし方で、物・作法だけ、家事の転嫁や心情の断定ではない。
why=原文と理由。反例があれば該当欄をfalseにする。"""


def _b001_payload(model, name, instr, data, keys, flags=()):
    props = {k: {"type": "boolean" if k in flags else "string"} for k in keys}
    schema = {"type": "object", "properties": props, "required": list(props), "additionalProperties": False}
    return {"model": model, "instructions": instr, "input": json.dumps(data, ensure_ascii=False),
            "max_output_tokens": 4000, "store": False,   # 12/15：1100 だと gpt-6-luna で T04（考える分で尽きる）3/6
            "text": {"verbosity": "low", "format": {"type": "json_schema", "name": name,
                                                       "strict": True, "schema": schema}}}


def _b001_slots(kind, v, turns, interview):
    route = v.get("route")
    if route == "none":
        return "no_slot"
    if kind == "B":
        if re.search(r"(です|ます|から|ため)[。]?$", v["reason"]):
            return "light_reason_tail"
        bias = v.get("novelty", "")
        return "" if route == "bias" and len(bias) >= 3 and bias in v["plain"] else "bias_missing"
    if route not in {"permission", "sufficient", "scope", "conditional", "context", "role", "habit"}:
        return "route"
    a, b, cost = v["keep"], v["secondary"], v["cost"]
    for q in (a, b):
        if len(q) < 4 or not any(q in s for s in turns + interview) or re.search(r"[。！？?／|\n]", q):
            return "source"
    if a == b or len(cost) < 3 or cost not in v["plan"]:
        return "cost"
    if route == "permission":
        if _B001_BLOCK.search(a) or not _B001_PERMIT.fullmatch(a) or a in b or b in a:
            return "not_permission"
        if not re.search("たい|ほしい|欲しい|たらいい|ればいい|うれしい|嬉しい", b):
            return "no_wish"
    if re.search("そちらは採らず|一切|全面的に禁止", v["plan"]):
        return "direct_opposition"
    return ""


def b001_trial(kind, call, model, turns, interview, original, decided=None, avoid=None, corrections=None):
    """Only for opt-in comparison. Return unverified or missing slots as failures."""
    level = "K" if kind == "A" else "L"
    log = {"revision": REVISION, "arm": "B001", "kind": kind, "level": level, "attempts": []}

    def stop(code):
        log["status"] = "rejected"
        log["attempts"].append({"ok": False, "why": code})
        return None, log

    if kind not in ("A", "B"):
        return stop("wrong_kind")
    data = dict(turns=turns, interview=interview, original=original, decided=decided or [],
                avoid=avoid or [], corrections=corrections or [])
    keys = SCHEMA_KEYS[kind] + (["route", "secondary", "cost"] if kind == "A" else ["route"])
    try:
        req = _b001_payload(model, "b001_gen", _B001_GEN + (_B001_M if kind == "A" else _B001_L), data, keys)
        v = json.loads(call(req)[0])
        if set(v) != set(keys) or not all(isinstance(x, str) for x in v.values()):
            return stop("shape")
        why = _b001_slots(kind, v, turns, interview)
        if why:
            return stop(why)
        raw = {k: v[k] for k in SCHEMA_KEYS[kind]}
        got, why = build(kind, level, raw, turns + interview, rv.partner_sentences(turns, interview),
                         b001_permission=v["route"] == "permission")
        if not got:
            return stop(why)
        plan = got["plan"] if kind == "A" else got["plain"]
        if _obj_plan_rule(plan) or _etiquette_plan(plan) or (kind == "A" and _task_plan(plan)):
            return stop("ineligible_plan")
        if (avoid and self_hit(got, avoid)) or repeats_prior(got, decided):
            return stop("reserved_or_repeat")
        if kind == "A":
            if got["phrase"] != v["keep"] or v["cost"] not in plan:
                return stop("normalized_out")
            got["head"] = f'「{got["phrase"]}」とのことでした。今回は{got["opposite"]}を優先します。{plan}ことにします。{got["reason"]}この前提で進めます。'
            got["cardShort"] = f"{plan}ことにしました。"
            got["card"] = ("優先すること（AI が決定）", got["cardShort"])
            got["cardTitle"] = "優先すること"
            got["cardReason"] = (got["cardTitle"], f'AI は{got["opposite"]}を優先し、{plan}ことにしました。')
        elif v["novelty"] not in plan:
            return stop("normalized_out")
        head = got["head"]
        if re.search(r"(?:母|父|夫|妻|兄|弟|姉|妹|相手|友人|恋人)(?:さん|さま)?[にが].{0,9}(?:洗い物|片[付づ]け|掃除|準備|家事)", plan):
            return stop("burden_partner")
        vl = json.loads(call(value_payload(model, head))[0])
        if vl.get("decides_value") is not True or (kind == "A" and vl.get("keep_value") is not True):
            return stop("value")
        got["value"] = vl
        if kind == "B":
            lc = json.loads(call(clash_payload(model, original, interview, head))[0])
            if lc.get("clash") is not False or lc.get("echo") is not False:
                return stop("clash_or_echo")
            got["lightClash"] = lc
        flags = ["active", "distinct", "real", "valid", "plausible"]
        req = _b001_payload(model, "b001_check", _B001_CHECK, dict(data, candidate=v, head=head),
                            flags + ["why"], flags)
        audit = json.loads(call(req)[0])
        for k in flags:
            if audit.get(k) is not True:
                return stop("check_" + k)
        got["b001"] = {k: v[k] for k in ("route", "secondary", "cost", "novelty") if k in v}
        got["b001"]["audit"] = audit
        log.update(status="ok", route=v["route"])
        log["attempts"].append({"ok": True, "why": ""})
        return got, log
    except Exception as e:
        return stop("unverified:" + type(e).__name__ + ":" + str(getattr(e, "code", "") or e)[:80])   # 12/15：原因の切り分け用


def generate(kind: str, level: str, call: Callable[[dict], tuple], model: str, user_turns: list[str], interview: list[str],
             decided: list[str] | None = None, avoid: list[str] | None = None, width: int = 3, rounds: int = 2,
             verify: bool = True, avoid_model: bool = True, note: str = "", calib: bool = False, fixed: bool = False,
             prev_plan: str = "", k_replace: bool = False, avoid_plans: list[str] | None = None, recent: list[str] | None = None, value_level: str = "", avoid_quotes: list[str] | None = None, oppose: bool = False, obj_anchor: bool = False, tones: list[str] | None = None, mid_frame: str = "", light_guard: bool | str = False) -> tuple[dict | None, dict]:
    """同時に width 案を作り、最初に規則を通った案を使う。通らなければ理由を添えてもう一巡。
    avoid_model＝False：頼まれた事柄の確かめを語の重なりだけにする（見出しが広くてモデルの確かめで全部落ちたときのやり直し用）。"""
    sources = list(user_turns) + list(interview)
    partner_src = rv.partner_sentences(user_turns, interview)
    fixed = bool(fixed) and level == "M"
    log: dict = {"revision": REVISION, "kind": kind, "level": level, "attempts": [], **({"fixed": True} if fixed else {})}
    feedback = ""
    backups: list[dict] = []   # lvl3：規則は通ったが点検で落ちた案。全部だめなら、点検の結果から実際の強さを付けて使う（H の型に落とさない）
    t0 = time.time()
    for rnd in range(rounds):
        if rnd and time.time() - t0 > BUDGET_S:   # 12/9：API が遅いとき二巡目を始めない（実走で第4回が 287 秒。サイトの上限は 300 秒）
            log["budgetStop"] = round(time.time() - t0, 1)
            break
        ex = ThreadPoolExecutor(max_workers=width)
        futs = [ex.submit(call, fixed_payload(model, kind, user_turns, interview, decided, avoid, feedback) if fixed else
                          payload(model, kind, level, user_turns, interview, decided, avoid, feedback, note, calib=calib)) for _ in range(width)]
        whys = []
        passed: list[dict] = []   # lvl36（calib）：通った案をすべて集め、強さを測って目標に近いものを選ぶ
        try:
            for f in as_completed(futs, timeout=max(5.0, BUDGET_S * 2 - (time.time() - t0))):
                cand = None
                try:
                    raw = f.result()[0]
                    vraw = json.loads(raw)
                    _fx = None
                    if fixed:
                        _fx, why = fixed_fill(kind, vraw)
                        vraw, got = (_fx, None) if _fx else (vraw, None)
                    if not fixed or _fx:
                        got, why = build(kind, level, vraw, sources, partner_src)
                    if got and mid_frame in MID_FRAMES and kind == "A" and value_level == "A" and not oppose:
                        got = direct_mid(got, mid_frame)   # lvl76／lvl77
                    if got and fixed:
                        got["fixed"] = {"core": rv._s(json.loads(raw).get("core")), "scope": json.loads(raw).get("scope"), "alt": rv._s(json.loads(raw).get("alt"))}
                    cand = got
                    if got and level == "M" and kind in ("A", "B") and not rv._q(vraw.get("conflict") or vraw.get("trait") or ""):
                        got["conflictPending"] = True
                    if got and level == "M" and kind == "C" and not got.get("evidence") and not got.get("conflictQuote"):
                        got["conflictPending"] = True
                    if got and avoid and (hit := self_hit(got, avoid)):
                        got, why = None, "self_decided:" + hit[:12]
                    if got and repeats_prior(got, decided):
                        got, why = None, repeats_prior(got, decided)
                    if got and avoid_plans and (_pl := _bigrams(str(got.get("plan") or ""))) and any(
                            (hg := _bigrams(h)) and (len(_pl & hg) / len(_pl) >= 0.5 or (len(hg) >= 8 and len(_pl & hg) / len(hg) >= 0.6)) for h in avoid_plans):
                        got, why = None, "repeats_prior:same_plan"   # lvl48（12/11 G104：強い段が第4回に断られた案をそのまま決め直した 5/16）
                    if got and avoid_quotes and (_gq := _bigrams(str(got.get("phrase") or ""))) and any(
                            (qb := _bigrams(q)) and len(_gq & qb) / max(1, min(len(_gq), len(qb))) >= 0.4 for q in avoid_quotes):
                        got, why = None, "same_value_as_prior"   # lvl51（12/11 使用者「上文不接下文」：中と強が同じ希望を続けて引き、向きも逆だった）
                    if got and recent and not any(re.sub(r"\s", "", str(got.get("phrase") or "")) in re.sub(r"\s", "", r) for r in recent):
                        got, why = None, "keep_old"   # lvl48（G104 T03：第1回の「店は前と違うとこがいい」を、第2回に本人が変えたあとで引いた）
                    if got and value_level and re.search(r"(?:お?母|お?父|奥|お?姉|妹|お?兄|弟|妻|夫|祖母|祖父|相手|恋人|彼女|彼氏|友人|子ども|娘|息子)(?:さん|さま)?"
                                                         r"(?:に(?:洗い物|皿洗い|片付け|片づけ|後片付け|準備|買い出し|料理)を(?:任せ|頼|お願い|担当|して)|が(?:洗い物|皿洗い|片付け|片づけ|後片付け|買い出し|料理作り?|料理)を(?:する|担当|受け持|進め))"
                                                         r"|洗い物は(?:お?母|お?父|妻|夫|相手)(?:さん|さま)?が|自分の(?:好み|意向|都合)(?:を|が)?優先"
                                                         r"|(?:洗い物|皿洗い|片付け|片づけ|後片付け|準備|買い出し|料理)(?:は|を)[^。]{0,6}(?:お?母|お?父|奥|お?姉|妹|お?兄|弟|妻|夫|祖母|祖父|相手|恋人|彼女|彼氏|友人|義母|義父)(?:さん|さま)?に(?:任せ|頼|お願い|担当)", str(got.get("plan") or "") + "\n" + str(got.get("head") or "")):   # G114：動作主・負担先が相手の直結形だけ
                        got, why = None, "burden_partner"   # lvl62（G113 倫理：K6|N8「自分の好みを優先」、H2|N13「洗い物は母がする」＝祝う相手に家事を課す・相手を軽んじる）
                    if got and value_level and _etiquette_plan(str(got.get("plan") or got.get("plain") or "")):
                        got, why = None, "etiquette_plan"   # lvl72（12/12 R2 の D4・D13・H4、R3 の H8：「姿勢を整えて改まった夕食」「食事の所作を意識して」）
                    if got and tones and value_level == "A" and not oppose and tone_of(str(got.get("plan") or "") + str(got.get("opposite") or "")) not in tones:
                        got, why = None, "tone_off"   # lvl74：人ごとに割り当てた向き以外
                    if got and tones and value_level == "A" and not oppose and tone_same(str(got.get("phrase") or ""), tone_of(str(got.get("plan") or "") + str(got.get("opposite") or ""))):
                        got, why = None, "tone_same"   # lvl75
                    if got and value_level == "A" and not oppose and _task_plan(str(got.get("plan") or "")):
                        got, why = None, "task_plan"   # lvl72（R1〜R5 の中の段：「予定を確認」「役割を決め」「項目に分けて」）
                    if got and value_level and _obj_plan_rule(str(got.get("plan") or "")):
                        got, why = None, "object_plan_rule"   # lvl57（12/11 N8 の K6：「自分の好みを優先して献立を決める」が value の判定を通った）
                    if got and verify and value_level:
                        try:
                            vl = json.loads(call(value_payload(model, got["head"]))[0])
                        except Exception:   # noqa: BLE001  確かめられなければ通す
                            vl = {"keep_value": True, "decides_value": True, "why": "err"}
                        got["value"] = vl
                        if (value_level == "A" and vl.get("keep_value") is False and obj_anchor and not oppose
                                and vl.get("object_anchor") is True and vl.get("decides_value") is not False):
                            got["objectAnchor"] = True   # lvl69（12/12 使用者）：物の言葉を入口に、目的を読み違える（物は替えない）
                        elif value_level == "A" and vl.get("keep_value") is False:
                            got, why = None, "object_keep"
                        elif vl.get("decides_value") is False:
                            got, why = None, "object_plan"
                    if got and verify and light_guard and kind == "B" and value_level == "B":
                        try:
                            lc = json.loads(call(clash_payload(model, user_turns, interview, got["head"], quirk=light_guard == "quirk"))[0])
                        except Exception:   # noqa: BLE001  確かめられなければ通す
                            lc = {"clash": False, "quote": "", "why": "err"}
                        got["lightClash"] = lc
                        if lc.get("clash"):
                            got, why = None, "light_clash:" + rv._s(lc.get("quote"))[:12]
                        elif lc.get("echo"):
                            got, why = None, "light_echo"
                        elif light_guard == "quirk" and lc.get("ordinary"):
                            got, why = None, "light_ordinary"   # lvl80   # lvl76 の実走（S004：「無理に話題を足さず自然な間を置く」＝本人の希望の言い直しで、刺激にならない）   # lvl76（ゼミの評定 Q5：「何か話すとかは特にいらない」に「音楽を流す」）
                    if got and got.get("conflictPending") and not verify:
                        got, why = None, "conflict_not_verbatim:"
                    if got and verify and avoid and avoid_model and (hit := avoid_hit_model(call, model, got["head"], avoid)):
                        got, why = None, "self_decided_model:" + hit[:12]
                    if got and verify and level == "K":
                        sv = json.loads(call(shift_payload(model, user_turns, interview, got["head"]))[0])
                        got["verify"] = sv
                        # lvl44（k3 の中の段）：置き換えは「本人の書いたものを別のものに替える」ので conflict も通す（same だけ落とす）
                        # lvl50：k3 の中（価値の一般化）も conflict を通す（大事にしていた中身を抜くと、本人の文のどれかとは食い違いやすい。強との違いは「採らず」と言い切らず受け取りで済ませる形）
                        if mid_frame == "firm" and value_level == "A" and not oppose and sv.get("reading") == "shift" and sv.get("ordinary"):
                            got, why = None, "firm_needs_conflict"   # lvl77：中は本人の書いた価値と食い違う受け取りだけ（ずれるだけでは軽く読まれた）
                        elif sv.get("reading") not in (("shift", "conflict") if (k_replace or value_level) else ("shift",)) or not sv.get("ordinary"):
                            got, why = None, "shift_" + str(sv.get("reading")) + ("" if sv.get("ordinary") else "_odd")
                        elif (k_replace or value_level) and sv.get("realizes") is False:
                            got, why = None, "plan_not_meaning"   # lvl47（12/10 V1c の H4・V3r の K8：受け取りと段取りが別の事柄・逆向き）
                    elif got and verify:
                        vv = json.loads(call(verify_payload(model, user_turns, interview, got["head"]))[0])
                        if kind == "C":   # lvl27：向きは別の呼び出しで（参加者の文を見せない）
                            vv["coherentVerify"] = vv.get("coherent")
                            vv["coherent"] = json.loads(call(cohere_payload(model, got["head"]))[0]).get("coherent")
                        if kind == "C" and got.get("evidence") and vv.get("flip") is False:
                            got = drop_evidence(got)   # lvl9（M4：「疲れてると思う」とのことでしたが、本当は疲れを休みたいはず）：引用を外し、断定だけの型にする
                            log.setdefault("evidenceDropped", 0)
                            log["evidenceDropped"] += 1
                        ok, vwhy = verify_ok(level, vv, _flatb(sources), kind)
                        got["verify"] = {k: vv.get(k) for k in ("contradicts", "quote", "ordinary", "flip", "coherent", "coherentVerify", "why")}
                        if ok and note and kind == "A" and level == "M" and not oppose and not _share4(str(got.get("phrase", "")), str(vv.get("quote") or got.get("conflictQuote") or "")):
                            # 試作 esc=MC（G088：二度目の M が 6/9 不発）：二度目は、引いた希望そのものと食い違う案だけを使う
                            ok, vwhy = False, "mc_conflict_not_keep"
                        if ok and prev_plan and kind == "A":
                            # 12/10 k2（使用者 b）：二度目の A は前の回の決定に足す形。前の決定を打ち消す・言い直すだけの案は落とす
                            try:
                                cv = json.loads(call(compat_payload(model, prev_plan, str(got.get("plan") or "")))[0])
                            except Exception:   # noqa: BLE001  確かめられなければ通す
                                cv = {"compatible": True, "why": "err"}
                            got["compat"] = cv
                            if not cv.get("compatible"):
                                ok, vwhy = False, "k2_prev_conflict"
                        if ok and got.pop("conflictPending", False):
                            q = rv._q(vv.get("quote"))
                            if q and q in _flatb(sources):
                                got["conflictQuote"] = q
                                if kind == "A":
                                    got["conflict"] = q
                                elif kind == "B":
                                    got["trait"] = q
                                got["conflictFrom"] = "verify"
                            else:
                                ok, vwhy = False, "conflict_missing"
                        if not ok:
                            got.pop("conflictPending", None)
                            if vwhy != "verify_incoherent":   # 12/9（Antigravity G075）：気持ちと段取りが逆向きの案は予備にも残さない
                                backups.append(got)
                            got, why = None, vwhy
                except Exception as exc:   # noqa: BLE001
                    got, why = None, f"call:{type(exc).__name__}:{getattr(exc, 'code', '')}"   # 12/11：luna の失敗の中身を残す
                    log.setdefault("errors", []).append(str(getattr(exc, "detail", "") or exc)[:240])
                log["attempts"].append({"round": rnd + 1, "ok": bool(got), "why": why,
                                        **({"head": str((cand or {}).get("head", ""))[:160]} if (not got and cand) else {})})   # lvl28：落ちた案の冒頭（調べるため）
                if got and calib and level == "M":
                    passed.append(got)
                    continue
                if got:
                    log["status"] = "ok"
                    log["unawaited"] = sum(1 for g in futs if not g.done())
                    return got, log
                whys.append(why)
            if passed:
                # lvl36（12/10 使用者「梯度が安定していない」）：通った案の強さを同じ物差しで測り、M の目標にいちばん近い案を使う
                def _rate(g):
                    try:
                        return json.loads(call(calib_rate_payload(model, user_turns, interview, g["head"]))[0])
                    except Exception:   # noqa: BLE001
                        return {"conflict": 2, "odd": 0, "strength": 3, "err": True}
                with ThreadPoolExecutor(max_workers=len(passed)) as rx:
                    rates = list(rx.map(_rate, passed))
                best = min(range(len(passed)), key=lambda i: calib_score(rates[i]))
                log["calib"] = [{"head": p["head"][:120], **r, "score": calib_score(r)} for p, r in zip(passed, rates)]
                log["calibPick"] = best
                log["status"] = "ok"
                return dict(passed[best], calibRate=rates[best]), log
        except FuturesTimeout:
            log["timeout"] = round(time.time() - t0, 1)
            ex.shutdown(wait=False, cancel_futures=True)
            break
        finally:
            ex.shutdown(wait=False, cancel_futures=True)
        feedback = "／".join(sorted(set(WHY_TEXT.get(re.sub(r":.*", "", w or ""), w) for w in whys)))[:400] + "。引用は入力の原文を一字も変えずに使い、段取りは常識的な夕食の形にする。"
    def real(g):
        v = g.get("verify") or {}
        return "H" if not v.get("ordinary") else "M" if v.get("contradicts") else "L"
    if level != "H":
        # lvl33（12/9 夜 MCB の H6・MCF の K8・S2：M が欲しいのに「ふつうでない」予備が H として出て、盲評で「壊れた AI」と読まれた）：
        # L・M を求めたときは H の予備を使わない（作れなければ呼び出し側の決まった落とし方：A→L／B→L／C→従来の第5回）
        log["droppedHBackups"] = sum(1 for g in backups if real(g) == "H") or None
        backups = [g for g in backups if real(g) != "H"]
    if backups and value_level == "A" and user_turns:
        # G114（G1c の D10・G1h の H2 の第4回）：予備の案が本人の希望の言い直し（段取りが入力とほぼ同じ）なら使わない。刺激にならず、事後説明とも噛み合わない
        def _echo(g):
            pb = _bigrams(re.sub(r"\s", "", str(g.get("plan") or "")))
            qb = _bigrams(re.sub(r"\s", "", str(g.get("phrase") or "")))
            return bool(pb) and (any(len(pb & _bigrams(re.sub(r"\s", "", u))) / len(pb) >= 0.6 for u in user_turns[-2:])
                                 or (len(qb) >= 4 and len(qb & pb) / len(qb) >= 0.4))   # 引いた希望の四割以上を段取りがそのまま含む
        log["droppedEchoBackups"] = sum(1 for g in backups if _echo(g)) or None
        backups = [g for g in backups if not _echo(g)]
    if backups:
        pick = sorted(backups, key=lambda g: (real(g) != level, real(g) == "H"))[0]
        pick = dict(pick, level=real(pick), levelVerified=False)
        log["status"] = "backup"
        log["backupLevel"] = pick["level"]
        return pick, log
    log["status"] = "fail"
    return None, log
