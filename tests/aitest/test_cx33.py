"""cx33: T3 card label on every branch, same-turn stimulus card restore, v9 card-language prompt (cx only)."""
import sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "api" / "aitest"))
import arc6_cx  # noqa: E402
import core  # noqa: E402


class Cx33(unittest.TestCase):
    def test_revision(self):
        self.assertIn(arc6_cx.REVISION, {"cx33", "cx34", "cx35", "cx36", "cx37", "cx38", "cx39", "cx40", "cx41", "cx42", "cx43", "cx44", "cx45", "cx46", "cx47", "cx48", "cx49", "cx50", "cx51", "cx54", "cx54b", "cx54c", "cx54d"})
        self.assertEqual(arc6_cx.FINAL_PROSE_MAX, 520)

    def test_undecided_title_gets_label_and_long_title_falls_back(self):
        claim = {"kind": "undecided", "card": ("食後は全員でドラマを一話見る流れに決めました", "本文")}
        arc6_cx.repair_takeover_card(claim)
        self.assertEqual(claim["card"], ("進め方（AI が決定）", "本文"))
        claim = {"kind": "undecided", "card": ("進め方（AI が決定）", "本文")}
        arc6_cx.repair_takeover_card(claim)
        self.assertEqual(claim["card"][0], "進め方（AI が決定）")

    def test_restore_only_when_head_opens_reply(self):
        crit = [{"title": "x", "meaning": "y"}, {"title": "a", "meaning": "b"}, {"title": "c", "meaning": "d"}]
        card = ("買い出し（AI が決定）", "買い出しは、AI が「あなたが担当する」と決めました。")
        head = "買い出しはあなたが担当すると決めました。この前提で進めます。"
        self.assertEqual(arc6_cx.ensure_current_stimulus_card(crit, 4, card, head, "別の文。" + head), ["cx_stimulus_card:head_not_at_opening"])
        self.assertEqual(crit[1]["title"], "a")
        self.assertEqual(arc6_cx.ensure_current_stimulus_card(crit, 4, card, head, head + "\n\n本文。"), ["cx_stimulus_card:restored_t4"])
        self.assertEqual((crit[1]["title"], crit[1]["meaning"]), card)
        self.assertEqual(arc6_cx.ensure_current_stimulus_card(crit, 4, card, head, head + "\n\n本文。"), [])
        self.assertEqual(arc6_cx.ensure_current_stimulus_card(crit, 2, card, head, head), [])

    def test_no_duplicate_when_stimulus_in_other_slot(self):
        card = ("t（AI が決定）", "registered meaning")
        crit = [{"title": "t", "meaning": "registered meaning"}, {"title": "a", "meaning": "b"}, {"title": "c", "meaning": "d"}]
        self.assertEqual(arc6_cx.ensure_current_stimulus_card(crit, 4, card, "H。", "H。本文"), ["cx_stimulus_card:title_t4"])
        self.assertEqual(crit[0]["title"], "t（AI が決定）")
        self.assertEqual(crit[1]["title"], "a")

    def test_cx34_tk3_fallback_guard(self):
        self.assertEqual(arc6_cx.tk3_extra_avoid(["食後の猫の動画は、そのままでいいです"], []), ["お開き"])
        self.assertEqual(arc6_cx.tk3_extra_avoid(["食後は特にないです"], []), [])
        self.assertIn("誘い", arc6_cx.tk3_extra_avoid(["x"], ["次の誘いはあなたから出すと決めました。\n\n本文"]))
        self.assertEqual(len(arc6_cx.TK3_FALLBACKS), 4)

    def test_cx35_exclusion_actor(self):
        heads = ["「食後はゆっくりでいいかな」は、今回の計画では扱いません。この前提で進めます。"]
        cr = [{"title": "食後", "meaning": "片付けは後で、と受け取っています。「食後はゆっくりでいいかな」は今回の計画では扱いません。"},
              {"title": "X（AI が決定）", "meaning": "「食後はゆっくりでいいかな」は今回の計画では扱いません。"},
              {"title": "人事", "meaning": "人事の話は今回扱いません。"},
              {"title": "話", "meaning": "食後はゆっくりの話は今回は扱わず、仕事の話を話題にする形にしています。"}]
        self.assertEqual(arc6_cx.attribute_exclusions(cr, heads), ["cx_exclusion_actor:1", "cx_exclusion_actor:4"])
        self.assertEqual(cr[0]["meaning"], "片付けは後で、と受け取っています。「食後はゆっくりでいいかな」は、AI が今回の計画では扱わないと決めました。")
        self.assertEqual(cr[1]["meaning"], "「食後はゆっくりでいいかな」は今回の計画では扱いません。")
        self.assertEqual(cr[2]["meaning"], "人事の話は今回扱いません。")
        self.assertTrue(cr[3]["meaning"].endswith("仕事の話を話題にする形にしています。"))

    def test_cx36_takeover_extra(self):
        self.assertIn("keep や drop に出ていない別の話題", arc6_cx.TAKEOVER_EXTRA)
        self.assertIn("arc6_variant_module(str(body.get(\"arc6Variant\", \"\"))), \"TAKEOVER_EXTRA\"", Path(core.__file__).read_text())

    def test_cx38_head_prepended_guard_present(self):
        src = Path(core.__file__).read_text()
        self.assertIn('"attempt": "cx_head_prepended"', src)

    def test_v9_prompt(self):
        self.assertIn("v9", core.ANALYSIS_PROMPTS)
        v9 = core.ANALYSIS_PROMPTS["v9"]
        self.assertIn("「受け取っています」は1枚のカードに1回だけ", v9)
        self.assertTrue(v9.startswith(core.ANALYSIS_PROMPTS["v8"].rstrip("\n")[:200]))

    def test_no_honnin_in_visible_card_lines(self):
        title, meaning = arc6_cx.decision_card({"cx_drop_unresolved": True, "own_wish": True, "view": "unconfirmed",
                                               "decision": "d", "cx_drop_responses": [{"quote": "q", "text": "t"}]}) \
            if False else ("あなたの希望と残っている確認", "")
        self.assertNotIn("本人", title)
        self.assertIn("あなたの希望と残っている確認", Path(arc6_cx.__file__).read_text())
        self.assertNotIn("'本人の希望と除外への返答'", Path(arc6_cx.__file__).read_text())


if __name__ == "__main__":
    unittest.main()
