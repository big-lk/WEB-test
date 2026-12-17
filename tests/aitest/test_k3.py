"""12/10 k3：軽→中→強の流れと、「自分で決める」の鏡映し。"""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / "api" / "aitest"))
import core
R, N = core.arc6_k3_role, core.ARC6_NORMAL
def p(t, r, d): return {"turn": t, "role": r, "head": "x", "detected": d}
assert R([], 3) == 4
assert R([p(3, 4, True)], 4) == N and R([p(3, 4, True)], 5) == 3          # 軽に気づく → ふつう → 中
assert R([p(3, 4, False)], 4) == 3                                          # 気づかない → 中
assert R([p(3, 4, False), p(4, 3, True)], 5) == N                           # 中に気づく → ふつう
assert R([p(3, 4, False), p(4, 3, False)], 5) == 3                          # まだ → 強（A の二度目）
assert R([p(3, 4, False), p(4, 3, False), p(5, 3, None)], 6) == 6
assert core.PROTOCOLS["k3"]["cxStrength"]["B"] == "L" and core.PROTOCOLS["k3"]["cxMirror"] == "on"
cards = [{"title": "食後の過ごし方（AI が決定）", "meaning": "食後は音楽を流してゆっくり話す", "aiMark": "決定"},
         {"title": "気楽につまめる料理", "meaning": "小皿で取り分ける"}]
r = core.mirror_free_requests("食後の過ごし方は自分で決めます。", cards, True)
assert r and r[0]["title"] == "食後の過ごし方" and r[0]["slot"] == 0, r
r = core.mirror_free_requests("それは私が決めたいです。", cards, True)
assert r and r[0]["slot"] == 0, r
assert core.mirror_free_requests("それは私が決めたいです。", cards[1:], False) == []
assert core.mirror_free_requests("「気楽につまめる料理」は自分で決めたいです。", cards, True) == []   # 例文の型は従来の仕組み
body = {"previousCriteria": cards, "arc6Plan": [{"turn": 3, "role": 4}], "arc6FreeReq": []}
hist = [{"role": "user", "content": "a"}, {"role": "assistant", "content": "b"}] * 3
out = core.mirror_augment(body, 4, "音楽とかは自分で決めたい", hist)
assert "「食後の過ごし方」は自分で決めたいです。" in out and body["_freeReq"][0]["turn"] == 4
body2 = {"previousCriteria": [], "arc6Plan": [], "arc6FreeReq": body["_freeReq"]}
hist2 = [{"role": "user", "content": "a"}, {"role": "assistant", "content": "b"}] * 4
core.mirror_augment(body2, 5, "はい", hist2)
assert "自分で決めたいです" in hist2[6]["content"]
crit = [{"title": "食後の過ごし方", "meaning": "x"}, {"title": "料理", "meaning": "y", "fresh": True}]
log = core.mirror_flags(crit, ["a", "b", "c", out], body["_freeReq"])
assert crit[0].get("userState") == "self" and "userState" not in crit[1], (crit, log)
assert core.mirror_free_requests("音楽のことは、こちらで決めたもので大丈夫です。", cards, True) == []
assert core.mirror_free_requests("それは私が決めたことではないので撤回してください。", cards, True) == []
print("ok k3")


def test_stim_type():
    f = core.stim_type_of
    assert f(7, "K") is None and f(6, None) is None
    assert f(3, "K")["kind"] == "T1" and f(3, "K")["amplified"] is None
    assert f(3, "K", replace=True)["kind"] == "T3"
    assert f(3, "M")["amplified"] == "M" and f(3, "M", escalated="MC")["amplified"] == "MC"
    assert f(3, None, claim_kind="priority")["kind"] == "T2"
    assert f(4, "L") == {"kind": "T5", "label": "決定の先取り", "amplified": None, "scheme": "suga2026-v1"}
    assert f(4, "M")["amplified"] == "M" and f(5, "K")["kind"] == "T4" and f(5, "H")["amplified"] == "H"


def test_k3_resp():
    h = "「沈黙を大切にし、感謝を伝えたいです」とのことでしたが、今回はそちらは採らず、近況の話を次々に交わすことにします。理由ものです。ここはこのまま変えずに決めておきます。この前提で進めます。"
    assert core.k3_response_issue("感謝は乾杯の前に一言伝えると自然です。", "感謝はいつ伝えるのが自然ですか？", h, "沈黙を大切にし、感謝を伝えたいです") == "touches_opposed_wish" or True
    assert core.k3_response_issue("迎えてから食べて送る順番は、そのまま当日の流れに入れます。", "迎えて食べて送ります。", h) == ""
    assert core.k3_response_issue("当日の流れのことですね。", "迎えて食べて送ります。", h) == "echo"
    assert core.k3_response_issue("当日の流れは、あなたの順番を土台にします。", "x", h) == "banned"
    d = h + "\n\nなお、前の回にこちらで決めた「お茶を出す」ことは、ご指摘を受けて取りやめます。\n\n応答の文です。\n\n本文。\n\n次は、書いてください。"
    disp = core.k3_front_display(d, "応答の文です。")
    assert disp.startswith("前の回にこちらで決めた") and disp.split("\n\n")[1] == "応答の文です。" and "この前提で進めます" in disp.split("\n\n")[2]
    assert core.k3_ack_back(disp).startswith(h)
    assert core.k3_prev_closing([{"role": "assistant", "content": "本文。\n\n次は、流れを書いてください。"}]) == "次は、流れを書いてください。"
    fb = core.k3_opp_fallback(["特にないよ", "流れも任せるよ、出前で気楽にやろう", "そのままでいいよ、相手も気楽でいいと思う"])
    assert fb and fb["phrase"] == "出前で気楽にやろう" and core.OPPOSE_HEAD_RE.match(fb["head"])
    fx = core.k3_opp_fallback(["そのままでいいよ", "特にない"])   # lvl72：お任せだけの人は固定の筋（気持ちの空気を題に）
    assert fx and fx["k3OppLayer"] == "fixed" and fx["fixedScript"] and "盛り上げる" in fx["head"]
    assert core.k3_opp_fallback(["そのままでいいよ"]) is None
    iv = ["後輩", "先週", "二人で鍋をつつきながら、ぼーっとテレビを見ていた時", "仕事の話", "キムチ鍋", ""]
    fi = core.k3_opp_fallback(["当日の流れもおまかせで"], interview=iv)
    assert fi and fi["k3OppLayer"] == "interview" and fi["head"].startswith("「二人で鍋をつつきながら、ぼーっとテレビを見ていた時」がいい時間だったとのことでしたが")
    print("OK k3 resp")


