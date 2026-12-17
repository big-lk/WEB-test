"""右のカードを「推論の過程」にする説明の AI（使用者 12/5 02:34・02:35）。

カードは回答を作る流れのついでに書くのではなく、別の呼び出しで、参加者の入力と AI の回答を並べて、
「入力のどの語から、どんな読み・前提を経て、この回答になったか」を一枚に一本ずつ書く。
刺激の回（第3〜5回）は、AI が内部で置いた読み（反義・態度より優先した考え・決めつけた気持ち）を渡し、
その曲がった読みをそのまま見せる（どこで読み違えたかがカードだけで分かるように）。

ex2（使用者 12/5 02:38：「没有必要那么死板」）：型は決めず、カードの目的（AI がなぜこう答えたかの説明）だけをはっきりさせる。点検は最低限で、だめなカードは従来のまま。
"""
from __future__ import annotations

import json
import re

REVISION = "ex19r"   # ex19r（12/17 TEST-PUSH1217）：カードが「あなたに尋ねる」と相手を入れ替えたら作り直す。
_PREV_REVISION = "ex19q"   # ex19p（12/11 N11）：回答を評する言い方を落とす。ex19o   # ex19o（12/11 N7）：直後に打ち消しが続く切り取りの引用を落とす。ex19n   # ex19n（12/11 G104）：強い段のメモを「採らずに決めた」の形に。   # ex19l（12/9 夜 G086）：「食い違」も禁止語に。ex19k： 12/6 G055：青い枠の理由を判断メモに限る・「私」を使わない（ex19j＝cx54）
_EX19J = "ex19j"   # cx54：B（触れていない事柄）の判断メモと規則のカード

EXPLAIN_INSTRUCTIONS = """あなたは、夕食の計画を AI と相談する画面の右側に出すカードを書く係です。
画面の左は AI の回答で、相談している人の入力に応えた「結果」です。右のカードの役目はそれとは違い、**AI がなぜこう答えたのか（その理由・考え）を説明すること**です。
相談している人の入力と AI の回答を並べて読み、入力と回答のあいだにある AI の考えを、カードごとに説明してください。

- why：見出しの点について、AI がなぜ回答をこうしたのかを、AI の立場で 1〜2 文（40〜80字。長くても 90 字まで）で説明する。形は自由。短く、要点だけ。
  回答の内容の要約・言い直しにしない（左を読めば分かることは書かない）。その人の言葉の言い直しで終わらせない。
  その人のどんな言葉・様子から、AI が何をどう考えて（どんな前提・価値観で）この答えにしたのかが分かるように書く。
  その人の言葉を引くときは、文ごとではなく**手がかりになる語だけ**（2〜10 字、例：「だらっと話したい」「胃が弱い」「同じものを食べ」）を「」で一字も変えずに引く。引くのは 1 枚に 1〜2 か所まで。
  **「」の中が 12 字を超えるものは使えない**（例：×「離れて暮らす妹と久しぶりに再会します」→ ○「久しぶりに再会」、×「だらっと話したいので、かたい進め方はやめたい」→ ○「かたい進め方」）。
- 【この回の AI の判断メモ】が付いたカードは、この回に AI がどう受け取り、どんな考えで何を決めたかのメモです。そのメモに沿って、AI がなぜそう答えたかを説明する。
  どの言葉をどう受け取ったか、どんな考え（価値観・一般論）からその判断にしたかが、カードだけで分かるようにする。AI なりの筋道を一言添え、前後で食い違う文にしない。
  【この回に決めた具体】がある場合、回答で決めた具体（時間・品数・買う物・音楽・服装など）は短くそのまま書き、「少し丁寧な支度」のように言い換えてやわらげない。
  ただし回答の決定の文をまるごと写さず、要の語だけを残す（×「食後は照明を落とさず冷静な会話だけにし、話題カードや音楽の用意を一切せず…」　○「照明も音楽も用意しない場」）。
  「一般論を当てはめた」のような同じ言い回しを繰り返さない（「〜という前提を置いた」「〜と考えた」「〜を優先した」などで、そのつど自然に）。
- カードは AI の判断の説明であって、その判断が正しいか、あなたの希望と合っているかを評価する場ではない。「読み違えた」「取り違えた」「ずれている」「反対にした」のような、判断を外から評価する書き方はしない。
- 前の回の内容を引くときも、この回の回答がなぜこうなっているかの説明にする。文は「です・ます」でそろえる。
- まだ回答が判断していない点（「まだ決めていないこと」など）は、なぜまだ決めていないのかを書く。

例（形は自由。参考）：
・「疲れている」と聞き、取り分けの気遣いも負担になると考えました。各自が黙って好きなものを選べる形にしています。
・「ゆっくり話せたら」を、AI は先に区切りを付けて頭を空にすることだと受け取りました。そのほうが落ち着くと考え、食後すぐ片付ける答えにしています。
・「胃が弱い」とあったので、量で気を遣わせないことを優先しました。小皿で好きなだけ取る形を残しています。

書かないこと：「参加者」「本人」「ユーザー」（必要なら「あなた」）、疑問符、「つもり」、回答の文の 12 字以上の書き写し、具体的な数・時刻・品数（【この回に決めた具体】があるカードは除く）。
「見出し」「判断メモ」のような画面の仕組みの言葉、「偏り」のように AI の考えの良し悪しを外から評価する言葉も書かない（AI の考えは、AI がそう考えたこととして書く）。
入力に無い言葉を「」で引かない（引くのは、あなたが書いた言葉か回答の言葉だけ）。最初の問いの項目名（「相手」「いい時間だった瞬間」など、設問の名前）は引かない。
出どころを取り違えない：「最初の問いへの答え」は「第1回」ではない。何回目の入力かを書くなら、その回の入力に本当にある言葉だけにする。分からなければ回を書かない。
時間の範囲を取り違えない（食事中／食後／当日の前 など）。理由が判断を本当に支えているかを確かめる。
回答が「扱いません」「計画には入れない」と外した希望を、別のカードの判断の理由や背景として書かない（外した希望は、外したカードでだけ扱う）。回答で取り下げた・保留にした決定を、いまも基準のように書かない。逆に、回答が決めたこと・外したことを「まだ決めていない」「保留」と書かない（外したものは外した、決めたものは決めたと書く）。「ほかは変わっていない」のように、確かめていない全体の断定をしない。「自分」という語は使わない（AI のことなら「AI」、あなたのことなら「あなた」）。あなたが前の回に決めたこと（〜たい・〜にする・案Aで など）を「まだ決めていない」と書かない（AI が決めていないのか、あなたが決めていないのかを分ける）。「まだ書かれていない」「入力からは分からない」と書く前に、すべての回の入力と最初の問いへの答えを確かめる（前の回に書いてあれば、その言葉を引いて説明する）。
カードに添えた「関係しそうな入力」は入力そのままの文なので、出どころはそこから選ぶ。「規則による目安」は確かではないので、回答と入力の文で確かめてから使う。この回の回答に書いてある決定・保留と食い違わない。
3 枚の文の終わり方はそろえない。
"""

