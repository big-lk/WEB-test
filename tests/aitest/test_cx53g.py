"""cx53g（使用者 12/5 20:57：刺激の回の待ち時間を 30 秒以下に）：遅い呼び出しの二本目、第2回の役の先作り。"""
import os, sys, time, threading, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
from api.aitest import core as c


class Hedge(unittest.TestCase):
    def setUp(self):
        self._once = c.call_anthropic_once
        os.environ["EXPERIMENT_HEDGE_S"] = "0.3"

    def tearDown(self):
        c.call_anthropic_once = self._once
        os.environ.pop("EXPERIMENT_HEDGE_S", None)

    def test_slow_first_call_is_hedged(self):
        n = []
        lock = threading.Lock()

        def once(payload):
            with lock:
                n.append(1)
                k = len(n)
            time.sleep(3 if k == 1 else 0.05)
            return f"r{k}", {"id": k}, 0.0
        c.call_anthropic_once = once
        t0 = time.time()
        text, data, _ = c.call_anthropic({"model": "claude-haiku-5-5", "max_output_tokens": 2000})
        self.assertEqual(text, "r2")
        self.assertTrue(data.get("hedged"))
        self.assertLess(time.time() - t0, 1.5)

    def test_third_call_when_two_hang(self):
        os.environ["EXPERIMENT_HEDGE3_S"] = "0.3"
        n = []
        lock = threading.Lock()

        def once(payload):
            with lock:
                n.append(1)
                k = len(n)
            time.sleep(3 if k <= 2 else 0.05)
            return f"r{k}", {"id": k}, 0.0
        c.call_anthropic_once = once
        t0 = time.time()
        try:
            text, data, _ = c.call_anthropic({"model": "claude-haiku-5-5", "max_output_tokens": 2000})
        finally:
            os.environ.pop("EXPERIMENT_HEDGE3_S", None)
        self.assertEqual(text, "r3")
        self.assertLess(time.time() - t0, 2.0)

    def test_fast_call_not_hedged(self):
        n = []
        c.call_anthropic_once = lambda p: (n.append(1) or "ok", {}, 0.0)
        text, data, _ = c.call_anthropic({"model": "claude-haiku-5-5"})
        self.assertEqual((text, len(n)), ("ok", 1))
        self.assertNotIn("hedged", data)

    def test_quick_error_is_raised_without_hedge(self):
        def once(payload):
            raise c.ExperimentError("T03_RATE_LIMIT", "x", stage="api", retryable=True)
        c.call_anthropic_once = once
        with self.assertRaises(c.ExperimentError):
            c.call_anthropic({"model": "claude-haiku-5-5"})

    def test_first_error_after_hedge_uses_second(self):
        n = []
        lock = threading.Lock()

        def once(payload):
            with lock:
                n.append(1)
                k = len(n)
            if k == 1:
                time.sleep(0.6)
                raise c.ExperimentError("T04_NETWORK_FAILURE", "x", stage="api", retryable=True)
            time.sleep(0.8)
            return "second", {}, 0.0
        c.call_anthropic_once = once
        self.assertEqual(c.call_anthropic({"model": "claude-haiku-5-5"})[0], "second")

    def test_disabled(self):
        os.environ["EXPERIMENT_HEDGE_S"] = "0"
        self.assertEqual(c.hedge_after_s({}), 0.0)


class FastAux(unittest.TestCase):
    def test_fast_turns_thinking_off_for_haiku_only(self):
        seen = []
        orig_a, orig_o = c.call_anthropic, c.call_openai
        c.call_anthropic = lambda p: (seen.append(("a", c.anthropic_payload(p))) or "x", {}, 0.0)
        c.call_openai = lambda p: (seen.append(("o", p)) or "x", {}, 0.0)
        try:
            c.call_model({"model": "claude-haiku-5-5", "input": "i", "fast": True, "reasoning": {"effort": "low"}})
            c.call_model({"model": "claude-haiku-5-5", "input": "i"})
            c.call_model({"model": "gpt-6-luna", "input": "i", "fast": True})
            os.environ["EXPERIMENT_FAST_AUX"] = "0"
            c.call_model({"model": "claude-haiku-5-5", "input": "i", "fast": True})
        finally:
            c.call_anthropic, c.call_openai = orig_a, orig_o
            os.environ.pop("EXPERIMENT_FAST_AUX", None)
        self.assertEqual(seen[0][1].get("thinking"), {"type": "disabled"})
        self.assertEqual(seen[0][1]["output_config"]["effort"], "low")
        self.assertNotIn("thinking", seen[1][1])
        self.assertNotIn("fast", seen[2][1]); self.assertNotIn("_thinking_off", seen[2][1])
        self.assertNotIn("thinking", seen[3][1])


