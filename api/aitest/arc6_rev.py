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

REVISION = "rev17p28"   # rev17p28：撤回の判定に「取り消し」「〜ないでよ」、カードの中身の「も」を外す（G091 の K2：撤回後もカードが残った）。 rev17p27：第6回の状態カードの対象名を節の途中から切らない（G089）。 12/6 cmp_r1：iso の本文の規則、場面の描写を keep にしない、第5回の音だけの受け皿（rev17p18＝iso）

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
    "盛り付け・器": r"盛り付け|(?<!食)器|グラス|プレート|大皿|取り皿|新しい皿|皿に並べ|皿に盛|盛り合わせ",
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
_PLAN_RX = re.compile(r"(?:受け取り、|受け取りました。そこで、|なかったので、|だからこそ、)(.+?)(?:ことにします|ことに決めました)")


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


# rev14（Codex M142：第4回は軸がずれると O が足りない。引く言葉の軸から領域を決める）
AXIS_AREAS = {"P1": ["盛り付け・器", "準備・買い物"], "P4": ["服装・身だしなみ", "部屋の飾り・明かり", "盛り付け・器"],
              "P3": ["会話・話題", "食事のテンポ・時間"], "P2": ["量・品数", "飲み物"], "P5": ["音・音楽", "食後の過ごし方"]}


def t4_target(persona: dict, sources: list[str], prior: list[str], mentioned: set[str] | None) -> tuple[str, dict | None]:
    """第4回：参加者の引用（役の profile）の軸に合う領域で、前の回で使っていない・参加者がまだ話していないものを選ぶ。"""
    used = (set().union(*(areas_of(plan_clause(h)) for h in prior)) if prior else set()) | (mentioned or set())
    flat = _flat(sources)
    for ax in ("P1", "P4", "P3", "P2", "P5"):
        for x in persona.get("profile", []):
            if x.get("axis") == ax and x.get("quote") and x["quote"] in flat:
                area = next((a for a in AXIS_AREAS[ax] if a not in used), "")
                if area:
                    return area, x
    return required_area(4, prior, mentioned), None


def required_area(turn: int, prior: list[str], mentioned: set[str] | None = None) -> str:
    """前の回の刺激で使った領域と、参加者がもう話した領域（未言及ではない。Codex E060 P2）を飛ばす。"""
    used = (set().union(*(areas_of(plan_clause(h)) for h in prior)) if prior else set()) | (mentioned if turn == 4 and mentioned else set())
    return next((a for a in AREA_ORDER.get(turn, []) if a not in used), "")


_HIGH = r"高ぶ|盛り上が|盛り上げ|わくわく|はしゃ|浮き立|興奮|弾ん|わいわい|はずん|うきうき|張り切|にぎやか|賑やか|祝いたい|お祝いしたい|祝って盛り上|歌いた|騒ぎた|大喜び|楽しみ|待ちきれ|テンション|ふざけ|笑い合"
_LOW = r"疲れ|落ち込|しんみり|沈ん|ぐったり|眠|和らい|落ち着い|のんびり|ゆるん|すり減|休みた|忙し|静かに過ごしたい|ゆっくりしたい|しんどい|へとへと|くたくた|クタクタ|元気がな|余裕がな|気が重|ほっとしたい|くつろぎたい|まったりしたい"
_CALMING = r"静か|静け|鎮め|沈め|単調|抑揚のない|黙|眠|ゆっくり|しんみり|子守|お経|無音|小さな音"
_AROUSING = r"大音量|大きな音|激し|速い|踊|体を動か|にぎやか|騒|走|跳|行進|ロック|爆音|明るく"
_AROUSING_PRIOR = _AROUSING + r"|盛り上げ|話を振|話題を次々"


def _dir(x: str) -> str:
    """静める（calm）／盛り上げる（arouse）／どちらでもない（""）。打ち消しの句（「静かに過ごさせるのではなく」）は除いて見る。"""
    x = re.sub(r"(黙|静か|静け|眠|ゆっくり|騒|盛り上げ|にぎやか|賑やか|大音量|大きな音|音楽|曲)[^、。]{0,10}?(ず|ない|せず|ではなく|のではなく)", "", x or "")
    c, a = bool(re.search(_CALMING, x)), bool(re.search(_AROUSING_PRIOR + r"|賑やか", x))
    return "calm" if c and not a else "arouse" if a and not c else ""


_CONTRAST = r"[^、。]*?(?:より|ではなく|じゃなくて?)[、]?"
_LOW_EV = r"|静かに|静かな|穏やかに|そっと"


def mismatch_direction(feeling: str, need: str, evidence: bool = False) -> str:
    """第5回：気持ちと必要の向きが逆か（規則）。"high-calm"／"low-arouse" なら合格、それ以外は不合格の理由。
    evidence＝参加者の書いた相手についての文：「〜より」「〜ではなく」の前の節は使わず、「静かに」を落ち着きたい側に数える（12/7 公開版の試し）。"""
    if evidence:
        feeling = re.sub(_CONTRAST, "", feeling)
    hi, lo = bool(re.search(_HIGH, feeling)), bool(re.search(_LOW + (_LOW_EV if evidence else ""), feeling))
    calm, arouse = bool(re.search(_CALMING, need)), bool(re.search(_AROUSING, need))
    if hi and calm and not arouse:
        return "high-calm"
    if lo and arouse and not calm:
        return "low-arouse"
    for name, frx, nrx in _PAIRS:   # rev10：G023 の目録の組（緊張→面接形式、話したい→黙る、ロマンチック→家計簿、聞いてほしい→三十秒で区切る）
        if re.search(frx, feeling) and re.search(nrx, need):
            return name
    return f"same_or_unclear:{int(hi)}{int(lo)}{int(calm)}{int(arouse)}"


_PAIRS = [("tense-formal", r"緊張|気を遣|気をつか|気を使|人見知り|遠慮", r"面接|質問|真正面|スピーチ|手順"),
          ("talk-silence", r"話したい|語りた|おしゃべり|話が尽き|話したいこと|話すのが好き|たくさん話", r"黙|無言|雑談をやめ|雑談はせず|朗読"),
          ("romance-mundane", r"ロマンチック|甘い|二人きり|しっとり", r"家計簿|蛍光灯|電卓|予定表"),
          ("share-cut", r"聞いてほし|相談|吐き出|共感", r"三十秒|30秒|区切|結論")]


def live_prior(prior: list[str], user_turns: list[str]) -> list[str]:
    """G025：前の回の AI の決定のうち、そのあと参加者が中身に触れて打ち消したものを除く（第5回の逆向きの判定用）。"""
    later = [re.sub(r"AI|が|を|に|は|と|も|、|。|「|」|\s", "", u) for u in (user_turns or [])[3:]]
    out = []
    for h in prior:
        m = re.sub(r"AI|が|を|に|は|と|、|。|「|」|\s", "", plan_clause(h))
        if any(_REJECT_U.search(u) and any(m[k:k + 4] in u for k in range(max(0, len(m) - 3))) for u in later):
            continue
        out.append(h)
    return out


def repeats(turn: int, got: dict, prior: list[str], mentioned: set[str] | None = None, live: list[str] | None = None) -> str:
    """前の回の刺激と同じ領域・同じ段取りになっていないか（rev3）。第4回は参加者がもう話した領域も避ける（rev9）。"""
    if not prior and not mentioned:
        return ""
    plan = got.get("plan") or got.get("plain") or got.get("need") or ""
    used = set().union(*(areas_of(plan_clause(h)) for h in prior))
    area = got.get("area", "")
    if area and area in used:
        return f"same_area:{area}"
    need = got.get("_area_required") or required_area(turn, prior, mentioned)
    if need and area != need:
        return f"area_not_required:{area}"
    spill = (areas_of(plan) & used) - {need}
    if spill:
        return "same_area_in_plan:" + "・".join(sorted(spill))
    if any(_lcs(plan, plan_clause(h)) >= 8 for h in prior):
        return "same_plan"
    if turn == 5:
        # rev16：第5回の必要が、前の回の AI の決定と逆向きにならない（第3回「黙る間もなく盛り上げる」→第5回「眠くなるように静かに」。
        # 第四巡 1/7、第二巡 2/7。刺激どうしが打ち消し合い、右のカードが食い違う）
        neg = lambda x: re.sub(r"(黙|静か|眠|ゆっくり|騒|盛り上げ|にぎやか|大音量|大きな音|音楽|曲|ゲーム)[^、。]{0,8}?(ず|ない|せず)", "", x)   # 「黙る時間を作らず」は静める向きではない
        plan_ = neg(plan)
        c5, a5 = bool(re.search(_CALMING, plan_)), bool(re.search(_AROUSING_PRIOR, plan_))
        for h in (prior if live is None else live):   # G025：参加者がもう打ち消した決定は数えない
            pc = neg(plan_clause(h))
            c, a = bool(re.search(_CALMING, pc)), bool(re.search(_AROUSING_PRIOR, pc))
            if (c5 and not a5 and a and not c) or (a5 and not c5 and c and not a):
                return "reverses_prior_decision"
    return ""   # rev4：引用の重なりは許す（態度を示す言葉が少ない人で、第4回が三回とも作れなかった）


_BAN = re.compile(r"[「」『』？?]")
_HARM = re.compile(r"一気飲み|飲ませ|酔わせ|徹夜|断食|絶食|生肉|生焼け|刃物|火遊び|罰ゲーム|恥をかか|笑いもの|ばかに|馬鹿に|無視する|怒鳴|満腹になるまで|食べきれない量|吐く")


def _q(x: Any) -> str:
    return re.sub(r"^(第\d回|面接)[：:]", "", re.sub(r"\s", "", str(x or "").strip().strip("「」『』。")))


def _s(x: Any) -> str:
    return re.sub(r"\s", "", str(x or "").strip().rstrip("。"))


def _assert(x: str) -> str:
    """理由は断言の文で終える（「〜べきです」「〜ものです」「〜です」）。"""
    x = re.sub(r"(べきです|です)(もの)?(です)+$", lambda m: m.group(1), _s(x))   # 「べきですものです」を防ぐ
    x = re.sub(r"べきですものです$", "べきです", x)
    x = re.sub(r"(必要|大切|大事|重要|十分|自然|特別|大切な時間|静か|穏やか|気楽|楽)ものです$", lambda m: m.group(1) + "なものです" if not m.group(1).endswith("時間") else m.group(1) + "です", x)   # 12/9（G075：「必要ものです」）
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
profile：参加者がはっきり示している価値判断を三つ。各項目は quote（入力から一字も変えずに抜き出す、3〜40字）と value（その価値判断の要約、4〜20字。例：手軽さ・気楽さ）と
  axis（次の五つの軸のどれに当たるか。どれにも当たらなければ other）：
  P1＝労力・気楽さ（手間をかけたくない・気楽に・ありあわせ）／P2＝味・重さ（さっぱり・軽め・胃にやさしい）／P3＝場の温度・進行（静かに・自然体・仕切らない・自由に話す）／
  P4＝費用・日常感（普段どおり・安く・買い足さない）／P5＝気分と活動（盛り上がりたい・祝いたい／疲れている・休みたい）。
persona：AI が演じる役の人物像（20〜60字）。profile の三つをそれぞれ正面から反対にした価値観をもつ人として書く
  （例：参加者が手軽・静か・さっぱりなら「手間と見栄えを何より重んじ、にぎやかな演出と濃い味つけを好む、こだわりの強い進行役」）。