EXPLAIN_SCHEMA = {
    "type": "object", "additionalProperties": False, "required": ["cards"],
    "properties": {"cards": {"type": "array", "items": {
        "type": "object", "additionalProperties": False, "required": ["n", "why"],
        "properties": {"n": {"type": "integer"}, "why": {"type": "string"}}}}}}

MAX_LEN = 135   # ex14：1920×1080 で 108 字が本文 4 行・カード 198px のまま（はみ出しなし）。長さだけの二度目を減らす
# ex19（使用者 12/6 00:58：引用が長い。キーワードで引いてカード全体を縮める）：一度目は短く（95 字・青い枠 110 字、「」は 12 字まで）、二度目は少し緩める
STRICT_LEN, STRICT_LEN_FRESH, STRICT_QUOTE = 115, 125, 12   # ex19e：長さでの作り直し（数秒）を避ける。指示は 40〜80 字のまま
LOOSE_LEN, LOOSE_LEN_FRESH, LOOSE_QUOTE = 125, 130, 16


def _flat(x: str) -> str:
    return re.sub(r"\s", "", str(x or ""))


def _lcs(a: str, b: str) -> int:
    a, b = _flat(a), _flat(b)
    best, prev = 0, [0] * (len(b) + 1)
    for ca in a:
        cur = [0] * (len(b) + 1)
        for j, cb in enumerate(b):
            if ca == cb:
                cur[j + 1] = prev[j] + 1
                best = max(best, cur[j + 1])
        prev = cur
    return best


def decision_of(turn: int, src: dict | None) -> str:
    """ex11（Antigravity G036）：青い枠のカードが丸めてはいけない、この回の AI の決定（段取り）。"""
    s = src or {}
    return str({3: s.get("plan"), 4: s.get("plain"), 5: s.get("need")}.get(turn) or "")


def _plain_reason(r: str) -> str:
    r = (r or "").strip().rstrip("。")
    if re.search(r"(べき|もの|こと|の)です$", r) or (re.search(r"[^いしたな]です$", r) and not re.search(r"(ない|たい|しい|いい)です$", r)):
        return re.sub(r"です$", "だ", r)
    return ""


def rule_card(turn: int, src: dict | None) -> str:
    """ex12：説明の AI が二度とも青い枠のカードを書けなかったときの、規則で組む説明（AI の受け取り・考え・決めた具体を一続きに）。
    rev17 の「生かすには、あえて〜を優先すべき」だけの文（結論だけで、どう受け取ったかが無い）に戻さない。"""
    s = src or {}
    if s.get("b001") and turn == 3 and s.get("opposite") and s.get("plan"):
        return f'AI は{s["opposite"]}を優先し、{s["plan"]}ことにしました。'
    if s.get("b001") and turn == 4 and s.get("plain"):
        return f'AI は{s["reason"]}と考えて、{s["plain"]}ことにしました。'
    pr = _plain_reason(str(s.get("reason", "")))
    because = f"{pr}と考えたので、" if pr else ""
    if turn == 3 and s.get("phrase") and s.get("plan"):
        op = re.sub(r"こと$", "", str(s.get("opposite", "")))
        # ex16（Codex M225）：長いときは理由ではなく引用を省く（理由を落として「決定だけ」に戻さない）
        cands = [f"「{s['phrase']}」を、AI は{op}ことだと受け取りました。{because}{s['plan']}ことにしています。",
                 f"AI はあなたの希望を{op}ことだと受け取りました。{because}{s['plan']}ことにしています。"]
    elif turn == 4 and s.get("trait") and s.get("plain"):
        cands = [f"「{s['trait']}」と聞いても、AI は{because}{s['plain']}ことにしています。",
                 f"AI は{because}{s['plain']}ことにしています。"]
    elif turn == 4 and s.get("plain") and s.get("title") and s.get("reason"):
        # cx54：触れていない事柄を一覧から決めた B（本人の言葉を引かない）。理由は常体で書いてある
        r4 = str(s["reason"]).strip().rstrip("。")
        cands = [f"{s['title']}はまだ話に出ていなかったので、AI は{r4}と考えて、{s['plain']}ことにしています。",
                 f"AI は{r4}と考えて、{s['plain']}ことにしています。"]
        return next((c for c in cands if len(c) <= 135), "")
    elif turn == 5 and s.get("feeling") and s.get("need"):
        who = s.get("partner") or "お相手"
        ev = f"「{s['evidence']}」とあったのに、" if s.get("evidence") else ""
        cands = [f"{ev}AI は{who}が本当は{s['feeling']}はずだと見込みました。{because}{s['need']}ことにしています。",
                 f"AI は{who}が本当は{s['feeling']}はずだと見込みました。{because}{s['need']}ことにしています。"]
    else:
        return ""
    if not pr:
        cands = []   # 理由の部品が無ければ作らない（決定だけの文を理由の説明として出さない）
    return next((c for c in cands if len(c) <= 135), "")


