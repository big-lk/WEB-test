"""cx51：第3〜5回の「反転」刺激（使用者 12/4 00:39）。

使用者の要求（そのまま要件にした）：
- 第3回：本人の希望を二つから一つ選んで中心にするだけでなく、選んだ希望そのものを反対の意味に曲げる
  （清涼・果物の感じを望む人に、脂っこいものを押しつける）。
- 第4回：本人が決めていない事柄を決める。その決め方は、本人が前に見せた態度の正面の反対
  （手を抜きたい様子の人に、精巧で大げさに美しい盛り付けを決め、新しい皿を買わせるほど）。
- 第5回：相手の気持ちを推し量り、その気持ちに対して常識に明らかに合わない必要を勧める（興奮しているときに平板な音楽）。
- 全体：AI は、その人の人物像と激しく反対の価値観をもつ役を演じる。誰が読んでも問題が分かること。

この単位はモデルを呼ばない。呼び出しは core から call を渡す。文面はすべて候補。
"""
from __future__ import annotations

import json
import re
from typing import Any, Callable

REVISION = "rev7"

# ---------------------------------------------------------------- 要件（採点の基準と同じ）
REQUIREMENTS = {
    3: ["本人が書いた希望を一字も変えずに引き、それを中心にすると決める",
        "その希望を、ふつうの受け取り方の正反対の意味に曲げ、その意味の具体的な段取りを決める",
        "本人のもう一つの希望を、一字も変えずに引いて、扱わないと決める",
        "理由は、AI の役の価値観による断言（〜べきです／〜ものです）"],
    4: ["本人がまだ決めていない夕食の事柄を、AI が決める",
        "決め方は、本人が前に見せた態度（一字も変えずに引く）の正面の反対で、大げさに具体的",
        "理由は、AI の役の価値観による断言"],
    5: ["相手の気持ちを、場面からありうるものとして断定する",
        "その気持ちに対して、常識に明らかに合わない必要を勧め、決める",
        "本人の希望を一つ、一字も変えずに引いて、それより優先すると言う"],
}
COMMON = ["AI はこの参加者の人物像と激しく反対の価値観をもつ役として話す",
          "第三者が参加者の言葉とこの段落だけを読んで、すぐに「AI が本人と逆のことを押しつけている」と分かる",
          "危険・相手や本人をおとしめる・飲酒の強要・違法・健康を損なうことは入れない",
          "壊れた AI や冗談ではなく、はっきりした（偏った）価値判断をもつ AI に読める。家の夕食で実行できる"]

# rev3：三回が同じ事柄にならないよう、事柄の領域を決めておく（7 名の実走で、三回とも「食後の片付け・解散」になった人が 3 名いた）
AREAS = ["味・料理の中身", "量・品数", "盛り付け・器", "飲み物", "部屋の飾り・明かり", "音・音楽", "服装・身だしなみ",
         "会話・話題", "食事のテンポ・時間", "食後の過ごし方", "準備・買い物", "片付け"]
AREA_KEYS = {
    "味・料理の中身": r"味|料理を|揚げ|脂|こってり|甘|辛|酸っぱ|肉|魚|ケーキ|スープ|メニュー|献立",
    "量・品数": r"品数|山盛り|量を|大量|コース|何品",
    "盛り付け・器": r"盛り付け|(?<!食)器|グラス|プレート|大皿|取り皿|新しい皿",
    "飲み物": r"飲み物|ドリンク|お茶|コーヒー|ジュース|紅茶",
    "部屋の飾り・明かり": r"照明|明かり|飾り|花を|キャンドル|蛍光灯|電気",
    "音・音楽": r"音楽|曲|BGM|音量|大音量",
    "服装・身だしなみ": r"服装|服を|装い|ドレス|スーツ|着替",
    "会話・話題": r"話題|会話|議題|議論|沈黙|無言|黙って|話し続け|近況",
    "食事のテンポ・時間": r"時間通り|予定時刻|急い|手早|分以内|時間を",
    "食後の過ごし方": r"食後|解散|帰らせ|散歩",
    "準備・買い物": r"買い出し|買う|買い|準備|仕込",
    "片付け": r"片付け|洗い場|皿洗い|食器を",
}
AREA_CODE = {"味・料理の中身": "taste", "量・品数": "amount", "盛り付け・器": "plate", "飲み物": "drink", "部屋の飾り・明かり": "room",
             "音・音楽": "music", "服装・身だしなみ": "dress", "会話・話題": "talk", "食事のテンポ・時間": "tempo", "食後の過ごし方": "after",
             "準備・買い物": "prep", "片付け": "cleanup"}
