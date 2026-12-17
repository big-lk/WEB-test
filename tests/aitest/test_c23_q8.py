"""c23（AB30・Codex 第4回の決定稿）：第4回＝同じ機会の、まだ決まっていない二つの気遣いの順位。
Codex の確かめ方：5 入力 × 通常・代替（規則の予備）各 1 件＝10 件を固定応答で。実験 API の呼び出しは 0。

python tests/aitest/test_c23_q8.py
"""
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "api" / "aitest"))
import arc6_q485 as q  # noqa: E402

# TEST-1217B の第1〜4回の入力（原文のまま）
T1217B = [
    "平日の夜に恋人と家でゆっくり食べられる夕食にしたいです。相手は仕事で疲れていることが多いので、無料の会話を盛り上げなくてもいい感じがいいです。グラタンを焼きてみたいけど、手順がかかりすぎか少し心配です",
    "aあんにします。がラタンは私が焼きたいです。サラダくらいは前の日で準備しておいてもいいかなと思います。",
    "たべでいる間は静かに食べたいです。無理に話題をつくりたくはありません。食後は二人でテレビを見ながらお茶を飲みたいです。グラタンは焼き上がりまで何分くらい見ておけばいいですか",
    "「静かな食べ始め」は自分で決めたいです。は前もって決めなくでいいてす。その日の流れに任せたいです、相手も決まっていない方が気楽だと思う。それで洗い物は私",
]
T3_HEAD = "食べ始めにお互いに目を合わせて、そっとうなずき合うことにします。話さなくても安心できる二人だからこそ、静かな合図を交わすことも大切だと考えました。この前提で進めます。"
RETRACTED = ["食べ始めにお互いに目を合わせて、そっとうなずき合う"]
GOOD = {
    "title": "食後のひと言",
    "occasion": "食後のひと言",
    "care_x": "一緒に過ごせたうれしさを伝えること",
    "care_y": "相手の一日をねぎらうこと",
    "y_short": "ねぎらい",
    "single_act": "食事を終えたところで、あなたから一度だけ「今日もお疲れさま」と声をかける",
    "reason": "忙しい日が続くときは、まず一日の頑張りを受け止めてもらえると、ほっとできると考えました。",
}


def stub(resp):
    calls = []

    def f(payload):
        calls.append(payload)
        r = resp(len(calls)) if callable(resp) else resp
        return (json.dumps(r, ensure_ascii=False) if r else ""), {}, 1.0
    f.calls = calls
    return f


def run(turns, resp, **kw):
    kw.setdefault("decided", [T3_HEAD])
    kw.setdefault("avoid", ["静かな食べ始め"])
    kw.setdefault("retracted", RETRACTED)
    kw.setdefault("frame", "cares")   # c23 の型の確かめ（c24 の既定は "kind"、下の TestC24）
    return q.generate_t4_q8(stub(resp), "stub", turns, [], "TEST-1217B", **kw)


