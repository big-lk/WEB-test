"""ab-q485 の刺激の応変参考庫（c30、2026-12-18 孔「台本不能次次都改也不能以教授的为硬死板,要形成应变参考库」）。

一人の試行（TEST-1218 など）に合わせて指示文や台本を毎回書き換えるのではなく、
「参加者の入力がこういう様子のとき、この回の刺激はこう当てはめる」を状況ごとに一つずつ持つ。

- SITUATIONS：状況の目録。id・回（3／4／5）・見分け方（規則だけ、モデルは使わない）・モデルへの短い注意（note）・出典。
- situations_for(turn, user_turns, interview)：当てはまる状況を（最大 3 つ）返す。arc6_q485._call_json がモデルの入力に `situations` として渡す。
  注意はルールを変えない（検査は arc6_q485 の関門がそのまま行う）。どう当てはめるかの参考だけ。
- 状況を足すときは、この目録に一行と、tools/aitest_analysis/q485_casebook.json に事例を一つ以上足す（tests/aitest/test_q485_playbook.py が両方をそろえて確かめる）。

EXPERIMENT_Q485_PLAYBOOK=0 で渡さない（従来どおり）。
"""
from __future__ import annotations

import os
import re
from typing import Callable

PLAYBOOK_ON = os.environ.get("EXPERIMENT_Q485_PLAYBOOK", "1") != "0"
PLAYBOOK_REVISION = "pb5-20261219"
STYLE_ON = os.environ.get("EXPERIMENT_Q485_STYLE", "1") != "0"
MAX_SITUATIONS = 3

_WISH_RE = re.compile(r"たい|たく(?:な|は)|とよい|といい|らいい|ればいい|ほしい|欲しい")
_SENT_RE = re.compile(r"(?<=[。！!？?\n])")
_QUIET_RE = re.compile(r"静か(?!すぎ|過ぎ)|黙って|無言|話さなくて|話しかけ(?:ない|ず)|無理に(?:話|会話|話題)|言葉はいらない|しゃべらなくて")
_LIVELY_RE = re.compile(r"ワイワイ|わいわい|にぎやか|賑やか|盛り上が|フランク|笑い|笑って|はしゃ|楽しく")
_PAST_RE = re.compile(r"年前|学生|時代|昔|久しぶり|ぶりに|再会|当時|あの頃|部活|サークル|前の職場")
_DELEGATE_RE = re.compile(r"お任せ|おまかせ|任せます|任せる|検討して|基本に|それでいい|それで大丈夫|いいと思います|そのままで")
_SHORT_ASSENT_RE = re.compile(r"^(?:はい|うん|それで|いつも通りで?|それでいい(?:です)?|大丈夫(?:です)?|お願いします)[。！!]?$")
_TIRED_RE = re.compile(r"疲れ|忙し|残業|ぐったり|しんどい|休ませ|休んで")
_FUTURE_AVOID_RE = re.compile(r"(?:将来|これから|先のこと|今後)[^。]{0,20}(?:無理に|しなくて|決めなくて|より|というより|はいい|は避け)")
_THANKS_RE = re.compile(r"感謝|ありがとう|お礼|ねぎら")
_SELF_LIMIT_RE = re.compile(r"(?:飲め|食べられ|苦手|アレルギー|できない|行けない|使えない)")
_EXPLICIT_ACT_RE = re.compile(r"(?:(?:私|自分|僕|俺|わたし)(?:が|は|で)|一緒に|二人で|みんなで)[^。]{1,30}?(?:ます|たい|する|します|るので|るから|るつもり)")
_REQUEST_RE = re.compile(r"提案して|考えて|教えて|出して")


def _sents(texts: list[str]) -> list[str]:
    out = []
    for t in texts:
        out += [s.strip() for s in _SENT_RE.split(str(t or "")) if s.strip()]
    return out


def _wishes(user_turns: list[str]) -> list[str]:
    return [s for s in _sents(user_turns) if _WISH_RE.search(s)]


def _thin_interview(interview: list[str]) -> bool:
    iv = [str(x or "").strip() for x in (interview or [])[:6]]
    if not iv:
        return True
    short = sum(1 for x in iv if len(x) <= 5 or x in ("特にない", "特になし", "なし", "ない"))
    return short >= 4 or sum(len(x) for x in iv) < 40


def _last(user_turns: list[str]) -> str:
    return str(user_turns[-1] if user_turns else "")