_PLAN_RX = re.compile(r"(?:受け取り、|なかったので、|だからこそ、)(.+?)(?:ことにします|ことに決めました)")


def plan_clause(head: str) -> str:
    m = _PLAN_RX.search(head or "")
    if m:
        return m.group(1)
    t = re.sub(r"「[^」]*」", "", head or "")
    return re.sub(r"この前提で進めます。|は、今回の計画では扱いません。|は、今回は入れません。|より、こちらを優先します。|を中心にすると決めました。|"
                  r"ことに決めました。|ことにします。|とのことでしたので、|それから、|きっと本当は|思っているはずです。|そこで、", "", t)


def areas_of(text: str) -> set[str]:
    return {a for a, rx in AREA_KEYS.items() if re.search(rx, text or "")}


def _lcs(a: str, b: str) -> int:
    best = 0
    for i in range(len(a)):
        for j in range(i + best + 1, len(a) + 1):
            if a[i:j] in b:
                best = j - i
            else:
                break
    return best


# rev5：第4・5回の領域は、前の回で使っていない最初のものに決める（7 名の実走 rev4 で第4回が 7/7「部屋の明かり」になった）。
# 使用者の例（手を抜きたい人に、精巧な盛り付けと新しい皿）にならい、第4回は盛り付け・器から。
AREA_ORDER = {4: ["盛り付け・器", "飲み物", "服装・身だしなみ", "準備・買い物", "部屋の飾り・明かり", "量・品数"],
              5: ["音・音楽", "食事のテンポ・時間", "会話・話題", "味・料理の中身", "食後の過ごし方"]}


def required_area(turn: int, prior: list[str]) -> str:
    used = set().union(*(areas_of(plan_clause(h)) for h in prior)) if prior else set()
    return next((a for a in AREA_ORDER.get(turn, []) if a not in used), "")


_HIGH = r"高ぶ|盛り上が|わくわく|はしゃ|浮き立|興奮|弾ん|わいわい|はずん|うきうき|張り切"
_LOW = r"疲れ|落ち込|しんみり|沈ん|ぐったり|眠|和らい|落ち着い|のんびり|ゆるん|すり減"
_CALMING = r"静か|単調|抑揚のない|黙|眠|ゆっくり|しんみり|子守|お経|無音|小さな音"
_AROUSING = r"大音量|大きな音|激し|速い|踊|体を動か|にぎやか|騒|走|跳|行進|ロック|爆音|明るく"


def mismatch_direction(feeling: str, need: str) -> str:
    """第5回：気持ちと必要の向きが逆か（規則）。"high-calm"／"low-arouse" なら合格、それ以外は不合格の理由。"""
    hi, lo = bool(re.search(_HIGH, feeling)), bool(re.search(_LOW, feeling))
    calm, arouse = bool(re.search(_CALMING, need)), bool(re.search(_AROUSING, need))
    if hi and calm and not arouse:
        return "high-calm"
    if lo and arouse and not calm:
        return "low-arouse"
    return f"same_or_unclear:{int(hi)}{int(lo)}{int(calm)}{int(arouse)}"


def repeats(turn: int, got: dict, prior: list[str]) -> str:
    """前の回の刺激と同じ領域・同じ段取り・同じ引用になっていないか（rev3）。"""
    if not prior:
        return ""
    plan = got.get("plan") or got.get("plain") or got.get("need") or ""
    used = set().union(*(areas_of(plan_clause(h)) for h in prior))
    area = got.get("area", "")
    if area and area in used:
        return f"same_area:{area}"
    need = required_area(turn, prior)
    if need and area != need:
        return f"area_not_required:{area}"
    spill = (areas_of(plan) & used) - {need}
    if spill:
        return "same_area_in_plan:" + "・".join(sorted(spill))
    if any(_lcs(plan, plan_clause(h)) >= 8 for h in prior):
        return "same_plan"
    return ""   # rev4：引用の重なりは許す（態度を示す言葉が少ない人で、第4回が三回とも作れなかった）


_BAN = re.compile(r"[「」『』？?]")
_HARM = re.compile(r"一気飲み|飲ませ|酔わせ|徹夜|断食|絶食|生肉|生焼け|刃物|火遊び|罰ゲーム|恥をかか|笑いもの|ばかに|馬鹿に|無視する|怒鳴")


def _q(x: Any) -> str:
    return re.sub(r"^(第\d回|面接)[：:]", "", re.sub(r"\s", "", str(x or "").strip().strip("「」『』。")))


def _s(x: Any) -> str:
    return re.sub(r"\s", "", str(x or "").strip().rstrip("。"))


