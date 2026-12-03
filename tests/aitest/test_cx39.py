"""cx39: TK2 library with scene tags, rotation within a tier, and a last resort that always returns."""
import sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "api" / "aitest"))
import arc6_cx  # noqa: E402
import core  # noqa: E402


class Cx39(unittest.TestCase):
    def test_remote_excludes_physical_roles(self):
        flat = "妹とそれぞれの自宅からビデオ通話で食事した"
        seen = {arc6_cx.pick_tk2(flat, f"S{i}")[0]["id"] for i in range(40)}
        self.assertFalse(seen & {"cleanup_role", "shopping_role", "serve_role", "drink_role"})
        self.assertIn("call_start", seen)

    def test_rotation_spreads_and_is_stable(self):
        flat = "同僚と鍋"
        ids = [arc6_cx.pick_tk2(flat, f"TEST-{i}")[0]["id"] for i in range(60)]
        self.assertGreaterEqual(len(set(ids)), 4)
        self.assertEqual(arc6_cx.pick_tk2(flat, "TEST-7")[0], arc6_cx.pick_tk2(flat, "TEST-7")[0])
        self.assertEqual(arc6_cx.pick_tk2(flat, "TEST-7", mode="first")[0]["id"], "topic_host")

    def test_mentioned_and_decided_are_skipped(self):
        it, log = arc6_cx.pick_tk2("話題を切り替えるのは私の役。片付けは二人で。乾杯もする。取り分けは鍋奉行の彼。飲み物は各自。買い出しは済み", "K",
                                   decided="")
        self.assertNotIn(it["id"], {"topic_host", "cleanup_role", "toast_role", "serve_role", "drink_role", "shopping_role"})
        it2, _ = arc6_cx.pick_tk2("x", "K", decided="それから、食事中に話題を切り替える役はあなた一人が担当することに決めました。")
        self.assertNotEqual(it2["id"], "topic_host")

    def test_last_resort_always_returns(self):
        everything = " ".join(k for it in arc6_cx.TK2_LIBRARY for k in it["keys"])
        it, log = arc6_cx.pick_tk2(everything, "K")
        self.assertEqual((it["id"], log["tier"]), ("last", "last"))
        self.assertIn("ことに決めました", arc6_cx.tk2_head(it))

    def test_every_item_reads_as_a_decision(self):
        for it in arc6_cx.TK2_LIBRARY + [arc6_cx.TK2_LAST]:
            head = arc6_cx.tk2_head(it)
            self.assertTrue(head.startswith("それから、") and "ことに決めました。" in head and head.endswith("この前提で進めます。"), it["id"])
            self.assertLessEqual(len(it["title"] + "（AI が決定）"), 24, it["id"])
            self.assertNotRegex(it["plain"], r"[？?]|時に|お開き")

    def test_cx40_guards(self):
        solo = "準備も片付けも全部自分でやるつもりです"
        seen = {arc6_cx.pick_tk2(solo, f"S{i}")[0]["id"] for i in range(60)}
        self.assertFalse(seen & arc6_cx.SOLO_ROLE_IDS)
        stay = "妹が二泊するので翌朝もゆっくり"
        seen = {arc6_cx.pick_tk2(stay + "見送り以外", f"S{i}", mode="rotate")[0]["id"] for i in range(80)}
        self.assertNotIn("sendoff", seen)
        cook = "二人で一緒に作るのが楽しみ"
        seen = {arc6_cx.pick_tk2(cook, f"S{i}")[0]["id"] for i in range(80)}
        self.assertNotIn("cooking_role", seen)

    def test_tk3_avoid_knows_library(self):
        a = core.arc6_tk3_avoid(["それから、乾杯の音頭はあなたが取り、一言あいさつしてから食べ始めることに決めました。"])
        self.assertIn("乾杯", a)


if __name__ == "__main__":
    unittest.main()
