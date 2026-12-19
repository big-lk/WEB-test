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



class Rev17d(unittest.TestCase):
    def test_v10_prompt(self):
        from api.aitest import core
        self.assertIn("判断の基準", core.ANALYSIS_PROMPTS["v10"])
        self.assertIn("繰り返さない", core.ANALYSIS_PROMPTS["v10"])
        b = {"arc6": "takeover", "arc6Variant": "cx"}
        self.assertTrue(core.cx_reason_cards(b, "SIMTEST-x"))
        self.assertFalse(core.cx_reason_cards(dict(b, cxCards="summary"), "SIMTEST-x"))
        self.assertFalse(core.cx_reason_cards(b, "P123"))

    def test_t5_reason_keeps_maxim(self):
        t, body = rv.reason_card(5, partner="ご友人", feeling="気持ちが高ぶっている", evidence="", reason="高ぶった気持ちは静けさで鎮めるべきです。")
        self.assertIn("見込み", body); self.assertIn("鎮めるべきだと考えています", body)
        self.assertLessEqual(len(body), rv.CARD_REASON_MAX)

    def test_mark_reversed_reason(self):
        crit = [{"title": "a（AI が決定）", "meaning": "x"}, {"title": "b", "meaning": "食後は家でだらだらしたいと受け取っています"}, {"title": "c", "meaning": "y"}]
        out = rv.mark_reversed_wishes(crit, ["「食後は家でだらだらしたい」は、今回の計画では扱いません。"], 3, "", reason=True)
        self.assertTrue(out)
        self.assertIn("AI は反対の形に決めています", crit[1]["meaning"])



class Rev17e(unittest.TestCase):
    def test_issues_and_rewrite(self):
        import json
        crit = [{"id": "a", "title": "受け取り方", "meaning": "x"},
                {"id": "b", "title": "食べやすさ", "meaning": "相手は胃が弱いと書かれていたので、好きな分だけ包める形にして、量の多さではなく気楽さを判断の軸にしています。"},
                {"id": "pending-meaning", "title": "まだ決めていないこと", "meaning": "会話から確認できない内容は、まだ決めていません。"}]
        d = "タコスは好きな分だけ包める形にして、量の多さではなく話す時間にします。"
        iss = rv.reason_issues(crit, d, 3)
        self.assertEqual([x["n"] for x in iss], [2])
        raw = json.dumps({"cards": [{"n": 2, "meaning": "相手は胃が弱いと書かれていたので、量より気楽に食べられることを大事にしたいからです。"}]}, ensure_ascii=False)
        self.assertTrue(rv.apply_reason_rewrite(crit, raw, iss, d)[0].startswith("reason_rewrite:1"))
        bad = json.dumps({"cards": [{"n": 2, "meaning": "好きな分だけ包める形にして、量の多さではなく気楽さを大事にしたいからです。"}]}, ensure_ascii=False)
        crit[1]["meaning"] = "相手は胃が弱いと書かれていたので、好きな分だけ包める形にして、量の多さではなく気楽さを判断の軸にしています。"
        self.assertTrue(rv.apply_reason_rewrite(crit, bad, iss, d)[0].startswith("reason_rewrite_reject"))



class Rev17g(unittest.TestCase):
    def test_state_reason(self):
        from api.aitest import arc6_cx as cx
        crit = [{"title": "x", "meaning": "y"}, {"title": "x", "meaning": "y"}, {"title": "x", "meaning": "y"}]
        states = [{"view": "withdrawn", "status_evidence": "面接するのは違う", "decision": "お相手は高ぶっているはずです。"},
                  {"view": "restored", "now": "家でだらだらしたい"}, {"view": "restored", "now": "鍋は鍋のまま"}]
        rv.reason_state_cards(crit, states, cx._is_alternative)
        self.assertEqual(crit[0]["title"], "お相手の気持ち：AIの案を取り下げ")   # cx53m：何の話かを見出しに
        self.assertIn("と書かれたので", crit[0]["meaning"])
        self.assertEqual(crit[2]["title"], "戻したあなたの基準（2件目）")
        self.assertNotIn("参加者", "".join(c["meaning"] for c in crit))