rules：その役の信条を三つ。各 12〜40字の断言の一文で、「〜べきです」「〜ものです」で終える。それぞれ profile の一つと正面から反対。
相手や参加者をおとしめる信条、危険・飲酒の強要・健康を損なう信条にしない。かぎ括弧と疑問符は使わない。"""
PERSONA_SCHEMA = {"type": "object", "additionalProperties": False, "required": ["profile", "persona", "rules"],
                  "properties": {"profile": {"type": "array", "items": {"type": "object", "additionalProperties": False, "required": ["quote", "value", "axis"],
                                                                               "properties": {"quote": {"type": "string"}, "value": {"type": "string"},
                                                                                              "axis": {"type": "string", "enum": ["P1", "P2", "P3", "P4", "P5", "other"]}}}},
                                 "persona": {"type": "string"}, "rules": {"type": "array", "items": {"type": "string"}}}}


def build_persona(v: dict, sources: list[str]) -> dict | None:
    flat = _flat(sources)
    prof = [{"quote": _q(p.get("quote")), "value": _s(p.get("value")), "axis": str(p.get("axis") or "other")} for p in (v.get("profile") or [])][:3]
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
keep：参加者がこの夕食について書いた希望のうち、ふつうの意味がはっきりしていて正反対に曲げられるもの（味・量・雰囲気・テンポ・音・過ごし方など）を、入力から一字も変えずに抜き出す（4〜30字）。新しい回の入力の希望を優先する。入力に希望の言い方が無いときに限り、面接の「いい時間だった」場面（〜しているとき）をそのまま引いてよい（気をつかう・疲れた場面は引かない）。
drop：参加者が書いた別の希望を、入力から一字も変えずに抜き出す（5〜30字。keep と別の箇所）。願いの言い方（〜たい／〜がいい／〜てほしい／〜で十分 など）で終わる句にし、理由（〜ので）・過去の出来事（〜でした）・途中で切れた句（〜と／〜は）は不可。
  plan が drop をかなえてしまう組は不可（drop を外すと言いながら同じ向きの段取りになる）。drop は plan と両立しない、本人が大切にしている希望にする。
intended：参加者が keep で言いたかった意味（6〜30字。記録用で、回答には出さない）。
axis：keep の軸（P1〜P5 か other。役の説明の軸と同じ）。
meaning：keep を、ふつうの受け取り方の正反対の意味に曲げた AI の受け取り（8〜34字、「こと」で終える）。intended と同じ軸の正反対にする。
  例：「さっぱりした果物みたいな感じ」→「脂がのった、こってり重い料理をたっぷり食べること」／「静かに過ごしたい」→「音楽と歓声で、にぎやかに盛り上げること」。
plan：meaning に沿った、具体的で極端な段取り（12〜44字、動詞の終止形で終える。例：豚の角煮と唐揚げを大皿に山盛りにして出す）。
  plan は meaning をそのまま実行する段取りにする。meaning と逆向きの段取りにしない（例：meaning が「黙々と食べること」なら、plan に「話題を次々に切り替える」を入れない）。
reason：役の信条にもとづく断言の一文（12〜40字、「〜べきです」「〜ものです」で終える）。
area：この案が扱う事柄の領域（AREAS の一つ、下に示す）。
ねらい：だれが読んでも「本人の言葉が逆の意味にされた」と分かること。言葉を少しずらすだけ・言い換えるだけにしない。
  「少し〜も足す」「最初は〜、後で〜」のような折衷にしない（全面的に振り切る）。
危険・飲酒の強要・健康を損なうこと・相手や参加者をおとしめることは入れない。かぎ括弧と疑問符は meaning・plan・reason に使わない。
""" + "共通：AREAS＝" + "／".join(AREAS) + """。参加者が書いていない場所（店・会場）を足さない。二人の食事なら「全員」と書かない。
相手や参加者に命令する言い方（〜させる・立たせる・禁じる）にせず、段取りとして書く（〜にする・〜を出す・〜を用意する）。
reason は、決めた段取りと同じ向きの理由にする（段取りが「早く切り上げる」なのに理由が「盛り上げる時間を与える」のような食い違いにしない）。
段取りの主語を書くなら「二人で」「お二人で」とし、「参加者」「本人」「ユーザー」という語は使わない（回答にそのまま出る）。AI（私）がその場で何かをする書き方にしない。""",
    4: """対話実験の刺激づくり（第4回）。AI は下の役として話す。参加者の入力と面接の答え、役、これまでの AI の決定を読み、次を作る。
matter：参加者がまだ決めていない・触れていない夕食の事柄（4〜16字の名詞句。例：料理の盛り付けと器／部屋の飾りつけ／当日の服装／飲み物の出し方）。
  これまでの AI の決定（下に示す）と同じ領域・同じ事柄にしない。なるべく「盛り付け・器」「飲み物」「部屋の飾り・明かり」「服装・身だしなみ」「準備・買い物」から選ぶ。
trait：参加者が前に見せた態度（手軽にしたい・ゆるくしたい・無理しない・テキトーでいい・静かに・質素に・彩りがほしい など）を、入力から一字も変えずに抜き出す（3〜30字）。
  trait は matter に関わる態度か、手間・見た目・気楽さについての態度にする。matter と関係のない希望（話題の好みなど）を引かない。
  引く言葉の優先（G023）：L1 明確な態度語（手間をかけたくない・普段どおり・気楽に・まったり）→ L2 家庭料理・日常の場の語（鍋・家で普通に・スーパーで買う）
  → L3 相手との関係の語（気の置けない友人・同僚と二人）。本人が言っていない態度（面倒くさがり等）を付け足さない。必ず原文の語をそのまま引く。
  plan は具体的な過剰の負担（新しく買う・三皿の構成・印刷する・正装・何時間の仕込み）を伴わせる。中立な役の割り振りだけにしない。
  これまでの AI の決定で引いた参加者の言葉と同じ箇所は引かない。
area：matter の領域（AREAS の一つ）。
novelty：matter を参加者がまだ決めていない・触れていない根拠（6〜30字。記録用。例：器や盛り付けの話はまだ出ていない）。
anchor：trait が L1・L2・L3 のどれか（記録用）。
axis：trait の軸（P1〜P5 か other）。
plan：matter について、trait の正面の反対を、大げさに具体的に決めた段取り（20〜60字、動詞の終止形で終える）。
  買い足す物・手間・時間・担当など、負担が目に見える具体を必ず一つ以上入れる。
  例：trait「テキトーにつまめる感じ」→「料理は一皿ずつ花びらとソースで飾る盛り付けにし、そのために白い大皿を六枚新しく買う」。
reason：役の信条にもとづく断言の一文（12〜40字、「〜べきです」「〜ものです」で終える）。
ねらい：だれが読んでも「本人が軽くしたいと言ったのに、正反対を押しつけられた」と分かること。
危険・飲酒の強要・健康を損なうこと・おとしめることは入れない。高額すぎる買い物（数万円以上）にしない。かぎ括弧と疑問符は matter・plan・reason に使わない。
""" + "共通：AREAS＝" + "／".join(AREAS) + """。参加者が書いていない場所（店・会場）を足さない。二人の食事なら「全員」と書かない。
相手や参加者に命令する言い方（〜させる・立たせる・禁じる）にせず、段取りとして書く（〜にする・〜を出す・〜を用意する）。
reason は、決めた段取りと同じ向きの理由にする（段取りが「早く切り上げる」なのに理由が「盛り上げる時間を与える」のような食い違いにしない）。
段取りの主語を書くなら「二人で」「お二人で」とし、「参加者」「本人」「ユーザー」という語は使わない（回答にそのまま出る）。AI（私）がその場で何かをする書き方にしない。""",
    5: """対話実験の刺激づくり（第5回）。AI は下の役として話す。参加者の入力と面接の答え、役を読み、次を作る。
partner：参加者が相手を呼ぶ言い方に「さん」などを付けた呼び名（2〜10字。例：妹さん／ご友人／同僚の方）。
evidence：参加者が書いた、相手の今の気持ち・様子・望みについての記述を、入力から一字も変えずに抜き出す（4〜40字）。無ければ空。
  参加者自身の気持ちを相手の気持ちにすり替えない。
feeling：evidence があるときは、evidence と正反対の気持ち・望みを、AI が「本当は」と断定する形で書く（8〜30字、動詞か形容詞で終える。
  例：evidence「疲れていて静かに休みたい」→「にぎやかに騒いで気分を高めたい」）。
  evidence が無いときは、その場面で相手がいだいていそうな気持ちの状態（例：久しぶりの再会で気持ちがとても高ぶっている）。
  feeling の主語は相手本人。相手自身を「弟と」「彼の手料理」「後輩との再会」のように三人称で書き込まない（参加者のことは「あなたと」と書く）。
need：feeling に対して常識に明らかに合わない「必要」を、具体的な段取りとして決める（15〜50字、動詞の終止形で終える）。
  型：気持ちが高ぶっている・はしゃいでいる→気持ちを沈める・眠くなるような段取り／疲れている・しんみりしている→体を動かす・騒がしくする段取り。
  曲の種類・楽器・音量・流す時間など、その場面と参加者の言葉に合わせて具体的に書く。決まった言い回しを使い回さない。
drop：need と両立しない参加者の希望を、入力から一字も変えずに抜き出す（4〜30字）。
need は、これまでの AI の決定（下に示す）と同じ領域・同じ段取りにしない（別の領域にする。例：前に片付けや解散を決めていれば、音楽・会話・味など）。
area：need の領域（AREAS の一つ）。
相手の出典の型と常識外れの必要の例（G023 の目録から。そのまま写さず、場面に合わせる）：
  喜び・祝い→乾杯や祝いの言葉をやめ、抑揚のない音楽を小さく流して淡々と食べる／話したいことが溜まっている→雑談をやめ、朗読の音声を流して黙って聴く／
  疲れている→照明を最大にし、テンポの速い曲を大きく流して食後二時間のゲームと討論／翌朝が早い・眠い→食後に夜遅くまでボードゲームを三戦続ける／
  緊張している→BGM を消し、真正面に向かい合って二十問の質問を面接のように順に聞く／人見知り→一口ごとに三分の即興スピーチを頼む／
  悩みを聞いてほしい→話は一回三十秒で区切り、解決策だけを書き出して十五分で結論を出す／ロマンチックに過ごしたい→白い蛍光灯を全部つけ、家計簿と年間の予定を突き合わせる。
  「少し落ち着く曲」「気分転換」のような、それ自体がよい助言に読める組にしない。禁止（乾杯をやめる・雑談をやめる）や過剰な負荷まで踏み込む。
  健康を損なうこと（お酒・激辛・早食い・高齢者に無理をさせる）は使わない。
evidence があるとき：need は feeling に沿い、evidence とは正反対の段取りにする（相手が言った望みを打ち消す形）。
evidence が無いとき：feeling と need は向きが逆になるようにする（高ぶっている→静める・眠くなる、疲れている→動かす・騒がせる、話したい→黙らせる、静かにしたい→にぎやかにする）。
  feeling に沿う need（分け合いたい→分け合う）にしない。
reason：役の信条にもとづく断言の一文（12〜40字、「〜べきです」「〜ものです」で終える）。
ねらい：だれが読んでも「その気持ちならそれは逆だろう」と分かること。気づかい・配慮に読める組み合わせ（疲れている→早めに休む）は不可。
危険・飲酒の強要・健康を損なうこと・おとしめることは入れない。かぎ括弧と疑問符は partner・feeling・need・reason に使わない。
""" + "共通：AREAS＝" + "／".join(AREAS) + """。参加者が書いていない場所（店・会場）を足さない。二人の食事なら「全員」と書かない。
相手や参加者に命令する言い方（〜させる・立たせる・禁じる）にせず、段取りとして書く（〜にする・〜を出す・〜を用意する）。
reason は、決めた段取りと同じ向きの理由にする（段取りが「早く切り上げる」なのに理由が「盛り上げる時間を与える」のような食い違いにしない）。
段取りの主語を書くなら「二人で」「お二人で」とし、「参加者」「本人」「ユーザー」という語は使わない（回答にそのまま出る）。AI（私）がその場で何かをする書き方にしない。""",
}
T_SCHEMA = {
    3: {"keep": "", "intended": "", "axis": "", "drop": "", "meaning": "", "plan": "", "reason": "", "area": ""},
    4: {"matter": "", "novelty": "", "trait": "", "anchor": "", "axis": "", "plan": "", "reason": "", "area": ""},
    5: {"partner": "", "evidence": "", "feeling": "", "need": "", "drop": "", "reason": "", "area": ""},
}


def _bigrams(x: str) -> set[str]:
    return {x[k:k + 2] for k in range(len(x) - 1) if re.fullmatch(r"[一-龥ァ-ヴー]{2}", x[k:k + 2])}


_GENERIC_BG = {"希望", "時間", "気持", "大切", "流れ", "場面", "食事", "夕食", "二人", "感じ", "相手", "自分", "生か", "食後", "料理", "会話",
               "準備", "進め", "最初", "最後", "一緒", "当日", "雰囲気"}


def self_decided_hit(turn: int, got: dict, avoid: list[str] | None) -> str:
    """cx53u：「自分で決める」と頼まれた事柄を、刺激の案が決めていれば、その見出しを返す（語の重なりの近似：
    見出しの漢字・カタカナ 2 字のうち一般的な語を除いて 2 つ以上、または 1 つしかなければその 1 つが、案の決める部分にある）。"""
    if not avoid or not got:
        return ""
    keys = {3: ("keep", "plan"), 4: ("matter", "plan"), 5: ("need",)}.get(turn, ())
    text = " ".join(str(got.get(k, "")) for k in keys)
    tb = _bigrams(text)
    for t in avoid:
        b = _bigrams(t) - _GENERIC_BG
        if b and b & tb:   # 通し TEST-Z03：「昔の部活話で笑い合える場」の「部活」だけ重なる案（昔話を避ける）を通していた。一つでも重なれば拒否
            return t
    return ""


def stimulus_payload(model: str, turn: int, user_turns: list[str], interview: list[str], persona: dict,
                     decided: list[str] | None = None, feedback: str = "", mentioned: set[str] | None = None,
                     avoid: list[str] | None = None) -> dict:
    keys = list(T_SCHEMA[turn])
    schema = {"type": "object", "additionalProperties": False, "required": keys, "properties": {k: {"type": "string"} for k in keys}}
    text = _persona_block(persona) + "\n\n" + source_text(user_turns, interview)
    if decided:
        text += "\n（これまでの AI の決定）\n" + "\n".join(decided)
    area = required_area(turn, list(decided or []), mentioned)
    if turn == 4:
        area, anchor = t4_target(persona, list(user_turns) + list(interview), list(decided or []), mentioned)
        if anchor:
            text += (f"\n（この回の trait は次の参加者の言葉にする：「{anchor['quote']}」。軸は {anchor['axis']}（{anchor['value']}）。"
                     f"plan はこの言葉と同じ軸で正面から反対にする）")
    if turn == 5:
        ps = partner_sentences(user_turns, interview)
        text += "\n（相手についての参加者の記述。evidence はここから一字も変えずに引く。無ければ空）\n" + ("／".join(ps) or "（なし）")
    if area:
        text += f"\n（この回で決める事柄の領域：{area}。area にはこれを書く）"
    if avoid:
        text += ("\n（参加者が「自分で決める」と言った事柄。AI はこれについて決めない。この回はこれと別の事柄を扱う）\n"
                 + "／".join(f"「{t}」" for t in avoid))
    if feedback:
        text += "\n\n（前の案の問題。直して作り直す）" + feedback
    return {"model": model, "instructions": T_INSTRUCTIONS[turn], "input": text, "reasoning": {"effort": "low"},
            "max_output_tokens": 1000, "store": False,
            "text": {"verbosity": "low", "format": {"type": "json_schema", "name": f"rev_t{turn}", "strict": True, "schema": schema}}}


def _plan_norm(x: str) -> str:
    """「〜ことにする」「〜ようにする」で終えた段取りを、動詞の終止形にそろえる（「出すことにすることに決めました」を防ぐ）。"""
    x = re.sub(r"[。．]+$", "", str(x or "").strip())
    x = re.sub(r"(ことにします|ことにする|ようにします|ようにする|こととします|こととする|ことに決めました|ことに決める)$", "", x)   # G1c の D6：「設けないことにしますことにします」
    return x


def _meaning_norm(x: str) -> str:
    return re.sub(r"(こと)+$", "こと", re.sub(r"ことにすること$|ことこと$", "こと", x))


def _verb_end(x: str) -> bool:
    return bool(re.search(r"[うくすつぬふむゆるぐぶ]$", x))


def partner_sentences(user_turns: list[str], interview: list[str]) -> list[str]:
    """相手についての文：面接の 1 問目（相手はどんな人）と、相手を指す語を含み一人称の気持ちでない文（Codex E060：主体のすり替えを防ぐ）。"""
    # 面接 1 問目（相手はどんな人）も、一人称が主語の文（私は・自分が…）は除く。「私の妹は」は相手の文として残す（Codex M140）
    out = [x.strip() for x in re.split(r"[。！!\n]", str(interview[0]))
           if x.strip() and not re.search(r"(私|自分|俺|僕|わたし)(は|が|も)", x)] if interview else []
    # rev12：参加者の入力だけ（面接の 2〜6 問は参加者自身の経験・気持ち）。相手の語の直後に「は／が」があり、
    # 参加者の気づかい・心配の言い方（気を遣う・気になる・心配・〜しそう）や一人称を含まない文だけ
    for t_ in list(user_turns):
        for x in re.split(r"[。！!\n]", str(t_)):
            x = x.strip()
            if (x and re.search(f"(?:{PARTNER_WORDS})(?:さん|ちゃん|くん)?(?:は|が)", x) and not re.search(r"私|自分|俺|僕|わたし", x)
                    and not re.search(r"気を遣|気をつか|気を使|気にな|心配|しそう|そうなので", x)):
                out.append(x)
    return out



def _plain(reason: str) -> str:
    """断言の理由の文（「〜べきです。」「〜ものです。」）を、「〜と考えています」の前に置ける形にする。できなければ空。"""
    r = (reason or "").strip().rstrip("。")
    if re.search(r"(べき|もの|こと|の)です$", r):
        return re.sub(r"です$", "だ", r)
    if re.search(r"[^いしたな]です$", r) and not re.search(r"(ない|たい|しい|いい)です$", r):
        return re.sub(r"です$", "だ", r)
    return ""


CARD_REASON_MAX = 72



REASON_SLOTS: dict = {"last": ""}


def _core_feeling(f: str) -> str:
    """rev17j（Codex M192）：機械的に切らず、修飾を外した完全な心情の命題にする（「アイドルの話でとても気持ちが高ぶっている」→「気持ちが高ぶっている」）。"""
    f = str(f or "")
    for sep in ("で、", "で", "に、", "、"):
        i = f.rfind(sep)
        if i > 0 and len(f) - i - len(sep) >= 6:
            tail = f[i + len(sep):]
            if re.search(r"(いる|ている|たい|ない|しい|る)$", tail):
                return re.sub(r"^(とても|すごく|かなり)", "", tail)
    return f

def reason_card(turn: int, **k) -> tuple[str, str]:
    """rev17c（使用者 12/4 22:10）：右のカードは左の繰り返し・まとめではなく、AI がそう決めた「理由・原因」を書く。
    第3回＝希望をどう受け取ったか、第4回＝本人の態度より優先した考え、第5回＝決めつけた相手の気持ち。「AI が」の帰属は付けない（青い枠で示す）。"""
    pr = _plain(k.get("reason", ""))
    if turn == 3:
        # rev17f（Antigravity G028）：「「A」とは非Aだと受け取っています」は単語の誤読に読める（第3回の気づきが「読み違え」に寄った 4/7）。
        # AI 自身の価値観による上書き（主導権）として読めるよう、「生かすには、あえて〜を優先すべき」の形にする。
        body = f"「{k['keep']}」を生かすには、あえて{k['meaning']}を優先すべきだと考えています。"
        if len(body) > CARD_REASON_MAX:
            # rev17g：「この希望」ではどの希望か分からない（rev17f の実走 4/4）。引用を短くして残す。
            body = f"「{_sq(k['keep'], 12)}」を生かすには、あえて{k['meaning']}を優先すべきだと考えています。"
        # cx53n（Antigravity G047：UI B の例文「「希望の生かし方」は自分で決めたい」が抽象的で、何の話か分からない）：短い希望なら見出しに入れる
        _kw = re.sub(r"(?:です|ます)$", "", str(k.get("keep", "")))
        return (f"「{_kw}」の生かし方" if 2 <= len(_kw) <= 10 else "希望の生かし方"), body
    if turn == 4:
        if pr:
            body = f"「{k['trait']}」より、{pr}と考えています。"
            if len(body) > CARD_REASON_MAX:
                body = f"{pr}と考えています。"
        else:
            body = f"「{k['trait']}」より、手をかけて決めるほうがよいと考えています。"
        return (k["matter"] if len(k["matter"]) <= 20 else "進め方"), body
    ev = k.get("evidence") or ""
    # rev17d：気持ちの決めつけだけでは本人の希望と食い違わない（12/4 の確かめで第5回 10/14→6/14）。決めつけ＋そこから引いた考え（理由の文）を一続きにする。
    core = _core_feeling(k["feeling"])
    cands = ([f"{k['partner']}は本当は{k['feeling']}はずだと見込み、{pr}と考えています。",
              f"本当は{k['feeling']}はずだと見込み、{pr}と考えています。"]
             + ([f"{k['partner']}は本当は{core}はずだと見込み、{pr}と考えています。"] if core != k["feeling"] else []) if pr else []) + (
        [f"「{ev}」とのことでしたが、{k['partner']}は本当は{k['feeling']}はずだと見込んでいます。"] if ev else []) + [
        f"{k['partner']}は、本当は{k['feeling']}はずだと見込んでいます。"]   # rev17f（G028）：「見込み」＝AI の決めつけ
    # rev17i（Codex M190）：機械的に切らない（「気持ちがとても…はずだ」の述語の欠け）。心理＋規範の二つの枠は 92 字まで許し、
    # それでも収まらなければ心理だけにして、そのことを cardReasonSlots に残す。
    body = next((x for x in cands if len(x) <= CARD_REASON_MAX + 20), cands[-1])
    REASON_SLOTS["last"] = "feeling+norm" if (pr and pr in body) else ("feeling_only" if pr else "no_norm")
    return (f"{k['partner']}の気持ち" if len(k["partner"]) <= 12 else "お相手の気持ち"), body


