"""c14（Codex 12/17 14:07 AB08/AB10）：本文の座標が欠けたカードを本文（PANEL）に数えず、その区間を欠測にする。"""
import sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from eyetools.aoi import GROUP, LayoutTimeline, hit

FULL = {"CARD_1": (1383, 160, 515, 199), "TEXT_1": (1400, 200, 300, 80), "BTN_1": (1700, 170, 180, 170),
        "CARD_2": (1383, 369, 515, 199), "TEXT_2": (1400, 400, 300, 80)}


class TextRect(unittest.TestCase):
    def test_full_blank_vs_text(self):
        self.assertEqual(GROUP[hit(1670, 345, FULL, require_text=True)], "PANEL_BLANK")
        self.assertEqual(GROUP[hit(1450, 230, FULL, require_text=True)], "PANEL")

    def test_missing_text1_not_panel(self):
        lay = {k: v for k, v in FULL.items() if k != "TEXT_1"}
        a = hit(1670, 345, lay, require_text=True)
        self.assertEqual(GROUP[a], "PANEL_MISSING")
        self.assertEqual(GROUP[hit(1450, 230, lay, require_text=True)], "PANEL_MISSING")
        # 旧い版（TEXT を記録しない）では従来どおりカード＝本文
        self.assertEqual(GROUP[hit(1450, 230, lay, require_text=False)], "PANEL")

    def test_timeline_status(self):
        no_text = {k: v for k, v in FULL.items() if not k.startswith("TEXT_")}
        tl = LayoutTimeline([0.0, 5.0], [FULL, {k: v for k, v in FULL.items() if k != "TEXT_2"}], True, text_aware=True)
        self.assertEqual(tl.panel_text_status(1.0, 4.0), "ok")
        self.assertEqual(tl.panel_text_status(1.0, 6.0), "missing_text_rect")   # 区間内の配置の変化も見る
        tl2 = LayoutTimeline([0.0], [no_text], True, text_aware=True)
        self.assertFalse(tl2.has_valid_panel_rects(1.0))   # カードの外枠だけでは有効な本文の配置にしない
        self.assertEqual(tl2.panel_text_status(1.0, 2.0), "missing_text_rect")
        tl3 = LayoutTimeline([0.0], [no_text], True, text_aware=False)
        self.assertTrue(tl3.has_valid_panel_rects(1.0))
        self.assertEqual(tl3.panel_text_status(1.0, 2.0), "ok")


if __name__ == "__main__":
    unittest.main()
