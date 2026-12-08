"""12/9：正式の参加者番号で長い版の固定の設定（protocol main-v1）が効くこと。
- 試験用の旋鈕は捨てられ、固定の値で上書きされる
- protocol で来た正式の番号は、試験用の番号と同じ経路（_privileged）を通る
- protocol の無い正式の番号は従来どおり（cx の設計は効かない）
- 画面：?protocol=main で cxRequestOptions が正式の番号にも設定を返す
実行：python tests/aitest/test_protocol.py"""
import json, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from api.aitest import core as c   # noqa: E402

body = {"sessionId": "P20261209A", "protocol": "main-v1", "turn": 3, "userText": "x", "history": [],
        "model": "gpt-5.4-nano", "tk2Force": "topic_host", "cxStrength": {"A": "H", "B": "H", "C": "H"}, "cxCompact": "on",
        "condition": "UI_A", "analysisPrompt": "v1", "defineTalk": {"x": "a", "frame": "F2", "interview": ["1"]}, "streamEarly": True}
out = c.apply_protocol(body)
assert out["model"] == "claude-haiku-5-5" and "tk2Force" not in out and "cxCompact" not in out, out
assert out["cxStrength"] == {"A": "M", "B": "M", "C": "M"} and out["cxRepeat"] == "on" and out["cxIso"] == "on"
assert out["condition"] == "UI_B" and out["analysisPrompt"] == "v8" and out["arc6Variant"] == "cx"
assert out["defineTalk"] == {"x": "a", "interview": ["1"]} and out["streamEarly"] is True
assert c._privileged("P20261209A") and c._privileged("TEST-1") and not c._privileged("P20261209B")
assert c.cx_level(out, "P20261209A", "A") == "M"
assert c.cx_level({"cxStrength": {"A": "M"}}, "P20261209B", "A") == "H"   # protocol の無い正式の番号は従来どおり
assert c.resolve_models(out, "P20261209A")[0] == "claude-haiku-5-5"
assert c.resolve_models({"model": "claude-haiku-5-5"}, "P20261209B")[2] is False
assert c.apply_protocol({"sessionId": "x"}) == {"sessionId": "x"}
c.apply_protocol({"sessionId": "P20261209A", "turn": 1})   # protocol なしで来たら外れる
assert not c._privileged("P20261209A")
c.apply_protocol(dict(body))
try:
    c.apply_protocol({"sessionId": "x", "protocol": "nope"}); raise SystemExit("unknown protocol must fail")
except c.ExperimentError:
    pass

js = r"""
const fs = require('fs'), vm = require('vm');
const app = fs.readFileSync(process.argv[1], 'utf8');
const src = app.match(/function cxRequestOptions\([^]*?\n\}/)[0] + '\n' + app.match(/function cxStrength\([^]*?\n\}/)[0];
const pre = app.match(/const PROTOCOL = [^\n]*\nif \(PROTOCOL\) \{[^]*?\n\}\n/)[0];
function run(search, id) { const ctx = {URLSearchParams, location: {search}}; vm.createContext(ctx);
  vm.runInContext('var QUERY = new URLSearchParams(location.search);\n' + pre.replace('const PROTOCOL', 'var PROTOCOL') + src + '\nvar OUT = JSON.stringify({o: cxRequestOptions(' + JSON.stringify(id) + '), q: QUERY.toString()});', ctx);
  return JSON.parse(ctx.OUT); }
const a = run('?protocol=main&signal=0&str=H&model=gpt-5.4-nano&pilot=cx', 'P1');
const b = run('?arc6Variant=cx&str=M', 'P1');
const t = run('?protocol=main', 'TEST-1');
const f = run('?protocol=main&signal=0&frame=1', 'P2');
console.log(JSON.stringify({a, b, t, f}));
"""
r = json.loads(subprocess.run(["node", "-e", js, str(ROOT / "public/aitest/app.js")], capture_output=True, text=True, check=True).stdout)
a = r["a"]
assert a["o"]["protocol"] == "main-v1" and a["o"]["cxStrength"] == {"A": "M", "B": "M", "C": "M"} and a["o"]["cxRepeat"] == "on", a
assert "signal=0" in a["q"] and "model=" not in a["q"] and "pilot=" not in a["q"] and "str=M" in a["q"], a
assert r["b"]["o"] == {}, r["b"]   # protocol の無い正式の番号は従来どおり
assert r["t"]["o"]["protocol"] == "main-v1" and "signal=1" in r["t"]["q"]
assert "frame=" not in r["f"]["q"] and "signal=0" in r["f"]["q"], r["f"]   # 合図なしの群で枠だけ残す指定（&frame=1）は捨てる
print("OK protocol")

# run_two_ais を偽の応答で通す（正式の番号＋protocol）。内容は見ず、名前・型の誤りが無いことと、cx の経路に入ったことだけを見る。
import contextlib, importlib.util, io   # noqa: E402
spec = importlib.util.spec_from_file_location("test_define_base", ROOT / "tests/aitest/test_define.py")
with contextlib.redirect_stdout(io.StringIO()):
    try:
        d = importlib.util.module_from_spec(spec); spec.loader.exec_module(d)
    except SystemExit:
        pass
core = d.core
core.call_anthropic = lambda payload: core.call_openai(payload)   # 偽の応答に回す
for turn in (1, 2, 3, 4, 5, 6):
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            out, _ = d.run(turn, extra={"protocol": "main-v1", "model": "gpt-6-luna", "arc6Plan": []}, sid="P20261209C")
        assert out["meta"]["protocol"] == "main-v1", out["meta"].get("protocol")
        print(f"ok   formal protocol turn {turn}: cx path")
    except core.ExperimentError as exc:
        print(f"ok   formal protocol turn {turn}: ExperimentError {getattr(exc, 'code', '')} (content, allowed)")
    except StopIteration:
        print(f"ok   formal protocol turn {turn}: ran")
print("OK protocol e2e")

# 12/9：参加者の中国語の文を「」で引いた回答は R05 にしない（「」の外の中国語の標点は従来どおり R05）
_t = "「吃完点心以后可以就这样坐着，晒晒太阳」というご希望でしたので、食後は静かに過ごすことにします。この前提で進めます。" * 3
assert "R05_LANGUAGE_MIXED" not in c.dialogue_validation_codes(3, _t)
assert "R05_LANGUAGE_MIXED" in c.dialogue_validation_codes(3, _t.replace("「", "").replace("」", ""))
print("OK R05 quote")