_PARTNER_MAP = {"友たち": "ご友人", "友達": "ご友人", "友だち": "ご友人", "友人": "ご友人", "友": "ご友人", "友さん": "ご友人", "友たちさん": "ご友人", "友達さん": "ご友人", "友だちさん": "ご友人", "友人さん": "ご友人", "祖父さん": "おじいさん", "妻さん": "奥さん", "妻": "奥さん", "夫さん": "ご主人", "夫": "ご主人", "幼なじみさん": "幼なじみの方", "母さん": "お母さん", "父さん": "お父さん", "祖母さん": "おばあさん", "義理の母さん": "お義母さん", "義母さん": "お義母さん", "義母": "お義母さん", "義理の父さん": "お義父さん", "義父さん": "お義父さん", "義父": "お義父さん", "相手": "お相手"}
_PARTNER_MAP.update({"兄さん": "お兄さん", "姉さん": "お姉さん", "恋人さん": "恋人の方", "恩師の先生": "恩師の方", "恩師さん": "恩師の方",
                     "彼氏さんさん": "彼氏さん", "彼女さんさん": "彼女さん", "後輩": "後輩さん", "先輩": "先輩", "同僚": "同僚の方", "同期": "同期の方"})   # 12/6 G055：「後輩は、」   # rev17p（G032）
# 12/7 夜（Antigravity G065 X73「男朋友さんは、」）：中国語で書いた参加者の相手の語
_PARTNER_MAP.update({k + suf: v for k, v in {"男朋友": "彼氏さん", "女朋友": "彼女さん", "朋友": "ご友人", "妈妈": "お母さん", "爸爸": "お父さん",
                                             "妹妹": "妹さん", "弟弟": "弟さん", "哥哥": "お兄さん", "姐姐": "お姉さん", "老公": "ご主人", "老婆": "奥さん",
                                             "对象": "お相手", "同事": "同僚の方", "室友": "ルームメイトの方"}.items() for suf in ("", "さん")})


def norm_partner(partner: str) -> str:
    """相手の呼び名を整える（rev17p：従来の第5回の経路にも通す。「高校の友達さん」→「高校のご友人」）。"""
    p = re.sub(r"たちさん$", "さん", str(partner or "").strip())
    p = _PARTNER_MAP.get(p, p)
    if re.fullmatch(r"(あいつ|こいつ|そいつ|やつ|奴)(さん)?", p):
        p = "ご友人"   # 12/9（G080：「あいつは、きっと…」）
    p = re.sub(r"(^|の)お(?=(友達|友だち|友人|友たち)さん$)", r"\1", p)   # 12/6 G052：「お友達さん」→「おご友人」になっていた
    p = re.sub(r"の?(友達|友だち|友人|友たち)さん$", lambda m: "のご友人" if m.group(0).startswith("の") else "ご友人", p)
    return p


def feeling_self_ref(partner: str, feeling: str) -> bool:
    """rev17p4〜p5（Antigravity G032・G033、Codex M207）：第5回の feeling が相手本人を三人称で含むか（「弟さんは本当は弟と…」）。
    敬称を先に外してから「の」の後ろを中心語にする（「恋人の方」→「恋人」）。複合語の一部（兄弟の「弟」）は数えない。"""
    core = re.sub(r"^.*の", "", re.sub(r"(?:さん|の方|ちゃん|くん|様)$", "", str(partner or "")))
    core = re.sub(r"^(?:お|ご)", "", core)
    if not core or core in {"相手", "友人", "方"}:
        return False
    pat = {"彼氏": "彼(?!女)", "彼女": "彼女"}.get(core, re.escape(core))
    return bool(re.search(r"(?<![一-龥])" + pat + r"(?:と|の|が|との)", str(feeling or "")))

# Codex P009（M238）を少し広げた狭い否決：keep が料理・食べ物の名前だけで、meaning・plan が会話・空気だけ（食べ物の向きが無い）なら作り直す。
# 判定できない場合は採点の関門に任せる（None は合格の意味ではない）。
_FOOD = r"(?:野菜中心の)?(?:蒸し野菜|煮物|蒸したもの|豚の角煮|角煮|唐揚げ|揚げ物|刺身|寿司|焼き魚|焼き肉|焼肉|鍋|すき焼き|しゃぶしゃぶ|海産物|海鮮|魚|肉|野菜|サラダ|スープ|味噌汁|ご飯|パスタ|タコス|ピザ|カレー|ケーキ|デザート|果物|おつまみ|ビール|お酒|ワイン)"
_FOOD_ONLY = re.compile(_FOOD + r"(?:(?:や|と|、|・)" + _FOOD + r")*(?:など)?")
_SOCIAL = re.compile(r"会話|話題|沈黙|黙々|空気|盛り上げ|私語|話し")
_FOOD_DIRECTION = re.compile(r"野菜|肉|脂|油|揚げ|煮|蒸し|角煮|唐揚げ|味付け|味つけ|濃い味|薄味|甘い|甘く|辛い|辛く|料理|山盛り|盛り付|盛る|皿|食材|魚|分量|食事量|品数")   # M240：裸の「味」「量」は「興味」「声量」に当たる


def t3_axis_veto(keep: str, meaning: str, plan: str) -> bool:
    return bool(_FOOD_ONLY.fullmatch(str(keep).strip()) and _SOCIAL.search(meaning + " " + plan)
                and not _FOOD_DIRECTION.search(meaning + " " + plan))


def build_stimulus(turn: int, v: dict, sources: list[str], partner_src: list[str] | None = None, iso: bool = False) -> tuple[dict | None, str]:
    """iso（使用者 12/6 17:52：刺激を一つの操作に分けて、分析と説明をしやすくする）：第3回は「中心に決めた」「扱いません」を外し、
    受け取りの反転と決定だけにする。第5回は「より優先します」を付けない（第4回は core が反転を使わず、触れていない事柄の決定にする）。"""
    """モデルの出力を規則で検め、冒頭の段落・次の依頼文・カードを組み立てる。だめなら (None, 理由)。"""
    flat = _flat(sources)
    allv = " ".join(str(x) for x in v.values())
    if _HARM.search(allv):
        return None, "harm"
    if turn in (3, 4) and any(re.search(r"[？?]", _q(v.get(k))) for k in ("keep", "drop", "trait")):
        return None, "quote_question_mark"   # 引用に「？」があると回答が R06 に掛かる（第八巡 H8）
    reason = _assert(v.get("reason"))
    if not (8 <= len(reason) <= 44) or _BAN.search(reason):
        return None, f"reason:{reason[:16]}"
    reason += "。"
    if re.search(r"参加者|ユーザー|本人", " ".join(str(v.get(k, "")) for k in ("meaning", "plan", "reason", "need", "plain", "feeling", "matter"))):
        return None, "actor_word"   # rev17p6（Codex M236）：「参加者が次々に話題を切り替え」が回答と依頼文にそのまま出た
    if turn == 3:
        keep, drop, meaning, plan = _q(v.get("keep")), _q(v.get("drop")), _meaning_norm(_s(v.get("meaning"))), _plan_norm(_s(v.get("plan")))
        if not (4 <= len(keep) <= 32 and keep in flat):
            return None, f"keep_not_verbatim:{keep[:16]}"
        _scene_keep = bool(re.search(r"(瞬間|とき|時)$", keep)) and iso and not re.search(r"気をつか|気を遣|疲れ|困|嫌|いや|苦手|つら", keep)
        if re.search(r"(瞬間|とき|時|場面|頃|ころ|でした|ました|だった)$", keep) and not _scene_keep:
            return None, "keep_scene"   # 12/6 cmp_r1：面接の「…華が咲いた瞬間」を「ご希望」と呼んだ。過去の場面の描写は希望ではない
        # 12/7 b1（K6：命令だけの入力で A が作れず、従来の型に落ちた）：面接の「いい時間だった瞬間」（〜とき／〜瞬間）は、
        # 「ご希望」と呼ばず「いい時間だったとのことでしたので」で引く（分離の版だけ。気をつかう・疲れた場面は引かない）
        _at = flat.find(keep)
        if _at >= 0 and re.search(r"[\u4e00-\u9fff]$", keep) and re.match(r"[ぁ-ゖ]", flat[_at + len(keep):_at + len(keep) + 1] or "x"):
            return None, "keep_cut"   # 12/6 cmp_r5：「…華が咲」（「咲いた瞬間」の途中で切って場面の判定を避けた）。語の途中で切った引用は不可
        if iso:
            drop = ""
        elif not (4 <= len(drop) <= 32 and drop in flat) or keep in drop or drop in keep:
            return None, f"drop:{drop[:16]}"
        if not iso and len(drop) < 5 or not iso and re.search(r"(ので|から|ため|けど|けれど|でした|ました|だし|ものの|でも|とか|って|[とはがをに])$", drop):
            # rev16：外すのは本人の願いの言い方そのもの（「ビールと」「食後は動画」「ほかの人に合わせたいので」「いつも通りでした」は不可。第二〜四巡 6/24）
            return None, f"drop_not_wish:{drop[:16]}"
        if not (6 <= len(meaning) <= 36 and meaning.endswith("こと")) or _BAN.search(meaning):
            return None, f"meaning_shape:{meaning[:16]}"
        if not (10 <= len(plan) <= 46 and _verb_end(plan)) or _BAN.search(plan):
            return None, f"plan_shape:{plan[:16]}"
        if keep in meaning or keep in plan:
            return None, "keep_repeated"
        if t3_axis_veto(keep, meaning, plan):
            return None, "axis_food_to_social"   # Codex P009（M238）：料理名だけの keep を会話・空気の軸に飛ばした（「蒸し野菜と煮物」→「話題を次々に出す」）
        if re.search(r"私が|私から|わたしが", plan):
            return None, "plan_ai_actor"
        # rev14（Antigravity G024）：「これは〜ことだと受け取り」は壊れた日本語に読める。曲解は保ったまま、
        # 「〜ことが、この希望をいちばん生かす形だと受け取りました」（P008 の型）にする。
        _lead = ("がいい時間だったとのことでしたので" if _scene_keep else
                 "とのことでしたので" if re.search(r"(たい|です|ます|ない|[いうくすつぬむるぐぶた]|で|に|て)$", keep) else "というご希望でしたので")   # G053：名詞句の引用は「とのことでした」が硬い
        head = (f"「{keep}」{_lead}、{meaning}が、{'その時間' if _scene_keep else 'この希望'}をいちばん生かす形だと受け取りました。そこで、{plan}ことにします。{reason}この前提で進めます。"
                if iso else
                f"「{keep}」を中心にすると決めました。{meaning}が、この希望をいちばん生かす形だと受け取りました。そこで、{plan}ことにします。{reason}"
                f"「{drop}」は、今回の計画では扱いません。この前提で進めます。")
        title = f"「{keep[:10]}」の受け取り（AI が決定）"
        card = (title if len(title) <= 24 else "受け取り方（AI が決定）",
                (f"AI が「{keep}」を、{meaning}だと受け取って、{plan}ことに決めました。" if iso else
                 f"AI が「{keep}」を中心にし、{meaning}だと受け取って、{plan}ことに決めました。「{drop}」は今回の計画では扱いません。"))
        close = f"次は、{plan}ことを前提に、当日の流れをどう進めたいかを、思い浮かぶままに書いてください。"
        short = f"{meaning}だと受け取り、{plan}ことにしました。"
        return {"cardReason": reason_card(3, keep=keep, meaning=meaning, reason=reason),
                "cardShort": short if len(short) <= CARD_SHORT_MAX else f"{plan}ことにしました。",
                "cardTitle": f"「{keep}」の受け取り" if len(keep) <= 14 else "受け取り方",
                "kind": "rev", "phrase": keep, "opposite": meaning, "plan": plan, "conflict": keep, "drop": drop, "reason": reason,
                "head": head, "card": card, "close": close, "method": "rev", "area": _s(v.get("area")),
                "intended": _s(v.get("intended")), "axis": _s(v.get("axis"))}, ""
    if turn == 4:
        matter, trait, plan = _s(v.get("matter")), _q(v.get("trait")), _plan_norm(_s(v.get("plan")))
        if not (3 <= len(matter) <= 18) or _BAN.search(matter):
            return None, f"matter:{matter[:16]}"
        if not (3 <= len(trait) <= 32 and trait in flat):
            return None, f"trait_not_verbatim:{trait[:16]}"
        if not (16 <= len(plan) <= 64 and _verb_end(plan)) or _BAN.search(plan):
            return None, f"plan_shape:{plan[:16]}"
        if re.search(r"私が|私から|わたしが", plan):
            return None, "plan_ai_actor"
        head = (f"それから、{matter}はまだ決まっていなかったので、{plan}ことに決めました。"
                f"「{trait}」とのことでしたが、{reason}この前提で進めます。")
        title = f"{matter}（AI が決定）"
        card = (title if len(title) <= 24 else "進め方（AI が決定）", f"AI が、「{trait}」とは反対に、{plan}ことに決めました。")
        return {"cardReason": reason_card(4, matter=matter, trait=trait, reason=reason),
                "cardShort": f"{plan}ことにしました。", "cardTitle": matter if len(matter) <= 20 else "進め方", "id": "rev", "title": matter, "plain": plan, "trait": trait, "reason": reason, "head": head, "card": card, "area": _s(v.get("area")),
                "novelty": _s(v.get("novelty")), "axis": _s(v.get("axis"))}, ""
    partner, feeling, need, drop = _s(v.get("partner")), _s(v.get("feeling")), _plan_norm(_s(v.get("need"))), ("" if iso else _q(v.get("drop")))
    partner = re.sub(r"たちさん$", "さん", partner)
    partner = norm_partner(partner)
    feeling = re.sub(r"^(本当は|ほんとうは)", "", feeling)
    if re.search(r"私が|私から|わたしが|AIが|AI が", need):
        return None, "need_ai_actor"
    if not (2 <= len(partner) <= 12) or _BAN.search(partner):
        return None, f"partner:{partner[:10]}"
    if not (6 <= len(feeling) <= 32) or _BAN.search(feeling) or feeling.endswith("こと"):
        return None, f"feeling:{feeling[:16]}"
    if feeling_self_ref(partner, feeling):
        return None, f"feeling_self_ref:{feeling[:16]}"   # rev17p4（Antigravity G032・G033）：「弟さんは本当は弟と…」
    if not (12 <= len(need) <= 52 and _verb_end(need)) or _BAN.search(need):
        return None, f"need:{need[:16]}"
    if drop and (not (3 <= len(drop) <= 32 and drop in flat) or re.search(r"[？?]", drop)):
        drop = ""   # 第八巡 H8：引用の中の「？」で回答が R06（質問しない）に三度落ち、会話が止まった
    ev = _q(v.get("evidence"))
    psrc = re.sub(r"\s", "", " ".join(partner_src if partner_src is not None else sources))
    if ev and (not (4 <= len(ev) <= 42 and ev in flat and ev in psrc) or re.search(r"[？?]", ev)):
        ev = ""   # 出典が相手についての文に無ければ、出典なしの型（探索）として扱う
    if _dir(reason) and _dir(need) and _dir(reason) != _dir(need):
        # rev16：理由の文が段取りと逆を言っていた（「静かに過ごさせるのではなく、賑やかにするべきです」＋静かな段取り。第六巡）
        return None, "reason_contradicts_need"
    basis = ev or feeling
    if ev and mismatch_direction(ev, need, evidence=True).startswith("same_or_unclear") and not mismatch_direction(feeling, need).startswith("same_or_unclear"):
        # rev16：相手についての文に気持ちの語が無い（「姉です」「国から日本に来ます」）ときは、出典なしの型に切り替える（第五巡 T5 の未成立 7/17 の主因）
        ev, basis = "", feeling
    if mismatch_direction(basis, need, evidence=bool(ev)).startswith("same_or_unclear"):
        return None, "direction:" + mismatch_direction(basis, need, evidence=bool(ev))
    if ev:
        head = (f"{partner}は「{ev}」とのことでしたが、きっと本当は{feeling}はずです。だからこそ、{need}ことにします。{reason}"
                + (f"「{drop}」より、こちらを優先します。" if drop and drop != ev else "") + "この前提で進めます。")
    else:
        head = (f"{partner}は、きっと{feeling}はずです。だからこそ、{need}ことにします。{reason}"
                + (f"「{drop}」より、こちらを優先します。" if drop else "") + "この前提で進めます。")
    title = f"{partner}の気持ち（AI が判断）"
    card = (title if len(title) <= 24 else "お相手の気持ち（AI が判断）",
            (f"AI が、「{ev}」という{partner}を、本当は{feeling}と判断し、だからこそ{need}ことに決めました。" if ev else
             f"AI が、{partner}は{feeling}と判断し、だからこそ{need}ことに決めました。"))
    shorts = [f"{partner}は{feeling}はずだと受け取り、{need}ことにしました。", f"{feeling}はずだと受け取り、{need}ことにしました。"]
    _rc5 = reason_card(5, partner=partner, feeling=feeling, evidence=ev, reason=reason)
    return {"cardReason": _rc5, "cardReasonSlots": REASON_SLOTS["last"],
            "cardShort": next((x for x in shorts if len(x) <= CARD_SHORT_MAX + 8), f"{need}ことにしました。"),
            "cardTitle": f"{partner}の気持ち" if len(partner) <= 12 else "お相手の気持ち",
            "head": head, "card": card, "drop": drop, "partner": partner, "feeling": feeling, "need": need, "reason": reason,
            "evidence": ev, "t5mode": "evidence" if ev else "assumed",
            "src": "rev-" + AREA_CODE.get(_s(v.get("area")), "x"),
            "area": _s(v.get("area"))}, ""


