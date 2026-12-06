"""cx53v（12/6 使用者：回答を先に出し、カードは後から）と cx53u（「自分で決める」の事柄を刺激が決めない）の確かめ。偽の応答だけ。
実行：python tests/aitest/test_cx53v.py"""
import contextlib, importlib.util, io, json, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location("test_define_base", ROOT / "tests/aitest/test_define.py")
with contextlib.redirect_stdout(io.StringIO()):
    try:
        d = importlib.util.module_from_spec(spec); spec.loader.exec_module(d)
    except SystemExit:
        pass
core = d.core
from api.aitest import arc6_rev as rv   # noqa: E402

fails = []


def check(name, cond, detail=""):
    print(("ok   " if cond else "FAIL ") + name + ("" if cond else f"  {detail}"))
    if not cond:
        fails.append(name)


# 1) 先に送る回答は、最後に返す回答と同じ（第2回、刺激なし）
got = []
orig = core.run_two_ais
core.run_two_ais = lambda body, on_early=None: orig(body, on_early=lambda p: got.append(p))
try:
    with contextlib.redirect_stdout(io.StringIO()):
        out, _ = d.run(2, extra={"arc6": "takeover", "arc6Variant": "cx", "t3Pick": "takeover", "t3Mode": "claim", "cxRepeat": "on", "cxRev": "off"},
                       sid="SIMTEST-early")
    check("early: sent once", len(got) == 1, got)
    check("early: same text as the final reply", got and got[0]["dialogue"] == out["dialogue"], (got[0]["dialogue"][:60] if got else "", out["dialogue"][:60]))
    check("early: time recorded in stageMs", isinstance(out["meta"]["arc6"]["stageMs"].get("early"), int))
except core.ExperimentError as exc:
    print(f"ok   early: ExperimentError {exc.code} (content, allowed)")
finally:
    core.run_two_ais = orig

# 2) 流れの書き方：先に 1 行、最後の結果も同じ流れの行で
class FakeHandler(core.Handler):
    def __init__(self):
        self.wfile = io.BytesIO(); self.sent = []
    def send_response(self, code, message=None): self.sent.append(code)
    def send_header(self, k, v): pass
    def end_headers(self): pass

h = FakeHandler()
h.ndjson_write({"type": "early", "dialogue": "回答"})
h.send_json(200, {"dialogue": "回答", "analysis": {}})
lines = [json.loads(x) for x in h.wfile.getvalue().decode("utf-8").splitlines()]
check("stream: two lines, early then final", [x["type"] for x in lines] == ["early", "final"] and h.sent == [200], lines)
h2 = FakeHandler()
h2.send_json(200, {"dialogue": "x"})
check("no early: plain JSON as before", json.loads(h2.wfile.getvalue().decode("utf-8")) == {"dialogue": "x"})

# 3) 「自分で決める」の事柄を決めた刺激の案は拒否する
check("self-decided: hit", rv.self_decided_hit(4, {"matter": "お礼の言葉を伝える場面の進め方", "plan": "挨拶文を紙に印刷して読み上げる"},
                                               ["お礼の言葉を伝える場面の進め方"]) != "")
check("self-decided: other matter passes", rv.self_decided_hit(4, {"matter": "食後の片付け", "plan": "二人で皿を洗う"}, ["帰りの次の約束につなげる"]) == "")
p = rv.stimulus_payload("m", 4, ["入力"], [], {"persona": "役", "rules": ["a"], "profile": []}, avoid=["お礼の言葉を伝える場面の進め方"])
check("self-decided: told to the generator", "自分で決める" in p["input"] and "お礼の言葉を伝える場面の進め方" in p["input"])
sys.exit(1 if fails else 0)
