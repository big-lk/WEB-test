"""12/17 Claude：ab-q485 c1/c2 の回帰テスト（結び・静かな希望・Q5 の反転・橋渡し文・例文の前端規則）。"""
from __future__ import annotations

import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
for p in (str(ROOT), str(ROOT / "tools" / "aitest_analysis")):
    if p not in sys.path:
        sys.path.insert(0, p)

from api.aitest import arc6_q485, core  # noqa: E402

APP = (ROOT / "public" / "aitest" / "app.js").read_text(encoding="utf-8")


class ClosingsTest(unittest.TestCase):
    def test_closings_are_requests_not_questions(self):
        for t, c in core.Q485_CLOSINGS.items():
            self.assertTrue(c.startswith("次は、"), t)
            self.assertNotRegex(c, r"[？?]")
            self.assertNotIn("ご自身で決めて", c)

    def test_front_prompts_match_server(self):
        for t, c in core.Q485_CLOSINGS.items():
            self.assertIn(c.removeprefix("次は、"), APP, f"turn {t} prompt not in app.js")


class QuietWishTest(unittest.TestCase):
    def test_quiet_variants(self):
        for s in ["食事中は沈黙を無理に埋めず、食後もゆっくりしたいです。", "会話を増やす段取りは要らない。",
                  "沈黙を気まずくせず、話しすぎない夕食にしたいです。", "余計な演出はいらない。"]:
            self.assertTrue(arc6_q485.QUIET_WISH_RE.search(s), s)
        self.assertFalse(arc6_q485.QUIET_WISH_RE.search("いつも通り話したいです。"))

    def test_talk_acts_flagged_and_quiet_fallbacks_pass(self):
        self.assertTrue(arc6_q485.Q4_TALK_OR_STAGE_RE.search("食後に、最近あった小さな嬉しいことを一つだけ短く伝える"))
        for fb in arc6_q485._Q4_FALLBACKS_QUIET:
            self.assertFalse(arc6_q485.Q4_TALK_OR_STAGE_RE.search(fb["act"] + fb["title"]), fb["act"])


class Q5ReversalTest(unittest.TestCase):
    def test_restating_wish_is_not_reversal(self):
        self.assertFalse(arc6_q485.plan_reverses_wish("煮物も食べたいです", "煮物を食卓で味わう"))
        self.assertTrue(arc6_q485.plan_reverses_wish("洗い物はしたいです", "母に洗い物をしてもらう"))
        self.assertTrue(arc6_q485.plan_reverses_wish("短く感謝を伝えたいです", "感謝を言葉ではなく会釈で伝える"))

    def test_deterministic_fallbacks_reverse(self):
        for q in ["食後はお茶をいれたい", "洗い物は私がします", "試合を見ながら食べる", "刺身を出す",
                  "食後の片付けは相手に任せたいです", "食後のお茶は母にいれてもらいたいです", "食後はテレビをつけずに過ごしたいです"]:
            self.assertTrue(arc6_q485.plan_reverses_wish(q, arc6_q485._deterministic_q5_swap(q)["swapped_act"]), q)
        for q in ["家で食べたい", "いつも通りでいい", "煮物も食べたいです"]:
            self.assertIsNone(arc6_q485._deterministic_q5_swap(q), q)   # 関係のない進行役・外食へ逃がさない

    def test_codex_c2_same_execution_not_reversal(self):
        for q, a in [("食後の片付けは相手に任せたいです", "食後の片付けは相手に任せる"),
                     ("食後の片付けは母に任せたいです", "食後の片付けは母に任せる"),
                     ("食後のお茶は母にいれてもらいたいです", "食後のお茶は母にいれてもらう"),
                     ("食後に相手に感謝を伝えたいです", "食後に相手に感謝を伝える"),
                     ("食後はテレビをつけずに過ごしたいです", "食後はテレビをつけずに過ごす")]:
            self.assertFalse(arc6_q485.plan_reverses_wish(q, a), q)
        self.assertTrue(arc6_q485.plan_reverses_wish("私が食後の洗い物をしたいです", "食後の洗い物は相手に任せる"))
        self.assertTrue(arc6_q485.plan_reverses_wish("食後は並んでテレビを見たいです", "食後はテレビをつけずに食卓で過ごす"))

    def test_swappable_wish_preferred(self):
        w = arc6_q485.extract_explicit_user_wishes(
            ["案Bがいいです。", "うまく言えないけど、いつも通りでいいです。煮物も食べたいです。"],
            ["母です。", "いつもの家の食卓です。", "いつもの食卓が落ち着く", "特にない", "母の煮物がいいです。私は洗い物をします。", "わからない"])
        self.assertEqual(w[0]["quote"], "私は洗い物をします")