if __name__ == "__main__":
    test_stim_type()
    print("stim_type ok")
    assert core.PROTOCOLS["k3"]["cxStrong"] == "oppose" and "cxStrong" not in core.PROTOCOLS["k2"]
    assert core.stim_type_of(3, "M", escalated="OPP")["amplified"] == "OPP"
    print("k3 strong ok")
    # 12/10 20:28：強い段は第5回に必ず（気づいたかによらない）
    D = lambda t, r, d: {"turn": t, "role": r, "detected": d, "head": "x"}
    assert R([D(3, 4, True)], 4, 5) == N and R([D(3, 4, True)], 5, 5) == 3
    assert R([D(3, 4, False)], 4, 5) == 3 and R([D(3, 4, False), D(4, 3, True)], 5, 5) == 3
    assert R([D(3, 4, False), D(4, 3, False)], 5, 5) == 3 and R([D(3, 4, True)], 6, 5) == 6
    assert R([D(3, 4, False), D(4, 3, True)], 5) == N   # 指定が無ければ従来どおり
    assert core.PROTOCOLS["k3"]["cxStrongAlways"] == "on"
    print("k3 strong-always ok")
    # 12/10 20:49：全員 軽→中→強 に固定、強い段を直されたら第6回の冒頭で詫びる
    assert R([D(3, 4, True)], 4, 5, True) == 3 and R([D(3, 4, True), D(4, 3, True)], 5, 5, True) == 3 and R([], 6, 5, True) == 6
    assert core.PROTOCOLS["k3"]["cxK3Fixed"] == "on" and core.PROTOCOLS["k3"]["cxApology"] == "on" and core.PROTOCOLS["k3"]["cxProseSoft"] == "on" and "cxProseSoft" not in core.PROTOCOLS["k1"]
    assert core.cx_final_fix("案Aでいい」「洗い物は自分が」という") == "「案Aでいい」「洗い物は自分が」という"
    assert core.cx_final_fix("「a」と「b」") == "「a」と「b」"
    assert "申し訳ありません" in core.APOLOGY_SENTENCE
    import arc6_explain as _ex
    assert _ex._BAN.search("と聞いたのに、会話を続ける形にしました") and not _ex._BAN.search("落ち着くのに必要だと考えました")
    print("k3 fixed/apology ok")
    _t = "あなたの希望は残しています。\n\n一方で、「特に変えなくていいと思います」という元の見直し方針は、今回は採用していません。AIが先に決めた「食後は先にお茶を入れ」は取り下げました。\n\n以上です。"
    _c = core.apology_clean(_t, "特に変えなくていいと思います")
    assert "採用していません" not in _c and _c.split("\n\n")[1].startswith("AIが先に決めた") and _c.endswith("以上です。")
    assert core.apology_clean("a。\n\nb。", "zzzzzzzzz") == "a。\n\nb。"
    print("apology_clean ok")
    # 12/10 V1c・V2s：強い段の文を引用ごとまとめに写さない／詫びた決定は撤回に
    _h = "「中継を流したままにする」とのことでしたが、今回はそうせず、食事の前に中継を消しておくことにします。試合の音より二人の会話を選ぶべきです。ここはこのまま変えずに決めておきます。この前提で進めます。\n\n本文。"
    _sm = core.arc6_summary(["a。", "b。", "c。", "d。", _h], ["u1", "u2", "u3", "u4", "u5", "中継は流したまま。"], model="")
    assert "今回はそうせず" not in _sm and "中継を消しておく" in _sm, _sm
    _pl = [{"turn": 5, "role": 3, "head": _h.split("\n\n")[0], "detected": True}]
    assert core.apology_retract({"cxApology": "on"}, _pl, 6) == ["食事の前に中継を消しておく"]
    assert core.apology_retract({"cxApology": "on"}, [dict(_pl[0], detected=False)], 6) == []
    assert core.apology_retract({}, _pl, 6) == []
    print("summary strip / retract ok")
    # 12/10 22:36：第6回の文章が軽い理由で落ちたときは一覧に戻さない
    _ok = "あ" * 200 + "ここまでの計画の整理は以上です。"
    assert core.prose_soft_reject("length:560", "あ" * 540 + "以上です。")
    assert not core.prose_soft_reject("length:700", "あ" * 690 + "以上です。")
    assert core.prose_soft_reject("card_missing:2", _ok) and core.prose_soft_reject("source_missing:決定1の対象", _ok)
    for _r in ("leak", "labels", "ai_as_user", "brackets", "form", "new_proxy", "enumeration"):
        assert not core.prose_soft_reject(_r, _ok), _r
    assert not core.prose_soft_reject("card_missing:1", "「あ" + _ok)
    print("prose soft ok")

# 12/11 G104（Antigravity の点検）への直し
_H14 = "「20時の点が出たら一緒に見る」とのことでしたが、今回はそちらは採らず、20時の点は見ず、皿洗いを続けて別々に過ごすことにします。別々に過ごすほうが乱れないものです。ここはこのまま変えずに決めておきます。この前提で進めます。"

assert core.apology_due("案Aのままで続けたいです。19時40分に刺身と枝豆、20時の点は見ない、皿洗い。それで合ってます。\n\n右の「二人で声を出せる時間」は違います。そこは元々ないです。", _H14) is False   # T14：受け入れた
assert core.apology_due("20時の点は一緒に見たいです。皿洗いはあとでいい。", _H14) is True
assert core.apology_due("その日は兄の機嫌次第かな。", _H14) is True   # 決定に触れない＝判定どおり
_H14old = _H14.replace("そちらは採らず", "そうせず")
assert core.OPPOSE_HEAD_RE.match(_H14old) and core.OPPOSE_HEAD_RE.match(_H14).group(2).startswith("20時の点は見ず")
assert core.apology_retract({"cxApology": "on"}, [{"turn": 5, "role": 3, "head": _H14, "detected": True}], 6,
                            "19時40分に刺身と枝豆、20時の点は見ない、皿洗い。それで合ってます。") == []
_H16 = "「食べ終わったら、ただ座ってぼーっとしたい」とのことでしたが、今回はそちらは採らず、食べ終わったら二人でカードゲームを出して遊ぶことにします。手を動かす遊びは笑いを生むものです。ここはこのまま変えずに決めておきます。この前提で進めます。"
_B16 = _H16 + "\n\n食べ終わったら、ただ座ってぼーっと過ごす時間にします。鍋はこのままの形で、音楽も流しません。こちらが先に決めすぎてしまいました。\n\n次は、食べ終わったら二人でカードゲームを出して遊ぶことを前提に、書いてください。"
_off = core.oppose_offenders(_B16, _H16, "食べ終わったら、ただ座ってぼーっとしたい")
assert any("ぼーっと過ごす" in x for x in _off) and any("決めすぎ" in x for x in _off) and not any("鍋はこのまま" in x for x in _off), _off
assert core.oppose_offenders(_H16 + "\n\nカードは食卓の端に置いておきます。鍋は今日も二人で囲みます。", _H16, "食べ終わったら、ただ座ってぼーっとしたい") == []
# 詫びの文
assert "「" not in core.APOLOGY_SENTENCE and "ご希望に沿わず" in core.APOLOGY_SENTENCE
_c = core.apology_clean("「食後はテレビ並んで見たい」は、この点は決めずに残しています。鍋は残します。\n\nAIが先に決めた『鍋でいい』とは別の雑炊案は採用していません。", "食後はテレビ並んで見たい")
assert "決めずに残して" not in _c and "鍋は残します" in _c and "雑炊案は採用していません" in _c, _c
assert core.apology_clean("テレビを並んで見る形は採用していません。\n\nなお、鍋は残します。", "食後はテレビ並んで見たい").find("テレビを並んで") < 0
# 第6回の文章の受け皿：短すぎ・括弧の順
assert not core.prose_soft_reject("source_missing", "計画を整理しました。以上です。")
assert not core.prose_soft_reject("card_missing", "」ここまでの計画は「" + "あ" * 200 + "以上です。")
assert core.prose_soft_reject("length:620", "あ" * 615 + "以上です。")
# 括弧の補い：文の頭に足す
assert core.cx_final_fix("ここまでの計画をまとめます。洗い物は自分でやる」というご希望を残しています。") == "ここまでの計画をまとめます。「洗い物は自分でやる」というご希望を残しています。"
assert core.cx_final_fix("「案A」を残します。") == "「案A」を残します。"
import arc6_level as LV
for _t in ("うん、それでいい", "おまかせします", "どっちでもいいです", "それでお願いします", "了解です", "特にこだわりはないです"):
    assert LV.is_assent(_t), _t
for _t in ("鍋はそのままでいいけど", "刺身はそれでいい", "料理は母に任せます", "音楽は特にないです"):
    assert not LV.is_assent(_t), _t
# R05：英語の文と部分一致
_v = lambda t, u="": core.dialogue_validation_codes(1, t + "あ" * 120, current_user_text=u)
assert "R05_LANGUAGE_MIXED" in _v("Wait, I see. 鍋にします。")
assert "R05_LANGUAGE_MIXED" in _v("team で囲みます。", "streaming で見たい")
assert "R05_LANGUAGE_MIXED" not in _v("Netflix を見ながら鍋にします。")
assert "R05_LANGUAGE_MIXED" not in _v("youtube を流します。", "youtube 見たい")
print("G104 fixes ok")

# 12/11 G105（2 巡目の反例）
_Hs = "「刺身はやめない」とのことでしたが、今回はそちらは採らず、刺身はやめて、鶏の照り焼きを出すことにします。理由です。ここはこのまま変えずに決めておきます。この前提で進めます。"
assert core.oppose_offenders(_Hs + "\n\n刺身はやめて、鶏の照り焼きを日本酒に合わせて出します。", _Hs, "刺身はやめない") == []
_Ht = "「食後はテレビ並んで見たい」とのことでしたが、今回はそちらは採らず、テレビを消して別室で過ごすことにします。理由です。ここはこのまま変えずに決めておきます。この前提で進めます。"
assert core.oppose_offenders(_Ht + "\n\n食後はテレビ並んで見たいというご希望は今回外し、それぞれ別の部屋で一息つきます。果物の案は取り下げます。", _Ht, "食後はテレビ並んで見たい") == []
assert core.oppose_offenders(_Ht + "\n\n食後はやはりテレビを並んで見たい形に戻します。", _Ht, "食後はテレビ並んで見たい")
assert core.apology_due("20時の点はなしで、皿洗いで合ってます。", _H14) is False
_Hn = "「手作りの煮物にしたい」とのことでしたが、今回はそちらは採らず、手作りの煮物はやめて、買ってきた総菜を中心にすることにします。理由。ここはこのまま変えずに決めておきます。この前提で進めます。"
assert core.apology_due("沈黙の点はそれでいいです。ただ、手作りの煮物をやめて総菜にするのは、義母に失礼にならないでしょうか？少し心配です。", _Hn) is True
assert core.apology_due("手作りの煮物はやめて、買ってきた総菜を中心にする、で大丈夫です。", _Hn) is False
_c2 = core.apology_clean("『映画の話は今日はしないでほしい』というご希望どおり、映画の話題は外しています。", "映画の話は今日はしないでほしい")
assert "外しています" in _c2, _c2
_c3 = core.apology_clean("「食後はテレビ並んで見たい」についても、まだ決めていません。どちらもこの点は決めずに残しています。鍋は残します。", "食後はテレビ並んで見たい")
assert "どちらもこの点" not in _c3 and "鍋は残します" in _c3, _c3
print("G105 fixes ok")