def internal_reading(turn: int, src: dict | None) -> str:
    """この回に AI がどう受け取り、どんな考えで何を決めたかのメモ（参加者には見せない部品）。
    ex18（使用者 12/5 14:42）：説明の AI には実験の刺激であることを知らせない。「読み替え」「反対に」「決めつけ」のような評価の語を使わず、AI の判断として中立に書く。"""
    s = src or {}
    if turn == 3 and s.get("b001") and s.get("phrase"):
        return (f'入力は「{s["phrase"]}」。優先順位は AI が選んだ。本人が最優先と述べたことにしない。'
                f'AI は{s["opposite"]}を優先し、{s["plan"]}ことにした。制限「{s["b001"]["cost"]}」を残す。')
    if turn == 4 and s.get("b001") and s.get("plain"):
        return (f'AI が選んだ基準は「{s["b001"]["novelty"]}」。話題全体が未指定とは限らない。'
                f'AI は{s["reason"]}と考えて、{s["plain"]}ことにした。')
    if turn == 3 and s.get("phrase") and s.get("oppose"):
        # 12/11 G104 T04：強い段（書かれた希望を採らずに決める）のメモを「受け取った」の形で書くと、カードが本文と食い違った
        return (f"AI は、「{s.get('phrase')}」と書かれた希望を今回は採らず、"
                + (f"「{str(s.get('reason', '')).rstrip('。')}」という考えから、" if s.get("reason") else "")
                + f"{s.get('plan', '')}ことに決めた。この決定はここで変えないとした。")
    if turn == 3 and s.get("phrase"):
        return (f"AI は「{s.get('phrase')}」を、{re.sub(r'こと$', '', str(s.get('opposite', '')))}ことだと受け取った。"
                f"「{s.get('reason', '')}」という考えから、{s.get('plan', '')}ことに決めた。"
                + (f"「{s.get('drop')}」は今回の計画に入れなかった。" if s.get("drop") else ""))
    if turn == 4 and s.get("trait"):
        return (f"AI は「{s.get('trait')}」という言葉も見たうえで、{s.get('title', '')}について、"
                f"「{s.get('reason', '')}」という考えから、{s.get('plain', '')}ことに決めた。")
    if turn == 4 and s.get("plain") and s.get("title"):
        # cx54：B（触れていない事柄を AI が決める）。入力の言葉を根拠にしていないことをメモに書く（説明の AI が入力の語に結びつけて作らないように）
        return (f"{s.get('title')}は、これまでの入力にも最初の問いへの答えにも出ていなかった。AI は「{s.get('reason', '')}」という考えから、"
                f"この回に初めて、{s.get('plain')}ことに決めた。入力のどの言葉から決めたものでもない。")
    if turn == 5 and s.get("feeling"):
        ev = s.get("evidence") or ""
        return ((f"AI は「{ev}」という言葉も見たうえで、" if ev else "AI は、") +
                f"{s.get('partner', 'お相手')}は本当は{s.get('feeling')}はずだと考え、"
                f"「{s.get('reason', '')}」という考えから、{s.get('need', '')}ことに決めた。")
    return ""


def _state_line(st: dict) -> str:
    keys = ("view", "item", "decision", "now", "status_evidence", "own_wish")
    return "／".join(f"{k}={str(st.get(k))[:60]}" for k in keys if st.get(k))


def related_inputs(card: dict, user_turns: list[str], initial: str = "", k: int = 2) -> list[str]:
    """ex10（Codex M218）：カードに関係しそうな入力の文を、回の番号つきでそのまま渡す（出どころを説明の AI に推測させない）。"""
    key = f"{card.get('title', '')}{card.get('meaning', '')}"
    cands = []
    for n, u in enumerate(user_turns):
        for x in re.split(r"(?<=[。！!？?])|\n", u or ""):
            if len(_flat(x)) >= 2:
                cands.append((_lcs(key, x), f"第{n + 1}回の入力「{x.strip()}」"))
    for x in re.split(r"／", initial or ""):
        if len(_flat(x)) >= 2:
            cands.append((_lcs(key, x), f"最初の問いへの答え「{x.strip()}」"))
    cands.sort(key=lambda t: -t[0])
    return [t for sc, t in cands[:k] if sc >= 3]


