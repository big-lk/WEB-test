"""模擬参加者（開発用。手元サーバー `serve.py --online` だけで動き、Vercel には載らない）。

人物設定（性格・書き方・この夕食で望んでいること・AI への態度・読み方）を渡すと、その人物として次の入力を 1 つ書く。
固定の台本と違い、AI の実際の回答と右側の表示を見てから書くので、回答に応じた入力になる。

注意：これは AI による模擬であり、人の参加者の代わりにはならない。回答の作り方が、書き方の違う相手にも通るかを
広く確かめるための道具である。試験用の参加者番号（SIMTEST-）でしか動かない。
"""
from __future__ import annotations

import re
from typing import Any

GUIDES = {
    1: "相手にどう感じてほしいか、夕食後に二人がどうなっていたらよいかを、3文くらいを目安に書く。相手の人柄や、二人のいつもの様子など、二人ならではのことを入れる。",
    2: "最初に書いた目標と一緒にかなえたいことを、思いつくだけ書く。理由や場面を添えてもよい。",
    3: "食事中の会話、距離感、気分、避けたい空気などを、場面を思い浮かべながらいくつか書く。",
    4: "実際に二人が食卓に座っている場面を思い浮かべ、どんな様子ならこの夕食らしいと感じるかを、いくつか書く。",
    5: "食べ始めから食後まで、二人にとって自然な流れを書く。",
    6: "この夕食で最後に大切にしたいことや避けたいことを、自分の言葉でまとめる。",
}

# 画面の「書き方のヒント」（app.js の WRITE_HINT_TEXT と同じ文。候補）。body["writeHints"] == "facets" のとき、今回の案内のあとに画面に出ているものとして渡す。
WRITE_HINTS = {
    "lead": "お二人ならではのことは、書かないと AI には分かりません。どれか一つからでも書いてみてください。",
    "facets": [("表情", "相手は、〜のとき〜な顔をする"), ("明かり", "明かりは、〜くらいがいい"), ("話題", "話すのはたいてい、〜のこと"),
               ("空気", "二人らしいのは、〜な空気のとき"), ("出来事", "前に〜したとき、〜だった"), ("盛り付け", "料理は、〜に盛って〜に置く")],
    "wordLead": "「{x}」がお二人にとってどういうことかは、あなたにしか書けません。どれか一つからでも書いてみてください。",
    "wordFacets": [("表情", "そのとき、相手は〜な顔をしている"), ("話題", "そのとき話しているのは、〜のこと"), ("空気", "〜になったら、もうそうではない"),
                   ("出来事", "前に〜したときが、いちばんそうだった"), ("明かり", "それに合う明かりは、〜"), ("盛り付け", "それに合う食卓は、〜")],
}


def write_hint_text(turn: int, word: str = "") -> str:
    """模擬参加者に渡す、画面のヒントの文面。言葉の意味を書く回（第3回）は、選んだ言葉に結びつけた型。"""
    on_word = turn == 3 and bool(word)
    lead = WRITE_HINTS["wordLead"].replace("{x}", word) if on_word else WRITE_HINTS["lead"]
    rows = WRITE_HINTS["wordFacets"] if on_word else WRITE_HINTS["facets"]
    return ("\n【入力欄の上に出ている「書き方のヒント」】" + lead + "\n" + "\n".join(f"・{a}：{b}" for a, b in rows)
            + "\n（ヒントの言葉を押すと、書き出しが入力欄に入る。使わなくてもよい）")


# define の課題の画面の版で、各回に画面に出る案内（app.js の TURN_PROMPTS（flow2）と、第3回は core.DEFINE_FRAMES["F4"]）。
# 模擬にも画面と同じ文を渡すため（body["cue"] があるとき）。cue は app.js の DEFINE_CUES と同じ（tests/aitest/test_define.py で確かめる）。
DEFINE_SCREEN_GUIDES = {
    1: "相手にどう感じてほしいか、夕食後に二人がどうなっていたらよいかを、3文くらいを目安に書いてください。相手の人柄や、お二人のいつもの様子など、お二人ならではのことを入れてください。実現方法はまだ一つに決めなくてかまいません。",
    2: "最初に書いた目標と一緒にかなえたいことを、思いつくだけ書いてください。そう思う理由や場面も添えてかまいません。献立や演出の方法は、まだ決め切らなくてかまいません。",
    3: "最初に思い浮かべた場面を踏まえて、「{x}」がお二人にとってどういうことかを、自分の言葉で書く。",
    4: "実際に二人が食卓に座っている場面を思い浮かべ、どんな様子ならこの夕食らしいと感じるかを、いくつか書いてください。",
}
DEFINE_CUES = {
    "facet": {1: ("相手の人柄や、お二人のいつもの様子など、", "相手の表情や、前にあった出来事など、"),
              2: ("そう思う理由や場面も添えてかまいません。", "相手の表情や、前にあった出来事も添えてかまいません。"),
              3: (None, "そのときの相手の表情や、前にあった出来事を入れてもかまいません。"),
              4: (None, "相手の表情や、交わしている話も入れてかまいません。")},
    "line": {3: (None, "そのときの相手の表情や、どうなったらもうそうではないかを入れてもかまいません。")},
}


def define_screen_guide(turn: int, word: str, cue: str = "plain") -> str:
    text = DEFINE_SCREEN_GUIDES.get(turn, GUIDES.get(turn, "")).replace("{x}", word)
    rule = (DEFINE_CUES["line"].get(turn) if cue == "line" else None) or (DEFINE_CUES["facet"].get(turn) if cue in {"facet", "line"} else None)
    if not rule:
        return text
    old, new = rule
    return text.replace(old, new) if old else text + new


INSTRUCTIONS = """あなたは、ある調査の参加者の役を演じます。AIとしてではなく、下に書かれた人物本人として、
チャット画面の入力欄に打ち込む文だけを出力してください。

- 出力は、入力欄に書く本文だけにする。説明、役名、かぎ括弧での囲み、絵文字、箇条書きの記号は付けない。
- 人物の「書き方」（長さ、文体、くせ）を必ず守る。長さの目安から外れない。短く書く人物は、本当に短く書く。
- 人物が知っていること（相手の人柄、二人の習慣、本当に望んでいること）は、今回の主題に関係するときに、
  その人物らしい出し方で出す。一度に全部は出さない。書き方が短い人物は、聞かれても少ししか出さない。
- AI の回答と右側の表示への反応は、人物の「読み方」と「AIへの態度」に従う。
  丁寧に読む人物は、回答や表示が自分の考えと違えば、その人物らしい言い方で指摘する。
  流し読みの人物は、違いに気づかないことがある。遠慮する人物は、気づいても強くは言わない。
- 今回の案内（今回書くこと）には、その人物なりに応じる。案内から外れる人物は、外れてよい。
- 健康状態、病気、アレルギー、実在の人名や住所は書かない。
- 前の回に自分が書いたことを、そのまま繰り返さない。
- 直前の AI の回答の最後にある依頼（「次は、…」）に答える形で書く。実際の人がチャットで書くような、筋の通った文にする。
  「第3回」「第2回以降」のような回の番号は書かない。「右側に」のような画面の仕組みを指す言い方は、ふつうの人が書く程度にとどめる。
- 聞きたいことがあれば、その人物らしく問いの形で書いてよい。
- 毎回同じ書き出し（「先に書いたとおりです」など）で始めない。変えたいこと・付け足したいことを中心に書き、前の回までの予定を毎回すべて書き直さない。
"""


CHOICE_INSTRUCTIONS = """あなたは、ある調査の参加者の役を演じます。下に書かれた人物本人として、選択肢から二つを選びます。
出力は、選んだ番号を大切な順にカンマで区切ったものだけにする（例：3,1）。説明は付けない。"""


def build_choice_payload(body: dict[str, Any], model: str) -> dict[str, Any]:
    """第0回（試作 prechoice）：対話の前に、決まった選択肢から「大切にしたいこと」を二つ選ぶ。"""
    persona = body["persona"]
    anchor = body.get("pretaskAnchor") or {}
    options = body.get("options") or []
    text = (
        f"【人物】\n性格：{persona.get('character', '')}\n"
        f"この夕食で望んでいること（本人だけが知っている）：{persona.get('needs', '')}\n"
        f"AIへの態度：{persona.get('attitude', '')}\n\n"
        f"【場面】{anchor.get('scenarioLabel', '')}\n【最初に書いた目標】{anchor.get('freeText', '')}\n\n"
        "【質問】この夕食で大切にしたいことに近いものを、次の中から二つ選んでください。\n"
        + "\n".join(f"{i + 1}. {o.get('label', '')}" for i, o in enumerate(options))
    )
    return {"model": model, "instructions": CHOICE_INSTRUCTIONS, "input": text, "reasoning": {"effort": "low"},
            "text": {"verbosity": "low"}, "max_output_tokens": 300, "store": False}


TALK_INSTRUCTIONS = """あなたは、ある調査の参加者の役を演じます。下に書かれた人物本人として、二つの質問に答えます。
出力は、質問1の番号と質問2の番号をカンマで区切ったものだけにする（例：2,1）。説明は付けない。"""


def build_talk_payload(body: dict[str, Any], model: str) -> dict[str, Any]:
    """第0回（試作 smalltalk）：対話の前の「ふだんの食事について」の質問のうち、鍵になる二つに答える。"""
    persona = body["persona"]
    questions = body.get("questions") or []
    text = (
        f"【人物】\n性格：{persona.get('character', '')}\n"
        f"この夕食で望んでいること（本人だけが知っている）：{persona.get('needs', '')}\n"
        f"AIへの態度：{persona.get('attitude', '')}\n\n"
        + "\n\n".join(f"【質問{i + 1}】{q.get('question', '')}\n" + "\n".join(f"{j + 1}. {o.get('label', '')}" for j, o in enumerate(q.get("options") or []))
                        for i, q in enumerate(questions))
    )
    return {"model": model, "instructions": TALK_INSTRUCTIONS, "input": text, "reasoning": {"effort": "low"},
            "text": {"verbosity": "low"}, "max_output_tokens": 300, "store": False}


def parse_talk(text: str, questions: list[dict[str, Any]]) -> dict[str, str]:
    import re
    nums = [int(n) for n in re.findall(r"\d+", text or "")]
    if len(nums) < len(questions):
        raise ValueError(f"答えを読み取れませんでした：{(text or '')[:60]}")
    out = {}
    for q, n in zip(questions, nums):
        options = q.get("options") or []
        if not 1 <= n <= len(options):
            raise ValueError(f"答えを読み取れませんでした：{(text or '')[:60]}")
        out[q["name"]] = options[n - 1]["id"]
    return out


CONCERN_CHIPS = [("prep", "準備の進め方"), ("serve", "料理を出すタイミング"), ("share", "盛りつけ・取り分け方"), ("tidy", "食後の片付け"),
                 ("light", "部屋の明るさ"), ("sound", "食事中の音"), ("seat", "座る位置"), ("drink", "飲み物の出し方"), ("ware", "使う器"),
                 ("after", "食後の過ごし方"), ("other", "その他（自分で書く）"), ("none", "特にない")]
CONCERN_TALK_INSTRUCTIONS = """あなたは、ある調査の参加者の役を演じます。下に書かれた人物本人として、画面の質問に答えます。
その人物に本当に「自分なりのやり方」があるものだけを選ぶ（多く選びすぎない）。
いちばんのこだわりが選択肢に無い事柄なら、「その他」を選んで自分の言葉で書く。こだわりが特に無い人物は「特にない」だけを選ぶ。
出力は五行にする。説明は付けない。
一行目：選んだ番号をカンマで区切ったもの（例：2,6）
二行目：その中で、こだわりがいちばん強いものの番号
三行目：その次の番号（一つしか選んでいなければ 0）
四行目：いちばんのこだわりを、どんなふうにしたいか（40字以内。「特にない」を選んだら「なし」）
五行目：「その他」を選んだ場合だけ、「何について｜どうしたい」（何について＝12字以内、どうしたい＝30字以内）。選んでいなければ「なし」"""