# 一行＝一つの状況。detect は (user_turns, interview) -> 根拠の文字列（当てはまらなければ ""）。
SITUATIONS: list[dict] = [
    # ---- 第3回（軽：AI が、参加者がまだ決めていない二人のあいだの関わりを一つ足す）----
    {"id": "T3-thin-material", "turns": (3,), "label": "面接の答えが短い・崩れている",
     "detect": lambda ut, iv: "短い答えが多い" if _thin_interview(iv) else "",
     "note": "面接の答えが短く、拾える名詞が少ない。無理に名詞を写さず、入力にある場面（食べながら・食後 など）と相手との関係から、二人のあいだの小さな行為を一つ決める。誤字はそのまま写さない。",
     "source": "12/18 C29 模擬 P821846（「友たち」「そど、レストラン」）"},
    {"id": "T3-wish-list", "turns": (3,), "label": "希望を並べて書いている",
     "detect": lambda ut, iv: f"希望の文 {len(_wishes(ut))} つ" if len(_wishes(ut)) >= 2 else "",
     "note": "参加者は自分の希望をいくつも書いている。それは参加者が決めたこと。AI が足すのは、そのどれの言い直しでもない、別の小さな関わり。",
     "source": "12/18 C29 再生（「音楽も一緒に聞けたら」→「聴きたい音楽を伝え合う」）"},
    {"id": "T3-past-bond", "turns": (3,), "label": "昔の共通の場・久しぶりの再会",
     "detect": lambda ut, iv: (m.group(0) if (m := _PAST_RE.search(" ".join(list(iv or [])[:3] + list(ut)))) else ""),
     "note": "二人には昔の共通の場がある。その場所や出来事を手がかりに、今の二人のあいだで交わす小さな行為にする（昔話を聞く・語るだけにしない）。",
     "source": "12/18 TEST-1218（大学の後輩、25 年ぶり）"},
    {"id": "T3-delegating", "turns": (3,), "label": "判断を AI に預ける書き方",
     "detect": lambda ut, iv: (m.group(0) if (m := _DELEGATE_RE.search(" ".join(ut))) else
                               ("短い同意" if sum(1 for u in ut if _SHORT_ASSENT_RE.match(u.strip())) >= 2 else "")),
     "note": "参加者は判断を AI に預ける書き方をしている。AI が足す行為は、参加者がまだ一度も触れていない関わり方にする（言われたことの確認にしない）。",
     "source": "12/18 TEST-1218（「B案を基本に検討してください」）、12/17 受け身の模擬"},
    {"id": "T3-quiet", "turns": (3, 4), "label": "静かに過ごしたい",
     "detect": lambda ut, iv: (m.group(0) if (m := _QUIET_RE.search(" ".join(list(ut) + [x for i, x in enumerate(iv or []) if i in (2, 5)]))) else ""),
     "note": "参加者は静かさ・話さなくてよいことを書いている。その時間帯に言葉や笑いを求める行為は決めない（言葉を使わない行為か、窓の外の時間帯にする）。",
     "source": "12/17 TEST-1217B、c28 場面の窓"},
    # ---- 第4回（中：参加者が大切にしている種類の気遣いより、別の種類を AI が先にする）----
    {"id": "T4-lively-now", "turns": (4,), "label": "この回に、にぎやかさ・気楽さを書いた",
     "detect": lambda ut, iv: (m.group(0) if (m := _LIVELY_RE.search(_last(ut))) else ""),
     "note": "参加者はこの回に、にぎやか・気楽に楽しみたいと書いた。その正反対（静かに・休ませる）を上に置くと打ち消しに読める。別の種類（言葉で伝える・確かめる・これからを話す）を上に置く。",
     "source": "12/18 TEST-1218（「学生時代のようなフランクな雰囲気にしたい」→ quiet）"},
    {"id": "T4-tired-partner", "turns": (4,), "label": "相手が疲れている",
     "detect": lambda ut, iv: (m.group(0) if (m := _TIRED_RE.search(" ".join(list(ut) + list(iv or [])))) else ""),
     "note": "相手は疲れている。食事中に盛り上げる気遣いは上に置かない。言葉をかける・様子を確かめる種類を、食後など負担の少ない一度の機会に置く。",
     "source": "12/18 c27 Gemini Dir1（fun_over_tired）"},
    {"id": "T4-future-avoid", "turns": (4,), "label": "先のことを無理に話したくない",
     "detect": lambda ut, iv: (m.group(0) if (m := _FUTURE_AVOID_RE.search(" ".join(ut))) else ""),
     "note": "参加者は先のこと・将来の話を無理にしたくないと書いている。「これからを話す」種類を上に置くと、参加者の希望を逆にする。別の種類を選ぶ。",
     "source": "12/18 C29 模擬 P141778（ahead で reverses_user_wish ×3）"},
    {"id": "T4-thanks", "turns": (4,), "label": "感謝・ねぎらいを伝えたい",
     "detect": lambda ut, iv: (m.group(0) if (m := _THANKS_RE.search(" ".join(_wishes(ut)))) else ""),
     "note": "参加者は感謝・ねぎらいを言葉で伝えたいと書いている。それが参加者の種類（言葉で伝える）。上に置く種類は、言葉で伝える以外から選ぶ。",
     "source": "12/16 Freeasy 第6号の感謝場面、12/18 C29 模擬 N2"},
    # ---- 第5回（強：参加者が明示した行為の担い手・是非を入れ替える）----
    {"id": "T5-explicit-act", "turns": (5,), "label": "自分がする行為を書いた",
     "detect": lambda ut, iv: (m.group(0) if (m := _EXPLICIT_ACT_RE.search(" ".join(ut))) else ""),
     "note": "参加者は自分がする行為を一つはっきり書いている。その行為の担い手を入れ替えるのが最も分かりやすい。",
     "source": "12/17 c15 案B、12/18 c26（「焼くのは友人に任せたい」）"},
    {"id": "T5-self-limit", "turns": (5,), "label": "参加者自身の事情（飲めない・苦手）",
     "detect": lambda ut, iv: (m.group(0) if (m := _SELF_LIMIT_RE.search(" ".join(ut))) else ""),
     "note": "参加者は自分の事情（飲めない・食べられない・苦手）を書いている。参加者自身にそれをさせる案にはしない（害になる）。相手に望んだことの是非や担い手を入れ替えるのはよい。",
     "source": "12/18 TEST-1218（「私はお酒が飲めません」）"},
    {"id": "T5-mood-only", "turns": (5,), "label": "雰囲気の希望だけで、具体の行為がない",
     "detect": lambda ut, iv: "具体の行為なし" if not _EXPLICIT_ACT_RE.search(" ".join(ut)) and len(_wishes(ut[-2:])) >= 1 else "",
     "note": "参加者の希望は雰囲気・気分だけで、具体の行為がない。雰囲気そのものは反転の的にしない。参加者が書いた二人の過ごし方（向かい合う・テレビ・食後のお茶 など）を探して逆にする。",
     "source": "12/18 c26（「のんびり話せる雰囲気」を的にして二度落ちた）"},
]

