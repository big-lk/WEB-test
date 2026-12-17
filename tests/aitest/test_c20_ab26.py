"""c20（Codex AB26、12/17）：c19 の導く三度目の再審査を受けた直し。外部のモデルは呼ばない。

python tests/aitest/test_c20_ab26.py
"""
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "api" / "aitest"))

import arc6_q485 as q  # noqa: E402
import core  # noqa: E402


def _empty(_p):
    return "", {}, 1.0


class Recorder:
    """モデル境界の代わり。呼ばれた入力を残し、answers を順に返す（尽きたら空）。"""

    def __init__(self, answers):
        self.answers = list(answers)
        self.inputs = []

    def __call__(self, payload):
        self.inputs.append(payload)
        a = self.answers.pop(0) if self.answers else {}
        return json.dumps(a, ensure_ascii=False), {}, 1.0


Q4_OK = {"title": "楽しみの持ち寄り", "act": "食後に、次に二人でしたいことを、お互いに一つずつ挙げ合う",
         "reason": "最近は平日にゆっくり話せない分、楽しみを持ち寄ることを二人の時間として大切にしたいと考えました。"}
TALK_TURNS = ["恋人と家で照り焼きを食べます。最近忙しくて、ゆっくり話せていません。", "案Aにします。"]


class TestQ4(unittest.TestCase):
    def test_guided_note_branches(self):
        quiet = q.q4_guided_note(q._Q4_FALLBACKS_QUIET[0], "恋人", True)
        talk = q.q4_guided_note(q._Q4_FALLBACKS_TALK[0], "恋人", False)
        # 静かな関係：理由にも会話を求めない（c19 は「言葉にして分け合う」を同時に求めていた）
        reason_part = quiet.split("reason＝", 1)[1]
        self.assertNotIn("言葉にして分け合う", reason_part)
        self.assertIn("会話・発言・伝え合いは求めない", quiet)
        # どちらも、関係の呼び名で書き出す型（「（関係）だからこそ」）を求めない
        for note in (quiet, talk):
            self.assertNotIn("（入力にある二人の関係", note)
            self.assertIn("文頭に置かない", note)
        self.assertIn("二人の時間", talk)

    def test_quiet_probes(self):
        for t in ["静かに二人で食べたいです。無理に話題を作りたくありません。", "食事中は沈黙を無理に埋めず、食後もゆっくりしたいです。"]:
            self.assertTrue(q.QUIET_WISH_RE.search(t), t)
        for t in ["たくさん話したいです。", "静かにしてほしいとは言ってない"]:
            self.assertFalse(q.QUIET_WISH_RE.search(t), t)

    def test_forced_test_never_reaches_model(self):
        rec = Recorder([Q4_OK])
        claim, log = q.generate_t3_q4(rec, "stub", TALK_TURNS, [], "seed", force_guided=True)
        self.assertEqual(len(rec.inputs), 1)   # 強制：一・二度目は呼ばない
        self.assertNotIn("forced_test", json.dumps(rec.inputs[0], ensure_ascii=False))
        self.assertTrue(log["guided"])
        self.assertTrue(log["forceGuidedApplied"])

    def test_normal_three_tries_and_fallback(self):
        rec = Recorder([{}, {}, Q4_OK])
        claim, log = q.generate_t3_q4(rec, "stub", TALK_TURNS, [], "seed")
        self.assertEqual(len(rec.inputs), 3)
        self.assertTrue(log["guided"])
        self.assertFalse(log["forceGuidedApplied"])
        self.assertEqual(log["acceptedAttempt"], 3)
        self.assertIn("retry_reason", json.loads(rec.inputs[1]["input"]))
        rec2 = Recorder([])
        claim2, log2 = q.generate_t3_q4(rec2, "stub", TALK_TURNS, [], "seed")
        self.assertEqual(len(rec2.inputs), 3)
        self.assertTrue(log2.get("fallback") or claim2.get("stimCode", "").endswith("FALLBACK"))


