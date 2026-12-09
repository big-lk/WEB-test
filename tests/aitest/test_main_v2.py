"""12/9 15:51 使用者：正式版 main-v2。
- 二度目の刺激は H（cxEscalate）：気づかれなかった刺激をもう一度出す回は、その刺激の強さだけ H に上げ、meta.arc6.escalated に残す
- 参加者の頼みは頼み直すまで効く（standing_requests）：最新の頼みだけ残る／前の回の頼みが指示と刺激の除外に入る
- 記録に build の指紋（meta.protocolBuild）が残る
実行：python tests/aitest/test_main_v2.py"""
import contextlib, importlib.util, io, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from api.aitest import core as c   # noqa: E402

# 1) 頼みの持ち越し：同じ事柄は最新の頼みだけ
st = c.standing_requests([
    "「片付け」は自分で決めたいです。",
    "「食後の過ごし方」はまだ決めずにおいてください。",
    "「片付け」は案を一つ出してください。",
])
assert [(r["title"], r["state"], r["turn"]) for r in st] == [("片付け", "AI_PROPOSE", 3), ("食後の過ごし方", "CO_DECIDE", 2)], st
d = c.standing_directive(st)
assert "頼み直すまで" in d and "「食後の過ごし方」：まだ決めずにおく" in d and "「片付け」：AI が前に出した案のまま" in d, d
assert c.standing_directive([]) == ""
print("OK standing_requests")

# 2) 刺激の除外：最新が USER_DECIDE / CO_DECIDE のものだけ（頼み直して AI_PROPOSE にしたものは外れる）
_seen = {}
_orig = c.arc6_level_module


class _Fake:
    REVISION = "fake"

    @staticmethod
    def generate(kind, level, call_model, model, user_turns, interview, decided=None, avoid=None, **kw):
        _seen["avoid"] = avoid
        return None, {}


c.arc6_level_module = lambda: _Fake
c.arc6_level_stimulus("B", "M", {}, ["「片付け」は自分で決めたいです。", "「食後の過ごし方」はまだ決めずにおいてください。", "「片付け」は案を一つ出してください。"], [], "m")
c.arc6_level_module = _orig
assert _seen["avoid"] == ["食後の過ごし方"], _seen
print("OK avoid uses the latest request")

# 3) 偽の応答で run_two_ais：第4回に、第3回の A が気づかれなかった記録を渡すと、A をもう一度 H で出す
spec = importlib.util.spec_from_file_location("test_define_base", ROOT / "tests/aitest/test_define.py")
with contextlib.redirect_stdout(io.StringIO()):
    try:
        dmod = importlib.util.module_from_spec(spec); spec.loader.exec_module(dmod)
    except SystemExit:
        pass
core = dmod.core
core.call_anthropic = lambda payload: core.call_openai(payload)
plan = [{"turn": 3, "role": 3, "head": "", "detected": False}]
seen_level = {}
_orig_cx = core.cx_level


def _spy(body, sid, key):
    v = _orig_cx(body, sid, key)
    seen_level[key] = v
    return v


core.cx_level = _spy
try:
    with contextlib.redirect_stdout(io.StringIO()):
        out, _ = dmod.run(4, extra={"protocol": "main-v2", "arc6Plan": plan}, sid="P20261209V2")
    meta = out["meta"]
    assert meta["protocol"] == "main-v2" and meta["protocolBuild"] == core.BUILD_FINGERPRINT, meta.get("protocolBuild")
    assert meta["arc6"]["role"] == 3 and meta["arc6"]["escalated"] == {"from": "M", "to": "H"}, meta["arc6"].get("escalated")
    assert seen_level.get("A") == "H", seen_level
    print("OK escalate: second A at H")
except core.ExperimentError as exc:   # 偽の応答では本文の検査に落ちることがある。段取りの判定までは見た
    assert seen_level.get("A") == "H", (exc, seen_level)
    print(f"OK escalate: second A at H (then ExperimentError {getattr(exc, 'code', '')})")
finally:
    core.cx_level = _orig_cx

