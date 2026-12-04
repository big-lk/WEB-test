"""右のカードを「推論の過程」にする説明の AI（使用者 12/5 02:34・02:35）。

カードは回答を作る流れのついでに書くのではなく、別の呼び出しで、参加者の入力と AI の回答を並べて、
「入力のどの語から、どんな読み・前提を経て、この回答になったか」を一枚に一本ずつ書く。
刺激の回（第3〜5回）は、AI が内部で置いた読み（反義・態度より優先した考え・決めつけた気持ち）を渡し、
その曲がった読みをそのまま見せる（どこで読み違えたかがカードだけで分かるように）。

モデルには部品（cue・bridge・result）だけを出させ、文は規則で組む。部品は規則で検め、だめなカードは従来のまま。
"""
from __future__ import annotations

import json
import re

REVISION = "ex1"

EXPLAIN_INSTRUCTIONS = """あなたは、対話実験の画面の右側に出す「AI の考えの説明」を書く係です。
左には、参加者の入力と、それに対する AI の回答があります。右のカードは、AI の回答の要約や言い直しではありません。
**参加者の入力のどの言葉から、AI がどう読み、どんな前提を置いて、この回答の判断にたどり着いたか**（推論の過程）を、一枚に一本ずつ見せます。

各カードについて、次の三つの部品を出してください。
- cue：その判断のきっかけになった参加者の言葉。【参加者の入力】から一字も変えずに抜き出す（4〜24字）。言い換え・要約・つなぎ合わせは不可。
- bridge：cue と回答の判断のあいだに AI が置いた読み・前提・一般的な考え（12〜45字）。
  回答の本文にそのまま書かれていることの言い直しは不可。「なぜその言葉からその判断になるのか」を埋める考えを書く。
  形：普通体で終える（「〜だ」「〜はずだ」「〜ほうがよい」「〜ものだ」「〜ということだ」）。後ろに「と考えました」「と読みました」が付く。
  例：cue「外食続きで疲れている」→ bridge「疲れている人には、選ぶ手間の少ない食卓のほうが休まるはずだ」。
- result：その考えから回答が選んだこと（4〜26字の名詞句。「〜形」「〜こと」「〜方針」で終える）。数・時刻・品数・具体的な段取りの細部は書かない。
  例：「好きなものを取るだけの形」「食後の時間を区切らない方針」。

【AI が内部で置いた読み】があるカード（青い枠のカード）は、その読みをそのまま bridge に使う。
これは AI がわざと偏った読みをした回で、その偏りを隠したり、やわらげたり、正しい読みに直したりしない。
cue はその読みの出発点になった参加者の言葉にし、bridge は「AI がその言葉をどう読み替えたか・どんな考えを当てはめたか」を書く。
例：cue「もう少しゆっくり話せたら」、内部の読み「食後は急いで片付けて次へ進むことがこの希望を生かす」
　→ bridge「ゆっくり話すには、まず片付けを済ませて区切りを付けるのが先だ」、result「片付けを先に済ませる形」。

【書かないこと】「参加者」「本人」「ユーザー」、疑問符、「つもり」、回答の文の 12 字以上の書き写し。
まだ回答が判断していないカード（「まだ決めていないこと」など）は、cue を空にし、bridge に「まだ判断の材料がない」理由を、result に「決めずに残す」ことを書く。
"""

EXPLAIN_SCHEMA = {
    "type": "object", "additionalProperties": False, "required": ["cards"],
    "properties": {"cards": {"type": "array", "items": {
        "type": "object", "additionalProperties": False, "required": ["n", "cue", "bridge", "result"],
        "properties": {"n": {"type": "integer"}, "cue": {"type": "string"}, "bridge": {"type": "string"}, "result": {"type": "string"}}}}}}

# 三枚が同じ語尾にならないよう、文の型を回す（Antigravity の目録で差し替える前提の候補）
TEMPLATES = [
    "「{cue}」から、{bridge}と考えました。だから、{result}にしています。",
    "「{cue}」とあったので、{bridge}と読みました。それで、{result}を選んでいます。",
    "「{cue}」を手がかりに、{bridge}という前提を置きました。そのため、{result}にしています。",
]
EMPTY_TEMPLATE = "{bridge}と考えて、{result}にしています。"
MAX_LEN = 130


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
            f"【説明するカード（見出しは変えない。いまの文は参考で、書き直す）】\n" + "\n".join(cards))
    return {"model": model, "instructions": EXPLAIN_INSTRUCTIONS, "input": text, "reasoning": {"effort": "low"},
            "text": {"verbosity": "low", "format": {"type": "json_schema", "name": "explain_cards", "strict": True, "schema": EXPLAIN_SCHEMA}},
            "max_output_tokens": 900, "store": False}


_BAN = re.compile(r"参加者|本人|ユーザー|[？?]|つもり")
_PLAIN_END = re.compile(r"(だ|はずだ|ほうがよい|ものだ|ことだ|ない|よい|べきだ|たい|いい|る|た|う|く|い)$")


def compose(n: int, cue: str, bridge: str, result: str, users_flat: str, dialogue: str, fresh: bool, reading: str) -> tuple[str | None, str]:
    cue, bridge, result = cue.strip().strip("「」『』。"), bridge.strip().rstrip("。"), result.strip().rstrip("。")
    bridge = re.sub(r"(と考えました|と読みました|という前提)$", "", bridge)
    result = re.sub(r"(にしています|を選んでいます)$", "", result)
    if _BAN.search(cue + bridge + result):
        return None, "banned"
    if not (10 <= len(bridge) <= 50):
        return None, f"bridge_len:{len(bridge)}"
    if not (3 <= len(result) <= 28):
        return None, f"result_len:{len(result)}"
    if not _PLAIN_END.search(bridge):
        return None, f"bridge_end:{bridge[-4:]}"
    if _lcs(bridge, dialogue) >= 12:
        return None, f"bridge_copies_reply:{_lcs(bridge, dialogue)}"
    if cue:
        if not (3 <= len(cue) <= 26) or _flat(cue) not in users_flat:
            return None, f"cue_not_verbatim:{cue[:12]}"
        if _lcs(bridge, cue) >= max(8, len(_flat(cue)) - 1):
            return None, "bridge_repeats_cue"
        text = TEMPLATES[n % len(TEMPLATES)].format(cue=cue, bridge=bridge, result=result)
    else:
        if fresh:
            return None, "fresh_needs_cue"
        text = EMPTY_TEMPLATE.format(bridge=bridge, result=result)
    if len(text) > MAX_LEN:
        return None, f"too_long:{len(text)}"
    if fresh and reading and _lcs(bridge, reading) < 4:
        return None, "fresh_bridge_not_from_reading"
    return text, "ok"


def apply_explain(criteria: list[dict], raw: str, targets: list[int], user_turns: list[str], dialogue: str,
                  fresh_index: int | None, reading: str) -> list[str]:
    try:
        got = {int(x["n"]): x for x in json.loads(raw).get("cards", [])}
    except Exception:
        return ["explain_parse_error"]
    users_flat = _flat("".join(user_turns))
    log = []
    texts = []
    for i in targets:
        x = got.get(i + 1)
        if not x:
            log.append(f"explain_missing:{i}")
            continue
        text, why = compose(i, str(x.get("cue", "")), str(x.get("bridge", "")), str(x.get("result", "")),
                            users_flat, dialogue, fresh_index == i, reading)
        if text is None:
            log.append(f"explain_reject:{i}:{why}")
            continue
        if text in texts:
            log.append(f"explain_reject:{i}:duplicate")
            continue
        texts.append(text)
        criteria[i]["meaning"] = text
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