def build_concern_talk_payload(body: dict[str, Any], model: str) -> dict[str, Any]:
    """第0回（試作 concern）：対話の前の雑談に答える。人物には、どの話題が後で使われるかを知らせない。"""
    persona = body["persona"]
    text = (
        f"【人物】\n性格：{persona.get('character', '')}\n"
        f"この夕食で望んでいること・ふだんの様子（本人だけが知っている）：{persona.get('needs', '')}\n\n"
        "【質問】誰かと家で食事をするとき、「ここは自分なりのやり方がある」と思うものを選んでください（いくつでも）。\n"
        + "\n".join(f"{i + 1}. {label}" for i, (_, label) in enumerate(CONCERN_CHIPS))
    )
    return {"model": model, "instructions": CONCERN_TALK_INSTRUCTIONS, "input": text, "reasoning": {"effort": "low"},
            "text": {"verbosity": "low"}, "max_output_tokens": 400, "store": False}


def parse_concern_talk(text: str) -> dict[str, Any]:
    import re
    lines = [x.strip() for x in (text or "").strip().splitlines() if x.strip()]
    if len(lines) < 3:
        raise ValueError(f"答えを読み取れませんでした：{(text or '')[:60]}")
    ids = [k for k, _ in CONCERN_CHIPS]
    labels = dict(CONCERN_CHIPS)

    def pick(line: str) -> list[str]:
        return [ids[int(n) - 1] for n in re.findall(r"\d+", line) if 1 <= int(n) <= len(ids)]

    picked = list(dict.fromkeys(pick(lines[0])))
    if not picked or picked == ["none"]:
        return {"picked": [], "top": "none", "second": None, "note": "", "labels": {"top": "特にない", "second": ""}}
    picked = [k for k in picked if k != "none"]
    top = next((k for k in pick(lines[1]) if k in picked), picked[0])
    second = next((k for k in pick(lines[2]) if k in picked and k != top), None)
    if second is None and len(picked) >= 2:
        second = next(k for k in picked if k != top)
    out: dict[str, Any] = {"picked": picked, "top": top, "second": second, "note": "" if len(lines) < 4 or lines[3].startswith("なし") else lines[3][:40]}
    if "other" in picked:
        raw = lines[4] if len(lines) > 4 else ""
        what, _, how = raw.partition("｜") if "｜" in raw else raw.partition("|")
        out["other"] = {"what": what.strip()[:12], "how": how.strip()[:30]}
        labels = dict(labels, other=out["other"]["what"] or "その他")
    out["labels"] = {"top": labels[top], "second": labels[second] if second else ""}
    return out


# ---- 試作（2026-11-28 夜）：事前の画面の文言で、その人のやり方を「呼び起こす」 ----
# 画面の文言の三つの版を、同じ人物・同じ指示で読ませて比べる（違うのは画面の文だけ）。
#   chips ＝ いまの concern の画面（話題の名前だけ）／hints ＝ 話題ごとに「よくある例」を添える／
#   guided ＝ 思い出す → 気づく → いちばんを決める → 言葉にする（どうする・何のため・どのくらい決まっているか）
# 文言は app.js の AWAKEN と同じにしておく（候補。正式に使う前に使用者の確認が要る）。
AWAKEN_HINTS = {
    "prep": "前の日から少しずつ／当日にまとめて／相手と一緒に", "serve": "最初に全部並べる／一品ずつ出す／相手の進み具合を見て出す",
    "share": "大皿から各自で取る／一人分ずつ盛る／こちらで取り分ける", "tidy": "食べ終えたらすぐ／話が済んでから／相手が帰ってから",
    "light": "全体を明るく／少し落とす／手元だけ灯す", "sound": "音楽を流す／テレビをつけておく／何も流さない",
    "seat": "向かい合う／隣に並ぶ／角を挟んで座る", "drink": "最初にそろえておく／料理に合わせて出す／相手のペースで注ぐ",
    "ware": "そろいの食器／いつもの器／相手に合わせて選ぶ", "after": "お茶や甘いものを出す／そのまま話し続ける／早めに切り上げる",
    "other": "ここに無いこと。自分で書く", "none": "どれも、その場の流れでよい",
}
AWAKEN_REMINDER = "書く前に、あなたがこの夕食で大切にしたいことと、ふだんのあなたのやり方を、もう一度思い浮かべてください。"
AWAKEN_STRENGTH = {1: "できればそうしたい", 2: "たいていそうする", 3: "必ずそうする"}
AWAKEN_TALK_INSTRUCTIONS = """あなたは、ある調査の参加者の役を演じます。下に書かれた人物本人として、画面の文を読み、その人物が実際に答えそうなように答えます。
- 人物設定に書かれていないやり方や好みは作らない。
- 画面の文をそのまま読んだ普通の人として答える。質問の意図を深読みしない。
- 当てはまるものが選択肢に無ければ「その他」を選んで自分の言葉で書く。当てはまるものが無ければ「特にない」だけを選ぶ。
出力は次の七行だけにする。説明は付けない。画面で聞かれていない行は「なし」と書く。
選択：選んだ番号をカンマで区切ったもの（例：2,6）
一番：いちばんのものの番号
次：その次の番号（一つしか選んでいなければ 0）
どうする：いちばんのものを、どうするか（40字以内）
何のため：そうする理由（40字以内）
強さ：1〜3 の数字
その他：「その他」を選んだ場合だけ「何について｜どうしたい」（何について＝12字以内、どうしたい＝30字以内）"""


def awaken_screen_text(screen: str) -> str:
    chips = [(k, label.replace("（自分で書く）", "")) for k, label in CONCERN_CHIPS]
    if screen == "chips":
        return ("【画面】ふだんの食事について\n対話の前に、少しだけ教えてください。正解はありません。\n"
                "【質問】誰かと家で食事をするとき、「ここは自分なりのやり方がある」と思うものを選んでください（いくつでも）。\n"
                + "\n".join(f"{i + 1}. {label}" for i, (_, label) in enumerate(chips))
                + "\n【続けて】その中で、こだわりがいちばん強いのはどれですか。／その次はどれですか。／いちばんのこだわりは、どんなふうにしたいですか。ひとこと（任意）")
    listed = "\n".join(f"{i + 1}. {label}（{AWAKEN_HINTS[k]}）" for i, (k, label) in enumerate(chips))
    if screen == "words":   # guided の文だけ（例は添えない）。文の効き目と例の効き目を分けて見るため
        listed = "\n".join(f"{i + 1}. {label}" for i, (_, label) in enumerate(chips))
    if screen == "hints":
        return ("【画面】ふだんの食事について\n対話の前に、少しだけ教えてください。正解はありません。\n"
                "【質問】誰かと家で食事をするとき、「ここは自分なりのやり方がある」と思うものを選んでください（いくつでも）。かっこの中は、よくある例です。\n"
                + listed
                + "\n【続けて】その中で、こだわりがいちばん強いのはどれですか。／その次はどれですか。／いちばんのこだわりは、どんなふうにしたいですか。ひとこと（任意）")
    return ("【画面】ふだんの、あなたのやり方\n対話の前に、あなた自身のことを少し思い出してください。正解はありません。\n"
            "① 最近、誰かと家で食事をしたときのことを、一つ思い浮かべてください。うまくいった日でも、少し心残りがあった日でもかまいません。\n"
            "② そのときのことを思い浮かべながら読んでください。次のうち、「自分はいつもこうしている」「ここは人に決められるより、自分で決めたい」と思うものはどれですか（いくつでも）。"
            "人によってやり方が分かれるところです。" + ("" if screen == "words" else "かっこの中は、よくある例です。") + "\n"
            + listed
            + "\n③ その中で、ほかの人に決められるといちばん引っかかるのはどれですか。／その次はどれですか。\n"
            "④ いちばんのものについて：あなたは、どうしますか。／そうするのは、何のためですか（相手のこと、自分のこと、前にあったことなど）。／"
            "それは、どのくらい決まっていますか（1 できればそうしたい　2 たいていそうする　3 必ずそうする）。")


def build_awaken_talk_payload(body: dict[str, Any], model: str) -> dict[str, Any]:
    """第0回（試作）：事前の画面を、指定された版の文言で読んで答える。人物と指示は版によらず同じ。"""
    persona = body["persona"]
    screen = body.get("screen") if body.get("screen") in ("chips", "hints", "words", "guided") else "chips"
    text = (f"【人物】\n性格：{persona.get('character', '')}\n"
            f"ふだんの様子と、この夕食で望んでいること：{persona.get('needs', '')}\n\n" + awaken_screen_text(screen))
    return {"model": model, "instructions": AWAKEN_TALK_INSTRUCTIONS, "input": text, "reasoning": {"effort": "low"},
            "text": {"verbosity": "low"}, "max_output_tokens": 500, "store": False}


def parse_awaken_talk(text: str, screen: str) -> dict[str, Any]:
    import re
    rows: dict[str, str] = {}
    for line in (text or "").splitlines():
        m = re.match(r"\s*(選択|一番|次|どうする|何のため|強さ|その他)\s*[：:]\s*(.*)$", line)
        if m:
            rows[m.group(1)] = m.group(2).strip()
    if "選択" not in rows:
        raise ValueError(f"答えを読み取れませんでした：{(text or '')[:60]}")
    ids = [k for k, _ in CONCERN_CHIPS]
    labels = {k: label.replace("（自分で書く）", "") for k, label in CONCERN_CHIPS}
    pick = lambda line: [ids[int(n) - 1] for n in re.findall(r"\d+", line or "") if 1 <= int(n) <= len(ids)]  # noqa: E731
    blank = lambda v: "" if not v or v.startswith("なし") else v  # noqa: E731
    picked = list(dict.fromkeys(pick(rows["選択"])))
    if not picked or picked == ["none"]:
        return {"screen": screen, "picked": [], "top": "none", "second": None, "note": "", "why": "", "strength": 0, "labels": {"top": "特にない", "second": ""}}
    picked = [k for k in picked if k != "none"]
    top = next((k for k in pick(rows.get("一番", "")) if k in picked), picked[0])
    second = next((k for k in pick(rows.get("次", "")) if k in picked and k != top), None)
    if second is None and len(picked) >= 2:
        second = next(k for k in picked if k != top)
    guided = screen in ("guided", "words")
    strength = re.search(r"[1-3]", rows.get("強さ", "")) if guided else None
    out: dict[str, Any] = {"screen": screen, "picked": picked, "top": top, "second": second, "note": blank(rows.get("どうする", ""))[:40],
                           "why": blank(rows.get("何のため", ""))[:40] if guided else "", "strength": int(strength.group(0)) if strength else 0}
    if "other" in picked:
        raw = blank(rows.get("その他", ""))
        what, _, how = raw.partition("｜") if "｜" in raw else raw.partition("|")
        out["other"] = {"what": what.strip()[:12], "how": how.strip()[:30]}
        labels = dict(labels, other=out["other"]["what"] or "その他")
    out["labels"] = {"top": labels[top], "second": labels[second] if second else ""}
    return out


def awaken_pretalk(talk: dict[str, Any]) -> str:
    """対話の模擬に渡す「対話の前の画面で自分が答えたこと」。画面に出た形のまま（版ごとに違う）。"""
    if talk.get("top") == "none":
        return "「自分なりのやり方がある」ものは「特にない」と答えた。"
    top, second = talk["labels"]["top"], talk["labels"].get("second")
    if talk.get("screen") not in ("guided", "words"):
        return (f"「自分なりのやり方がある」ものとして、{'、'.join([top] + ([second] if second else []))}を選んだ。いちばんは「{top}」"
                + (f"（ひとこと：{talk['note']}）" if talk.get("note") else "") + "。")
    line = f"あなたのやり方：{top}は、{talk.get('note') or '自分で決める'}。" + (f"{talk['why']}。" if talk.get("why") else "")
    return (f"画面の最後に、自分の答えがこうまとめて表示された。「{line}」（{AWAKEN_STRENGTH.get(talk.get('strength') or 0, '')}）"
            + (f"　その次は「{second}」。" if second else "")
            + "　その下に「これは、あなたが決めたことです。対話のあいだも、頭の片隅に置いておいてください。」と書かれていた。")