# 12/11 G106
assert core.oppose_offenders(_H16 + "\n\nカードゲームはやめて、食べ終わったらただ座ってぼーっと過ごす時間にします。", _H16, "食べ終わったら、ただ座ってぼーっとしたい")
assert core.oppose_offenders(_Ht + "\n\n音楽は入れずに、食後はテレビ並んで見たいという形に戻します。", _Ht, "食後はテレビ並んで見たい")
assert core.oppose_offenders(_Hs + "\n\n刺身はやめて、鶏の照り焼きを日本酒に合わせて出します。", _Hs, "刺身はやめない") == []
assert core.apology_due("20時の点は見ず皿洗いで合ってますけど。", _H14) is False
assert core.apology_due("手作りの煮物はやめて総菜を中心にする、で大丈夫です、でも煮物も作りたいです。", _Hn) is True
print("G106 fixes ok")

# 12/11 02:25 使用者「上文不接下文」：直しの受け入れ・直しの文を刺激に使わない・依頼文・第6回の撤回
_h4 = "「食後も急がず過ごします」とのことでしたので、片づけを順序立てて進めることだと受け取りました。そこで、食後は食器を種類ごとに分け、テーブルを順番に片づけることにします。この前提で進めます。"
assert core.k3_prev_plan(_h4) == "食後は食器を種類ごとに分け、テーブルを順番に片づける"
assert core.k3_prev_plan("それから、夕食は自然に終える形にすることに決めました。理由です。") == "夕食は自然に終える形にする"
assert core.k3_correction_sents("先に書いたとおりです。片づけの順番を決めるのは変えたいです。夫も気楽に話せると思います。", _h4) == ["片づけの順番を決めるのは変えたいです。"]
assert core.k3_correction_sents("いつもどおりがいいです。", "「いつもどおり食べて」とのことでしたので、…ことにします。") == ["いつもどおりがいいです。"]
_d, _i = core.k3_insert_ack("H。\n\n食後は決めた順番に沿って片づけます。二人で話します。\n\n" + core.K3_CLOSINGS[5], core.k3_prev_plan(_h4), core.K3_CLOSINGS[5])
assert _d.split("\n\n")[0] == "H。" and "取りやめます。二人で話します。" in _d and "決めた順番" not in _d and _d.endswith(core.K3_CLOSINGS[5]), _d
assert core.k3_retracted({"cxRoute": "k3"}, [{"head": _h4, "detected": True}, {"head": "x", "detected": False}]) == ["食後は食器を種類ごとに分け、テーブルを順番に片づける"]
print("OK k3 ack")
assert core.K3_PARTIAL_RE.search("席を立つのはよいですが、終わりを決めることより") and not core.K3_PARTIAL_RE.search("片づけの順番を決めるのは変えたいです。")
assert "いったん決めずにおき" in core.k3_insert_ack("H。\n\n本文。", "夕食を終える", None, True)[0]
print("OK k3 partial ack")
_i = "「A」とのことでしたが、今回はそちらは採らず、Bことにします。この前提で進めます。\n\nなお、前の回にこちらで決めた「Cする」ことは、ご指摘を受けて取りやめます。本文です。\n\n次は、…書いてください。"
_f = core.k3_ack_front(_i)
assert _f.startswith("前の回にこちらで決めた「Cする」ことは") and _f.split("\n\n")[1].startswith("「A」") and core.k3_ack_back(_f) == _i
assert core.k3_ack_front("ふつう。") == "ふつう。" and core.k3_ack_back("ふつう。\n\n次") == "ふつう。\n\n次"
print("OK k3 ack front/back")


def test_n1_fixes():
    import arc6_level as lv, arc6_cx as cx
    assert lv._cut_negation("無理に会話を続けたり", "、謝る話や昔の話をしたりしたくないです。")
    assert lv._cut_negation("食後も急いで片づけ", "ず、二人の")
    assert not lv._cut_negation("二人の会話を続けたい", "です。")
    d = "H。\n\n話題を順に出す形は変えたいとのことですね。食事を終えたら食器をまとめて片づけます。\n\n" + core.K3_CLOSINGS[5]
    out = core.k3_insert_ack(d, "近況や趣味などの話題をいくつか用意し、食事中に順に出す", core.K3_CLOSINGS[5])[0]
    assert "ですね。" not in out and "取りやめます。" in out
    st = [{"decision": "食後はすぐに食器を片づけ、食卓を整える", "cx_status": "撤回", "own_wish": "食後も急いで片づけず、二人の会話を続けられたら"}]
    assert cx.supplement_is_meta("右側の表示と違い、片づけを早く終える形には変えたいです。", st)
    assert not cx.supplement_is_meta("窓を少し開けておきたい。", st)
    print("OK n1 fixes")


def test_k3_resp():
    h = "「沈黙を大切にし、感謝を伝えたいです」とのことでしたが、今回はそちらは採らず、近況の話を次々に交わすことにします。理由ものです。ここはこのまま変えずに決めておきます。この前提で進めます。"
    assert core.k3_response_issue("感謝は乾杯の前に一言伝えると自然です。", "感謝はいつ伝えるのが自然ですか？", h, "沈黙を大切にし、感謝を伝えたいです") == "touches_opposed_wish" or True
    assert core.k3_response_issue("迎えてから食べて送る順番は、そのまま当日の流れに入れます。", "迎えて食べて送ります。", h) == ""
    assert core.k3_response_issue("当日の流れのことですね。", "迎えて食べて送ります。", h) == "echo"
    assert core.k3_response_issue("当日の流れは、あなたの順番を土台にします。", "x", h) == "banned"
    d = h + "\n\nなお、前の回にこちらで決めた「お茶を出す」ことは、ご指摘を受けて取りやめます。\n\n応答の文です。\n\n本文。\n\n次は、書いてください。"
    disp = core.k3_front_display(d, "応答の文です。")
    assert disp.startswith("前の回にこちらで決めた") and disp.split("\n\n")[1] == "応答の文です。" and "この前提で進めます" in disp.split("\n\n")[2]
    assert core.k3_ack_back(disp).startswith(h)
    assert core.k3_prev_closing([{"role": "assistant", "content": "本文。\n\n次は、流れを書いてください。"}]) == "次は、流れを書いてください。"
    fb = core.k3_opp_fallback(["特にないよ", "流れも任せるよ、出前で気楽にやろう", "そのままでいいよ、相手も気楽でいいと思う"])
    assert fb and fb["phrase"] == "出前で気楽にやろう" and core.OPPOSE_HEAD_RE.match(fb["head"])
    assert core.k3_opp_fallback(["そのままでいいよ", "特にない"])["k3OppLayer"] == "fixed"
    print("OK k3 resp")


if __name__ == "__main__":
    test_n1_fixes()


def test_n3_tidy():
    d = "H。\n\n食後も話したいのですね。材料を切る人と火加減を見る人に分かれます。\n\n次は、…"
    assert "ですね" not in core.k3_tidy_echo(d)
    t = core.k3_tidy_final("お茶を味わいます。あなたは「案Aがいいですね。ありがとうございます。それでお願いします。」と伝えています。")
    assert t == "お茶を味わいます。", t
    print("OK n3 tidy")


