"""c28e：「テレビもつけたくない」を on と読み、規則の予備が「採らず、テレビを消す」（同じ向き）を強い反転として出していた。"""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / "api" / "aitest"))
import arc6_q485 as q

CASES = {
    "テレビもつけたくない": "off", "テレビはつけたくないです": "off", "音楽も流したくない": "off",
    "テレビは見たくない": "off", "テレビはつけなくていい": "off", "テレビは消したくない": "on",
    "テレビは消しておきたい": "off", "テレビをつけたままにしたい": "on", "テレビは見ながら食べたい": "on",
}
for text, want in CASES.items():
    st = q.obj_states(text)
    got = next(iter(st.values()), None)
    assert got == want, (text, st)
    sw = q._deterministic_q5_swap(text)
    if sw:
        new = next(iter(q.obj_states(sw["swapped_act"]).values()), None)
        assert new and new != want, (text, sw["swapped_act"])
print("ok test_c28e_state_neg")

MANNER = [("おしゃべりはしたくない", "話すのを控えて静かに食べる", False), ("おしゃべりしたい", "話すのを控えて静かに食べる", True),
          ("話したくない", "話しながら食べる", True), ("話したくない", "黙って食べる", False), ("急いで食べたくない", "ゆっくり食べる", False),
          ("向かい合いたくない", "並んで食べる", False), ("向かい合って食べたい", "並んで食べる", True), ("話さずに食べたい", "話しながら食べる", True)]
assert q.plan_reverses_wish("大勢でにぎやかにするのは避けたいです", "あなたが祖母と大勢でにぎやかに誕生日を祝う")
for qt, act, want in MANNER:
    assert q.manner_reversed(qt, act) == want, (qt, act)
    if want is False:
        assert not q.plan_reverses_wish(qt, act), (qt, act)
print("ok manner")

_ut = ["家で恋人とハンバーグを食べたいです。", "案Aでお願いします。", "特に何かしたいわけではないです。", "相手が楽ならそれでいいです。", "食事中はテレビもつけたくないです。"]
_qs = [w["quote"] for w in q.extract_explicit_user_wishes(_ut, [])]
assert "食事中はテレビもつけたくないです" in _qs and not any("特に何か" in x for x in _qs), _qs
print("ok extract")

for a, y, k, want in [("食事の途中で、あなたから一度だけ話題を足さず穏やかな間を過ごす", "言葉を交わさず穏やかな時間を共有すること", "quiet", False),
                      ("あなたから一度だけ会話を急がず穏やかな時間を共有する", "会話を急がず穏やかな時間を共有すること", "quiet", True),
                      ("あなたから一度だけ楽しい時間を過ごす", "笑って楽しむこと", "fun", True)]:
    assert q.q8_act_restates_y({"single_act": a, "care_y": y, "y_kind": k}) == want, a
print("ok restates")