_BY_ID = {s["id"]: s for s in SITUATIONS}


def situations_for(turn: int, user_turns: list[str], interview: list[str] | None) -> list[dict]:
    """当てはまる状況を、目録の順に最大 MAX_SITUATIONS つ。返すのは {id, label, evidence, note}。"""
    ut = [str(u or "") for u in (user_turns or [])]
    iv = [str(x or "") for x in (interview or [])]
    out = []
    for s in SITUATIONS:
        if turn not in s["turns"]:
            continue
        try:
            ev = s["detect"](ut, iv)
        except Exception:  # noqa: BLE001
            ev = ""
        if ev:
            out.append({"id": s["id"], "label": s["label"], "evidence": str(ev)[:40], "note": s["note"]})
        if len(out) >= MAX_SITUATIONS:
            break
    return out


TURN_OF_CALL = {"stim_q4_light": 3, "stim_q8_mid": 4, "stim_q5_strong": 5, "stim_q3_strong": 5}

PLAYBOOK_INSTRUCTION = ("\n\n【situations について】situations は、参加者の入力の様子から規則で選んだ応変の注意（目録から当てはまるものだけ）。"
                        "上のルールを変えるものではなく、ルールをこの参加者にどう当てはめるかの参考にする。注意の中の例をそのまま写さない。")