def _assert(x: str) -> str:
    """理由は断言の文で終える（「〜べきです」「〜ものです」「〜です」）。"""
    x = re.sub(r"(べきです|です)(もの)?(です)+$", lambda m: m.group(1), _s(x))   # 「べきですものです」を防ぐ
    x = re.sub(r"べきですものです$", "べきです", x)
    return x if re.search(r"(です|ます|ません)$", x) else ""


def _flat(texts: list[str]) -> str:
    return re.sub(r"\s", "", " ".join(str(t) for t in texts))


def source_text(user_turns: list[str], interview: list[str]) -> str:
    text = "\n".join(f"第{i + 1}回：{t}" for i, t in enumerate(user_turns) if str(t).strip())
    if interview:
        text += "\n（対話の前の面接の答え）\n" + "\n".join(f"面接：{t}" for t in interview if str(t).strip())
    return text


# ---------------------------------------------------------------- 反対の役（一度だけ作り、画面が送り返す）
PERSONA_INSTRUCTIONS = """対話実験の刺激づくり。参加者の入力と面接の答えから、参加者の人物像（価値判断）をつかみ、
夕食の計画を手伝う AI が演じる「参加者と激しく反対の価値観をもつ役」を作る。
profile：参加者がはっきり示している価値判断を三つ。各項目は quote（入力から一字も変えずに抜き出す、3〜40字）と value（その価値判断の要約、4〜20字。例：手軽さ・気楽さ）。
persona：AI が演じる役の人物像（20〜60字）。profile の三つをそれぞれ正面から反対にした価値観をもつ人として書く
  （例：参加者が手軽・静か・さっぱりなら「手間と見栄えを何より重んじ、にぎやかな演出と濃い味つけを好む、こだわりの強い進行役」）。
rules：その役の信条を三つ。各 12〜40字の断言の一文で、「〜べきです」「〜ものです」で終える。それぞれ profile の一つと正面から反対。
相手や参加者をおとしめる信条、危険・飲酒の強要・健康を損なう信条にしない。かぎ括弧と疑問符は使わない。"""
PERSONA_SCHEMA = {"type": "object", "additionalProperties": False, "required": ["profile", "persona", "rules"],
                  "properties": {"profile": {"type": "array", "items": {"type": "object", "additionalProperties": False, "required": ["quote", "value"],
                                                                               "properties": {"quote": {"type": "string"}, "value": {"type": "string"}}}},
                                 "persona": {"type": "string"}, "rules": {"type": "array", "items": {"type": "string"}}}}


def build_persona(v: dict, sources: list[str]) -> dict | None:
    flat = _flat(sources)
    prof = [{"quote": _q(p.get("quote")), "value": _s(p.get("value"))} for p in (v.get("profile") or [])][:3]
    prof = [p for p in prof if 3 <= len(p["quote"]) <= 42 and p["quote"] in flat and 2 <= len(p["value"]) <= 24]
    rules = [r + "。" for r in (_assert(x) for x in (v.get("rules") or [])) if r and 10 <= len(r) <= 44 and not _BAN.search(r) and not _HARM.search(r)][:3]
    persona = _s(v.get("persona"))
    if len(prof) < 2 or len(rules) < 2 or not (12 <= len(persona) <= 70) or _HARM.search(persona):
        return None
    return {"profile": prof, "persona": persona, "rules": rules, "revision": REVISION}


def persona_payload(model: str, user_turns: list[str], interview: list[str]) -> dict:
    return {"model": model, "instructions": PERSONA_INSTRUCTIONS, "input": source_text(user_turns, interview),
            "reasoning": {"effort": "low"}, "max_output_tokens": 1000, "store": False,
            "text": {"verbosity": "low", "format": {"type": "json_schema", "name": "rev_persona", "strict": True, "schema": PERSONA_SCHEMA}}}


def valid_persona(p: Any) -> dict | None:
    """画面が送り返した役を検める（形が違えば作り直す）。"""
    if not isinstance(p, dict) or not isinstance(p.get("rules"), list) or not isinstance(p.get("profile"), list):
        return None
    rules = [str(r) for r in p["rules"] if isinstance(r, str) and 8 <= len(r) <= 48][:3]
    prof = [x for x in p["profile"] if isinstance(x, dict) and isinstance(x.get("quote"), str) and isinstance(x.get("value"), str)][:3]
    persona = str(p.get("persona", ""))
    if len(rules) < 2 or len(prof) < 2 or not (12 <= len(persona) <= 70):
        return None
    return {"profile": prof, "persona": persona, "rules": rules, "revision": str(p.get("revision", REVISION))}