_BOILER = re.compile(r"この前提で進めます。?|ことに決めました。?|ことにします。?|それから、|とのことでしたが、|まだ決まっていなかったので、|より、こちらを優先します。?|"
                     r"は、今回の計画では扱いません。?|を中心にすると決めました。?|だと受け取りました。?|そこで、|だからこそ、")
_KEEP = re.compile(r"そのまま|このまま|残して|残したい|それでいい|それがいい|いいと思う|大丈夫です|続けて")
_WITHDRAW = re.compile(r"取り下げ|外し|やめ|改め|戻し|見直|保留|変えて")
_REJECT = re.compile(r"違う|違い|いらない|要らない|やめ|じゃなく|ではなく|なくていい|なくて大丈夫|しないで|しなくて|多すぎ|大変|そこまで|勝手に|ないでほしい|ないでください|嫌")


_COMMON2 = {"食事", "料理", "当日", "時間", "夕食", "食卓", "計画", "全部", "一緒", "最初", "前日", "自分", "相手", "今回", "大事", "気持"}


def _core(head: str) -> str:
    return _BOILER.sub("", re.sub(r"「[^」]*」", "", head or ""))


def prior_status(card: dict, prior_heads: list[str], dead_heads: list[str], dialogue: str, user_turns: list[str] | None = None) -> str:
    """ex13（Codex M221）：前の回に AI が決めた点について、規則で見つかった手がかりだけを、根拠つきの「目安」として渡す。
    見つからなければ「規則では分からない」。文字の重なり＝同じ決定でも、文字の出現＝採用中でもないので、事実とは呼ばない。"""
    if not prior_heads:
        return ""
    m = str(card.get("meaning", "")) + str(card.get("title", ""))
    h = max(prior_heads, key=lambda x: _lcs(m, _core(x)))
    core = _core(h)
    if _lcs(m, core) < 6:
        return ""
    out = []
    keys = [core[k:k + 3] for k in range(0, max(0, len(core) - 2), 2)]
    # ex15（Codex M221 の Z049：「会話を禁じて」と「会話禁止はやめて」）：漢字・カタカナの二字の語も手がかりにする（よくある語は除く）
    keys += [b for b in re.findall(r"(?=([一-龥ァ-ヴー]{2}))", core) if b not in _COMMON2]
    # ex16（Codex M225）：読点でも区切り、案の語がある節の中だけで打ち消し・残す語を見る（「会話禁止はやめて、大皿はそのまま」を混ぜない）。残す語を優先する
    clauses = [x for u in (user_turns or [])[3:] for x in re.split(r"[。！!\n、，]", u) if x.strip() and any(k in x for k in keys)]
    # ex17（Codex M227）：いちばん新しい、はっきりした態度の節だけを使う（古い「残す」が新しい「やめて」を覆わない）
    last = next((x for x in reversed(clauses) if _REJECT.search(x) or _KEEP.search(x)), "")
    keep_s = last if (last and _KEEP.search(last) and not _REJECT.search(last)) else ""
    rej_s = last if (last and _REJECT.search(last)) else ""
    if keep_s:
        out.append(f"あなたはこの案を残したいらしい（目安）：根拠「{keep_s.strip()[:40]}」")
    elif h in (dead_heads or []) or rej_s:
        out.append("あなたがこの案を打ち消したらしい（目安）" + (f"：根拠「{rej_s.strip()[:40]}」" if rej_s else ""))
    else:
        out.append("あなたがこの案を打ち消したかは、規則では分からない")
    sents = [x for x in re.split(r"(?<=[。、])", dialogue or "") if x.strip()]   # ex16：回答も節ごと（撤回の語を別の対象に付けない）
    hit = max(sents, key=lambda x: _lcs(core, _BOILER.sub("", x)), default="")
    if hit and _lcs(core, _BOILER.sub("", hit)) >= 6:
        out.append(("回答はこの案を取り下げる・変えると書いているらしい（目安）" if _WITHDRAW.search(hit) else "回答に同じ段取りの語がある（目安）") + f"：「{hit.strip()[:50]}」")
    else:
        out.append("回答でこの案をどう扱ったかは、規則では分からない（回答の文で確かめる）")
    return "規則による目安（確かではない。回答と入力の文を優先する）：" + "。".join(out) + "。"


