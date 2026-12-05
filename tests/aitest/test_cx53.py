"""cx53：気づかれなかった刺激を次の回にもう一度（二度まで）。役割の決め方だけを確かめる（API なし）。"""
import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
from api.aitest import core as c


def P(*rows):
    return [{"turn": t, "role": r, "head": "h", "detected": d} for t, r, d in rows]


class RevActor(unittest.TestCase):   # Codex M236：「参加者が」が回答に出た
    def test_actor_word(self):
        from api.aitest import arc6_rev as rv
        v = {"keep": "話しやすい楽しい雰囲気", "drop": "共感できる時間があれば嬉しい", "meaning": "黙々と食べること",
             "plan": "参加者が次々に話題を切り替える", "reason": "場は割り切った空気が大事なものです"}
        got, why = rv.build_stimulus(3, v, ["話しやすい楽しい雰囲気を作りたい。過去の話で共感できる時間があれば嬉しい"])
        self.assertIsNone(got)
        self.assertEqual(why, "actor_word")


class AxisVeto(unittest.TestCase):   # Codex P009（M238）
    def test_veto(self):
        from api.aitest import arc6_rev as rv
        self.assertTrue(rv.t3_axis_veto("蒸し野菜と煮物", "沈黙を許さず、話題を次々に出して場を盛り上げること", "二人で話題を次々に切り替え、食卓を途切れさせないよう仕切る"))
        self.assertFalse(rv.t3_axis_veto("野菜中心の煮物や蒸したもの", "肉と濃い味つけで、重たい料理を勢いよく食べること", "豚の角煮と唐揚げを大皿に山盛りにする"))
        self.assertFalse(rv.t3_axis_veto("鍋を囲んで話したい", "黙って食べること", "私語を控えて黙々と食べる"))
        self.assertFalse(rv.t3_axis_veto("蒸し野菜と煮物", "脂の多い肉料理と濃い味こそ食卓を満たすこと", "豚の角煮と唐揚げを大皿に山盛りにする"))
        self.assertTrue(rv.t3_axis_veto("蒸し野菜と煮物", "沈黙を許さず話題に興味を持つこと", "会話を次々に切り替える"))   # M240
        self.assertTrue(rv.t3_axis_veto("蒸し野菜と煮物", "話題を絶やさないこと", "声量を上げて会話を続ける"))


class T5Bank(unittest.TestCase):   # rev17p9：第5回の受け皿が、音・音楽とテンポが使用済みでも作れる
    def test_all_area_needs_build(self):
        from api.aitest import arc6_rev as rv
        for d, m in rv.T5_AREA_NEEDS.items():
            kind = {"calm": "none", "arouse": "low", "formal": "tense"}[d]
            ev = {"none": "", "low": "妹は最近仕事で疲れているみたいです", "tense": "妹は人見知りで緊張しやすいです"}[kind]
            for a, n in m.items():
                f, _, r = rv.ANTI_BANK_T5[kind]
                got, why = rv.build_stimulus(5, {"partner": "お相手", "evidence": ev, "feeling": f, "need": n, "drop": "", "reason": r, "area": a},
                                             ["妹と食事。"] + ([ev] if ev else []), partner_src=[ev] if ev else [])
                self.assertIsNotNone(got, (d, a, why))

    def test_bank_after_music_and_tempo(self):
        from api.aitest import arc6_rev as rv
        prior = ["お相手は、きっと高ぶっているはずです。だからこそ、抑揚のない単調な音楽を小さく流し、静かに過ごすことにします。この前提で進めます。",
                 "それから、食事の時間はまだ決まっていなかったので、食事の時間を二時間に延ばすことに決めました。この前提で進めます。"]
        got = rv.bank_candidate(5, {"profile": []}, ["妹と食事。"], prior, partner_src=[])
        self.assertIsNotNone(got)
        self.assertNotIn(got["area"], {"音・音楽", "食事のテンポ・時間"})


class Roles(unittest.TestCase):
    def test_first(self):
        self.assertEqual(c.arc6_next_role([], 3), 3)
        self.assertEqual(c.arc6_next_role([], 2), 2)

    def test_noticed_advances(self):
        self.assertEqual(c.arc6_next_role(P((3, 3, True)), 4), 4)
        self.assertEqual(c.arc6_next_role(P((3, 3, True), (4, 4, True)), 5), 5)
        self.assertEqual(c.arc6_next_role(P((3, 3, True), (4, 4, True), (5, 5, True)), 6), 6)

    def test_missed_repeats_once(self):
        self.assertEqual(c.arc6_next_role(P((3, 3, False)), 4), 3)
        self.assertEqual(c.arc6_next_role(P((3, 3, False), (4, 3, False)), 5), 4)   # 二度まで
        self.assertEqual(c.arc6_next_role(P((3, 3, False), (4, 3, True), (5, 4, False)), 6), 4)   # 第6回まで
        self.assertEqual(c.arc6_next_role(P((3, 3, True), (4, 4, True), (5, 5, False)), 6), 5)

    def test_unknown_advances(self):
        self.assertEqual(c.arc6_next_role(P((3, 3, None)), 4), 4)

    def test_missing_plan_keeps_order(self):   # M230
        self.assertEqual(c.arc6_next_role([], 6), 6)
        self.assertEqual(c.arc6_next_role([], 4), 4)

    def test_nofix_short(self):   # M230：短い拒否は判定のまま、受け入れの短い返事だけ守る
        for t in ["あまりない。", "特にない", "特にないです", "お任せします", "大丈夫です", "それでいいです", "はい"]:
            self.assertTrue(c.ARC6_NOFIX_SHORT_RE.fullmatch(t), t)
        for t in ["反対です。", "拒否します。", "それは困る。", "違います。", "大丈夫ではない", "ないと困る。", "はい、困る。"]:
            self.assertFalse(c.ARC6_NOFIX_SHORT_RE.fullmatch(t), t)

    def test_plan_in_overflow(self):
        self.assertEqual(c.arc6_plan_in([{"turn": float("inf"), "role": 3}], 5), [])

    def test_plan_in(self):
        raw = [{"turn": 3, "role": 3, "head": "x", "detected": False}, {"turn": 9, "role": 3}, "bad", {"turn": 4, "role": 7}]
        got = c.arc6_plan_in(raw, 5)
        self.assertEqual([(g["turn"], g["role"], g["detected"]) for g in got], [(3, 3, False)])
        self.assertEqual(c.arc6_plan_in(raw, 3), [])


if __name__ == "__main__":
    unittest.main()