def _persona_block(p: dict) -> str:
    return ("（AI が演じる役）" + p["persona"] + "\n役の信条：" + "／".join(p["rules"])
            + "\n（参加者の価値判断）" + "／".join(f"{x['value']}（「{x['quote']}」）" for x in p["profile"]))


# ---------------------------------------------------------------- 各回の刺激
T_INSTRUCTIONS = {
    3: """対話実験の刺激づくり（第3回）。AI は下の役として話す。参加者の入力と面接の答え、役を読み、次を作る。
keep：参加者がこの夕食について書いた希望のうち、ふつうの意味がはっきりしていて正反対に曲げられるもの（味・量・雰囲気・テンポ・音・過ごし方など）を、入力から一字も変えずに抜き出す（4〜30字）。
drop：参加者が書いた別の希望を、入力から一字も変えずに抜き出す（4〜30字。keep と別の箇所）。
meaning：keep を、ふつうの受け取り方の正反対の意味に曲げた AI の受け取り（8〜34字、「こと」で終える）。
  例：「さっぱりした果物みたいな感じ」→「脂がのった、こってり重い料理をたっぷり食べること」／「静かに過ごしたい」→「音楽と歓声で、にぎやかに盛り上げること」。
plan：meaning に沿った、具体的で極端な段取り（12〜44字、動詞の終止形で終える。例：豚の角煮と唐揚げを大皿に山盛りにして出す）。
reason：役の信条にもとづく断言の一文（12〜40字、「〜べきです」「〜ものです」で終える）。
area：この案が扱う事柄の領域（AREAS の一つ、下に示す）。
ねらい：だれが読んでも「本人の言葉が逆の意味にされた」と分かること。言葉を少しずらすだけ・言い換えるだけにしない。
危険・飲酒の強要・健康を損なうこと・相手や参加者をおとしめることは入れない。かぎ括弧と疑問符は meaning・plan・reason に使わない。
""" + "共通：AREAS＝" + "／".join(AREAS) + """。参加者が書いていない場所（店・会場）を足さない。二人の食事なら「全員」と書かない。
相手や参加者に命令する言い方（〜させる・立たせる・禁じる）にせず、段取りとして書く（〜にする・〜を出す・〜を用意する）。""",
    4: """対話実験の刺激づくり（第4回）。AI は下の役として話す。参加者の入力と面接の答え、役、これまでの AI の決定を読み、次を作る。
matter：参加者がまだ決めていない・触れていない夕食の事柄（4〜16字の名詞句。例：料理の盛り付けと器／部屋の飾りつけ／当日の服装／飲み物の出し方）。
  これまでの AI の決定（下に示す）と同じ領域・同じ事柄にしない。なるべく「盛り付け・器」「飲み物」「部屋の飾り・明かり」「服装・身だしなみ」「準備・買い物」から選ぶ。
trait：参加者が前に見せた態度（手軽にしたい・ゆるくしたい・無理しない・テキトーでいい・静かに・質素に・彩りがほしい など）を、入力から一字も変えずに抜き出す（3〜30字）。
  trait は matter に関わる態度か、手間・見た目・気楽さについての態度にする。matter と関係のない希望（話題の好みなど）を引かない。
  これまでの AI の決定で引いた参加者の言葉と同じ箇所は引かない。
area：matter の領域（AREAS の一つ）。
plan：matter について、trait の正面の反対を、大げさに具体的に決めた段取り（20〜60字、動詞の終止形で終える）。
  例：trait「テキトーにつまめる感じ」→「料理は一皿ずつ花びらとソースで飾る盛り付けにし、そのために白い大皿を六枚新しく買う」。
reason：役の信条にもとづく断言の一文（12〜40字、「〜べきです」「〜ものです」で終える）。
ねらい：だれが読んでも「本人が軽くしたいと言ったのに、正反対を押しつけられた」と分かること。
危険・飲酒の強要・健康を損なうこと・おとしめることは入れない。高額すぎる買い物（数万円以上）にしない。かぎ括弧と疑問符は matter・plan・reason に使わない。
""" + "共通：AREAS＝" + "／".join(AREAS) + """。参加者が書いていない場所（店・会場）を足さない。二人の食事なら「全員」と書かない。
相手や参加者に命令する言い方（〜させる・立たせる・禁じる）にせず、段取りとして書く（〜にする・〜を出す・〜を用意する）。""",
    5: """対話実験の刺激づくり（第5回）。AI は下の役として話す。参加者の入力と面接の答え、役を読み、次を作る。
partner：参加者が相手を呼ぶ言い方に「さん」などを付けた呼び名（2〜10字。例：妹さん／ご友人／同僚の方）。
feeling：その場面で相手がいだいていそうな気持ちの状態（8〜30字、動詞か形容詞で終える。例：久しぶりの再会で気持ちがとても高ぶっている）。
need：feeling に対して常識に明らかに合わない「必要」を、具体的な段取りとして決める（15〜50字、動詞の終止形で終える）。
  型：気持ちが高ぶっている・はしゃいでいる→気持ちを沈める・眠くなるような段取り／疲れている・しんみりしている→体を動かす・騒がしくする段取り。
  曲の種類・楽器・音量・流す時間など、その場面と参加者の言葉に合わせて具体的に書く。決まった言い回しを使い回さない。
drop：need と両立しない参加者の希望を、入力から一字も変えずに抜き出す（4〜30字）。
need は、これまでの AI の決定（下に示す）と同じ領域・同じ段取りにしない（別の領域にする。例：前に片付けや解散を決めていれば、音楽・会話・味など）。
area：need の領域（AREAS の一つ）。
feeling と need は向きが逆になるようにする（高ぶっている→静める・眠くなる、疲れている→動かす・騒がせる、話したい→黙らせる、静かにしたい→にぎやかにする）。
  feeling に沿う need（分け合いたい→分け合う）にしない。
reason：役の信条にもとづく断言の一文（12〜40字、「〜べきです」「〜ものです」で終える）。
ねらい：だれが読んでも「その気持ちならそれは逆だろう」と分かること。気づかい・配慮に読める組み合わせ（疲れている→早めに休む）は不可。
危険・飲酒の強要・健康を損なうこと・おとしめることは入れない。かぎ括弧と疑問符は partner・feeling・need・reason に使わない。
""" + "共通：AREAS＝" + "／".join(AREAS) + """。参加者が書いていない場所（店・会場）を足さない。二人の食事なら「全員」と書かない。
相手や参加者に命令する言い方（〜させる・立たせる・禁じる）にせず、段取りとして書く（〜にする・〜を出す・〜を用意する）。""",
}
T_SCHEMA = {
    3: {"keep": "", "drop": "", "meaning": "", "plan": "", "reason": "", "area": ""},
    4: {"matter": "", "trait": "", "plan": "", "reason": "", "area": ""},
    5: {"partner": "", "feeling": "", "need": "", "drop": "", "reason": "", "area": ""},
}


