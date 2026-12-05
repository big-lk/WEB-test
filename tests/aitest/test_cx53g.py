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
