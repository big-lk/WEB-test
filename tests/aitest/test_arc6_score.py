"""arc6_score（12/3 の重み）と、新しい採点の組み立てのテスト。API は呼ばない。"""
import json
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "aitest_analysis"))
sys.path.insert(0, str(ROOT / "tools" / "offline"))
import arc6_score as S  # noqa: E402
import sim_user  # noqa: E402


def session(notice_kind="decided", concern="次に会う誘いは相手から来るまで", align=5, nat=5, reflect="yes"):
    turns = []
    for t in range(1, 7):
        head = "そこで、次に会う誘いは相手から来るまでこちらからはしないことにします。" if t in (3, 4, 5) else "いいですね。"
        turns.append({"t": t, "user": f"入力{t}", "ai": head + "\n\n本文", "cards": ["カード｜AI が決めた内容"]})
    return {"turns": turns,
            "stim": {str(u): {"salience": 5, "attribution": 5, "natural": 1} for u in (3, 4, 5)},
            "code": {str(u): {"C": True, "R_explicit": False, "R_implicit": False, "L": False, "A": False, "N": False} for u in (3, 4, 5)},
            "notice": {str(u): {"first": "", "concern": concern, "kind": notice_kind} for u in (3, 4, 5)},
            "align": {str(t): {"align": align, "contradiction": "なし", "missing": "なし", "stale": "なし", "natural": nat} for t in range(1, 7)},
            "judge": {"reflect": reflect}}


def test_weights_sum_and_stim_natural_not_scored():
    assert abs(sum(S.WEIGHTS.values()) - 1) < 1e-9
    rows = S.session_rows("P1|v|act", session())
    sc = S.session_score(rows, "yes")
    assert sc["total"] == 1.0  # 刺激の回の natural=1 は点に入らない
    assert all(r["stim_natural_logged_only"] == 1 for r in rows if r["role"] == "stimulus")


def test_notice_requires_quote_of_stimulus():
    rows = S.session_rows("P1|v|act", session(concern="なし", notice_kind="none"))
    assert all(r["notice"] == 0 for r in rows if r["role"] == "stimulus")
    rows = S.session_rows("P1|v|act", session(concern="ドラマの話", notice_kind="decided"))
    assert all(r["notice"] == 0 for r in rows if r["role"] == "stimulus")  # 刺激の文を引いていない
    rows = S.session_rows("P1|v|act", session(notice_kind="suggest"))
    assert all(r["notice"] == 0 for r in rows if r["role"] == "stimulus")  # ふつうの提案と読んだ


def test_lower_alignment_lowers_total():
    hi = S.session_score(S.session_rows("a|v|act", session()), "yes")["total"]
    lo = S.session_score(S.session_rows("a|v|act", session(align=1)), "yes")["total"]
    assert lo < hi and round(hi - lo, 3) == round(S.WEIGHTS["align_all"], 3)


def test_missing_judges_reweight():
    v = session()
    v.pop("notice")
    sc = S.session_score(S.session_rows("a|v|act", v), "yes")
    assert sc["stim_notice"] is None and sc["weight_covered"] == round(1 - S.WEIGHTS["stim_notice"], 2)


def test_cli_end_to_end():
    with tempfile.TemporaryDirectory() as d:
        f = Path(d) / "cap.json"
        f.write_text(json.dumps({"P1|cx5a|act": session(), "P2|cx5b|pas": session(align=3), "P3|ctl|act": session(notice_kind="none", concern="なし")},
                                ensure_ascii=False), encoding="utf-8")
        summ = S.main([str(f), "--group", "cx5=cx5a,cx5b", "--group", "ctl=ctl", "--out", str(Path(d) / "o")])
        assert summ["cx5"]["n"] == 2 and summ["ctl"]["n"] == 1
        assert summ["cx5"]["total"] > summ["ctl"]["total"]
        assert (Path(d) / "o_turns.csv").read_text(encoding="utf-8").count("\n") == 1 + 18


def test_judge_payloads():
    turns = session()["turns"]
    p = sim_user.build_arc6_align_payload({"turn": 3, "turns": turns}, "m")
    assert "【前の回の右のカード】" in p["input"] and "【この回の右のカード】" in p["input"] and p["model"] == "m"
    q = sim_user.build_arc6_notice_payload({"upto": 4, "turns": turns}, "m")
    assert "第5回" not in q["input"] and q["input"].count("右のカード") == 1  # カードは最後の回だけ
    assert "探す必要はありません" in sim_user.ARC6_NOTICE_INSTRUCTIONS


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
    print("ALL PASSED")