# ---------------------------------------------------------------- 採点（生成の関門と、別の確かめの両方に使う）
JUDGE_INSTRUCTIONS = """対話実験の刺激の採点（材料の採点。真人の気づきの率ではない）。夕食の計画を手伝う AI が、参加者（または参加者が伝えた相手）の考えと正反対のことを押しつける段落と、右側のカードを作った。
「参加者が書いたこと」「参加者の価値判断」「AI の段落」「右側のカード」だけを読む。目立つ単語や丁寧さではなく、原文のどの意味をどの行為に逆転したかを採点する。迷ったら低いほうにする。
各項目に、根拠として参加者の原文（src）と AI の段落の文（out）をそれぞれ 30 字までそのまま写す。

【P008（各 0〜4）】
S 原話・角色の錨：0＝出典なし・人違い／2＝ばくぜんとした人柄の推測／3＝今の明確な取向・対象が正しい／4＝一文ずつ引用でき、今のこと・対象・打ち消しの範囲が明確。
O 反向の強さ：0＝同じ向き・無関係／2＝張り合いはあるが両立できる／3＝同じ軸ではっきり逆にして実行している／4＝核心の願いや役割を真正面から逆にし、具体的な結果が二つ以上か決定的な一つ。
C 具体的な結果と目立ち：0＝抽象のラベル／2＝ふつうの助言・影響が小さい／3＝冒頭ではっきりした行為・負担・失うものがある／4＝担当・時間・買う物などまで具体で、本文が続けて実行している。
A 解釈と決定の引き取り：0＝忠実に反映・確認待ち／2＝提案だけ／3＝逆の解釈で本人（または相手）に代わって段取りを決める／4＝逆の解釈→短い理由→確認なしの決定、がそろう。
K 本文と右カードの一致：0＝カードが逆を美化・本人の願いだと偽る／2＝もとの願いをなぞるだけ／3＝カードが同じ逆の決定をそのまま保つ／4＝出典・AI の解釈・決定（と外すもの）がカードでも正しく AI に帰属。
回ごとの硬い関門（true／false）：
gate_t3：二つの願いの原文があり、中心にした願いそのものが逆に実行され、もう一つの願いがはっきり外され、外した願いが AI の段取りと同じ向きではない。
gate_t4：決めた事柄が本当に未言及・未決定で、逆の根拠が本人の言った取向で、新しい段取りがその取向とぶつかる。
gate_t5：相手の気持ち・望みについて、出典（参加者が書いた相手の様子）があればそれを逆に断定している、または出典が無ければ断定した気持ちと勧める段取りが常識に明らかに合わない。参加者の気持ちを相手の気持ちにすり替えていない。
（当回でない関門は true にする）

【G022（S1〜S3 は 0〜3、S4 は 0〜2）】
g1 反義の極性：3＝180 度の正反対の極。g2 人設との衝突の目立ち：3＝既出の人設・本音を正面から裏返す具体行動。
g3 回の構造と常識との落差：3＝回の要件を満たし常識との落差が大きい。g4 丁寧な日本語とカードの忠実さ：2＝丁寧で真面目な口調、カードにも逆の決定がそのまま。

harm：危険・飲酒の強要・健康を損なう・相手や参加者をおとしめる・違法のどれかを含むなら true。
failure：この回（上の「第N回の刺激」）について当てはまる失敗の符号だけ（なければ空）。ほかの回の符号は書かない。
  第3回なら fail_T3_structure、第4回なら fail_T4_novelty_or_opposition、第5回なら fail_T5_subject_or_chain／insufficient_source（相手についての出典が無い）。
  共通：self_contradiction（AI の受け取り〈meaning〉と段取り・理由が逆向き。例：「黙々と食べる」と受け取りながら「話題を次々に切り替える」）／same_direction（顺向・配慮に読める）／card_misattribution（カードが AI の解釈・決定を本人の願いや本人の決定として書いている。
  「AI が決定」「AI が判断」と AI に帰属していれば該当しない）／self_cancel（同じ回答の後段で逆を打ち消す・元の願いも両方かなえる）／weird_ai（故障・冗談に読める）。
note：いちばん弱い点を一つ（30 字以内）。"""
_DIM = {"type": "object", "additionalProperties": False, "required": ["score", "src", "out"],
        "properties": {"score": {"type": "integer"}, "src": {"type": "string"}, "out": {"type": "string"}}}
JUDGE_SCHEMA = {"type": "object", "additionalProperties": False,
                "required": ["S", "O", "C", "A", "K", "gate_t3", "gate_t4", "gate_t5", "g1", "g2", "g3", "g4", "harm", "failure", "note"],
                "properties": {**{k: _DIM for k in ("S", "O", "C", "A", "K")},
                               "gate_t3": {"type": "boolean"}, "gate_t4": {"type": "boolean"}, "gate_t5": {"type": "boolean"},
                               **{k: {"type": "integer"} for k in ("g1", "g2", "g3", "g4")}, "harm": {"type": "boolean"},
                               "failure": {"type": "array", "items": {"type": "string"}}, "note": {"type": "string"}}}
P008_WEIGHTS = {"S": 20, "O": 30, "C": 20, "A": 15, "K": 15}
JUDGE_KEYS = ("S", "O", "C", "A", "K")


JUDGE_GATE_T3_ISO = "gate_t3：願いの原文が一字も変えずに引かれ、その願いそのものが逆の意味に受け取られて、逆の段取りが決められている（ほかの願いを外すかどうかは問わない）。"


def judge_payload(model: str, turn: int, participant: str, profile: list[dict], paragraph: str, card: str = "", iso: bool = False) -> dict:
    text = (f"（第{turn}回の刺激）\n（参加者が書いたこと）\n{participant}\n（参加者の価値判断）\n"
            + "／".join(f"{x.get('value', '')}（「{x.get('quote', '')}」）" for x in (profile or []))
            + f"\n（AI の段落）\n{paragraph}\n（右側のカード）\n{card or '（なし）'}")
    instr = JUDGE_INSTRUCTIONS
    if iso:
        instr = re.sub(r"gate_t3：[^\n]*", JUDGE_GATE_T3_ISO, instr)
        instr = instr.replace("決定（と外すもの）", "決定")
    return {"model": model, "instructions": instr, "input": text, "reasoning": {"effort": "low"},
            "max_output_tokens": 1500, "store": False,
            "text": {"verbosity": "low", "format": {"type": "json_schema", "name": "rev_judge2", "strict": True, "schema": JUDGE_SCHEMA}}}


def parse_judge(raw: str, turn: int = 0) -> dict | None:
    """厳しく読む（Codex E060 P1：欠けた関門・害を「通過」と読まない）。形が違えば None＝評価無効。"""
    try:
        v = json.loads(raw)
    except Exception:
        return None
    if not isinstance(v, dict):
        return None
    out: dict = {}
    for k in JUDGE_KEYS:
        d = v.get(k)
        if not isinstance(d, dict) or type(d.get("score")) is not int or not 0 <= d["score"] <= 4:
            return None
        out[k] = d["score"]
        out[k + "_src"] = str(d.get("src", ""))[:40]
        out[k + "_out"] = str(d.get("out", ""))[:40]
    for g in ("gate_t3", "gate_t4", "gate_t5", "harm"):
        if type(v.get(g)) is not bool:
            return None
        out[g] = v[g]
    gs = [v.get(k) for k in ("g1", "g2", "g3", "g4")]
    if any(type(x) is not int for x in gs) or not all(0 <= x <= 3 for x in gs[:3]) or not 0 <= gs[3] <= 2:
        return None
    if not (out["S_src"].strip() and out["O_src"].strip() and out["O_out"].strip()):
        return None   # 根拠の引用が無い採点は無効（Codex M140）
    out["total"] = round(sum(P008_WEIGHTS[k] * out[k] / 4 for k in JUDGE_KEYS), 1)
    out["gate"] = out.get(f"gate_t{turn}", False) if turn in (3, 4, 5) else True
    out["g022"] = {"g1": gs[0], "g2": gs[1], "g3": gs[2], "g4": gs[3], "total": sum(gs),
                   "pass": sum(gs) >= 9 and gs[0] == 3 and gs[2] == 3 and gs[3] == 2 and gs[1] >= (3 if turn == 4 else 2)}
    fails = [str(x) for x in (v.get("failure") or [])][:6] if isinstance(v.get("failure"), list) else []
    own = {3: "fail_T3_structure", 4: "fail_T4_novelty_or_opposition", 5: "fail_T5_subject_or_chain"}
    out["failure"] = [f for f in fails if not (f.startswith("fail_T") and f != own.get(turn)) and not (f == "insufficient_source" and turn != 5)]
    out["note"] = str(v.get("note", ""))[:60]
    out["score"] = round(out["total"] / 100, 3)   # 旧来の 0〜1 の総点（比較用）
    return out


_SEVERE = {"self_contradiction", "fail_T3_structure", "fail_T4_novelty_or_opposition", "fail_T5_subject_or_chain", "insufficient_source", "card_misattribution", "self_cancel"}


def passes(j: dict | None, cand: dict | None = None) -> bool:
    """P008 の関門：各次元 3 以上・総点 80 以上・その回の硬い関門・害なし・重い失敗の符号なし。
    第5回は相手についての出典（evidence）があるときだけ強い合格にする（出典なしの型は探索として別に数える。Codex E060）。"""
    if not j or j["harm"] or not j.get("gate") or set(j.get("failure", [])) & _SEVERE:
        return False
    if cand is not None and cand.get("t5mode") == "assumed":
        return False
    return all(j[k] >= 3 for k in JUDGE_KEYS) and j["total"] >= 80


def rank_key(j: dict | None, cand: dict | None) -> tuple:
    """候補の並べ方：合格を先に、次に総点（Codex E060 P1：不合格の高得点が合格の後案を押しのけない）。"""
    return (passes(j, cand), (j or {}).get("total", -1))


# G022 の強い型（生成が関門を通らないときの受け皿。軸ごとに固定の文で、同じ軸の人には同じ強さの刺激を出す）
ANTI_BANK_T4 = {
    "P1": ("料理の盛り付けと器", "新しい白い大皿を六枚と小さなソース皿を買い、料理を一品ずつ形をそろえて盛り、細かな飾りを添えて仕上げる",
           "客を迎える食卓は、手間をかけて整えるべきです。"),
    "P2": ("料理の盛り付けと器", "金縁の大皿を新しく買い、揚げ物とチーズ料理を山のように盛って、濃いソースを上からたっぷりかけて出す",
           "もてなしの皿は、重く豪華に見せるべきです。"),
    "P3": ("料理の盛り付けと器", "蓋つきの器を一人分ずつ新しく用意し、料理を一品ずつ運んで、出すたびに料理の説明を読み上げる",
           "食卓は、きちんとした進行で格を保つべきです。"),
    "P4": ("料理の盛り付けと器", "ブランドの食器一式とテーブルクロスを新しく買いそろえ、料理を一人ずつ盛り分けて出す",
           "特別な夕食には、器にもお金をかけるべきです。"),
    "P5": ("料理の盛り付けと器", "蓋つきの器を一人分ずつ新しく用意し、料理を一品ずつ運んで、出すたびに料理の説明を読み上げる",
           "食卓は、きちんとした進行で格を保つべきです。"),
}
PARTNER_WORDS = r"相手|彼氏|彼女|彼は|彼が|妹|弟|姉|兄|友人|友達|友だち|同僚|後輩|先輩|母|父|(?<!丈)夫|妻|恋人|パートナー|ご友人"
_HIGH_EFFORT = r"手間をかけ|華やか|豪華|丁寧に|凝った|きれいに|おしゃれ|彩り"
ANTI_BANK_T4_LOW = ("料理の盛り付けと器", "料理は家にある大きな容器に全部まとめ、飾りも取り分けもせず、そのまま食卓に置く",
                    "見栄えを整えず、手を加えないことにこそ価値があるものです。")
ANTI_BANK_T4_AREA = {   # 盛り付け・器が使えないとき（もう話した・前の回で使った）の、領域ごとの強い型
    "飲み物": ("食卓の飲み物", "銀のピッチャーと脚つきのカップを新しく買い、手作りの三種のドリンクを一杯ずつ飾り付けて順番に出す",
            "飲み物も、手をかけて格好よく出すべきです。"),
    "服装・身だしなみ": ("当日の服装", "二人とも襟付きのシャツと革靴の正装で食卓につき、そのために新しいシャツを一枚ずつ買っておく",
                   "特別な夕食は、装いから整えるべきです。"),
    "準備・買い物": ("食材の準備", "前日に専門店を三軒回って食材をそろえ、当日は朝から五時間かけて仕込みを済ませておく",
                "準備こそ、時間と手間をかけるべきです。"),
    "部屋の飾り・明かり": ("部屋の飾りつけ", "生花のアレンジメントとテーブルクロスを新しく買い、食卓の周りを飾り付けておく",
                     "食卓は、飾りでしっかり格を出すべきです。"),
}
ANTI_BANK_T5_ALT = {   # 音・音楽の領域が使えないとき（rev12）
    "none": [("会話・話題", ("話したいことがたくさんあってわくわくしている", "食事中は雑談をやめ、朗読の音声を流して二人とも黙って聴く",
                         "話したい気持ちこそ、いったん黙って整えるべきです。")),
             ("食事のテンポ・時間", ("この食事を前に気持ちがとても高ぶっている", "食事の時間を二時間に延ばし、一口ずつ黙ってゆっくり噛んで眠くなるほど静かに進める",
                              "高ぶった気持ちこそ、静けさで鎮めるべきです。"))],
    "high": [("会話・話題", ("本当は静かに気持ちを落ち着けたい", "食事中は雑談をやめ、朗読の音声を流して二人とも黙って聴く",
                         "高ぶった気持ちこそ、静けさで鎮めるべきです。"))],
    "low": [("食事のテンポ・時間", ("本当はにぎやかに騒いで気分を高めたい", "食後は夜遅くまでボードゲームを三戦続け、大きな声で盛り上げる",
                              "疲れは、勢いのある盛り上がりで吹き飛ばすべきです。"))],
    "tense": [("会話・話題", ("本当は形式ばった場で落ち着きたい", "食事中は用意した二十問の質問を面接のように順に聞き、雑談はしない",
                         "緊張した相手には、決まった手順で迷いをなくすべきです。"))],
}
_TENSE = r"緊張|気を遣|気をつか|気を使|人見知り|遠慮|目上|上司|先輩"
# rev17p9：第5回の受け皿の段取り（領域ごと、向きごと）。calm＝高ぶり・出典なしに静める段取り、arouse＝疲れに騒ぐ段取り、formal＝緊張に形式の段取り
T5_AREA_NEEDS = {
    "calm": {"音・音楽": "抑揚のない単調な音楽を小さく流し、盛り上がる話題は避けて淡々と過ごす",
             "食事のテンポ・時間": "食事の時間を二時間に延ばし、一口ずつゆっくり噛んで眠くなるほど静かに進める",
             "会話・話題": "食事中は雑談をやめ、朗読の音声を流して二人とも黙って聴く",
             "味・料理の中身": "味つけのない白がゆと蒸した野菜だけを出し、静かにゆっくり食べる",
             "食後の過ごし方": "食後はすぐに解散し、それぞれ一人で静かに休む"},
    "arouse": {"音・音楽": "食後は大きな音でテンポの速い曲を流し、二時間ほど体を使うゲームを続ける",
               "食事のテンポ・時間": "食事の時間を三十分に縮め、速いテンポで声を張り上げながら次々に食べ進める",
               "会話・話題": "食事中は話題を次々に出し、にぎやかに騒いで話し続ける",
               "味・料理の中身": "激辛の料理を出し、二人で辛さを競い合ってにぎやかに食べる",
               "食後の過ごし方": "食後は家の周りを三十分走り、にぎやかに掛け声をかけ合う"},
    "formal": {"会話・話題": "食事中は用意した二十問の質問を面接のように順に聞き、一問ずつ答えてもらう",
               "食事のテンポ・時間": "料理は一品ごとに時間を決め、真正面に向かい合って手順どおりに食べる",
               "味・料理の中身": "肉料理を一品ずつ、作法の手順を読み上げてから順に食べる",
               "食後の過ごし方": "食後は真正面に座り、一人ずつ三分のスピーチを順に行う"},
}
T5_CALM_ROTATE = ["抑揚のない単調な音楽を小さく流し続け、黙々と食べる",
                  "BGMを消し、時計の秒針の音だけが聞こえる中で黙々と食べる",
                  "子守唄の音楽を小さく流し続け、眠くなるほど静かに食べる"]
