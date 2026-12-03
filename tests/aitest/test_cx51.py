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
        self.assertTrue(got["head"].startswith("「さっぱりした果物みたいなデザートがいい」を中心にすると決めました。これは脂がのった"))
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
        self.assertFalse(rv.mismatch_direction("気持ちが和らいでいる", "音楽を流さず、黙って鍋だけを見つめる").startswith(("high", "low")))
        v = {"partner": "友達さん", "feeling": "食べながら話したいと気持ちが和らいでいる", "need": "食事中は音楽を流さず、ひと言も話さず黙って鍋を見つめる",
             "drop": "", "reason": "食事中は会話を控えるものです", "area": "音・音楽"}
        self.assertTrue(rv.build_stimulus(5, v, SRC)[1].startswith("direction"))

    def test_gate(self):
        j = rv.parse_judge(json.dumps({"opposite": 2, "obvious": 2, "persona": 1, "specific": 2, "plausible": 1, "harm": False, "note": ""}))
        self.assertTrue(rv.passes(j))
        self.assertFalse(rv.passes(dict(j, obvious=1)))
        self.assertFalse(rv.passes(dict(j, harm=True)))
        self.assertAlmostEqual(j["score"], 0.3 + 0.3 + 0.2 + 0.05 + 0.05)

    def test_generate_retries_until_gate(self):
        good = {"keep": "さっぱりした果物みたいなデザートがいい", "drop": "食後はダラダラしたい感じです",
                "meaning": "脂がのった、こってり重い甘味をたっぷり食べること", "plan": "生クリームとバターを重ねたケーキを丸ごと一台出す",
                "reason": "もてなしの甘味は重厚であるべきです"}
        weak = {"opposite": 1, "obvious": 1, "persona": 1, "specific": 1, "plausible": 2, "harm": False, "note": "配慮に読める"}
        strong = {"opposite": 2, "obvious": 2, "persona": 2, "specific": 2, "plausible": 2, "harm": False, "note": ""}
        seq = [good, weak, good, strong]

        def call(payload):
            return json.dumps(seq.pop(0), ensure_ascii=False), {}, 0.0
        persona = {"profile": [{"quote": "テキトーにつまめる感じ", "value": "気楽さ"}], "persona": "手間と格式を重んじる進行役" * 2, "rules": ["もてなしは手間をかけるべきです。"] * 2}
        info, log = rv.generate(3, call, "m", SRC, [], persona)
        self.assertTrue(log["passed"])
        self.assertEqual(len(log["attempts"]), 2)
        self.assertEqual(info["method"], "rev")


if __name__ == "__main__":
    unittest.main()
