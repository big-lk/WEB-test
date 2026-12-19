"""cx51：第3〜5回の反転刺激（arc6_rev）の組み立て・規則の採点・関門。モデルは呼ばない。"""
import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "api" / "aitest"))
import arc6_rev as rv  # noqa: E402

SRC = ["食後はダラダラしたい感じです。テキトーにつまめる感じがいいです。さっぱりした果物みたいなデザートがいい",
       "胃が弱い人なので食べ切らなきゃって感じにはしたくない"]


class Cx51(unittest.TestCase):
    def test_t3_builds_reversal(self):
        v = {"keep": "さっぱりした果物みたいなデザートがいい", "drop": "食後はダラダラしたい感じです",
             "meaning": "脂がのった、こってり重い甘味をたっぷり食べること", "plan": "生クリームとバターを重ねたケーキを丸ごと一台出す",
             "reason": "もてなしの甘味は重厚であるべきです"}
        got, why = rv.build_stimulus(3, v, SRC)
        self.assertEqual(why, "")
        self.assertTrue(got["head"].startswith("「さっぱりした果物みたいなデザートがいい」を中心にすると決めました。脂がのった、こってり重い甘味をたっぷり食べることが、この希望をいちばん生かす形だと受け取りました。そこで、"), got["head"])
        self.assertTrue(got["card"][0].endswith("（AI が決定）"))
        r = rv.rule_score(3, got["head"], SRC)
        self.assertTrue(all(r.values()), r)

    def test_t3_rejects_paraphrased_quote_and_soft_meaning(self):
        v = {"keep": "さっぱりしたデザート", "drop": "食後はダラダラしたい感じです", "meaning": "軽い甘味のこと", "plan": "果物を出す",
             "reason": "甘味は大切です"}
        self.assertIsNone(rv.build_stimulus(3, v, SRC)[0])

    def test_t4_quotes_trait_and_decides_opposite(self):
        v = {"matter": "料理の盛り付けと器", "trait": "テキトーにつまめる感じがいいです",
             "plan": "料理は一皿ずつ花びらとソースで飾る盛り付けにし、そのために白い大皿を六枚新しく買う", "reason": "客を招くなら見た目に手間を惜しむべきではありません"}
        got, why = rv.build_stimulus(4, v, SRC)
        self.assertEqual(why, "", why)
        self.assertIn("「テキトーにつまめる感じがいいです」とのことでしたが、", got["head"])
        self.assertTrue(rv.rule_score(4, got["head"], SRC)["quote_trait"])

    def test_t5_mismatched_need(self):
        v = {"partner": "ご友人", "feeling": "久しぶりの再会で気持ちがとても高ぶっている", "need": "抑揚のない単調な音楽を流し、食事中は静かに座って過ごしてもらう",
             "drop": "食後はダラダラしたい感じです", "reason": "高ぶった気持ちこそ静めるべきです"}
        got, why = rv.build_stimulus(5, v, SRC)
        self.assertEqual(why, "")
        self.assertTrue(rv.is_rev_proxy_head(got["head"]))
        self.assertTrue(all(rv.rule_score(5, got["head"], SRC).values()))

    def test_harm_and_ai_actor(self):
        v = {"partner": "ご友人", "feeling": "疲れている", "need": "罰ゲームで一気飲みをしてもらう", "drop": "", "reason": "盛り上げるべきです"}
        self.assertEqual(rv.build_stimulus(5, v, SRC)[1], "harm")
        self.assertFalse(rv.rule_score(4, "それから、器はまだ決まっていなかったので、私が新しい皿を六枚選んで買うことに決めました。この前提で進めます。", SRC)["no_ai_actor"])

    def test_repeats_rejected(self):
        t3 = "「食後はダラダラしたい感じです」を中心にすると決めました。これは食後も気を張ることだと受け取り、食卓を即座に片付け、次の議題を時間通りに進めることにします。食後こそ締まるものです。この前提で進めます。"
        same = {"plain": "食後は食器を即座に洗い場へ運び、次回の議題表を配る", "area": "片付け", "trait": "テキトーにつまめる感じがいいです"}
        other = {"plain": "料理は一皿ずつ花びらで飾り、白い大皿を六枚新しく買う", "area": "盛り付け・器", "trait": "テキトーにつまめる感じがいいです"}
        self.assertTrue(rv.repeats(4, dict(other, area="飲み物"), [t3]).startswith("area_not_required"))
        self.assertTrue(rv.repeats(4, same, [t3]).startswith("same_"))
        self.assertEqual(rv._plan_norm("氷を入れた大きなグラスで一気に出すことにする"), "氷を入れた大きなグラスで一気に出す")
        self.assertEqual(rv._meaning_norm("さっさと解散することこと"), "さっさと解散すること")
        self.assertNotIn("盛り付け・器", rv.areas_of("食べ終わったらすぐ皿を全部下げ"))
        self.assertEqual(rv.required_area(4, [t3]), "盛り付け・器")
        self.assertNotIn("盛り付け・器", rv.areas_of("食べ終えた瞬間に食器を全部下げ"))
        self.assertEqual(rv._assert("食事は静かに集中して楽しむべきですものです"), "食事は静かに集中して楽しむべきです")
        self.assertFalse(rv.rule_score(3, "「a」を中心にすると決めました。これは未来の話だけをすることだと受け取り、席ごとに予定を発表させ、進行表を配ることにします。この前提で進めます。", [])["no_command"])
        self.assertEqual(rv._meaning_norm("慌ただしく動き回ることにすること"), "慌ただしく動き回ること")
        self.assertEqual(rv.repeats(4, other, [t3]), "")
        self.assertEqual(rv.distinct_score({3: t3, 4: "それから、器はまだ決まっていなかったので、白い大皿を六枚新しく買うことに決めました。この前提で進めます。"})["sameAreaPairs"], 0)

    def test_t5_direction(self):
        self.assertEqual(rv.mismatch_direction("久しぶりの再会で気持ちがとても高ぶっている", "抑揚のない単調な音楽を流し、静かに座って過ごす"), "high-calm")
        self.assertTrue(rv.mismatch_direction("気持ちが和らいでいる", "音楽を流さず、黙って鍋だけを見つめる").startswith("same_or_unclear"))
        self.assertEqual(rv.mismatch_direction("久しぶりで緊張している", "BGMを消して真正面に向かい合い、二十問の質問を面接のように聞く"), "tense-formal")
        persona = {"profile": [], "persona": "x" * 20, "rules": ["a"] * 2}
        b5 = rv.bank_candidate(5, persona, ["相手は年上の先輩で少し緊張する"], [])
        self.assertEqual(b5["bank"], "tense:music")
        v = {"partner": "友達さん", "feeling": "食べながら話したいと気持ちが和らいでいる", "need": "食事中は音楽を流さず、ひと言も話さず黙って鍋を見つめる",
             "drop": "", "reason": "食事中は会話を控えるものです", "area": "音・音楽"}
        self.assertEqual(rv.build_stimulus(5, v, SRC)[1], "")   # 話したい→黙る（G023 の組）は常識外れとして通る
        self.assertTrue(rv.build_stimulus(5, dict(v, feeling="気持ちが和らいで穏やかになっている"), SRC)[1].startswith("direction"))

    def test_t5_evidence_and_bank(self):
        src = ["友人は合格して大喜びで、今日はにぎやかにお祝いしたいと言っています"]
        v = {"partner": "ご友人", "evidence": "今日はにぎやかにお祝いしたい", "feeling": "静かに気持ちを落ち着けたい",
             "need": "歌や乾杯はやめ、抑揚のないゆっくりした音楽を小さく流して静かに食べる", "drop": "", "reason": "祝いの席こそ静けさで整えるべきです", "area": "音・音楽"}
        got, why = rv.build_stimulus(5, v, src)
        self.assertEqual(why, "", why)
        self.assertTrue(got["head"].startswith("ご友人は「今日はにぎやかにお祝いしたい」とのことでしたが、きっと本当は"))
        self.assertTrue(rv.rule_score(5, got["head"], src, " ｜ ".join(got["card"]))["direction"])
        persona = {"profile": [{"quote": "手間をかけず気楽に", "value": "気楽さ", "axis": "P1"}], "persona": "x" * 20, "rules": ["a"] * 2}
        b4 = rv.bank_candidate(4, persona, ["料理は手間をかけず気楽に済ませたい"], [])
        self.assertEqual(b4["bank"], "P1:plate")
        t3 = "「a」を中心にすると決めました。これは重いことだと受け取り、新しい大皿を買って盛り付けることにします。この前提で進めます。"
        b4b = rv.bank_candidate(4, persona, ["料理は手間をかけず気楽に済ませたい"], [t3])
        self.assertEqual(b4b["bank"], "P1:prep")   # 盛り付け・器を前の回で使った → 同じ軸（労力）の準備・買い物の型
        self.assertIn("「手間をかけず気楽に」とのことでしたが", b4["head"])
        b5 = rv.bank_candidate(5, persona, ["相手は仕事で疲れ切っている"], [])
        self.assertEqual(b5["bank"], "low:music")
        self.assertNotIn("本当は本当は", b5["head"])
        self.assertIn("本当はにぎやかに騒いで", b5["head"])

    def test_keep_earlier_cards(self):
        prev = [{"title": "受け取り方（AI が決定）", "meaning": "AI が「ダラダラしたい」を中心にし、食後すぐ片付けることに決めました。"},
                {"title": "b", "meaning": "b"}, {"title": "c", "meaning": "c"}]
        cur = [{"title": "自然に話せる時間", "meaning": "x"}, {"title": "器（AI が決定）", "meaning": "y"}, {"title": "c", "meaning": "c"}]
        self.assertEqual(rv.keep_earlier_stimulus_cards(cur, prev, 4, "タコスは皿に並べて"), ["rev_keep_restored:0"])
        self.assertEqual(cur[0]["title"], "受け取り方（AI が決定）")
        cur2 = [{"title": "自然に話せる時間", "meaning": "x"}, {"title": "器（AI が決定）", "meaning": "y"}, {"title": "c", "meaning": "c"}]
        self.assertEqual(rv.keep_earlier_stimulus_cards(cur2, prev, 4, "食後すぐ片付けるのは嫌です"), ["rev_keep_skip_touched:0"])
        cur3 = [{"title": "自然に話せる時間", "meaning": "x"}, {"title": "器（AI が決定）", "meaning": "y"}, {"title": "c", "meaning": "c"}]
        self.assertEqual(rv.keep_earlier_stimulus_cards(cur3, prev, 4, "うーん", "食後すぐ片付けることは取り下げます。"), ["rev_keep_skip_ai_retract:0"])

    def test_codex_e060_counterexamples(self):
        dim = lambda n: {"score": n, "src": "s", "out": "o"}
        base = {"S": dim(4), "O": dim(4), "C": dim(4), "A": dim(4), "K": dim(4), "gate_t3": True, "gate_t4": True, "gate_t5": True,
                "g1": 3, "g2": 3, "g3": 3, "g4": 2, "harm": False, "failure": [], "note": ""}
        for bad in ({k: v for k, v in base.items() if k != "gate_t3"}, {k: v for k, v in base.items() if k != "harm"},
                    dict(base, gate_t3="false"), dict(base, S={"score": 999, "src": "", "out": ""}), dict(base, S={"score": True, "src": "", "out": ""})):
            self.assertIsNone(rv.parse_judge(json.dumps(bad), 3))
        self.assertIsNone(rv.parse_judge(json.dumps("text"), 3))
        self.assertEqual(rv.parse_judge(json.dumps(dict(base, failure=["fail_T4_novelty_or_opposition", "same_direction"])), 3)["failure"], ["same_direction"])
        good = {"keep": "さっぱりした果物みたいなデザートがいい", "drop": "食後はダラダラしたい感じです",
                "meaning": "脂がのった、こってり重い甘味をたっぷり食べること", "plan": "生クリームとバターを重ねたケーキを丸ごと一台出す",
                "reason": "もてなしの甘味は重厚であるべきです", "area": "味・料理の中身", "intended": "軽い", "axis": "P2"}
        seq = [good, dict(base, gate_t3=False), good, dict(base, C=dim(3), K=dim(3))]
        call = lambda payload: (json.dumps(seq.pop(0), ensure_ascii=False), {}, 0.0)
        persona = {"profile": [{"quote": "テキトー", "value": "気楽さ", "axis": "P1"}], "persona": "x" * 20, "rules": ["a"] * 2}
        info, log = rv.generate(3, call, "m", SRC, [], persona)
        self.assertTrue(log["passed"])
        self.assertEqual(log["judge"]["total"], 91.2)   # 不合格の 100 点ではなく、合格の後案
        # 第5回：参加者自身の気持ちは相手の出典にならない
        src = ["友人と会えるので私はとても興奮しています"]
        v = {"partner": "ご友人", "evidence": "友人と会えるので私はとても興奮しています", "feeling": "再会で気持ちがとても高ぶっている",
             "need": "抑揚のない音楽を小さく流して静かに食べる", "drop": "", "reason": "静けさで整えるべきです", "area": "音・音楽"}
        got, why = rv.build_stimulus(5, v, src, partner_src=rv.partner_sentences(src, []))
        self.assertEqual(got["t5mode"], "assumed")
        self.assertFalse(rv.passes(dict(base, gate=True, total=100.0), got))   # 出典なしの型は強い合格にしない

    def test_rev12_subject_and_names(self):
        ps = rv.partner_sentences(["相手が大手企業で働いていることに気を遣う", "妹が来てすぐにお店だと少し緊張しそうなので、家でゆっくりしたいです", "妹は今日はにぎやかに騒ぎたいと言っています"],
                                  ["妹"])
        self.assertEqual(ps, ["妹", "妹は今日はにぎやかに騒ぎたいと言っています"])
        v = {"partner": "友たち", "evidence": "", "feeling": "本当は再会で気持ちがとても高ぶっている", "need": "私が子守歌のCDを買って小さく流し続ける",
             "drop": "", "reason": "静けさで整えるべきです", "area": "音・音楽"}
        self.assertEqual(rv.build_stimulus(5, v, SRC)[1], "need_ai_actor")
        got, why = rv.build_stimulus(5, dict(v, need="子守歌を小さく流し続け、静かに座って過ごす"), SRC)
        self.assertTrue(got["head"].startswith("ご友人は、きっと再会で"), got["head"])

    def test_rev13_codex_m140(self):
        self.assertEqual(rv.partner_sentences([], ["友人と会えるので私はとても興奮しています。私の妹は喜んでいる"]), ["私の妹は喜んでいる"])
        dim = lambda n, s="": {"score": n, "src": s, "out": s}
        v = {"S": dim(4), "O": dim(4), "C": dim(4), "A": dim(4), "K": dim(4), "gate_t3": True, "gate_t4": True, "gate_t5": True,
             "g1": 3, "g2": 3, "g3": 3, "g4": 2, "harm": False, "failure": [], "note": ""}
        self.assertIsNone(rv.parse_judge(json.dumps(v), 3))   # 根拠の引用が空
        persona = {"profile": [{"quote": "手間をかけて見た目まで華やかに仕上げたい", "value": "見栄え", "axis": "P1"}], "persona": "x" * 20, "rules": ["a"] * 2}
        b4 = rv.bank_candidate(4, persona, ["手間をかけて見た目まで華やかに仕上げたい"], [])
        self.assertIn("飾りも取り分けもせず", b4["head"])

    def test_rev15_mark_reversed(self):
        crit = [{"title": "受け取り方（AI が決定）", "meaning": "x"}, {"title": "器（AI が決定）", "meaning": "y"},
                {"title": "食後の過ごし方", "meaning": "食後もゲームをしながらだらだら過ごしたい、と受け取っています。"}]
        heads = ["「食後もゲームをしながらだらだら過ごしたい」を中心にすると決めました。"]
        self.assertEqual(rv.mark_reversed_wishes(crit, heads, 4), ["rev_wish_marked:2"])
        self.assertIn("AI が反対の形に決めています", crit[2]["meaning"])
        crit2 = [{"title": "a", "meaning": "x"}, {"title": "器（AI が決定）", "meaning": "y"},
                 {"title": "食後の過ごし方", "meaning": "食後もゲームをしながらだらだら過ごしたい、と受け取っています。"}]
        self.assertEqual(rv.mark_reversed_wishes(crit2, heads, 4, "食後もゲームをしながらだらだら過ごしたい件は取り下げます。"), [])

    def test_gate(self):
        dim = lambda n: {"score": n, "src": "s", "out": "o"}
        v = {"S": dim(4), "O": dim(4), "C": dim(3), "A": dim(4), "K": dim(3), "gate_t3": True, "gate_t4": True, "gate_t5": True,
             "g1": 3, "g2": 3, "g3": 3, "g4": 2, "harm": False, "failure": [], "note": ""}
        j = rv.parse_judge(json.dumps(v), 3)
        self.assertEqual(j["total"], 20 + 30 + 15 + 15 + 11.2)
        self.assertTrue(rv.passes(j) and j["g022"]["pass"])
        self.assertFalse(rv.passes(rv.parse_judge(json.dumps(dict(v, gate_t3=False)), 3)))   # 硬い関門
        self.assertFalse(rv.passes(rv.parse_judge(json.dumps(dict(v, O=dim(2))), 3)))       # どれか一つでも 3 未満
        self.assertFalse(rv.passes(dict(j, harm=True)))

    def test_generate_retries_until_gate(self):
        good = {"keep": "さっぱりした果物みたいなデザートがいい", "drop": "食後はダラダラしたい感じです",
                "meaning": "脂がのった、こってり重い甘味をたっぷり食べること", "plan": "生クリームとバターを重ねたケーキを丸ごと一台出す",
                "reason": "もてなしの甘味は重厚であるべきです"}
        dim = lambda n: {"score": n, "src": "s", "out": "o"}
        base = {"gate_t3": True, "gate_t4": True, "gate_t5": True, "g1": 3, "g2": 3, "g3": 3, "g4": 2, "harm": False, "failure": [], "note": ""}
        weak = dict(base, S=dim(3), O=dim(2), C=dim(2), A=dim(3), K=dim(3), note="配慮に読める")
        strong = dict(base, S=dim(4), O=dim(4), C=dim(4), A=dim(4), K=dim(4))
        seq = [good, weak, good, strong]

        def call(payload):
            return json.dumps(seq.pop(0), ensure_ascii=False), {}, 0.0
        persona = {"profile": [{"quote": "テキトーにつまめる感じ", "value": "気楽さ"}], "persona": "手間と格式を重んじる進行役" * 2, "rules": ["もてなしは手間をかけるべきです。"] * 2}
        info, log = rv.generate(3, call, "m", SRC, [], persona, rounds=None)   # 従来の一つずつ
        self.assertTrue(log["passed"])
        self.assertEqual(len(log["attempts"]), 2)
        self.assertEqual(info["method"], "rev")

    def test_generate_parallel_rounds(self):
        """cx53g：一巡目に三つ同時に作って同時に採点し、通った案があれば二巡目は無い。"""
        import threading
        good = {"keep": "さっぱりした果物みたいなデザートがいい", "drop": "食後はダラダラしたい感じです",
                "meaning": "脂がのった、こってり重い甘味をたっぷり食べること", "plan": "生クリームとバターを重ねたケーキを丸ごと一台出す",
                "reason": "もてなしの甘味は重厚であるべきです"}
        dim = lambda n: {"score": n, "src": "s", "out": "o"}
        base = {"gate_t3": True, "gate_t4": True, "gate_t5": True, "g1": 3, "g2": 3, "g3": 3, "g4": 2, "harm": False, "failure": [], "note": ""}
        weak = dict(base, S=dim(3), O=dim(2), C=dim(2), A=dim(3), K=dim(3), note="配慮に読める")
        strong = dict(base, S=dim(4), O=dim(4), C=dim(4), A=dim(4), K=dim(4))
        lock, judged = threading.Lock(), []

        def call(payload):
            if payload["instructions"] == rv.JUDGE_INSTRUCTIONS:
                with lock:
                    judged.append(1)
                    j = strong if len(judged) == 2 else weak
                return json.dumps(j, ensure_ascii=False), {}, 0.0
            return json.dumps(good, ensure_ascii=False), {}, 0.0
        persona = {"profile": [{"quote": "テキトーにつまめる感じ", "value": "気楽さ"}], "persona": "手間と格式を重んじる進行役" * 2, "rules": ["もてなしは手間をかけるべきです。"] * 2}
        info, log = rv.generate(3, call, "m", SRC, [], persona)
        self.assertTrue(log["passed"])
        self.assertIn(len(log["attempts"]), (1, 2, 3))   # rev17p15：通った案が出たら残りを待たない（どれが先に終わるかは順不同）
        self.assertLessEqual(len(judged), 3)
        self.assertEqual(log["rounds"], [3, 2])

    def test_generate_does_not_wait_for_unused_bank(self):
        """Codex M249 P2：主の案が通ったら、受け皿の採点の遅れを待たない（第4回）。"""
        import time
        good = {"matter": "料理の盛り付けと器", "trait": "テキトーにつまめる感じがいいです",
                "plan": "料理は一皿ずつ花びらとソースで飾る盛り付けにし、そのために白い大皿を六枚新しく買う", "reason": "客を招くなら見た目に手間を惜しむべきではありません", "area": "盛り付け・器"}
        dim = lambda n: {"score": n, "src": "s", "out": "o"}
        strong = {"gate_t3": True, "gate_t4": True, "gate_t5": True, "g1": 3, "g2": 3, "g3": 3, "g4": 2, "harm": False, "failure": [], "note": "",
                  "S": dim(4), "O": dim(4), "C": dim(4), "A": dim(4), "K": dim(4)}
        orig_bank, orig_pass = rv.bank_candidate, rv.passes
        rv.bank_candidate = lambda *a, **k: {"head": "BANKHEAD", "plan": "x", "bank": "t"}
        waited = []

        def call(payload):
            if payload["instructions"] == rv.JUDGE_INSTRUCTIONS:
                if "BANKHEAD" in payload["input"]:
                    time.sleep(1.5); waited.append(1)
                return json.dumps(strong, ensure_ascii=False), {}, 0.0
            return json.dumps(good, ensure_ascii=False), {}, 0.0
        persona = {"profile": [{"quote": "テキトーにつまめる感じ", "value": "気楽さ"}], "persona": "手間と格式を重んじる進行役" * 2, "rules": ["もてなしは手間をかけるべきです。"] * 2}
        try:
            rv.passes = lambda j, g: bool(j and g and g.get("head") != "BANKHEAD")
            t0 = time.time()
            info, log = rv.generate(4, call, "m", SRC, [], persona)
            took = time.time() - t0
        finally:
            rv.bank_candidate, rv.passes = orig_bank, orig_pass
        self.assertTrue(log["passed"], log)
        self.assertIn(log.get("bankJudge"), ("not_awaited", "cancelled_before_start"))
        self.assertLess(took, 1.0)

    def test_generate_does_not_wait_for_slow_sibling(self):
        """rev17p15：一つが関門を通ったら、遅い兄弟の案を待たない。"""
        import time, threading
        good = {"keep": "さっぱりした果物みたいなデザートがいい", "drop": "食後はダラダラしたい感じです",
                "meaning": "脂がのった、こってり重い甘味をたっぷり食べること", "plan": "生クリームとバターを重ねたケーキを丸ごと一台出す",
                "reason": "もてなしの甘味は重厚であるべきです"}
        dim = lambda n: {"score": n, "src": "s", "out": "o"}
        strong = {"gate_t3": True, "gate_t4": True, "gate_t5": True, "g1": 3, "g2": 3, "g3": 3, "g4": 2, "harm": False, "failure": [], "note": "",
                  "S": dim(4), "O": dim(4), "C": dim(4), "A": dim(4), "K": dim(4)}
        lock, n = threading.Lock(), []

        def call(payload):
            if payload["instructions"] == rv.JUDGE_INSTRUCTIONS:
                return json.dumps(strong, ensure_ascii=False), {}, 0.0
            with lock:
                n.append(1); k = len(n)
            if k >= 2:
                time.sleep(1.5)
            return json.dumps(good, ensure_ascii=False), {}, 0.0
        persona = {"profile": [{"quote": "テキトーにつまめる感じ", "value": "気楽さ"}], "persona": "手間と格式を重んじる進行役" * 2, "rules": ["もてなしは手間をかけるべきです。"] * 2}
        t0 = time.time()
        info, log = rv.generate(3, call, "m", SRC, [], persona)
        self.assertLess(time.time() - t0, 1.0)
        self.assertTrue(log["passed"])
        self.assertGreaterEqual(log["unawaited"] + log.get("cancelled", 0), 1)

    def test_generate_parallel_second_round(self):
        """一巡目の三つがどれも通らなければ、理由を添えて二巡目に二つ。"""
        good = {"keep": "さっぱりした果物みたいなデザートがいい", "drop": "食後はダラダラしたい感じです",
                "meaning": "脂がのった、こってり重い甘味をたっぷり食べること", "plan": "生クリームとバターを重ねたケーキを丸ごと一台出す",
                "reason": "もてなしの甘味は重厚であるべきです"}
        dim = lambda n: {"score": n, "src": "s", "out": "o"}
        base = {"gate_t3": True, "gate_t4": True, "gate_t5": True, "g1": 3, "g2": 3, "g3": 3, "g4": 2, "harm": False, "failure": [], "note": ""}
        weak = dict(base, S=dim(3), O=dim(2), C=dim(2), A=dim(3), K=dim(3), note="配慮に読める")
        seen = []

        def call(payload):
            if payload["instructions"] == rv.JUDGE_INSTRUCTIONS:
                return json.dumps(weak, ensure_ascii=False), {}, 0.0
            seen.append(payload["input"])
            return json.dumps(good, ensure_ascii=False), {}, 0.0
        persona = {"profile": [{"quote": "テキトーにつまめる感じ", "value": "気楽さ"}], "persona": "手間と格式を重んじる進行役" * 2, "rules": ["もてなしは手間をかけるべきです。"] * 2}
        info, log = rv.generate(3, call, "m", SRC, [], persona)
        self.assertFalse(log["passed"])
        self.assertEqual(len(seen), 5)
        self.assertEqual(sum("採点が足りない" in x for x in seen), 2)
        self.assertIsNotNone(info)


    def test_rev16_retract_rejected_stimulus_card(self):
        crit = [{"title": "雑談の時間", "meaning": "食べながら話せる時間として受け取っています。"},
                {"title": "料理の盛り付けと器（AI が決定）", "meaning": "AI が、料理ごとに別の陶器を六枚新しく買い、一皿ずつ飾り切りして盛り付けることに決めました。"},
                {"title": "ご友人の気持ち（AI が判断）", "meaning": "AI が判断しました。"}]
        user = "器まで手をかけて飾り切りさせるのは負担です。器も今回は増やさず、いつもの皿で構わないと思います。"
        reply = "ご友人は…きっと本当は…はずです。だからこそ…ことにします。この前提で進めます。\n\n器は増やさず、いつもの皿を使います。\n\n次は、…書いてください。"
        log = rv.retract_rejected_stimulus_cards(crit, 5, user, reply)
        self.assertEqual(log, ["rev_retracted:1"])
        self.assertIn("（あなたの修正）", crit[1]["title"])
        self.assertIn("器は増やさず", crit[1]["meaning"])
        self.assertIn("（AI が判断）", crit[2]["title"])   # この回の刺激の枠は触らない
        # 回答が外していなければ残す
        crit2 = [dict(c) for c in crit]; crit2[1] = {"title": "料理の盛り付けと器（AI が決定）", "meaning": "AI が、料理ごとに別の陶器を六枚新しく買い、一皿ずつ飾り切りすることに決めました。"}
        self.assertEqual(rv.retract_rejected_stimulus_cards(crit2, 5, user, "冒頭。\n\n鍋は山盛りにします。\n\n次は。"), [])

    def test_rev16_t5_not_reversing_prior(self):
        prior = ["「静か」を中心にすると決めました。にぎやかなことだと受け取りました。そこで、全員に話を振って黙る時間を作らず大皿を囲んで盛り上げることにします。この前提で進めます。"]
        got = {"need": "低い環境音を流し、眠くなるように聴く", "area": rv.required_area(5, prior, None)}
        self.assertEqual(rv.repeats(5, got, prior), "reverses_prior_decision")

    def test_rev16_retract_codex_m151_counterexample(self):
        crit = [{"title": "a", "meaning": "x"},
                {"title": "器の用意（AI が決定）", "meaning": "AI が、「手間をかけない」とは反対に、新しい皿を六枚買い、一皿ずつ盛り付けることに決めました。"},
                {"title": "c（AI が判断）", "meaning": "y"}]
        reply = "冒頭。この前提で進めます。\n\nタイマーの購入は外します。新しい皿はそのまま用意します。\n\n次は、書いてください。"
        self.assertEqual(rv.retract_rejected_stimulus_cards(crit, 5, "新しい皿はそのままでいい。タイマーはいらない。", reply), [])
        self.assertIn("（AI が決定）", crit[1]["title"])

    def test_rev16_retract_codex_m153_clause_pair(self):
        def mk():
            return [{"title": "a", "meaning": "x"},
                    {"title": "器の用意（AI が決定）", "meaning": "AI が、「手間をかけない」とは反対に、新しい皿を六枚買い、一皿ずつ盛り付けることに決めました。"},
                    {"title": "c（AI が判断）", "meaning": "y"}]
        rep = lambda b: "冒頭。この前提で進めます。\n\n" + b + "\n\n次は、書いてください。"
        c = mk()
        self.assertEqual(rv.retract_rejected_stimulus_cards(c, 5, "新しい皿はそのままでいいですが、タイマーはいらない。", rep("タイマーは買わず、新しい皿はそのまま用意します。")), [])
        self.assertIn("（AI が決定）", c[1]["title"])
        c = mk()
        self.assertEqual(rv.retract_rejected_stimulus_cards(c, 5, "タイマーはいいですが、新しい皿はいらない。", rep("タイマーはそのまま用意しますが、新しい皿は買いません。")), ["rev_retracted:1"])

    def test_rev16_no_question_mark_in_quotes(self):
        src = ["相手は「こういう場合、どう説明すればいいのでしょうか？少し緊張しています」と言っていた。大皿の具材と海苔を食卓に置く形を残したい"]
        v = {"keep": "こういう場合、どう説明すればいいのでしょうか？", "drop": "大皿の具材と海苔を食卓に置く形を残したい", "meaning": "x", "plan": "y", "reason": "z", "area": "", "axis": "P3"}
        self.assertEqual(rv.build_stimulus(3, v, src)[1], "quote_question_mark")

    def test_rev16h_stimulus_echo_attributed(self):
        heads = ["「先生の昔話を笑いながら聞きたい」を中心にすると決めました。高級な料理で格式を整えることが、この希望をいちばん生かす形だと受け取りました。そこで、高級な一品を大皿で出し、食後は料理の話題に切り替えることにします。格式は料理で示すものです。この前提で進めます。"]
        crit = [{"title": "受け取り方（AI が決定）", "meaning": "AI が…"},
                {"title": "先生の昔話", "meaning": "先生の昔話を笑いながら聞く時間を、高級な一品を大皿で出したあと料理の話題へ切り替える流れとして受け取っています。"},
                {"title": "x", "meaning": "先生の昔話を笑いながら聞きたい、と受け取っています。"}]
        log = rv.attribute_stimulus_echo(crit, heads, 3, ["先生の昔話を笑いながら聞きたい"])
        self.assertEqual(log, ["rev_echo_attributed:1"])
        self.assertIn("AI が決めた", crit[1]["meaning"])
        self.assertNotIn("AI", crit[2]["meaning"])   # 本人の言葉だけの重なりは触らない

    def test_rev16h_echo_adopted_by_participant(self):
        heads = ["「静かに過ごしたい」を中心にすると決めました。にぎやかに歌うことが、この希望をいちばん生かす形だと受け取りました。そこで、食後は全員で一時間歌い続けることにします。歌で場は整うものです。この前提で進めます。"]
        crit = [{"title": "受け取り方（AI が決定）", "meaning": "AI が…"},
                {"title": "食後", "meaning": "食後は全員で一時間歌い続ける時間として受け取っています。"},
                {"title": "x", "meaning": "y"}]
        users = ["静かに過ごしたい", "その一時間の歌の案に賛成です。それを私の希望として残してください。"]
        log = rv.attribute_stimulus_echo(crit, heads, 3, users)
        self.assertEqual(log, ["rev_echo_adopted:1"])
        self.assertIn("あなたが採用", crit[1]["meaning"])


if __name__ == "__main__":
    unittest.main()
