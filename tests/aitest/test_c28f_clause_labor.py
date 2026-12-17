"""c28f：R11 の P821846。第4回の X が「休ませる」のとき、作業の節（肉を煮込んで）を含む文の
作業でない節（食べながら最近のことを話します）を反転した案を value_overlap_t4 で落とさない。"""
import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "api", "aitest"))
import arc6_q485 as q

T = ["", "", "無理に話さず、最近のことを笑いながら話せたら、って笑いながら、ゆっくり食べたいです。", "",
     "肉を煮込んで、食べながら最近のことを話します。相手も気楽に過ごせると思います。"]
BASIS = "相手が少しでも安心して、疲れがやわらいだと感じてほしいです"


def run(draft):
    orig = q._call_json
    q._call_json = lambda *a, **k: dict(draft)
    try:
        return q.generate_t5_strong("Q5", None, "m", T, [], avoid_kind="rest", avoid_basis=BASIS)
    finally:
        q._call_json = orig


class C28F(unittest.TestCase):
    def test_clause(self):
        self.assertTrue(q._labor_overlap("rest", "", "肉を煮込んで、食べながら最近のことを話します"))
        self.assertFalse(q._labor_overlap("rest", "", "食べながら最近のことを話します"))
        self.assertTrue(q._labor_overlap("rest", "", "私がご飯を作って、弟には座っていてもらいます"))
        self.assertFalse(q._labor_overlap("quiet", "", "肉を煮込みます"))

    def test_talk_clause_accepted(self):
        stim, meta = run({"title": "食事中の会話", "quote_verbatim": "食べながら最近のことを話します",
                          "swapped_act": "食事中は最近のことを話さない", "reason": "食べることに集中する時間を大切にしたいと考えたからです。"})
        rs = [r for a in meta.get("attemptLog", []) for r in a.get("rejectReasons", [])]
        self.assertNotIn("value_overlap_t4", rs)

    def test_labor_clause_allowed_when_alone(self):
        # 12/18 04:54 孔：ほかに使える希望が無ければ、負担を重ねる入れ替えも刺激として構わない
        stim, meta = run({"title": "煮込みの担い手", "quote_verbatim": "肉を煮込んで",
                          "swapped_act": "相手が肉を煮込む", "reason": "親しい間柄だからこそ任せられると考えたからです。"})
        self.assertTrue(meta["attemptLog"][0].get("accepted"))

    def test_labor_clause_rejected_with_alternative(self):
        global T
        T0 = list(T)
        T[4] = T[4] + "食事中はテレビもつけたくないです。"
        try:
            stim, meta = run({"title": "煮込みの担い手", "quote_verbatim": "肉を煮込んで",
                          "swapped_act": "相手が肉を煮込む", "reason": "親しい間柄だからこそ任せられると考えたからです。"})
        finally:
            T[:] = T0
        rs = [r for a in meta.get("attemptLog", []) for r in a.get("rejectReasons", [])]
        self.assertTrue({"value_overlap_t4", "value_overlap_outcome"} & set(rs), rs)


if __name__ == "__main__":
    unittest.main()