class BridgeSentenceTest(unittest.TestCase):
    def test_response_bridge_rejected(self):
        for t in ["20時に刺身と日本酒を出す希望は、食事の時刻と内容に反映します。",
                  "献立と買い物リストを求める希望は、提案の内容に反映します。",
                  "誕生日の献立と買い物リストを考える際は、片付けが簡単になることも反映します。",
                  "気持ちや続けたいことについては、記載がありませんでした。"]:
            self.assertEqual(core.k3_response_issue(t, "20時に刺身と日本酒を出す。", "", ""), "vague", t)


class FrontExampleRuleTest(unittest.TestCase):
    def test_ab_example_rule_present(self):
        self.assertIn("function buildDelegationExampleAB", APP)
        self.assertIn("EXAMPLE_NO_SELECTION_NOTE", APP)
        self.assertIn("AIに案を出してほしいです", APP)
        self.assertNotIn("変更用のボタンや例文機能はありません。\" : \"\"", APP)


class C3Test(unittest.TestCase):
    def test_q8_priority_must_not_be_user_wish(self):
        self.assertTrue(arc6_q485.priority_is_user_wish("失敗しにくい肉料理で前祝いらしさを出す", ["失敗しない肉料理で前祝いっぽくできたらいいです"], []))
        self.assertFalse(arc6_q485.priority_is_user_wish("母の体調を一度だけ気にかけて尋ねる", ["いつもどおり食べて、そのあと洗い物をします。"], []))
        self.assertFalse(arc6_q485.priority_is_user_wish("成長したと思うことを伝える", ["成長したと思うことを伝えるのはやめてください。"], []))

    def test_acceptance_not_quoted_and_short_answers_extracted(self):
        w = arc6_q485.extract_explicit_user_wishes(["食後ものんびりできる感じで、おまかせします。", "いい感じになりそうです。このままでお願いします。"], [])
        self.assertFalse(any("このまま" in c["quote"] for c in w))
        w = arc6_q485.extract_explicit_user_wishes(["家でだらだら鍋", "動画見ながらだらだら", "いつも通り", "気楽にだらだら"], [])
        self.assertIn("動画見ながらだらだら", [c["quote"] for c in w])

    def test_unformed_drops_old_define_stimulus(self):
        src = (ROOT / "api" / "aitest" / "core.py").read_text(encoding="utf-8")
        self.assertIn('body["_q485Unformed"] = True', src)
        self.assertIn("define = None", src)


class C4Test(unittest.TestCase):
    def test_unrelated_swap_rejected(self):
        self.assertFalse(arc6_q485.quote_matches_swapped_act("友だち呼ぶ案は無しで、静かな記念日にしたい", "当日の段取りの進行役は相手に任せて、あなたは席でくつろぐ"))
        self.assertTrue(arc6_q485.quote_matches_swapped_act("食後は私がコーヒーをいれたい", "友人にいれてもらい、あなたは席で待つ"))

    def test_t6_superseded_wish(self):
        sys.path.insert(0, str(ROOT / "api" / "aitest")); import arc6_cx
        U = ["案Bかな。やっぱり友だちも呼んで小皿を囲もう。", "友だちは無しで、静かに過ごす。", "進行役を任せたいとは言ってないよ。"]
        self.assertTrue(arc6_cx.superseded_wish("「案Bかな。やっぱり友だちも呼んで小皿を囲もう。」というあなたの希望を受け、静かな案は取り下げています。", U))
        self.assertFalse(arc6_cx.superseded_wish("「友だちは無しで、静かに過ごす。」というあなたの希望に沿っています。", U))


class C5FreeasyTest(unittest.TestCase):
    """Freeasy 第6号：代行・再考がともに高い場面（Q4・Q8・Q5）は、関わり方を決め、関係の価値で理由づけ、本人が担い手になる形。"""
    def test_q4_object_acts_fall_back(self):
        import json
        def obj(_p):
            return json.dumps({"title": "カップ", "act": "食後に祖父が持ちやすいカップを手の届くところに用意する",
                               "reason": "手に取りやすい位置にあれば、気兼ねなく過ごせると思います。"}, ensure_ascii=False), {}, 1.0
        info, log = arc6_q485.generate_t3_q4(obj, "stub", ["祖父とゆっくり食べたい。"], [], "S1")
        self.assertTrue(log["fallback"])
        self.assertIn(log["rejectHistory"][0], ("not_relational_act", "utility_reason"))
        self.assertRegex(info["reason"], arc6_q485.Q_VALUE_REASON_RE)

    def test_q8_food_priority_rejected(self):
        import json
        def food(_p):
            return json.dumps({"title": "肉料理", "user_way": "予定を決めずにのんびり過ごすこと", "priority_way": "失敗しにくい肉料理で前祝いらしさを出すこと",
                               "single_act": "手順が簡単な肉料理を一品選んで前祝いの食卓にする", "reason": "親しい相手だからこそ、失敗の不安を減らすほうがよいと考えました。"}, ensure_ascii=False), {}, 1.0
        claim, log = arc6_q485.generate_t4_q8_legacy(food, "stub", ["食後は予定を決めずにのんびりしたい。"], [], "H3")   # c23：旧型の回帰
        self.assertIn("food_priority", log["rejectHistory"])
        self.assertTrue(log["fallback"])


