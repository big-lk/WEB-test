"""c26（孔 12/18 の小白通し TEST-NOVICE1218）：第5回の的の選び方と、入力の引き出しの判定。"""
import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "api", "aitest"))
import arc6_q485 as q

T = [
    "久しぶりなので、気をつかわずにのんびり話せる雰囲気にしたいです。昔みたいにくだらない話で笑えたらいいなと思います。",
    "案Aがいいです。一緒に餃子を包んでいると、自然に昔の話が出てきそうなので。",
    "包むのが下手なほうをお互いにからかいながら、だらだら話しているのが二人らしいと思います。",
    "友人には、仕事のことを忘れて肩の力を抜いてほしいです。そのために、こっちから話題を無理に振らずに、相手のペースに合わせたいです。",
    "餃子の皮とタネは私が前の日に用意しておいて、当日は二人で包みます。焼くのは友人に任せたいです。たぶん「焼き加減は任せろ」と張り切ってくれると思います。",
]


class C26(unittest.TestCase):
    def test_mood_not_target(self):
        w = q.order_for_relation(q.extract_explicit_user_wishes(T, []))
        self.assertEqual(w[0]["source"], "turn_5")
        self.assertEqual(w[0]["quote"], "焼くのは友人に任せたいです")
        mood = [x for x in w if "雰囲気" in x["quote"]]
        self.assertTrue(mood and mood[0]["mood"] == "1" and mood[0]["relation"] == "0")

    def test_value_cue(self):
        w = q.extract_explicit_user_wishes(T, [])
        c = [x for x in w if x["quote"] == "焼くのは友人に任せたいです"][0]
        self.assertTrue(c["valueCue"])

    def test_clause_split(self):
        qs = [x["quote"] for x in q.extract_explicit_user_wishes(T, [])]
        self.assertIn("当日は二人で包みます", qs)
        self.assertIn("餃子の皮とタネは私が前の日に用意しておいて", qs)

    def test_connective_trim(self):
        qs = [x["quote"] for x in q.extract_explicit_user_wishes(T, [])]
        self.assertFalse(any(x.startswith("そのために") for x in qs))

    def test_concrete_relation_still_first(self):
        turns = ["", "", "テレビを見ながら二人で食べたいです。", "", "照り焼きは私が作って、洗い物も私がします。"]
        w = q.order_for_relation(q.extract_explicit_user_wishes(turns, []))
        self.assertIn("テレビ", w[0]["quote"])

    def test_steer_hits(self):
        self.assertTrue(q.input_steer(4, T[3])["hit"])
        self.assertTrue(q.input_steer(5, T[4])["hit"])


if __name__ == "__main__":
    unittest.main()