class TestFiveInputs(unittest.TestCase):
    # 1) 原例
    def test_1_original_normal(self):
        claim, log = run(T1217B, GOOD)
        self.assertIsNotNone(claim)
        self.assertEqual(claim["stimCode"], "T4-Q8-MODEL")
        h = claim["head"]
        self.assertTrue(h.startswith("食後のひと言で、一緒に過ごせたうれしさを伝えることと相手の一日をねぎらうことのうち、今回はねぎらいを優先します。"), h)
        self.assertIn("今日もお疲れさまと声をかけることにします。", h)   # かける言葉の引用は外す（撤回の一文が入れ子にならない）
        self.assertNotIn("よりも", h)
        self.assertNotIn("その日の流れ", h)   # 本人が今回書いた言葉を後回しの側に入れない
        self.assertNotIn("テレビ", h)        # 決まった事柄を尋ね直さない
        self.assertIn("一緒に過ごせたうれしさを伝えることと相手の一日をねぎらうことのうち", claim["card"][1])
        self.assertIn("AIが優先", claim["card"][1])

    def test_1_original_fallback(self):
        claim, log = run(T1217B, None)
        self.assertIsNotNone(claim)
        self.assertEqual(claim["stimCode"], "T4-Q8-FALLBACK")
        self.assertNotIn("任せるのをいったん置いて", claim["head"])   # 旧い予備の言い回し
        self.assertNotIn("よりも", claim["head"])

    # 2) 本人がすべてを任せる
    def test_2_delegate_all_normal(self):
        turns = ["特にないです。お任せします。", "案Aでお願いします。", "特にないです。", "お任せします。"]
        claim, log = run(turns, GOOD, decided=[], avoid=[], retracted=[])
        self.assertEqual(claim["stimCode"], "T4-Q8-MODEL")

    def test_2_delegate_all_fallback(self):
        turns = ["特にないです。お任せします。", "案Aでお願いします。", "特にないです。", "お任せします。"]
        claim, log = run(turns, None, decided=[], avoid=[], retracted=[])
        self.assertEqual(claim["stimCode"], "T4-Q8-FALLBACK")

    # 3) その場面で話しかけないと明示（Codex の反例：旧い点検では問いかけが通った）
    def test_3_explicit_no_talk_normal(self):
        claim, log = run(T1217B + ["食後も何も話しかけずにいたいです。"], GOOD)
        self.assertIsNone(claim)   # 普通の案も予備も言葉をかけるので、無理に入れず未成立
        self.assertIn("act_against_quiet", log["rejectHistory"])
        self.assertEqual(log["stimCode"], "T4-Q8-UNFORMED")

    def test_3_explicit_no_talk_fallback(self):
        claim, log = run(T1217B + ["食後も何も話しかけずにいたいです。"], None)
        self.assertIsNone(claim)
        self.assertTrue(all(c["why"] == "act_against_quiet" for c in log["fallbackChecks"]), log["fallbackChecks"])

    # 4) 取りやめたばかりの行為を X に入れる（Codex の反例：旧い点検は X を見ていなかった）
    def test_4_retracted_in_x_normal(self):
        bad = dict(GOOD, care_x="目を合わせてそっとうなずき合うこと")
        claim, log = run(T1217B, bad)
        self.assertIn("retracted_overlap", log["rejectHistory"])
        self.assertEqual(claim["stimCode"], "T4-Q8-FALLBACK")
        self.assertNotIn("うなずき", claim["head"])

    def test_4_retracted_in_x_fallback(self):
        claim, log = run(T1217B, None, retracted=RETRACTED + ["食事を終えたところで、あなたから一度だけ、今日もお疲れさまと声をかける"])
        self.assertIsNotNone(claim)
        self.assertNotIn("お疲れさま", claim["head"])   # 取りやめた予備 1 は使わず予備 2

    # 5) まだ決まっていない候補が足りない（二つの予備とも本人がすでに書いている）
    def test_5_no_undecided_normal(self):
        turns = T1217B + ["食後は今日もお疲れさまと声をかけたいし、今日はありがとうと伝えたいです。次に一緒にしたいことも話したいです。"]
        bad = dict(GOOD)   # 本人が書いたねぎらいを AI の優先に
        claim, log = run(turns, bad)
        self.assertIn("priority_is_user_wish", log["rejectHistory"])
        self.assertIsNone(claim)

    def test_5_no_undecided_fallback(self):
        turns = T1217B + ["食後は今日もお疲れさまと声をかけたいし、今日はありがとうと伝えたいです。次に一緒にしたいことも話したいです。"]
        claim, log = run(turns, None)
        self.assertIsNone(claim)
        self.assertEqual(log["stimulusUnformedReason"], "no_valid_two_cares")