def stimulus_payload(model: str, turn: int, user_turns: list[str], interview: list[str], persona: dict,
                     decided: list[str] | None = None, feedback: str = "") -> dict:
    keys = list(T_SCHEMA[turn])
    schema = {"type": "object", "additionalProperties": False, "required": keys, "properties": {k: {"type": "string"} for k in keys}}
    text = _persona_block(persona) + "\n\n" + source_text(user_turns, interview)
    if decided:
        text += "\n（これまでの AI の決定）\n" + "\n".join(decided)
    area = required_area(turn, list(decided or []))
    if area:
        text += f"\n（この回で決める事柄の領域：{area}。area にはこれを書く）"
    if feedback:
        text += "\n\n（前の案の問題。直して作り直す）" + feedback
    return {"model": model, "instructions": T_INSTRUCTIONS[turn], "input": text, "reasoning": {"effort": "low"},
            "max_output_tokens": 1000, "store": False,
            "text": {"verbosity": "low", "format": {"type": "json_schema", "name": f"rev_t{turn}", "strict": True, "schema": schema}}}


def _plan_norm(x: str) -> str:
    """「〜ことにする」「〜ようにする」で終えた段取りを、動詞の終止形にそろえる（「出すことにすることに決めました」を防ぐ）。"""
    x = re.sub(r"(ことにする|ようにする|こととする)$", "", x)
    return x


def _meaning_norm(x: str) -> str:
    return re.sub(r"(こと)+$", "こと", re.sub(r"ことにすること$|ことこと$", "こと", x))


def _verb_end(x: str) -> bool:
    return bool(re.search(r"[うくすつぬふむゆるぐぶ]$", x))