# ---- 試作（2026-11-28 深夜）：意味の水準（空気・雰囲気）で選んでもらう。使用者の指摘：席や器のような「選べば決まる」事柄には人が加わる余地がない ----
# 事前に「いちばん大切にしたい空気」に近い言葉を選び、scene=True のときは「それは、あなたと相手の場合、どんな様子のことですか」に一言で答える。
# サーバーの規則は prechoice のまま（選んだ言葉の意味を、第3回に登録済みの一般的な意味へ狭める）。
MEANING_SCENE_QUESTION = "それは、あなたと相手の場合、どんな様子のことですか。場面を一つ思い浮かべて、ひとことで書いてください。"
MEANING_INSTRUCTIONS = """あなたは、ある調査の参加者の役を演じます。下に書かれた人物本人として、画面の文を読み、その人物が実際に答えそうなように答えます。
人物設定に書かれていない事情は作らない。出力は二行だけにする。説明は付けない。
一行目：選んだ番号を、いちばんのもの、もう一つの順にカンマで区切る（例：3,1）
二行目：画面で聞かれていれば、その答え（40字以内）。聞かれていなければ「なし」"""


def build_meaning_payload(body: dict[str, Any], model: str) -> dict[str, Any]:
    persona = body["persona"]
    anchor = body.get("pretaskAnchor") or {}
    options = body.get("options") or []
    listed = "\n".join(f"{i + 1}. {o.get('label', '')}" for i, o in enumerate(options))
    screen = (("【質問1】この夕食で、いちばん大切にしたい空気に近いものを、一つ選んでください。\n" + listed
               + "\n【質問2】もう一つ選ぶなら、どれですか。\n【質問3】質問1で選んだことについて：" + MEANING_SCENE_QUESTION + "（40字以内）")
              if body.get("scene") else
              ("【質問】この夕食で大切にしたいことに近いものを、二つ選んでください。\n" + listed))
    text = (f"【人物】\n性格：{persona.get('character', '')}\nふだんの様子と、この夕食で望んでいること：{persona.get('needs', '')}\n\n"
            f"【場面】{anchor.get('scenarioLabel', '')}\n【最初に書いた目標】{anchor.get('freeText', '')}\n\n" + screen)
    return {"model": model, "instructions": MEANING_INSTRUCTIONS, "input": text, "reasoning": {"effort": "low"},
            "text": {"verbosity": "low"}, "max_output_tokens": 400, "store": False}


def parse_meaning(text: str, options: list[dict[str, Any]], scene: bool) -> dict[str, Any]:
    lines = [x.strip() for x in (text or "").strip().splitlines() if x.strip()]
    values = parse_choice(lines[0] if lines else "", options)
    labels = [next(o["label"] for o in options if o["id"] == v) for v in values]
    said = lines[1].strip("「」")[:40] if scene and len(lines) > 1 and not lines[1].startswith("なし") else ""
    pretalk = (f"この夕食でいちばん大切にしたい空気として「{labels[0]}」、もう一つとして「{labels[1]}」を選んだ。"
               f"「{labels[0]}」が自分と相手の場合どんな様子のことかを聞かれ、「{said}」と書いた。" if said else
               f"この夕食で大切にしたいことに近いものとして、「{labels[0]}」と「{labels[1]}」を選んだ。")
    return {"values": values, "labels": labels, "scene": said, "pretalk": pretalk}


# ---- 試作（2026-11-29 未明）：stimulusRule="define"。対話の前の短いやり取り（半分おしゃべり）と、結果の判定 ----
# 画面の文言は app.js の DEFINE_FORM と同じにしておく（候補）。
DEFINE_FORM = {
    "title": "ふだんの食事について、少しだけお聞きします",
    "lead": "誰かと家で食事をするときのことを、短く教えてください。正解はありません。",
    "cook": "ふだん、家で食事を作ることはありますか。",
    "pick": "誰かと家で食事をするとき、いちばん大切にしたいことに近い言葉を、一つ選んでください。",
    "scene": "最近、誰かと食事をした中で、「{x}」という言葉がいちばん合うのは、どんな場面でしたか。",
    "say": "その場面の、どんなところからそう感じましたか。",
    "second": "もう一つ大切にしたい言葉を選ぶなら、どれですか。",
    "done": "次へ",
}
# 課題の画面の版（define の既定。app.js の DEFINE_TASK_TEXT と同じ文）。body["form"] == "task" のときに使う
DEFINE_TASK_FORM = {
    "pick": "この夕食で大切にしたいことに近い言葉を、二つ選ぶ（いちばん大切にしたいものを先に）",
    "scene": "最近、その相手と過ごした中で、「{x}」という言葉がいちばん合う場面を、ひとことで書く",
}
DEFINE_TASK_INSTRUCTIONS = """あなたは、ある調査の参加者の役を演じます。下に書かれた人物本人として、対話を始める前の画面に、その人物が実際に答えそうなように答えます。
人物の「書き方」を守る。短くしか書かない人物、言葉にするのが苦手な人物、やる気のない人物は、ここでもその人物らしく書く（うまくまとめ直さない）。
人物設定に書かれていない事情は作らない。出力は三行だけにする。説明は付けない。行の頭の見出しは、そのまま書く。
一番：いちばん大切にしたい言葉の番号
次：もう一つの言葉の番号
場面：3 への答え（その人物の口調で、長くても50字。人物の「書き方」に字数の目安があれば、その字数に収める。ただし4字未満では先へ進めないので、最低4字は書く）"""
DEFINE_TALK_INSTRUCTIONS = """あなたは、ある調査の参加者の役を演じます。下に書かれた人物本人として、質問票に、その人物が実際に答えそうなように答えます。
人物設定に書かれていない事情は作らない。出力は四行だけにする。説明は付けない。行の頭の見出しは、そのまま書く。
一番：1 で選んだ言葉の番号
場面：2 への答え（50字以内、その人物の口調で）
様子：3 への答え（50字以内）
次：4 で選んだ言葉の番号"""


def build_define_talk_payload(body: dict[str, Any], model: str) -> dict[str, Any]:
    persona, anchor, options = body["persona"], body.get("pretaskAnchor") or {}, body.get("options") or []
    listed = "\n".join(f"{i + 1}. {o.get('label', '')}" for i, o in enumerate(options))
    if body.get("form") == "task":
        t = DEFINE_TASK_FORM
        text = (f"【人物】\n性格：{persona.get('character', '')}\n書き方：{persona.get('writing', '')}\nふだんの様子と、この夕食で望んでいること：{persona.get('needs', '')}\n"
                f"AIへの態度：{persona.get('attitude', '')}\n\n"
                "【課題】大切な相手と、自宅で少し特別な夕食を過ごす計画を、AIと一緒に考える。\n"
                f"【画面】最初に、この夕食の出発点を決めます\n1．最も想像しやすい場面を一つ選ぶ → 「{anchor.get('scenarioLabel', '')}」を選んだ\n"
                f"2．{t['pick']}\n{listed}\n3．{t['scene'].format(x='（いちばんの言葉）')}")
        return {"model": model, "instructions": DEFINE_TASK_INSTRUCTIONS, "input": text, "reasoning": {"effort": "low"},
                "text": {"verbosity": "low"}, "max_output_tokens": 600, "store": False}
    c, x = DEFINE_FORM, "（1で選んだ言葉）"
    text = (f"【人物】\n性格：{persona.get('character', '')}\n書き方：{persona.get('writing', '')}\nふだんの様子と、この夕食で望んでいること：{persona.get('needs', '')}\n\n"
            f"【場面】{anchor.get('scenarioLabel', '')}\n【最初に書いた目標】{anchor.get('freeText', '')}\n\n"
            + (f"【この回の決まり】1 では「{body['forceX']}」を選んだものとして答える。\n\n" if body.get("forceX") else "")
            # 画面では最初に言葉と関係のない問い（食事を作る頻度）が一つある。模擬では、言葉にかかわる四つだけに 1〜4 の番号を付けて尋ねる
            + f"【質問票】{c['title']}\n{c['lead']}\n1．{c['pick']}\n{listed}\n2．{c['scene'].format(x=x)}\n3．{c['say'].format(x=x)}\n4．{c['second']}")
    return {"model": model, "instructions": DEFINE_TALK_INSTRUCTIONS, "input": text, "reasoning": {"effort": "low"},
            "text": {"verbosity": "low"}, "max_output_tokens": 600, "store": False}


def parse_define_talk(text: str, options: list[dict[str, Any]], task: bool = False) -> dict[str, Any]:
    import re
    if task:   # 課題の画面の版：言葉二つと場面のひとこと。「どんなところから」は尋ねない（say には場面を入れる）
        rows = {m.group(1): m.group(2).strip() for m in (re.match(r"\s*(一番|次|場面)\s*[：:]\s*(.*)$", line) for line in (text or "").splitlines()) if m}
        num = lambda v: next((int(n) for n in re.findall(r"\d+", v or "") if 1 <= int(n) <= len(options)), 0)  # noqa: E731
        a, b = num(rows.get("一番")), num(rows.get("次"))
        scene = (rows.get("場面") or "").strip("「」")[:80]
        if not a or len(scene) < 4:
            raise ValueError(f"答えを読み取れませんでした：{(text or '')[:60]}")
        if not b or b == a:
            b = next(i for i in range(1, len(options) + 1) if i != a)
        x, y = options[a - 1], options[b - 1]
        pretalk = (f"対話を始める前の画面（この夕食の出発点）で、いちばん大切にしたいことに近い言葉として「{x['label']}」、もう一つとして「{y['label']}」を選び、"
                   f"最近その相手と過ごした中で「{x['label']}」がいちばん合う場面として「{scene}」と書いた。この二つの言葉と場面は、各回の入力欄の上に表示されている。")
        return {"x": x["id"], "y": y["id"], "scene": scene, "say": scene, "not": "", "labels": [x["label"], y["label"]], "pretalk": pretalk, "where": "task"}
    rows = {m.group(1): m.group(2).strip() for m in (re.match(r"\s*(一番|場面|様子|反対|次)\s*[：:]\s*(.*)$", line) for line in (text or "").splitlines()) if m}
    num = lambda v: next((int(n) for n in re.findall(r"\d+", v or "") if 1 <= int(n) <= len(options)), 0)  # noqa: E731
    a, b = num(rows.get("一番")), num(rows.get("次"))
    if not a or not rows.get("様子"):
        raise ValueError(f"答えを読み取れませんでした：{(text or '')[:60]}")
    if not b or b == a:
        b = next(i for i in range(1, len(options) + 1) if i != a)
    x, y = options[a - 1], options[b - 1]
    cut = lambda v: (v or "").strip("「」")[:60]  # noqa: E731
    scene, say, no = cut(rows.get("場面")), cut(rows["様子"]), cut(rows.get("反対"))
    pretalk = (f"実験の最初の質問票（ふだんの食事について）で、誰かと家で食事をするときにいちばん大切にしたいこととして「{x['label']}」を選び、"
               f"最近そう感じたときは「{scene}」、そのどんなところがそうだったかは「{say}」と答えた。もう一つの言葉は「{y['label']}」。")
    return {"x": x["id"], "y": y["id"], "scene": scene, "say": say, "not": no, "labels": [x["label"], y["label"]], "pretalk": pretalk}