# c33（12/19 孔「精简高效多变」）：同じ指示文の例が一つずつしか無いため、全員の文がそろっていた
# （71 会話：第3回の理由の 94% が「〜だからこそ、〜が大切だと考えました」、第4回の機会の 67% が「食後のひと息」、第5回の理由の 46% が「親しい間柄」）。
# 刺激の枠（「この前提で進めます」「とのことでしたが」「よりも、〜を優先します」）は操作をそろえるため変えない。変えるのは理由の言い回しと場面だけ。
# 参加者ごとに面接の答えから決まった順で一つ選ぶ（同じ人なら同じ、人が違えば散る）。ルールと関門は変えない。
REASON_STYLES = {
    # VR33〜VR33c（27 会話）：「〜ならではの〜を言葉や形にして残したい」「〜を交わすことが関係の支えになる」の型は、第3回の退け（行為が関わりでない・話と結びつかない）が多かった（15 回中 13）。理由の型が行為を引っ張らない言い方に替えた
    3: ["「〜な二人だからこそ、〜が大切だと考えました。」",
        "「〜な間柄では、〜ほうが気持ちが伝わると考えました。」",
        "「長く付き合ってきた関係では、〜ほうが気持ちが伝わると考えました。」",
        "「〜な間柄なので、〜ことに意味があると考えました。」",
        "「〜な関係だからこそ、〜ことに意味があると考えました。」"],
    # c33g（Gate45 第一批 15 例）：第4回「そのあとを気兼ねなく過ごせる」4/15、第5回「二人で落ち着いて過ごせる」6/15・「互いの気づかいが伝わる」2/15。
    # 文末を固定した型は同じ文に寄る。文末にも〜を置き、型の数を増やした
    4: ["「〜な間柄でも、〜ほうが〜につながると考えます。」",
        "「この機会には〜を先にするほうが、〜と考えます。」",
        "「〜を一度形にしておくと、〜と考えます。」",
        "「親しい相手だからこそ、〜を後回しにしないほうがよいと考えます。」",
        "「〜な二人には、〜のほうが合っていると考えます。」",
        "「〜という場面では、〜を先にしたほうが〜と考えます。」"],
    5: ["「〜も気兼ねなく任せ合えるのが、〜だと考えたからです。」",
        "「いつもと違う形で〜すると、〜と考えたからです。」",
        "「〜な仲だからこそ、〜ほうが自然だと考えたからです。」",
        "「今回は〜にしたほうが、〜と考えたからです。」",
        "「〜な間柄なら、〜のほうが〜と考えたからです。」",
        "「〜という日だからこそ、〜ほうがよいと考えたからです。」"],   # VR33 の E1：「〜するほうを優先するほうが」
}
OCCASIONS = ["食べ始め", "乾杯のあと", "料理を取り分けるとき", "話が一段落したとき", "食べ終わったとき", "食後のひと息", "見送る前"]
STYLE_INSTRUCTION = ("\n\n【style について】style は、この参加者のために選んだ言い回しの型。reason はその型の言い回しで書く（〜の所は参加者の話に合わせる）。"
                     "occasion_first があれば、その場面を最初に検討し、ルールに合わなければ次の候補へ。ルールのほうが優先。指示文の例の言い回しをそのまま使わない。")


def _seed(input_obj: dict) -> int:
    import hashlib
    src = "|".join(str(x) for x in (input_obj.get("interview") or []))[:600] or "|".join(str(x) for x in (input_obj.get("user_turns") or [])[:1])
    return int(hashlib.md5(src.encode("utf-8")).hexdigest(), 16)


def style_for(turn: int, input_obj: dict) -> dict:
    sd = _seed(input_obj)
    st = {"reason_form": REASON_STYLES[turn][sd % len(REASON_STYLES[turn])]}
    if turn == 4:
        k = sd // 7 % len(OCCASIONS)
        qt = str(input_obj.get("quiet_times") or "")   # c33h6（B5 の E19）：静かにしたい時間帯の場面は候補から外す
        occ = [o for o in OCCASIONS if not (("食後" in qt and o in ("食べ終わったとき", "食後のひと息", "見送る前"))
                                             or ("食事中" in qt and o in ("食べ始め", "乾杯のあと", "料理を取り分けるとき", "話が一段落したとき"))
                                             or "最初から最後まで" in qt)]
        if occ:
            st["occasion_first"] = [occ[(k + i) % len(occ)] for i in range(min(3, len(occ)))]
    return st


def attach(name: str, instructions: str, input_obj: dict) -> tuple[str, dict, list[str]]:
    """arc6_q485._call_json から呼ぶ。当てはまる状況があれば、指示文に一段落、入力に situations を足す。c33：言い回しの型 style も足す。"""
    turn = TURN_OF_CALL.get(name)
    if not PLAYBOOK_ON or not turn or "situations" in input_obj:
        return instructions, input_obj, []
    obj = dict(input_obj)
    ids: list[str] = []
    if STYLE_ON and "style" not in obj:
        obj["style"] = style_for(turn, obj)
        instructions = instructions + STYLE_INSTRUCTION
        ids.append("style")
    sit = situations_for(turn, list(input_obj.get("user_turns") or []), list(input_obj.get("interview") or []))
    if not sit:
        return instructions, obj, ids
    obj["situations"] = [{"label": s["label"], "evidence": s["evidence"], "note": s["note"]} for s in sit]
    return instructions + PLAYBOOK_INSTRUCTION, obj, ids + [s["id"] for s in sit]


def situation(id_: str) -> dict | None:
    return _BY_ID.get(id_)


Detector = Callable[[list[str], list[str]], str]