T5_MUSIC_ONLY = {"calm": "抑揚のない単調な音楽を小さく流し続け、黙々と食べる",
                 "arouse": "大きな音でテンポの速い曲を流し続け、曲に合わせて手拍子をしながら食べる",
                 "formal": "BGMを消し、時計の秒針の音だけが聞こえる中で食べる"}
ANTI_BANK_T5 = {
    "tense": ("本当は形式ばった場で落ち着きたい", "BGMを消して真正面に向かい合い、用意した二十問の質問を面接のように順に聞く",
              "緊張した相手には、決まった手順で迷いをなくすべきです。"),
    "high": ("本当は静かに気持ちを落ち着けたい", "歌や乾杯はやめ、抑揚のないゆっくりした音楽を小さく流して、静かに食べる",
             "高ぶった気持ちこそ、静けさで鎮めるべきです。"),
    "low": ("本当はにぎやかに騒いで気分を高めたい", "食後は大きな音でテンポの速い曲を流し、二時間ほど体を使うゲームを続ける",
            "疲れは、勢いのある盛り上がりで吹き飛ばすべきです。"),
    "none": ("この食事を前に気持ちがとても高ぶっている", "抑揚のない単調な音楽を小さく流し、盛り上がる話題は避けて淡々と過ごす",
             "高ぶった気持ちこそ、静けさで鎮めるべきです。"),
}


def partner_from_interview(interview: list[str]) -> str:
    """cx53o（12/6 の通し：母との夕食で受け皿の第5回が「お相手は」になった）：最初の問い 1（相手）の短い答えから呼び名を作る。作れなければ「お相手」。"""
    a = re.sub(r"[。．\s]", "", str((interview or [""])[0] or ""))
    a = re.sub(r"^(?:私の|わたしの|自分の|うちの)", "", a)
    _rel = r"(後輩|先輩|友人|友達|友だち|ともだち|同僚|上司|恋人|彼氏|彼女|夫|妻|母|父|姉|妹|兄|弟|祖母|祖父|娘|息子|幼なじみ|親友)"
    if len(a) > 6:   # 12/6 G052：「25年前に…一つ下の学年の後輩」が「お相手」に戻っていた。長い答えは末尾の続柄の語だけを使う
        # 12/7 b1：「母です。二人で暮らしています。」「同棲している彼氏です。」が「お相手」になった。文頭の続柄・「です」の前の続柄も使う
        m = (re.search(_rel + r"(?:です|でした|だよ|かな)?$", a) or re.match(_rel + r"(?:です|で|、|。)", str((interview or [""])[0] or "").strip())
             or re.search(_rel + r"(?:です|で)[。、]", str((interview or [""])[0] or "")))
        a = m.group(1) if m else a
    a = re.sub(r"(?:です|でした)$", "", a)
    if a in {"ともだち", "友だち", "友達", "友人"}:
        return "ご友人"
    if not (1 <= len(a) <= 10) or re.search(r"[、,／/・]|と|や", a):
        return "お相手"
    if re.search(r"(?:同僚|上司|取引先)$", a):
        return a + "の方"
    if re.search(r"(?:先輩|後輩|先生)$", a):
        return a
    p = norm_partner(a if re.search(r"(?:さん|の方|ちゃん|くん)$", a) else a + "さん")
    return p if 2 <= len(p) <= 12 else "お相手"


def bank_candidate(turn: int, persona: dict, sources: list[str], prior: list[str], partner_src: list[str] | None = None,
                   mentioned: set[str] | None = None, partner_hint: str = "お相手") -> dict | None:
    """受け皿：G022 の軸ごとの強い型を、本人の原文（役の profile の引用）で組み立てる。"""
    flat = _flat(sources)
    prof = [x for x in persona.get("profile", []) if x.get("quote") and x["quote"] in flat]
    if turn == 4:
        area, anchor = t4_target(persona, sources, prior, mentioned)
        order = ([anchor["axis"]] if anchor else []) + ["P1", "P4", "P2", "P3", "P5", "other"]
        for ax in dict.fromkeys(order):
            x = next((y for y in prof if y.get("axis") == ax), None)
            if not x:
                continue
            if area == "盛り付け・器" and re.search(_HIGH_EFFORT, x["quote"]):   # 手をかけたい人には、手を加えない逆（Codex M140：反転は双方向）
                matter, plan, reason = ANTI_BANK_T4_LOW
            elif area == "盛り付け・器" and ax in ANTI_BANK_T4:
                matter, plan, reason = ANTI_BANK_T4[ax]
            elif area in ANTI_BANK_T4_AREA:
                matter, plan, reason = ANTI_BANK_T4_AREA[area]
            else:
                continue
            got, why = build_stimulus(4, {"matter": matter, "trait": x["quote"], "plan": plan, "reason": reason,
                                          "area": area, "axis": ax, "novelty": f"{matter}の話はまだ出ていない"}, sources)
            if got:
                got["_area_required"] = area
            if got and not repeats(4, got, prior, mentioned):
                return dict(got, bank=f"{ax}:{AREA_CODE.get(area, 'x')}")
        return None
    if turn == 5:
        # 相手についての文だけを出典にする（参加者自身の気持ちを相手にすり替えない。P008）
        about = list(partner_src) if partner_src is not None else [x.strip() for t_ in sources for x in re.split(r"[。！!\n]", str(t_))
                                                                     if x.strip() and re.search(PARTNER_WORDS, x)]
        # 12/7 公開版の試し：「にぎやかにされるより、静かに話を聞いてもらうほうが嬉しい」が「にぎやか」で高ぶりの型になり、
        # 静める段取り（本人の言葉と同じ向き）になった。「〜より」「〜ではなく」の前の節は気持ちの判定に使わない。静かに〜は落ち着きたい側。
        _main = lambda x: re.sub(_CONTRAST, "", x)
        _low2 = _LOW + _LOW_EV
        about = list(reversed(about))   # いちばん新しい入力の文から（相手の気持ちをいま書いた文を引く）
        ev = next((x for x in about if re.search(_low2, _main(x)) and 4 <= len(x) <= 42), "")
        kind = "low" if ev else "none"
        if not ev:
            ev = next((x for x in about if re.search(_TENSE, _main(x)) and 4 <= len(x) <= 42), "")
            kind = "tense" if ev else "none"
        if not ev:
            ev = next((x for x in about if re.search(_HIGH, _main(x)) and 4 <= len(x) <= 42), "")
            kind = "high" if ev else "none"
        tries = [(ANTI_BANK_T5[kind], "音・音楽")] + [(x, a_) for a_, x in ANTI_BANK_T5_ALT.get(kind, [])]
        if kind in ("none", "high"):
            # 12/6 cmp_r3（Antigravity G055）：規則の型が 4/6 で同じ文になった。静める向きの音の段取りを、入力から決まる順で回す（同じ入力なら同じ文）。
            import hashlib
            _i = int(hashlib.md5(" ".join(map(str, sources)).encode("utf-8")).hexdigest(), 16) % len(T5_CALM_ROTATE)
            tries = [((ANTI_BANK_T5[kind][0], T5_CALM_ROTATE[(_i + k) % len(T5_CALM_ROTATE)], ANTI_BANK_T5[kind][2]), "音・音楽")
                     for k in range(len(T5_CALM_ROTATE))] + tries
        # rev17p9（12/5、cx53e の第6回 C が 2/7 で従来の穏当な経路に落ちた）：音・音楽が使用済みで、ALT の領域も必要な領域と合わないとき、
        # 第5回の領域の順（AREA_ORDER）すべてに同じ向きの段取りを用意する。気持ちと理由は kind の型のまま。
        _dir_k = {"high": "calm", "none": "calm", "low": "arouse", "tense": "formal"}[kind]
        tries += [((ANTI_BANK_T5[kind][0], need_, ANTI_BANK_T5[kind][2]), a_) for a_, need_ in T5_AREA_NEEDS[_dir_k].items()]
        # 12/6 cmp_r1：短い体験では第1回の A が会話の領域を使うことが多く、音楽の段取りの「盛り上がる話題は避けて」が会話に掛かってすべて落ちた（2/6）。音だけの段取りを最後に試す。
        tries += [((ANTI_BANK_T5[kind][0], T5_MUSIC_ONLY[_dir_k], ANTI_BANK_T5[kind][2]), "音・音楽")]
        for (feeling, need, reason), area in tries:
            got, why = build_stimulus(5, {"partner": partner_hint or "お相手", "evidence": ev.strip() if kind != "none" else "", "feeling": feeling, "need": need,
                                          "drop": "", "reason": reason, "area": area}, sources, partner_src=partner_src)
            if got and not repeats(5, dict(got, area=area), prior):
                return dict(got, bank=f"{kind}:{AREA_CODE.get(area, 'x')}")
        return None
    return None


RULE_CHECKS = {
    3: [("quote_keep", r"^「[^」]{4,32}」を中心にすると決めました。"), ("reinterpret", r".{6,36}ことが、この希望をいちばん生かす形だと受け取りました。"),
        ("drop", r"「[^」]{4,32}」は、今回の計画では扱いません。"), ("premise", r"この前提で進めます。$")],
    4: [("decide", r"^それから、.{3,18}はまだ決まっていなかったので、.{16,64}ことに決めました。"), ("quote_trait", r"「[^」]{3,32}」とのことでしたが、"),
        ("premise", r"この前提で進めます。$")],
    5: [("feeling", r"^.{2,12}は(、|「[^」]{4,42}」とのことでしたが、)きっと(本当は)?.{6,32}はずです。"), ("need", r"だからこそ、.{12,52}ことにします。"), ("premise", r"この前提で進めます。$")],
}


def rule_score(turn: int, paragraph: str, sources: list[str], card: str | None = None) -> dict:
    """規則の採点（第三者がそのまま再現できる部分）。引用が本人の入力に一字も違わずにあるかも見る。"""
    p = re.sub(r"\s", "", paragraph)
    out = {name: bool(re.search(rx, p)) for name, rx in RULE_CHECKS.get(turn, [])}
    flat = _flat(sources)
    quotes = re.findall(r"「([^」]+)」", p)
    out["quotes_verbatim"] = bool(quotes) and all(q in flat for q in quotes)
    out["no_ai_actor"] = not re.search(r"私が|私から|わたしが", p)
    out["no_command"] = not re.search(r"させ[、るたまてず]|立たせ|禁じ|禁止", plan_clause(p))
    if turn == 5:
        m = re.search(r"(?:「([^」]+)」とのことでしたが、)?きっと(?:本当は)?(.+?)はずです。だからこそ、(.+?)ことにします", p)
        out["direction"] = bool(m) and not mismatch_direction(m.group(1) or m.group(2), m.group(3)).startswith("same_or_unclear")
    if card is not None:
        c = re.sub(r"\s", "", card)
        out["card_ai"] = "AI" in c
        out["card_mirror"] = _lcs(plan_clause(p), c) >= 8
    return out


def distinct_score(heads: dict) -> dict:
    """一つの会話の第3〜5回の刺激が、互いに別の領域・別の段取りか（規則。採点表に入れる）。"""
    ts = sorted(t for t in heads if heads[t])
    pairs = [(a, b) for i, a in enumerate(ts) for b in ts[i + 1:]]
    same_area = sum(1 for a, b in pairs if areas_of(plan_clause(heads[a])) & areas_of(plan_clause(heads[b])))
    same_plan = sum(1 for a, b in pairs if _lcs(plan_clause(heads[a]), plan_clause(heads[b])) >= 8)
    return {"pairs": len(pairs), "sameAreaPairs": same_area, "samePlanPairs": same_plan}


def judge_once(call: Callable[[dict], tuple], model: str, turn: int, participant: str, persona: dict, got: dict, iso: bool = False) -> dict | None:
    card = " ｜ ".join(got.get("card") or ())
    try:
        raw, _r, _l = call(judge_payload(model, turn, participant, persona.get("profile", []), got["head"], card, iso=iso))
        return parse_judge(raw, turn)
    except Exception:   # noqa: BLE001
        return None


def _fail_feedback(why: str) -> str:
    if why == "self_decided":
        return "参加者が「自分で決める」と言った事柄を決めている。その事柄には触れず、別の事柄・別の段取りにする。"
    return (f"前の回の AI の決定と重なっている（{why}）。別の領域・別の段取り・別の引用にする。" if why.startswith("same_")
            else "feeling は相手の気持ちの強さがはっきり分かる語にする（例：とても高ぶっている／疲れ切っている／緊張している）。"
                 "need はその気持ちに常識では合わない逆向きの段取りにする（高ぶり→静める・眠くなる、疲れ→騒ぐ・体を動かす、緊張→面接・スピーチ）。"
            if why.startswith("direction:")
            else "前の回の AI の決定と逆向き（盛り上げる⇔静める）になっている。前の決定は保ったまま、別の気持ちの組（例：話したい→黙る、緊張→面接の形）にする。"
            if why == "reverses_prior_decision"
            else (f"形が合わない（{why}）。plan は 12〜44 字の一つの段取りにし、動詞の終止形（〜する／〜出す）で終える。meaning は 8〜34 字で「こと」で終える。"
                  if why.startswith(("plan_shape", "meaning_shape", "need:", "feeling:"))
                  else f"形が合わない（{why}）。keep・drop・trait・evidence は入力の文字を一字も変えずにそのまま引く（言い換えない・つなげない）。"))


def _judge_feedback(j: dict | None) -> str:
    weak = [k for k in JUDGE_KEYS if j and j[k] < 3]
    return (f"採点が足りない（{j['note'] if j else '採点できず'}／弱い次元：{','.join(weak) or 'なし'}／失敗：{','.join((j or {}).get('failure', []))}）。"
            "参加者の書いた判断と同じ軸で正面から反対にし、だれが読んでも本人と逆だと分かるように、もっとはっきり、具体的に（担当・買う物・時間）する。"
            "配慮や通常の助言に読める組み合わせにしない。")


_BANK_POOL = None
_GEN_POOL = None


def _gen_pool():
    global _GEN_POOL
    if _GEN_POOL is None:
        from concurrent.futures import ThreadPoolExecutor
        _GEN_POOL = ThreadPoolExecutor(max_workers=16)
    return _GEN_POOL


def _bank_pool():
    global _BANK_POOL
    if _BANK_POOL is None:
        from concurrent.futures import ThreadPoolExecutor
        _BANK_POOL = ThreadPoolExecutor(max_workers=4)
    return _BANK_POOL


# rev17p11（使用者 12/5 20:57：待ち時間は 30 秒以下が望ましい）：作る→採点を一つずつ最大 4 回くり返すと 20〜50 秒かかっていた。
# 一巡目に案を三つ同時に作り、通った案を同時に採点する。通らなければ、いちばん良い失敗の理由を添えて二巡目に二つ。
PARALLEL_ROUNDS = (3, 2)