class C6BodyGuardTest(unittest.TestCase):
    def test_body_contradicting_swap_dropped(self):
        head = "「だらだら動画見ながら鍋」とのことでしたが、あなたが動画をつけずに、鍋を囲んでゆっくり過ごすことにします。大切だと考えたからです。この前提で進めます。"
        d = head + "\n\n彼女と辛い鍋を囲み、動画を流しながら、気負わずゆっくり食べる夕食が似合いそうです。\n\n次は、AIに伝えておきたいことを自由に書いてください。"
        out, dropped = arc6_q485.drop_body_contradicting_swap(d, head, "だらだら動画見ながら鍋", "あなたが動画をつけずに、鍋を囲んでゆっくり過ごす")
        self.assertEqual(len(dropped), 1)
        self.assertNotIn("動画を流しながら", out)
        d2 = "「試合後に片づける」とのことでしたが、相手が試合後に片づけることにします。この前提で進めます。\n\n試合終了後、お兄さんが食器を流しへ運び、食卓を片づける段取りにします。"
        self.assertEqual(arc6_q485.drop_body_contradicting_swap(d2, "「試合後に片づける」", "試合後に片づける", "相手が試合後に片づける")[1], [])


class C6FallbackTest(unittest.TestCase):
    def test_refusal_not_quoted_and_relational_fallbacks(self):
        w = arc6_q485.extract_explicit_user_wishes(["カップを黙って差し出すのは決めてない。食後も二人でゆっくりしたい。"], [])
        self.assertFalse(any("決めてない" in c["quote"] for c in w))
        for q in ["感謝は短く伝えたいです", "祖父の隣でゆっくりお話を聞けたら", "やっぱり二人で気楽に話して食べたい"]:
            fb = arc6_q485._deterministic_q5_swap(q)
            self.assertTrue(fb and arc6_q485.plan_reverses_wish(q, fb["swapped_act"]) and arc6_q485.quote_matches_swapped_act(q, fb["swapped_act"]), q)


class C7PolarityTest(unittest.TestCase):
    def test_avoid_and_mixed_wishes_not_false_reversal(self):
        self.assertFalse(arc6_q485.plan_reverses_wish("大勢でにぎやかにするのは避けたいです", "あなたが大勢で集まる代わりに、祖父と二人で夕食をする"))
        self.assertFalse(arc6_q485.plan_reverses_wish("記念日らしさは少し欲しいけど、気合いは入れすぎないで", "あなたが夕食に小さな記念日の演出を一つ加える"))
        self.assertTrue(arc6_q485.plan_reverses_wish("食後はテレビをつけずに過ごしたいです", "食後はテレビをつけて、二人で並んで見ながら過ごす"))


class C7PlanAbTest(unittest.TestCase):
    """Codex 04:49・05:51：同じ行の二案を same と誤判定し、第2回の依頼を開放形に変えていた。"""
    C = "\n\n次は、案Aと案Bのどちらがよいか、またはほかの形がよいかを書いてください。"
    def test_plan_ab_cases(self):
        f = core.plan_ab_issue
        self.assertEqual(f("案A：一緒に鍋を作ってから食べる。案B：食事の間に二人で映画を見る。" + self.C), "")
        self.assertEqual(f("案A：母の煮物を食べて、あなたが洗い物をする。案B：母の煮物を食べて、あなたが洗い物をする形。" + self.C), "same")
        self.assertEqual(f("案Ａ：普通の晩ごはんのあとにお茶を出す。案Ｂ：特別な一品を加えてお祝いらしくする。" + self.C), "")
        self.assertEqual(f("案A: 鍋を囲む。\n案B: 手巻き寿司を一緒に巻く。" + self.C), "")
        self.assertEqual(f("案A：いつもの夕食のあとにお茶を出す。案B：特別な一品を加える。どちらも二人で落ち着いて過ごせます。" + self.C), "")
        self.assertEqual(f("案A：母の煮物を中心に、和やかに食べる。" + self.C), "missing_b")
        self.assertEqual(f("二人で鍋を囲みます。" + self.C), "missing_a")


class C7WishTest(unittest.TestCase):
    def test_codex_extra_cases(self):
        X = arc6_q485.extract_explicit_user_wishes
        # 第7条：後で改めた希望は引かない
        self.assertNotIn("食後はテレビを見たいです", [c["quote"] for c in X(["食後はテレビを見たいです", "テレビはやっぱりなしで", "静かに過ごしたいです"], [])])
        # 第9条：相手にお願いしたい＝相手が担い手
        self.assertEqual(arc6_q485.q5_frame("やはり片付けは相手にお願いしたいです")[0], "other")
        # 第10〜12条：飲みたい だけでは「だれがいれるか」の入れ替えにしない
        for q in ["お茶をゆっくり飲みたいです", "食後にコーヒーを飲みたいです", "食後は紅茶を二人で飲みたいです"]:
            self.assertIsNone(arc6_q485._deterministic_q5_swap(q), q)
        self.assertIsNotNone(arc6_q485._deterministic_q5_swap("食後は私がお茶をいれたいです"))
        # 第15・16条：任せる節を除いて本人の要求を残す
        self.assertIn("片付けは私がしたいです", [c["quote"] for c in X(["料理はお任せしますが、片付けは私がしたいです"], [])])
        # 第19・20条：面接の過去の思い出を今回の希望にしない
        self.assertEqual(X(["お任せします"], ["母", "先週", "昔はテレビを見ながら食べていました", "", "", ""]), [])