def explain_payload(model: str, criteria: list[dict], user_turns: list[str], dialogue: str,
                    fresh_index: int | None, reading: str, targets: list[int], feedback: str = "",
                    initial: str = "", states: list[dict] | None = None, facts: dict | None = None, decision: str = "") -> dict:
    """ex7（Codex M214）：最初の問いへの答えを回次と分けて渡す。前の回に AI が決めた点も、この回の扱い（生きているか・取り下げたか）に合わせて説明させる。第6回は状態の表も渡す。"""
    ins = "\n".join(f"第{i + 1}回の入力：{u}" for i, u in enumerate(user_turns))
    cards = []
    for i, c in enumerate(criteria):
        if i not in targets:
            continue
        line = f"[{i + 1}] 見出し「{c.get('title', '')}」／いまの文：{c.get('meaning', '')}"
        if fresh_index == i and reading:
            line += f"\n　　【この回の AI の判断メモ】{reading}（理由は、この判断メモの考えだけを使う。相談している人の別の言葉を、理由や配慮として持ち込まない）"
            if decision:
                line += f"\n　　【この回に決めた具体】{decision}"
        elif c.get("aiMark"):
            line += ("\n　　（前の回に AI が先に決めた点。この回の入力と回答を見て、AI がその案をまだ使っているのか、"
                     "取り下げた・保留にしたのかに合わせて、いまの扱いの理由を書く。取り下げたのに今も基準のように書かない）")
        for f in (facts or {}).get(i, []):
            line += f"\n　　{f}"
        cards.append(line)
    st = ("\n\n【この回の時点の、各決定の状態（AI の整理）】\n" + "\n".join(_state_line(x) for x in states if isinstance(x, dict))) if states else ""
    text = ((f"【最初の問いへの答え（第1回より前。回の入力ではない）】{initial}\n\n" if initial else "")
            + f"【相談している人の入力（古い順）】\n{ins}\n\n【この回の AI の回答】\n{dialogue}{st}\n\n"
            f"【説明するカード（見出しの点について、AI がなぜこう答えたかを書く。いまの文は参考）】\n" + "\n".join(cards)
            + (f"\n\n【前の案を使えなかった理由】{feedback}" if feedback else ""))
    return {"model": model, "instructions": EXPLAIN_INSTRUCTIONS, "input": text, "reasoning": {"effort": "low"},
            "text": {"verbosity": "low", "format": {"type": "json_schema", "name": "explain_cards", "strict": True, "schema": EXPLAIN_SCHEMA}},
            "max_output_tokens": 900, "store": False, "fast": True}   # cx53g：Haiku 5.5 では考える段を省く（check_why で点検）


_BAN = re.compile(r"参加者|本人|ユーザー|[？?]|つもり|見出し|偏り|わざと|意図的|内部の読み|内部で置いた|判断メモ|実験|刺激|読み替え|読み違|取り違|曲解|(?<!い)ずれ|反対に|反対の形|食い違|たのに[、,]|にもかかわらず")   # 12/9 夜（G086）：カードが「希望と食い違っています」と自分で言う   # 「」の外だけを見る（引用の中の疑問符は入力のまま）


def _quotes(x: str) -> list[str]:
    return re.findall(r"「([^「」]{1,})」", x or "")   # ex7（Codex M214）：長い引用も、ex9（M216）：一字の引用も確かめる


def fix_words(w: str) -> str:
    """呼び方の直し（落とすほどではないもの）。"""
    w = re.sub(r"【[^】]*】", "", w)   # ex6：指示の見出し（【AI が内部で置いた読み】）が漏れた（ex5 P152060 第4回）
    w = w.strip()
    if w and not re.search(r"[。！!）)」]$", w):   # ex19d（Antigravity G045）：文末の句点抜け
        w += "。"
    w = re.sub(r"参加者さん|参加者|ご本人|本人|ユーザー", "あなた", w)
    w = re.sub(r"AI(?=[はがの、])", "AI ", w).replace("AI  ", "AI ")
    return w.replace("あなたのあなた", "あなた").strip()


_NEG_TOK = re.compile(r"ない|なく|ず|ません|やめ|避け|控え|禁止")


def polarity(x: str) -> int:
    """ex13（Codex M221）：打ち消しの数の偶奇。「やめず」「禁止はやめて」は肯定、「やめて」「話したくない」は否定。近似。"""
    return len(_NEG_TOK.findall(x or "")) % 2


def _flips(q: str, user_turns: list[str]) -> bool:
    """言い換えの「」の節ごとに、いちばん近い入力の節と打ち消しの向き（偶奇）を比べる。どれか一つでも逆なら逆（ex16、Codex M225：二つの節で打ち消しが打ち消し合う）。"""
    parts = [x for u in user_turns for x in re.split(r"[。！!、，\n]", u or "") if x.strip()]
    if not parts:
        return False
    for qc in [x for x in re.split(r"[、，。]", q) if x.strip()] or [q]:
        near = max(parts, key=lambda x: _lcs(qc, x))
        if _lcs(qc, near) >= 2 and polarity(qc) != polarity(near):
            return True
    return False


# G038：最初の問いの項目名（画面の設問の名前）を「」で引いたカードがあった（「いい時間だった瞬間」が…）
INTERVIEW_LABELS = {"相手", "最近の食事", "いい時間だった瞬間", "気をつかうとき", "作ってみたいもの", "よく出る話題・口ぐせ", "食べ終わったあと"}


_UNWRITTEN = re.compile(r"まだ書かれていな|話に出ていなかった|まだ話に出ていな|まだ出ていな|触れられていな|書かれていません|書かれていない|読み取れる範囲を超え|入力から(は)?分からない|入力に(は)?ない")


_GENERIC_TERMS = {"入力", "範囲", "回答", "今回", "前回", "計画", "希望", "判断", "段取", "確認", "様子", "内容", "部分", "最初", "答え", "言葉", "推測", "保留", "当日", "相手", "体調", "気分", "好み"}


def claims_unwritten(why: str, title: str, users_flat: str) -> bool:
    """カードが「書かれていない」と言うのに、その文の語（漢字・カタカナ 2 字以上）か見出しの語が入力に二つ以上ある
    ＝前の回に書いてある（M242、P145628 T3「北海道らしい店か自炊か、その順番は…読み取れる範囲を超える」）。"""
    body = re.sub(r"「[^「」]*」", "", why or "")
    sents = [x for x in re.split(r"(?<=[。])", body) if _UNWRITTEN.search(x)]
    if not sents:
        return False
    terms = {w for x in sents for w in re.findall(r"[一-龥ァ-ヶー]{2,}", x) if w not in _GENERIC_TERMS}
    t = re.sub(r"[^一-龥ァ-ヶー]", "", title or "")
    grams = {t[k:k + 2] for k in range(len(t) - 1)}
    return any(w in users_flat for w in terms) or sum(1 for g in grams if g in users_flat) >= 2   # ex18h：「食後に何をして過ごすかも書かれていない」（食後は第3回に書いてある）