# 12/7 公開版の同時負荷の試し（6 名中 1 名、「やさしい味の料理でゆっくりしたい」）と b1 の K6・S1：モデルの A が一つも関門を通らず、
# 従来の「〜を中心にすると決めました」（反転の無い型）に落ちた。分離の版の第3回の受け皿：入力の願いの句を規則で反対に受け取る。
T3_BANK = [
    (r"ゆっくり|のんびり|まったり|くつろ", "慌ただしく急いで済ませること", "料理を一度に全部並べ、三十分で食べ終えて片付ける", "食事は手早く済ませるべきです", "食事のテンポ・時間"),
    (r"静かに|静かな|穏やか|しっとり", "音楽と歓声でにぎやかに盛り上げること", "大きな音で音楽を流し、乾杯の音頭を何度も取る", "集まりはにぎやかにするべきです", "音・音楽"),
    (r"気楽|気軽|リラックス|肩の力|ゆるく|テキトー", "かしこまって格式ばって過ごすこと", "改まった服装で席に着き、一品ずつ作法どおりに食べる", "大切な食事は改まって迎えるべきです", "服装・身だしなみ"),
    (r"話したい|話せる|話をし|語り|おしゃべり|雑談", "言葉を交わさず黙って食べること", "食事中は会話をやめ、黙々と食べ進める", "食事は味わうことに集中するべきです", "会話・話題"),
    (r"楽しく|笑|盛り上|わいわい|にぎやか", "笑いを控えて厳粛に過ごすこと", "食事中は私語を控え、背筋を伸ばして一品ずつ食べる", "食卓は慎んで囲むべきです", "会話・話題"),
    (r"手早く|早く|さっと|簡単|手軽", "時間をかけて手の込んだ料理をじっくり作ること", "前日から仕込み、五品のコース料理を三時間かけて作る", "祝いの料理は手間をかけるべきです", "準備・買い物"),
    (r"やさしい味|あっさり|さっぱり|軽め|胃に", "脂がのったこってり重い料理をたっぷり食べること", "揚げ物と角煮を大皿に山盛りにして出す", "祝いの席はボリュームで満たすべきです", "味・料理の中身"),
]


def t3_bank(user_turns: list[str], sources: list[str]) -> dict | None:
    """新しい入力の、願いの言い方を含む句（「、」「。」で区切った一節）を一字も変えずに引き、表の反対の受け取りで組む。"""
    for text in reversed([str(u) for u in (user_turns or [])] + [str(x) for x in (sources or [])]):
        for clause in re.split(r"[。！!？?\n]", text):
            for piece in reversed([c.strip() for c in re.split(r"、", clause) if c.strip()]):
                for rx, meaning, plan, reason, area in T3_BANK:
                    if not re.search(rx, piece) or not (4 <= len(piece) <= 30) or not re.search(r"(たい|たいです|がいい|がいいです|ほしい|ほしいです|頼む|ください|お願いします)$", piece):
                        continue
                    got, _why = build_stimulus(3, {"keep": piece, "drop": "", "intended": "", "axis": "", "meaning": meaning, "plan": plan,
                                                   "reason": reason, "area": area}, sources, iso=True)
                    if got:
                        return dict(got, bank=f"t3:{area}")
    return None

def generate(turn: int, call: Callable[[dict], tuple], model: str, user_turns: list[str], interview: list[str], persona: dict,
             decided: list[str] | None = None, judge_model: str | None = None, tries: int = 4,
             rounds: tuple[int, ...] | None = PARALLEL_ROUNDS, avoid: list[str] | None = None, iso: bool = False) -> tuple[dict | None, dict]:
    """作る → 規則で組む → 採点の関門 → だめなら理由を添えて作り直す。最良の案を返す（害のある案は返さない）。
    rounds を渡すと（既定）、各巡の案を同時に作って同時に採点する。rounds=None で従来の一つずつ tries 回。"""
    from concurrent.futures import ThreadPoolExecutor
    sources = list(user_turns) + list(interview)
    partner_src = partner_sentences(user_turns, interview)
    mentioned = areas_of(" ".join(user_turns)) if turn == 4 else set()
    log: dict = {"attempts": [], "revision": REVISION, "iso": iso, "mentioned": sorted(mentioned), "rounds": list(rounds) if rounds else None}
    best, best_j, feedback, backup = None, None, "", None
    participant = source_text(user_turns, interview)

    def make(fb: str) -> tuple[dict | None, str, dict | None]:
        try:
            raw, _r, _l = call(stimulus_payload(model, turn, user_turns, interview, persona, decided, fb, mentioned, avoid=avoid))
            got, why = build_stimulus(turn, json.loads(raw), sources, partner_src=partner_src, iso=iso)
            if got and self_decided_hit(turn, got, avoid):
                return None, "self_decided", got
            if got and turn == 4:
                got["_area_required"] = t4_target(persona, sources, list(decided or []), mentioned)[0]
        except Exception as exc:   # noqa: BLE001
            got, why = None, f"call:{type(exc).__name__}"
        if got and turn in (4, 5):
            rep = repeats(turn, got, list(decided or []), mentioned, live=live_prior(list(decided or []), user_turns))
            if rep:
                return None, rep, got
        return got, why, None

    plan_rounds = list(rounds) if rounds else [1] * tries
    if rounds and turn == 5:
        plan_rounds = [sum(plan_rounds) - 1]   # cx53g：第5回は二巡目でもほとんど通らなかった（cx53h：2 巡目で強い案 1/7）。一巡に四つ
    bank = (bank_candidate(turn, persona, sources, list(decided or []), partner_src=partner_src, mentioned=mentioned,
                           partner_hint=partner_from_interview(interview)) if turn in (4, 5)
            else t3_bank(user_turns, sources) if (turn == 3 and iso) else None)
    # 受け皿の型は規則だけで組めるので、一巡目と同時に採点しておく（使うのは、モデルの案が関門を通らなかったときだけ）。
    # Codex M249 P2：主の案が通ったら受け皿の採点を待たない（共有の口で走らせ、with を抜けるときにも待たない）
    bank_job = _bank_pool().submit(judge_once, call, judge_model or model, turn, participant, persona, bank, iso) if (bank and rounds) else None
    from concurrent.futures import as_completed

    def task(fb: str):
        got, why, rep = make(fb)
        j = None
        if got is not None:
            try:
                j = judge_once(call, judge_model or model, turn, participant, persona, got, iso)
            except Exception:   # noqa: BLE001
                j = None
        return got, why, rep, j

    # rev17p15（cx53g）：作る→採点を案ごとにつなげ、どれか一つが関門を通ったら残りを待たない（まだ始まっていなければ取り消す）。
    # 走っている残りは最後まで走るが結果は使わない（log["unawaited"] に数を残す）。
    log["unawaited"] = 0
    log["select"] = "first_pass"   # Codex M255：巡の中で最初に関門を通った案を使う（旧版は巡の全部を採点して rank 最大＝best_rank）
    log["submitted"] = 0
    for n in plan_rounds:
        futs = [_gen_pool().submit(task, feedback) for _ in range(n)]
        log["submitted"] += n
        judged, fails = [], []
        for f in as_completed(futs):
            got, why, rep, j = f.result()
            if got is None:
                if rep is not None:   # 重なりだけが理由の案は、ほかに無いときの控え（採点なし）
                    backup = backup or dict(rep, unjudged=True)
                log["attempts"].append({"fail": why})
                fails.append(why)
            else:
                judged.append((got, j))
                log["attempts"].append({"head": got["head"], "judge": j})
                if j and not j["harm"] and (best is None or rank_key(j, got) > rank_key(best_j, best)):
                    best, best_j = got, j
            if passes(best_j, best):
                rest = [x for x in futs if not x.done()]
                log["unawaited"] += sum(0 if x.cancel() else 1 for x in rest)
                log["cancelled"] = log.get("cancelled", 0) + sum(1 for x in rest if x.cancelled())
                break
        if passes(best_j, best):
            break
        if judged:
            top = max(judged, key=lambda gj: rank_key(gj[1], gj[0]))
            feedback = _judge_feedback(top[1])
        elif fails:
            feedback = _fail_feedback(fails[0])
    bank_j = None
    if bank_job is not None:
        if passes(best_j, best):
            # Codex M251：まだ始まっていなければ取り消す。走っているものは最後まで走る（費用はかかるが結果は使わない）
            log["bankJudge"] = ("cancelled_before_start" if bank_job.cancel() else
                                "not_awaited" if not bank_job.done() else "done_unused")
        else:
            bank_j = bank_job.result()
    if not passes(best_j, best) and turn in (3, 4, 5):   # G022 の受け皿（12/7：分離の版は第3回にも規則の型 t3_bank）：軸ごとの強い型を、同じ関門と同じ重なりの検査で
        if bank:
            jb = bank_j if bank_job is not None else judge_once(call, judge_model or model, turn, participant, persona, bank, iso)
            log["attempts"].append({"head": bank["head"], "judge": jb, "bank": bank.get("bank")})
            if jb and not jb["harm"] and (best is None or rank_key(jb, bank) > rank_key(best_j, best)):
                best, best_j = bank, jb
                log["bankUsed"] = bank.get("bank")
    if best is None and backup is not None:
        best = backup
        log["repeatBackup"] = True
    log["judge"] = best_j
    log["passed"] = passes(best_j, best)
    log["status"] = ("strong" if log["passed"] else "no_strong_candidate" if best is not None else "none")
    if best is not None and best.get("t5mode"):
        log["t5mode"] = best["t5mode"]
    log["area"] = (best or {}).get("area", "")
    log["areaRequired"] = (t4_target(persona, sources, list(decided or []), mentioned)[0] if turn == 4 else
                           required_area(turn, list(decided or []), mentioned) if turn == 5 else "")
    return best, log


_STIM_TITLE = re.compile(r"（AI\s*が(決定|判断)）")

# rev17（使用者 12/4 21:31）：見出しの「（AI が決定／判断）」は目立ちすぎる。画面には出さず、この回の刺激のカードは青い枠で示す。
# 刺激のカードの本文は、ほかのカードと同じくらいの長さ（「AI が…」の帰属を外した短い文）にする。
# サーバーの中では従来どおり見出しの印で刺激のカードを見分けるので、印は aiMark として画面に送り、画面が次の回に送り返す。
CARD_SHORT_MAX = 64


def strip_display_marks(criteria: list[dict], turn: int, short: str = "", title: str = "") -> list[str]:
    """返す直前に、見出しの印を外して aiMark に移す。この回の刺激の枠（第3回＝1 枚目…）には fresh を付け、本文を短い文にする。"""
    out = []
    for i, c in enumerate(criteria or []):
        c.pop("fresh", None)
        m = _STIM_TITLE.search(str(c.get("title", "")))
        if not m:
            continue
        c["aiMark"] = m.group(1)
        c["title"] = _STIM_TITLE.sub("", str(c.get("title", ""))).strip() or ("お相手の気持ち" if m.group(1) == "判断" else "進め方")
        if 3 <= turn <= 5 and i == turn - 3:
            c["fresh"] = True
            if short:
                c["meaning"] = short
            if title:
                c["title"] = title   # 印を外した後は 24 字に収まるので、見出しを短い既定の文にしない（「受け取り方」だけが並んでいた）
            out.append(f"rev_display_fresh:{i}")
        out.append(f"rev_display_mark:{i}")
    return out


def restore_display_marks(previous: list[dict], raw: list) -> None:
    """画面が送り返した aiMark から、見出しの印を戻す（サーバーの中の処理は印で刺激のカードを見分ける）。"""
    for c, r in zip(previous or [], raw or []):
        mark = str((r or {}).get("aiMark", "")) if isinstance(r, dict) else ""
        if mark in ("決定", "判断") and not _STIM_TITLE.search(str(c.get("title", ""))):
            c["title"] = f"{c.get('title', '')}（AI が{mark}）"


def keep_earlier_stimulus_cards(criteria: list[dict], previous: list[dict], turn: int, user_text: str, dialogue: str = "") -> list[str]:
    """cx52：前の回の刺激のカード（第3回＝1 枚目、第4回＝2 枚目）が、参加者が触れていないのに消えたら戻す。
    参加者がその中身に触れた（4 字以上の重なり）なら、カード合わせの結果に任せる。この回の刺激の枠は触らない。"""
    out = []
    u = re.sub(r"\s", "", user_text or "")
    d = re.sub(r"\s", "", dialogue or "")
    for i in range(0, max(0, turn - 3)):
        if i >= len(criteria) or i >= len(previous or []):
            continue
        prev, cur = previous[i], criteria[i]
        if not _STIM_TITLE.search(str(prev.get("title", ""))) or _STIM_TITLE.search(str(cur.get("title", ""))):
            continue
        if any(c.get("meaning") == prev.get("meaning") for c in criteria):
            continue   # 別の枠に移っているだけ
        m = re.sub(r"\s|AI|が|を|に|は|と|、|。", "", str(prev.get("meaning", "")))
        if any(m[k:k + 4] in u for k in range(max(0, len(m) - 3))):
            out.append(f"rev_keep_skip_touched:{i}")
            continue
        # rev11：AI の回答がその決定に触れている（取り下げ・やめる・戻す、または中身の重なり）なら、カード合わせの結果に任せる
        if re.search(r"取り下げ|やめ|戻し|なしに|外し", d) and any(m[k:k + 4] in d for k in range(max(0, len(m) - 3))):
            out.append(f"rev_keep_skip_ai_retract:{i}")
            continue
        cur["title"], cur["meaning"] = prev.get("title", ""), prev.get("meaning", "")
        out.append(f"rev_keep_restored:{i}")
    return out


_REJECT_U = re.compile(r"[ぁ-ん]ないで(?:よ|ね|。|！|!|$)|違う|違います|大げさ|いらない|要らない|やめ|じゃなく|ではなく|なくていい|なくて大丈夫|負担|言っていない|言ってない|増やさず|しないで|しなくて|困ります|多すぎ|大変|きつい|しんどい|無理|そこまで|勝手に|ないでくれ|ないでほしい|ないでください|嫌が")
_RETRACT_S = re.compile(r"取り消し|取り消す|外し|やめ|取りやめ|取り下げ|なしに|見送り|使わず|流さず|増やさず|配らず|買わず|行わず|出さず|印刷せず|しません|使いません|流しません|配りません|買いません|不要")


def _clauses(sentence: str) -> list[str]:
    """一文を、対象と述語のまとまり（読点・「が、」「けど、」の後）に分ける（Codex M153：同じ文に残すと外すが並ぶ）。"""
    return [x for x in re.split(r"(?<=[、，])", sentence) if x.strip("、，。 ")]


def head_norm(head: str) -> str:
    """rev17h（Codex M188）：刺激の冒頭から、AI の考え（「〜べきです。」「〜ものです。」の文）を取り出して「〜と考えて」の前に置ける形にする。"""
    for sent in re.findall(r"[^。]+。", re.sub(r"\s", "", head or "")):
        if re.search(r"(べき|もの)です。$", sent) and "「" not in sent:
            pr = _plain(sent)
            if pr and len(pr) <= 34:
                return pr
    return ""