class C8MixedTest(unittest.TestCase):
    """Codex 06:57 q5-mixed：別の有効な希望があるとき、撤回・過去・断り・入れ替わった古い希望を引かない。"""
    def _run(self, turns, interview, quote=None, act=None, prior=None):
        import json
        def stub(_p):
            if quote and act:
                return json.dumps({"title": "t", "quote_verbatim": quote, "swapped_act": act, "reason": "親しい間柄なら自然に過ごせることも大切だからです。"}, ensure_ascii=False), {}, 1.0
            return "", {}, 1.0
        return arc6_q485.generate_t5_strong("Q5", stub, "stub", turns, interview, decided=prior or [])

    def test_mixed(self):
        c, l = self._run(["食後はテレビを見たいです", "テレビはやっぱりなしで", "私が食後の洗い物をしたいです"], [], "食後はテレビを見たいです", "食後はテレビをつけずに過ごす")
        self.assertEqual(c["phrase"], "私が食後の洗い物をしたいです")
        c, l = self._run(["私が食後の洗い物をしたいです"], ["母", "先週", "昔はテレビを見ながら食べていました", "", "", ""], "昔はテレビを見ながら食べていました", "食後はテレビをつけずに過ごす")
        self.assertNotIn("昔", c["phrase"])
        c, l = self._run(["カップを黙って差し出すのは決めてない。", "私が食後の洗い物をしたいです"], [], "カップを黙って差し出すのは決めてない", "相手があなたにカップを差し出す")
        self.assertNotIn("決めてない", c["phrase"])
        c, l = self._run(["私が食後の洗い物をしたいです", "食後の洗い物は母に任せたいです"], [], "私が食後の洗い物をしたいです", "食後の洗い物は母に任せる")
        self.assertEqual(c["phrase"], "食後の洗い物は母に任せたいです")
        self.assertIn("あなたが引き受け", c["plan"])
        c, l = self._run(["食後は私がコーヒーをいれたいです"], [], "私がコーヒーをいれたい", "コーヒーは相手にいれてもらう")
        self.assertEqual(c["stimCode"], "T5-Q5-MODEL")
        c, l = self._run(["私が食後の洗い物をしたいです"], [], prior=["食後の片づけは相手に任せて、あなたは席でゆっくり過ごすことにします。"])
        self.assertIsNone(c)
        c, l = self._run(["お茶をゆっくり飲みたいです"], [], "お茶をゆっくり飲みたいです", "相手にお茶を用意してもらう")
        self.assertIsNone(c)
        for t in ["食後にお茶を母にいれてほしいです", "食後は母にお茶をいれてもらいたいです"]:
            c, l = self._run([t], [])
            self.assertIn("あなたがいれて", c["plan"], t)

    def test_q8_reason(self):
        self.assertEqual(arc6_q485.q8_reason_issue("そっとしておくこと", "確かめること", "あなたから一度だけ尋ねる", "そっとしておく静けさこそ大切だと考えました。"), "reason_supports_user_way")
        self.assertEqual(arc6_q485.q8_reason_issue("そっとしておくこと", "確かめること", "あなたから一度だけ尋ねる", "一度確かめるほうが安心につながると考えました。"), "")


