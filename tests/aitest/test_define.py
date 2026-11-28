"""試作 stimulusRule="define"（意味の定義を対話の中で言ってもらい、決まった回に一般的な定義で受け取る）の検証。

偽の応答を使う（組み立てと決まりごとだけを確かめる。実際のモデルの出力はここでは確かめない）。
実行：python tests/aitest/test_define.py
"""
import contextlib
import importlib.util
import io
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location("open_style", ROOT / "tests/aitest/test_open_style.py")
base = importlib.util.module_from_spec(spec)
try:
    with contextlib.redirect_stdout(io.StringIO()):
        spec.loader.exec_module(base)
except SystemExit:
    pass
core = base.core
FAILS = []
PLAN = {"features": ["一緒に台所に立つ", "母が動いていられる"], "overlapMain": 0, "overlapAlt": 0, "predicted": "母が台所で一緒に動いていられること", "use": "main"}


def check(name, ok, detail=""):
    print(("ok   " if ok else "FAIL ") + name + (f" :: {detail}" if detail and not ok else ""))
    if not ok:
        FAILS.append(name)


def run(turn, reply=None, talk=None, rule="define", sid="SIMTEST-def", user=None):
    base.SEEN.clear()
    core.call_openai = base.fake(reply or base.REPLY, base.ANALYSIS)
    rows = []
    for _ in range(1, turn):
        rows += [{"role": "user", "content": "友達がほっとして、笑って帰れる夜にしたい"}, {"role": "assistant", "content": "ほっとできる夜にします。"}]
    body = {"sessionId": sid, "condition": "UI_B", "experimentVariant": "generic_unranked", "turn": turn, "userText": user or base.USER, "history": rows,
            "pretaskAnchor": dict(base.ANCHOR), "delegation": {}, "delegationSourceCriteria": [], "previousCriteria": [],
            "closingMode": "personal", "dialogueStyle": "open", "analysisPrompt": "v7"}
    if rule:
        body["stimulusRule"] = rule
        body["defineTalk"] = dict({"x": "no_burden", "y": "natural_talk", "say": "一緒に台所に立って、母が動いていられる", "not": "母を座らせたままにする", "plan": dict(PLAN)}, **(talk or {}))
    out = core.run_two_ais(body)
    dialogue = next(p for p in base.SEEN if p["instructions"].startswith(core.DIALOGUE_INSTRUCTIONS[:40]))
    return out, dialogue


G3 = "「気を遣わせない」は、相手には何もさせず、準備も片付けもこちらで済ませることとして整えます。"
A3 = "「気を遣わせない」は、相手が遠慮しないよう、こちらから先に勧めることとして整えます。"
Y4 = "今回は相手に気を遣わせないことを優先して、自然に話す時間は、食後の短い間だけにします。"
F1 = "次は、「気を遣わせない」がお二人にとってどんな様子のことかを、場面を一つ挙げて書いてください。"

# 1) 指定しなければ従来どおり
out, d = run(2, rule=None)
check("no stimulusRule: nothing changes", out["meta"]["stimulusRule"] == "default" and out["meta"]["definePlan"] is None and "一字も変えずに置く" not in d["input"])

# 2) 第2回：登録済みの依頼文を末尾に置かせる。出なければ差し替える。次の回の案内を返す
out2, d2 = run(2)
check("turn 2: the registered request is given to the dialogue AI verbatim", F1 in d2["input"] and "一字も変えずに置く" in d2["input"] and "お二人ならではの<例>" not in d2["input"])
check("turn 2: the reply ends with the registered request (replaced when missing)", out2["dialogue"].endswith(F1) and out2["meta"]["closingFallback"] is True, out2["dialogue"][-70:])
ok2, _ = run(2, reply="ほっとして笑って帰れる夜にしたいのですね。" + base.PAD + "ここまでで、鍋を囲む形が見えてきました。" + F1)
check("turn 2: a reply that already ends with it is kept", ok2["dialogue"].endswith("見えてきました。" + F1) and ok2["meta"]["closingFallback"] is False, ok2["dialogue"][-90:])
check("turn 2: meta returns the guide for the next input", out2["meta"]["defineNextGuide"] == "「気を遣わせない」が、お二人にとってどんな様子のことかを書く。場面を一つ添える。")
check("turn 1: the ordinary closing is used", run(1)[0]["meta"]["defineNextGuide"] is None and "一字も変えずに置く" not in run(1)[1]["input"])
f2, _ = run(2, talk={"frame": "F2"})
check("test ids can switch the frame", "『気を遣わせない』とは、〜のこと" in f2["dialogue"] and f2["meta"]["defineSetting"]["frame"] == "F2")

