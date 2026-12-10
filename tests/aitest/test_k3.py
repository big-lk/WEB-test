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
    assert "失礼しました" in core.APOLOGY_SENTENCE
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