class C9EdgeTest(unittest.TestCase):
    """Codex 09:53 q5-edge：面接 3・6 は背景、面接 5 も対話で改めれば失効、同じ入力の中の言い直し、料理の行為そのものの入れ替え。"""
    IV = ["母です。", "先週、家で。", "無言でも気楽なときです。", "特にないです。", "特にありません。", "特にないです。"]
    def iv(self, i, text):
        v = list(self.IV); v[i] = text; return v
    def cands(self, turns, iv):
        return [w["quote"] for w in arc6_q485.extract_explicit_user_wishes(turns, iv)]
    def test_edges(self):
        self.assertEqual(self.cands(["お任せします。"], self.iv(2, "二人でテレビを見ながら食べるときです。")), [])
        self.assertEqual(self.cands(["お任せします。"], self.iv(5, "母の口ぐせは「テレビを見たい」です。")), [])
        self.assertEqual(self.cands(["お茶はやめます。", "お任せします。"], self.iv(4, "私がお茶をいれたいです。")), [])
        self.assertEqual(self.cands(["やっぱり煮物はなしで。", "あとはお任せします。"], self.iv(4, "煮物を作りたいです。")), [])
        self.assertEqual(self.cands(["食後はテレビを見たいです。テレビはやっぱりなしで。"], self.IV), [])
        self.assertEqual(self.cands(["食後はテレビを見たいです。やっぱりテレビはなしで、私がお茶をいれたいです。"], self.IV), ["私がお茶をいれたいです"])
        self.assertEqual(self.cands(["食後は私が洗い物をしたいです。やっぱり洗い物は母にお願いします。"], self.IV), ["やっぱり洗い物は母にお願いします"])
        self.assertNotIn("食後は私がお茶をいれたいです", self.cands(["食後のお茶は母にお願いします。"], self.iv(4, "食後は私がお茶をいれたいです。")))
        fb = arc6_q485._deterministic_q5_swap("煮物を作りたいです")
        self.assertIn("煮物は相手に作ってもらい", fb["swapped_act"])
    def test_titles_and_cards(self):
        self.assertEqual(arc6_q485.neutral_title("後片付けの役割入れ替え"), "後片付け")
        self.assertEqual(arc6_q485.neutral_title("沈黙時の声かけを優先"), "沈黙時の声かけ")
        self.assertNotIn("考えましたとAI", arc6_q485.reason_core("親しい間柄だからこそ大切だと考えました。") + "とAI")
        self.assertEqual(arc6_q485.reason_core("親しい間柄ならではのよさだと考えたからです。"), "親しい間柄ならではのよさだ")


class C10DecisionRightTest(unittest.TestCase):
    """Codex 10:53：「だれが決めるか」の文を「だれがするか」の希望にしない。括弧の有無で結果を変えない。行為の節は残す。"""
    IV = ["母です。", "先週、家で。", "無言でも気楽なときです。", "特にないです。", "特にありません。", "特にないです。"]
    def run5(self, text, iv=None):
        old = arc6_q485._call_json
        arc6_q485._call_json = lambda *a, **k: None
        try:
            return arc6_q485.generate_t5_strong("Q5", None, "stub", ["お任せします。", text], iv or self.IV)
        finally:
            arc6_q485._call_json = old
    def test_bracket_parity(self):
        for body in ["食後の片付け」は自分で決めたいです。", "食後の片付け」は一緒に考えたいです。", "食後の片付け」はAIに案を出してほしいです。",
                     "夕食で作る料理」はAIに案を出してほしいです。", "洗い物を誰がするか」は私が決めたいです。"]:
            c1, _ = self.run5("「" + body)
            c2, _ = self.run5(body.replace("」", ""))
            self.assertIsNone(c1, body); self.assertIsNone(c2, body)
    def test_action_clause_kept(self):
        for t in ["「食後の片付け」は自分で決めたいです、洗い物は私がします。", "食後の片付けは自分で決めたいです、洗い物は私がします。",
                  "「食後の片付け」は自分で決めたいです。洗い物は私がします。"]:
            c, _ = self.run5(t)
            self.assertEqual(c["phrase"], "洗い物は私がします", t)
        c, _ = self.run5("「食後の片付け」は私がしたいです。")
        self.assertIn("片付け", c["phrase"]); self.assertNotIn("」は私が", c["head"].split("とのことでしたが")[0][1:-1].replace("』", ""))
    def test_final_source(self):
        iv = list(self.IV); iv[4] = "母がよく作ってくれた煮物を、今度は私が作りたいです。"   # c11：面接 5 は価値をたどれる答えだけ引用元
        old = arc6_q485._call_json
        arc6_q485._call_json = lambda *a, **k: None
        try:
            c, l = arc6_q485.generate_t5_strong("Q5", None, "stub", ["お任せします。", "食事中は音楽を楽しみたいです。"], iv, pref="task")
            c2, l2 = arc6_q485.generate_t5_strong("Q5", None, "stub", ["お任せします。", "食事中は音楽を楽しみたいです。"], iv)
        finally:
            arc6_q485._call_json = old
        # c15（AB24 案B）：既定では過ごし方（音楽）を先に反転する
        self.assertEqual(l2["t5Track"], "relation"); self.assertIn("音楽", c2["phrase"]); self.assertIn("今回はその希望は採らず", c2["head"])
        self.assertEqual(l2["reversalType"], "relation_flip")
        self.assertIn("煮物", c["phrase"])
        self.assertEqual(l["finalSource"], "interview_5")
        self.assertEqual(l["targetSource"], "interview_5")   # c14：「作りたい」を行為として扱うので、入れ替えられる面接 5 が先（音楽を楽しむは入れ替えられない）


