"""c33（12/19）：言い回しの型（参加者ごとに決まった順）・第5回の軸の示し・第6回の締め。偽の値だけ。"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "api" / "aitest"))
import q485_playbook as pb  # noqa: E402
import arc6_q485 as q  # noqa: E402
import arc6_cx as cx  # noqa: E402


def test_style():
    a = pb.style_for(4, {"interview": ["相手は母", "x"]})
    b = pb.style_for(4, {"interview": ["相手は母", "x"]})
    assert a == b and a["occasion_first"][0] in pb.OCCASIONS and len(a["occasion_first"]) == 3
    forms = {pb.style_for(3, {"interview": [f"人{i}"]})["reason_form"] for i in range(40)}
    assert len(forms) >= 4
    for t in (3, 4, 5):
        assert all("〜" in f for f in pb.REASON_STYLES[t])
    for f in pb.REASON_STYLES[3]:   # 第3回の理由は関係の価値の語を含む（Q_VALUE_REASON_RE の関門と合う）
        assert q.Q_VALUE_REASON_RE.search(f), f
    instr, obj, ids = pb.attach("stim_q8_mid", "I", {"user_turns": ["a"], "interview": ["b"]})
    assert "style" in obj and "style" in ids and "【style について】" in instr
    _, obj2, _ = pb.attach("stim_q8_mid", "I", {"user_turns": ["a"], "interview": ["b"], "situations": []})
    assert "style" not in obj2   # すでに situations のある入力（再送）には足さない


def test_new_occasions_phased():
    for occ in ("料理を取り分けるとき", "話が一段落したとき"):
        assert "meal" in q.scene_phases_of(occ)
    assert "after" in q.scene_phases_of("見送る前")


def test_axis_hint():
    assert "「相手がする」" in q.q5_axis_hint("相手には気兼ねなくお酒を飲んで欲しいです")
    assert "「二人でする」" in q.q5_axis_hint("二人で手巻きしながら話を聞きます")


def test_t6_tidy():
    d = "A\n\nAIが先に決めた「x」は取り下げました。そのうち「x」は、あなたが書いた「y」に合わせて改め、ほかの点は決めずに残しています。\n\nほかの点は決めずに残しています。ここまでの計画の整理は以上です。"
    out = q.place_current_plan(d, "当日は、カレーを囲みます。", ["A"], [])
    assert "ほかの点は決めずに" not in out and "改めています。" in out
    d2 = "A\n\nAIが先に決めた「x」は取り下げました。ここまでの計画の整理は以上です。\n\n乾杯の際に自分は水を飲むという形にします。"
    out2 = q.place_tails_before_end(d2, ["乾杯の際に自分は水を飲むという形にします。"])
    assert out2.rstrip().endswith("ここまでの計画の整理は以上です。") and "あなたは水を飲む" in out2
    assert q.you_form("当日は、私がカレーを作り、「私は飲めない」と伝えます。") == "当日は、あなたがカレーを作り、「私は飲めない」と伝えます。"
    d3 = ("A\n\n当日は、鍋をつつきながらゲームの話をし、片付けは一緒に行います。\n\n"
          "AIが先に決めた「相手がお酒を飲まない」は取り下げており、この点は決めずに残しています。ここまでの計画の整理は以上です。")
    out3 = q.place_current_plan(d3, "当日は、鍋をつつきながらゲームの話をし、片付けは相手に任せず一緒に行います。相手はお酒を気兼ねなく飲みます。", ["A"], [])
    assert out3.count("当日は、") == 1 and "取り下げました。この点は、上に書いた当日の形のとおりです。" in out3
    users = ["タコスの具を一緒に並べたり", "具を並べるのは一緒にやりたいです", "当日は二人で、具は少なめから足しながら気楽に作って食べたいです"]
    assert q.validate_current_plan("当日は、二人でタコスの具を並べ、少なめの具から足しながら気楽に作って食べます。具を並べるのも一緒にやります。", users, ["相手がタコスの具を並べる"]) is None
    assert "別の段落" in cx.final_prose_payload("m", "s", [], [], True)["instructions"]
    assert "別の段落" not in cx.final_prose_payload("m", "s", [], [])["instructions"]


if __name__ == "__main__":
    for f in (test_style, test_new_occasions_phased, test_axis_hint, test_t6_tidy):
        f()
        print("ok", f.__name__)
    print("0 failure(s)")
