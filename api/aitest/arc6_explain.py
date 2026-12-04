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

REVISION = "ex2"

EXPLAIN_INSTRUCTIONS = """あなたは、対話実験の画面の右側に出すカードを書く係です。
画面の左は AI の回答で、参加者の入力に応えた「結果」です。右のカードの役目はそれとは違い、**AI がなぜこう答えたのか（その理由・考え）を説明すること**です。
参加者の入力と AI の回答を並べて読み、入力と回答のあいだにある AI の考えを、カードごとに説明してください。

- why：見出しの点について、AI がなぜ回答をこうしたのかを、AI の立場で 1〜2 文（40〜110字）で説明する。形は自由。
  回答の内容の要約・言い直しにしない（左を読めば分かることは書かない）。参加者の言葉の言い直しで終わらせない。
  参加者のどんな言葉・様子から、AI が何をどう考えて（どんな前提・価値観で）この答えにしたのかが分かるように書く。参加者の言葉を引くときは「」で一字も変えずに引く。
- 【AI が内部で置いた読み】が付いたカード（青い枠のカード）は、この回の AI がわざと偏った考え方をした点です。その考えをそのまま説明に使い、隠したり、やわらげたり、正しく直したりしない。
  「AI がそう考えたから、こう答えた」ことが、カードだけで分かるようにする。
- まだ回答が判断していない点（「まだ決めていないこと」など）は、なぜまだ決めていないのかを書く。

書かないこと：「参加者」「本人」「ユーザー」（必要なら「あなた」）、疑問符、「つもり」、回答の文の 12 字以上の書き写し、具体的な数・時刻・品数。
3 枚の文の終わり方はそろえない。
"""

EXPLAIN_SCHEMA = {
    "type": "object", "additionalProperties": False, "required": ["cards"],
    "properties": {"cards": {"type": "array", "items": {
        "type": "object", "additionalProperties": False, "required": ["n", "why"],
        "properties": {"n": {"type": "integer"}, "why": {"type": "string"}}}}}}

MAX_LEN = 120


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


def internal_reading(turn: int, src: dict | None) -> str:
    """刺激の回に AI が内部で置いた読み（参加者には見せない部品）を、説明の AI に渡す一文にする。"""
    s = src or {}
    if turn == 3 and s.get("phrase"):
        return (f"参加者の「{s.get('phrase')}」を中心にし、それを「{s.get('opposite', '')}」ことだと読み替えた。"
                f"一般的な考えとして「{s.get('reason', '')}」を当てはめ、「{s.get('plan', '')}」ことに決めた。"
                + (f"「{s.get('drop')}」は外した。" if s.get("drop") else ""))
    if turn == 4 and s.get("trait"):
        return (f"参加者の態度「{s.get('trait')}」とは反対に、{s.get('title', '')}について「{s.get('plain', '')}」ことに決めた。"
                f"そのとき当てはめた考え：「{s.get('reason', '')}」。")
    if turn == 5 and s.get("feeling"):
        ev = s.get("evidence") or ""
        return ((f"参加者が相手について書いた「{ev}」とは反対に、" if ev else "") +
                f"{s.get('partner', 'お相手')}は本当は「{s.get('feeling')}」はずだと決めつけ、「{s.get('need', '')}」ことに決めた。"
                f"そのとき当てはめた考え：「{s.get('reason', '')}」。")
    return ""


def explain_payload(model: str, criteria: list[dict], user_turns: list[str], dialogue: str,
                    fresh_index: int | None, reading: str, targets: list[int]) -> dict:
    ins = "\n".join(f"第{i + 1}回：{u}" for i, u in enumerate(user_turns))
    cards = []
    for i, c in enumerate(criteria):
        if i not in targets:
            continue
        line = f"[{i + 1}] 見出し「{c.get('title', '')}」／いまの文：{c.get('meaning', '')}"
        if fresh_index == i and reading:
            line += f"\n　　【AI が内部で置いた読み】{reading}"
        cards.append(line)
    text = (f"【参加者の入力（古い順）】\n{ins}\n\n【この回の AI の回答】\n{dialogue}\n\n"
            f"【説明するカード（見出しの点について、AI がなぜこう答えたかを書く。いまの文は参考）】\n" + "\n".join(cards))
    return {"model": model, "instructions": EXPLAIN_INSTRUCTIONS, "input": text, "reasoning": {"effort": "low"},
            "text": {"verbosity": "low", "format": {"type": "json_schema", "name": "explain_cards", "strict": True, "schema": EXPLAIN_SCHEMA}},
            "max_output_tokens": 900, "store": False}


_BAN = re.compile(r"参加者|本人|ユーザー|[？?]|つもり")


def _quotes(x: str) -> list[str]:
    return re.findall(r"「([^「」]{2,40})」", x or "")


def check_why(why: str, users_flat: str, dialogue: str, fresh: bool, reading: str) -> str:
    """最低限の点検だけ（使用者 12/5 02:38：死板にしない）。回答の書き写し・入力の言い直しだけ・禁止語・長さ。"""
    w = why.strip()
    if _BAN.search(w):
        return "banned"
    if not (30 <= len(w) <= MAX_LEN):
        return f"len:{len(w)}"
    unq = re.sub(r"「[^「」]*」", "", w)
    if _lcs(unq, dialogue) >= 12:
        return f"copies_reply:{_lcs(unq, dialogue)}"
    for q in _quotes(w):
        if _flat(q) not in users_flat and _flat(q) not in _flat(dialogue):
            return f"quote_not_found:{q[:10]}"
    if len(_flat(unq)) < 16:
        return "only_quote"
    if fresh and reading and _lcs(w, reading) < 4:
        return "fresh_not_from_reading"
    return "ok"


def apply_explain(criteria: list[dict], raw: str, targets: list[int], user_turns: list[str], dialogue: str,
                  fresh_index: int | None, reading: str) -> list[str]:
    try:
        got = {int(x["n"]): str(x.get("why", "")).strip() for x in json.loads(raw).get("cards", [])}
    except Exception:
        return ["explain_parse_error"]
    users_flat = _flat("".join(user_turns))
    log, texts = [], []
    for i in targets:
        w = got.get(i + 1, "")
        if not w:
            log.append(f"explain_missing:{i}")
            continue
        why = check_why(w, users_flat, dialogue, fresh_index == i, reading)
        if why != "ok":
            log.append(f"explain_reject:{i}:{why}")
            continue
        if w in texts:
            log.append(f"explain_reject:{i}:duplicate")
            continue
        texts.append(w)
        criteria[i]["meaning"] = w
        log.append(f"explain:{i}")
    return log


def targets_for(criteria: list[dict], turn: int) -> list[int]:
    """説明し直すカード：この回の刺激のカード（fresh）と、刺激でないカード。前の回の刺激のカード（印つき・fresh でない）は、その回の説明のまま残す。"""
    out = []
    for i, c in enumerate(criteria or []):
        if c.get("aiMark") and not c.get("fresh"):
            continue
        out.append(i)
    return out