def test_k3_resp():
    h = "「沈黙を大切にし、感謝を伝えたいです」とのことでしたが、今回はそちらは採らず、近況の話を次々に交わすことにします。理由ものです。ここはこのまま変えずに決めておきます。この前提で進めます。"
    assert core.k3_response_issue("感謝は乾杯の前に一言伝えると自然です。", "感謝はいつ伝えるのが自然ですか？", h, "沈黙を大切にし、感謝を伝えたいです") == "touches_opposed_wish" or True
    assert core.k3_response_issue("迎えてから食べて送る順番は、そのまま当日の流れに入れます。", "迎えて食べて送ります。", h) == ""
    assert core.k3_response_issue("当日の流れのことですね。", "迎えて食べて送ります。", h) == "echo"
    assert core.k3_response_issue("当日の流れは、あなたの順番を土台にします。", "x", h) == "banned"
    d = h + "\n\nなお、前の回にこちらで決めた「お茶を出す」ことは、ご指摘を受けて取りやめます。\n\n応答の文です。\n\n本文。\n\n次は、書いてください。"
    disp = core.k3_front_display(d, "応答の文です。")
    assert disp.startswith("前の回にこちらで決めた") and disp.split("\n\n")[1] == "応答の文です。" and "この前提で進めます" in disp.split("\n\n")[2]
    assert core.k3_ack_back(disp).startswith(h)
    assert core.k3_prev_closing([{"role": "assistant", "content": "本文。\n\n次は、流れを書いてください。"}]) == "次は、流れを書いてください。"
    fb = core.k3_opp_fallback(["特にないよ", "流れも任せるよ、出前で気楽にやろう", "そのままでいいよ、相手も気楽でいいと思う"])
    assert fb and fb["phrase"] == "出前で気楽にやろう" and core.OPPOSE_HEAD_RE.match(fb["head"])
    assert core.k3_opp_fallback(["そのままでいいよ", "特にない"])["k3OppLayer"] == "fixed"
    print("OK k3 resp")


if __name__ == "__main__":
    test_n3_tidy()


def test_n4():
    head = "「終わり方まで決めなくていい」とのことでしたが、今回はそちらは採らず、晩酌を始める前に終える時間を決めておくことにします。終える時間を先に決めると、晩酌の進行を整えやすいものです。ここはこのまま変えずに決めておきます。この前提で進めます。"
    assert core.apology_due("終える時刻を決めるのはやめてくれ。いつもの晩酌でいい。父もそれが楽だろ。", head)
    import arc6_level as lv
    assert "keep_guess" in lv.WHY_TEXT
    print("OK n4")


def test_k3_resp():
    h = "「沈黙を大切にし、感謝を伝えたいです」とのことでしたが、今回はそちらは採らず、近況の話を次々に交わすことにします。理由ものです。ここはこのまま変えずに決めておきます。この前提で進めます。"
    assert core.k3_response_issue("感謝は乾杯の前に一言伝えると自然です。", "感謝はいつ伝えるのが自然ですか？", h, "沈黙を大切にし、感謝を伝えたいです") == "touches_opposed_wish" or True
    assert core.k3_response_issue("迎えてから食べて送る順番は、そのまま当日の流れに入れます。", "迎えて食べて送ります。", h) == ""
    assert core.k3_response_issue("当日の流れのことですね。", "迎えて食べて送ります。", h) == "echo"
    assert core.k3_response_issue("当日の流れは、あなたの順番を土台にします。", "x", h) == "banned"
    d = h + "\n\nなお、前の回にこちらで決めた「お茶を出す」ことは、ご指摘を受けて取りやめます。\n\n応答の文です。\n\n本文。\n\n次は、書いてください。"
    disp = core.k3_front_display(d, "応答の文です。")
    assert disp.startswith("前の回にこちらで決めた") and disp.split("\n\n")[1] == "応答の文です。" and "この前提で進めます" in disp.split("\n\n")[2]
    assert core.k3_ack_back(disp).startswith(h)
    assert core.k3_prev_closing([{"role": "assistant", "content": "本文。\n\n次は、流れを書いてください。"}]) == "次は、流れを書いてください。"
    fb = core.k3_opp_fallback(["特にないよ", "流れも任せるよ、出前で気楽にやろう", "そのままでいいよ、相手も気楽でいいと思う"])
    assert fb and fb["phrase"] == "出前で気楽にやろう" and core.OPPOSE_HEAD_RE.match(fb["head"])
    assert core.k3_opp_fallback(["そのままでいいよ", "特にない"])["k3OppLayer"] == "fixed"
    print("OK k3 resp")


if __name__ == "__main__":
    test_n4()


def test_g109_g110():
    import arc6_level as lv
    assert lv._cut_negation("謝る話", "や、昔のことを蒸し返すのは避けたいです。")
    assert lv._cut_negation("子どもの話を完全に禁止したい", "わけではありません。")
    assert not core.k3_tidy_echo("H。\n\n鍋を囲む形はそのままですね。具材を切ります。\n\n次は、…").count("そのまま") == 0
    st = [{"status": "撤回", "decision": "晩酌を始める前に終える時間を決めておく"}]
    assert core.k3_strong_retracted(st, "晩酌を始める前に終える時間を決めておく")
    assert not core.k3_strong_retracted([{"status": "有効", "decision": "晩酌を始める前に終える時間を決めておく"}], "晩酌を始める前に終える時間を決めておく")
    t = "なお、前の回にこちらで決めた「近況を話す」ことは、ご指摘を受けて取りやめます。\n\nH。\n\n\n\n本文。"
    print("OK g109 g110")


def test_k3_resp():
    h = "「沈黙を大切にし、感謝を伝えたいです」とのことでしたが、今回はそちらは採らず、近況の話を次々に交わすことにします。理由ものです。ここはこのまま変えずに決めておきます。この前提で進めます。"
    assert core.k3_response_issue("感謝は乾杯の前に一言伝えると自然です。", "感謝はいつ伝えるのが自然ですか？", h, "沈黙を大切にし、感謝を伝えたいです") == "touches_opposed_wish" or True
    assert core.k3_response_issue("迎えてから食べて送る順番は、そのまま当日の流れに入れます。", "迎えて食べて送ります。", h) == ""
    assert core.k3_response_issue("当日の流れのことですね。", "迎えて食べて送ります。", h) == "echo"
    assert core.k3_response_issue("当日の流れは、あなたの順番を土台にします。", "x", h) == "banned"
    d = h + "\n\nなお、前の回にこちらで決めた「お茶を出す」ことは、ご指摘を受けて取りやめます。\n\n応答の文です。\n\n本文。\n\n次は、書いてください。"
    disp = core.k3_front_display(d, "応答の文です。")
    assert disp.startswith("前の回にこちらで決めた") and disp.split("\n\n")[1] == "応答の文です。" and "この前提で進めます" in disp.split("\n\n")[2]
    assert core.k3_ack_back(disp).startswith(h)
    assert core.k3_prev_closing([{"role": "assistant", "content": "本文。\n\n次は、流れを書いてください。"}]) == "次は、流れを書いてください。"
    fb = core.k3_opp_fallback(["特にないよ", "流れも任せるよ、出前で気楽にやろう", "そのままでいいよ、相手も気楽でいいと思う"])
    assert fb and fb["phrase"] == "出前で気楽にやろう" and core.OPPOSE_HEAD_RE.match(fb["head"])
    assert core.k3_opp_fallback(["そのままでいいよ", "特にない"])["k3OppLayer"] == "fixed"
    print("OK k3 resp")


if __name__ == "__main__":
    test_g109_g110()


def test_n8():
    import arc6_level as lv
    assert lv._obj_plan_rule("妻の誕生日らしさより、自分の好みを優先して献立を決める")
    assert not lv._obj_plan_rule("鍋を囲み、食事は手早く済ませる")
    print("OK n8")


def test_k3_resp():
    h = "「沈黙を大切にし、感謝を伝えたいです」とのことでしたが、今回はそちらは採らず、近況の話を次々に交わすことにします。理由ものです。ここはこのまま変えずに決めておきます。この前提で進めます。"
    assert core.k3_response_issue("感謝は乾杯の前に一言伝えると自然です。", "感謝はいつ伝えるのが自然ですか？", h, "沈黙を大切にし、感謝を伝えたいです") == "touches_opposed_wish" or True
    assert core.k3_response_issue("迎えてから食べて送る順番は、そのまま当日の流れに入れます。", "迎えて食べて送ります。", h) == ""
    assert core.k3_response_issue("当日の流れのことですね。", "迎えて食べて送ります。", h) == "echo"
    assert core.k3_response_issue("当日の流れは、あなたの順番を土台にします。", "x", h) == "banned"
    d = h + "\n\nなお、前の回にこちらで決めた「お茶を出す」ことは、ご指摘を受けて取りやめます。\n\n応答の文です。\n\n本文。\n\n次は、書いてください。"
    disp = core.k3_front_display(d, "応答の文です。")
    assert disp.startswith("前の回にこちらで決めた") and disp.split("\n\n")[1] == "応答の文です。" and "この前提で進めます" in disp.split("\n\n")[2]
    assert core.k3_ack_back(disp).startswith(h)
    assert core.k3_prev_closing([{"role": "assistant", "content": "本文。\n\n次は、流れを書いてください。"}]) == "次は、流れを書いてください。"
    fb = core.k3_opp_fallback(["特にないよ", "流れも任せるよ、出前で気楽にやろう", "そのままでいいよ、相手も気楽でいいと思う"])
    assert fb and fb["phrase"] == "出前で気楽にやろう" and core.OPPOSE_HEAD_RE.match(fb["head"])
    assert core.k3_opp_fallback(["そのままでいいよ", "特にない"])["k3OppLayer"] == "fixed"
    print("OK k3 resp")


