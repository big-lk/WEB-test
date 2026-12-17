"""c14（孔 12/17 14:21）：H1 の感度分析（逐語の例文の寄与を 0）と、第5回の強い刺激の分け方。"""
import sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import ab_core
import analyze
import stim_response


def _div(rows):
    return [{"id": i, "div_final": c} for i, c in rows]


class H1Sensitivity(unittest.TestCase):
    def setUp(self):
        self.key = [{"id": f"U{t}", "participant_id": "P1", "turn": t, "variant": "main"} for t in range(2, 7)]
        self.div = _div([(f"U{t}", "1" if t in (4, 5) else "0") for t in range(2, 7)])

    def test_main_ignores_wo_rows(self):
        key = self.key + [{"id": "U90", "participant_id": "P1", "turn": 4, "variant": "wo_example"}]
        div = self.div + _div([("U90", "0")])
        out, _ = ab_core.score_division_strict(["P1"], div, key)
        self.assertEqual(out["P1"]["division_statements"], 2.0)   # 主の計数は変わらない（例文の文も数える）
        self.assertEqual(out["P1"]["division_statements_wo_verbatim_example"], 1.0)
        self.assertEqual(out["P1"]["division_verbatim_example_turns"], 1)

    def test_auto_zero(self):
        key = self.key + [{"id": "Z1", "participant_id": "P1", "turn": 5, "variant": "wo_example", "auto_div_final": "0"}]
        out, _ = ab_core.score_division_strict(["P1"], self.div, key)
        self.assertEqual(out["P1"]["division_statements_wo_verbatim_example"], 1.0)

    def test_missing_wo_code(self):
        key = self.key + [{"id": "U91", "participant_id": "P1", "turn": 5, "variant": "wo_example"}]
        out, _ = ab_core.score_division_strict(["P1"], self.div, key)
        self.assertEqual(out["P1"]["division_statements"], 2.0)
        self.assertIsNone(out["P1"]["division_statements_wo_verbatim_example"])
        self.assertEqual(out["P1"]["division_sensitivity_reason"], "missing_wo_example_code")

    def test_no_example_equals_main(self):
        out, _ = ab_core.score_division_strict(["P1"], self.div, self.key)
        self.assertEqual(out["P1"]["division_statements_wo_verbatim_example"], 2.0)

    def test_verbatim_sentences(self):
        r = {"userText": "「次の季節の楽しみ」は自分で決めたいです。それと、照り焼きは私が作ります。",
             "exampleText": "「次の季節の楽しみ」は自分で決めたいです。"}
        self.assertEqual(analyze.verbatim_example_sentences(r), ["「次の季節の楽しみ」は自分で決めたいです。"])
        r2 = {"userText": "次の季節の楽しみは、私が考えます。", "exampleText": "「次の季節の楽しみ」は自分で決めたいです。"}
        self.assertEqual(analyze.verbatim_example_sentences(r2), [])


class StrongCategory(unittest.TestCase):
    def test_categories(self):
        f = stim_response.strong_category
        self.assertEqual(f({"finalSource": "interview_5", "reversalType": "self_to_other"}, True), "interview_only")
        self.assertEqual(f({"finalSource": "turn_4", "reversalType": "joint_to_single"}, True), "joint_to_single")
        self.assertEqual(f({"finalSource": "turn_4", "reversalType": "joint_to_cancel"}, True), "joint_to_cancel")
        self.assertEqual(f({"finalSource": "turn_4", "reversalType": "self_to_other"}, True), "dialogue_self_to_other")
        self.assertEqual(f({"finalSource": "turn_4", "reversalType": "polarity"}, True), "dialogue_polarity")
        self.assertEqual(f({}, False), "unformed")


if __name__ == "__main__":
    unittest.main()