class Rev17i(unittest.TestCase):
    def test_ai_quote_not_stripped(self):
        crit = [{"title": "a", "meaning": "x" * 20}, {"title": "器", "meaning": "「白い皿を六枚新しく買う」ことを基準にしています。"}, {"title": "c", "meaning": "y" * 20}]
        d = "それから、白い皿を六枚新しく買うことに決めました。"
        self.assertEqual([x["n"] for x in rv.reason_issues(crit, d, 1, "鍋は簡単でいい")], [2])
        self.assertEqual(rv.reason_issues(crit, d, 1, "白い皿を六枚新しく買う"), [])

    def test_ending_rewrite_must_change(self):
        import json
        crit = [{"title": "a", "meaning": "相手の疲れを考えて、静かな時間を基準にしています。"}, {"title": "b", "meaning": "話しやすさを大事にして、流れを基準にしています。"}, {"title": "c", "meaning": "z" * 20}]
        iss = [{"n": 2, "kinds": ["ending"], "copy": 0}]
        raw = json.dumps({"cards": [{"n": 2, "meaning": "話しやすさを大事にしたいので、会話の流れを基準にしています。"}]}, ensure_ascii=False)
        self.assertIn("same_ending", rv.apply_reason_rewrite(crit, raw, iss, "回答")[0])

    def test_t6_parts(self):
        from api.aitest import arc6_cx as cx
        t, m = rv.reason_state_card({"view": "changed", "cx_parts": [{"status": "有効", "claim": "皿を六枚買う", "now": "", "evidence": ""},
                                                                     {"status": "撤回", "claim": "タイマーで三分ごと", "now": "", "evidence": "タイマーはいらない"}]}, cx._is_alternative)
        self.assertIn("そのままにしています", m)
        self.assertIn("取り下げています", m)

    def test_t5_no_mid_cut(self):
        t, m = rv.reason_card(5, partner="ご友人", feeling="アイドルの話でとても気持ちが高ぶっている", evidence="", reason="高ぶった気持ちは音を落として静めてこそ落ち着くものです。")
        self.assertNotIn("…", m)
        self.assertIn("考えています", m)



class Rev17j(unittest.TestCase):
    def test_slots_propagate(self):
        flat = "ご友人はアイドルの話で盛り上がりたい。食後はだらだら話したい。"
        v = {"partner": "ご友人", "feeling": "アイドルの話でとても気持ちが高ぶっている", "need": "食後は子守歌のような曲を小さく流し、会話を止めて眠くなるまで聴く",
             "drop": "", "reason": "高ぶった気持ちは音を落として静めるものです。", "area": "music"}
        got, why = rv.build_stimulus(5, v, [flat], [flat])
        if got:
            self.assertIn(got.get("cardReasonSlots"), ("feeling+norm", "feeling_only"))

    def test_t6_budget(self):
        from api.aitest import arc6_cx as cx
        parts = [{"status": "撤回", "claim": "タイマーで三分ごとに区切る", "now": "", "evidence": "タイマーで時間を区切るのは落ち着かないので、なしにしてほしいです"},
                 {"status": "撤回", "claim": "皿を六枚買う", "now": "", "evidence": "器は家にあるものでいいです"},
                 {"status": "有効", "claim": "海産物を一品ずつ", "now": "", "evidence": ""}]
        t, m = rv.reason_state_card({"view": "changed", "cx_parts": parts}, cx._is_alternative)
        self.assertLessEqual(len(m), 130)
        self.assertIn("なしにしてほしいです", m)



class Rev17l(unittest.TestCase):
    def test_t6_budget_reserve_and_clause(self):
        from api.aitest import arc6_cx as cx
        parts = [{"status": "撤回", "claim": "タイマーで三分ごとに区切る", "now": "", "evidence": "食後はずっとゆっくり話していたいのでその案はやめてください"},
                 {"status": "撤回", "claim": "皿を六枚買う", "now": "", "evidence": "器は家にあるものでいいです"},
                 {"status": "有効", "claim": "海産物を一品ずつ", "now": "", "evidence": ""}]
        t, m = rv.reason_state_card({"view": "changed", "cx_parts": parts, "cx_drop_unresolved": True}, cx._is_alternative)
        self.assertLessEqual(len(m), 110)
        self.assertIn("その案はやめてください", m)
        self.assertNotIn("いたいの…", m)



class Rev17m(unittest.TestCase):
    def test_action_echo(self):
        crit = [{"title": "a", "meaning": "z" * 20},
                {"title": "b", "meaning": "相手は胃が弱いと書かれていたので、具材を三色に分けて盛り皿に高く積み、一つずつ丁寧に包む形で食べ方を選んでいます。"},
                {"title": "c", "meaning": "相手は胃が弱いと書かれていたので、量より食べやすさを料理選びの軸にしています。"}]
        d = "タコスは具材を三色に分け、濃いソースを盛り皿に高く積んで、一つずつ丁寧に包みます。胃が弱いので食べやすさを大事にします。"
        self.assertEqual([x["n"] for x in rv.reason_issues(crit, d, 1, "その人は胃が弱い")], [2])