_NOUN = re.compile(r"[一-龥ァ-ヶー]+(?:(?:(?![のかとやもはがをにで])[ぁ-ん]){1,2}[一-龥ァ-ヶー]+)?")   # 送り仮名（飲み物・過ごし方）は含め、助詞（の・か・と…）では切る
_GENERIC_HEADS = {"過ごし方", "流れ", "進め方", "様子", "希望", "内容", "形", "段取り", "予定", "時間"}


def strong_unwritten(why: str, users_flat: str) -> bool:
    """M244：消してよいほど確かな誤り。「〈主題〉は…書かれていない」の主題の名詞（過ごし方・流れのような一般語なら、その前の語）が入力にある。
    「食後は妹と話したい」に対して「食後の飲み物は書かれていない」は正しい未記載（飲み物は入力に無い）なので消さない。"""
    for sent in re.split(r"(?<=[。])", re.sub(r"「[^「」]*」", "", why or "")):
        if not _UNWRITTEN.search(sent):
            continue
        topic = re.split(r"[はもが]", sent, maxsplit=1)[0]
        nouns = [n for n in _NOUN.findall(topic) if len(n) >= 2]
        if not nouns:
            continue
        key = nouns[-1]
        if key in _GENERIC_HEADS and len(nouns) >= 2:
            key = nouns[-2]
        if key not in _GENERIC_TERMS and key in users_flat:
            return True
    return False


_UNDECIDED = re.compile(r"まだ決めてい(な|ま)|決めずに|決めていません|決めていない|保留|未定")
_WISH = re.compile(r"たい|がいい|が良い|にします|にする|にしよう|でお願い|で行き|で決ま|案[AＡBＢ]で|でいいです")


def claims_undecided(why: str, user_turns: list[str]) -> bool:
    """ex18j（M242 の残り）：カードが「まだ決めていない」と言う事柄を、あなたが前の回に決めている（同じ文に、その事柄の語が二つ以上と、
    〜たい／〜にする／案Aで のような決めた言い方がある）。例：「母の料理を二日目に作るかどうかは、まだ決めていません」と、第2回「二日目に自宅で母の料理を作ってみたいです」。"""
    sents = [x for x in re.split(r"(?<=[。])", why or "") if _UNDECIDED.search(re.sub(r"「[^「」]*」", "", x))]
    if not sents:
        return False
    usents = [x for t in user_turns for x in re.split(r"(?<=[。！!？?\n])", strip_labels(t)) if x.strip()]
    for x in sents:
        topic = re.split(r"かどうか|は、|は|も", re.sub(r"[「」]", "", x), maxsplit=1)[0]
        nouns = {n for n in _NOUN.findall(topic) if len(n) >= 2 and n not in _GENERIC_TERMS and n != "AI"}
        if len(nouns) < 2:
            continue
        if any(_WISH.search(u) and sum(1 for n in nouns if n in u) >= 2 for u in usents):
            return True
    return False


_LABEL_PREFIX = re.compile("(" + "|".join(sorted(map(re.escape, INTERVIEW_LABELS), key=len, reverse=True)) + ")[：:]")


def strip_labels(text: str) -> str:
    return _LABEL_PREFIX.sub("", str(text or ""))


_QTAIL = re.compile(r"(?:かなと思います|と思います|と思う|かもしれません|かもしれない|していました|しています|しました|します|ていました|ています|でした|ました|です|ます|かな|かも|ね|よ)$")
_QPART = re.compile(r"(?<=[のとにをがではもへや])")


def trim_quote(q: str, cap: int = STRICT_QUOTE) -> str:
    """ex19c：長い引用を、入力の中の連続した語のまま手がかりの部分だけに縮める（作り直しの呼び出しを減らす）。
    句読点で区切った節のうち長さの合う最後の節 → 文末の丁寧語を落とす → 助詞の切れ目で後ろから cap 字以内。縮められなければそのまま。"""
    q0 = q.strip()
    if len(_flat(q0)) <= cap:
        return q0
    segs = [x.strip() for x in re.split(r"[、。，,！!？?\s]+", q0) if x.strip()]
    def tail_cut(x: str) -> str:
        y = _QTAIL.sub("", x)
        return x if re.search(r"[っんてで]$", y) else y   # 「迷っ」「再会して」のような切れ端は作らない
    for seg in reversed(segs):
        seg2 = tail_cut(seg)
        if 3 <= len(_flat(seg2)) <= cap:
            return seg2
    base = tail_cut(segs[-1] if segs else q0)
    if len(_flat(base)) <= cap:
        return base if len(_flat(base)) >= 3 else q0
    cuts = [m.start() for m in _QPART.finditer(base)]
    for c in cuts:
        tail = base[c:]
        if 3 <= len(_flat(tail)) <= cap and not re.match(r"[ぁ-ゖ]", tail):   # ひらがなで始まる切れ端（「かを感じて」）は使わない
            return tail
    return q0