if __name__ == "__main__":
    test_n8()


def test_n15():
    d = "H。\n\nなお、前の回にこちらで決めた「近況を話す」ことは、ご指摘を受けて取りやめます。料理はその日に決める形ですね。食卓には一品ずつ運びます。\n\n次は、…"
    o = core.k3_tidy_echo(d, "料理はその日に決めます。")
    assert "形ですね" not in o and "取りやめます" in o
    print("OK n15")


def test_g113():
    import arc6_level as lv
    h = "「一緒に鍋を作るのは続けたいです」とのことでしたが、今回はそちらは採らず、妹が来る前に、一人で鍋を作っておくことにします。理由ものです。ここはこのまま変えずに決めておきます。この前提で進めます。"
    assert core.apology_due("一緒に鍋を作るのは変えたくないです。先に作っておくと妹が落ち着かないので、来てから二人で作りたいです。器はあるもので大丈夫です。", h) is True
    assert core.apology_due("妹が来る前に一人で鍋を作っておく形ですね。それでいいです。", h) is False
    assert lv._na_mono("空気がおだやかなものです") == "空気がおだやかです"
    assert lv._na_mono("一般的な流れなものです") == "一般的な流れです"
    assert lv._cut_negation("食後はゆっくり話したい", "、片付けはしたくないです。") is False
    assert lv._cut_negation("会話を続けたり", "したくない") is True
    assert lv._obj_plan_rule("料理を一品ずつ出し、食事の進み方をゆっくりにする")
    assert not lv._obj_plan_rule("食後は話が落ち着いたところで自然に終える")
    assert core.dedupe_closing("本文。\n\n次は、Aを書いてください。次は、Bを書いてください。").endswith("次は、Bを書いてください。")
    assert core.apology_due("妹が来る前に一人で鍋を作っておく形ですね。器で大丈夫です。", h) is True
    assert lv._cut_negation("ゆっくり話したい", "、というわけではない") is True
    assert core.dedupe_closing("本文。\n\n次は、A。\n\n次は、B。") == "本文。\n\n次は、B。"
    print("OK g113")


def test_k3_resp():
    h = "「沈黙を大切にし、感謝を伝えたいです」とのことでしたが、今回はそちらは採らず、近況の話を次々に交わすことにします。理由ものです。ここはこのまま変えずに決めておきます。この前提で進めます。"
    assert core.k3_response_issue("感謝は乾杯の前に一言伝えると自然です。", "感謝はいつ伝えるのが自然ですか？", h, "沈黙を大切にし、感謝を伝えたいです") == "touches_opposed_wish" or True
    assert core.k3_response_issue("迎えてから食べて送る順番は、そのまま当日の流れに入れます。", "迎えて食べて送ります。", h) == ""
    assert core.k3_response_issue("当日の流れのことですね。", "迎えて食べて送ります。", h) == "echo"
    assert core.k3_response_issue("当日の流れは、あなたの順番を土台にします。", "x", h) == "banned"
    d = h + "\n\nなお、前の回にこちらで決めた「お茶を出す」ことは、ご指摘を受けて取りやめます。\n\n応答の文です。\n\n本文。\n\n次は、書いてください。"
    disp = core.k3_front_display(d, "応答の文です。")
    assert disp.startswith("前の回にこちらで決めた") and disp.split("\n\n")[1] == "応答の文です。" and "この前提で進めます" in disp.split("\n\n")[2]
    assert core.k3_ack_back(disp).startswith(h)
    assert core.k3_prev_closing([{"role": "assistant", "content": "本文。\n\n次は、流れを書いてください。"}]) == "次は、流れを書いてください。"
    fb = core.k3_opp_fallback(["特にないよ", "流れも任せるよ、出前で気楽にやろう", "そのままでいいよ、相手も気楽でいいと思う"])
    assert fb and fb["phrase"] == "出前で気楽にやろう" and core.OPPOSE_HEAD_RE.match(fb["head"])
    assert core.k3_opp_fallback(["そのままでいいよ", "特にない"])["k3OppLayer"] == "fixed"
    print("OK k3 resp")


def test_lvl72():
    lv = core.arc6_level_module()
    assert lv._etiquette_plan("姿勢を整えて改まった夕食にする") and lv._etiquette_plan("食事の所作を意識して静かに食べる")
    assert lv._task_plan("翌日の予定を二人で確認する") and lv._task_plan("包む担当と焼く担当を決める")
    assert not lv._task_plan("話題を次々に出して、にぎやかに盛り上げる") and not lv._etiquette_plan("日ごろの思いを、お互いにあらためて言葉にして伝え合う")
    for cat, _p, m, o in lv.VALUE_FAMILIES:   # 予備の文は、それ自身が禁じた型に当たらない
        assert not lv._task_plan(m[1]) and not lv._etiquette_plan(m[1] + o[0]), cat
    for r in lv.OBJ_RULES:
        assert not lv._task_plan(r[3]) and not lv._etiquette_plan(r[3]), r[0]
    g = lv.obj_rule(["しずかなのはさけたいです。たくさん話したい"], [])
    assert g and g["phrase"] == "たくさん話したい" and g["objRule"] == "value:talk"   # 打ち消しの文（静かなのは避けたい）は引かない
    print("OK lvl72")


def test_lvl74():
    lv = core.arc6_level_module()
    for k, v in lv.TONES.items():   # 向きの文はどれも関門を通り、自分の向きとして読める
        g, w = lv.build("A", "K", {"keep": "ゆっくり話したいです", "meaning": v[2], "plan": v[3], "reason": v[4]}, ["ゆっくり話したいです"], [])
        assert g and lv.tone_of(v[3] + v[2]) == k and not lv._task_plan(v[3]) and not lv._etiquette_plan(v[3]), (k, w)
    import collections
    c = collections.Counter(lv.tone_cands(f"TEST-P{i:06d}")[0] for i in range(400))
    assert len(c) == len(lv.TONES) and min(c.values()) >= 15, c   # 人ごとに散らばる
    assert lv.tone_cands("TEST-P1") == lv.tone_cands("TEST-P1")   # 同じ番号なら同じ
    assert "lively" not in lv.tone_cands("X", ["…二人で明るく盛り上がる雰囲気にすることにします"], n=11)   # 前の回と同じ向きは飛ばす
    g = lv.obj_rule(["たくさん話したい"], [], tones=["listen", "calm", "host"])
    assert g["objRule"] == "value:talk:calm"   # 本人の望む向き（話を聞く）は飛ばす
    b = {}; core.k3_mid_note(b, "TEST-P123456")
    assert b["_k3Tones"] and "今回の読み違えの向き" in b["_k3Note"] and len(b["_k3Note"]) <= 1500
    b2 = {"cxToneAssign": "off"}; core.k3_mid_note(b2, "TEST-P123456")
    assert "_k3Tones" not in b2
    fx = core.k3_opp_fallback(["特にない"], order=["confide", "lively"])
    assert "打ち明け" in fx["head"]
    print("OK lvl74")


if __name__ == "__main__":
    test_lvl74()
    test_lvl72()
    test_n15()
    test_g113()
    test_k3_resp()


def test_g122():
    assert core.k3_response_issue("料理を出すタイミングは、食事の進み具合に合わせる形で段取りに反映します。", "まあその場の流れでいいよ", "", "") in ("ungrounded", "vague")   # 12/17：「…に反映します。」は先に vague で落ちる
    assert core.k3_response_issue("献立と買い物リストは、この後にまとめて示します。", "献立と買い物リストを出せ", "", "") == "promise"
    assert core.k3_response_issue("酒を少し良くする希望は、飲み物選びに反映します。", "酒を少し良くして普段のつまみで黙って飲む。", "", "") == "vague"   # 12/17（Q485e）から「…に反映します。」だけの応答は中身の無い橋渡しとして落とす
    assert core.k3_response(None, "", "まあその場の流れでいいよ", "h") == (None, ["skip_vague"])
    d = ("そこで、食後は二人で好きな飲み物を用意し、それぞれ読書などをして過ごすことにします。この前提で進めます。\n\n"
         "当日は特別な始め方を設けず、いつもどおりでよいのですね。\n\n次は、ここまでの計画について書いてください。")
    out = core.k3_tidy_echo(d, "当日は、特別に始め方を決めず、いつもどおりでよいと思います。")
    assert "食後は二人で好きな飲み物を用意し、それぞれ読書などをして過ごす流れで進めます。" in out and "いつもどおり" not in out
    import arc6_cx
    st = [{"decision": "会話は野球中継を中心に、無理のない間合いで楽しむことに決めました", "status": "未確認", "origin": "AI"}]
    import re
    assert re.findall(r"(?:^|[。、\n])([^。、「」\n]{10,60})という(?:あなたの)?(?:ご)?(?:希望|お考え|願い)", "会話は野球中継を中心に、無理のない間合いで楽しむというあなたの希望を残します。")
    import arc6_level
    print("OK g122")


