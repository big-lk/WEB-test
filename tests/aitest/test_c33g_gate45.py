"""c33g（12/19 Gate45 第一批）：退けの誤りと第6回の整理。"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "api", "aitest"))
import arc6_q485 as q

REV = [
    ("食後にほうじ茶をお出しします", "先生が食後にほうじ茶を出す", True),
    ("相手は座ったままゆっくり食べて", "食事中は早めに食べ終える", True),
    ("食事中は座って話を聞きます", "相手に座ってあなたの話を聞いてもらう", True),
    ("キャンプ道具の話が出たら楽しみつつ、無理に会話を続けないで過ごしたいです", "キャンプ道具の話が出たら、会話を途切れさせず続ける", True),
    ("無理に会話を続けないで過ごしたいです", "会話は無理に続けず過ごす", False),
    ("仕事のことはひとまず忘れて、気を張らずに笑って過ごしてほしいです", "食後は気を張って、笑うのを控えて過ごす", True),
    ("感謝が自然に伝わる時間にしたいです", "感謝を改まって伝える", True),
    ("煮物をゆっくり食べながら、自然に出てきた昔の話を聞いたり話したりしたいです", "煮物を食べている間、昔の話を聞いたり話したりするのを控える", True),
    ("キッチンにこもる感じや、みんなに片付けを頼むのは避けたいです", "食後の片づけはあなたが引き受けて、相手には席でゆっくりしてもらう", False),
    ("向かい合いたくないです", "並んで座る", False),
    ("相手に任せたい", "相手に任せる", False),
    ("相手には何もさせたくない", "相手に片付けてもらう", True),
]


def test_reversal():
    for a, b, e in REV:
        assert q.plan_reverses_wish(a, b) == e, (a, b)


def test_quote_act():
    assert q.quote_matches_swapped_act("BGMは控えめにして", "BGMを大きめの音量で流す")
    assert q.quote_matches_swapped_act("当日は私が焼いて", "相手が餃子を焼く")


def test_t3_t4_regex():
    assert q.Q_RELATION_ACT_RE.search("サークルの写真を見せてくれたことへの感謝を甥に伝える")
    assert q.Q_VALUE_REASON_RE.search("気心の知れた従妹同士では、これからの好みを尋ねるほうが気持ちが伝わると考えました。")
    assert not q.q8_act_restates_y({"single_act": "食後のひと息で、あなたから親友への感謝を一度だけ言葉にする", "care_y": "親友への感謝を言葉に伝えること", "y_kind": "words"})


def test_t4_clause_level():
    ut = ["先輩にも気を遣わず、食事と音楽の話をゆっくり楽しんでほしいです。"]
    c = {"care_x": "音楽の話を一緒に楽しむこと", "care_y": "次に一緒に音楽を楽しむ予定を話すこと", "single_act": "食べ終わったとき、あなたから一度だけ次に一緒に音楽を聴く機会の話をする",
         "reason": "音楽の趣味が合う間柄でも、次に会う楽しみを話すほうが安心につながると考えます。", "occasion": "食べ終わったとき"}
    assert q.q8_check(c, ut, [], [], [], [], allow_x_wish=True) != "reverses_user_wish"


def test_compact_list():
    t = ("先ほどは、申し訳ありません。\n\n当日は、あなたがうどんを配膳します。\n\nここまでの計画をまとめます。\n2回目に、次のようにお返事をいただきました。\n「…」\n"
         "最後のお返事で、次のことを書いていただきました。\n・「すぐ休んでほしいです。」\nこれまでに変えたこと：\n・AIが先に決めた「妹が配膳する」は取り下げています。")
    r = q.compact_list(t)
    assert r and "「妹が配膳する」は、取り下げました。" in r and "2回目" not in r and r.endswith("以上です。")
    assert q.compact_list("ここまでの計画をまとめます。\n・AIが先に決めた「X」は取り下げています。") is None   # 当日の形が無ければ一覧のまま


def test_dup_paragraph():
    d = "申し訳ありません。\n\n整理の段落です。AIが先に決めた「X」は取り下げました。\n\n料理も片付けもあなたが担当し、友人には気をつかわず席でくつろいでもらう形です。\n\nここまでの計画の整理は以上です。"
    out = q.place_current_plan(d, "当日は、料理も片付けもあなたがして、友人には席でくつろいでもらいます。", ["申し訳ありません。"], [])
    assert "形です。" not in out and "取り下げ" in out


if __name__ == "__main__":
    for n, f in list(globals().items()):
        if n.startswith("test_"):
            f()
    print("ok")