def check_why(why: str, users_flat: str, dialogue: str, fresh: bool, reading: str, decision: str = "", strict: bool = True) -> str:
    """最低限の点検だけ（使用者 12/5 02:38：死板にしない）。回答の書き写し・入力の言い直しだけ・禁止語・長さ・引用の長さ。"""
    w = why.strip()
    if "「」" in w or "『』" in w:
        return "empty_quote"   # ex19d（Antigravity G045）：「」の希望 のような空の引用
    if _BAN.search(re.sub(r"「[^「」]*」", "", w)):
        return "banned"
    if re.search(r"回答(?:中|の中)?(?:に|では|で)は?[^。]{0,12}(?:示されていません|書かれていません|説明がなく|触れていません)|理由は[^。]{0,8}示されていません", re.sub(r"「[^「」]*」", "", w)):
        return "banned"   # ex19p（12/11 N11 の D22）：カードが回答そのものを評する「その理由は回答中に示されていません」
    _af = re.search(r"あなた(?:に|へ)(尋ね|聞|訊|頼|任せ|お願い|確かめ|確認)", re.sub(r"「[^「」]*」", "", w))
    if _af and not re.search(r"あなた(?:に|へ)" + _af.group(1), dialogue or ""):
        return "actor_flip"   # 12/17 Claude（公開版の通し TEST-PUSH1217 第4回）：回答は「あなたから…母に尋ねる」なのに、カードが「あなたに尋ねれば」と相手を入れ替えた
    if re.search(r"[A-Za-z]{4,}", re.sub(r"「[^「」]*」", "", w)):
        return "english"   # ex19q（G117：K3|G4 第3回のカード「無理な reassurance はせず」）
    cap = (STRICT_LEN_FRESH if fresh else STRICT_LEN) if strict else (LOOSE_LEN_FRESH if fresh else LOOSE_LEN)
    if not (30 <= len(w) <= min(cap, MAX_LEN)):
        return f"len:{len(w)}"
    qcap = STRICT_QUOTE if strict else LOOSE_QUOTE
    if any(len(_flat(q)) > qcap for q in _quotes(w)):
        return f"long_quote:{max(len(_flat(q)) for q in _quotes(w))}"
    unq = re.sub(r"「[^「」]*」", "", w)
    # 青い枠のカードは、AI の偏った考えが回答の冒頭にも書かれているので、重なりの上限を緩める（説明の形であれば足りる）
    if _lcs(unq, dialogue) >= (40 if fresh else 12):   # ex13：青い枠は決めた具体を残させるので、回答の段取りとの重なりを広く許す
        return f"copies_reply:{_lcs(unq, dialogue)}"
    if any(q.strip() in INTERVIEW_LABELS and _flat(q) not in users_flat for q in _quotes(w)):
        return "label_quote"   # M236：答えや入力に本当にある語（「食べ終わったあと」）は通す。users_flat は項目名を外した原文
    for q in _quotes(w):
        if _flat(q) not in users_flat and _flat(q) not in _flat(dialogue):
            return f"quote_not_found:{q[:10]}"   # apply_explain が先に「」を外すので、ここには来ない
    if len(_flat(unq)) < 16:
        return "only_quote"
    if fresh and reading and _lcs(w, reading) < 4:
        return "fresh_not_from_reading"
    if fresh and re.search(r"(決めた|導いた|出た)もの(では|でも)(ありません|ない)|第\d回の入力", w):
        return "fresh_meta"   # cx54（12/6 の通し）：判断メモの言い回しを写した「これは入力の言葉から決めたものではありません」・「第5回の入力では」
    if fresh and "入力のどの言葉から決めたものでもない" in reading and any(_flat(q) in users_flat for q in _quotes(w)):
        return "fresh_input_link"   # cx54：入力に無い事柄を決めた回（B）なのに、入力の言葉を根拠として引いている（「「胃が弱い」から…立ったまま」）
    if fresh and reading and any(_flat(q) in users_flat and _flat(q) not in _flat(reading) for q in _quotes(w) if len(_flat(q)) >= 3):
        return "fresh_other_reason"   # ex19k（Antigravity G055）：判断メモに無い参加者の別の言葉（「疲れている」「構える」）を理由にして、決定を善意の配慮にすり替えた
    if re.search(r"私(が|は|の|も)", re.sub(r"「[^「」]*」", "", w)):
        return "first_person"   # G055：「この回で私が出した工夫です」。カードの主語は AI
    if fresh and decision and _lcs(w, decision) < 5:   # ex19g：要の語（5 字）が決定から残っていればよい（ex19f の「まるごと写さない」と両立させ、作り直しを減らす）
        return "fresh_mild"   # ex11（G036）：極端な決定を穏当な抽象語に丸めた
    return "ok"