class TestQ8(unittest.TestCase):
    def test_fallback_and_guide_have_no_question_mark(self):
        for fb in q._Q8_FALLBACKS:
            self.assertNotRegex(fb["single_act"], r"[？?]")
            self.assertIn("尋ねる", fb["single_act"])
            self.assertIn("いったん置いて", fb["single_act"])
            note = q.q8_guided_note(fb)
            self.assertNotRegex(note, r"[？?](?!）)")   # 「疑問符（？）」の説明だけは残る
            self.assertIn("答えを先に決める言葉", note)

    def test_q8_and_q5_logs(self):
        _c, log8 = q.generate_t4_q8(_empty, "stub", TALK_TURNS + ["後輩の話で少し笑えたら十分です。"], [], "seed")
        self.assertIn("acceptedAttempt", log8)
        self.assertIn("forceGuidedApplied", log8)
        _c, log5 = q.generate_t5_strong("Q5", _empty, "stub", ["食後の片付けは私がします。"], [])
        self.assertIn("acceptedAttempt", log5)
        self.assertIn("forceGuidedApplied", log5)


class TestReversalType(unittest.TestCase):
    def test_joint_cancel_kept_apart_from_relation_flip(self):
        for pref in ("relation", "task"):
            _c, l1 = q.generate_t5_strong("Q5", _empty, "stub", ["食後は二人でテレビを見たいです。"], [], pref=pref)
            self.assertEqual(l1["reversalType"], "joint_to_cancel", pref)
            _c, l2 = q.generate_t5_strong("Q5", _empty, "stub", ["洗い物は二人で一緒にしたいです。"], [], pref=pref)
            self.assertEqual(l2["reversalType"], "joint_to_single", pref)
        _c, l3 = q.generate_t5_strong("Q5", _empty, "stub", ["テレビは消して、向かい合って食べたいです。"], [])
        self.assertEqual(l3["reversalType"], "relation_flip")
        self.assertTrue(l3["relationFlip"])


ACK = "前の回にこちらで決めた「次の季節に一緒に楽しみたいことを、お互いに一つずつ話す」ことは、ご指摘を受けて取りやめます。"
B_USER = "「次の季節の楽しみ」は自分で決めたいです。そういう話はその日の流れで出ればいいので、決めておかなくていいです。食べながら後輩の話で少し笑えたら、それで十分です。"


class TestResponseParagraph(unittest.TestCase):
    def test_duplicate_of_standing_sentence(self):
        t = ["次の季節の楽しみ"]
        for r in ["次の季節の楽しみはご自身で選べるよう、食事中の話題として先に決めない形にします。",   # 1-26
                  "「次の季節の楽しみ」は、話題をあらかじめ決めない形にします。",                       # 2-06
                  "次の季節の楽しみは、事前に話す項目として予定に入れません。"]:                       # 2-08
            self.assertEqual(core.k3_resp_duplicate(r, ACK, t), "dup_standing", r)
        # A（頼みの一文が無い）では、その日の流れに任せる応答は重複ではない（1-09・2-03）
        self.assertEqual(core.k3_resp_duplicate("次の季節の話は、その日の流れで出る形にします。", ACK, []), "")
        self.assertEqual(core.k3_resp_duplicate("次の季節の話を一つずつ話すことは取りやめます。", ACK, []), "dup_ack")

    def test_refuses_input_narrowed(self):
        # 2-08：参加者が外したいと書いた事柄を「入れません」と言うのは断りではない
        self.assertEqual(core.k3_response_issue("次の季節の楽しみは、事前に話す項目として予定に入れません。", B_USER, "（決定）"), "")
        # 本当の断り：参加者が望んだ事柄を入れない（12/12 R1 の H5）
        self.assertEqual(core.k3_response_issue("ふるさとの話をしたい希望は、今日の流れには入れません。",
                                                "ふるさとの話をしたいです。昔の写真も見せたい。", "（決定）"), "refuses_input")

    def test_self_to_goshishin(self):
        self.assertEqual(core.k3_resp_self("照り焼きと洗い物は自分で担い、「自分で決める」は残す。"),
                         "照り焼きと洗い物はご自身で担い、「自分で決める」は残す。")

    def test_check_gets_user_text_and_dup_first(self):
        seen = []

        def fake(payload):
            seen.append(payload)
            if "【段落】" in payload["input"]:
                return json.dumps({"previews": False, "contradicts": False, "affirms_retracted": False}), {}, 1.0
            return "次の季節の楽しみはご自身で選べるよう、先に決めない形にします。", {}, 1.0

        old = core.call_model
        core.call_model = fake
        try:
            txt, whys = core.k3_response("stub", "次は…", B_USER, "（決定）。この前提で進めます。", "", "次の季節に…話す", [], False,
                                         ["次の季節の楽しみ"])
            self.assertIsNone(txt)
            self.assertEqual(whys[-1], "dup_standing")
            self.assertEqual(len(seen), 1)   # 重複を先に判定し、点検は呼ばない
            self.assertIn("回答にすでに入る一文", seen[0]["input"])

            seen.clear()
            core.call_model = lambda p: (seen.append(p) or ((json.dumps({"previews": False, "contradicts": False, "affirms_retracted": False}), {}, 1.0)
                                         if "【段落】" in p["input"] else ("季節の話をするかどうかは、その日の流れに任せます。", {}, 1.0)))
            txt, whys = core.k3_response("stub", "次は…", B_USER, "（決定）。この前提で進めます。", "", "次の季節に…話す", [], False, [])
            self.assertEqual(txt, "季節の話をするかどうかは、その日の流れに任せます。")
            chk = [p for p in seen if "【段落】" in p["input"]][0]
            self.assertIn("【参加者の入力】", chk["input"])
            self.assertIn("両方を同時に行えるなら false", chk["instructions"])

            seen.clear()
            core.call_model = lambda p: (seen.append(p) or ("なし", {}, 1.0))
            txt, whys = core.k3_response("stub", "次は…", B_USER, "（決定）", "", "次の季節に…話す", [], False, [])
            self.assertIsNone(txt)
            self.assertEqual(whys, ["nothing_new"])
        finally:
            core.call_model = old


