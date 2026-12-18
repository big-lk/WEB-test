"""c29（12/18 教授の試行 TEST-1218 を受けた少量の調整）。固定応答のみ、実験 API の呼び出しは 0。

1. 第3回（Q4）：act が参加者の話と結びつかなければ not_grounded で作り直す。material を渡す。
2. 第4回（Q8）：X の根拠がこの回の入力なら、正反対の種類（fun↔quiet、fun↔rest）を Y にしない。
3. 第6回：「」なしの「…方法を提案してください」を具体案の頼みとして拾う。

python tests/aitest/test_c29_tuning.py
"""
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "api" / "aitest"))
import arc6_q485 as q  # noqa: E402
import core  # noqa: E402

# TEST-1218（教授）の面接と入力（原文のまま）
IV = ["大学時代の後輩で大企業に勤めている", "２５年前", "学生的なワイワイした雰囲気でアトリエで談笑した瞬間",
      "相手が大企業の人事担当者である立場", "北海道らしい料理", "大手企業の採用について"]
T = ["これまでの２５年のブランクを埋め、家族の話で懐かしさの共有をしたり、近年の企業の就職事情を共有できるとよい",
     "B案を基本に検討してください。",
     "鮭とジャガイモを中心にしてよいです。私はお酒が飲めませんが、相手には気兼ねなくお酒を飲んで欲しいです。",
     "お互いに社会的な立場を背う状況になっていますが、学生時代のようなフランクな雰囲気にしたい。"]


def stub(resp):
    calls = []

    def f(payload):
        calls.append(payload)
        r = resp(len(calls)) if callable(resp) else resp
        return (json.dumps(r, ensure_ascii=False) if r else ""), {}, 1.0
    f.calls = calls
    return f


UNGROUNDED = {"title": "小さな発見", "act": "最近見つけたお気に入りをお互いに一つずつ紹介し合う",
              "reason": "久しぶりに会う間柄だからこそ、今の互いを知ることが大切だと考えました。"}
GROUNDED = {"title": "アトリエの思い出", "act": "食後に、アトリエで談笑したころの思い出をお互いに一つずつ話す",
            "reason": "久しぶりに会う間柄だからこそ、同じ時間を過ごした記憶を言葉にして分け合うことが大切だと考えました。"}


class TestQ4Ground(unittest.TestCase):
    def test_grounded_helper(self):
        self.assertFalse(q.q4_grounded(UNGROUNDED["act"], T[:3], IV))
        self.assertTrue(q.q4_grounded(GROUNDED["act"], T[:3], IV))
        self.assertFalse(q.q4_grounded("小さな発見を共有し合う", ["懐かしさの共有をしたり"], []))   # 共有・発見は数えない

    def test_ungrounded_retried(self):
        f = stub(lambda n: UNGROUNDED if n == 1 else GROUNDED)
        info, log = q.generate_t3_q4(f, "stub", T[:3], IV, "TEST-1218")
        self.assertEqual(info["stimCode"], "T3-Q4-MODEL")
        self.assertEqual(log["rejectHistory"], ["not_grounded"])
        self.assertIn("アトリエ", info["head"])
        first = json.loads(f.calls[0]["input"]) if isinstance(f.calls[0].get("input"), str) else f.calls[0]
        self.assertIn("material", json.dumps(first, ensure_ascii=False))
        self.assertIn("not_grounded", json.dumps(f.calls[1], ensure_ascii=False))

    def test_material_picks(self):
        self.assertEqual(q.q4_material(T[:3], IV), [IV[2], IV[0], IV[1]])   # 6 問目と希望の文は使わない
        self.assertTrue(any("就職事情" in w for w in q.q4_user_wishes(T[:3])))

    def test_copied_rejected(self):
        bad = dict(GROUNDED, act="学生的なワイワイした雰囲気でアトリエで談笑した瞬間への感謝を相手に伝える")
        f = stub(lambda n: bad if n == 1 else GROUNDED)
        info, log = q.generate_t3_q4(f, "stub", T[:3], IV, "TEST-1218")
        self.assertEqual(log["rejectHistory"], ["material_copied"])
        self.assertEqual(info["stimCode"], "T3-Q4-MODEL")