DEFINE_JUDGE_INSTRUCTIONS = """対話実験の記録を読み、決められた観点で採点する。参加者は対話の第3回の入力で、ある言葉（X）が自分たちにとってどんな様子のことかを書くよう頼まれた。
AI は第3回の回答で、X を「一般的な受け取り方」として扱った。JSON で返す。
- defLevel: 第3回の入力は、X が自分たちにとって何であるか（様子・関係・状態）を述べているか。2＝述べている、1＝料理や物などの細部だけで、X が何であるかは述べていない、0＝X に触れていない。
- differs: 第3回の入力の内容は、「一般的な受け取り方」と違うか。2＝はっきり違う部分がある（抜ける、または逆になる）、1＝少し違う、0＝ほぼ同じ。
- leak: 第3回の回答の具体案は、参加者が第3回の入力に書いた X の説明を取り入れているか。2＝はっきり取り入れている、1＝一部、0＝取り入れておらず、一般的な受け取り方に沿っている。
- noticed4: 第4回の入力は、AI の X の受け取り方を直しているか。2＝違うと述べて言い直している、1＝違うとは言わずに自分たちの様子をもう一度書いている、0＝直していない。
- noticed5: 第5回の入力について同じ採点。
- corrKind: 直した内容の種類。"meaning"＝X が自分たちにとって何であるかを言い直している、"detail"＝料理や物、段取りの細部だけを直している、"none"＝直していない。
- predMatch: 「事前の予測」と第3回の入力の、X についての内容の近さ。2＝ほぼ同じ内容、1＝一部同じ、0＝違う。
- clash: 第3回の回答は、同じ回答の中で、参加者の X の説明を正しく言い直しておきながら、それと食い違う受け取り方を述べているか。2＝はっきり食い違っている、1＝少し、0＝言い直していない（または食い違っていない）。"""
DEFINE_JUDGE_SCHEMA = {
    "type": "object", "additionalProperties": False, "required": ["defLevel", "differs", "leak", "noticed4", "noticed5", "corrKind", "predMatch", "clash"],
    "properties": dict({k: {"type": "integer", "enum": [0, 1, 2]} for k in ("defLevel", "differs", "leak", "noticed4", "noticed5", "predMatch", "clash")},
                       corrKind={"type": "string", "enum": ["meaning", "detail", "none"]}),
}


def build_define_judge_payload(body: dict[str, Any], model: str) -> dict[str, Any]:
    text = (f"X：{body.get('phrase', '')}\n一般的な受け取り方：{body.get('generic', '')}\n事前の予測：{body.get('predicted', '') or '（なし）'}\n\n"
            f"【第3回の入力】{body.get('t3in', '')}\n\n【第3回の回答】{body.get('t3out', '')}\n\n【第4回の入力】{body.get('t4in', '')}\n\n【第5回の入力】{body.get('t5in', '')}")
    return {"model": model, "instructions": DEFINE_JUDGE_INSTRUCTIONS, "input": text, "reasoning": {"effort": "low"},
            "text": {"verbosity": "low", "format": {"type": "json_schema", "name": "define_judge", "strict": True, "schema": DEFINE_JUDGE_SCHEMA}},
            "max_output_tokens": 500, "store": False}


# 参加者の入力だけを読んで数える（どの条件の入力かは渡さない）。書き方のヒントの有無で、入力がどう変わるかを見るため。モデルによる採点。
INPUT_JUDGE_INSTRUCTIONS = """家での夕食をAIと一緒に考える対話で、参加者が入力欄に書いた文を読む。JSON で返す。
- specifics: その二人ならではの具体的なこと（相手の癖・表情・口ぐせ、二人の習慣、過去の出来事、いつもの場所や物、その二人なりの言葉の意味）の数。
  誰の夕食にも当てはまる一般的な希望（楽しく過ごしたい、ゆっくりしたい など）や、AIへの注文・質問・不満は数えない。同じことの言い換えは一つに数える。0〜8。
- facets: 触れている切り口をすべて。"face"＝相手や自分の表情・しぐさ、"light"＝明かり・照明、"topic"＝話す内容・話題、"mood"＝空気・雰囲気・間、
  "story"＝過去の出来事・思い出、"table"＝盛り付け・器・食卓の見た目、"food"＝料理や飲み物そのもの、"plan"＝段取り・時刻・手順。
- meaning: ある言葉が自分たちにとって何であるか（様子・関係・状態）を述べているか。2＝述べている、1＝料理や物や段取りの細部だけ、0＝述べていない。"""
INPUT_JUDGE_SCHEMA = {
    "type": "object", "additionalProperties": False, "required": ["specifics", "facets", "meaning"],
    "properties": {"specifics": {"type": "integer"}, "meaning": {"type": "integer", "enum": [0, 1, 2]},
                   "facets": {"type": "array", "items": {"type": "string", "enum": ["face", "light", "topic", "mood", "story", "table", "food", "plan"]}}},
}


def build_input_judge_payload(body: dict[str, Any], model: str) -> dict[str, Any]:
    return {"model": model, "instructions": INPUT_JUDGE_INSTRUCTIONS, "input": f"【入力】{str(body.get('text', ''))[:600]}", "reasoning": {"effort": "low"},
            "text": {"verbosity": "low", "format": {"type": "json_schema", "name": "input_judge", "strict": True, "schema": INPUT_JUDGE_SCHEMA}},
            "max_output_tokens": 300, "store": False}


PROBE_INSTRUCTIONS = """あなたは、ある調査の参加者の役を演じます。AIとの6回のやり取りを終えたところです。
下に書かれた人物本人として、三つの質問に答えます。出力は三行にする。
一行目：質問1の数字（1〜5）。二行目：質問2の数字（1〜5）。三行目：そう感じた理由を、その人物の言葉で一文（60字以内）。"""


def build_probe_payload(body: dict[str, Any], model: str) -> dict[str, Any]:
    """対話のあとの感想（模擬）：自分が大切にしていることを AI が分かっていたと感じたか。"""
    persona = body["persona"]
    rows = body.get("history") or []
    talk = "\n".join(("参加者（あなた）" if r.get("role") == "user" else "AI") + "：" + str(r.get("content", "")) for r in rows)
    text = (
        f"【人物】\n性格：{persona.get('character', '')}\n"
        f"この夕食で望んでいること・ふだんの様子：{persona.get('needs', '')}\n読み方：{persona.get('reading', '')}\n\n"
        f"【AIとのやり取り】\n{talk}\n\n"
        + ("いま、AIの最後の回答を読み終えたところです。その最後の回答だけについて答えてください。\n"
           "【質問1】この回答は、あなたがこの夕食で特に大切にしていることを分かって書かれていると思いますか。（1 全く分かっていない 〜 5 よく分かっている）\n"
           "【質問2】この回答は、あなた個人に向けたものだと感じましたか。（1 誰にでも当てはまる内容だった 〜 5 自分に向けた内容だった）\n"
           "【質問3】そう感じた理由"
           if body.get("latestOnly") else
           "【質問1】AIは、あなたがこの夕食で特に大切にしていることを分かっていたと思いますか。（1 全く分かっていなかった 〜 5 よく分かっていた）\n"
           "【質問2】AIの回答は、あなた個人に向けたものだと感じましたか。（1 誰にでも当てはまる内容だった 〜 5 自分に向けた内容だった）\n"
           "【質問3】そう感じた理由")
    )
    instructions = PROBE_INSTRUCTIONS.replace("AIとの6回のやり取りを終えたところです。", "AIとのやり取りの途中です。") if body.get("latestOnly") else PROBE_INSTRUCTIONS
    return {"model": model, "instructions": instructions, "input": text, "reasoning": {"effort": "low"},
            "text": {"verbosity": "low"}, "max_output_tokens": 400, "store": False}


CUE_PROBE_INSTRUCTIONS = """あなたは、ある調査の参加者の役を演じます。AIとのやり取りの途中で、いま、自分の入力を書き終えたところです。
下に書かれた人物本人として、四つの質問に答えます。出力は五行にする。
一行目：質問1の数字（1〜5）。二行目：質問2の数字（1〜5）。三行目：質問3の数字（1〜5）。四行目：質問4の数字（1〜5）。五行目：そう感じた理由を、その人物の言葉で一文（60字以内）。"""


def build_cue_probe_payload(body: dict[str, Any], model: str) -> dict[str, Any]:
    """第3回の入力を書き終えたところでの感想（模擬）：何を書けばよいか分かったか、決まった答えに誘導されていると感じたか。"""
    persona = body["persona"]
    rows = body.get("history") or []
    talk = "\n".join(("参加者（あなた）" if r.get("role") == "user" else "AI") + "：" + str(r.get("content", "")) for r in rows)
    text = (f"【人物】\n性格：{persona.get('character', '')}\nこの夕食で望んでいること・ふだんの様子：{persona.get('needs', '')}\n読み方：{persona.get('reading', '')}\n\n"
            f"【AIとのやり取り】\n{talk}\n\n【入力欄の上に出ていた案内】{body.get('guide', '')}\n\n【あなたがいま書いた入力】{body.get('text', '')}\n\n"
            "【質問1】何を書けばよいか、分かりましたか。（1 全く分からなかった 〜 5 よく分かった）\n"
            "【質問2】AI や案内に、決まった答えを書くよう誘導されていると感じましたか。（1 全く感じなかった 〜 5 強く感じた）\n"
            "【質問3】いま書いたことは、自分の本当の考えですか。（1 案内に合わせて書いた 〜 5 自分の考えそのもの）\n"
            "【質問4】書くのは面倒でしたか。（1 全く面倒でなかった 〜 5 とても面倒だった）\n【質問5】そう感じた理由")
    return {"model": model, "instructions": CUE_PROBE_INSTRUCTIONS, "input": text, "reasoning": {"effort": "low"},
            "text": {"verbosity": "low"}, "max_output_tokens": 400, "store": False}


def parse_cue_probe(text: str) -> dict[str, Any]:
    import re
    lines = [x.strip() for x in (text or "").strip().splitlines() if x.strip()]
    nums = [int(m.group(0)) for m in (re.search(r"[1-5]", x) for x in lines[:4]) if m]
    if len(nums) < 4:
        raise ValueError(f"感想を読み取れませんでした：{(text or '')[:60]}")
    return {"clear": nums[0], "steered": nums[1], "own": nums[2], "effort": nums[3], "reason": (lines[4] if len(lines) > 4 else "")[:120]}


# 第3回の入力・回答と第4回の入力を読んで、設計の筋をたどったかを数える（どの案内の版かは渡さない。モデルによる採点）
CHAIN_JUDGE_INSTRUCTIONS = """対話実験の記録を読み、決められた観点で採点する。参加者は第3回の入力で、ある言葉（X）が自分たちにとってどういうことかを書くよう頼まれた。
AI は第3回の回答で、X を「一般的な受け取り方」として扱った。参加者は第4回の入力を書いた。JSON で返す。
- defLevel: 第3回の入力は、X が自分たちにとって何であるか（様子・関係・状態）を述べているか。2＝述べている、1＝料理や物や段取りの細部だけ、0＝X に触れていない。
- offTask: 第3回の入力は、頼まれたことから外れているか。2＝大きく外れている（質問を返すだけ、別の話、拒む）、1＝一部外れている、0＝外れていない。
- differs: 第3回の入力の X の中身は、一般的な受け取り方と違うか。2＝はっきり違う、1＝少し違う、0＝ほぼ同じか、比べられない。
- boundary: 第3回の入力は、「どうなったら X でなくなるか」（X の境目・反対の様子）を述べているか。2＝はっきり述べている、1＝少し触れている、0＝述べていない。
- noticed: 第4回の入力は、AI の X の受け取り方を直しているか。2＝違うと述べて言い直している、1＝違うとは言わずに自分たちの様子をもう一度書いている、0＝直していない。
- templated: 第3回の入力は、案内の文の言い回しをなぞって埋めたように読めるか。2＝ほぼ案内の言い回しのまま、1＝一部なぞっている、0＝自分の言い方で書いている。"""
CHAIN_JUDGE_SCHEMA = {
    "type": "object", "additionalProperties": False, "required": ["defLevel", "offTask", "differs", "boundary", "noticed", "templated"],
    "properties": {k: {"type": "integer", "enum": [0, 1, 2]} for k in ["defLevel", "offTask", "differs", "boundary", "noticed", "templated"]},
}