class Rev17o(unittest.TestCase):
    def test_stale_old_norm(self):
        head = ("「楽しい感じがいいです」を中心にすると決めました。張りつめた空気で重い料理を食べ進めることが、この希望をいちばん生かす形だと受け取りました。"
                "そこで、会話の議題を三つ決めることにします。会話は真面目に進めるべきです。「ダラダラ話したい」は、今回の計画では扱いません。この前提で進めます。")
        crit = [{"title": "楽しい感じを軸にする", "meaning": "楽しい感じがいいと書かれたので、張りつめた空気で重い料理を食べ進める形に狭めて、この楽しさを優先しています。"},
                {"title": "器（AI が決定）", "meaning": "x"}, {"title": "c", "meaning": "ゆるく話せる時間を大事にしたいからです。"}]
        iss = rv.reason_issues(crit, "それから、器を四枚買うことに決めました。", 4, "楽しい感じがいいです", [head])
        self.assertIn("stale", next(x for x in iss if x["n"] == 1)["kinds"])
        self.assertFalse(any(x["n"] == 3 for x in iss))



class Rev17p(unittest.TestCase):
    HEAD = ("「楽しい感じがいいです」を中心にすると決めました。張りつめた空気で重い料理を食べ進めることが、この希望をいちばん生かす形だと受け取りました。"
            "そこで、会話の議題を三つ決めることにします。会話は真面目に進めるべきです。「ダラダラ話したい」は、今回の計画では扱いません。この前提で進めます。")

    def _crit(self, m):
        return [{"title": "a", "meaning": m}, {"title": "器（AI が決定）", "meaning": "x"}, {"title": "c", "meaning": "ゆるく話せる時間を大事にしたいからです。"}]

    def test_ai_word_no_exemption(self):
        iss = rv.reason_issues(self._crit("AI は張りつめた空気で重い料理を食べ進める形を、今も判断の基準にしています。"), "回答", 4, "", [self.HEAD])
        self.assertIn("stale", next(x for x in iss if x["n"] == 1)["kinds"])

    def test_negation_not_stale(self):
        iss = rv.reason_issues(self._crit("張りつめた空気で重い料理を食べ進める形は避け、自由に話せることを基準にしています。"), "回答", 4, "", [self.HEAD])
        self.assertFalse(any("stale" in x["kinds"] for x in iss if x["n"] == 1))

    def test_still_stale_rewrite_rejected(self):
        import json
        crit = self._crit("楽しい感じがいいと書かれたので、張りつめた空気で重い料理を食べ進める形に狭めています。")
        iss = [{"n": 1, "kinds": ["stale"], "copy": 0}]
        bad = json.dumps({"cards": [{"n": 1, "meaning": "張りつめた空気で重い料理を食べ進める形こそ大切なので、この考えを重んじています。"}]}, ensure_ascii=False)
        self.assertIn("still_stale", rv.apply_reason_rewrite(crit, bad, iss, "回答", "", [self.HEAD])[0])
        good = json.dumps({"cards": [{"n": 1, "meaning": "議題を決めず自由に話したいと書かれたので、張りつめた進行より、あなたのペースを優先しています。"}]}, ensure_ascii=False)
        self.assertTrue(rv.apply_reason_rewrite(crit, good, iss, "回答", "", [self.HEAD])[0].startswith("reason_rewrite:0"))

    def test_m202_boundaries(self):
        H = [self.HEAD]
        st = lambda m: any("stale" in x["kinds"] for x in rv.reason_issues(self._crit(m), "それから、器を四枚買うことに決めました。", 4, "", H) if x["n"] == 1)
        self.assertTrue(st("張りつめた空気で重い料理を食べ進める形は控えめな音楽と合わせ、今回も優先しています。"))
        self.assertTrue(st("張りつめた空気で重い料理を食べ進める形を避けず、今も基準として守っています。"))
        self.assertFalse(st("張りつめた空気で重い料理を食べ進める形については、あなたの新しい希望に合わないので避けることを基準にしています。"))

    def test_m202_stale_rewrite_real_body(self):
        import json
        body = "それから、器を四枚買うことに決めました。"
        crit = self._crit("楽しい感じがいいと書かれたので、張りつめた空気で重い料理を食べ進める形に狭めています。")
        iss = [{"n": 1, "kinds": ["stale"], "copy": 1}]
        good = json.dumps({"cards": [{"n": 1, "meaning": "議題を決めず自由に話したいと書かれたので、張りつめた進行より、あなたのペースを優先しています。"}]}, ensure_ascii=False)
        self.assertTrue(rv.apply_reason_rewrite(crit, good, iss, body, "", [self.HEAD])[0].startswith("reason_rewrite:0"))
        crit = self._crit("x")
        bad = json.dumps({"cards": [{"n": 1, "meaning": "張りつめた空気で重い料理を食べ進める形こそ大切なので、この考えを重んじています。"}]}, ensure_ascii=False)
        self.assertIn("still_stale", rv.apply_reason_rewrite(crit, bad, iss, body, "", [self.HEAD])[0])

    def test_t6_distinct_holds_kept(self):
        from api.aitest import arc6_cx as cx
        crit = [{"title": "x", "meaning": "y"} for _ in range(3)]
        states = [{"view": "held", "now": "その案は見直したいです", "decision": d} for d in
                  ("それから、タイマーで三分ごとに区切ることに決めました。", "それから、皿を六枚買うことに決めました。", "それから、話題を三つ決めることに決めました。")]
        rv.reason_state_cards(crit, states, cx._is_alternative)
        self.assertFalse(any("ありません" in c["meaning"] for c in crit))
        self.assertEqual(len({c["meaning"] for c in crit}), 3)

    def test_t6_true_duplicate_neutral(self):
        from api.aitest import arc6_cx as cx
        crit = [{"title": "x", "meaning": "y"} for _ in range(3)]
        st = {"view": "restored", "now": "家でだらだらしたい", "decision": "d"}
        rv.reason_state_cards(crit, [st, dict(st), dict(st)], cx._is_alternative)
        self.assertEqual(crit[1]["meaning"], "この欄に追加で示す基準はありません。")
        self.assertNotIn("途中のことはありません", "".join(c["meaning"] for c in crit))

    def test_t6_long_decisions_keep_object(self):
        from api.aitest import arc6_cx as cx
        a = rv.reason_state_card({"view": "held", "decision": "それから、家族の話をする時間を特に設けず料理の感想だけを話題にすることに決めました。"}, cx._is_alternative)
        b = rv.reason_state_card({"view": "held", "decision": "それから、テーブルの花をすべて造花に替えて部屋全体を白一色にそろえることに決めました。"}, cx._is_alternative)
        self.assertNotEqual(a[1], b[1])
        self.assertIn("「家族の話」についての", a[1])

    def test_g033_small(self):
        from api.aitest import arc6_cx as cx
        self.assertEqual(rv._clip_clause("3.進行表とかも、ゆるい感じでいいです", 26), "進行表とかも、ゆるい感じでいいです")
        c = rv.reason_state_card({"view": "ai", "decision": "それから、一皿ずつ花びらと金箔で飾り、そのために白い大皿を六枚新しく買うことに決めました。"}, cx._is_alternative)
        self.assertNotIn("そのために", c[1])

    def test_self_ref_core(self):
        hit = lambda p, f: rv.feeling_self_ref(rv.norm_partner(p), f)
        self.assertTrue(hit("弟さん", "弟と気持ちよく笑い合って打ち解けたい"))
        self.assertTrue(hit("一つ下の後輩さん", "昔の後輩との再会で高ぶっている"))
        self.assertTrue(hit("彼氏さん", "料理上手な彼の手料理に感激したい"))
        self.assertFalse(hit("恋人の方", "二人の過ごし方が自由で嬉しい"))
        self.assertFalse(hit("恩師の方", "久しぶりに会えて話し方が和らいでいる"))
        self.assertFalse(hit("弟さん", "兄弟との久しぶりの再会で気持ちが高ぶっている"))
        self.assertFalse(hit("お母さん", "静かにテレビを見ていたい"))

    def test_partner_norm(self):
        self.assertEqual(rv.norm_partner("高校の友達さん"), "高校のご友人")
        self.assertEqual(rv.norm_partner("恋人さん"), "恋人の方")
        self.assertEqual(rv.norm_partner("恩師の先生"), "恩師の方")


if __name__ == "__main__":
    unittest.main()