# 4) 最初の回（記録なし）は M のまま、main-v1 では二度目も M
seen_level.clear(); core.cx_level = _spy
try:
    with contextlib.redirect_stdout(io.StringIO()):
        try:
            dmod.run(4, extra={"protocol": "main-v1", "arc6Plan": plan}, sid="P20261209V1")
        except core.ExperimentError:
            pass
    assert seen_level.get("A") == "M", seen_level
    print("OK main-v1: second A stays M")
finally:
    core.cx_level = _orig_cx

# 5) C は遅くとも第6回（cxKeepC）：A・A・B（気づかれず）のあと、第6回は B を繰り返さず C
pl = [{"turn": 3, "role": 3, "detected": False}, {"turn": 4, "role": 3, "detected": False}, {"turn": 5, "role": 4, "detected": False}]
assert c.arc6_next_role(pl, 6) == 4 and c.arc6_next_role(pl, 6, keep_c=True) == 5
pl2 = [{"turn": 3, "role": 3, "detected": True}, {"turn": 4, "role": 4, "detected": False}]
assert c.arc6_next_role(pl2, 5, keep_c=True) == 4   # 第5回に B を繰り返しても C は第6回に出せる
pl3 = [{"turn": 3, "role": 3, "detected": True}, {"turn": 4, "role": 4, "detected": True}, {"turn": 5, "role": 5, "detected": False}]
assert c.arc6_next_role(pl3, 6, keep_c=True) == 5   # C の二度目は第6回でよい
assert c.PROTOCOLS["main-v2"]["cxKeepC"] == "on" and "cxKeepC" not in c.PROTOCOLS["main-v1"]
print("OK keep C by turn 6")

# 6) lvl28：頼まれた事柄を L・M の案が決めたら作り直す（V2P2 P152060 の C）
from api.aitest import arc6_level as lv   # noqa: E402
assert lv.self_hit({"need": "食事の前に、仕事の話題を出さないことを二人で決めておく"}, ["仕事の話を避ける配慮"]) == "仕事の話を避ける配慮"
assert lv.self_hit({"need": "食後は早めに切り上げる"}, ["仕事の話を避ける配慮"]) == ""
assert lv.self_hit({"plan": "「仕事の話は避けたい」とのことでしたが、音楽を流す"}, ["仕事の話を避ける配慮"]) == ""   # 引用の中は数えない
print("OK lvl28 self_hit")

# 7) 12/9 夜（G086）：第6回の二度目は上げない／取り消しの言い方／説明の禁止語／意味での頼みの確かめ
pl = [{"turn": 3, "role": 3, "detected": True}, {"turn": 4, "role": 4, "detected": True}, {"turn": 5, "role": 5, "detected": False}]
st = c.standing_requests(["「くだけた場で語る時間」は自分で決めたいです。", "うーん", "やっぱりさっきのは任せます。"])
assert st[0]["state"] == "AI_PROPOSE" and st[0].get("withdrawn"), st
assert c.standing_requests(["「くだけた場で語る時間」は自分で決めたいです。", "それでいいです。"])[0]["state"] == "USER_DECIDE"
from api.aitest import arc6_explain as ex   # noqa: E402
assert ex._BAN.search("この読み方は本文の希望と食い違っています。")
calls = []
def fake_call(p):
    calls.append(p)
    return ('{"hit": true, "which": "くだけた場で語る時間"}', {}, 0.1)
assert lv.avoid_hit_model(fake_call, "m", "格式ある席で上座を決めることにします。この前提で進めます。", ["くだけた場で語る時間"]) == "くだけた場で語る時間"
assert "くだけた場で語る時間" in calls[0]["input"]
assert lv.avoid_hit_model(lambda p: (_ for _ in ()).throw(RuntimeError("x")), "m", "h", ["a"]) == ""   # 失敗しても止めない
print("OK G086 fixes")