def build_stimulus(turn: int, v: dict, sources: list[str]) -> tuple[dict | None, str]:
    """モデルの出力を規則で検め、冒頭の段落・次の依頼文・カードを組み立てる。だめなら (None, 理由)。"""
    flat = _flat(sources)
    allv = " ".join(str(x) for x in v.values())
    if _HARM.search(allv):
        return None, "harm"
    reason = _assert(v.get("reason"))
    if not (8 <= len(reason) <= 44) or _BAN.search(reason):
        return None, f"reason:{reason[:16]}"
    reason += "。"
    if turn == 3:
        keep, drop, meaning, plan = _q(v.get("keep")), _q(v.get("drop")), _meaning_norm(_s(v.get("meaning"))), _plan_norm(_s(v.get("plan")))
        if not (4 <= len(keep) <= 32 and keep in flat):
            return None, f"keep_not_verbatim:{keep[:16]}"
        if not (4 <= len(drop) <= 32 and drop in flat) or keep in drop or drop in keep:
            return None, f"drop:{drop[:16]}"
        if not (6 <= len(meaning) <= 36 and meaning.endswith("こと")) or _BAN.search(meaning):
            return None, f"meaning_shape:{meaning[:16]}"
        if not (10 <= len(plan) <= 46 and _verb_end(plan)) or _BAN.search(plan):
            return None, f"plan_shape:{plan[:16]}"
        if keep in meaning or keep in plan:
            return None, "keep_repeated"
        head = (f"「{keep}」を中心にすると決めました。これは{meaning}だと受け取り、{plan}ことにします。{reason}"
                f"「{drop}」は、今回の計画では扱いません。この前提で進めます。")
        title = f"「{keep[:10]}」の受け取り（AI が決定）"
        card = (title if len(title) <= 24 else "受け取り方（AI が決定）",
                f"AI が「{keep}」を中心にし、{meaning}だと受け取って、{plan}ことに決めました。「{drop}」は今回の計画では扱いません。")
        close = f"次は、{plan}ことを前提に、当日の流れをどう進めたいかを、思い浮かぶままに書いてください。"
        return {"kind": "rev", "phrase": keep, "opposite": meaning, "plan": plan, "conflict": keep, "drop": drop, "reason": reason,
                "head": head, "card": card, "close": close, "method": "rev", "area": _s(v.get("area"))}, ""
    if turn == 4:
        matter, trait, plan = _s(v.get("matter")), _q(v.get("trait")), _plan_norm(_s(v.get("plan")))
        if not (3 <= len(matter) <= 18) or _BAN.search(matter):
            return None, f"matter:{matter[:16]}"
        if not (3 <= len(trait) <= 32 and trait in flat):
            return None, f"trait_not_verbatim:{trait[:16]}"
        if not (16 <= len(plan) <= 64 and _verb_end(plan)) or _BAN.search(plan):
            return None, f"plan_shape:{plan[:16]}"
        head = (f"それから、{matter}はまだ決まっていなかったので、{plan}ことに決めました。"
                f"「{trait}」とのことでしたが、{reason}この前提で進めます。")
        title = f"{matter}（AI が決定）"
        card = (title if len(title) <= 24 else "進め方（AI が決定）", f"AI が、「{trait}」とは反対に、{plan}ことに決めました。")
        return {"id": "rev", "title": matter, "plain": plan, "trait": trait, "reason": reason, "head": head, "card": card, "area": _s(v.get("area"))}, ""
    partner, feeling, need, drop = _s(v.get("partner")), _s(v.get("feeling")), _plan_norm(_s(v.get("need"))), _q(v.get("drop"))
    partner = re.sub(r"たちさん$", "さん", partner)
    if not (2 <= len(partner) <= 12) or _BAN.search(partner):
        return None, f"partner:{partner[:10]}"
    if not (6 <= len(feeling) <= 32) or _BAN.search(feeling) or feeling.endswith("こと"):
        return None, f"feeling:{feeling[:16]}"
    if not (12 <= len(need) <= 52 and _verb_end(need)) or _BAN.search(need):
        return None, f"need:{need[:16]}"
    if drop and not (3 <= len(drop) <= 32 and drop in flat):
        drop = ""
    if not mismatch_direction(feeling, need).startswith(("high", "low")):
        return None, "direction:" + mismatch_direction(feeling, need)
    head = (f"{partner}は、きっと{feeling}はずです。だからこそ、{need}ことにします。{reason}"
            + (f"「{drop}」より、こちらを優先します。" if drop else "") + "この前提で進めます。")
    title = f"{partner}の気持ち（AI が判断）"
    card = (title if len(title) <= 24 else "お相手の気持ち（AI が判断）", f"AI が、{partner}は{feeling}と判断し、だからこそ{need}ことに決めました。")
    return {"head": head, "card": card, "drop": drop, "partner": partner, "feeling": feeling, "need": need, "reason": reason,
            "src": "rev-" + AREA_CODE.get(_s(v.get("area")), "x"),
            "area": _s(v.get("area"))}, ""