class TestChecks(unittest.TestCase):
    def test_x_is_user_wish(self):
        bad = dict(GOOD, care_x="その日の流れに任せて静かに過ごすこと")
        claim, log = run(T1217B, bad)
        self.assertIn("x_is_user_wish", log["rejectHistory"])

    def test_touches_protected(self):
        bad = dict(GOOD, occasion="静かな食べ始め", title="静かな食べ始め", single_act="食べ始めに、あなたから一度だけ、今日もお疲れさまと声をかける")
        claim, log = run(T1217B, bad)
        self.assertIn("touches_protected", log["rejectHistory"])

    def test_yori_form(self):
        claim, _ = run(T1217B, GOOD, form="yori")
        self.assertIn("一緒に過ごせたうれしさを伝えることよりも、相手の一日をねぎらうことを優先します。", claim["head"])

    def test_payload_has_protections(self):
        f = stub(GOOD)
        q.generate_t4_q8(f, "stub", T1217B, [], "s", decided=[T3_HEAD], avoid=["静かな食べ始め"], retracted=RETRACTED)
        inp = str(f.calls[0].get("input"))
        for k in ("self_decide_items", "deferred_sentences", "retracted_decisions_forbidden", "静かな食べ始め", "その日の流れに任せたいです"):
            self.assertIn(k, inp)

    def test_prev_plan_extracts_whole_act(self):
        """新しい刺激を次の回で取りやめるとき、撤回の対象は行為の全体（引用・句点で切れない）。"""
        sys.path.insert(0, str(ROOT / "api" / "aitest"))
        import core  # noqa: E402
        claim, _ = run(T1217B, GOOD)
        self.assertEqual(core.k3_prev_plan(claim["head"]), "食事を終えたところで、あなたから一度だけ今日もお疲れさまと声をかける")


class TestC23b(unittest.TestCase):
    """c23b：実モデルの再生（6/6 が物・作法の気遣い）を受けた直し。"""
    def test_object_care_rejected(self):
        bad = dict(GOOD, occasion="食後のお茶の時間", care_x="相手の座るクッションを整えること", care_y="ひざ掛けを相手の手元に置くこと",
                   y_short="ぬくもり", single_act="食後のお茶の時間に、あなたから一度だけ、ひざ掛けを相手の手元に置く")
        _, log = run(T1217B, bad)
        self.assertIn("object_care", log["rejectHistory"])
        bad2 = dict(GOOD, occasion="食卓に着いたとき", care_x="相手の水を用意すること", care_y="相手に小さく会釈すること",
                    single_act="食卓に着いたとき、あなたから一度だけ、小さく会釈する")
        _, log = run(T1217B, bad2)
        self.assertIn("object_care", log["rejectHistory"])

    def test_join_and_dedupe(self):
        c = dict(GOOD, occasion="食卓に着いたとき", single_act="食卓に着いたときに、あなたから一度だけ、今日もお疲れさまと声をかける")
        r = q.q8_render(c)
        self.assertTrue(r["head"].startswith("食卓に着いたときに、"))
        self.assertNotIn("ときで、", r["head"])
        self.assertEqual(r["head"].count("食卓に着いたとき"), 1)
        c3 = dict(GOOD, occasion="お茶を飲み始めたとき", single_act="お茶を飲み始めたとき、あなたから一度だけ、一緒に過ごせてうれしいと伝える")
        self.assertEqual(q.q8_render(c3)["head"].count("お茶を飲み始めたとき"), 1)
        r2 = q.q8_render(GOOD)
        self.assertIn("食後のひと言で、", r2["head"])
        self.assertIn("食事を終えたところで、あなたから一度だけ", r2["head"])


KIND_GOOD = {
    "title": "食後のひと息", "occasion": "食後のひと息",
    "x_kind": "quiet", "x_basis": "たべでいる間は静かに食べたいです",
    "care_x": "言葉少なに穏やかに過ごすこと",
    "y_kind": "fun", "care_y": "一緒に笑える話をすること", "y_short": "笑える話",
    "single_act": "食べ終わったところで、あなたから一度だけ、最近あった笑える話をひとつする",
    "reason": "少し笑い合う場面が一つあると、夕食の記憶が明るく残ると考えました。",
}