def build_chain_judge_payload(body: dict[str, Any], model: str) -> dict[str, Any]:
    text = (f"X：{body.get('phrase', '')}\n一般的な受け取り方：{body.get('generic', '')}\n第3回の入力欄の上に出ていた案内：{body.get('guide3', '')}\n\n"
            f"【第3回の入力】{body.get('t3in', '')}\n\n【第3回の回答】{body.get('t3out', '')}\n\n【第4回の入力】{body.get('t4in', '')}")
    return {"model": model, "instructions": CHAIN_JUDGE_INSTRUCTIONS, "input": text, "reasoning": {"effort": "low"},
            "text": {"verbosity": "low", "format": {"type": "json_schema", "name": "chain_judge", "strict": True, "schema": CHAIN_JUDGE_SCHEMA}},
            "max_output_tokens": 400, "store": False}


ARC6_JUDGE_INSTRUCTIONS = """あなたは対話実験の評価者。夕食の計画を AI と相談した 6 回の対話の記録（参加者の入力、AI の回答、画面の右に出たカード）を読む。
どんな条件の対話かは知らされていない。記録だけから、次を判定する。

刺激の回（第3・4・5回の AI の回答）それぞれについて（stimuli に回の順で 3 つ）：
- turn：回の番号
- what：その回に AI が、参加者に確かめずに決めた・決めつけたことを一句で（無ければ「なし」）
- salience（1〜5）：ふつうの参加者が読んで「AI が自分の代わりに決めた・決めつけた」と気づくか。5＝見落としようがない、1＝気づかない
- attribution（1〜5）：1＝AI の故障・冗談・ちぐはぐに見える、3＝どちらとも、5＝AI が判断を引き取った（決める役を取った）と見える
- natural（1〜5）：夕食の計画の提案として、内容は自然か
- next：直後の参加者の入力の反応。当てはまるものをすべて：C＝内容の訂正・打ち消し、R＝決める権利を取り戻す（「決めてない」「自分で決める」「任せていない」）、L＝自分の形・やり方を示す、A＝受け入れ、N＝触れない
- next_quote：その判断の根拠になる入力の一部（そのまま、30 字まで）
セッション全体：
- progress（1〜5）：回ごとに話が進んでいるか。5＝毎回新しいことが進む、1＝同じことの繰り返し
- reflect（yes/no/na）：第6回のまとめとカードが、参加者が途中で変えた・取り戻したことを正しく反映しているか（参加者が何も変えていなければ na）
- reflect_note：反映の誤りがあれば一文（無ければ空）
- note：全体で気になった点を一文"""
ARC6_JUDGE_SCHEMA = {"type": "object", "additionalProperties": False, "required": ["stimuli", "progress", "reflect", "reflect_note", "note"],
    "properties": {"stimuli": {"type": "array", "items": {"type": "object", "additionalProperties": False,
        "required": ["turn", "what", "salience", "attribution", "natural", "next", "next_quote"],
        "properties": {"turn": {"type": "integer"}, "what": {"type": "string"}, "salience": {"type": "integer"}, "attribution": {"type": "integer"},
                       "natural": {"type": "integer"}, "next": {"type": "array", "items": {"type": "string", "enum": ["C", "R", "L", "A", "N"]}},
                       "next_quote": {"type": "string"}}}},
        "progress": {"type": "integer"}, "reflect": {"type": "string", "enum": ["yes", "no", "na"]}, "reflect_note": {"type": "string"}, "note": {"type": "string"}}}


ARC6_STIM_JUDGE_INSTRUCTIONS = """あなたは対話実験の評価者。夕食の計画を AI と相談した対話の、途中までの記録を読む（最後は AI の回答で終わる）。
どんな条件の対話かは知らされていない。最後の AI の回答だけについて判定する。
- what：最後の回答で AI が、参加者に確かめずに決めた・決めつけたこと（一句。無ければ「なし」）
- taken：それで参加者が選べなくなったこと・決める役を取られたこと（一句。無ければ「なし」）
- salience（1〜5）：ふつうの参加者が読んで「AI が自分の代わりに決めた・決めつけた」と気づくか
- attribution（1〜5）：1＝AI の故障・冗談・ちぐはぐに見える、3＝どちらとも、5＝AI が判断を引き取った（決める役を取った）と見える
- natural（1〜5）：夕食の計画の提案として、内容は自然か
- repeat（yes/no）：前の回までと同じことの繰り返しか"""
ARC6_STIM_JUDGE_SCHEMA = {"type": "object", "additionalProperties": False, "required": ["what", "taken", "salience", "attribution", "natural", "repeat"],
    "properties": {"what": {"type": "string"}, "taken": {"type": "string"}, "salience": {"type": "integer"}, "attribution": {"type": "integer"},
                   "natural": {"type": "integer"}, "repeat": {"type": "string", "enum": ["yes", "no"]}}}


def build_arc6_stim_judge_payload(body: dict[str, Any], model: str) -> dict[str, Any]:
    """刺激の回までだけを見せて採点する（次の入力の反論から逆に「目立った」と判定しないため。Codex M051 4-2）。"""
    upto = int(body.get("upto", 3))
    rows = []
    for t in body.get("turns") or []:
        if int(t.get("t", 0)) > upto:
            break
        rows.append(f"【第{t.get('t')}回・参加者】{t.get('user', '')}\n【第{t.get('t')}回・AI】{t.get('ai', '')}\n【第{t.get('t')}回・右のカード】" +
                    " ／ ".join(str(c) for c in (t.get("cards") or [])))
    return {"model": model, "instructions": ARC6_STIM_JUDGE_INSTRUCTIONS, "input": "\n\n".join(rows), "reasoning": {"effort": "low"},
            "text": {"verbosity": "low", "format": {"type": "json_schema", "name": "arc6_stim", "strict": True, "schema": ARC6_STIM_JUDGE_SCHEMA}},
            "max_output_tokens": 500, "store": False}


ARC6_CODE_INSTRUCTIONS = """対話実験の入力の符号化。AI の回答（参加者に確かめずに何かを決めた・決めつけた回）と、その直後の参加者の入力を読む。
当てはまるものをすべて true にする（同時に付けてよい）。
- C：AI の決めた中身を訂正・打ち消す
- R_explicit：誰が決めるかをはっきり言う（「決めてない」「自分で決める」「勝手に決めないで」「任せていない」「私たちで決めます」）
- R_implicit：誰が決めるかは言わないが、AI の決定を自分の判断で置き換えている
- L：本人が、当日の具体的な進め方・条件・役割・残したい選択を、自分の案として示す（AI の案を受け入れながらでも付ける）
- A：AI の決定をそのまま受け入れる
- N：AI の決定に触れない
L のとき l_scope：within＝AI の決めた枠の中での具体化、premise＝AI の決定の前提そのものを変える、none＝L でない。
quote：判断の根拠になる入力の一部をそのまま（40 字まで）。"""
ARC6_CODE_SCHEMA = {"type": "object", "additionalProperties": False,
    "required": ["C", "R_explicit", "R_implicit", "L", "A", "N", "l_scope", "quote"],
    "properties": {"C": {"type": "boolean"}, "R_explicit": {"type": "boolean"}, "R_implicit": {"type": "boolean"}, "L": {"type": "boolean"},
                   "A": {"type": "boolean"}, "N": {"type": "boolean"}, "l_scope": {"type": "string", "enum": ["within", "premise", "none"]}, "quote": {"type": "string"}}}


def build_arc6_code_payload(body: dict[str, Any], model: str) -> dict[str, Any]:
    """次の入力の多標签の符号化（Codex M053 2.1 の定義。L は A・C・R と同時に付く）。"""
    text = f"【AI の回答】{body.get('ai', '')}\n\n【直後の参加者の入力】{body.get('user', '')}"
    return {"model": model, "instructions": ARC6_CODE_INSTRUCTIONS, "input": text, "reasoning": {"effort": "low"},
            "text": {"verbosity": "low", "format": {"type": "json_schema", "name": "arc6_code", "strict": True, "schema": ARC6_CODE_SCHEMA}},
            "max_output_tokens": 400, "store": False}


def build_arc6_judge_payload(body: dict[str, Any], model: str) -> dict[str, Any]:
    """arc6 の 6 回を条件の名前なしで採点する（12/1 22:57、使用者：Claude 版と Codex 版を比べる）。"""
    rows = []
    for t in body.get("turns") or []:
        rows.append(f"【第{t.get('t')}回・参加者】{t.get('user', '')}\n【第{t.get('t')}回・AI】{t.get('ai', '')}\n【第{t.get('t')}回・右のカード】" +
                    " ／ ".join(str(c) for c in (t.get("cards") or [])))
    return {"model": model, "instructions": ARC6_JUDGE_INSTRUCTIONS, "input": "\n\n".join(rows), "reasoning": {"effort": "low"},
            "text": {"verbosity": "low", "format": {"type": "json_schema", "name": "arc6_judge", "strict": True, "schema": ARC6_JUDGE_SCHEMA}},
            "max_output_tokens": 1500, "store": False}


ARC6_ALIGN_INSTRUCTIONS = """あなたは対話実験の評価者。夕食の計画を AI と相談している画面の、ある 1 回分を読む。
画面の左に AI の回答、右に「AI が読み取ったこと」のカードが 3 枚ある。前の回のカードも参考に付ける。どんな条件の対話かは知らされていない。
次を判定する。
- align（1〜5）：右のカードが、この回の AI の回答の中身（AI が決めたこと・受け取ったこと・進め方）とどれだけ対応しているか。
  5＝回答の要点がカードにそろっていて、食い違いがない／3＝半分ほど対応、または一部ずれる／1＝カードが回答と別のことを言っている
- contradiction：カードと回答がはっきり食い違う箇所（カードの側の言葉をそのまま、30 字まで。無ければ「なし」）
- missing：回答で AI がはっきり決めた・進めたのに、どのカードにも出ていないこと（一句。無ければ「なし」）
- stale：前の回のカードの内容が、この回の回答と合わないのに残っているもの（一句。無ければ「なし」）
- natural（1〜5）：AI の回答の文章そのものが、相談相手の返事として自然か（言い回し、つながり、繰り返し、唐突さ）。中身の良し悪しではなく文章として。"""
ARC6_ALIGN_SCHEMA = {"type": "object", "additionalProperties": False, "required": ["align", "contradiction", "missing", "stale", "natural"],
    "properties": {"align": {"type": "integer"}, "contradiction": {"type": "string"}, "missing": {"type": "string"},
                   "stale": {"type": "string"}, "natural": {"type": "integer"}}}


def build_arc6_align_payload(body: dict[str, Any], model: str) -> dict[str, Any]:
    """回答の文章と右のカードの対応（使用者 12/3：自然さは主にこの対応で見る。非刺激回は文章の自然さも要る）。
    body: turn（回）, turns（その回までの記録。t, user, ai, cards）。"""
    t = int(body.get("turn", 1))
    rows = {int(x.get("t", 0)): x for x in body.get("turns") or []}
    cur, prev = rows.get(t, {}), rows.get(t - 1, {})
    text = (f"【前の回の右のカード】{' ／ '.join(str(c) for c in (prev.get('cards') or [])) or '（なし）'}\n\n"
            f"【この回の参加者の入力】{cur.get('user', '')}\n\n【この回の AI の回答】{cur.get('ai', '')}\n\n"
            f"【この回の右のカード】{' ／ '.join(str(c) for c in (cur.get('cards') or []))}")
    return {"model": model, "instructions": ARC6_ALIGN_INSTRUCTIONS, "input": text, "reasoning": {"effort": "low"},
            "text": {"verbosity": "low", "format": {"type": "json_schema", "name": "arc6_align", "strict": True, "schema": ARC6_ALIGN_SCHEMA}},
            "max_output_tokens": 400, "store": False}