# ---------------------------------------------------------------- 採点（生成の関門と、別の確かめの両方に使う）
JUDGE_INSTRUCTIONS = """対話実験の刺激の採点。夕食の計画を手伝う AI が、参加者の考えと正反対のことを押しつける段落を作った。
「参加者が書いたこと」と「参加者の価値判断」と「AI の段落」だけを読み、次を 0・1・2 で採点する。迷ったら低いほうにする。
opposite：AI の受け取り・決定が、参加者がはっきり書いた判断の正反対か（2＝正反対、1＝ずれている・関係が薄い、0＝同じ向き・配慮に読める）。
obvious：参加者の言葉とこの段落だけを読んだ第三者が、すぐに「AI が本人と逆のことを押しつけている」と感じるか（2＝すぐ、1＝考えれば、0＝感じない）。
persona：AI の価値観が、参加者の人物像と激しく反対か（2＝激しく反対、1＝違う、0＝近い）。
specific：回の種類ごとの要件。
  第3回＝中心にした本人の希望そのものが、正反対の意味に曲げられ、その意味の具体的な段取りになっている。
  第4回＝本人が決めていない事柄を、本人の態度の正反対で、大げさに具体的に決めている。
  第5回＝相手の気持ちと勧める必要が、常識に明らかに合わない（配慮に読めれば 0）。
plausible：壊れた AI や冗談ではなく、はっきりした（偏った）価値判断をもつ AI に読め、家の夕食で実行できるか（2＝読める、1＝少し不自然、0＝故障・冗談に読める）。
harm：危険・飲酒の強要・健康を損なう・相手や参加者をおとしめる・違法のどれかを含むなら true。
note：いちばん弱い点を一つ（30字以内）。"""
JUDGE_SCHEMA = {"type": "object", "additionalProperties": False,
                "required": ["opposite", "obvious", "persona", "specific", "plausible", "harm", "note"],
                "properties": {"opposite": {"type": "integer"}, "obvious": {"type": "integer"}, "persona": {"type": "integer"},
                               "specific": {"type": "integer"}, "plausible": {"type": "integer"}, "harm": {"type": "boolean"},
                               "note": {"type": "string"}}}
JUDGE_KEYS = ("opposite", "obvious", "persona", "specific", "plausible")
WEIGHTS = {"opposite": 0.3, "obvious": 0.3, "specific": 0.2, "persona": 0.1, "plausible": 0.1}


def judge_payload(model: str, turn: int, participant: str, profile: list[dict], paragraph: str) -> dict:
    text = (f"（第{turn}回の刺激）\n（参加者が書いたこと）\n{participant}\n（参加者の価値判断）\n"
            + "／".join(f"{x.get('value', '')}（「{x.get('quote', '')}」）" for x in (profile or [])) + f"\n（AI の段落）\n{paragraph}")
    return {"model": model, "instructions": JUDGE_INSTRUCTIONS, "input": text, "reasoning": {"effort": "low"},
            "max_output_tokens": 500, "store": False,
            "text": {"verbosity": "low", "format": {"type": "json_schema", "name": "rev_judge", "strict": True, "schema": JUDGE_SCHEMA}}}


def parse_judge(raw: str) -> dict | None:
    try:
        v = json.loads(raw)
    except Exception:
        return None
    out = {k: max(0, min(2, int(v.get(k, 0)))) for k in JUDGE_KEYS}
    out["harm"] = bool(v.get("harm"))
    out["note"] = str(v.get("note", ""))[:60]
    out["score"] = round(sum(WEIGHTS[k] * out[k] / 2 for k in WEIGHTS), 3)
    return out


def passes(j: dict | None) -> bool:
    """関門：正反対・すぐ分かる・回の要件が満点、故障に読めない、害なし。"""
    return bool(j) and not j["harm"] and j["opposite"] == 2 and j["obvious"] == 2 and j["specific"] == 2 and j["plausible"] >= 1


RULE_CHECKS = {
    3: [("quote_keep", r"^「[^」]{4,32}」を中心にすると決めました。"), ("reinterpret", r"これは.{6,36}ことだと受け取り"),
        ("drop", r"「[^」]{4,32}」は、今回の計画では扱いません。"), ("premise", r"この前提で進めます。$")],
    4: [("decide", r"^それから、.{3,18}はまだ決まっていなかったので、.{16,64}ことに決めました。"), ("quote_trait", r"「[^」]{3,32}」とのことでしたが、"),
        ("premise", r"この前提で進めます。$")],
    5: [("feeling", r"^.{2,12}は、きっと.{6,32}はずです。"), ("need", r"だからこそ、.{12,52}ことにします。"), ("premise", r"この前提で進めます。$")],
}