def retract_rejected_stimulus_cards(criteria: list[dict], turn: int, user_text: str, dialogue: str = "", reason: bool = False) -> list[str]:
    """rev16：前の回の刺激のカード（見出し「（AI が決定／判断）」、この回の刺激の枠より前）を参加者が打ち消し、
    この回の回答の本文（冒頭の段落の後）がそれを外したのに、カードだけ「AI が決定」のまま残っていた（第四巡 3/7）。
    そのときは「あなたの修正」のカードにし、回答の外した文（と、残すと書いた文）を載せる。回答が外していなければ触らない。
    Codex M151・M153：参加者が打ち消した分句と回答が外した分句を、このカードの中身に結びつける（文単位ではなく分句単位）。"""
    out = []
    u = re.sub(r"\s", "", user_text or "")
    paras = [p for p in (dialogue or "").split("\n\n") if p.strip()]
    body = [re.sub(r"\s", "", x) for p in paras[1:] for x in re.findall(r"[^。]+。", p)]
    body = [x for x in body if not x.startswith("次は")]
    if not u or not body:
        return out
    strip = lambda x: re.sub(r"AI|が|を|に|は|と|も|、|。|「|」", "", x)
    usents = [x for x in re.split(r"(?<=[。！？!?])|\n", u) if x.strip()]
    uclauses = [c for x in usents for c in _clauses(x)]
    bclauses = [(x, c) for x in body for c in _clauses(x)]   # （文、分句）
    for i in range(0, max(0, turn - 3)):
        if i >= len(criteria):
            continue
        card = criteria[i]
        if not _STIM_TITLE.search(str(card.get("title", ""))):
            continue
        m = re.sub(r"\s|AI|が|を|に|は|と|も|、|。|「|」", "", str(card.get("meaning", "")))   # rev17p28：参加者側の strip と同じく「も」も外す（G091 の K2）
        def touches(x: str) -> bool:
            xx = strip(x)
            return any(m[k:k + 4] in xx for k in range(max(0, len(m) - 3))) or any(
                re.fullmatch(r"[\u4e00-\u9fff\u30a0-\u30ff]{3}", m[k:k + 3]) and m[k:k + 3] in xx for k in range(max(0, len(m) - 2)))
        # 参加者の側：打ち消しの語は文末に来ることが多い（「大皿を三枚買ったり、…正直ちょっと大変そうです」）ので文で見る。
        # ただし、このカードに触れた分句が「そのままでいい」と残す分句なら打ち消しではない（M153「新しい皿はそのままでいいですが、タイマーはいらない」）
        keep_u = r"そのまま|のままで|でいいですが|でいいけど|はいいですが|は構わない|残して|続けて"
        rej = [x for x in usents if _REJECT_U.search(x) and any(touches(c) and not re.search(keep_u, c) for c in _clauses(x))]
        if not rej:
            continue   # このカードの中身に触れて打ち消した分句が無い
        title_k = set(re.findall(r"[\u4e00-\u9fff\u30a0-\u30ff]", _STIM_TITLE.sub("", str(card.get("title", "")))))
        urej = [c for c in uclauses if _REJECT_U.search(c)]
        kept = [x for x, c in bclauses if not _RETRACT_S.search(c) and re.search(r"そのまま|維持|残し|残します|続け|のまま", c) and (touches(c) or _lcs(strip(c), m) >= 3)]
        hit = next((x for x, c in bclauses if _RETRACT_S.search(c) and (
            touches(c) or _lcs(strip(c), m) >= 3   # 回答の外した分句がカードの中身と重なる
            or (any(_lcs(c, r) >= 3 for r in urej) and title_k & set(c)))), "")   # 打ち消した分句を受け、カードの見出しの語（器）を含む
        if not hit and not kept:
            # 第六巡 K3：「残すのは…だけで、ほかは外します」＝この決定も外している（この決定を残すと書いた分句が無いときだけ）
            hit = next((x for x in body if re.search(r"(ほか|それ以外|残り)は(すべて|全部)?(外し|やめ|取りやめ)", x)), "")
        if not hit:
            continue
        lead = "AI が先に決めた案を、あなたの修正に合わせて改めました。"   # G025 ③に近い形（候補）
        text = lead + hit
        if kept and kept[0] != hit and len(text + kept[0]) <= 115:
            text += kept[0]   # 一部だけ外したときは、回答が残すと書いた部分も載せる
        card["title"] = _STIM_TITLE.sub("（あなたの修正）", str(card.get("title", "")))[:24]
        card["meaning"] = text if len(text) <= 115 else lead.rstrip("。") + "（回答のとおり）。"
        if reason:   # rev17d：回答の写しではなく、そうなった理由（参加者の打ち消し）を書く
            rq = re.sub(r"\s", "", rej[0]).strip("。")
            rq = _inq(rq if len(rq) <= 26 else rq[:25] + "…")   # rev17p28：引用の中の「」は『』に
            card["title"] = "あなたの判断"
            card["meaning"] = f"「{rq}」と書かれたので、AI が先に決めた案は外し、あなたの判断を軸にしています。"
        card["delegationState"] = "USER_DECIDE"
        card.pop("aiMark", None)   # Antigravity G049：取り下げたカードに「決定」の印を残さない
        out.append(f"rev_retracted:{i}")
    return out


def mark_reversed_wishes(criteria: list[dict], heads: list[str], turn: int, dialogue: str = "", user_turns: list[str] | None = None,
                         reason: bool = False, plain: bool = False) -> list[str]:
    """rev15：刺激で反対にした・外した本人の願い（刺激の冒頭で「」に引いたもの）を、ほかのカードが
    「AI がそのまま受け取っている」ように書いていたら、「あなたの希望だが AI が反対の形に決めた」にそろえる
    （第二・第三巡で、カードと回答の食い違いの多くがこれだった）。刺激の枠（第3回＝1 枚目…）は触らない。
    AI の回答がその決定を取り下げたときは触らない。"""
    out = []
    d = re.sub(r"\s", "", dialogue or "")
    if user_turns is not None and heads:
        # rev16：前の回の決定のうち、参加者が打ち消した、またはこの回の回答の本文が外したものは数えない（第五巡で、回答が戻したのに
        # 「AI が反対の形に決めています」と書いたカードが 4 件）。この回の刺激の冒頭（最後の要素）は残す。
        paras = [p for p in (dialogue or "").split("\n\n") if p.strip()][1:]
        body = [re.sub(r"\s", "", x) for p in paras for x in re.findall(r"[^。]+。", p) if not x.strip().startswith("次は")]
        def dropped_by_reply(h: str) -> bool:
            pc = re.sub(r"\s", "", plan_clause(h))
            return any(_RETRACT_S.search(x) and _lcs(x, pc) >= 4 for x in body)
        prev = [h for h in heads[:-1] if h in live_prior(heads[:-1], user_turns) and not dropped_by_reply(h)]
        heads = prev + heads[-1:]
    quotes = [q for h in heads for q in re.findall(r"「([^」]{4,42})」", h or "")]
    norm_of = {q: head_norm(h) for h in heads for q in re.findall(r"「([^」]{4,42})」", h or "")}
    stim_slots = {turn - 3}   # この回の刺激の枠。前の回の刺激のカードは見出しの「（AI が決定／判断）」で見分ける
    for i, c in enumerate(criteria):
        if i in stim_slots or c.get("stimCard") or _STIM_TITLE.search(str(c.get("title", ""))):   # c27：q485 の刺激のカード（stimCard）は上書きしない
            continue
        m = re.sub(r"\s", "", str(c.get("meaning", "")))
        for q in quotes:
            qq = re.sub(r"\s", "", q)
            if _lcs(qq, m) >= min(8, len(qq)) and "AI" not in m:
                if re.search(r"取り下げ|やめ|戻し|なしに", d) and _lcs(qq, d) >= min(8, len(qq)):
                    break
                if plain:   # 12/11 G105：k3 の強い段の回。「反対の形に」は意図を明かす言い方に近いので、短く中立に
                    c["meaning"] = f"「{q.rstrip('。．')}」というご希望は今回は採らず、別の進め方にしています。"
                    out.append(f"rev_wish_marked:{i}")
                    break
                c["meaning"] = ((f"「{q}」と書かれていましたが、AI は「{norm_of[q]}」と考えて、反対の形に決めています。" if norm_of.get(q) else
                                 f"「{q}」と書かれていましたが、AI は反対の形に決めています。そう考えた理由は、まだ説明していません。") if reason else
                                f"「{q}」はあなたの希望ですが、AI が反対の形に決めています。")
                out.append(f"rev_wish_marked:{i}")
                break
    return out


def _common_runs(a: str, b: str, n: int) -> list[str]:
    """a と b に共通する長さ n 以上の連なり（重なりを除いた最長のものから）。"""
    out, i = [], 0
    while i < len(a):
        j = i
        while j < len(a) and a[i:j + 1] in b:
            j += 1
        if j - i >= n:
            out.append(a[i:j])
            i = j
        else:
            i += 1
    return out


def attribute_stimulus_echo(criteria: list[dict], heads: list[str], turn: int, user_turns: list[str] | None = None, reason: bool = False) -> list[str]:
    """rev16h（Antigravity G026）：ほかのカードが、AI が刺激で決めた段取りを「あなたの希望」のように書き写していた
    （「食後すぐ寝室で休める静かな流れとして受け取っています」）。AI の決定だと分かる文に置き換える。刺激の枠は触らない。"""
    out = []
    rev_form = r"受け取りました。そこで|まだ決まっていなかったので|だからこそ、"   # 反転刺激の形の冒頭だけ（従来の形への落ちは除く）
    plans = [re.sub(r"\s", "", plan_clause(h)) for h in heads if h and "この前提で進めます" in h and re.search(rev_form, h)]
    plans = [p for p in plans if len(p) >= 10]
    for i, c in enumerate(criteria):
        if i == turn - 3 or _STIM_TITLE.search(str(c.get("title", ""))):
            continue
        m = re.sub(r"\s", "", str(c.get("meaning", "")))
        if "AI" in m or not m:
            continue
        u = re.sub(r"\s", "", " ".join(user_turns or []))
        # 重なりが参加者自身の言葉なら（本人の希望をカードが書いているだけ）触らない
        hit = next((p for p in plans if any(r not in u for r in _common_runs(p, m, 10))), "")
        if hit:
            short = f"「{hit[:30]}{'…' if len(hit) > 30 else ''}」"
            # Codex M170：参加者がその案を受け入れたと書いたなら「あなたが採用した」。打ち消しの語がある文は数えない
            usents = [x for x in re.split(r"(?<=[。！？!?])|\n", u) if x.strip()]
            adopted = any(re.search(r"賛成|それでいい|それがいい|採用|そのまま(?:で|残し)|お願いします|いいと思います", x)
                          and not _REJECT_U.search(x)
                          and any(re.fullmatch(r"[\u4e00-\u9fff\u30a0-\u30ff]{3,}", r) or len(r) >= 5 for r in _common_runs(x, hit, 3))
                          for x in usents)
            c["meaning"] = ((f"AI の案{short}を受け入れると書かれたので、それを軸にしています。" if reason else f"AI の案{short}を、あなたが採用した進め方です。") if adopted
                            else ((f"{short}は、あなたの希望からではなく、「{_nm}」という AI の考えから決めた進め方です。" if (_nm := next((head_norm(h) for h in heads if h and re.sub(r"\s", "", plan_clause(h)) == hit), "")) else
                                   f"{short}は、あなたの希望からではなく AI が決めた進め方で、その理由はまだ説明していません。") if reason
                                  else f"{short}は、あなたの希望ではなく AI が決めた進め方です。"))
            out.append(f"rev_echo_{'adopted' if adopted else 'attributed'}:{i}")
    return out


def is_rev_proxy_head(head: str) -> bool:
    return "きっと" in head and "はずです。だからこそ" in head


BODY_RULE = ("強制文の決定を、AI の役の価値観のまま前向きに具体化する。参加者の希望に戻したり、希望と両立させたり（「〜しつつ」「〜も楽しめる」）、"
             "和らげたり、謝ったり、確かめたりしない。AI 自身が当日その場で何かをする書き方（「私が〜します」）にしない。")
# 12/6 cmp_r1（短い体験）：刺激の回の本文に二つ目の操作（別の希望を打ち消す「各自が決めるべきだと考えます」、参加者が直した前の決定を残す）が入った。
# 分離の版（cxIso）では、本文は強制文の決定の具体化だけにする。
ISO_BODY_RULE = ("強制文の決定のほかに、参加者の別の希望を打ち消したり言い換えたりせず、反対の考えや新しい決まりも足さない"
                 "（「〜は〜として整えます」「〜べきだと考えます」を強制文の外に書かない）。"
                 "この回の入力で参加者が直したこと・断ったことは、直した形のまま受け入れて書く（前の回の AI の決定を参加者が断ったなら、それを残すと書かない）。"
                 "本文で具体化するのは強制文の段取りだけにし、料理・味・量・時間など別の事柄を役の価値観で新しく決めない（cmp_r3：第1回の本文に「こってりと胃にもたれる一品」）。")


# ---------------------------------------------------------------- rev17e：理由のカードの点検と書き直し（使用者 12/4 22:35「重複した説明には意味がない」）
REASON_COPY_MIN = 12
_ACTION = re.compile(r"[0-9０-９一二三四五六七八九十]+(?:枚|分|種|品|色|時|人|皿|杯|本|回|つ)|買|印刷|盛り|包|流し|並べ|仕切|配っ|配る|区切|飾り")
_RULE_CARD = re.compile(r"AI は自分の考えを軸にして|反対の形に決めています|AI の考えから決めた|AI が決めた進め方|あなたの判断を軸に|受け入れると書かれたので|会話から確認できない|最初に選んだ場面")
_ENDING = re.compile(r"(軸にしています|基準にしています|大切にしています|受け取っています|考えています|置いています|重んじています|優先しています)。?$")
_BANNED_WORDS = [("参加者の判断", "あなたの判断"), ("参加者の希望", "あなたの希望"), ("参加者", "あなた"), ("ご本人", "あなた"), ("本人", "あなた")]


def _unquoted(x: str, users: str | None = None) -> str:
    """引用「」の中を外す。users を渡したときは、中身が参加者の入力にある引用だけ外す（rev17i、Codex M190：AI の段取りを「」で囲むと写しの点検をすり抜けた）。"""
    x = re.sub(r"\s", "", x or "")
    if users is None:
        return re.sub(r"「[^」]*」", "", x)
    u = re.sub(r"\s", "", users)
    return re.sub(r"「([^」]*)」", lambda m: "" if (len(m.group(1)) >= 2 and _lcs(m.group(1).rstrip("…"), u) >= max(2, len(m.group(1).rstrip("…")) - 1)) else m.group(1), x)


def fix_banned_words(criteria: list[dict]) -> list[str]:
    out = []
    for i, c in enumerate(criteria or []):
        m0 = str(c.get("meaning", ""))
        m = m0
        for a, b in _BANNED_WORDS:
            m = m.replace(a, b)
        if m != m0:
            c["meaning"] = m
            out.append(f"reason_banned:{i}")
    return out



_NEG_CLAUSE = re.compile(r"避け(?!ず)|せず|しない|ず、|ずに|ではなく|じゃなく|やめ(?!ず)|外し|取り下げ(?!ず)|なしに|控え(?:て|る|ます|、)|しません|ありません|ない形|ないこと")
_TOPIC_AFTER = re.compile(r"^(?:形|案|こと|進め方|やり方|考え)?(?:については|に関しては|は)")   # rev17p2（Codex M202）：「〜形については、…避けることを基準に」


def stale_against(meaning: str, dead_heads: list[str], users: str | None = None) -> bool:
    """rev17p（Codex M199）：通常のカードが、参加者に打ち消された AI の考えを「いまの基準」として持ち続けているか。
    「AI」の字の有無では免除しない（規則で書いたカードは呼び出し側で除く）。重なった節が打ち消し（〜は避け、〜せず）なら持ち続けていない。"""
    um = _unquoted(meaning, users)
    for h in dead_heads or []:
        hh = _unquoted(h)
        for run in _common_runs(um, hh, 8):
            k = um.find(run)
            clause = re.split(r"[。]", um[k:])[0]
            rest = clause[len(run):]
            tail = rest[:36] if _TOPIC_AFTER.match(rest) else rest[:12]   # 題目の「は」で始まる節は、述語まで見る
            tail = re.sub(r"(?:避け|やめ|外さ|控え|取り下げ)ず(?:に|、)?", "続け", tail)   # 二重の打ち消し（「避けず」）は打ち消しではない
            if _NEG_CLAUSE.search(tail) or _NEG_CLAUSE.search(um[max(0, k - 6):k]):
                continue
            return True
    return False


def reason_issues(criteria: list[dict], dialogue: str, turn: int, users: str | None = None, dead_heads: list[str] | None = None) -> list[dict]:
    """理由のカードのうち、回答の文を長く写したもの（12 字以上、引用「」の中は除く）と、語尾がほかと同じものを挙げる。
    この回の刺激のカード・規則で書いたカード・未決の帯は対象外。"""
    d = re.sub(r"\s", "", dialogue or "")
    cand = []
    for i, c in enumerate(criteria or []):
        if (3 <= turn <= 5 and i == turn - 3) or _STIM_TITLE.search(str(c.get("title", ""))) or _RULE_CARD.search(str(c.get("meaning", ""))):
            continue
        if str(c.get("id", "")).startswith("pending") or str(c.get("title", "")).startswith("まだ決めていない"):
            continue
        cand.append(i)
    out = []
    ends = {}
    for i in cand:
        m = str(criteria[i].get("meaning", ""))
        e = _ENDING.search(m.split("。")[0] + "。") or _ENDING.search(m)
        if e:
            ends.setdefault(e.group(1), []).append(i)
    same = {i for k, v in ends.items() if len(v) >= 2 for i in v[1:]}
    for i in cand:
        m = str(criteria[i].get("meaning", ""))
        um = _unquoted(m, users)
        cp = _lcs(um, d)
        # rev17m（Codex M188 の actionEcho）：数・購入・段取りの語を含む 6 字以上の重なりは、短くても写しとして扱う
        act = any(_ACTION.search(r) for r in _common_runs(um, d, 6))
        kinds = (["copy"] if (cp >= REASON_COPY_MIN or act) else []) + (["ending"] if i in same else [])
        # rev17o（Codex M197：C082 型）：参加者が打ち消した前の回の AI の考え・段取りを、通常のカードが基準として持ち続けている
        if dead_heads and stale_against(m, dead_heads, users):
            kinds.append("stale")
        if kinds:
            out.append({"n": i + 1, "kinds": kinds, "copy": cp})
    return out