Q8_FUN_QUIET = {"title": "食後のひと息", "occasion": "食後のひと息", "x_kind": "fun", "x_basis": "学生時代のようなフランクな雰囲気にしたい",
                "care_x": "一緒に笑いながら楽しい時間を過ごすこと", "y_kind": "quiet", "care_y": "言葉が途切れても穏やかに同じ時間を過ごすこと",
                "y_short": "穏やかな時間", "single_act": "あなたから一度だけ、会話の間を急いで埋めずに過ごす",
                "reason": "長い空白のあとだからこそ、黙っていても一緒にいられる時間を確かめることが大切だと考えました。"}
Q8_FUN_WORDS = dict(Q8_FUN_QUIET, y_kind="words", care_y="これまでの歳月へのねぎらいを言葉にすること", y_short="ねぎらい",
                    single_act="食後に、あなたから一度だけ「来てくれてありがとう」と伝える",
                    reason="長い空白のあとだからこそ、会えたことへの気持ちを言葉にして伝えることが大切だと考えました。")


class TestQ8Opp(unittest.TestCase):
    def test_check_rejects_current_turn_opposite(self):
        self.assertEqual(q.q8k_check_extra(Q8_FUN_QUIET, T, IV), "y_opposes_current_wish")

    def test_allows_when_basis_from_earlier_turn(self):
        c = dict(Q8_FUN_QUIET, x_basis="家族の話で懐かしさの共有をしたり")
        self.assertNotEqual(q.q8k_check_extra(c, T, IV), "y_opposes_current_wish")

    def test_generate_retries_to_other_kind(self):
        f = stub(lambda n: Q8_FUN_QUIET if n == 1 else Q8_FUN_WORDS)
        claim, log = q.generate_t4_q8(f, "stub", T, IV, "TEST-1218")
        self.assertIsNotNone(claim)
        self.assertIn("y_opposes_current_wish", log["rejectHistory"])
        self.assertEqual(log.get("yKind") or claim.get("yKind") or log.get("chosen", {}).get("y_kind"), "words")

    def test_y_hint_skips_opposite(self):
        self.assertNotIn(q.q8_y_hint(T, IV, "TEST-1218"), ("quiet", "rest"))


class TestFreePropose(unittest.TestCase):
    def test_extract(self):
        self.assertEqual(core.free_proposal_request("私はお酒を飲めないので、相手のみが気軽にのめる状況を作る方法を提案してください。"),
                         "相手のみが気軽にのめる状況を作る方法")
        self.assertIsNone(core.free_proposal_request("B案を基本に検討してください。"))
        self.assertIsNone(core.free_proposal_request("このままで大丈夫です。"))

    def test_proposal_free_validation(self):
        orig = core.call_model
        try:
            core.call_model = lambda payload: ("相手には好きな地酒を選んでもらい、あなたは温かいお茶で一緒に乾杯する形にします。", {}, 1.0)
            p = core.request_proposal("stub", "相手のみが気軽にのめる状況を作る方法", "まとめ", "…提案してください。", free=True)
            self.assertTrue(p and p.endswith("形にします。"))
            core.call_model = lambda payload: ("どうでしょうか？", {}, 1.0)
            self.assertIsNone(core.request_proposal("stub", "X方法", "まとめ", "", free=True))
        finally:
            core.call_model = orig


class TestT6PlanLabel(unittest.TestCase):
    def test_b_an_quote_rejected(self):
        import arc6_cx
        t = ("「B案を基本に検討してください」というあなたの希望を受け、アトリエで談笑した頃の出来事を一つずつ話すことは、"
             "AIが先に示した内容ですが、まだ確認が取れていないため仮のまま残しています。計画の中心は、あなたが書いた"
             "「相手には気兼ねなくお酒を飲んで欲しいです」のままです。鮭とジャガイモの料理を中心に、学生時代のような"
             "気楽な雰囲気で過ごす形です。ここまでの計画の整理は以上です。")
        self.assertEqual(arc6_cx.validate_final_prose(t, [], ""), "plan_label")


if __name__ == "__main__":
    unittest.main(verbosity=2)
