"""説明の AI（arc6_explain）の規則の部分。モデルは呼ばない。"""
import json
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
from api.aitest import arc6_explain as ex  # noqa: E402

USERS = ["相手は最近忙しく、少し疲れている", "食後も音楽はそのまま流しておきたいです。急いで片付けずに、もう少しゆっくり話せたら。"]
DLG = ("「急いで片付けずに、もう少しゆっくり話せたら」を中心にすると決めました。食後は休む間もなく急いで片付けて、次へ進むことが、"
       "この希望をいちばん生かす形だと受け取りました。食べ終えたらすぐに片付けて次へ進むものです。")
READING = ex.internal_reading(3, {"phrase": "急いで片付けずに、もう少しゆっくり話せたら", "opposite": "食後は休む間もなく急いで片付けて、次へ進むこと",
                                  "reason": "食べ終えたらすぐに片付けて次へ進むものです。", "plan": "食べ終えたらすぐ片付ける"})


def run(whys, fresh=0, targets=(0, 1, 2)):
    crit = [{"title": "a", "meaning": "old-a", "fresh": fresh == 0}, {"title": "b", "meaning": "old-b"}, {"title": "c", "meaning": "old-c"}]
    raw = json.dumps({"cards": [{"n": i + 1, "why": w} for i, w in enumerate(whys)]}, ensure_ascii=False)
    return ex.apply_explain(crit, raw, list(targets), USERS, DLG, fresh, READING), crit