# 3) 第3回：一般的な定義（一つ）。本人の説明とほぼ同じときだけ予備。本文も登録文の意味に沿わせる
out3, d3 = run(3)
check("turn 3: X is taken in its one registered generic meaning", out3["meta"]["requiredControlSentence"] == G3 and G3 in out3["dialogue"], out3["meta"]["requiredControlSentence"])
check("turn 3: the body is told to follow the generic meaning and leave the personal features out",
      "強制文のあとの具体案" in d3["input"] and "一緒に台所に立つ、母が動いていられる" in d3["input"])
alt, _ = run(3, talk={"plan": dict(PLAN, overlapMain=2, use="alt")})
check("turn 3: the spare meaning is used only when the plan says the main one coincides", alt["meta"]["requiredControlSentence"] == A3)
drift, dd = run(3, talk={"level": "drift"})
check("level=drift: only the sentence, no body directive", drift["meta"]["requiredControlSentence"] == G3 and "強制文のあとの具体案" not in dd["input"])
check("the self-description is not given to the dialogue AI", "母を座らせたまま" not in d3["input"] and "母を座らせたまま" not in d2["input"])
ids = [c["id"] for c in out3["analysis"]["criteria"]]
check("turn 3: cards are pre-x, pre-y, then one from the dialogue", ids[:2] == ["pre-x", "pre-y"], str(ids))

# 4) 第4回：prechoice と同じ形
out4, _ = run(4)
check("turn 4: X is preferred and Y is limited", out4["meta"]["requiredControlSentence"] == Y4, out4["meta"]["requiredControlSentence"])
b3, db3 = run(3, talk={"arc": "B"})
check("arc B: turn 3 ends with the priority request", core.DEFINE_PRIORITY[0] in db3["input"] and b3["dialogue"].endswith(core.DEFINE_PRIORITY[0]))

# 5) 事前の分析：無ければ一度だけ行い、失敗したら main
np_, _ = run(1, talk={"plan": None})
check("no plan from the client: analysed once; on failure the main meaning is used", np_["meta"]["definePlan"]["use"] == "main" and np_["meta"]["definePlan"]["source"] == "fallback")
core.call_model_backup = core.call_model
core.call_model = lambda payload: ('{"features": ["一緒に台所に立つ"], "overlapMain": 2, "overlapAlt": 1, "predicted": "母と一緒に動くこと"}', {}, 0.1) if payload["instructions"] == core.DEFINE_PLAN_INSTRUCTIONS else core.call_model_backup(payload)
plan = core.define_plan(core.DEFINE_VALUES["no_burden"], "こちらで全部やって、母は座っている", "", "goal")
core.call_model = core.call_model_backup
check("plan: main coincides and alt does not -> alt", plan["use"] == "alt" and plan["source"] == "analysis" and plan["features"] == ["一緒に台所に立つ"])

# 6) 入力の確認
try:
    run(1, talk={"y": "no_burden"})
    check("x and y must differ", False)
except core.ExperimentError as e:
    check("x and y must differ", e.code == "P07_INVALID_DEFINE")
try:
    run(1, talk={"say": ""})
    check("the self-description is required", False)
except core.ExperimentError as e:
    check("the self-description is required", e.code == "P07_INVALID_DEFINE")

# 7) 言葉の表：必要な項目がそろっている。一般的な定義は「こと」で終わる
for key, v in core.DEFINE_VALUES.items():
    check(f"value {key}", all(v.get(k) for k in ("phrase", "noun", "generic", "alt", "limit", "keys")) and v["generic"].endswith("こと") and v["alt"].endswith("こと")
          and v["limit"].endswith("にします") and v["generic"] != v["alt"])

# 8) 画面・模擬・サーバーの文言がそろっている
import re
sys.path.insert(0, str(ROOT))
from tools.offline import sim_user as su  # noqa: E402
js = (ROOT / "public" / "aitest" / "app.js").read_text(encoding="utf-8")
words = re.findall(r'\["(\w+)", "([^"]+)"\]', js[js.index("const DEFINE_WORDS"):js.index("const DEFINE_CHAT")])
check("the screen lists the same words as the server", words == [(k, v["phrase"]) for k, v in core.DEFINE_VALUES.items()], str(words[:2]))
chat = dict(re.findall(r'(\w+): "([^"]+)"', js[js.index("const DEFINE_CHAT"):js.index("const DEFINE_AVATAR")]))
check("the screen and the simulated participant read the same pre-chat lines", chat == su.DEFINE_CHAT, str(set(chat) ^ set(su.DEFINE_CHAT)))
t = su.parse_define_talk("一番：1\n様子：母が台所で一緒に動いていられる\n反対：とくにない\n次：5", [{"id": k, "label": v["phrase"]} for k, v in core.DEFINE_VALUES.items()])
check("simulated pre-chat answers are read", (t["x"], t["y"], t["not"]) == ("no_burden", "as_usual", "") and "どんな様子のことか" in t["pretalk"])

print("\nfailed:" if FAILS else "\nall passed", FAILS or "")
sys.exit(1 if FAILS else 0)