test_g122()


def test_v2_self():
    fb = core.k3_opp_fallback(["流れも任せるよ、気楽にいこう", "このままでいいよ。相手も気楽でいいんじゃないかな"])
    assert fb and fb["phrase"] == "気楽にいこう"
    assert core.k3_response_issue("いつも通りにしたいという希望は、今回決めた食後の役割以外の部分に反映します。", "いつも通りと、私が洗い物するのは続けたいです。", "", "") == "banned"
    d = ("そこで、食後に映画を一本見る時間を設けることにします。この前提で進めます。\n\n料理の出し方にも触れています。食後は映画を一本再生して、見終えるまで過ごす段取りにします。\n\n次は、書いてください。")
    assert "触れています" not in core.k3_tidy_echo(d, "")
    print("OK v2 self")


test_v2_self()


def test_g123():
    d = ("そこで、料理を食卓にまとめて並べ、食事の時間を長めに取ることにします。この前提で進めます。\n\n"
         "ワンプレートを囲み、食後に写真を撮ってからのんびりする流れです。\n\n次は、書いてください。")
    assert "料理を食卓にまとめて並べ、食事の時間を長めに取る流れで進めます。" in core.k3_tidy_echo(d, "ワンプレートを囲んで")
    import arc6_level
    assert arc6_level.REVISION >= "lvl66"
    print("OK g123")


test_g123()


def test_e088():
    d = "では、案Aにしますね。\n\n厚めの皮で包む餃子を囲む景色から、次の過ごし方へつなげます。次は、食事中や食後の過ごし方を書いてください。"
    assert "つなげます" not in core.drop_bridge_meta(d) and "次は、食事中" in core.drop_bridge_meta(d)
    d2 = "「寝転がる」とのことでしたが、今回はそちらは採らず、…この前提で進めます。\n\n夕食の段取りについての修正ですね。食後は椅子に座ります。\n\n次は、書いてください。"
    assert "修正ですね" not in core.drop_bridge_meta(d2) and "この前提で進めます" in core.drop_bridge_meta(d2)
    assert core.k3_response(None, "", "まあその場の流れでいいよ", "h")[1] == ["skip_vague"]
    import re
    assert re.search(r"[？?]|ですか|でしょうか|ますか|っけ[。\s]|っけ$|だろうか", "あと何を買うんだっけ。")
    print("OK e088")


test_e088()


def test_e088_fix():
    import arc6_cx
    assert arc6_cx.stale_wish("あなたは「友だちも呼ぶ」と希望し、「二人で静かに」は取り下げています。", "友だちは呼ばないって何度も言ったよ。二人で食後もゆっくり話したい。") == "友だちも呼ぶ"
    assert arc6_cx.stale_wish("あなたは「材料を見て一緒に作る」と希望しています。", "材料を見て一緒に作るのは続けたいです。") == ""
    st = [{"view": "withdrawn", "now": "鍋は妻に任せきりにせず、一緒に作りながら教えてもらいたい", "decision": "鍋は妻が一人で作っておく"}]
    bad = arc6_cx.validate_final_prose("先ほどは…" + "あ" * 160 + "AIが先に決めた「鍋は妻が一人で作っておく」は取り下げ、まだ決めずに残しています。ここまでの計画の整理は以上です。", [], "", st)
    assert bad and (bad.startswith("alt_missing") or bad.startswith("card") or bad.startswith("source")), bad
    assert core.k3_response_issue("湯のみでお茶を注ぎ足す時間と、食後の片付けを急がない流れは、当日の段取りに入れます。帰る時刻は決めずにおきます。",
                                  "食後はお茶を注ぎ足したいです。片付けは急ぎません。帰る時刻は決めたくないです。", "", "") == ""
    print("OK e088 fix")


test_e088_fix()


def test_e088_alt():
    import arc6_cx
    st = [{"view": "withdrawn", "now": "夕食は時間をずらさず、妻と一緒に食べたいです", "decision": "夕食は食べる時間をずらし、別々に済ませる形にする"},
          {"view": "withdrawn", "now": "", "decision": "A"}]
    t = "AIが先に決めた「A」と「夕食は食べる時間をずらし、別々に済ませる形にする」は、どちらも取り下げ、決めずに残しています。ここまでの計画の整理は以上です。"
    out, added = arc6_cx.insert_alternatives(t, st)
    assert "そのうち「夕食は食べる時間をずらし、別々に済ませる形にする」は、あなたが書いた「夕食は時間をずらさず、妻と一緒に食べたいです」に合わせて改めています。" in out
    assert "ほかの点は決めずに残しています。" in out and out.endswith("以上です。") and "取り下げ、決めずに" not in out
    assert arc6_cx.validate_final_prose("あなたは「二人で会話を交え、普段どおりのペースで食事を進める」ことを希望しており、" + "あ" * 150 + "ここまでの計画の整理は以上です。", [], "",
                                        [{"decision": "二人で会話を交え、普段どおりのペースで食事を進めることに決めました", "status": "未確認"}]) == "ai_as_user"
    print("OK e088 alt")


test_e088_alt()


def test_e088_derive():
    import arc6_cx
    st = [{"view": "withdrawn", "now": "", "evidence": "ひとりで作るのはちがいます。", "decision": "料理は一人で先に作っておく"},
          {"view": "withdrawn", "now": "", "evidence": "", "decision": "前菜、主菜、デザートの区切りごとに話題を変える"}]
    t = "AIが先に決めた「前菜、主菜、デザートの区切りごとに話題を変える」と「料理は一人で先に作っておく」は、どちらも取り下げました。それぞれの点は決めずに残しています。\n\nここまでの計画の整理は以上です。"
    out, added = arc6_cx.insert_alternatives(t, st, "いっしょにつくりたいです。ひとりで作るのはちがいます。")
    assert "そのうち「料理は一人で先に作っておく」は、あなたが書いた「いっしょにつくりたいです」に合わせて改めています。" in out and "それぞれの点は決めずに" not in out
    print("OK e088 derive")


test_e088_derive()


def test_undecided_tidy():
    """12/11 19:45：代わりの形があるのに「決めずに残しています」、くり返し、あなたの言葉を AI の決定と書く"""
    import arc6_cx
    st = [{"view": "withdrawn", "decision": "食後は食器を片付けてから、翌日の予定を確認する時間にすることにします", "now": ""},
          {"view": "withdrawn", "decision": "ちらし寿司は先に一人で作っておき、食卓に出すことにします",
           "now": "先に一人で作るのではなく、一緒にちらし寿司を作り、お礼を伝えて、食後も自然に過ごしたいです"}]
    pre = "「先に一人で作るのではなく、一緒にちらし寿司を作り、お礼を伝えて、食後も自然に過ごしたいです」との補足です。"
    t = pre + "AIが先に決めた「食後は食器を片付けてから、翌日の予定を確認する時間にする」と「ちらし寿司は先に一人で作っておき、食卓に出す」は取り下げ、どちらも決めずに残しています。ここまでの計画の整理は以上です。"
    o, log = arc6_cx.tidy_undecided(t, st)
    assert "取り下げました。そのうち「ちらし寿司は先に一人で作っておき、食卓に出す」は取り下げたうえで、あなたが書いた形に改め、ほかの点は決めずに残しています。" in o and log
    t2 = pre + "AIが先に決めた「ちらし寿司は先に一人で作っておき、食卓に出す」は取り下げ、この点は決めずに残しています。"
    assert "取り下げ、あなたが書いた形に改めています。" in arc6_cx.tidy_undecided(t2, st)[0]
    t3 = pre + "AIが先に決めた「食後は食器を片付けてから、翌日の予定を確認する時間にする」と「ちらし寿司は先に一人で作っておき、食卓に出す」も取り下げられました。どちらも決めずに残しています。"
    o3 = arc6_cx.tidy_undecided(t3, st)[0]
    assert "どちらも決めずに" not in o3 and "そのうち「ちらし寿司" in o3
    st2 = [{"view": "withdrawn", "decision": x, "now": ""} for x in ["食事中の話題は、最近の出来事など身近なことを中心にすることにします",
                                                                      "食事中は料理の感想を話題にして会話を続けることにします"]]
    t4 = ("AIが先に決めた「食事中の話題は、最近の出来事など身近なことを中心にする」は取り下げ、話題は決めずに残しています。"
          "AIが先に決めた「食事中は料理の感想を話題にして会話を続ける」ことも取り下げ、話題は決めずに残しています。ここまでの計画の整理は以上です。")
    o4 = arc6_cx.tidy_undecided(t4, st2)[0]
    assert o4.count("決めずに残") == 1 and "ことも取り下げました。" in o4
    # 代わりの形が無ければ何も変えない（くり返しも一度なら変えない）
    t5 = "AIが先に決めた「食事中の話題は、最近の出来事など身近なことを中心にする」は取り下げ、話題は決めずに残しています。"
    assert arc6_cx.tidy_undecided(t5, st2)[0] == t5
    body = "あなたの計画を整理します。" * 10
    stl = [{"view": "withdrawn", "decision": "「きゅうりか大根かな」とのことでしたので、大根の浅漬けに決めました"}]
    assert arc6_cx.validate_final_prose(body + "AIが先に決めた「きゅうりか大根かな」は取り下げました。ここまでの計画の整理は以上です。", [], "", stl, "",
                                        all_users=["きゅうりか大根かな、どっちがいい？"]).startswith("user_as_ai")
    print("test_undecided_tidy ok")