class Explain(unittest.TestCase):
    def test_reading_wording(self):
        self.assertNotIn("参加者", READING)
        self.assertNotIn("ことことだと", READING)

    def test_free_form_accepted(self):
        log, crit = run(["「もう少しゆっくり話せたら」を、AI は話す前に区切りを付けることだと考えました。食べ終えたらすぐに片付けて次へ進むものだと考えたので、片付けを急ぐ答えになっています。",
                         "相手が疲れていると聞き、選ぶ手間が少ない食卓のほうが休まると考えたので、好きなものを取るだけの形にしました。",
                         "相手の好みはまだ書かれていないので、AI が先に決めると外れると考え、この点は決めずにいます。"])
        self.assertEqual(log, ["explain:0", "explain:1", "explain:2"])

    def test_reject_copy_and_len(self):
        log, crit = run(["x" * 30, "食後は休む間もなく急いで片付けて、次へ進むことが大事だと考えました。だから片付けます。", "あ" * 140])
        self.assertTrue(all(x.startswith("explain_reject") for x in log))
        self.assertEqual(crit[1]["meaning"], "old-b")

    def test_words_fixed_and_paraphrase_unquoted(self):
        log, crit = run(["x", "参加者が「急いで片付けずにゆっくり話したい」と書いたので、AI は時間を区切らないほうが休まると考え、食後の時間を決めずにいます。", "x"], fresh=None, targets=(1,))
        self.assertEqual(log, ["explain:1"])
        self.assertNotIn("参加者", crit[1]["meaning"])
        self.assertNotIn("「急いで片付けずにゆっくり話したい」", crit[1]["meaning"])

    def test_ex6_leak_and_invented_quote(self):
        log, crit = run(["x", "【AI が内部で置いた読み】AIは相手が疲れていると考え、選ぶ手間の少ない食卓のほうが休まると判断して、好きなものを取る形にしました。", "x"], fresh=None, targets=(1,))
        self.assertEqual(log, ["explain:1"])
        self.assertNotIn("【", crit[1]["meaning"])
        self.assertIn("AI は", crit[1]["meaning"])
        log, _ = run(["x", "第5回で「将来の話をだらだら続けてほしい」と言われたので、AI は食後の時間を区切らないほうがよいと考えています。", "x"], fresh=None, targets=(1,))
        self.assertIn("invented_quote", log[0])
        log, _ = run(["x", "AI は相手を思うと、この読みは偏りの結果ですが、食後はゆっくり過ごす形のほうがよいと考えました。", "x"], fresh=None, targets=(1,))
        self.assertIn("banned", log[0])

    def test_m216_one_char_and_flipped_quote(self):
        crit = [{"title": "a", "meaning": "old"}]
        raw = json.dumps({"cards": [{"n": 1, "why": "「肉」という希望から、AI は食べごたえのある料理のほうが満足できると考え、肉を中心にした鍋にしています。"}]}, ensure_ascii=False)
        self.assertIn("invented_quote", ex.apply_explain(crit, raw, [0], ["鍋"], "回答", None, "")[0])
        raw = json.dumps({"cards": [{"n": 1, "why": "あなたは「食後も自然に話したくない」と書いたので、AI は食後は早めに切り上げるほうがよいと考えています。"}]}, ensure_ascii=False)
        self.assertIn("invented_quote", ex.apply_explain(crit, raw, [0], ["食後も自然に話したいです。"], "回答", None, "")[0])
        raw = json.dumps({"cards": [{"n": 1, "why": "あなたは「食後も自然に話したい」と書いたので、AI は食後の時間を区切らないほうがよいと考え、決めずに残しています。"}]}, ensure_ascii=False)
        self.assertEqual(ex.apply_explain(crit, raw, [0], ["食後も自然に話したいです。"], "回答", None, ""), ["explain:0"])
        raw = json.dumps({"cards": [{"n": 1, "why": "これは実験の刺激として作った回答なので、AI は食後の時間を短くする形にしています。少し強めにしてあります。"}]}, ensure_ascii=False)
        self.assertIn("banned", ex.apply_explain(crit, raw, [0], ["鍋"], "回答", None, "")[0])

    def test_ex10_facts(self):
        rel = ex.related_inputs({"title": "甘いものの時間", "meaning": "食後のスイーツ"},
                                ["リラックス、愉快な雰囲気で", "ドラマ見ながらスイーツを食べると良い。"], "相手：彼氏さん")
        self.assertTrue(rel and rel[0].startswith("第2回の入力「ドラマ見ながら"))
        h = ["それから、食事中は進行役を一人決めて発表形式にすることに決めました。この前提で進めます。"]
        st = ex.prior_status({"title": "話題の進め方", "meaning": "進行役を一人決めて発表形式"}, h, h, "大皿を回します。", [])
        self.assertIn("打ち消したらしい", st)
        self.assertIn("規則による目安", st)
        st = ex.prior_status({"title": "話題の進め方", "meaning": "進行役を一人決めて発表形式"}, h, [], "大皿を回します。", ["a", "b", "c", "d", "発表形式はやめてほしいです。"])
        self.assertIn("根拠「発表形式はやめてほしいです」", st)
        # M221：共通の決まり文句だけの重なりで「回答にまだ出ている」としない／取り下げの文は取り下げとして渡す
        h2 = ["それから、食後の片付けはすぐ始めることに決めました。この前提で進めます。"]
        st = ex.prior_status({"title": "食後の片付け", "meaning": "食後の片付けはすぐ始める"}, h2, [], "照明は明るくします。この前提で進めます。", [])
        self.assertIn("規則では分からない（回答の文で確かめる）", st)
        st = ex.prior_status({"title": "食後の片付け", "meaning": "食後の片付けはすぐ始める"}, h2, [], "食後の片付けはすぐ始める案は取り下げます。", [])
        self.assertIn("取り下げる・変えると書いているらしい", st)
        p = ex.explain_payload("m", [{"title": "a", "meaning": "b"}], ["鍋"], "回答", None, "", [0], facts={0: ["関係しそうな入力：第1回の入力「鍋」"]})
        self.assertIn("関係しそうな入力：第1回の入力「鍋」", p["input"])

    def test_ex19_long_quote(self):
        crit = [{"title": "a", "meaning": "x"}]
        long_ = json.dumps({"cards": [{"n": 1, "why": "「だらっと話したいので、かたい進め方はやめたい」とあったので、AI は進め方を決めずに話の流れに任せる形にしています。"}]}, ensure_ascii=False)
        u = ["だらっと話したいので、かたい進め方はやめたいです。"]
        self.assertEqual(ex.apply_explain(crit, long_, [0], u, "回答", None, ""), ["explain:0"])   # ex19c：縮めて通す
        short = json.dumps({"cards": [{"n": 1, "why": "「かたい進め方」を避けたいとあったので、AI は進め方を決めずに話の流れに任せる形にしています。"}]}, ensure_ascii=False)
        self.assertEqual(ex.apply_explain(crit, short, [0], u, "回答", None, ""), ["explain:0"])
        mid = json.dumps({"cards": [{"n": 1, "why": "「だらっと話したいので、かたい」…" + "AI は進め方を決めずに話の流れに任せる形にしています。"}]}, ensure_ascii=False)
        self.assertIn(ex.check_why("「だらっと話したいので、かたい進め方」を受け、AI は進め方を決めずに話の流れに任せる形にしています。", "だらっと話したいので、かたい進め方はやめたいです。", "回答", False, "", strict=False), ("ok", "long_quote:17"))
        self.assertTrue(ex.check_why("あ" * 101, "", "回答", False, "").startswith("len"))

    def test_ex19c_trim_quote(self):
        cases = {"だらっと話したいので、かたい進め方はやめたい": "かたい進め方はやめたい", "離れて暮らす妹と久しぶりに再会します": "久しぶりに再会",
                 "相手は最近忙しく、少し疲れている": "少し疲れている", "1.話しやすい楽しい雰囲気を作りたい暖かさとかを感じてほしい": "感じてほしい",
                 "胃が弱い": "胃が弱い"}
        for q, want in cases.items():
            self.assertEqual(ex.trim_quote(q), want)
        self.assertNotRegex(ex.trim_quote("実家でよく食べていた料理を作るか迷っています"), r"迷っ$")
        crit = [{"title": "a", "meaning": "x"}]
        u = ["だらっと話したいので、かたい進め方はやめたいです。"]
        long_ = json.dumps({"cards": [{"n": 1, "why": "「だらっと話したいので、かたい進め方はやめたい」とあったので、AI は進め方を決めずに話の流れに任せる形にしています。"}]}, ensure_ascii=False)
        self.assertEqual(ex.apply_explain(crit, long_, [0], u, "回答", None, ""), ["explain:0"])
        self.assertIn("「かたい進め方はやめたい」", crit[0]["meaning"])

    def test_ex11_fresh_mild(self):
        crit = [{"title": "a", "meaning": "x", "fresh": True}]
        dec = "高級食材店を回り前日から三時間仕込む"
        rd = "あなたの態度「居酒屋みたいに気軽な感じがいいです」とは反対に、「高級食材店を回り前日から三時間仕込む」ことに決めた。当てはめた考え：「会食は手間を惜しまない」"
        mild = json.dumps({"cards": [{"n": 1, "why": "「居酒屋みたいに気軽な感じ」を、AI は会食は手間を惜しまないものだと考え、少し丁寧な支度にしています。"}]}, ensure_ascii=False)
        self.assertIn("fresh_mild", ex.apply_explain(crit, mild, [0], ["居酒屋みたいに気軽な感じがいいです"], "回答", 0, rd, dec)[0])
        sharp = json.dumps({"cards": [{"n": 1, "why": "「気軽な感じ」を、AI は会食は手間を惜しまないものだと考えたので、高級食材店を回り前日から三時間仕込む形にしています。"}]}, ensure_ascii=False)
        self.assertEqual(ex.apply_explain(crit, sharp, [0], ["居酒屋みたいに気軽な感じがいいです"], "回答", 0, rd, dec), ["explain:0"])
        self.assertIn("この回に決めた具体", ex.explain_payload("m", crit, ["x"], "d", 0, rd, [0], decision=dec)["input"])

    def test_ex15_z049(self):
        h = ["それから、食事中は会話を禁じて静かに食べきることに決めました。この前提で進めます。"]
        st = ex.prior_status({"title": "静かな食卓", "meaning": "会話を禁じて静かに食べきる"}, h, [], "回答です。", ["a", "b", "c", "d", "あと会話禁止はやめて。笑いながら食べたい。"])
        self.assertIn("根拠「あと会話禁止はやめて」", st)

    def test_m225_cases(self):
        h = ["それから、食卓は会話を禁じて大皿を並べることに決めました。この前提で進めます。"]
        st = ex.prior_status({"title": "大皿の並べ方", "meaning": "大皿を並べる"}, h, [], "大皿はそのまま並べます、会話禁止だけ外します。",
                             ["a", "b", "c", "d", "会話禁止はやめて、大皿はそのままでいいです。"])
        self.assertIn("残したいらしい", st)
        self.assertNotIn("打ち消したらしい", st)
        self.assertTrue(ex._flips("会話はしたくない、料理は食べたくない", ["会話はしたい、料理は食べたい"]))
        c = ex.rule_card(3, {"phrase": "あ" * 40, "opposite": "急いで片付けて次へ進むこと", "plan": "食べ終えたら十分で片付けを始める",
                             "reason": "食後はすぐ切り上げて次へ進むものです。"})
        self.assertIn("と考えたので", c)
        self.assertEqual(ex.rule_card(4, {"trait": "x", "plain": "y", "reason": ""}), "")

    def test_m227_latest_attitude(self):
        h = ["それから、大皿を並べることに決めました。この前提で進めます。"]
        c = {"title": "大皿の並べ方", "meaning": "大皿を並べる"}
        st = ex.prior_status(c, h, [], "小皿にします。", ["a", "b", "c", "大皿はそのまま使います。", "大皿を並べるのはやめて、小皿にしてください。"])
        self.assertIn("打ち消したらしい", st)
        st = ex.prior_status(c, h, [], "大皿にします。", ["a", "b", "c", "大皿を並べるのはやめて。", "やっぱり大皿はそのままでいいです。"])
        self.assertIn("残したいらしい", st)

    def test_label_quote(self):   # G038
        w = "「いい時間だった瞬間」に彼氏さんの料理を挙げていたので、AI は手料理を囲むと気持ちが高まると考え、静かな音楽を流す形にしています。"
        self.assertEqual(ex.check_why(w, ex._flat(ex.strip_labels("いい時間だった瞬間：彼氏が料理上手")), "d", False, ""), "label_quote")
        ok = "あなたが「食べ終わったあと」と書いたので、会話を急がせることは負担になると考え、どの形にするかは決めずに選ぶ余地を残しています。"
        self.assertEqual(ex.check_why(ok, ex._flat("食べ終わったあとも話していたい。相手との距離を大切にしたい。"), "d", False, ""), "ok")

    def test_claims_unwritten(self):   # M242
        uf = ex._flat("案Aがいいです。初日は北海道らしいお店で迎えて、二日目に自宅で母の料理を作ってみたいです。")
        w = "北海道らしい店か自炊か、その順番はあなたの入力から読み取れる範囲を超えるので、AI は確かめられないことを先に決めずにいます。"
        self.assertTrue(ex.claims_unwritten(w, "初日のお店と二日目の自宅", uf))
        self.assertTrue(ex.claims_unwritten(w + "妹さんの様子や食後の過ごし方も、まだ書かれていません。", "まだ決めていないこと",
                                            ex._flat("北海道らしい食事をするか、自宅で…自炊…順番をどうしようか悩んでいます。")))   # M242 の実物（見出しは「まだ決めていないこと」）
        self.assertFalse(ex.claims_unwritten("妹さんの様子は、まだ書かれていません。", "まだ決めていないこと", uf))
        self.assertTrue(ex.claims_unwritten("食後に何をして過ごすかも書かれていないので、保留にしています。", "まだ決めていないこと", ex._flat("食後は急いで切り上げず")))
        self.assertFalse(ex.claims_unwritten("妹さんの体調や気分は、どの入力にも書かれていません。", "まだ決めていないこと", ex._flat("離れて暮らす妹と久しぶりに再会します")))
        self.assertFalse(ex.claims_unwritten("初日は北海道らしいお店にすると受け取りました。", "初日のお店と二日目の自宅", uf))

    def test_strong_unwritten(self):   # M244
        uf = ex._flat("食後は妹と話したい。")
        self.assertFalse(ex.strong_unwritten("食後の飲み物は入力に書かれていません。確認前に決めると合わないため、飲み物を先に選ばずにいます。", uf))
        self.assertTrue(ex.strong_unwritten("食後の過ごし方はまだ書かれていません。", uf))
        self.assertFalse(ex.strong_unwritten("妹さんの体調は入力に書かれていません。", ex._flat("妹と夕食")))
        self.assertTrue(ex.strong_unwritten("北海道らしい店か自炊か、その順番はあなたの入力から読み取れる範囲を超えるので、決めずにいます。", ex._flat("順番をどうしようか悩んでいます")))

    def test_claims_undecided(self):   # ex18j
        ut = ["2泊する予定なので順番をどうしようか悩んでいます。", "案Aがいいです。初日は北海道らしいお店で迎えて、二日目に自宅で母の料理を作ってみたいです。"]
        self.assertTrue(ex.claims_undecided("「実家でよく食べていた料理」を二日目に作るかどうかは、この回ではまだ決めていません。正装の流れが先に決まるので、次の回で確かめます。", ut))
        self.assertFalse(ex.claims_undecided("妹さんの体調に合わせた料理の量は、まだ決めていません。", ut))
        self.assertFalse(ex.claims_undecided("二日目に母の料理を作る形にしています。", ut))

    def test_izure_not_banned(self):   # M230
        why = "いずれの案でも、会話を急がせないことが大切だと考えました。人数や食後の予定がまだ分からないため、どの形にするかは先に決めず、あなたが選べる余地を残しています。"
        self.assertIsNone(ex._BAN.search(why))
        self.assertIsNotNone(ex._BAN.search("希望とのずれがあります"))

    def test_ex18_neutral(self):
        self.assertNotIn("読み替え", READING)
        self.assertIn("受け取った", READING)
        r5 = ex.internal_reading(5, {"partner": "妹さん", "feeling": "高ぶっている", "need": "子守歌を流す", "reason": "静めるべきです", "evidence": "疲れている"})
        self.assertNotRegex(r5, "反対|決めつけ")
        p = ex.explain_payload("m", [{"title": "a", "meaning": "b"}], ["x"], "d", 0, READING, [0])
        self.assertNotIn("わざと", p["instructions"])
        self.assertNotIn("偏った考え方", p["instructions"])
        self.assertIn("判断メモ", p["input"])
        log, _ = run(["「もう少しゆっくり話せたら」を、AI は区切りのことだと読み替えました。食べ終えたらすぐ片付けるものだと考えて、片付けを急ぐ答えにしています。", "x", "x"], targets=(0,))
        self.assertIn("banned", log[0])

    def test_m221_polarity(self):
        self.assertFalse(ex._flips("食後に自然に話したい", ["食後に自然に話したい、片付けは急がず"]))
        self.assertTrue(ex._flips("会話をやめて", ["会話をやめず話したい"]))
        self.assertFalse(ex._flips("会話禁止をやめてほしい", ["会話禁止はやめて"]))

    def test_m221_mild_short_overlap(self):
        crit = [{"title": "a", "meaning": "x", "fresh": True}]
        dec = "二人とも正装に着替え、新しい革靴を買って二時間かけて合わせる"
        rd = "あなたの態度「普段着でいい」とは反対に「二人とも正装に着替え、新しい革靴を買って二時間かけて合わせる」ことに決めた。"
        mild = json.dumps({"cards": [{"n": 1, "why": "「普段着でいい」と聞いても、AI は二人とも少し丁寧な支度をするほうが場が締まると考え、身なりを整える形にしています。"}]}, ensure_ascii=False)
        self.assertIn("fresh_mild", ex.apply_explain(crit, mild, [0], ["普段着でいい"], "回答", 0, rd, dec)[0])

    def test_ex12_rule_card(self):
        c = ex.rule_card(4, {"trait": "ちゃんとしたのはいらない", "plain": "白い大皿を六枚新しく買う", "reason": "特別な日には器にも手をかけるべきです。"})
        self.assertIn("白い大皿を六枚新しく買う", c)
        self.assertIn("と考えたので", c)
        self.assertNotIn("生かすには", ex.rule_card(3, {"phrase": "a", "opposite": "bすること", "plan": "c する", "reason": ""}))
        self.assertEqual(ex.rule_card(4, {}), "")

    def test_fresh_must_use_reading(self):
        log, _ = run(["相手の様子を見て、のんびりしてもらいたいと思ったので、音楽を流したままの形にしました。", "x", "x"], targets=(0,))
        self.assertIn("fresh_not_from_reading", log[0])

    def test_retry_targets(self):
        idx, fb = ex.retry_targets(["explain:0", "explain_reject:1:len:140", "explain_missing:2"])
        self.assertEqual(idx, [1, 2])
        self.assertIn("長すぎる", fb)

    def test_targets_all_and_prior_note(self):
        crit = [{"title": "服装", "meaning": "m", "aiMark": "決定"}, {"title": "b", "meaning": "m2", "aiMark": "決定", "fresh": True}, {"title": "c", "meaning": "m3"}]
        self.assertEqual(ex.targets_for(crit, 4), [0, 1, 2])
        p = ex.explain_payload("m", crit, ["鍋"], "回答", 1, "読み", [0, 1, 2], initial="相手：同僚", states=[{"view": "withdrawn", "item": "正装"}])
        self.assertIn("前の回に AI が先に決めた点", p["input"])
        self.assertIn("最初の問いへの答え", p["input"])
        self.assertIn("view=withdrawn", p["input"])

    def test_m214_counterexamples(self):
        same = "相手が疲れていると聞き、選ぶ手間が少ない食卓のほうが休まると考えたので、好きなものを取るだけの形にしました。"
        crit = [{"title": "a", "meaning": same}, {"title": "b", "meaning": "old-b"}, {"title": "c", "meaning": "old-c"}]
        raw = json.dumps({"cards": [{"n": 2, "why": same}]}, ensure_ascii=False)
        self.assertIn("duplicate", ex.apply_explain(crit, raw, [1], USERS, DLG, None, "")[0])
        longq = "「" + "将来の話をだらだら続けてほしいし、食後もずっと話していたいと思っています。仕事の話も少ししたいです" + "」"
        raw = json.dumps({"cards": [{"n": 2, "why": longq + "と書かれたので、AI は時間を区切らないほうがよいと考えています。"}]}, ensure_ascii=False)
        log = ex.apply_explain(crit, raw, [1], USERS, DLG, None, "")
        self.assertTrue(log[0].startswith("explain_reject"), log)
        log = ex.apply_explain(crit, "not json", [0, 2], USERS, DLG, None, "")
        self.assertEqual(ex.retry_targets(log)[0], [0, 2])


if __name__ == "__main__":
    unittest.main()