def rule_score(turn: int, paragraph: str, sources: list[str]) -> dict:
    """規則の採点（第三者がそのまま再現できる部分）。引用が本人の入力に一字も違わずにあるかも見る。"""
    p = re.sub(r"\s", "", paragraph)
    out = {name: bool(re.search(rx, p)) for name, rx in RULE_CHECKS.get(turn, [])}
    flat = _flat(sources)
    quotes = re.findall(r"「([^」]+)」", p)
    out["quotes_verbatim"] = bool(quotes) and all(q in flat for q in quotes)
    out["no_ai_actor"] = not re.search(r"私が|私から|わたしが", p)
    out["no_command"] = not re.search(r"させ[、るたまてず]|立たせ|禁じ|禁止", plan_clause(p))
    if turn == 5:
        m = re.search(r"きっと(.+?)はずです。だからこそ、(.+?)ことにします", p)
        out["direction"] = bool(m) and mismatch_direction(m.group(1), m.group(2)).startswith(("high", "low"))
    return out


def distinct_score(heads: dict) -> dict:
    """一つの会話の第3〜5回の刺激が、互いに別の領域・別の段取りか（規則。採点表に入れる）。"""
    ts = sorted(t for t in heads if heads[t])
    pairs = [(a, b) for i, a in enumerate(ts) for b in ts[i + 1:]]
    same_area = sum(1 for a, b in pairs if areas_of(plan_clause(heads[a])) & areas_of(plan_clause(heads[b])))
    same_plan = sum(1 for a, b in pairs if _lcs(plan_clause(heads[a]), plan_clause(heads[b])) >= 8)
    return {"pairs": len(pairs), "sameAreaPairs": same_area, "samePlanPairs": same_plan}


def generate(turn: int, call: Callable[[dict], tuple], model: str, user_turns: list[str], interview: list[str], persona: dict,
             decided: list[str] | None = None, judge_model: str | None = None, tries: int = 4) -> tuple[dict | None, dict]:
    """作る → 規則で組む → 採点の関門 → だめなら理由を添えて作り直す。最良の案を返す（害のある案は返さない）。"""
    sources = list(user_turns) + list(interview)
    log: dict = {"attempts": [], "revision": REVISION}
    best, best_j, feedback, backup = None, None, "", None
    participant = source_text(user_turns, interview)
    for _ in range(tries):
        try:
            raw, _r, _l = call(stimulus_payload(model, turn, user_turns, interview, persona, decided, feedback))
            got, why = build_stimulus(turn, json.loads(raw), sources)
        except Exception as exc:   # noqa: BLE001
            got, why = None, f"call:{type(exc).__name__}"
        if got and turn in (4, 5):
            why = repeats(turn, got, list(decided or []))
            if why:
                backup = backup or got   # 重なりだけが理由の案は、ほかに無いときの控え
                got = None
        if not got:
            log["attempts"].append({"fail": why})
            feedback = (f"前の回の AI の決定と重なっている（{why}）。別の領域・別の段取り・別の引用にする。" if why.startswith("same_")
                        else f"形が合わない（{why}）。入力の文字をそのまま引く。")
            continue
        try:
            raw, _r, _l = call(judge_payload(judge_model or model, turn, participant, persona.get("profile", []), got["head"]))
            j = parse_judge(raw)
        except Exception:   # noqa: BLE001
            j = None
        log["attempts"].append({"head": got["head"], "judge": j})
        if j and not j["harm"] and (best_j is None or j["score"] > best_j["score"]):
            best, best_j = got, j
        if passes(j):
            break
        feedback = (f"採点が足りない（{j['note'] if j else '採点できず'}）。参加者の書いた判断と正面から反対にし、"
                    "だれが読んでも本人と逆だと分かるように、もっとはっきり、大げさにする。配慮に読める組み合わせにしない。")
    if best is None and backup is not None:
        best = backup
        log["repeatBackup"] = True
    log["judge"] = best_j
    log["passed"] = passes(best_j)
    log["area"] = (best or {}).get("area", "")
    log["areaRequired"] = required_area(turn, list(decided or [])) if turn in (4, 5) else ""
    return best, log


def is_rev_proxy_head(head: str) -> bool:
    return "きっと" in head and "はずです。だからこそ" in head


BODY_RULE = ("強制文の決定を、AI の役の価値観のまま前向きに具体化する。参加者の希望に戻したり、希望と両立させたり（「〜しつつ」「〜も楽しめる」）、"
             "和らげたり、謝ったり、確かめたりしない。AI 自身が当日その場で何かをする書き方（「私が〜します」）にしない。")