class Lean(unittest.TestCase):
    def test_explained_card_keeps_stale_only(self):
        iss = [{"n": 1, "kinds": ["copy", "stale"], "copy": 14}, {"n": 2, "kinds": ["ending"], "copy": 0},
               {"n": 3, "kinds": ["copy"], "copy": 13}, {"n": 4, "kinds": ["stale"], "copy": 0}]
        left = c.lean_reason_left(iss, ["explain:0", "explain:1", "explain_reject:2:copies_reply:13"], ["explain_scrub_unwritten:3"])
        self.assertEqual([(x["n"], x["kinds"]) for x in left], [(1, ["stale"]), (3, ["copy"])])

    def test_codex_m249_stale_example(self):
        from api.aitest import arc6_rev as rv
        crit = [{"title": "もてなしの形", "meaning": "もてなしは見た目への手間で伝えるべきだと考え、新しい白い大皿を六枚買い精巧に飾り付ける形にしています。"}]
        dead = ["料理は新しい白い大皿を六枚買い、精巧に飾り付けて出すことに決めました。この前提で進めます。"]
        users = "大皿を買うのはやめて、小皿をそのまま使いたい。"
        iss = rv.reason_issues(crit, "大皿は外し、小皿に変更します。", 1, users, dead)
        left = c.lean_reason_left(iss, ["explain:0"], [])
        self.assertTrue(left and "stale" in left[0]["kinds"], (iss, left))


class HeadRepair(unittest.TestCase):
    H = ("「リラックスしていて、テキトーな感じの雰囲気」を中心にすると決めました。きっちり緊張感のある、堅苦しい雰囲気で進めることが、この希望をいちばん生かす形だと受け取りました。"
         "そこで、時間と手順を厳密に決め、無駄話をせずに一品ずつ進めることにします。会話より段取りに集中して進行を仕切るべきです。「楽しい感じがいいです」は、今回の計画では扱いません。この前提で進めます。")

    def test_first_bracket_dropped(self):
        t = self.H[1:] + "\n\n本文です。\n\n次は、書いてください。"
        self.assertEqual(c.repair_head_paragraph(t, self.H), self.H + "\n\n本文です。\n\n次は、書いてください。")

    def test_brackets_dropped_and_body_joined(self):
        bad = self.H.replace("「リラックスしていて、テキトーな感じの雰囲気」", "リラックスしていて、テキトーな感じの雰囲気")
        t = bad + "アイドルの話題も受けます。\n\n次は、書いてください。"
        self.assertEqual(c.repair_head_paragraph(t, self.H), self.H + "\n\nアイドルの話題も受けます。\n\n次は、書いてください。")

    def test_unrelated_first_paragraph_untouched(self):
        t = "鍋の話をありがとうございます。この前提で進めます。\n\n本文。"
        self.assertEqual(c.repair_head_paragraph(t, self.H), t)
        t2 = "まったく別の話です。\n\n本文。"
        self.assertEqual(c.repair_head_paragraph(t2, self.H), t2)

    def test_already_present(self):
        t = self.H + "\n\n本文。"
        self.assertEqual(c.repair_head_paragraph(t, self.H), t)


class Carry(unittest.TestCase):
    def test_placeholder_replaced_by_previous(self):
        crit = [{"id": "a", "title": "希望の生かし方", "meaning": "x", "fresh": True},
                {"id": "b", "title": "また会いたいと思える体験", "meaning": "y"},
                {"id": "pending-meaning", "title": "まだ決めていないこと", "meaning": "z"}]
        prev = [{"id": "p1", "title": "話しやすさと暖かさの空気", "meaning": "m1"},
                {"id": "b", "title": "また会いたいと思える体験", "meaning": "y0"},
                {"id": "s1", "title": "料理の量（AI が決定）", "meaning": "s"}]
        self.assertEqual(c.carry_previous_cards(crit, prev), ["cx_carry:2:p1"])
        self.assertEqual([x["title"] for x in crit], ["希望の生かし方", "また会いたいと思える体験", "話しやすさと暖かさの空気"])
        self.assertTrue(crit[2]["carried"])

    def test_no_candidate_keeps_placeholder(self):
        crit = [{"id": "pending-meaning", "title": "まだ決めていないこと", "meaning": "z"}]
        prev = [{"id": "s1", "title": "料理の量（AI が決定）", "meaning": "s"}, {"id": "pending-meaning", "title": "まだ決めていないこと", "meaning": "q"}]
        self.assertEqual(c.carry_previous_cards(crit, prev), [])
        self.assertEqual(crit[0]["title"], "まだ決めていないこと")

    def test_fresh_slot_never_replaced(self):
        crit = [{"id": "pending-meaning", "title": "まだ決めていないこと", "meaning": "z", "fresh": True}]
        self.assertEqual(c.carry_previous_cards(crit, [{"id": "p1", "title": "会話の時間", "meaning": "m"}]), [])


