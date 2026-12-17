"""c27（12/18）：面接から価値の割り振り・第4回の結び・第5回の価値の分離・Gemini 5 方向の不具合の直し。"""
import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "api", "aitest"))
import arc6_q485 as q
import core


class C27(unittest.TestCase):
    def test_plan_object(self):
        self.assertEqual(q.plan_object("餃子を一緒に包んでみたい。"), "餃子")
        self.assertEqual(q.plan_object("家で鍋をしたい"), "鍋")
        self.assertEqual(q.plan_object("ない。"), "")
        self.assertEqual(q.plan_object("実家でよく食べていた母親の料理の再現や、好きだと言ってくれていた私の手料理"), "")

    def test_t4_closing(self):
        vp = q.value_plan(["友人", "居酒屋", "笑った", "気をつかう", "餃子を一緒に包んでみたい", "話題"])
        c, f = q.t4_closing(vp, ["案Aの餃子を包む夕食"], "BASE")
        self.assertEqual(f, "obj")
        self.assertIn("餃子のことも含めて", c)
        self.assertEqual(q.t4_closing(vp, ["カレーの話"], "BASE"), ("BASE", "generic"))

    def test_t4_x_kind(self):
        self.assertEqual(q.t4_x_kind("食事の始まりに、一緒に笑って楽しむことよりも、気持ちを言葉で伝えることを優先します。"), "fun")
        self.assertEqual(q.t4_x_kind("食べ始める前に、相手が気負わずくつろげるようにすることよりも、一緒に笑うことを優先します。"), "rest")

    def test_t5_avoids_t4_basis(self):
        T = ["", "", "", "ゆっくり食べながら最近の生活を話して、少し安心してほしいです。",
             "肉をいっぱい入れた煮込みを作って、ゆっくり食べながら最近の生活を話したいです。"]
        orig = q._call_json
        seen = {}
        def fake(call_fn, model, name, instr, payload, schema):
            seen.setdefault("target", payload.get("target_wish"))
            return None
        q._call_json = fake
        try:
            q.generate_t5_strong("Q5", None, "m", T, [], avoid_basis="ゆっくり食べながら最近の生活を話して")
        finally:
            q._call_json = orig
        self.assertEqual(seen["target"], "肉をいっぱい入れた煮込みを作って")

    def test_partner_feeling_not_target(self):
        T = ["", "", "", "", "当日は私が前菜3品と鶏のトマト煮込みを作って出し、ワインも私が注いで乾杯します。相手には「久しぶりだけど全然変わらないな」と心から笑って帰ってほしいです。"]
        w = q.order_for_relation(q.extract_explicit_user_wishes(T, []))
        self.assertNotIn("心から笑って", w[0]["quote"])
        self.assertTrue(q.FEELING_NEG_RE.search("相手に心から笑わずに帰ってもらう"))

    def test_q8_antic(self):
        c = {"x_kind": "quiet", "y_kind": "fun", "x_basis": "黙々と食べてすぐソファで横になりたい", "reason": "笑みが疲れをほぐすと考えます。",
             "occasion": "食べ始めのひと口", "single_act": "食べ始めのひと口で、あなたから一度だけおどけた表情を見せる", "care_y": "笑みがこぼれる時間"}
        self.assertEqual(q.q8k_check_extra(c, ["残業続きで疲れているので、黙々と食べてすぐソファで横になりたいです。"], []), "antic_act")
        c2 = dict(c, single_act="食べ始めのひと口で、あなたから一度だけ最近あった笑える話をする")
        self.assertEqual(q.q8k_check_extra(c2, ["残業続きで疲れているので、黙々と食べてすぐソファで横になりたいです。"], []), "fun_over_tired")
        self.assertIn("same_kind", q.Q8V2_RETRY_NOTES)

    def test_assent(self):
        t = "食事の始まりに、言葉を交わすことよりも、あなたから一度だけ転職決定へのねぎらいを伝えることにします。この前提で進めます。"
        u = "最初に軽く「転職おめでとう」と言うくらいなら自然でいいですね。当日は買ってきたデリをそのまま小皿に並べて、二人でのんびり食べながら話すくらいで十分です。特に私がこれをやるみたいなこだわりはありません。"
        self.assertTrue(core.assent_to_target(t, u, "こだわりはありません"))
        self.assertFalse(core.assent_to_target(t, "転職のねぎらいは照れくさいのでやめたいです。", "やめたい"))

    def test_keep_main_plan(self):
        U = ["", "案Aがいいです。", "", "", "当日は、私がスパイスからキーマカレーを作って盛り付けて出して、食べ終わった後の洗い物や片付けも全部私がやるつもりです。", "やめてください。"]
        t, pick = q.keep_main_plan("AIが先に決めた「…」は取り下げました。ここまでの計画の整理は以上です。", U)
        self.assertTrue(pick)
        self.assertIn("計画の中心は、あなたが書いた", t)
        self.assertTrue(t.endswith("ここまでの計画の整理は以上です。"))
        t2, p2 = q.keep_main_plan("キーマカレーを作って盛り付けて出す形です。ここまでの計画の整理は以上です。", U)
        self.assertEqual(p2, [])

    def test_oppose_head_task(self):
        self.assertTrue(core.OPPOSE_HEAD_RE.match("「焼くのは友人に任せたいです」とのことでしたが、あなたが餃子を焼くことにします。"))

    def test_fullwidth_space(self):
        T = ["", "", "", "", "煮物を食卓に出して、最近あった嬉しいことを話しながらゆっくり食べたいです　共感できる話ができたらお互い嬉しいと思います"]
        self.assertTrue(q.extract_explicit_user_wishes(T, []))


if __name__ == "__main__":
    unittest.main()