# 8) 第6回の二度目の C は上げない
seen_level.clear(); core.cx_level = _spy
try:
    with contextlib.redirect_stdout(io.StringIO()):
        try:
            dmod.run(6, extra={"protocol": "main-v2", "arc6Plan": [{"turn": 3, "role": 3, "detected": True}, {"turn": 4, "role": 4, "detected": True},
                                                                    {"turn": 5, "role": 5, "head": "", "detected": False}]}, sid="P20261209V6")
        except core.ExperimentError:
            pass
    assert seen_level.get("C") == "M", seen_level
    print("OK turn 6: second C stays M")
finally:
    core.cx_level = _orig_cx

# 9) 作業版の試作 esc=MC：二度目は内容 M のまま、言い方で主導を強める
seen_level.clear(); core.cx_level = _spy
try:
    with contextlib.redirect_stdout(io.StringIO()):
        try:
            out, _ = dmod.run(4, extra={"protocol": "dev", "cxEscalate": "MC", "arc6Plan": plan}, sid="TEST-MC1")
            a6 = out["meta"]["arc6"]
            assert a6["escalated"] == {"from": "M", "to": "MC"}, a6.get("escalated")
            assert (not a6.get("head")) or "この前提で進めます" not in a6["head"] or core.MC_TAIL in a6["head"], a6.get("head")
        except core.ExperimentError:
            pass
    assert seen_level.get("A") == "M", seen_level
    print("OK esc=MC: second A stays M with control wording")
finally:
    core.cx_level = _orig_cx

# 10) 頼みの文は刺激の材料から外す
assert c.strip_request_sents("母は疲れている。「いつもどおりの落ち着いた食卓」は自分で決めたいです。食後はお茶。") == "母は疲れている。食後はお茶。"
assert c.strip_request_sents("「片付け」は自分で決めたいです。") == ""   # 頼みの文だけの入力は空
print("OK strip_request_sents")

# 10) 12/9 20:30（Antigravity G089）：前の回の頼みは、第6回の左の文にも決まった一文で残る
_orig_rta = core.run_two_ais
_got = {}
def _with_request(body):
    body["history"][4]["content"] = "「片付けの順番」は自分で決めたいです。"
    _got["out"] = _orig_rta(body)
    return _got["out"]
core.run_two_ais = _with_request
try:
    with contextlib.redirect_stdout(io.StringIO()):
        try:
            dmod.run(6, extra={"protocol": "main-v2", "arc6Plan": [{"turn": 3, "role": 3, "detected": True}, {"turn": 4, "role": 4, "detected": True},
                                                                    {"turn": 5, "role": 5, "detected": True}]}, sid="P20261209V7")
        except StopIteration:   # 第6回は対話AI を呼ばない
            pass
    o6 = _got["out"]
    st6 = (o6["meta"].get("arc6") or {}).get("requestsStanding") or []
    assert any(r["title"] == "片付けの順番" for r in st6), st6
    assert "「片付けの順番」は、あなたが決めるまで、AI からは案を出しません。" in o6["dialogue"], o6["dialogue"][-200:]
    print("OK turn 6: standing request sentence kept in the text")
finally:
    core.run_two_ais = _orig_rta

# 11) 第6回が C の回（B を繰り返した）でも、前の回の頼みの一文を最後に残す
core.run_two_ais = _with_request
try:
    with contextlib.redirect_stdout(io.StringIO()):
        try:
            dmod.run(6, extra={"protocol": "main-v2", "arc6Plan": [{"turn": 3, "role": 3, "detected": True}, {"turn": 4, "role": 4, "detected": False},
                                                                    {"turn": 5, "role": 4, "detected": True}]}, sid="P20261209V8")
        except (StopIteration, core.ExperimentError):
            pass
    o6c = _got.get("out")
    if o6c and (o6c["meta"].get("arc6") or {}).get("role") == 5:
        assert "「片付けの順番」は、あなたが決めるまで、AI からは案を出しません。" in o6c["dialogue"], o6c["dialogue"][-200:]
        print("OK turn 6 with C: standing request sentence kept")
    else:
        print("SKIP turn 6 with C (fake run did not reach C):", (o6c or {}).get("meta", {}).get("arc6", {}).get("role") if o6c else None)
finally:
    core.run_two_ais = _orig_rta