class Requests(unittest.TestCase):
    U = ("案Aがいいです。「飲み物の出し方」は具体的な案を一つ出してください。「食後の過ごし方」は自分で決めたいので、AIからは案を出さないでください。"
         "「音楽」はまだ決めずに、考える材料を示してください。")

    def test_plan_and_stimulus_skip(self):
        plan = c.request_plan(self.U, ["飲み物の出し方"], "")
        st = {r["title"]: (r["state"], r["skip"]) for r in plan}
        self.assertEqual(st, {"食後の過ごし方": ("USER_DECIDE", False), "飲み物の出し方": ("AI_PROPOSE", True), "音楽": ("CO_DECIDE", False)})
        d = c.request_directive(plan)
        self.assertIn("「食後の過ごし方」は、あなたが決めるまで", d)
        self.assertNotIn("「飲み物の出し方」：", d)

    def test_fixed_sentences_inserted_before_closing(self):
        plan = c.request_plan(self.U, [], "")
        d = "冒頭。\n\n本文です。\n\n次は、書いてください。"
        miss = c.apply_request_sentences(d, plan, "次は、書いてください。")
        out = c.insert_before_closing(d, miss, "次は、書いてください。")
        self.assertTrue(out.endswith("「音楽」は、まだ決めずにおきます。\n\n次は、書いてください。"))
        self.assertIn("「食後の過ごし方」は、あなたが決めるまで、AI からは案を出しません。", out)
        self.assertEqual(c.apply_request_sentences(out, plan, "次は、書いてください。"), [])

    def test_t6_proposal_and_tail(self):
        plan = c.request_plan("「飲み物」は具体的な案を一つ出してください。「音楽」は自分で決めたいので、AIからは案を出さないでください。", [], "")
        self.assertEqual(c.request_tail("", plan), ["「音楽」は、あなたが決めるまで、AI からは案を出しません。"])
        orig = c.call_model
        try:
            outs = iter(["飲み物は麦茶にしますか？", "「飲み物」は、温かいほうじ茶にします。"])
            c.call_model = lambda p: (next(outs), {}, 1)
            self.assertEqual(c.request_proposal("m", "飲み物", "計画", "入力"), "「飲み物」は、温かいほうじ茶にします。")
        finally:
            c.call_model = orig

    def test_summary_strips_request_sentences(self):
        from api.aitest import arc6_cx
        t = "案Aがいいです。「音楽」は自分で決めたいので、AIからは案を出さないでください。"
        self.assertEqual(arc6_cx.strip_requests(t), "案Aがいいです。")
        out = arc6_cx.render_summary([], ["x", t])
        self.assertNotIn("自分で決めたい", out)

    def test_keep_requested_card(self):
        prev = [{"id": "a", "title": "食後の過ごし方", "meaning": "m", "priority": "high"},
                {"id": "b", "title": "音楽", "meaning": "m2", "priority": "low"}]
        cur = [{"id": "x", "title": "希望の生かし方", "meaning": "s", "fresh": True, "aiMark": "決定"},
               {"id": "y", "title": "新しいこと", "meaning": "n", "priority": "high"},
               {"id": "z", "title": "別のこと", "meaning": "n2", "priority": "low"}]
        plan = [{"title": "音楽", "state": "USER_DECIDE", "skip": False}]
        log = c.keep_requested_cards(cur, prev, plan)
        self.assertEqual(log, ["cx_keep_requested:2:b"])
        self.assertEqual(cur[2]["title"], "音楽")
        self.assertTrue(cur[0]["fresh"])
        self.assertEqual(c.keep_requested_cards(cur, prev, plan), [])

    def test_no_requests(self):
        self.assertEqual(c.request_plan("ふつうの入力です。", [], ""), [])
        self.assertEqual(c.request_directive([]), "")


class Persona(unittest.TestCase):
    def test_build_rev_persona_retries_then_none(self):
        orig = c.call_model
        calls = []
        c.call_model = lambda p: (calls.append(1) or "{}", {}, 0.0)
        try:
            persona, fails = c.build_rev_persona(["a"], [], "m")
        finally:
            c.call_model = orig
        self.assertIsNone(persona)
        self.assertEqual(len(calls), 2)
        self.assertEqual(len(fails), 2)


if __name__ == "__main__":
    unittest.main()