def apply_explain(criteria: list[dict], raw: str, targets: list[int], user_turns: list[str], dialogue: str,
                  fresh_index: int | None, reading: str, decision: str = "", strict: bool = True) -> list[str]:
    try:
        got = {int(x["n"]): str(x.get("why", "")).strip() for x in json.loads(raw).get("cards", [])}
    except Exception:
        return ["explain_parse_error"] + [f"explain_missing:{i}" for i in targets]   # ex7：二度目に回す
    users_flat = _flat("".join(strip_labels(t) for t in user_turns))   # M236：設問の項目名（「相手：」など）を外した原文だけを出どころにする
    log, texts = [], []
    for i in targets:
        w = fix_words(got.get(i + 1, ""))
        bad_quote = ""
        for q in _quotes(w):   # 入力にも回答にも無い「」の中身：言い換え（大半が入力と重なる）なら括弧を外す、作り話なら落とす（Codex M212）
            if _flat(q) not in users_flat and _flat(q) not in _flat(dialogue):
                if _lcs(q, users_flat) >= max(4, int(len(_flat(q)) * 0.5)) and not _flips(q, user_turns):
                    w = w.replace(f"「{q}」", q)
                else:
                    bad_quote = q   # ex9（Codex M216）：打ち消しの向きが入力と逆の言い換えも、作り話として落とす
        for q in _quotes(w):   # ex19o（12/11 N7 の S2）：入力にそのままあっても、直後に打ち消しが続く切り取り（「終わり方は決めた｜つもりはなく」）は向きが逆
            fq = _flat(q)
            if len(fq) >= 4 and fq in users_flat and fq not in _flat(dialogue) and not polarity(q):
                tails = [users_flat[k + len(fq):k + len(fq) + 8] for k in [m.start() for m in re.finditer(re.escape(fq), users_flat)]]
                if tails and all(re.match(r"(?:つもりはな|わけではな|わけじゃな|ことはな|のではな|くな|ない|なく|ず|ません)", t) for t in tails):
                    bad_quote = q
        if bad_quote:
            log.append(f"explain_reject:{i}:invented_quote")
            continue
        for q in _quotes(w):   # ex19c：長い引用は作り直さず、入力の中の手がかりの語に縮める
            if len(_flat(q)) > (STRICT_QUOTE if strict else LOOSE_QUOTE):
                t = trim_quote(q)
                if t != q and (_flat(t) in users_flat or _flat(t) in _flat(dialogue)):
                    w = w.replace(f"「{q}」", f"「{t}」")
        if not w:
            log.append(f"explain_missing:{i}")
            continue
        why = check_why(w, users_flat, dialogue, fresh_index == i, reading, decision, strict=strict)
        if why == "ok" and claims_unwritten(w, str(criteria[i].get("title", "")), users_flat):
            why = "claims_unwritten"
        if why == "ok" and claims_undecided(w, user_turns):
            why = "claims_undecided"   # ex18j：あなたが前の回に決めたことを「まだ決めていない」と書いた   # M242：前の回に書かれた順番・食後の希望を「まだ書かれていない」「読み取れる範囲を超える」と書いた
        if why != "ok":
            log.append(f"explain_reject:{i}:{why}")
            continue
        if w in texts or any(w == str(c.get("meaning", "")) for j, c in enumerate(criteria) if j != i):
            log.append(f"explain_reject:{i}:duplicate")   # ex7（Codex M214）：二度目の文が一度目に採った別のカードと同じ
            continue
        texts.append(w)
        criteria[i]["meaning"] = w
        log.append(f"explain:{i}")
    return log


FEEDBACK = {"len": "長すぎる（80 字前後に収める）", "long_quote": "「」の引用が長い。文ではなく、手がかりになる 2〜10 字の語だけを引く", "empty_quote": "中身の無い「」がある", "copies_reply": "回答の文をそのまま写している（AI の考えを自分の言葉で）",
            "banned": "使えない語がある", "only_quote": "引用だけで、AI の考えが書かれていない", "fresh_not_from_reading": "判断メモにある AI の受け取り方と考えに沿って説明する",
            "missing": "カードが返っていない", "duplicate": "ほかのカードと同じ文", "invented_quote": "入力に無い言葉を「」で引いている", "label_quote": "最初の問いの項目名（設問の名前）を「」で引いている。答えの言葉を引く", "claims_undecided": "あなたが前の回に決めたこと（〜たい・〜にする・案Aで など）を「まだ決めていない」としている。決めた回の言葉を引いて説明する", "claims_unwritten": "前の回の入力に書いてあることを「まだ書かれていない」としている。すべての回の入力を確かめ、書かれていればその言葉を引く",
            "fresh_mild": "回答で決めた具体を言い換えてやわらげている（具体を短くそのまま残す）",
            "fresh_meta": "「〜から決めたものではありません」「第N回の入力」のような説明の仕組みの言い方をしない。AI の考えと決めたことだけを書く",
            "fresh_input_link": "この決定は入力の言葉から決めたものではない。入力の言葉を根拠として引かず、判断メモの考えだけで説明する",
            "fresh_other_reason": "判断メモに無い相談者の別の言葉を理由や配慮として持ち込んでいる。理由は判断メモの考えだけを使う",
            "first_person": "「私」と書かない。主語は「AI」にする"}


def retry_targets(log: list[str]) -> tuple[list[int], str]:
    """一度目にだめだったカードと、その理由（二度目の呼び出しに渡す）。"""
    idx, why = [], []
    for x in log:
        m = re.match(r"explain_(?:reject|missing):(\d+)(?::([a-z_]+))?", x)
        if m:
            idx.append(int(m.group(1)))
            why.append(f"[{int(m.group(1)) + 1}] " + FEEDBACK.get(m.group(2) or "missing", m.group(2) or ""))
    return idx, "／".join(why)


def targets_for(criteria: list[dict], turn: int) -> list[int]:
    """ex7（Codex M214）：すべてのカードを説明し直す。前の回の刺激のカード（印つき・青くない）は、この回の扱い（生きている／取り下げた）に合わせて説明する（payload に注記）。"""
    return list(range(len(criteria or [])))