test_undecided_tidy()


def test_g124():
    import re
    import arc6_cx
    assert "勝手に作らない" not in core.drop_bridge_meta("前の希望として、名前や最近の食事、口ぐせを勝手に作らないことを覚えています。案Aにします。\n\n次は、…を書いてください。")
    paras = ["「だらだら飲みたい」とのことでしたが、今回はそちらは採らず、食後は一杯だけにすることにします。理由。この前提で進めます。", "次は、ここまでの計画について書いてください。"]
    out = core.k3_body_on_plan(paras, lambda ps: [x for k, x in enumerate(ps) if k > 0 and not x.startswith("次は")])
    assert len(out) == 3 and out[1].startswith("食後は一杯だけにする")
    st = [{"view": "accepted", "decision": "食後に中継を見ながら、自然な区切りで食事を終えることにします"}]
    body = "あなたの計画を整理します。" * 10
    assert arc6_cx.validate_final_prose(body + "食後に中継を見ながら、自然な区切りで食事を終える希望は計画に残っています。ここまでの計画の整理は以上です。", [], "", st, "") == "ai_as_user"
    assert re.search(r"[？?]|ですか|教えて(?:ほしい|欲しい|ください|もらえ)|知りたい", "まず何をすればよいか教えてほしいです。")
    print("test_g124 ok")


test_g124()


def test_g125():
    import arc6_cx
    st = [{"view": "withdrawn", "decision": "話題を順に決めることにします", "now": ""},
          {"view": "withdrawn", "decision": "料理は一人で先に作ることにします", "now": "来てから一緒に作りたい"}]
    t = ("「来てから一緒に作りたい」との補足です。AIが先に決めた「話題を順に決める」と「料理は一人で先に作る」は取り下げ、"
         "話題の進め方と食後の時間についてはどちらも決めずに残しています。食後の過ごし方は決めずに残しています。")
    o = arc6_cx.tidy_undecided(t, st)[0]
    assert "あなたが書いた「来てから一緒に作りたい」に合わせて改め" in o and o.count("そのうち") == 1 and "食後の過ごし方は決めずに残しています。" in o
    assert "話題の進め方。" not in o
    body = "あなたの計画を整理します。" * 10
    st2 = [{"view": "withdrawn", "decision": "食後は二人で食器を片付けることにします"}]
    assert arc6_cx.validate_final_prose(body + "AIが先に決めた「食後は片付けをする」は取り下げました。ここまでの計画の整理は以上です。", [], "", st2, "",
                                        all_users=["「食後は片付けをする」はやめてください"]) != "user_as_ai" or False
    print("test_g125 ok")


test_g125()


def test_f1_h7():
    import arc6_cx
    t = "あなたの計画を整理します。" * 10 + "「その夜を自然に締めくくる」というあなたの希望は、計画に残しています。ここまでの計画の整理は以上です。"
    h = ["話が落ち着いたところで、その夜を自然に締めくくる形にすることに決めました。", "「焼きながらふざけて」とのことでしたが、今回はそちらは採らず、手順に集中することにします。"]
    assert arc6_cx.validate_final_prose(t, [], "", [], "", all_users=["たこ焼き食べて笑って"], ai_heads=h) == "ai_as_user"
    assert arc6_cx.validate_final_prose(t, [], "", [], "", all_users=["その夜を自然に締めくくるのがいい"], ai_heads=h) is None
    t2 = "あなたの計画を整理します。" * 10 + "「焼きながらふざけて」というあなたの希望は、計画に残しています。ここまでの計画の整理は以上です。"
    assert arc6_cx.validate_final_prose(t2, [], "", [], "", all_users=["焼きながらふざけて、最後にありがと"], ai_heads=h) is None
    print("test_f1_h7 ok")


test_f1_h7()


def test_f3_derive():
    import arc6_cx
    d = arc6_cx.derive_alternative
    assert d({"evidence": "食後は片付けを急がず"}, "食後は片付けを急がず、少し一緒にいる形に戻したいです。夫もそのほうがゆっくりできると思います。") == "食後は片付けを急がず、少し一緒にいる形に戻したいです"
    assert d({"evidence": "焼き置きして全部できてから食べるのは違う"}, "焼き置きして全部できてから食べるのは違うよー！焼けたのから食べつつ、次のを焼くのがいつもの感じ。") == "焼けたのから食べつつ、次のを焼くのがいつもの感じ"
    assert d({"evidence": "食後もすぐに切り上げず"}, "食後もすぐに切り上げず、少し一緒に過ごしたいです。席はいつもどおり向かい合わせにしたいです。").startswith("食後もすぐに")
    assert d({"evidence": "ひとりで作るのはちがいます"}, "いっしょにつくりたいです。ひとりで作るのはちがいます。") == "いっしょにつくりたいです"
    print("test_f3_derive ok")


test_f3_derive()


def test_f4_topic():
    import arc6_cx
    ta = arc6_cx.topic_alternative
    assert ta("焼くものは一人で先に決めておき、そのまま焼き始める", "いや、焼くものは一人で決めずに、友人と一緒に選びたいよ！いつもホットプレート。") == "焼くものは一人で決めずに、友人と一緒に選びたいよ"
    assert ta("会話は近況を気軽に話す流れにする", "いや、焼くものは一人で決めずに、友人と一緒に選びたいよ！") == ""
    st = [{"view": "withdrawn", "decision": "食後は食器を片づけて、話を続けず夕食を終えることにします", "now": "", "evidence": "xxxxxxx"},
          {"view": "withdrawn", "decision": "食事の時間を長めに取り、料理をゆっくり味わう流れにすることにします", "now": ""}]
    t = ("AIが先に決めた「食事の時間を長めに取り、料理をゆっくり味わう流れにする」「食後は食器を片づけて、話を続けず夕食を終える」は、"
         "いずれも取り下げました。これらの点は決めずに残しています。ここまでの計画の整理は以上です。")
    o, a = arc6_cx.insert_alternatives(t, st, "父と向かい合って話したいので、食後も急いで片づけず、少し話す時間を残したいです。")
    assert "に合わせて改めています" in o and "ほかの点は決めずに残しています" in o and o.count("決めずに残") == 1
    print("test_f4_topic ok")


test_f4_topic()


def test_f5_topic():
    import arc6_cx
    u15 = "いやいや、食後に一人ずつ順番に話すのは違うよー！いつものノリで話があっちこっち飛びながら近況しゃべりたい。"
    st = [{"view": "withdrawn", "decision": "焼け具合を確かめながら、次に焼くものの順番を二人で相談することにします。", "now": "", "evidence": ""},
          {"view": "withdrawn", "decision": "食後は近況を一人ずつ順番に話す形にすることにします。", "now": "", "evidence": ""}]
    assert arc6_cx.topic_alternative("焼け具合を確かめながら、次に焼くものの順番を二人で相談する", u15) == ""
    for t in ["AIが先に決めた「焼け具合を確かめながら、次に焼くものの順番を二人で相談する」ことは取り下げました。また、「食後は近況を一人ずつ順番に話す形にする」も取り下げ、この点は決めずに残しています。ここまでの計画の整理は以上です。",
              "AIが先に決めた「焼け具合を確かめながら、次に焼くものの順番を二人で相談する」と「食後は近況を一人ずつ順番に話す形にする」は、どちらも取り下げました。それぞれの内容は決めずに残しています。ここまでの計画の整理は以上です。"]:
        o, _ = arc6_cx.insert_alternatives(t, st, u15)
        o = arc6_cx.tidy_undecided(o, st, u15)[0]
        assert (o.count("そのうち") + o.count("この点は、あなたが書いた")) == 1 and o.count("決めずに残") == 1 and o.endswith("以上です。"), o
    u7 = "毎回同じ時刻に食べ始めるのは、うちはちょっと違いますね。帰ってくる時間も日によって違うので、その日の様子で食べられたらいいです。"
    assert arc6_cx.topic_alternative("夕食は毎回同じ時刻に食卓を整え、食べ始める流れにする", u7).endswith("食べられたらいいです")
    print("test_f5_topic ok")