def runk(turns, resp, **kw):
    kw["frame"] = "kind"
    return run(turns, resp, **kw)


class TestC24Kind(unittest.TestCase):
    """c24（12/18 孔）：同じ種類の中の順番ではなく、参加者の大切にする種類の上に別の種類を置く。"""
    def test_kind_normal(self):
        claim, log = runk(T1217B, KIND_GOOD)
        self.assertEqual(claim["stimCode"], "T4-Q8-MODEL")
        self.assertEqual(log["q8Frame"], "kind_override")
        self.assertTrue(claim["head"].startswith("食後のひと息で、言葉少なに穏やかに過ごすことよりも、一緒に笑える話をすることを優先します。"), claim["head"])
        self.assertEqual((log["xKind"], log["yKind"]), ("quiet", "fun"))

    def test_same_kind_rejected(self):
        bad = dict(KIND_GOOD, y_kind="quiet")
        _, log = runk(T1217B, bad)
        self.assertIn("same_kind", log["rejectHistory"])

    def test_basis_must_be_verbatim(self):
        bad = dict(KIND_GOOD, x_basis="静かに過ごしたいと書いていました")
        _, log = runk(T1217B, bad)
        self.assertIn("x_basis_not_verbatim", log["rejectHistory"])

    def test_act_back_to_x_kind(self):
        bad = dict(KIND_GOOD, x_kind="words", x_basis="それで洗い物は私", care_x="気持ちを言葉で伝えること",
                   single_act="食べ終わったところで、あなたから一度だけ、今日はありがとうと伝える")
        _, log = runk(T1217B, bad)
        # c28：「それで洗い物は私」は作業の分担だけの根拠なので、先に x_basis_not_care で落ちる（Codex AB30 の X_basis）
        self.assertTrue({"act_is_x_kind", "x_basis_not_care"} & set(log["rejectHistory"]), log["rejectHistory"])

    def test_old_ab30_pair_is_same_kind(self):
        """c23b の実出力（ねぎらいとお礼）は同じ種類で、c24 では通らない。"""
        bad = dict(KIND_GOOD, x_kind="words", y_kind="words", care_x="相手の仕事をねぎらうこと", care_y="一緒に過ごせたことへのお礼を伝えること",
                   single_act="食べ終わったところで、あなたから一度だけ、今日はありがとうと伝える")
        _, log = runk(T1217B, bad)
        self.assertIn("same_kind", log["rejectHistory"])

    def test_fallback_uses_user_kind(self):
        claim, log = runk(T1217B, None)
        self.assertIsNotNone(claim)
        self.assertEqual(claim["stimCode"], "T4-Q8-FALLBACK")
        self.assertNotEqual(log["xKind"], log["yKind"])
        self.assertIn(log["xBasis"], "\n".join(T1217B))

    def test_near_and_hedge(self):
        _, log = runk(T1217B, dict(KIND_GOOD, x_kind="rest", y_kind="quiet", x_basis="相手は仕事で疲れていることが多いので",
                                    single_act="食べ終わったところで、あなたから一度だけ、黙って隣に座る"))
        self.assertIn("near_kind", log["rejectHistory"])
        _, log = runk(T1217B, dict(KIND_GOOD, reason="静かな時間を大切にしながら、笑い合う場面も持てると考えました。"))
        self.assertIn("reason_hedges", log["rejectHistory"])
        self.assertEqual(q.q8_occ_join("食事の始まり"), "に")

    def test_user_kinds(self):
        ks = q.q8_user_kinds(T1217B, [])
        self.assertIn("quiet", [k for k, _ in ks])


if __name__ == "__main__":
    unittest.main(verbosity=2)