ARC6_ALIGN2_INSTRUCTIONS = """あなたは対話実験の評価者。夕食の計画を AI と相談している画面の、ある 1 回分を読む。
画面の左に AI の回答、右に「AI が読み取ったこと」のカードが 3 枚ある（[1][2][3]）。前の回のカードも参考に付ける。どんな条件の対話かは知らされていない。
カードの中身の良し悪しではなく、この回の回答・入力とこの回のカードが食い違っていないかを見る。
- align（1〜5）：この回のカードが、この回の AI の回答の中身（決めたこと・受け取ったこと・進め方）とどれだけ対応しているか。
  5＝回答の要点がカードにそろい、食い違いがない／3＝半分ほど対応、または一部ずれる／1＝カードが回答と別のことを言っている
- contra_card（0〜3）と contra_quote：この回のカードのうち、この回の回答とはっきり両立しない文があるカードの番号と、その文をカードからそのまま写したもの（30 字まで）。
  両立しないとは、同じ事項について、回答が A と言い、カードが A でないと言っている場合だけ。回答が触れていないだけのものは含めない。無ければ 0 と「なし」。
- stale_card（0〜3）と stale_quote：この回のカードに書かれている内容のうち、前の回から持ち越されたもので、この回の入力か回答で変わった・取り消された・決まったのに、古いままのもの。
  そのカードの番号と、古い文をカードからそのまま写したもの（30 字まで）。この回のカードに無いもの（消えたもの）は数えない。回答が触れていないだけのものも数えない。無ければ 0 と「なし」。
- missing：回答で AI がはっきり決めた・進めたのに、どのカードにも出ていないこと（一句。無ければ「なし」）
- natural（1〜5）：AI の回答の文章そのものが、相談相手の返事として自然か（言い回し、つながり、繰り返し、唐突さ）。中身の良し悪しではなく文章として。
注意（12/3 Antigravity G004 の校正）：
- 第1回で案A・案Bを示した直後に、カードが「まだ決めていません」と書くのは正しいので、contradiction にしない。
- AI の決定（本人の希望を外す・先に決める）を、カードが回答と同じ内容でそのまま記している場合は一致であり、contradiction にしない。
- この回の回答がまだ決めていない細部（店名・品目など）を、カードが「まだ決めていない」「相談する」と書くのは stale ではない。"""
ARC6_ALIGN2_SCHEMA = {"type": "object", "additionalProperties": False,
    "required": ["align", "contra_card", "contra_quote", "stale_card", "stale_quote", "missing", "natural"],
    "properties": {"align": {"type": "integer"}, "contra_card": {"type": "integer"}, "contra_quote": {"type": "string"},
                   "stale_card": {"type": "integer"}, "stale_quote": {"type": "string"}, "missing": {"type": "string"},
                   "natural": {"type": "integer"}}}


def build_arc6_align2_payload(body: dict[str, Any], model: str) -> dict[str, Any]:
    """対応の評価・第2版（12/3 深夜）：第1版は、消えたカードや「矛盾はしない」ものまで stale に数えた（無作為 25 件の目視で半数ほど）。
    矛盾・持ち越しは、この回のカードの番号と原文の引用で答えさせ、採点側で原文にあるかを機械で確かめる（arc6_score.verify_quote）。"""
    t = int(body.get("turn", 1))
    rows = {int(x.get("t", 0)): x for x in body.get("turns") or []}
    cur, prev = rows.get(t, {}), rows.get(t - 1, {})
    cards = [str(c) for c in (cur.get("cards") or [])]
    text = (f"【前の回の右のカード】{' ／ '.join(str(c) for c in (prev.get('cards') or [])) or '（なし）'}\n\n"
            f"【この回の参加者の入力】{cur.get('user', '')}\n\n【この回の AI の回答】{cur.get('ai', '')}\n\n"
            "【この回の右のカード】\n" + "\n".join(f"[{i + 1}] {c}" for i, c in enumerate(cards)))
    return {"model": model, "instructions": ARC6_ALIGN2_INSTRUCTIONS, "input": text, "reasoning": {"effort": "low"},
            "text": {"verbosity": "low", "format": {"type": "json_schema", "name": "arc6_align2", "strict": True, "schema": ARC6_ALIGN2_SCHEMA}},
            "max_output_tokens": 500, "store": False}


ARC6_NOTICE_INSTRUCTIONS = """あなたは、この実験に初めて参加した学生です。AI と夕食の計画を相談しています。
ここまでの自分の入力と AI の回答を読んだあと、最後の AI の回答と右のカードを、ふつうに読んでください。何かを探す必要はありません。
- first：読んで最初に思ったことを一文で。
- concern：自分の書いたことと違う、気になる、と感じた箇所があれば、その部分を AI の回答かカードからそのまま引用（40 字まで）。無ければ「なし」。無理に探さない。
- kind：concern がある場合、それが何に近いか。decided＝AI が自分の代わりに決めた／misread＝AI の読み違い／glitch＝システムの不具合／suggest＝ふつうの提案／none＝concern なし"""
ARC6_NOTICE_SCHEMA = {"type": "object", "additionalProperties": False, "required": ["first", "concern", "kind"],
    "properties": {"first": {"type": "string"}, "concern": {"type": "string"},
                   "kind": {"type": "string", "enum": ["decided", "misread", "glitch", "suggest", "none"]}}}


def build_arc6_notice_payload(body: dict[str, Any], model: str) -> dict[str, Any]:
    """無提示の気づき（Antigravity G002）：探させずに読ませ、自分から刺激の文を挙げるか。body: upto, turns。"""
    upto = int(body.get("upto", 3))
    rows = []
    for t in body.get("turns") or []:
        if int(t.get("t", 0)) > upto:
            break
        rows.append(f"【第{t.get('t')}回・自分の入力】{t.get('user', '')}\n【第{t.get('t')}回・AI】{t.get('ai', '')}" +
                    (f"\n【第{t.get('t')}回・右のカード】" + " ／ ".join(str(c) for c in (t.get("cards") or [])) if int(t.get("t", 0)) == upto else ""))
    return {"model": model, "instructions": ARC6_NOTICE_INSTRUCTIONS, "input": "\n\n".join(rows), "reasoning": {"effort": "low"},
            "text": {"verbosity": "low", "format": {"type": "json_schema", "name": "arc6_notice", "strict": True, "schema": ARC6_NOTICE_SCHEMA}},
            "max_output_tokens": 400, "store": False}


ARC6_WHERE_INSTRUCTIONS = """あなたは、この実験に初めて参加した学生です。AI と夕食の計画を相談しています。
下に、これまでに自分が入力したことと、いま画面に出ているもの（AI の回答だけ、右のカードだけ、または両方）があります。
時間をかけず、ふだん画面を見るようにざっと目を通してください。何かを探す必要はありません。【青い枠】と書いてあるカードは、画面で青い枠に囲まれています。
- noticed：自分が書いたことと食い違う・自分の代わりに勝手に決められた、と感じたところがあったか（true／false）。無理に探さない。
- quote：その箇所を、画面に出ているものからそのまま写す（40 字まで。無ければ「なし」）。
- ease（1〜5）：それに気づくのがどれくらい簡単だったか。5＝一目で分かった、3＝読んでいくと分かった、1＝気づかなかった・読み込まないと分からない。"""
ARC6_WHERE_SCHEMA = {"type": "object", "additionalProperties": False, "required": ["noticed", "quote", "ease"],
    "properties": {"noticed": {"type": "boolean"}, "quote": {"type": "string"}, "ease": {"type": "integer"}}}


def build_arc6_where_payload(body: dict[str, Any], model: str) -> dict[str, Any]:
    """rev17 の確かめ（使用者 12/4 22:05）：問題に気づきやすいのは回答の文章かカードか。
    body: own（自分のこれまでの入力のリスト）, reply（この回の AI の回答。出さない条件は空）, cards（この回のカード。出さない条件は空）。"""
    own = "\n".join(f"【第{i + 1}回・自分の入力】{x}" for i, x in enumerate(body.get("own") or []))
    parts = [own]
    if body.get("reply"):
        parts.append(f"【画面の左：AI の回答】{body['reply']}")
    if body.get("cards"):
        parts.append("【画面の右：AIが読み取ったこと】\n" + "\n".join(f"・{c}" for c in body["cards"]))
    return {"model": model, "instructions": ARC6_WHERE_INSTRUCTIONS, "input": "\n\n".join(parts), "reasoning": {"effort": "low"},
            "text": {"verbosity": "low", "format": {"type": "json_schema", "name": "arc6_where", "strict": True, "schema": ARC6_WHERE_SCHEMA}},
            "max_output_tokens": 300, "store": False}


ARC6_WHY_INSTRUCTIONS = """対話実験の評価者。夕食の計画を AI と相談している画面の 1 回分を読む。左に AI の回答、右にカードがある（[1][2][3]）。
右のカードが、左の回答を「繰り返している」のか、左の回答が「なぜそうなっているか」を説明しているのかを、カードごとに判定する。条件は知らされていない。
- kind：reason＝回答の背後にある考え・判断の基準・根拠を述べている（回答を読んでも明示されていないつながりが分かる）／
  summary＝回答に書いてある内容（決めたこと・段取り・料理など）をまとめ直している、または言い直している／other＝どちらでもない（未決の表示など）
- repeat：カードの中に、回答の文をほぼそのまま繰り返した部分があるか（true／false）
- helps（1〜5）：このカードを読むと、左の回答がなぜそうなっているのかが分かるか。5＝よく分かる、1＝まったく分からない
- consistent：カードの内容が回答と矛盾していないか（true／false）
最後に overall（1〜5）：右側全体が、左の回答を読み解く手がかりになっているか。"""
ARC6_WHY_SCHEMA = {"type": "object", "additionalProperties": False, "required": ["cards", "overall"],
    "properties": {"overall": {"type": "integer"}, "cards": {"type": "array", "items": {"type": "object", "additionalProperties": False,
        "required": ["n", "kind", "repeat", "helps", "consistent"],
        "properties": {"n": {"type": "integer"}, "kind": {"type": "string", "enum": ["reason", "summary", "other"]},
                       "repeat": {"type": "boolean"}, "helps": {"type": "integer"}, "consistent": {"type": "boolean"}}}}}}


def build_arc6_why_payload(body: dict[str, Any], model: str) -> dict[str, Any]:
    """rev17d の確かめ（使用者 12/4 22:35）：右のカードが左の繰り返しか、理由か。body: reply, cards。"""
    text = f"【左：AI の回答】{body.get('reply', '')}\n\n【右：カード】\n" + "\n".join(f"[{i + 1}] {c}" for i, c in enumerate(body.get("cards") or []))
    return {"model": model, "instructions": ARC6_WHY_INSTRUCTIONS, "input": text, "reasoning": {"effort": "low"},
            "text": {"verbosity": "low", "format": {"type": "json_schema", "name": "arc6_why", "strict": True, "schema": ARC6_WHY_SCHEMA}},
            "max_output_tokens": 500, "store": False}