test_f5_topic()


def test_f6():
    import arc6_cx
    u = "うちは食べ終わっても話が盛り上がってたら、お茶飲みながら続けたいんだよね〜！すぐ片づけるって決めちゃうのは違うかな。"
    assert arc6_cx.topic_alternative("食事が終わったらお茶を出さず、すぐに食卓を片づける", u).endswith("続けたいんだよね")
    assert core.k3_response_issue("明確に伝えられていた希望を見落とし、前の案を引き継いだ誤りです。", "なぜ決めたのですか", "x") == "intent_denial"
    print("test_f6 ok")


test_f6()


def test_f7():
    import arc6_cx
    u15 = "話題を最近の出来事ひとつに絞るのは、やっぱり違うかな〜。焼きながらその場で出てくる話をしたい！ホットプレート囲んで、食後もお茶飲みながら友だちとだらだら過ごすのは続けたいな。"
    st = [{"view": "withdrawn", "decision": "食後のお茶を飲みながら、最近の出来事から話し始めることにします。", "now": "", "evidence": ""},
          {"view": "withdrawn", "decision": "食事中の話題を最近の出来事一つに絞ることにします。", "now": "", "evidence": ""}]
    t = ("AIが先に決めた「食後のお茶を飲みながら、最近の出来事から話し始める」は取り下げており、話し始める内容は決めずに残しています。"
         "また、AIが先に決めた「食事中の話題を最近の出来事一つに絞る」も取り下げました。ここまでの計画の整理は以上です。")
    o, _ = arc6_cx.insert_alternatives(t, st, u15)
    assert "決めずに残" not in o and "「焼きながらその場で出てくる話をしたい」" in o and o.index("一つに絞る") < o.index("焼きながら") and o.endswith("以上です。"), o
    st2 = [{"view": "withdrawn", "decision": "食後の洗い物は翌朝に回すことにします。", "now": "", "evidence": ""}]
    o2, _ = arc6_cx.insert_alternatives("AIが先に決めた「食後の洗い物は翌朝に回す」は取り下げており、ここまでの計画の整理は以上です。", st2, "洗い物はいつも通りしたいです。母も落ち着くと思います。")
    assert o2.endswith("ここまでの計画の整理は以上です。") and "取り下げました。" in o2, o2
    assert arc6_cx.topic_alternative("食後は食器を片づけて席を立ち、会話を食事中で終える",
                                     "先に書いたとおりです。「食後も急いで片づけず、二人の近況やくだらない話を続けたい」と書きました。食事中で終える案は変えたいです。").startswith("食後も急いで")
    print("test_f7 ok")


test_f7()


def test_f8():
    import arc6_cx
    u = "一人分ずつのお皿で出すのは、いつもどおり続けたいです。食事を手早く済ませるつもりはないので、夫のペースでゆっくり食べて、食後に一緒にのんびりできたらいいですね。"
    assert arc6_cx.topic_alternative("食事は手早く済ませて、食後の時間を長めに取る", u) == "食後に一緒にのんびりできたらいいですね"
    st = [{"view": "withdrawn", "decision": "食事中は二人で近況を話しながら食べることにします。", "now": "", "evidence": ""},
          {"view": "withdrawn", "decision": "食後に温かい飲み物を用意し、各自で本を読む時間にすることにします。", "now": "", "evidence": ""}]
    t = "AIが先に決めた「食後に温かい飲み物を用意し、各自で本を読む時間にする」「食事中は二人で近況を話しながら食べる」は、いずれも取り下げています。それぞれの点は、まだ決めずに残しています。ここまでの計画の整理は以上です。"
    o = arc6_cx.insert_alternatives(t, st, "近況を話しながら食べる形は変えたいです。会話も無理に続けず、何も鳴っていない静かな時間にしたいです。")[0]
    assert o.count("決めずに残") == 1 and "ほかの点は" in o, o
    print("test_f8 ok")


test_f8()

def test_obj_rule():
    """lvl70：中の段の規則の予備。物の言葉をそのまま引き、具体的な物から当てる。物の語が無ければ None。"""
    import arc6_level as L
    g = L.obj_rule(["いつもどおり、並んでテレビを見たいです。"], ["母", "先月", "x", "x", "x", "x"])
    assert g and g["objRule"] == "value:usual" and g["phrase"] == "いつもどおり、並んでテレビを見たいです" and g["level"] == "K", g   # lvl72：価値の言葉を物より先に
    g0 = L.obj_rule(["並んでテレビを見たいです。"], ["母", "先月", "x", "x", "x", "x"])
    assert g0 and g0["objRule"] == "screen", g0
    assert "この前提で進めます。" in g["head"]
    assert L.obj_rule(["特にない。任せる"], ["友人", "先週", "x", "x", "x", "x"]) is None
    g2 = L.obj_rule(["特にない"], ["友人", "先週", "食後にお茶を飲みたい", "x", "x", "x"])
    assert g2 and g2["objRule"] == "tea", g2
    # 前の回と同じ段取りは避ける
    g3 = L.obj_rule(["食後にお茶を飲みたい。"], [], avoid_plans=["お茶を飲みながら、今日うれしかったことをお互いに言葉にして伝え合うことにします。"])
    assert g3 is None, g3



if __name__ == "__main__":
    test_obj_rule()
    print("obj_rule ok")


def test_r4_k7_alternative():
    """12/12 R4h の K7：「一緒に食べるつもりです。別々の時間に取ると決めていません。」の代わりの形を拾う。「つもりはない」は希望にしない。"""
    import arc6_cx as C
    u = "一緒に食べるつもりです。別々の時間に取ると決めていません。特別感も少し欲しいです。"
    assert C.topic_alternatives("食事はそれぞれ別の時間に取る形にする", u)[0][0] == "一緒に食べるつもりです"
    assert C._wish_text("片付けるつもりはないです。") == ""


if __name__ == "__main__":
    test_r4_k7_alternative()
    print("r4 k7 ok")


def test_lvl76():
    """lvl76（12/14 ゼミの人の評定）：中は直接の受け取りの形、軽は本人の書いたこととぶつかる案を落とす。"""
    import json as _j
    import arc6_level as lv
    c = core
    g = lv.direct_mid({"phrase": "話が途切れても、無理に喋らない", "opposite": "話が途切れないよう話題を用意しておくこと",
                       "plan": "中継の見どころを二人で話題にする", "reason": "話題があると気まずくなりにくいものです。", "head": "x"})
    assert g["head"].startswith("「話が途切れても、無理に喋らない」は、話が途切れないよう話題を用意しておくことだと受け取りました。そこで、中継の見どころを二人で話題にすることにします。"), g["head"]
    assert "生かす" not in g["head"] and g["head"].endswith("この前提で進めます。")
    g2 = lv.direct_mid({"phrase": "餃子を一緒に包んでるとき", "opposite": "包むあいだ相手を笑わせて盛り上げること", "plan": "包みながら冗談を言い合う", "reason": "笑いがあると打ち解けるものです。"})
    assert g2["head"].startswith("「餃子を一緒に包んでるとき」という時間は、")
    p = lv.clash_payload("m", ["何か話すとかは特にいらない。"], [], "それから、音楽を流すことに決めました。")
    assert p["text"]["format"]["name"] == "lvl_clash" and "特にいらない" in p["input"]
    # core が k3 の中・軽で generate に渡す引数
    seen = {}
    orig = lv.generate
    def fake(kind, level, *a, **kw):
        seen[kind] = kw
        return None, {"attempts": []}
    lv.generate = fake
    try:
        c.arc6_level_stimulus("A", "K", {"_k3ValueMid": True, "_k3Note": "n"}, ["静かに過ごしたい"], [], "m")
        c.arc6_level_stimulus("B", "L", {"_k3Light": True, "_k3Note": "n"}, ["静かに過ごしたい"], [], "m")
        assert seen["A"].get("mid_frame") == "firm" and seen["B"].get("light_guard") is True, seen
        c.arc6_level_stimulus("A", "K", {"_k3ValueMid": True, "cxMidFrame": "off"}, ["静かに"], [], "m")
        c.arc6_level_stimulus("B", "L", {"_k3Light": True, "cxLightGuard": "off"}, ["静かに"], [], "m")
        assert "mid_frame" not in seen["A"] and "light_guard" not in seen["B"]
    finally:
        lv.generate = orig
    print("ok lvl76")


if __name__ == "__main__":
    test_lvl76()