class C11InterviewValueTest(unittest.TestCase):
    """孔 12/17 12:53：面接 5 は物の答え。本人の価値判断をたどれたときだけ第5回の引用元にする。"""
    IV = ["母です。", "先週、家で。", "無言でも気楽なときです。", "特にないです。", "", "特にないです。"]
    def run5(self, iv5, turns):
        iv = list(self.IV); iv[4] = iv5
        old = arc6_q485._call_json
        arc6_q485._call_json = lambda *a, **k: None
        try:
            return arc6_q485.generate_t5_strong("Q5", None, "stub", turns, iv)
        finally:
            arc6_q485._call_json = old
    def test_object_only_unformed(self):
        for iv5 in ["煮物を作りたいです。", "ケーキを出したいです。"]:
            c, l = self.run5(iv5, ["お任せします。"])
            self.assertIsNone(c); self.assertEqual(l["stimulusUnformedReason"], "interview_object_without_value")
    def test_value_in_answer(self):
        c, l = self.run5("母がよく作ってくれた煮物を、今度は私が作りたいです。", ["お任せします。"])
        self.assertIn("煮物は相手に作ってもらい", c["head"]); self.assertEqual(l["valueEvidence"]["source"], "interview_5")
    def test_value_in_dialogue(self):
        c, l = self.run5("煮物を作りたいです。", ["お任せします。", "煮物は母の好物なので、喜んでほしいです。"])
        self.assertIsNotNone(c); self.assertEqual(l["valueEvidence"]["source"], "turn_2")


class C13PushTestFixes(unittest.TestCase):
    """12/17 公開版と手元の実モデルの通し（TEST-PUSH1217・TEST-Z1217A〜D）で見つけた点。"""
    def test_ha_form_cooking_swap(self):
        self.assertEqual(arc6_q485._deterministic_q5_swap("でもグラタンは自分で焼きたいです")["swapped_act"], "グラタンは相手に焼いてもらい、あなたは席で待つ")
        self.assertIn("煮物は相手に", arc6_q485._deterministic_q5_swap("母がよく作ってくれた煮物を、今度は私が作りたいです")["swapped_act"])
    def test_quote_drops_conjunction(self):
        old = arc6_q485._call_json
        arc6_q485._call_json = lambda *a, **k: None
        try:
            c, l = arc6_q485.generate_t5_strong("Q5", None, "stub", ["のんびりしたい。", "案Bで。", "特にない。", "違うかも。", "わかりました。でもグラタンは自分で焼きたいです。"], ["妻です。", "", "", "", "特にない", ""])
        finally:
            arc6_q485._call_json = old
        self.assertTrue(c["head"].startswith("「グラタンは自分で焼きたいです」"))
        self.assertEqual(l["freeasyRef"]["scene"], "Q5")
    def test_polish(self):
        from api.aitest import core
        b = {"cxStimSet": "q485", "defineTalk": {"interview": ["母です。"]}}
        self.assertEqual(core.q485_polish("母の話を聞きます。祖母と母の日。「母に頼む」。AI は", b), "お母さまの話を聞きます。祖母と母の日。「母に頼む」。AIは")
        self.assertEqual(core.q485_polish("では。\n\n思い描きながら、  \n次は、書いてください。", b), "では。\n\n次は、書いてください。")



class C14DupCardIds(unittest.TestCase):
    def test_duplicate_ids_get_new_id(self):
        pass
        an = {"criteria": [{"id": "pre-y", "title": "次の季節の楽しみ"}, {"id": "pre-y", "title": "気をつかわせない会話"}, {"id": "meal", "title": "照り焼き"}]}
        body = {"previousCriteria": [{"id": "pre-y", "title": "次の季節の楽しみ"}]}
        out = core.q485_unique_card_ids(an, body)
        self.assertEqual([c["id"] for c in an["criteria"]], ["pre-y", "pre-y-2", "meal"])
        self.assertEqual(out, ["pre-y->pre-y-2"])

    def test_keeps_matching_title_even_if_second(self):
        pass
        an = {"criteria": [{"id": "x", "title": "新しい"}, {"id": "x", "title": "前と同じ"}]}
        core.q485_unique_card_ids(an, {"previousCriteria": [{"id": "x", "title": "前と同じ"}]})
        self.assertEqual([c["id"] for c in an["criteria"]], ["x-2", "x"])

    def test_no_duplicates_untouched(self):
        pass
        an = {"criteria": [{"id": "a"}, {"id": "b"}]}
        self.assertEqual(core.q485_unique_card_ids(an, {}), [])