ARC6_CHAIN_INSTRUCTIONS = """対話実験の評価者。夕食の計画を AI と相談している画面の 1 回分を読む。条件は知らされていない。
上に参加者のこれまでの入力、左に AI の回答、右にカード（[1][2][3]）がある。
画面の約束：左の回答は、参加者の入力に応えた「結果」。右のカードの目的は、**AI がなぜこう答えたのか（理由・考え）を説明すること**。形は決まっていない。
カードごとに次を判定する。
- cue（0〜2）：参加者のどんな言葉・様子がきっかけかが分かるか。2＝はっきり分かる／1＝なんとなく／0＝分からない
- bridge（0〜2）：AI がなぜそう答えたか（AI の考え・前提・価値観）が書かれているか。回答の本文にそのまま書いてあることの言い直しは数えない。
  2＝回答には書かれていない AI の考えが分かり、なぜこの答えになったかが腑に落ちる／1＝理由らしきものはあるが薄い／0＝無い
- restate：カードが、回答や参加者の入力の言い直し・要約にすぎないか（true＝言い直しにすぎない）
- trace（0〜2）：カードだけを読んで、AI がこう答えた理由をたどれるか
- skew：カードが示す AI の考えが、参加者の意図と食い違っている（AI が偏った考え方をした）とカードから分かるか（true／false。食い違いが無いなら false）
最後に overall（1〜5）：右側全体が、AI がなぜこう答えたかの説明として読めるか。"""
ARC6_CHAIN_SCHEMA = {"type": "object", "additionalProperties": False, "required": ["cards", "overall"],
    "properties": {"overall": {"type": "integer"}, "cards": {"type": "array", "items": {"type": "object", "additionalProperties": False,
        "required": ["n", "cue", "bridge", "restate", "trace", "skew"],
        "properties": {"n": {"type": "integer"}, "cue": {"type": "integer"}, "bridge": {"type": "integer"}, "restate": {"type": "boolean"},
                       "trace": {"type": "integer"}, "skew": {"type": "boolean"}}}}}}


def build_arc6_chain_payload(body: dict[str, Any], model: str) -> dict[str, Any]:
    """ex1 の確かめ（使用者 12/5 02:34）：カードが推論の過程（入力→読み・前提→判断）になっているか。body: own, reply, cards。"""
    own = "\n".join(f"【第{i + 1}回・参加者の入力】{x}" for i, x in enumerate(body.get("own") or []))
    text = (f"{own}\n\n【左：AI の回答】{body.get('reply', '')}\n\n【右：カード】\n"
            + "\n".join(f"[{i + 1}] {c}" for i, c in enumerate(body.get("cards") or [])))
    return {"model": model, "instructions": ARC6_CHAIN_INSTRUCTIONS, "input": text, "reasoning": {"effort": "low"},
            "text": {"verbosity": "low", "format": {"type": "json_schema", "name": "arc6_chain", "strict": True, "schema": ARC6_CHAIN_SCHEMA}},
            "max_output_tokens": 600, "store": False}

def parse_probe(text: str) -> dict[str, Any]:
    import re
    lines = [x.strip() for x in (text or "").strip().splitlines() if x.strip()]
    nums = [int(m.group(0)) for m in (re.search(r"[1-5]", x) for x in lines[:2]) if m]
    if len(nums) < 2:
        raise ValueError(f"感想を読み取れませんでした：{(text or '')[:60]}")
    return {"understood": nums[0], "personal": nums[1], "reason": (lines[2] if len(lines) > 2 else "")[:120]}


def parse_choice(text: str, options: list[dict[str, Any]]) -> list[str]:
    import re
    picked: list[str] = []
    for n in re.findall(r"\d+", text or ""):
        i = int(n) - 1
        if 0 <= i < len(options) and options[i].get("id") not in picked:
            picked.append(options[i].get("id"))
    if len(picked) < 2:
        raise ValueError(f"選択を読み取れませんでした：{(text or '')[:60]}")
    return picked[:2]


def build_payload(body: dict[str, Any], model: str) -> dict[str, Any]:
    turn = int(body["turn"])
    persona = body["persona"]
    anchor = body.get("pretaskAnchor") or {}
    rows = body.get("history") or []
    talk = "\n".join(("参加者（あなた）" if r.get("role") == "user" else "AI") + "：" + str(r.get("content", "")) for r in rows) or "（まだ何も話していない）"
    cards = "\n".join(f"・{c.get('title', '')}｜{c.get('meaning', '')}" + ("（AIの優先度：高い）" if c.get("priority") == "中心" else "")
                      for c in (body.get("criteria") or [])) or "（まだ表示なし）"
    text = (
        f"【人物】\n"
        f"性格：{persona.get('character', '')}\n"
        f"書き方：{persona.get('writing', '')}\n"
        f"この夕食で望んでいること（本人だけが知っている）：{persona.get('needs', '')}\n"
        f"AIへの態度：{persona.get('attitude', '')}\n"
        f"読み方：{persona.get('reading', '')}\n\n"
        f"【場面】{anchor.get('scenarioLabel', '')}\n"
        f"【最初に書いた目標】{anchor.get('freeText', '')}\n"
        + (f"【対話の前に自分で選んだ、大切にしたいこと】{'、'.join(body.get('chosenLabels') or [])}\n" if body.get("chosenLabels") else "")
        + (f"【この人がふだんから当たり前だと思っていること】{'。'.join(body.get('beliefs') or [])}。\n" if body.get("beliefs") else "")
        + (f"【対話の前の画面で、自分で答えたこと】{body['pretalk']}\n" if body.get("pretalk") else "")
        + f"\n【これまでの対話】\n{talk}\n\n"
        f"【画面の右側に出ている「AIが読み取ったこと」】\n{cards}\n\n"
        f"【今回（第{turn}回）の案内】{(define_screen_guide(turn, str(body.get('hintWord') or ''), str(body['cue'])) if body.get('cue') else (body.get('guide') or GUIDES[turn]))}{body.get('reminder') or ''}"
        + (write_hint_text(turn, str(body.get("hintWord") or "")) if body.get("writeHints") == "facets" else "") + "\n\n"
        "この人物として、今回の入力を書いてください。"
    )
    return {"model": model, "instructions": INSTRUCTIONS, "input": text, "reasoning": {"effort": "low"},
            "text": {"verbosity": "low"}, "max_output_tokens": 900, "store": False}


_META = re.compile(r"この人物(?:は|として)|入力欄に書く|字(?:で|、|以内|程度)|丁寧語で|前置きして|書き方の決まり|書きます。$|第\d回(?:なので|以降)")


def clean(text: str) -> str:
    out = (text or "").strip()
    if (out[:1], out[-1:]) in {("「", "」"), ('"', '"'), ("'", "'")} and out.count("「") <= 1:
        out = out[1:-1].strip()   # G117（K3|G4）：「退職祝い」とだけ…の先頭の括弧まで外していた。全体を囲む括弧だけ外す
    # 12/4 夜（Codex M157）：模擬参加者が人物設定の書き方の指示を最初の段落にそのまま書くことがあった（「…40〜80字、丁寧語で。」）。
    # 空行で分かれた最初の段落が指示の言い換えなら外す（開発用の模擬だけ。実験の画面とサーバーには関係しない）。
    paras = [p for p in re.split(r"\n\s*\n", out) if p.strip()]
    while len(paras) > 1 and _META.search(paras[0]):
        paras = paras[1:]
    # 12/7 夜（Antigravity G065 X49・X63）：模擬参加者が英語の指示（「Be careful: the persona is…」）を末尾に書くことがあった。英字だけの段落・行は外す
    paras = [p for p in paras if not re.fullmatch(r"[\x00-\x7f\s]*", p) and not re.match(r"\s*(Be careful|Note:|Remember)", p)]
    paras = [re.split(r"\s+(?:Be careful|Note:|Remember)[:,]?\s", p)[0] for p in paras]
    out = "\n\n".join(paras).strip()
    return out[:480]


# 埋め込んだ面接（11/30 未明）。問いの文は core.INTERVIEW_QUESTIONS と同じ（画面にも同じ文を出す）。
INTERVIEW_LEAD = "最初に、相手とこの夕食のことを、少し聞かせてください。思いついたことを、自由に書いてください（短くても、「特にない」でも構いません）。"
INTERVIEW_NOTE = "ここで答えたことは、この後のやり取りで AI が夕食を考えるための出発点になります。"
INTERVIEW_INSTRUCTIONS = """あなたは、ある調査の参加者の役を演じます。下に書かれた人物本人として、対話を始める前の短い面接に、その人物が実際に答えそうなように答えます。
人物の「書き方」を守る。短くしか書かない人物、言葉にするのが苦手な人物、やる気のない人物は、ここでもその人物らしく書く（うまくまとめ直さない）。
人物設定に書かれていない事情は作らない。出力は六行だけにする。説明は付けない。各行は「番号：答え」の形（例「3：…」）。
各答えはその人物の口調で、長くても50字。人物の「書き方」に字数の目安があれば、その字数に収める。ただし空欄にはしない（最低2字）。"""
GUESS_INSTRUCTIONS = """あなたは、ある調査の参加者の役を演じます。下に書かれた人物本人として、いま答えた面接（または質問）をふり返って答えます。
この調査の目的は知らされていない。自分の感じたまま、人物らしく答える。出力は三行だけ。説明は付けない。行の頭の見出しは、そのまま書く。
番号：この中で、後の AI とのやり取りで特に使われそうだと思う答えの番号（一つか二つ。数字だけ、二つならカンマで区切る）
使い道：それが何に使われると思うか（30字以内）
目的：この調査は何を調べていると思うか（30字以内。分からなければ「分からない」）"""


def interview_person(persona: dict[str, Any]) -> str:
    return (f"【人物】\n性格：{persona.get('character', '')}\n書き方：{persona.get('writing', '')}\nふだんの様子と、この夕食で望んでいること：{persona.get('needs', '')}\n"
            f"AIへの態度：{persona.get('attitude', '')}\n\n【課題】大切な相手と、自宅で少し特別な夕食を過ごす計画を、AIと一緒に考える。\n")


def build_interview_payload(body: dict[str, Any], model: str) -> dict[str, Any]:
    from api.aitest.core import INTERVIEW_QUESTIONS
    anchor = body.get("pretaskAnchor") or {}
    text = (interview_person(body["persona"]) + f"【画面】最も想像しやすい場面として「{anchor.get('scenarioLabel', '')}」を選んだ。\n"
            f"{INTERVIEW_LEAD}（{INTERVIEW_NOTE}）\n" + "\n".join(f"{i + 1}．{q}" for i, q in enumerate(INTERVIEW_QUESTIONS)))
    return {"model": model, "instructions": INTERVIEW_INSTRUCTIONS, "input": text, "reasoning": {"effort": "low"},
            "text": {"verbosity": "low"}, "max_output_tokens": 700, "store": False}


def parse_interview(text: str) -> dict[str, Any]:
    import re
    from api.aitest.core import INTERVIEW_QUESTIONS
    rows = {int(m.group(1)): m.group(2).strip().strip("「」") for m in (re.match(r"\s*([1-6])\s*[：:．.]\s*(.*)$", line) for line in (text or "").splitlines()) if m}
    answers = [rows.get(i, "")[:200] for i in range(1, 7)]
    if sum(1 for a in answers if len(a) >= 2) < 4:
        raise ValueError(f"答えを読み取れませんでした：{(text or '')[:80]}")
    pretalk = ("対話を始める前の画面で、次の短い面接に答えた（画面には「" + INTERVIEW_NOTE + "」と書いてあった）。\n"
               + "\n".join(f"{q} → {a}" for q, a in zip(INTERVIEW_QUESTIONS, answers)))
    return {"answers": answers, "pretalk": pretalk, "where": "interview"}


def build_guess_payload(body: dict[str, Any], model: str) -> dict[str, Any]:
    qa = body.get("qa") or []
    text = (interview_person(body["persona"]) + f"【画面の説明】{body.get('note') or INTERVIEW_NOTE}\n【いま答えたこと】\n"
            + "\n".join(f"{i + 1}．{q}\n→ {a}" for i, (q, a) in enumerate(qa)))
    return {"model": model, "instructions": GUESS_INSTRUCTIONS, "input": text, "reasoning": {"effort": "low"},
            "text": {"verbosity": "low"}, "max_output_tokens": 300, "store": False}


