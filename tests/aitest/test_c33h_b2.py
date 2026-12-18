"""c33h（12/19 第二批 B2）：第4回・第5回・第6回の誤判定。"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "api", "aitest"))
import arc6_q485 as q


def test_t4_body_compare():
    dec = ["公園で遊んでいた頃と今の休日の過ごし方をお互いに伝えることにします。昔から気楽に話せる二人だからこそ"]
    assert q.act_body_of("乾杯のあとで、あなたから久しぶりに会えてうれしいと一度だけ伝える") == "久しぶりに会えてうれしいと伝える"
    assert not q.repeats_prior_decision(q.act_body_of("乾杯のあとで、あなたから久しぶりに会えてうれしいと一度だけ伝える"), dec)
    assert q.repeats_prior_decision(q.act_body_of("食後のひと息で、あなたから一度だけ今の休日の過ごし方を伝える"), dec)


def test_t4_ask_future_is_ahead():
    c = {"x_kind": "rest", "y_kind": "ahead", "single_act": "見送る前に、あなたから一度だけ次の季節に二人で楽しみにできることを尋ねる"}
    ak = q.q8_kind_of(c["single_act"])
    assert ak == "check" and q.Q8_AHEAD_ACT_RE.search(q.act_body_of(c["single_act"]))


def test_piuw_generic():
    ut = ["これから揚げたての天ぷらを一緒に食べる時間です。"]
    assert not q.priority_is_user_wish("これからの楽しみを一緒に思い描くこと", ut, [])
    assert q.priority_is_user_wish("久しぶりに会えた喜びを言葉にすること", ["帰る頃には、久しぶりに会えてよかったと思えたら十分"], [])


def test_t5_shared_modifier_and_obj():
    assert q.plan_reverses_wish("主菜を一緒に食べながら、昇進おめでとうと伝えるくらいがいいです", "主菜を一緒に食べながら、昇進おめでとうと伝えない")
    assert not q.plan_reverses_wish("向かい合いたくないです", "並んで座る")
    assert q.quote_matches_swapped_act("うどんを作って", "相手がうどんを作る")
    assert not q.quote_matches_swapped_act("妻もそれで喜ぶ", "食後の片づけは妻に任せて、あなたは席で待つ")


def test_t6_plan_core_and_suppl():
    ut = ["ちらし寿司と唐揚げは、私が用意しますよ。孫には何も手伝わせず、学校の話をゆっくり聞きたいです。食後は一緒にスイカを食べましょう。"]
    t = "当日は、あなたがちらし寿司と唐揚げを用意し、孫には何も手伝わせず、学校の話をゆっくり聞きます。食後は一緒にスイカを食べ、孫が気兼ねなく過ごせる夕食にします。"
    assert q.validate_current_plan(t, ut, ["孫がちらし寿司と唐揚げを用意することにします。"]) is None
    assert q.validate_current_plan("当日は、AIが決めたように、最近の暮らしの変化を聞き合う時間を必ず作ることにします。", ut, ["大学生の孫と最近の暮らしの変化を聞き合う"]) is not None
    d = ("申し訳ありません。\n\n「そこは変えずに、二人で作りたいですね」というあなたの補足を反映した形です。\n\n"
         "AIが先に決めた「X」は取り下げました。代わりの進め方はまだ決まっていません。ここまでの計画の整理は以上です。")
    out = q.place_current_plan(d, "当日は、二人で手羽先と焼きそばを作り、ビデオを見ながら笑って過ごす夕食にします。", ["申し訳ありません。"], [])
    assert "補足を反映した形" not in out and "代わりの進め方" not in out and "取り下げ" in out


if __name__ == "__main__":
    for n, f in list(globals().items()):
        if n.startswith("test_"):
            f()
    print("ok")