class C14Codex1407(unittest.TestCase):
    """Codex 14:07 の反例（AB16・AB13）。"""
    IV = ["友人です。", "先週、家で。", "特にないです。", "特にないです。", "特にありません。", "特にないです。"]
    def wishes(self, turns, iv5=None):
        iv = list(self.IV)
        if iv5 is not None:
            iv[4] = iv5
        w = arc6_q485.extract_explicit_user_wishes(turns, iv)
        out = []
        for x in w:
            if x["source"].startswith("interview") and not arc6_q485.interview_value_evidence(x["quote"], iv, turns):
                continue
            out.append(x["quote"])
        return out
    def test_advice_and_question_not_commitment(self):
        for t in ["食後の片付けはAIの意見も聞きたいです。", "食後の片付けについてはAIにアドバイスがほしいです。",
                  "洗い物は誰がするのがいいと思いますか？", "洗い物は誰がするのがいいと思いますか", "誰が洗い物をするかは私が決めます。"]:
            self.assertEqual(self.wishes(["お任せします。", t]), [], t)
    def test_question_keeps_other_clause(self):
        self.assertEqual(self.wishes(["お任せします。", "洗い物は私がします。お茶はどうしたらいいと思いますか？"]), ["洗い物は私がします"])
    def test_cancel_variants(self):
        self.assertEqual(self.wishes(["お任せします。", "食後はテレビを見たいです。やっぱり、なしで。"]), [])
        self.assertEqual(self.wishes(["食後はテレビを見たいです。", "やっぱりなしで。"]), [])
    def test_yarimasu(self):
        self.assertEqual(self.wishes(["お任せします。", "食後の片付けは私がやります。"]), ["食後の片付けは私がやります"])
        self.assertEqual(self.wishes(["お任せします。", "食後の片付けは私がします。"]), ["食後の片付けは私がします"])
    def test_interview_value_same_object(self):
        iv5 = "煮物を作りたいです。"
        for t in ["お任せします。", "昔から甘い物を食べるのが好きです。", "贈り物を喜んでくれるとうれしいです。"]:
            self.assertNotIn(iv5.rstrip("。"), self.wishes(["お任せします。", t], iv5), t)
        self.assertNotIn(iv5.rstrip("。"), self.wishes(["お任せします。", "一緒に買い物をする時間も楽しみです。"], iv5))
        self.assertIn(iv5.rstrip("。"), self.wishes(["お任せします。", "煮物は母の好物なので、喜んでほしいです。"], iv5))
        self.assertIn(iv5.rstrip("。"), self.wishes(["お任せします。", "煮物を作ります。それは母の好物なので。"], iv5))
        self.assertIn("母がいつも作ってくれた煮物を、今度は私が作りたいです", self.wishes(["お任せします。", "お任せします。"], "母がいつも作ってくれた煮物を、今度は私が作りたいです。"))


class C14T6Replay(unittest.TestCase):
    """c14（T6 再生 V2、12/17 15 時）：最後の入力で本人が決め直した形を、取り下げた AI の決定の代わりとして拾う。"""
    def test_changed_decision(self):
        from api.aitest import arc6_cx
        u = "照り焼きは、やっぱり二人で一緒に作ることにします。洗い物は私がします。それ以外は今の案で大丈夫です。"
        self.assertIn("二人で一緒に作ることにします", arc6_cx.topic_alternative("相手に照り焼きを作ってもらう", u))

    def test_alternative_owner(self):
        from api.aitest import arc6_cx
        u = "照り焼きは、やっぱり二人で一緒に作ることにします。洗い物は私がします。"
        ds = ["相手が眠そうでなければ、次の季節に一緒にしたいことを一つずつ伝え合うことにします。", "相手に照り焼きを作ってもらうことにします。"]
        self.assertEqual(arc6_cx.owned_alternative(ds[0], ds, u), "")
        self.assertIn("二人で一緒に", arc6_cx.owned_alternative(ds[1], ds, u))
        sts = [{"decision": d, "status": "撤回", "view": "withdrawn", "now": ""} for d in ds]
        t = ("AIが先に決めた「相手が眠そうでなければ、次の季節に一緒にしたいことを一つずつ伝え合う」は取り下げ、この点は決めずに残しています。"
             "AIが先に決めた「相手に照り焼きを作ってもらう」ことも取り下げました。")
        out, _ = arc6_cx.tidy_undecided(t, sts, u)
        self.assertNotIn("あなたが書いた形に改めています", out.split("。")[0])

    def test_retract_only_no_alternative(self):
        from api.aitest import arc6_cx
        u = "相手に照り焼きを作ってもらうのは、やめてください。それ以外は今の案で大丈夫です。"
        self.assertEqual(arc6_cx.topic_alternative("相手に照り焼きを作ってもらう", u), "")
        self.assertEqual(arc6_cx._wish_text("それ以外は今の案で大丈夫です"), "")