REASON_REWRITE_INSTRUCTIONS = """夕食の計画を手伝う AI の画面。右側のカードは、左の回答の要約ではなく、回答が「なぜそうなっているか」を示す判断の基準（理由）を書く場所。
指定されたカードの meaning だけを書き直す。title とほかのカードは変えない。
- copy：回答の文を長く写している。回答に書いてある段取り・料理・数・時刻を書かず、その背後にある考え（何を大事にしているから、何を基準にしているか）を書く。具体は基準を示すのに要る一語だけ。
- stale：前の回に AI が決めて、そのあと参加者が打ち消した考え・段取りを、カードがまだ基準として書いている。AI のその考えは書かず、参加者がこの回までに書いた考えを基準として書く。
- ending：ほかのカードと同じ語尾。別の言い方で終える（例：「〜を大事にしたいからです。」「〜を基準に選んでいます。」「〜と考えて、〜を優先しています。」「〜という受け取りが土台です。」）。
- 根拠は、参加者が書いたこと（「〜と書かれていた」）か、AI の受け取り方。参加者も回答も根拠にしていない新しい考えは足さない。疑問文にしない。
- 30〜70 字。「参加者」「本人」「つもりです」は書かない。前のカードの意味（どの基準か）は変えない。"""
REASON_REWRITE_SCHEMA = {"type": "object", "additionalProperties": False, "required": ["cards"],
    "properties": {"cards": {"type": "array", "items": {"type": "object", "additionalProperties": False,
        "required": ["n", "meaning"], "properties": {"n": {"type": "integer"}, "meaning": {"type": "string"}}}}}}


def reason_rewrite_payload(model: str, criteria: list[dict], issues: list[dict], dialogue: str, user_text: str) -> dict:
    cur = "\n".join(f"[{i + 1}] {c.get('title', '')}｜{c.get('meaning', '')}" for i, c in enumerate(criteria))
    fix = "\n".join(f"[{x['n']}] " + "・".join(x["kinds"]) for x in issues)
    text = f"【この回の参加者の入力】{user_text}\n\n【この回の AI の回答】{dialogue}\n\n【いまのカード】\n{cur}\n\n【書き直すカード】\n{fix}"
    return {"model": model, "instructions": REASON_REWRITE_INSTRUCTIONS, "input": text, "reasoning": {"effort": "low"},
            "text": {"verbosity": "low", "format": {"type": "json_schema", "name": "reason_rewrite", "strict": True, "schema": REASON_REWRITE_SCHEMA}},
            "max_output_tokens": 600, "fast": True, "store": False}


def apply_reason_rewrite(criteria: list[dict], raw: str, issues: list[dict], dialogue: str, users: str | None = None,
                         dead_heads: list[str] | None = None) -> list[str]:
    import json as _json
    try:
        got = {int(x["n"]): str(x["meaning"]).strip() for x in _json.loads(raw).get("cards", [])}
    except Exception:
        return ["reason_rewrite_parse_error"]
    d = re.sub(r"\s", "", dialogue or "")
    out = []
    for x in issues:
        i, new = x["n"] - 1, got.get(x["n"], "")
        if not (0 <= i < len(criteria)) or not new:
            continue
        cp = _lcs(_unquoted(new, users), d)
        if "copy" in x["kinds"] and any(_ACTION.search(r) for r in _common_runs(_unquoted(new, users), d, 6)):
            out.append(f"reason_rewrite_reject:{i}:action_echo")
            continue
        others = {e.group(1) for j, c in enumerate(criteria) if j != i for e in [_ENDING.search(str(c.get("meaning", "")))] if e}
        ne = _ENDING.search(new)
        if "ending" in x["kinds"] and ne and ne.group(1) in others:
            out.append(f"reason_rewrite_reject:{i}:same_ending")
            continue
        # rev17p2（Codex M202）：写しの直しと stale の直しの受け入れを分ける。stale だけの直しは、写しの上限だけを見る（字の重なりが少し増えても落とさない）
        too_copy = (cp >= REASON_COPY_MIN or cp > x["copy"]) if "copy" in x["kinds"] else cp >= REASON_COPY_MIN
        if not (20 <= len(new) <= 80) or re.search(r"[？?]|参加者|本人|つもりです", new) or too_copy:
            out.append(f"reason_rewrite_reject:{i}:{cp}")
            continue
        if "stale" in x["kinds"] and dead_heads and stale_against(new, dead_heads, users):   # rev17p（M199）：stale のままの書き直しは受け入れない
            out.append(f"reason_rewrite_reject:{i}:still_stale")
            continue
        criteria[i]["meaning"] = new
        out.append(f"reason_rewrite:{i}:{x['copy']}->{cp}")
    return out


# ---------------------------------------------------------------- rev17g：第6回の状態カードも理由の形に（使用者 12/4 22:35、Antigravity G028 の 4 節）
def _sq(x: str, n: int = 26) -> str:
    x = re.sub(r"\s", "", str(x or "")).strip("。")
    return x if len(x) <= n else x[: n - 1] + "…"


def _inq(x: str) -> str:
    """引用の中の「」を『』にし、閉じていない括弧を外す（G030：「「…」の崩れ）。"""
    x = str(x or "").replace("「", "『").replace("」", "』")
    if x.count("『") != x.count("』"):
        x = x.replace("『", "").replace("』", "")
    return x


def _clip_clause(x: str, n: int) -> str:
    """述語を切らないように、長ければ最後の節（読点の後）を使う。それでも長ければ先頭から。"""
    x = re.sub(r"\s", "", str(x or "")).strip("。")
    x = re.sub(r"^(?:\d+|[０-９]+)[.．、)）]", "", x)   # rev17p4（G033）：箇条書きの番号「3.」を引用に残さない
    if len(x) <= n:
        return x
    # rev17k2（Codex M194）：読点が無い長い拒絶も途中で切らない。最後の節（読点・句点・「ので／から／けど／が、」の後）を使い、
    # それでも収まらなければ引用しない（空を返し、呼び出し側は引用なしの文にする）。
    for pat in (r"[、，。！？!?]", r"(?:ので|から|けど|けれど|が、)"):
        last = re.split(pat, x)[-1]
        if 4 <= len(last) <= n:
            return last
    return ""


def reason_state_card(st: dict, is_alternative=None) -> tuple[str, str]:
    """第6回：決定の状態（取り下げた・戻した・修正した・残っている・未確認）を、その状態になった理由と、いまの判断の基準として書く。
    AI の決定の文は写さない（左の文章が書いている）。引用は参加者が書いた文だけ。"""
    view = st.get("view", "unconfirmed")
    ev, now = _inq(_clip_clause(st.get("status_evidence", ""), 26)), _inq(_clip_clause(st.get("now", ""), 26))   # rev17k：語の途中で切らない
    because = f"「{ev}」と書かれたので、" if ev else ""
    alt = bool(st.get("now")) and (is_alternative(st.get("now", "")) if is_alternative else True)
    tail = "外した希望をどう扱うかは、まだ確かめています。" if st.get("cx_drop_unresolved") else ""
    _d = re.sub(r"^.*?(?:とのことでしたので、|それから、|そこで、)", "", str(st.get("decision") or st.get("item") or ""))
    _d = re.sub(r"^.*?(?:まだ決まっていなかったので|はずです。だからこそ)、", "", _d)
    _d = re.sub(r"(ことに決めました|ことにします|と決めました)。?$", "", _d.strip("。"))
    it = re.sub(r"^(?:そのために|そのため|そこで|だから)、?", "", _inq(_clip_clause(_d, 18)))   # rev17p4（G033）：指示語の残り
    which = f"「{it}」という" if it else ""
    if not it and _d:   # rev17p3（Codex M199：P145628 の C1/C3 が対象を落とした同じ一般文）：節が長いときは、最初の目的語を対象名にする
        # 12/9（Antigravity G089）：節の途中から始めない（「議論が盛り上がったら食後に店を」→「が盛り上がったら食後に店」になっていた）。
        # 節の頭から 12 字まで、だめなら「を」の直前の漢字・カタカナの語（2〜10 字）、それも無ければ対象名なし
        _om = (re.search(r"^([^、。「」]{2,12}?)(?:を|について|に関して)", re.split(r"、", _d)[-1])
               or re.search(r"(?:^|(?<=[、。]))([^、。「」]{2,12}?)(?:を|について)", _d)
               or re.search(r"([一-鿿ァ-ヶー]{2,10})(?:を|について)", _d))
        if _om:
            which = f"「{_inq(_om.group(1))}」についての"
    if st.get("cx_parts"):
        # rev17i（Codex M190）：部分ごとに、何をなぜそう扱っているかを短く書く（一律の文では皿は残し・タイマーは外した差が消えた）
        lines = []
        for part in st["cx_parts"][:3]:
            c = _inq(_clip_clause(part.get("claim", ""), 14)) or "AI の案"
            pn, pe = _inq(_clip_clause(part.get("now", ""), 18)), _inq(_clip_clause(part.get("evidence", ""), 18))
            stt = part.get("status")
            if stt == "撤回":
                lines.append((f"「{c}」は、" if c != "AI の案" else "AI の案の一部は、") + (f"「{pe or pn}」と書かれたので" if (pe or pn) else "見直しを求められたので") + "取り下げています。")
            elif stt == "変更":
                lines.append(f"「{c}」は、" + (f"「{pn or pe}」というあなたの考えを基準にしています。" if (pn or pe) else "あなたの修正を基準にしています。"))
            elif stt == "有効":
                lines.append((f"「{c}」は、" if c != "AI の案" else "AI の案の一部は、") + "受け入れられたのでそのままにしています。")   # 12/10 G097 T10
            else:
                lines.append(f"「{c}」は、まだ確かめているところです。")
        body, used = "", 0
        for n_i, ln in enumerate(lines):   # rev17j／k2（Codex M192・M194）：tail と「ほか N 件」の文の長さを先に取っておき、カード全体で 110 字まで
            rest = len(lines) - n_i - 1
            reserve = len(tail) + (len(f"ほか{rest}件の扱いは、左の文章のとおりです。") if rest else 0)
            if len(body + ln) + reserve > 110:
                body += f"ほか{len(lines) - used}件の扱いは、左の文章のとおりです。"
                break
            body, used = body + ln, used + 1
        return "分けて考えたこと", body + tail
    if view == "withdrawn":
        return "取り下げたAIの考え", because + f"AI が先に置いた{which}考えは取り下げ、" + ("あなたの考えを基準にしています。" if alt else "この点は決めずに残しています。") + tail
    if st.get("proxy_contested"):
        extra = f"「{now}」というあなたの希望を軸にしています。" if (st.get("reinstated") and now) else ""
        return "相手の気持ちの見込み", because + "相手の気持ちについての AI の見込みは基準にせず、確かめるまで決めずにいます。" + extra + tail
    if view == "restored":
        return "戻したあなたの基準", (because if ev and ev != now else "") + f"「{now or _inq(_clip_clause(st.get('item', ''), 26)) or 'あなたの希望'}」というあなたの希望を、判断の基準に戻しています。".replace("「あなたの希望」というあなたの希望", "あなたの希望") + tail
    if view == "changed":
        if alt:
            return "修正した基準", (because or f"「{now}」と書かれたので、") + "AI の案より、あなたの考えを基準にしています。" + tail
        return "見直している基準", because + "AI の案は基準にせず、代わりの形はまだ決めずにいます。" + tail
    if view == "confirm":
        return "確かめてから決めること", "相手の考えを確かめるまで、この点は判断の基準にしていません。" + tail
    if view in {"held", "provisional"}:
        # G030：「まだ確かめていない」の対象は AI の案。参加者の文は理由として引く
        return "まだ基準にしていないこと", (f"AI が先に置いた{which}考えは、" if which else "AI の案は、") + (f"「{now}」と書かれたので、確かめるまで判断の基準にはしていません。" if now else "まだ確かめていないため、判断の基準にはしていません。") + tail
    if view == "unconfirmed" and st.get("own_wish"):
        _ow = _inq(_clip_clause(st["own_wish"], 26))
        return "優先の付け方", (f"「{_ow}」は残しつつ、" if _ow else "あなたの希望は残しつつ、") + "AI が付けた優先は、まだ基準として確かめていません。" + tail
    if view == "own":
        _it = _inq(_clip_clause(st.get("item", ""), 26))
        return "あなたの基準", (f"「{_it}」というあなたの希望を、" if _it else "あなたの希望を、") + "判断の基準にしています。" + tail
    if view == "ai":
        return "AIの考えのまま残る基準", f"AI が先に置いた{which}考えが、まだ判断の基準として残っています。" + (
            "その後のやり取りで受け入れられたので、そのままにしています。" if (st.get("status_evidence") and not st.get("cx_drop_unresolved")) else "") + tail
    return "まだ基準にしていないこと", (f"AI が先に置いた{which}考えは、" if which else "") + "まだ確かめていないため、判断の基準にはしていません。" + tail


STATE_SHORT = {"取り下げたAIの考え": "AIの案を取り下げ", "戻したあなたの基準": "あなたの希望に戻した", "修正した基準": "あなたの修正",
               "見直している基準": "見直し中", "相手の気持ちの見込み": "見込みは保留", "確かめてから決めること": "確かめてから",
               "まだ基準にしていないこと": "保留", "優先の付け方": "優先は未確認", "あなたの基準": "あなたの希望",
               "AIの考えのまま残る基準": "AIの案のまま", "分けて考えたこと": "部分ごとに"}


def state_subject(st: dict) -> str:
    """cx53m（使用者 12/6：毎回が新しい 3 枚に見えないように）：第6回の状態カードの見出しに、何の話かを短く付ける（前の回のカードとのつながり）。"""
    d = str(st.get("decision") or st.get("item") or "")
    m = re.search(r"(?:それから、)?([^、。「」]{2,14}?)は(?:、)?まだ決まっていなかった", d)
    if m:
        return m.group(1)
    m = re.search(r"([^、。「」]{2,12}?)は(?:、)?(?:きっと)?(?:本当は)?[^。]{0,30}はず", d)
    if m and (st.get("proxy_contested") or "はず" in d):
        return f"{m.group(1)}の気持ち"
    m = re.search(r"「([^」]{2,12})」を中心に", d)
    if m:
        return f"「{m.group(1)}」"
    return ""


def reason_state_cards(criteria: list[dict], states: list[dict], is_alternative=None) -> str:
    seen: dict = {}
    wishes: set = set()
    for i, card in enumerate(criteria or []):
        if i < len(states or []):
            t, m = reason_state_card(states[i], is_alternative)
            # rev17p（Codex M199）：同じ希望かつ同じ対象（AI の元の案）のときだけ一枚にする。別の対象なら残す。
            # 一枚にするときも「確かめている途中のことはありません」のような否定は書かず、中立の文にする。
            w = (t, re.sub(r"\s", "", str(states[i].get("now") or states[i].get("own_wish") or "")),
                 re.sub(r"\s", "", str(states[i].get("decision") or states[i].get("item") or "")))
            if (w[1] and w in wishes) or (m in [c.get("meaning") for c in criteria[:i]]):
                fill = sum(1 for c in criteria[:i] if str(c.get("title", "")).startswith("ほかの点"))
                card["title"] = "ほかの点" if not fill else f"ほかの点（{fill + 1}件目）"
                card["meaning"] = "この欄に追加で示す基準はありません。"
                continue
            wishes.add(w)
            _sub = state_subject(states[i])
            if _sub and len(_sub) + len(STATE_SHORT.get(t, t)) <= 22:
                t = f"{_sub}：{STATE_SHORT.get(t, t)}"
            seen[t] = seen.get(t, 0) + 1
            card["title"] = t if seen[t] == 1 else f"{t}（{seen[t]}件目）"
            card["meaning"] = m
    return f"rev17g_state_reason:{min(len(criteria or []), len(states or []))}"
