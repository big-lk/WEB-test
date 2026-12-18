"""c30：ab-q485 の応変参考庫（api/aitest/q485_playbook.py）と事例集（tools/aitest_analysis/q485_casebook.json）がそろっているか。
API は使わない。事例を足したら、ここが通ることを確かめる。

python tests/aitest/test_q485_playbook.py
"""
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "api" / "aitest"))
import arc6_q485 as q  # noqa: E402
import q485_playbook as pb  # noqa: E402

CB = json.loads((ROOT / "tools" / "aitest_analysis" / "q485_casebook.json").read_text(encoding="utf-8"))


class TestPlaybook(unittest.TestCase):
    def test_every_situation_has_a_case(self):
        used = set()
        for c in CB["cases"]:
            for ids in (c.get("expect", {}).get("situations") or {}).values():
                used |= set(ids)
        missing = [s["id"] for s in pb.SITUATIONS if s["id"] not in used]
        self.assertEqual(missing, [], "目録の状況には事例を一つ以上")

    def test_cases_detected(self):   # 調整に使った事例だけ（保留の事例の一致は q485_score.py の結果として報告する）
        bad = []
        for c in [x for x in CB["cases"] if x.get("set", "tune") == "tune"]:
            for t in (3, 4, 5):
                got = [s["id"] for s in pb.situations_for(t, c["turns"][:t], c["interview"])]
                want = c["expect"]["situations"][str(t)]
                if [w for w in want if w not in got] or (not want and got):
                    bad.append((c["id"], t, want, got))
        self.assertEqual(bad, [])

    def test_cases_diverse(self):
        self.assertGreaterEqual(len(CB["cases"]), 12)
        self.assertGreaterEqual(len([c for c in CB["cases"] if c.get("set") == "holdout"]), 8)
        prof = [c for c in CB["cases"] if "TEST-1218" in c["source"]]
        self.assertEqual(len(prof), 1, "教授の試行は事例の一つ")

    def test_attach_only_known_calls(self):
        ins, obj, ids = pb.attach("stim_q4_light", "X", {"user_turns": CB["cases"][0]["turns"][:3], "interview": CB["cases"][0]["interview"]})
        self.assertTrue(ids)
        self.assertIn("situations", obj)
        self.assertIn("【situations について】", ins)
        ins2, obj2, ids2 = pb.attach("other_call", "X", {"user_turns": ["a"]})
        self.assertEqual((ins2, ids2), ("X", []))
        self.assertNotIn("situations", obj2)

    def test_max_three(self):
        for c in CB["cases"]:
            for t in (3, 4, 5):
                self.assertLessEqual(len(pb.situations_for(t, c["turns"][:t], c["interview"])), pb.MAX_SITUATIONS)

    def test_no_case_specific_examples_in_rules(self):
        # 教授の試行の固有の言葉を、指示文の例に使っていない（一人に合わせない）
        for w in ("アトリエ", "学生時代", "２５年"):
            self.assertNotIn(w, q.Q4_INSTRUCTIONS)
            self.assertNotIn(w, q.Q8K_INSTRUCTIONS)
        for s in pb.SITUATIONS:
            for w in ("アトリエ", "２５年"):
                self.assertNotIn(w, s["note"])

    def test_generate_logs_situations(self):
        c = CB["cases"][0]

        def fake(payload):
            body = json.loads(payload["input"])
            self.assertIn("situations", body)
            return json.dumps({"title": "部室の思い出", "act": "食後に、学生時代の部室で笑った出来事をお互いに一つずつ話す",
                               "reason": "長い時間を経た二人だからこそ、同じ記憶を持ち寄ることが大切だと考えました。"}, ensure_ascii=False), {}, 1.0
        info, log = q.generate_t3_q4(fake, "stub", c["turns"][:3], c["interview"], "TEST-CB01")
        self.assertIn("T3-past-bond", log["situations"])


class TestCasebookFixes(unittest.TestCase):
    """事例集の実モデルの確かめ（CB1・CB2）で見つけた型。"""

    def test_cooking_verbs_extracted(self):   # CB05・CB02・CB11
        for t in ("唐揚げは私が揚げます。", "肉は私が煮ます。", "私がハンバーグをこねます。"):
            self.assertTrue(q.extract_explicit_user_wishes([t], [], avoid_quotes=[]), t)

    def test_quiet_all_topic_no_ahead_hint(self):   # CB03
        c = [x for x in CB["cases"] if x["id"].startswith("CB03")][0]
        self.assertNotEqual(q.q8_y_hint(c["turns"][:4], c["interview"], "TEST-CB03"), "ahead")

    def test_event_phrase_not_copy(self):   # CB11：出来事の句（10〜13 字）は写しにしない
        self.assertFalse(q.q4_copied("締切明けに甘いものを食べたときのことをお互いに話す", ["締切明けに二人で甘いものを食べたとき"]))

    def test_mood_actor_swap_rejected(self):   # CB08
        c = [x for x in CB["cases"] if x["id"].startswith("CB08")][0]

        def fake(payload):
            return json.dumps({"title": "過ごし方", "target_wish": "ゆったりした時間にしたいです", "quote_verbatim": "ゆったりした時間にしたいです",
                               "swapped_act": "相手がゆったりした時間を過ごす", "relation_act": "相手がゆったりした時間を過ごす",
                               "reason": "親しい間柄だからこそ、相手に任せることも大切だと考えました。"}, ensure_ascii=False), {}, 1.0
        claim, log = q.generate_t5_strong("Q5", fake, "stub", c["turns"], c["interview"])
        hist = sum((a.get("rejectReasons") or [] for a in log.get("attemptLog", [])), [])
        self.assertIn("mood_actor_swap", hist)


if __name__ == "__main__":
    unittest.main(verbosity=2)