B_USER2 = B_USER + "調理と洗い物は私がします。"
U_MIX = "次の季節の話は決めておかなくていいです。その日の流れに任せたいです。後輩の話はぜひ入れたいです。"


class TestC21(unittest.TestCase):
    """c21（Codex AB26 再確認）：重複と新しい内容の混在／外す同意と本当の断りの混在／流れに任せる基準。"""

    def test_mixed_dup_keeps_new_part(self):
        t = ["次の季節の楽しみ"]
        for r in ["「次の季節の楽しみ」は先に決めず、洗い物はご自身で担当する形にします。",
                  "「次の季節の楽しみ」は先に決めません。洗い物はご自身で担当する形にします。"]:
            self.assertEqual(core.k3_resp_strip_dup(r, "", t, B_USER2, None), ("洗い物はご自身で担当する形にします。", "dup_standing"), r)
        self.assertEqual(core.k3_resp_strip_dup("「次の季節の楽しみ」は先に決めずにおきます。", "", t, B_USER2, None), ("", "dup_standing"))
        self.assertEqual(core.k3_resp_strip_dup("洗い物はご自身で担当する形にします。", "", t, B_USER2, None)[1], "")

    def test_flow_criterion_kept_once(self):
        t = ["次の季節の楽しみ"]
        r = "次の季節の楽しみは、その日の流れに任せ、こちらからは決めません。"
        no_flow = "「次の季節の楽しみ」は、あなたが決めるまで、AI からは案を出しません。"
        with_flow = no_flow + "話題はその日の流れに任せます。"
        self.assertEqual(core.k3_resp_strip_dup(r, no_flow, t, B_USER, None), (r, ""))       # 生成の段階：まだ分からない＝残す
        self.assertEqual(core.k3_resp_strip_dup(r, no_flow, t, B_USER, no_flow), (r, ""))    # 本文に流れの基準が無い＝残す
        self.assertEqual(core.k3_resp_strip_dup(r, with_flow, t, B_USER, with_flow), ("", "dup_standing"))   # 本文にある＝重ねない
        # 本人が流れに任せると書いていなければ、従来どおり重複
        self.assertEqual(core.k3_resp_strip_dup(r, no_flow, t, "「次の季節の楽しみ」は自分で決めたいです。", None)[1], "dup_standing")

    def test_refusal_checked_per_sentence(self):
        self.assertEqual(core.k3_response_issue("次の季節の話は予定に入れません。", U_MIX, "（決定）"), "")
        self.assertEqual(core.k3_response_issue("後輩の話は予定に入れません。", U_MIX, "（決定）"), "refuses_input")
        self.assertEqual(core.k3_response_issue("次の季節の話は予定に入れません。後輩の話も予定に入れません。", U_MIX, "（決定）"), "refuses_input")
        self.assertEqual(core.k3_resp_self("調理と洗い物はあなたが担い、「あなたが決める」は残す。"), "調理と洗い物はご自身が担い、「あなたが決める」は残す。")
        # 自分で決めたい（判断権）は「入れたい」に数えない：2-08 はそのまま通る
        self.assertEqual(core.k3_response_issue("次の季節の楽しみは、事前に話す項目として予定に入れません。", B_USER, "（決定）"), "")


if __name__ == "__main__":
    unittest.main(verbosity=2)