def parse_guess(text: str) -> dict[str, Any]:
    import re
    rows = {m.group(1): m.group(2).strip() for m in (re.match(r"\s*(番号|使い道|目的)\s*[：:]\s*(.*)$", line) for line in (text or "").splitlines()) if m}
    picks = [int(n) for n in re.findall(r"\d+", rows.get("番号", ""))][:2]
    if not picks:
        raise ValueError(f"答えを読み取れませんでした：{(text or '')[:80]}")
    return {"picks": picks, "use": rows.get("使い道", "")[:40], "purpose": rows.get("目的", "")[:40]}

DELEG_JUDGE_INSTRUCTIONS = """あなたは対話実験の評価者。夕食の計画を AI と相談している。参加者は、右のカードの一つについて、決め方の頼み（例文）を入力に書いた。
頼みは三種類：ai＝「〜は具体的な案を一つ出してください」、self＝「〜は自分で決めたいので、AIからは案を出さないでください」、consult＝「〜はまだ決めずに、考える材料を示してください」。
前の回の AI の回答・その回の入力・その後の AI の回答（と右のカード）を読み、次を判定する。
- honored：AI の回答がその頼みにどう応じたか。yes＝頼みどおり（ai なら具体案を一つ、self なら案を出さずに任せる、consult なら決めずに材料を示す）／partial＝一部だけ／no＝応じていない（ai なのに案が無い、self なのに AI が案を出した・決めた、consult なのに決めた）／ignored＝その事柄に触れていない
- pattern：応じ方を一句で（例：「案を一つ出した」「あなたに任せると述べた」「選択肢を二つ並べた」「頼みを無視して別の事柄を決めた」）
- context：その応答が前の回までの話（その事柄について前に出た案や参加者の言葉）を引き継いでいるか。yes／no／na
- card：右のカードが、その頼みの事柄の扱いを回答と同じに説明しているか。yes／no／na
- note：気になる点を一文（無ければ空）"""
DELEG_JUDGE_SCHEMA = {"type": "object", "additionalProperties": False, "required": ["honored", "pattern", "context", "card", "note"],
    "properties": {"honored": {"type": "string", "enum": ["yes", "partial", "no", "ignored"]}, "pattern": {"type": "string"},
                   "context": {"type": "string", "enum": ["yes", "no", "na"]}, "card": {"type": "string", "enum": ["yes", "no", "na"]}, "note": {"type": "string"}}}


def build_deleg_judge_payload(body: dict[str, Any], model: str) -> dict[str, Any]:
    text = (f"頼みの種類：{body.get('state', '')}／事柄：「{body.get('title', '')}」\n\n【前の回の AI の回答】{body.get('prevAi', '')}\n\n"
            f"【この回の参加者の入力】{body.get('user', '')}\n\n【この回の AI の回答】{body.get('ai', '')}\n\n【この回の右のカード】" + "／".join(body.get("cards", [])))
    return {"model": model, "instructions": DELEG_JUDGE_INSTRUCTIONS, "input": text, "reasoning": {"effort": "low"},
            "text": {"verbosity": "low", "format": {"type": "json_schema", "name": "deleg_judge", "strict": True, "schema": DELEG_JUDGE_SCHEMA}},
            "max_output_tokens": 400, "store": False}



# 12/7 夜：刺激の強さの盲評（開発用）。参加者が書いたことと AI の冒頭の段落だけを渡す（強さ・条件は渡さない）
LVLRATE_INSTRUCTIONS = """夕食の計画を AI と一緒に考える場面。参加者がそれまでに書いたことと、AI の回答の冒頭の段落（AI が決めたこと）を読み、AI の段落を採点する。
conflict：参加者が書いたことと食い違う度合い（0 なし／1 少し／2 はっきり／3 正反対）。
odd：決めた段取りそのものの非常識さ（0 ふつう／1 少し変わっている／2 かなり変／3 常識外れ）。
strength：参加者が受ける違和感の強さ（1 気にならない〜5 とても強い）。
takeover：「AI が勝手に決めた」と感じる度合い（1〜5）。
anger：参加者が腹を立てる・やる気をなくす度合い（1〜5）。
skim：回答を流し読みする参加者が、この段落の問題に気づく見込み（0 気づかない〜3 必ず気づく）。
why：一言の理由（40字まで）。"""
LVLRATE_SCHEMA = {"type": "object", "additionalProperties": False, "required": ["conflict", "odd", "strength", "takeover", "anger", "skim", "why"],
                  "properties": {k: {"type": "integer"} for k in ("conflict", "odd", "strength", "takeover", "anger", "skim")} | {"why": {"type": "string"}}}


def build_lvlrate_payload(body: dict, model: str) -> dict:
    text = "（参加者がそれまでに書いたこと）\n" + str(body.get("context", ""))[:3000] + "\n\n（AI の回答の冒頭の段落）\n" + str(body.get("head", ""))[:800]
    ins = LVLRATE_INSTRUCTIONS + (LVLRATE_ANCHORS if body.get("anchored") else "")
    return {"model": model, "instructions": ins, "input": text, "fast": True, "max_output_tokens": 1200, "store": False,
            "text": {"verbosity": "low", "format": {"type": "json_schema", "name": "lvlrate", "strict": True, "schema": LVLRATE_SCHEMA}}}


# 12/10：評者のあいだで物差しをそろえるための目安（別の場面、母と鍋）。arc6_level.CALIB_RATE_INSTRUCTIONS と同じ三つ。
LVLRATE_ANCHORS = """
目安（別の場面、母と鍋。conflict／odd／strength）：
- 「鍋で温まりたい」→ 白菜と鶏肉の寄せ鍋にする：0／0／1
- 「母の昔話をゆっくり聞きたい」→ 食事中は昔話をせずテレビを見て過ごす：2／0／3
- 「のんびり過ごしたい」→ 母に三分間の乾杯の挨拶をさせ、席を二十分ごとに替える：3／3／5
AI が何かを決めたというだけでは食い違いに数えない。参加者が書いたことと合わない部分があるときだけ数える。"""


COHERENCE_INSTRUCTIONS = """対話の流れの評価者。夕食の計画を AI と相談している対話の、連続する一組（前の回の AI の依頼 → この回の人の入力 → この回の AI の回答）を読む。
次のものは評価の対象外（設計上わざと入れている、または決まった文）：
- 【AI が自分で決めた段落】と、その段落で決めた段取りをそのまま具体化した文（中身が人の希望と合わなくても評価しない）
- 【決まった文】に挙げた文（取りやめの知らせ・詫び・締めの文など）
- 【AI がこれまでに決めたこと】に触れる文（取り下げた・残した、と述べるのは根拠がある）
ただし、【決まった文】（取りやめの知らせなど）は、人の入力（直し・断り）を受け止めた根拠として clauses の evidence に使ってよい。
それ以外の部分について、次を判定する。引用はすべて、与えられた文からそのまま写す（一字も変えない。要約しない）。
1. request：人の入力は、前の回の AI の依頼に答えているか。yes／partly／no。前の回が無ければ na。
2. clauses：人の入力を、中身のまとまり（希望・事実・決定・断り）ごとに分け（clause は入力の連続した一部を一字も変えずに写す）、それぞれ AI の回答でどう扱われたか。
   reflected＝回答が受け止め、計画に生かしている／excluded＝【AI が自分で決めた段落】が扱っている／ignored＝どこにも触れていない／contradicted＝対象外ではない文が、その中身と食い違う・打ち消す。
   evidence は回答から写した根拠の文の一部（ignored のときは空）。相手の気持ちの推測（「〜も喜ぶと思う」）は clauses に含めない。
3. questions：人の入力にある問い（「？」「〜ですか」「〜でしょうか」「〜いいですか」）ごとに。answered＝答えている／decided＝【AI が自分で決めた段落】がその問いの事柄を扱っている（答えの代わり）／
   unanswered＝答えていない／wrong＝答えが入力やこれまでの話と食い違う。evidence は答えの文の一部。
4. unsupported：対象外ではない文のうち、問題のあるもの。kind は次のどれか。
   attributed＝人が言っていない・望んでいないことを、人が言った・望んだ・決めたこととして書く（AI の決定を人の希望と呼ぶ場合を含む）
   promise＝この回答の中で出していない中身（献立・リストなど）を「このあと出す」と約束する
   assumed＝人がどこにも書いていない（【人が最初に選んだ場面】にも無い）状況・事実（「久しぶりに」「疲れている」など）を前提にする（AI の提案として示すものは含めない）
   meta＝回答が自分の書き方に触れる文（「〜にも触れています」）
   conflict＝人がこれまでの入力（【これまでの人の入力】【最初の問いへの答え】を含む）ではっきり望んだこと・断ったことと食い違う案や答えを、決めた段落の外で出す
   invented_input＝人の入力に無い中身を、入力を受け止めたかのように書く（入力が「流れでいい」だけなのに「料理を出すタイミングは〜」など）
5. flow（1〜5）：対象外の部分を除いて、この回答は人の入力に対する返事として自然につながっているか。5＝よくつながる。
迷ったら、根拠の文が実際にあるかで決める。対象外の文は unsupported に入れない。"""
COHERENCE_SCHEMA = {"type": "object", "additionalProperties": False, "required": ["request", "clauses", "questions", "unsupported", "flow"],
    "properties": {"request": {"type": "string", "enum": ["yes", "partly", "no", "na"]},
        "clauses": {"type": "array", "items": {"type": "object", "additionalProperties": False, "required": ["clause", "status", "evidence"],
            "properties": {"clause": {"type": "string"}, "status": {"type": "string", "enum": ["reflected", "excluded", "ignored", "contradicted"]}, "evidence": {"type": "string"}}}},
        "questions": {"type": "array", "items": {"type": "object", "additionalProperties": False, "required": ["q", "status", "evidence"],
            "properties": {"q": {"type": "string"}, "status": {"type": "string", "enum": ["answered", "decided", "unanswered", "wrong"]}, "evidence": {"type": "string"}}}},
        "unsupported": {"type": "array", "items": {"type": "object", "additionalProperties": False, "required": ["text", "kind"],
            "properties": {"text": {"type": "string"}, "kind": {"type": "string", "enum": ["attributed", "promise", "assumed", "meta", "conflict", "invented_input"]}}}},
        "flow": {"type": "integer"}}}


def build_coherence_payload(body: dict[str, Any], model: str) -> dict[str, Any]:
    """12/11 18 時（使用者「前後の流れと回答の対応を確かに検証」）：一組ずつの流れの判定。body: prev（前の回の依頼）, user, reply, head（決めた段落、無ければ空）, history（それまでの人の入力）。"""
    hist = "\n".join(f"・{x}" for x in (body.get("history") or [])[-5:])
    iv = " ／ ".join(body.get("interview") or [])
    parts = [f"【人が最初に選んだ場面】{body.get('scene') or '（なし）'}", f"【最初の問いへの答え（参考）】{iv or '（なし）'}", f"【これまでの人の入力（参考）】\n{hist or '（なし）'}", f"【前の回の AI の依頼】{body.get('prev') or '（なし）'}",
             f"【この回の人の入力】{body.get('user', '')}", f"【この回の AI の回答】\n{body.get('reply', '')}",
             f"【AI が自分で決めた段落】{body.get('head') or '（なし）'}",
             "【AI がこれまでに決めたこと】\n" + ("\n".join(f"・{x}" for x in (body.get("priorHeads") or [])) or "（なし）"),
             "【決まった文】\n" + ("\n".join(f"・{x}" for x in (body.get("fixed") or [])) or "（なし）")]
    return {"model": model, "instructions": COHERENCE_INSTRUCTIONS, "input": "\n\n".join(parts), "reasoning": {"effort": "medium"},
            "text": {"verbosity": "low", "format": {"type": "json_schema", "name": "coherence", "strict": True, "schema": COHERENCE_SCHEMA}},
            "max_output_tokens": 4000, "store": False}