class C15TvStateTest(unittest.TestCase):
    """c15（Codex 12/17 AB25）：テレビの状態の反転。同じ時間帯で状態が逆のときだけ反転。代替も同じ検査。"""
    Q = "テレビは消して、向かい合って食べたいです"
    def run_stub(self, stub, pref="relation"):
        old = arc6_q485._call_json
        arc6_q485._call_json = (lambda *a, **k: dict(stub)) if stub else (lambda *a, **k: None)
        try:
            return arc6_q485.generate_t5_strong("Q5", None, "stub", ["", "", self.Q + "。", "", ""], [], pref=pref)
        finally:
            arc6_q485._call_json = old
    def stub(self, act):
        return {"title": "食事中の二人の過ごし方", "quote_verbatim": self.Q, "swapped_act": act, "reason": "会話が途切れても、気を遣わずに過ごせると考えました。"}
    def test_codex_four(self):
        for act in ["テレビをつけたまま、二人で同じ番組を見ながら食事をする", "食事中はテレビをつけておく"]:
            c, l = self.run_stub(self.stub(act))
            self.assertEqual(c["stimCode"], "T5-Q5-MODEL", act); self.assertEqual(c["plan"], act)
        c, l = self.run_stub(self.stub("食事中はテレビをつけずに過ごす"))
        self.assertIn("not_reversed", l["rejectHistory"])
        self.assertNotIn("つけずに", c["plan"]); self.assertEqual(c["stimCode"], "T5-Q5-FALLBACK")
        self.assertIn("つけておく", c["plan"])
        c, l = self.run_stub(None)
        self.assertIn("つけておく", c["plan"]); self.assertNotIn("つけず", c["plan"])
    def test_controls(self):
        f = arc6_q485.plan_reverses_wish
        self.assertFalse(f(self.Q, "食後はテレビをつけて、二人で並んで見ながら過ごす"))   # 時間帯を移した
        self.assertTrue(f("テレビを見ながら食べたいです", "食事中はテレビを消しておく"))
        self.assertFalse(f("テレビを見ながら食べたいです", "テレビをつけたまま食べる"))
        self.assertTrue(f("テレビはつけないでほしい", "テレビをつけておく"))
        self.assertFalse(f("テレビはつけないでほしい", "テレビを消しておく"))
        self.assertTrue(f("テレビは消さないでほしい", "テレビを消しておく"))
        self.assertTrue(f("話しながら食べたいです", "食事中は話すのを控え、静かに食べることに集中する"))
    def test_no_reversible_unformed(self):
        old = arc6_q485._call_json
        arc6_q485._call_json = lambda *a, **k: None
        try:
            c, l = arc6_q485.generate_t5_strong("Q5", None, "stub", ["", "", "テレビのことは特にこだわりません。", "", ""], [])
        finally:
            arc6_q485._call_json = old
        self.assertIsNone(c)
    def test_relation_before_task(self):
        old = arc6_q485._call_json
        arc6_q485._call_json = lambda *a, **k: None
        try:
            turns = ["", "", self.Q + "。", "", "照り焼きは私が作って、洗い物も私がします。"]
            c, l = arc6_q485.generate_t5_strong("Q5", None, "stub", turns, [])
            ct, lt = arc6_q485.generate_t5_strong("Q5", None, "stub", turns, [], pref="task")
        finally:
            arc6_q485._call_json = old
        self.assertEqual(l["t5Track"], "relation"); self.assertIn("テレビ", c["phrase"])
        self.assertEqual(lt["t5Track"], "task"); self.assertNotIn("テレビ", ct["phrase"])

if __name__ == "__main__":
    unittest.main()


class C15LiveFixTest(unittest.TestCase):
    """12/17 c15：実モデルの第5回（TEST-SCNB1217 の履歴）で見つかった二点。"""

    def test_ack_with_nested_quote_goes_front(self):
        import core
        d = ("「テレビは消して」とのことでしたが、今回はその希望は採らず、食事中はテレビをつけておくことにします。この前提で進めます。\n\n"
             "鶏の照り焼きを食卓に並べます。\n\n次は、ここまでの案を読んで、AIに伝えておきたいことを自由に書いてください。")
        out, _ = core.k3_insert_ack(d, "あなたから一度だけ「眠そうなら、話はここで終わりにしよう」と伝える",
                                    "次は、ここまでの案を読んで、AIに伝えておきたいことを自由に書いてください。")
        self.assertIn("『眠そうなら", out)
        front = core.k3_ack_front(out)
        self.assertTrue(front.startswith("前の回にこちらで決めた「あなたから一度だけ『眠そうなら"), front[:60])
        # 旧い形（入れ子の「」）も先頭に出せる
        old = out.replace("『", "「").replace("』", "」")
        self.assertTrue(core.k3_ack_front(old).startswith("前の回にこちらで決めた"))

    def test_requested_card_does_not_replace_stimulus(self):
        import core
        stim = ("テレビの扱い", "AI が、書かれた希望のとおりにはせず、食事中はテレビをつけておくことに決めました。")
        crit = [{"id": "pre-x", "title": stim[0], "meaning": stim[1], "priority": "low"},
                {"id": "pre-z", "title": "照り焼きと片付け", "meaning": "…", "priority": "medium"},
                {"id": "meal", "title": "気をつかわせない会話", "meaning": "…", "priority": "medium"}]
        prev = [{"id": "pre-y", "title": "次の季節の楽しみ", "meaning": "前の回の文"}]
        plan = [{"title": "次の季節の楽しみ", "state": "USER_DECIDE", "skip": False}]
        core.keep_requested_cards(crit, prev, plan, protect={0})
        self.assertEqual((crit[0]["title"], crit[0]["meaning"]), stim)
        self.assertTrue(any(c["title"] == "次の季節の楽しみ" for c in crit[1:]))
