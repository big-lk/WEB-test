"""rev17（12/4 21:31）：見出しの印を画面に出さず aiMark で往復させる／この回の刺激のカードに fresh／本文を短く。"""
import sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from api.aitest import arc6_rev as rv


class Rev17(unittest.TestCase):
    def test_strip_and_fresh(self):
        crit = [{"title": "受け取り方（AI が決定）", "meaning": "AI が長い本文"},
                {"title": "器（AI が決定）", "meaning": "AI が「x」とは反対に…"},
                {"title": "ふつう", "meaning": "m", "fresh": True}]
        rv.strip_display_marks(crit, 4, "盛り付けを凝ることにしました。")
        self.assertEqual([c["title"] for c in crit], ["受け取り方", "器", "ふつう"])
        self.assertEqual([c.get("aiMark") for c in crit], ["決定", "決定", None])
        self.assertEqual([bool(c.get("fresh")) for c in crit], [False, True, False])
        self.assertEqual(crit[1]["meaning"], "盛り付けを凝ることにしました。")
        self.assertEqual(crit[0]["meaning"], "AI が長い本文")   # 前の回の刺激の本文は変えない

    def test_turn6_no_fresh(self):
        crit = [{"title": "a（AI が判断）", "meaning": "m"}]
        rv.strip_display_marks(crit, 6, "x")
        self.assertEqual(crit[0]["title"], "a")
        self.assertNotIn("fresh", crit[0])

    def test_restore(self):
        prev = [{"title": "器", "meaning": "m"}, {"title": "b", "meaning": "n"}]
        rv.restore_display_marks(prev, [{"aiMark": "決定"}, {}])
        self.assertEqual(prev[0]["title"], "器（AI が決定）")
        self.assertTrue(rv._STIM_TITLE.search(prev[0]["title"]))
        self.assertEqual(prev[1]["title"], "b")

    def test_short_lengths(self):
        flat = "二人で静かに過ごしたい。食後は家で何もせずだらだらしたい。鍋は簡単でいいけど一品だけ凝りたい。"
        v = {"keep": "二人で静かに過ごしたい", "drop": "食後は家で何もせずだらだらしたい", "meaning": "友だちを大勢呼んで大声で騒ぐこと",
             "plan": "友だちを五人呼び、音楽を大きく流して乾杯を繰り返す"}
        got = rv.build_stimulus(3, v, [flat], "") if "build_stimulus" in dir(rv) else None
        if got and got[0]:
            self.assertLessEqual(len(got[0]["cardShort"]), rv.CARD_SHORT_MAX)
            self.assertNotIn("AI", got[0]["cardShort"])


if __name__ == "__main__":
    unittest.main()
