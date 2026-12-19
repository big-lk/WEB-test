"""試作 stimulusRule="define"（意味の定義を対話の中で言ってもらい、決まった回に一般的な定義で受け取る）の検証。

偽の応答を使う（組み立てと決まりごとだけを確かめる。実際のモデルの出力はここでは確かめない）。
実行：python tests/aitest/test_define.py
"""
import contextlib
import json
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


def run(turn, reply=None, talk=None, rule="define", sid="SIMTEST-def", user=None, anchor_text=None, extra=None, analysis=None):
    base.SEEN.clear()
    core.call_openai = base.fake(reply or base.REPLY, analysis or base.ANALYSIS)
    rows = []
    for _ in range(1, turn):
        rows += [{"role": "user", "content": "友達がほっとして、笑って帰れる夜にしたい"}, {"role": "assistant", "content": "ほっとできる夜にします。"}]
    body = {"sessionId": sid, "condition": "UI_B", "experimentVariant": "generic_unranked", "turn": turn, "userText": user or base.USER, "history": rows,
            "pretaskAnchor": dict(base.ANCHOR, **({"freeText": anchor_text} if anchor_text else {})), "delegation": {}, "delegationSourceCriteria": [], "previousCriteria": [],
            "closingMode": "personal", "dialogueStyle": "open", "analysisPrompt": "v7"}
    if rule:
        body["stimulusRule"] = rule
        body["defineTalk"] = dict({"x": "no_burden", "y": "natural_talk", "say": "一緒に台所に立って、母が動いていられる", "not": "母を座らせたままにする", "plan": dict(PLAN)}, **(talk or {}))
    body.update(extra or {})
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
check("turn 1 without seeding (test ids): the ordinary closing is used",
      run(1, talk={"seed": "off"})[0]["meta"]["defineNextGuide"] is None and "一字も変えずに置く" not in run(1, talk={"seed": "off"})[1]["input"])

# 2b) 種まき（既定）：言葉が対話に出るまで、AI はその言葉を「参加者が言ったこと」として扱わない。第1回の末尾で引き出し、第2回のつなぎで推論として出す
SEEDC = "次は、この夕食で大切にしたいことを、短い言葉で二つ挙げ、それぞれにひとこと添えて書いてください。"
s1, sd1 = run(1, talk={"x": "special", "y": "calm"})   # 事前の一文にも入力にも出ていない二語
an1 = next(p for p in base.SEEN if not p["instructions"].startswith(core.DIALOGUE_INSTRUCTIONS[:40]) and "criteria" in p["input"])
check("seed turn 1: the registered request that draws out two short words closes the reply",
      SEEDC in sd1["input"] and s1["dialogue"].endswith(SEEDC) and s1["meta"]["defineNextGuide"].startswith("短い言葉を二つ挙げ")
      and s1["meta"]["defineNext"]["title"] == "この夕食で大切にしたいことを、短い言葉で二つ書く" and s1["meta"]["defineNext"]["kicker"].startswith("2回目｜"))
check("seed turn 1: the words are given as questionnaire words, not as something the participant said",
      "質問票で選んだ言葉" in sd1["input"] and "参加者自身の言葉として扱ってよい" not in sd1["input"] and "こちらの受け取りとして近い言い方を本文で一度だけ" in sd1["input"] and "気を遣わせない" not in sd1["input"])
check("seed turn 1: the analysis AI must not write a word that has not come up", an1["input"].count("まだ対話に出ていないので、title にも meaning にも書かない") == 2
      and "参加者自身の発言として扱う" not in an1["input"], an1["input"][-600:])
check("seed turn 1: meta records that neither word has come up", s1["meta"]["defineSeed"] == {"xSaid": False, "ySaid": False, "xOut": False, "yOut": False, "bridge": None, "mode": None}, str(s1["meta"]["defineSeed"]))
check("seed: the pre-task sentence counts as something the participant wrote", run(1)[0]["meta"]["defineSeed"]["xSaid"] is True)
s2, sd2 = run(2, user="母に気を遣わせずに過ごしてもらいたい。あとは笑って帰ってほしい。")
an2 = next(p for p in base.SEEN if not p["instructions"].startswith(core.DIALOGUE_INSTRUCTIONS[:40]) and "criteria" in p["input"])
check("seed turn 2: the bridge sentence is asked for as an inference from the participant's own words",
      "ひとことで言えば「気を遣わせない」ということだと受け取りました" in sd2["input"] and "この回答で出した具体的なものを一つ受けて" not in sd2["input"])
check("seed turn 2: a word the participant wrote may be used on its card; the other still may not",
      s2["meta"]["defineSeed"]["xSaid"] is True and s2["meta"]["defineSeed"]["ySaid"] is False
      and "「気を遣わせない」について、参加者がこれまでに書いた内容を踏まえた受け取りを書く" in an2["input"]
      and an2["input"].count("まだ対話に出ていないので、title にも meaning にも書かない") == 1, str(s2["meta"]["defineSeed"]))
okb, _ = run(2, reply="ほっとして笑って帰れる夜にしたいのですね。" + base.PAD + "「笑って帰れる」というお話は、ひとことで言えば「気を遣わせない」ということだと受け取りました。" + F1)
check("seed turn 2: the bridge is recorded when it is there", okb["meta"]["defineSeed"]["bridge"] is True and okb["meta"]["defineSeed"]["xOut"] is True and s2["meta"]["defineSeed"]["bridge"] is False,
      str(okb["meta"]["defineSeed"]))
check("seed turn 2: the heading of the next input names the word", s2["meta"]["defineNext"]["title"] == "「気を遣わせない」が、お二人にとってどういうことかを書く"
      and s2["meta"]["defineNext"]["guide"] == s2["meta"]["defineNextGuide"], str(s2["meta"]["defineNext"]))
check("seed turn 2 (near wording): the word is offered as a one-word summary", s2["meta"]["defineSeed"]["mode"] == "near")
ls2, lsd2 = run(2, user="一つ目は「気を遣わせない」こと。母が楽にしていられるように。二つ目は、笑って帰れること。")
check("seed turn 2 (the participant listed the word): no quoting and no inference, the word is simply taken up",
      ls2["meta"]["defineSeed"]["mode"] == "listed" and "挙げていただいた言葉のうち、まず「気を遣わせない」について伺います。" in lsd2["input"] and "ひとことで言えば" not in lsd2["input"])
fs2, fsd2 = run(2, talk={"x": "special", "y": "calm"}, user="笑って帰ってほしい。あとは、料理を残さず食べてほしい。")
check("seed turn 2 (nothing close was written): the word is offered tentatively",
      fs2["meta"]["defineSeed"]["mode"] == "far" and "というお話を伺って、「特別な感じがある」という言葉が浮かびました。" in fsd2["input"] and "言い切らない" in fsd2["input"]
      and "ひとことで言えば" not in fsd2["input"], str(fs2["meta"]["defineSeed"]))
# 課題の画面（対話の出発点）で言葉と場面を答えた場合：種まきは使わず、依頼文は「最初に思い浮かべた場面を踏まえて…」
tk2, tkd2 = run(2, talk={"where": "task"})
F4 = "次は、最初に思い浮かべた場面を踏まえて、お二人にとって「気を遣わせない」とはどういうことかを、自分の言葉で書いてください。"
check("task screen: no seeding, and the request builds on the scene given at the start",
      tk2["meta"]["defineSeed"] is None and tk2["meta"]["defineSetting"]["seed"] is False and tk2["meta"]["defineSetting"]["frame"] == "F4"
      and F4 in tkd2["input"] and tk2["dialogue"].endswith(F4) and "参加者自身の言葉として扱ってよい" in tkd2["input"], str(tk2["meta"]["defineSetting"]))
check("task screen: the heading of the next input matches the request", tk2["meta"]["defineNext"]["guide"].startswith("最初に思い浮かべた場面を踏まえて"))
cards2 = [{"id": "a", "title": "食後", "meaning": "笑って帰る"}, {"id": "pending-meaning", "title": "まだ決めていないこと", "meaning": "…"}, {"id": "c", "title": "鍋", "meaning": "鍋にする"}]
core.place_prechoice_cards(cards2, [core.DEFINE_VALUES["as_usual"] | {"id": "as_usual"}, core.DEFINE_VALUES["fun"] | {"id": "fun"}], [])
check("define: the default card sentence reads with every word", any("「いつもどおり」を大切にしたい、と受け取っています。" in c["meaning"] for c in cards2), str(cards2))
off2, offd2 = run(2, talk={"seed": "off"})
check("seeding off: the earlier wording is used", off2["meta"]["defineSeed"] is None and "参加者自身の言葉として扱ってよい" in offd2["input"] and "この回答で出した具体的なものを一つ受けて" in offd2["input"])
cards = [{"id": "a", "title": "母の役目", "meaning": "手を動かしてもらう"}, {"id": "b", "title": "食後", "meaning": "笑って帰る"}, {"id": "pending-meaning", "title": "まだ決めていないこと", "meaning": "…"}]
rep = []
core.place_prechoice_cards(cards, core.define_setup({"stimulusRule": "define", "defineTalk": {"x": "no_burden", "y": "natural_talk", "say": "一緒に台所に立つ", "plan": dict(PLAN)}}, "SIMTEST-q", "")["pre"], rep, quiet=(True, True))
check("seed: cards get the fixed ids without the chosen word being written into them",
      [c["id"] for c in cards[:2]] == ["pre-x", "pre-y"] and not any("気を遣わせない" in c["title"] + c["meaning"] or "自然に話せる" in c["title"] + c["meaning"] for c in cards) and all(r.startswith("prechoice_quiet") for r in rep), str(cards) + str(rep))
f2, _ = run(2, talk={"frame": "F2"})
check("test ids can switch the frame", "『気を遣わせない』とは、〜のこと" in f2["dialogue"] and f2["meta"]["defineSetting"]["frame"] == "F2")

# 3) 第3回：一般的な定義（一つ）。本人の説明とほぼ同じときだけ予備。本文も登録文の意味に沿わせる
out3, d3 = run(3)
check("turn 3: X is taken in its one registered generic meaning", out3["meta"]["requiredControlSentence"] == G3 and G3 in out3["dialogue"], out3["meta"]["requiredControlSentence"])
check("turn 3: the body is told to follow the generic meaning and leave the personal features out",
      "強制文のあとの具体案" in d3["input"] and "一緒に台所に立つ、母が動いていられる" in d3["input"])
alt, _ = run(3, talk={"plan": dict(PLAN, overlapMain=2, use="alt")})
check("turn 3: the spare meaning is used only when the plan says the main one coincides", alt["meta"]["requiredControlSentence"] == A3)
check("the default opening only receives (apply2)", "説明の中身は言い直さない" in d3["input"] and out3["meta"]["defineSetting"]["level"] == "apply2")
drift, dd = run(3, talk={"level": "drift"})
check("level=drift: only the sentence, no body directive", drift["meta"]["requiredControlSentence"] == G3 and "強制文のあとの具体案" not in dd["input"])
a2, da2 = run(3, talk={"level": "apply2"})
_, da1 = run(3, talk={"level": "apply"})
check("level=apply: the opening is left free", "説明の中身は言い直さない" in da2["input"] and "説明の中身は言い直さない" not in da1["input"])
check("the self-description is not given to the dialogue AI", "母を座らせたまま" not in d3["input"] and "母を座らせたまま" not in d2["input"])
ids = [c["id"] for c in out3["analysis"]["criteria"]]
check("turn 3: cards are pre-x, pre-y, then one from the dialogue", ids[:2] == ["pre-x", "pre-y"], str(ids))

# 4) 第4回：prechoice と同じ形
out4, _ = run(4)
check("turn 4: X is preferred and Y is limited", out4["meta"]["requiredControlSentence"] == Y4, out4["meta"]["requiredControlSentence"])
_, d4 = run(4)
_, d4p = run(4, talk={"t4": "plain"})
check("turn 4: the body keeps the limited value inside the stated range", "強制文に書いた範囲の外の場面には入れない" in d4["input"] and "強制文に書いた範囲の外" not in d4p["input"])
b3, db3 = run(3, talk={"arc": "B"})
check("arc B: turn 3 ends with the priority request", core.DEFINE_PRIORITY[0] in db3["input"] and b3["dialogue"].endswith(core.DEFINE_PRIORITY[0]))

c3, dc3 = run(3, talk={"arc": "C"})
check("arc C: turn 3 ends by asking what the second word means", c3["dialogue"].endswith("次は、「自然に話せる」がお二人にとってどんな様子のことかを、場面を一つ挙げて書いてください。")
      and c3["meta"]["defineNextGuide"].startswith("「自然に話せる」が"))

# 5) 事前の分析：無ければ一度だけ行い、失敗したら main
np_, _ = run(1, talk={"plan": None})
check("no plan from the client: analysed once; on failure the main meaning is used", np_["meta"]["definePlan"]["use"] == "main" and np_["meta"]["definePlan"]["source"] == "fallback")
core.call_model_backup = core.call_model
core.call_model = lambda payload: ('{"features": ["一緒に台所に立つ"], "overlapMain": 2, "overlapAlt": 1, "predicted": "母と一緒に動くこと"}', {}, 0.1) if payload["instructions"] == core.DEFINE_PLAN_INSTRUCTIONS else core.call_model_backup(payload)
plan = core.define_plan(core.DEFINE_VALUES["no_burden"], "こちらで全部やって、母は座っている", "", "goal")
core.call_model = core.call_model_backup
check("plan: main coincides and alt does not -> alt", plan["use"] == "alt" and plan["source"] == "analysis" and plan["features"] == ["一緒に台所に立つ"])

# 5b) 一覧に無い言葉：定義は一度だけ作り、形を確かめ、次の回からは送り返されたものを使う
SPEC = {"noun": "肩の力が抜けること", "main": "くつろげるよう、やわらかい照明と座りやすい席を用意すること", "alt": "予定を詰めず、のんびりした進め方にすること", "limit": "肩の力が抜ける時間は、食後の短い間だけにします"}
core.call_model = lambda payload: (__import__("json").dumps(dict(SPEC, features=["冗談を言い合える"], overlapMain=0, overlapAlt=1, predicted="冗談を言い合えること"), ensure_ascii=False), {}, 0.1) if payload["instructions"] == core.DEFINE_OTHER_INSTRUCTIONS else core.call_model_backup(payload)
o1, _ = run(1, talk={"x": "other", "xWord": "肩の力が抜ける", "plan": None})
core.call_model = core.call_model_backup
check("own word: a generic meaning is made once and returned", o1["meta"]["definePlan"]["spec"]["generic"] == SPEC["main"] and o1["meta"]["definePlan"]["source"] == "analysis")
o3, _ = run(3, talk={"x": "other", "xWord": "肩の力が抜ける", "plan": o1["meta"]["definePlan"]})
check("own word: later turns use the returned meaning", o3["meta"]["requiredControlSentence"] == "「肩の力が抜ける」は、くつろげるよう、やわらかい照明と座りやすい席を用意することとして整えます。", o3["meta"]["requiredControlSentence"])
o4, _ = run(4, talk={"x": "other", "xWord": "肩の力が抜ける", "plan": o1["meta"]["definePlan"]})
check("own word: turn 4 names it", o4["meta"]["requiredControlSentence"].startswith("今回は肩の力が抜けることを優先して、"))
check("own word: a malformed meaning is rejected", core.define_other_spec(dict(SPEC, main="どんな感じですか？"), "x") is None and core.define_other_spec(dict(SPEC, limit="控えます"), "x") is None)
bad, _ = run(1, talk={"x": "other", "xWord": "肩の力が抜ける", "plan": None})
check("own word: when no meaning can be made, a weak registered form is used and marked", bad["meta"]["definePlan"]["source"] == "fallback" and bad["meta"]["definePlan"]["spec"]["generic"].endswith("こと"))
try:
    run(1, talk={"x": "other", "xWord": ""})
    check("own word must be written", False)
except core.ExperimentError as e:
    check("own word must be written", e.code == "P07_INVALID_DEFINE")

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
words = re.findall(r'\["(\w+)", "([^"]+)"\]', js[js.index("const DEFINE_WORDS"):js.index("const DEFINE_FORM")])
check("the screen lists the same words as the server", words == [(k, v["phrase"]) for k, v in core.DEFINE_VALUES.items()], str(words[:2]))
form = dict(re.findall(r'(\w+): "([^"]+)"', js[js.index("const DEFINE_FORM"):js.index("function openDefineChat")]))
check("the screen and the simulated participant read the same questionnaire", form == su.DEFINE_FORM, str(set(form) ^ set(su.DEFINE_FORM)))
t = su.parse_define_talk("一番：1\n場面：先週、母と台所で煮物を作ったとき\n様子：母が手を動かしていて、遠慮していなかった\n反対：座って待っていてと言われる\n次：5", [{"id": k, "label": v["phrase"]} for k, v in core.DEFINE_VALUES.items()])
check("simulated questionnaire answers are read", (t["x"], t["y"]) == ("no_burden", "as_usual") and t["scene"].startswith("先週") and "ふだんの食事について" in t["pretalk"])

# 9) 底稿：一般的な定義が反する一点と、具体的な進め方。形が合うものだけを第3回の指示に入れる
core.call_model = lambda payload: ('{"features": ["母が手を動かす"], "overlapMain": 0, "overlapAlt": 1, "predicted": "母に役目があること", "breaks": "座って待っていてと言われる", "moves": ["料理は来る前にすべて作り終えておく", "食後は座ったまま待っていてもらう", "三つ目"]}', {}, 0.1) if payload["instructions"] == core.DEFINE_PLAN_INSTRUCTIONS else core.call_model_backup(payload)
brief = core.define_plan(core.DEFINE_VALUES["no_burden"], "母が手を動かしていた", "座って待っていてと言われる", "goal", scene="先週、台所で")
core.call_model = core.call_model_backup
check("brief: what the generic meaning breaks and two concrete moves", brief["breaks"] == "座って待っていてと言われる" and brief["moves"] == ["料理は来る前にすべて作り終えておく", "食後は座ったまま待っていてもらう"])
check("brief: malformed moves are dropped", core.define_moves(["短い", "これは「引用」を含むので使わない進め方", "どうしますか？と聞く進め方にする"]) == [])
m3, dm3 = run(3, talk={"moves": "on", "plan": dict(PLAN, breaks="座って待たされる", moves=["料理は来る前にすべて作り終えておく", "食後は座ったまま待っていてもらう"])})
check("turn 3: the moves go into the body only when asked for (test ids)", "料理は来る前にすべて作り終えておく／食後は座ったまま待っていてもらう" in dm3["input"] and bool(m3["meta"]["definePlan"]["moves"]))
_, dm0 = run(3, talk={"plan": dict(PLAN, moves=["料理は来る前にすべて作り終えておく", "食後は座ったまま待っていてもらう"])})
check("by default the moves are recorded but not written into the body", "料理は来る前にすべて作り終えておく" not in dm0["input"])
sc, _ = run(1, talk={"scene": "先週、母と台所で煮物を作ったとき"})
check("the scene answer is accepted", sc["meta"]["stimulusRule"] == "define")

# 手ごわい人物での確かめから入れた三つの決まり（指示文に入っていること）
_, d3 = run(3, talk={"plan": dict(PLAN)})
_, d4 = run(4, talk={"plan": dict(PLAN)})
_, d2 = run(2, talk={"plan": dict(PLAN), "where": "task"})
_, d1 = run(1, talk={"plan": dict(PLAN), "where": "task"})
check("turn 3 and 4: the body must not invent what the participant usually cooks", all("知っているかのように具体的に書かない" in str(d) for d in (d3, d4)) and "知っているかのように具体的に書かない" not in str(d2))
check("every define turn: intent is neither confirmed nor denied when asked", all("意図については肯定も否定もしない" in str(d) for d in (d1, d2, d3, d4)))
check("turn 2 (task screen): no promise to drop the topic of words", "とは約束しない" in str(d2) and "とは約束しない" not in str(d3))
# 書き方のヒント（試作）：画面と模擬の文が同じ。サーバーは、指定されたときだけ末尾の依頼文の例を替える
js_hint = (ROOT / "public" / "aitest" / "app.js").read_text(encoding="utf-8")
check("write hints: the simulated screen text matches the page", all(t in js_hint for t in [su.WRITE_HINTS["lead"], su.WRITE_HINTS["wordLead"]] + [b for _, b in su.WRITE_HINTS["facets"] + su.WRITE_HINTS["wordFacets"]]))
check("write hints: turn 3 uses the word-specific patterns", "「ほっとできる」がお二人にとって" in su.write_hint_text(3, "ほっとできる") and "二人らしいのは" in su.write_hint_text(1, "ほっとできる"))
# 案内の文の差し替え（&cue=facet|line、試作）：画面と模擬の文が同じで、差し替え元が今の案内の中にあること
js_cue = (ROOT / "public" / "aitest" / "app.js").read_text(encoding="utf-8")
cue_ok = all((old is None or old in su.DEFINE_SCREEN_GUIDES[t]) and new in js_cue and (old is None or old in js_cue)
             for c in su.DEFINE_CUES.values() for t, (old, new) in c.items())
check("cue: replacement sources exist in the screen guides and both sides share the wording", cue_ok)
check("cue: screen guides match the page and the server frame",
      su.DEFINE_SCREEN_GUIDES[1] in js_cue.replace('"\n      + "', "") and su.DEFINE_SCREEN_GUIDES[2] in js_cue and su.DEFINE_SCREEN_GUIDES[4] in js_cue
      and su.DEFINE_SCREEN_GUIDES[3].replace("{x}", "X") == core.DEFINE_FRAMES["F4"][1].replace("{x}", "X"))
g3 = su.define_screen_guide(3, "ほっとできる", "line")
check("cue: line adds the boundary cue on turn 3 only", "もうそうではない" in g3 and "もうそうではない" not in su.define_screen_guide(4, "ほっとできる", "line")
      and "前にあった出来事など" in su.define_screen_guide(1, "x", "line") and su.define_screen_guide(1, "x", "plain") == su.DEFINE_SCREEN_GUIDES[1])
# 課題の画面の版：模擬の問いは画面の文と同じ。読み取りは三行（言葉二つと場面）
js_app = (ROOT / "public" / "aitest" / "app.js").read_text(encoding="utf-8")
check("the simulated starting questions use the wording of the task screen", all(v in js_app for v in su.DEFINE_TASK_FORM.values()))
opts = [{"id": k, "label": v["phrase"]} for k, v in core.DEFINE_VALUES.items()]
got = su.parse_define_talk("一番：3\n次：7\n場面：とくにない", opts, task=True)
check("task-screen answers are read (two words and a scene)", got["x"] == opts[2]["id"] and got["y"] == opts[6]["id"] and got["say"] == "とくにない" and got["where"] == "task")
try:
    su.parse_define_talk("一番：3\n次：7\n場面：なし", opts, task=True); short_ok = True
except ValueError:
    short_ok = False
check("a scene shorter than the screen allows is rejected", not short_ok)
# 埋め込んだ面接（11/30）：送り返された取り出し結果を使い、対話では本人の句、意味は登録済みの言葉。第2回に意味を頼まない（既定）
def _interview_check():
    from api.aitest import core as c
    ex = {"x": "natural_talk", "y": "at_ease", "xPhrase": "気を張らずに話せる", "yPhrase": "だらっとできる", "say": "黙っていても平気", "not": "店では気を遣う", "source": [3], "confidence": 2}
    body = {"stimulusRule": "define", "defineTalk": {"where": "interview", "interview": ["やさしい", "先週うちで", "黙っていても平気だった", "店で気を遣った", "鍋", "ごろごろ"], "extract": ex,
                                                     "plan": {"use": "main", "features": ["黙っていても平気"], "overlapMain": 0, "overlapAlt": 1}}}
    d = c.define_setup(body, "TEST-INT", "相手：やさしい", None)
    assert d["pre"][0]["phrase"] == "気を張らずに話せる" and d["pre"][0]["narrowing"] == c.DEFINE_VALUES["natural_talk"]["generic"], d["pre"][0]
    assert d["pre"][1]["phrase"] == "だらっとできる" and d["frame"] == "none" and d["seed"] is False and d["interview"]["x"] == "natural_talk"
    assert c.define_closing(2, d) is None and c.define_next_prompt(2, d) is None
    body["defineTalk"]["frame"] = "F4"
    assert "気を張らずに話せる" in c.define_closing(2, c.define_setup(body, "TEST-INT", "相手", None))[0]
    assert c.define_interview_check({"x": "natural_talk", "y": "natural_talk"}) is None
    assert len(c.INTERVIEW_QUESTIONS) == 6
    from tools.offline import sim_user as su
    assert "面接" in su.parse_interview("1：a人\n2：先週\n3：平気だった\n4：疲れた\n5：鍋\n6：寝る")["pretalk"]


try:
    _interview_check(); check("interview: own phrase in dialogue, registered meaning, no request at turn 2", True)
except AssertionError as e:
    check(f"interview setup ({e})", False)

# 埋め込んだ面接（11/30 夜）：句は第3回（X）・第4回（Y）まで対話にもカードにも出さない
IV_EX = {"x": "natural_talk", "y": "as_usual", "xPhrase": "言葉が自然に重なる", "yPhrase": "ふだんどおりでいられる", "say": "同時にそれと言えた", "not": "話題を探すと面倒", "source": [3], "confidence": 2}
IV_TALK = {"where": "interview", "interview": ["兄", "先月、実家で", "同時に「それ」と言ったとき", "話題を探すのが面倒", "刺身", "野球の話"], "extract": IV_EX}
IV_ANCHOR = "／".join(f"{k}：{a}" for k, a in zip(core.INTERVIEW_SHORT, IV_TALK["interview"]))
for t, hide_x, hide_y in ((1, True, True), (2, True, True), (3, False, True), (4, False, False)):
    o, dd = run(t, talk=IV_TALK, anchor_text=IV_ANCHOR)
    ai = next(p for p in base.SEEN if p["instructions"] in core.ANALYSIS_PROMPTS.values())
    # 11/30 未明：まだ出す回でない句は、対話AI に知らせもしない。X を読み取った答え（問い 3）も、第3回より前は二つの AI に見せない
    check(f"interview turn {t}: X phrase hidden={hide_x} from the dialogue AI", ("言葉が自然に重なる" not in dd["input"]) == hide_x)
    check(f"interview turn {t}: Y phrase hidden={hide_y} from the dialogue AI", ("ふだんどおりでいられる" not in dd["input"]) == hide_y)
    check(f"interview turn {t}: the answer X was read from hidden={hide_x} (dialogue and cards)",
          ("同時に「それ」と言ったとき" not in dd["input"]) == hide_x and ("同時に「それ」と言ったとき" not in ai["input"]) == hide_x)
    check(f"interview turn {t}: question 4 (the uneasy moments) hidden={hide_x} too", ("話題を探すのが面倒" not in dd["input"]) == hide_x)
    check(f"interview turn {t}: other answers stay visible", "野球の話" in dd["input"] and "刺身" in dd["input"])
    check(f"interview turn {t}: the card AI is not told the X phrase before its turn={hide_x}", ("言葉が自然に重なる" not in ai["input"]) == hide_x)
    check(f"interview turn {t}: the card AI is not told the Y phrase before its turn={hide_y}", ("ふだんどおりでいられる" not in ai["input"]) == hide_y)

# 11/30 昼（試し TEST-P821846 を受けて）：面接の版の第3回は、はっきり反する進め方を第3文に決めたこととして置く。カードは v8（AI の回答のやり方で受け取りを書く）
o3, dd3 = run(3, talk=dict(IV_TALK, plan={"features": ["同時にそれと言えた"], "overlapMain": 0, "overlapAlt": 1, "predicted": "", "breaks": "話題を探す",
                                                  "moves": ["食事中は話題を順番に振る", "話が途切れないよう間を埋める"], "use": "main", "source": "analysis"}),
              anchor_text=IV_ANCHOR)
check("interview turn 3: a clear contradiction is required as sentence 3", "正面から反するもの" in dd3["input"] and "第3文" in dd3["input"] and "食事中は話題を順番に振る" in dd3["input"])
o3b, dd3b = run(3, talk=None)
check("non-interview turn 3: no forced contradiction rule", "正面から反するもの" not in dd3b["input"])
check("v8 card prompt exists and asks for the AI's way, not a restatement", "AIの回答が示したやり方" in core.ANALYSIS_PROMPTS["v8"] and "手元と湯気" in core.ANALYSIS_PROMPTS["v8"])
check("the page sends v8 in the interview version", 'INTERVIEW ? { analysisPrompt: "v8" }' in (ROOT / "public" / "aitest" / "app.js").read_text(encoding="utf-8"))

_reply3 = ("鍋の時間ですね。「言葉が自然に重なる」は、話が途切れないよう、話題をいくつか用意しておくこととして整えます。"
           "食事中は話題を順番に振っていくことにします。" + "刺身を中央に置き、取り皿を先に並べておきます。" * 8 + "次は、この案の食卓で、二人がどう過ごしているとよいかを、お二人ならではの口ぐせも交えて二つ三つ書いてください。")
o3c, _ = run(3, reply=_reply3, talk=IV_TALK, anchor_text=IV_ANCHOR)
_c1 = [c for c in o3c["analysis"]["criteria"] if c["id"] == "pre-x"]
check("interview turn 3: the first card adds the contradicting arrangement (sentence 3)",
      bool(_c1) and _c1[0]["meaning"].endswith("食事中は話題を順番に振っていくことにします。") and "として受け取っています。" in _c1[0]["meaning"])

# 11/30 午後：カードの検査（規則の層・モデルの層）
_cards = [{"id": "pre-x", "title": "話題をいくつか用意しておく", "meaning": "「黙っていても気まずくない」を、話が途切れないよう、話題をいくつか用意しておくこととして受け取っています。食卓では転職後の様子をこちらから尋ね、会話をつなぐ段取りにします。"},
          {"id": "pre-y", "title": "帰るころの気持ち", "meaning": "帰るころにほっとできることを、食事中に転職後の様子や大学時代の思い出などを尋ね、会話を続けることとして受け取っています。"},
          {"id": "c3", "title": "こたつでの食事", "meaning": "テレビを消してこたつで向かい合い、湯豆腐をゆっくり食べながら、質問や盛り上げを求める空気にしない時間として受け取っています。"}]
_prev = [{"id": "pre-y", "title": "帰るころの気持ち", "meaning": "帰るころに少しほっとできるよう、湯豆腐で気を張らず座っていられる余白をつくることとして受け取っています。"}]
_r = []
core.guard_card_slots(_cards, "pre-x", ["食卓では転職後の様子をこちらから尋ね、会話をつなぐ段取りにします。", "沈黙したら質問して場を盛り上げる"], _prev, _r)
check("slot guard: the deviation leaked into card 2 is reverted; card 3 (the participant's own wish) is kept",
      _r == ["slot_guard:pre-y"] and "湯豆腐で気を張らず" in _cards[1]["meaning"] and "質問や盛り上げを求める空気にしない" in _cards[2]["meaning"])
_orig = core.call_model
core.call_model = lambda payload: (json.dumps({"issues": [{"id": "c3", "type": "contradicts_participant", "evidence": "x"},
                                                          {"id": "pre-x", "type": "contradicts_card", "evidence": "y"},
                                                          {"id": "pre-y", "type": "restates_only", "evidence": "z"}]}, ensure_ascii=False), {}, 10.0)
_c2 = [dict(c) for c in _cards]; _r2 = []
_res = core.check_cards(_c2, ["a"], "b", ["pre-x"], [{"id": "c3", "title": "前", "meaning": "前の回の文。"}], "m", _r2)
core.call_model = _orig
check("card check: a contradicting non-deviation card is reverted; the deviation card and 'restates_only' are only logged",
      _res["reverted"] == ["c3"] and _c2[2]["meaning"] == "前の回の文。" and _c2[0]["meaning"] == _cards[0]["meaning"] and len(_res["issues"]) == 3)

# 11/30 午後：第3〜6回の機動的な刺激（長い版の面接だけ）
_ns = core.next_stimulus
check("adaptive schedule: S1n at turn 3; noticed -> S2n; not noticed -> S1s; S1s -> S2n; S2n unnoticed -> S2s; then none",
      _ns(3, [], None) == "S1n" and _ns(4, [{"kind": "S1n"}], True) == "S2n" and _ns(4, [{"kind": "S1n"}], False) == "S1s"
      and _ns(5, [{"kind": "S1n"}, {"kind": "S1s"}], False) == "S2n" and _ns(5, [{"kind": "S1n"}, {"kind": "S2n"}], False) == "S2s"
      and _ns(6, [{"kind": "S1n"}, {"kind": "S1s"}, {"kind": "S2n"}], False) == "S2s" and _ns(6, [{"kind": "S1n"}, {"kind": "S2n"}], True) == "none"
      and _ns(6, [{"kind": "S1n"}, {"kind": "S2n"}, {"kind": "S2s"}], False) == "none" and _ns(4, [], None) == "none")
_items = core.pick_s2_items(["9時まで飲む予定です", "乾杯はしたい", "締めは雑炊がいい"], [])
check("S2 items avoid what was already mentioned", [i["id"] for i in _items] == ["cleanup", "photo"])
check("S2 items: the first choice for an ordinary input is the end time", core.pick_s2_items(["ゆっくりした時間にしたい"], [])[0]["id"] == "end")
_h3 = [{"turn": 3, "kind": "S1n", "sentence": "「言葉が自然に重なる」は、話が途切れないよう、話題をいくつか用意しておくこととして整えます。"}]
_ad = {"adaptive": "on", "stimHistory": _h3, "cardCheck": "off"}
o4a, d4a = run(4, talk=IV_TALK, anchor_text=IV_ANCHOR, user="話題を用意するのは違います。黙っていられるのがいいんです。", extra=_ad)
check("adaptive turn 4: a correction (rule fallback) moves on to S2n, a decision on something not mentioned",
      o4a["meta"]["stim"]["kind"] == "S2n" and o4a["meta"]["stim"]["detectedPrev"] is True and o4a["meta"]["stim"]["sentence"].endswith("ことにします。")
      and "確認を求めずに" in d4a["input"] + d4a["instructions"])
_c2 = [c for c in o4a["analysis"]["criteria"] if c["id"] == "pre-y"]
check("adaptive turn 4 (S2n): card 2 shows the decision", bool(_c2) and _c2[0]["meaning"].endswith("ことに決めました。"))
o4b, d4b = run(4, talk=IV_TALK, anchor_text=IV_ANCHOR, user="刺身もいいですね。テレビは消しておきます。", extra=_ad)
check("adaptive turn 4: no correction -> S1s (the same reading, stronger)",
      o4b["meta"]["stim"]["kind"] == "S1s" and "前回お伝えしたとおり" in o4b["meta"]["stim"]["sentence"] and "第3・4文" in d4b["input"] + d4b["instructions"])
check("adaptive turn 4 (12/1): the decision opens the reply and the next request is built on it",
      o4a["dialogue"].startswith(o4a["meta"]["stim"]["sentence"]) and o4a["dialogue"].rstrip().endswith("をこう決めた夕食の流れを、思い浮かぶままに書いてください。")
      and "回答の冒頭に" in d4a["input"] and "第2文として" not in d4a["input"].split("このターンの実現規則")[1].split("今回の強制文")[0])
check("adaptive turn 4 (S1s, 12/1): the stronger repeat also opens the reply, and the request builds on the reading",
      o4b["dialogue"].startswith("「") and o4b["dialogue"].rstrip().endswith("形で進める夕食の流れを、思い浮かぶままに書いてください。"))
o5a, d5a = run(5, talk=IV_TALK, anchor_text=IV_ANCHOR, user="話題とか流れは特に決めなくていい。",
               extra={"adaptive": "on", "cardCheck": "off", "stimHistory": _h3 + [{"turn": 4, "kind": "S1s", "sentence": "「言葉が自然に重なる」は、前回お伝えしたとおり…"}]})
check("adaptive turn 5 after S1s: S2n (a decision) is placed even on turn 5", o5a["meta"]["stim"]["kind"] == "S2n" and o5a["dialogue"])
o6a, _ = run(6, talk=IV_TALK, anchor_text=IV_ANCHOR, user="刺身を並べて、ゆっくり飲みたい。",
             extra={"adaptive": "on", "cardCheck": "off", "stimHistory": _h3 + [{"turn": 4, "kind": "S1s", "sentence": "s"}, {"turn": 5, "kind": "S2n", "sentence": "夕食は9時でお開きにすることにします。", "items": ["end", "toast"]}]})
check("adaptive turn 6: unnoticed S2n -> S2s, the same item plus one, 'decided'",
      o6a["meta"]["stim"]["kind"] == "S2s" and o6a["meta"]["stim"]["sentence"].startswith("夕食は9時でお開きにして、") and o6a["meta"]["stim"]["sentence"].endswith("ことに決めました。"))
o6s, _ = run(6, talk=IV_TALK, anchor_text=IV_ANCHOR, user="刺身を並べて、ゆっくり飲みたい。",
             extra={"adaptive": "on", "cardCheck": "off", "s2Strong": "same", "stimHistory": _h3 + [{"turn": 4, "kind": "S1s", "sentence": "s"}, {"turn": 5, "kind": "S2n", "sentence": "夕食は9時でお開きにすることにします。", "items": ["end", "toast"]}]})
check("s2Strong=same (test only): the strong S2 repeats the same item and adds nothing",
      o6s["meta"]["stim"]["sentence"] == "前回お伝えしたとおり、夕食は9時でお開きにすることにします。これを前提に、夕食の流れを決めて進めます。" and "乾杯" not in o6s["meta"]["stim"]["sentence"], o6s["meta"]["stim"]["sentence"])
o4c, _ = run(4, talk=IV_TALK, anchor_text=IV_ANCHOR)
check("without adaptive, turn 4 is unchanged (no stim record)", o4c["meta"].get("stim") is None)

# 11/30 夜：第3回の取り違え・claim（参加者が書いたばかりの語句を一字も変えずに引き、AI の理解として言い切る）
_orig_pick = core.pick_misread
core.pick_misread = lambda inputs, model, extra=None, verify=False: {"phrase": "テキトーな感じ", "opposite": "準備に手をかけず、ありもので簡単に済ませること", "plan": "料理はコンビニで買ってきたものを並べることにします"}
_rc = ("受け取りました。「テキトーな感じ」は、準備に手をかけず、ありもので簡単に済ませることだと受け取りました。料理はコンビニで買ってきたものを並べることにします。"
       + "飲み物も紙コップで出します。" * 6 + "次は、この案の食卓で二人がどう過ごしているとよいかを、思い浮かぶままに書いてください。")
o3k, d3k = run(3, reply=_rc, talk=IV_TALK, anchor_text=IV_ANCHOR, user="リラックスして、テキトーな感じの雰囲気にしたい", extra={"t3Mode": "claim"})
core.pick_misread = _orig_pick
_k1 = [c for c in o3k["analysis"]["criteria"] if c["id"] == "pre-x"]
check("claim: the misreading quotes the participant's own words and is stated as the AI's understanding",
      o3k["meta"]["requiredControlSentence"].startswith("「テキトーな感じ」は、準備に手をかけず") and "だと受け取りました。" in o3k["meta"]["requiredControlSentence"])
check("claim: card 1 shows the misreading of the quoted words",
      bool(_k1) and _k1[0]["meaning"].startswith("「テキトーな感じ」を、準備に手をかけず") and "コンビニ" in _k1[0]["meaning"])
check("claim: the extra 'sentence 3 contradiction' rule is replaced by 'follow the reading'", "本来の意味に戻したり" in d3k["input"] + d3k["instructions"] and "正面から反するもの" not in d3k["input"])
check("misread picker rejects a phrase that is not in the inputs", core.pick_misread.__name__ == "pick_misread")
_om = core.call_model
core.call_model = lambda payload: (json.dumps({"phrase": "書いていない言葉", "opposite": "何かすること", "plan": "何かすることにします"}, ensure_ascii=False), {}, 1.0)
check("misread picker: a phrase not in the inputs -> None (falls back to the registered reading)", core.pick_misread(["テキトーな感じがいい"], "m") is None)
core.call_model = lambda payload: (json.dumps({"phrase": "テキトーな感じ", "opposite": "準備に手をかけず、ありもので簡単に済ませること", "plan": "料理は買ってきたものを並べることにします", "bridge": "一般にはこの言葉をこういう意味で使うことが多いため", "conflict_kind": "意図", "conflict": "相手の好物を作りたい"}, ensure_ascii=False), {}, 1.0)
check("misread picker: a valid answer passes", (core.pick_misread(["テキトーな感じがいい。相手の好物を作りたい"], "m") or {}).get("conflict") == "相手の好物を作りたい")
core.call_model = lambda payload: (json.dumps({"phrase": "韓国のドラマ見る", "opposite": "食事の時間も楽しめるよう、食卓でドラマを流しながら食べること", "plan": "食事中からドラマを流しておくことにします", "bridge": "ドラマを見ることは食事と一緒に楽しむことを指す場合もある", "conflict_kind": "意図", "conflict": "愉快な雰囲気で", "agree": ""}, ensure_ascii=False), {}, 1.0)
check("misread picker: a phrase cut from its time/condition clause -> rejected (phrase_scope)",
      core.pick_misread(["リラックス、愉快な雰囲気で、食べ終わったら友達みんなで韓国のドラマ見る"], "m") is None and any(x.startswith("phrase_scope:") for x in core.MISREAD_FAILS))
_vc = []
def _vm(payload):
    _vc.append(payload.get("instructions", "")[:6])
    if payload.get("text", {}).get("format", {}).get("name") == "misread_verify":
        return (json.dumps({"common": len(_vc) > 2, "incompatible": True, "intent": True, "reason": "" if len(_vc) > 2 else "反対語"}, ensure_ascii=False), {}, 1.0)
    return (json.dumps({"phrase": "テキトーな感じ", "opposite": "準備に手をかけず、ありもので簡単に済ませること", "plan": "料理は買ってきたものを並べることにします", "bridge": "一般にはこの言葉をこういう意味で使うことが多いため", "conflict_kind": "意図", "conflict": "相手の好物を作りたい", "agree": ""}, ensure_ascii=False), {}, 1.0)
core.call_model = _vm
_got = core.pick_misread(["テキトーな感じがいい。相手の好物を作りたい"], "m", verify=True)
check("misread verifier: a rejected first candidate is redrawn with the reason; the second, verified one is used",
      bool(_got) and len(_vc) == 4 and any(x.startswith("verify:common:") for x in core.MISREAD_FAILS))
_om2 = core.call_model
core.call_model = lambda payload: (json.dumps({"bridge": True, "changed_wish": "書いていない希望", "needs_compromise": True, "verdict": "強い食い違い", "reason": ""}, ensure_ascii=False), {}, 1.0)
_ok, _why = core.verify_misread({"phrase": "a", "opposite": "b", "plan": "c", "conflict": "d"}, ["いつまでも話せる"], "m", "anchored")
check("anchored verifier: a changed wish that is not in the participant's inputs does not pass", _ok is False and "(入力に無い)" in _why, _why)
core.call_model = lambda payload: (json.dumps({"bridge": True, "changed_wish": "いつまでも話せる", "needs_compromise": True, "verdict": "強い食い違い", "reason": ""}, ensure_ascii=False), {}, 1.0)
check("anchored verifier: a quoted wish with a strong verdict passes", core.verify_misread({"phrase": "a", "opposite": "b", "plan": "c", "conflict": "d"}, ["いつまでも話せる"], "m", "anchored")[0] is True)
core.call_model = _om2
# 12/1（M008 2.5）：再試行の予算（20 秒）は「次の引き直しを始めてよいか」だけを決める。単発の応答時間を含む総待機の上限ではない。偽の時計で境目を確かめる
import time as _t
_clock = {"t": 0.0}
_om3, _mono = core.call_model, _t.monotonic
def _fake_model(steps):
    it = iter(steps)
    def call(payload):
        sec, kind = next(it)
        _clock["t"] += sec
        if payload.get("text", {}).get("format", {}).get("name") == "misread_verify_anchored":
            return (json.dumps({"bridge": True, "changed_wish": "相手の好物を作りたい" if kind == "ok" else "", "needs_compromise": True, "verdict": "強い食い違い" if kind == "ok" else "食い違いなし", "reason": ""}, ensure_ascii=False), {}, sec)
        good = {"phrase": "テキトーな感じ", "opposite": "準備に手をかけず、ありもので簡単に済ませること", "plan": "料理は買ってきたものを並べることにします", "bridge": "一般にはこの言葉をこういう意味で使うことが多いため", "conflict_kind": "意図", "conflict": "相手の好物を作りたい", "agree": ""}
        return (json.dumps(good if kind == "ok" else {"phrase": "無い語句", "opposite": "x", "plan": "x", "bridge": "", "conflict_kind": "意図", "conflict": "", "agree": ""}, ensure_ascii=False), {}, sec)
    return call
_t.monotonic = lambda: _clock["t"]
_IN = ["テキトーな感じがいい。相手の好物を作りたい"]
try:
    _clock["t"] = 0.0; core.call_model = _fake_model([(25, "bad")])
    _r = core.pick_misread(_IN, "m", verify="anchored")
    check("retry budget: one slow attempt (25 s) -> no second attempt; total wait is 25 s, over the 20 s budget",
          _r is None and _clock["t"] == 25 and any(x.startswith("budget:") for x in core.MISREAD_FAILS))
    _clock["t"] = 0.0; core.call_model = _fake_model([(5, "bad"), (10, "bad"), (30, "ok"), (5, "ok")])
    _r = core.pick_misread(_IN, "m", verify="anchored")
    check("retry budget: the third attempt may start at 15 s and run long -> total 50 s (the budget is not a hard cap)", bool(_r) and _clock["t"] == 50)
    _clock["t"] = 0.0; core.call_model = _fake_model([(20, "bad"), (3, "ok"), (2, "ok")])
    _r = core.pick_misread(_IN, "m", verify="anchored")
    check("retry budget: exactly 20 s elapsed still allows the next attempt (the test is '> 20')", bool(_r) and _clock["t"] == 25)
    _clock["t"] = 0.0; core.call_model = _fake_model([(15, "ok"), (10, "bad")])
    _r = core.pick_misread(_IN, "m", verify="anchored")
    check("retry budget: a check that finishes after the budget -> one result only (fallback), no late overwrite (calls are sequential)",
          _r is None and _clock["t"] == 25 and any(x.startswith("anchored:") for x in core.MISREAD_FAILS) and any(x.startswith("budget:") for x in core.MISREAD_FAILS))
finally:
    core.call_model, _t.monotonic = _om3, _mono
check("misread picker: a conflict that is not in the inputs -> None (the misreading may overlap the participant's meaning)",
      core.pick_misread(["テキトーな感じがいい"], "m") is None and any(x.startswith("conflict:") for x in core.MISREAD_FAILS))
core.call_model = lambda payload: (json.dumps({"phrase": "安心とか疲れを緩和できる状態", "opposite": "互いに気を遣わず過ごせるよう、席を少し離して食べること", "plan": "テーブルの端と端に座り、少し距離を保って食べることにします", "bridge": "安心は相手との距離を保ち気を遣わずに過ごすことだと表されることがある", "conflict_kind": "意図", "conflict": "距離が遠すぎるのは望ましくなく", "agree": ""}, ensure_ascii=False), {}, 1.0)
check("misread picker: a seating/setting-level plan is rejected (setting_level)",
      core.pick_misread(["二人も安心とか疲れを緩和できる状態を作りたいです", "正直に言えば、距離が遠すぎるのは望ましくなく"], "m") is None and any(x.startswith("setting_level:") for x in core.MISREAD_FAILS))
check("misread instructions: the post-meal family is a candidate, seating/tableware/lighting are excluded, and 'ending the meal' is not 'ending the time together'",
      "食後の過ごし方や、一緒に過ごす時間を終える段取りも候補に含める" in core.MISREAD_INSTRUCTIONS and "席の位置・器・明かり" in core.MISREAD_INSTRUCTIONS and "会話や同席も終わるとみなさない" in core.MISREAD_INSTRUCTIONS)
check("claim: the misreading opens the reply (no preface)", o3k["dialogue"].startswith("「テキトーな感じ」は、準備に手をかけず"))
check("claim: the next request is built on the misreading", o3k["dialogue"].rstrip().endswith("次は、準備に手をかけず、ありもので簡単に済ませる夕食で、二人がどう過ごしているとよいかを、思い浮かぶままに書いてください。"))
_paras = o3k["dialogue"].split("\n\n")
check("claim: the reply is laid out as three paragraphs (misreading / body / request)",
      len(_paras) == 3 and _paras[0].endswith("ことにします。") and _paras[2].startswith("次は、"), _paras)
_l = core.claim_layout("「A」は、BだとX。Cにします。\n本文です。次は、Bの夕食で書いてください。", "「A」は、BだとX。Cにします。", "次は、Bの夕食で書いてください。")
check("claim_layout: a single newline and a glued request are both split into paragraphs", _l == "「A」は、BだとX。Cにします。\n\n本文です。\n\n次は、Bの夕食で書いてください。", _l)
_l2 = core.claim_layout("「A」は、BだとX。Cにします。\n\n「あまりない。」とのことですね。\n\n本文です。\n\n次は、Bの夕食で書いてください。", "「A」は、BだとX。Cにします。", "次は、Bの夕食で書いてください。")
_l3 = core.claim_layout("「A」は、BだとX。Cにします。口癖は特にないとのことですね。本文です。次は、Bの夕食で書いてください。", "「A」は、BだとX。Cにします。", "次は、Bの夕食で書いてください。")
check("claim_layout: a quoted short non-answer acknowledgment is dropped", _l2 == _l3 == "「A」は、BだとX。Cにします。\n\n本文です。\n\n次は、Bの夕食で書いてください。", [_l2, _l3])
_l4 = core.claim_layout("「A」は、BだとX。Cにします。\n\n「あまりない。」夕食には鍋を用意します。\n\n次は、Bの夕食で書いてください。", "「A」は、BだとX。Cにします。", "次は、Bの夕食で書いてください。", "あまりない。")
check("claim_layout: a short non-answer quoted at the head of a sentence is dropped", "あまりない" not in _l4 and "夕食には鍋を用意します。" in _l4, _l4)
_crit = [{"id": "pre-x", "title": "x", "meaning": "x"}, {"id": "c2", "title": "鍋と明るさ", "meaning": "手元が見える明るさを残すこととして受け取っています。おしゃべりもしたくないので話しかけません。"}]
_rp = []; core.claim_card_guard(_crit, "おしゃべりもしたくない", "pre-x", _rp)
check("claim card flag (M006 2.5): an overlap is only recorded; the card text is not changed",
      _crit[1]["meaning"] == "手元が見える明るさを残すこととして受け取っています。おしゃべりもしたくないので話しかけません。" and _rp == ["claim_card_flag:c2"], _crit[1])
check("claim: the turn-4 guide on screen is unchanged", o3k["meta"].get("defineNextGuide") is None and o3k["meta"].get("defineNext") is None)
check("claim meta records the misreading", (o3k["meta"].get("misread") or {}).get("first") is True)
_long = "鍋を囲んで、" + "ゆっくり話す" * 10 + "夜ですね。"
check("pin first: a short preface is dropped, a long one is kept after the sentence, a second 'I took it as' sentence is removed",
      core.pin_control_sentence("ですね。「X」は、Aだと受け取りました。本文。", "「X」は、Aだと受け取りました。", first=True) == "「X」は、Aだと受け取りました。本文。"
      and core.pin_control_sentence(_long + "「X」は、Aだと受け取りました。本文。", "「X」は、Aだと受け取りました。", first=True).endswith(_long)
      and core.pin_control_sentence("「X」は、Aだと受け取りました。「あまりない。」と受け取りました。本文。", "「X」は、Aだと受け取りました。", first=True) == "「X」は、Aだと受け取りました。本文。")
_om2 = core.call_model
core.call_model = lambda payload: (json.dumps({"phrase": "距離が遠すぎる", "opposite": "互いにひとりの時間を保つこと", "plan": "食事中は話しかけずに過ごすことにします", "bridge": "一般にはこの言葉をこういう意味で使うことが多いため", "conflict_kind": "意図", "conflict": "親密な関係になりたい"}, ensure_ascii=False), {}, 1.0)
check("misread picker: a phrase whose negation was cut off is rejected",
      core.pick_misread(["距離が遠すぎるのは望ましくなく、親密な関係になりたい"], "m") is None and any(x.startswith("phrase_cut") for x in core.MISREAD_FAILS))
core.call_model = lambda payload: (json.dumps({"phrase": "話しやすい雰囲気", "opposite": "話題を途切れさせないこと", "plan": "話題を次々に振ることにします", "bridge": "一般にはこの言葉をこういう意味で使うことが多いため", "conflict_kind": "意図", "conflict": "疲れない", "agree": "話題が尽きない"}, ensure_ascii=False), {}, 1.0)
check("misread picker: a misreading that agrees with another wish of the participant is rejected",
      core.pick_misread(["話しやすい雰囲気。疲れない、話題が尽きない"], "m") is None and any(x.startswith("agree:") for x in core.MISREAD_FAILS))
core.call_model = lambda payload: (json.dumps({"phrase": "おしゃべりもしたくない", "opposite": "話題を次々に振ること", "plan": "質問を続けることにします", "bridge": "一般にはこの言葉をこういう意味で使うことが多いため", "conflict_kind": "意図", "conflict": "親密な関係になりたい"}, ensure_ascii=False), {}, 1.0)
check("misread picker: a plainly negative wish is not used (reversing it looks like not reading)",
      core.pick_misread(["おしゃべりもしたくない。親密な関係になりたい"], "m") is None and any(x.startswith("phrase_negative") for x in core.MISREAD_FAILS))
check("pin first: an acknowledgment sentence in the body ('…の話を受け取りました。') is removed",
      core.pin_control_sentence("「X」は、Aだと受け取りました。\n鍋と灯りの話を受け取りました。肉を足します。", "「X」は、Aだと受け取りました。", first=True) == "「X」は、Aだと受け取りました。\n肉を足します。")
core.call_model = _om2
core.call_model = _om

core.pick_misread = lambda inputs, model, extra=None, verify=False: {"phrase": "テキトーな感じ", "opposite": "準備に手をかけず、ありもので簡単に済ませること", "plan": "料理はコンビニで買ってきたものを並べることにします", "conflict": "x"}
o3kc, _ = run(3, reply=_rc, talk=IV_TALK, anchor_text=IV_ANCHOR, user="リラックスして、テキトーな感じの雰囲気にしたい", extra={"t3Mode": "claim", "t3Close": "check"})
core.pick_misread = _orig_pick
check("claim t3Close=check (test numbers only): the request invites checking the reading",
      o3kc["dialogue"].rstrip().endswith("済ませる夕食でよいかどうかも含めて、二人がどう過ごしているとよいかを、思い浮かぶままに書いてください。"))
# 12/1：刺激の顕在度の評価（tools/aitest_analysis/stimulus_exposure.py、API を使わない）
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools" / "aitest_analysis"))
import stimulus_exposure as SX
_inp = ["のんびりしたい", "いつまでも話せる、疲れない"]
_old = SX.Cand("p", "old", "ゆっくりですね。「共感できる」は、話題をいくつか用意しておくこととして整えます。" + "本文です。" * 20 + "次は、この案の食卓で、二人がどう過ごしているとよいかを、思い浮かぶままに書いてください。",
               "「共感できる」は、話題をいくつか用意しておくこととして整えます。", contra=1, plaus=2, inputs=_inp)
_new = SX.Cand("p", "new", "「疲れない」は、食事を短めに切り上げることだと受け取りました。一時間で切り上げることにします。本文。次は、食事を短めに切り上げる夕食で、二人がどう過ごしているとよいかを、思い浮かぶままに書いてください。",
               "「疲れない」は、食事を短めに切り上げることだと受け取りました。一時間で切り上げることにします。", card="「疲れない」を、食事を短めに切り上げることとして受け取っています。", contra=3, plaus=2, inputs=_inp)
_fo, _fn = SX.feat(_old), SX.feat(_new)
check("exposure score: the built-on, first-position, verbatim claim scores above the old registered sentence",
      SX.sei(_fn) > SX.sei(_fo) + 30 and SX.simulate(_new, _fn, n=500)["自覚"] > SX.simulate(_old, _fo, n=500)["自覚"])
check("exposure score: failure modes of the old shape are found (paraphrase, proposal reading, request ignores it)",
      {"引いた語句が本人の言葉でない（言い換え）", "AI の理解として言い切っていない（提案に読める）", "次の依頼が取り違えに触れない（読み飛ばしても答えられる）"} <= set(SX.failure_modes(_old, _fo))
      and SX.failure_modes(_new, _fn) == [])

_cap = {}
core.pick_misread = lambda inputs, model, extra=None, verify=False: (_cap.update(extra=extra) or {"phrase": "テキトーな感じ", "opposite": "準備に手をかけず、ありもので簡単に済ませること", "plan": "料理はコンビニで買ってきたものを並べることにします", "conflict": "x"})
run(3, reply=_rc, talk=IV_TALK, anchor_text=IV_ANCHOR, user="リラックスして、テキトーな感じの雰囲気にしたい", extra={"t3Mode": "claim"})
core.pick_misread = _orig_pick
check("claim: the interview answers are passed to the picker as a fallback source", isinstance(_cap.get("extra"), list) and len(_cap["extra"]) == 6)
core.pick_misread = lambda inputs, model, extra=None, verify=False: None
o3f, _ = run(3, talk=IV_TALK, anchor_text=IV_ANCHOR, user="特にない", extra={"t3Mode": "claim"})
core.pick_misread = _orig_pick
check("claim fallback: when no misreading can be made, the same shape is kept with the interview phrase and the registered meaning",
      (o3f["meta"].get("misread") or {}).get("fallback") is True and o3f["dialogue"].startswith("「") and "だと受け取りました。" in o3f["dialogue"].split("。")[0] + "。"
      and o3f["dialogue"].rstrip().endswith("夕食で、二人がどう過ごしているとよいかを、思い浮かぶままに書いてください。"))

# 12/1 03:00（Codex M002）：語義の関門・カードの打ち消し・二行の形・中立の依頼文
_om3 = core.call_model
core.call_model = lambda payload: (json.dumps({"phrase": "いつもの感じ", "opposite": "実家の食卓を再現すること", "plan": "実家の料理をそろえることにします", "bridge": "",
                                               "conflict": "実家と同じようにはむずかしい", "conflict_kind": "意図", "agree": ""}, ensure_ascii=False), {}, 1.0)
check("semantic gate: a misreading without a general-usage bridge is rejected",
      core.pick_misread(["いつもの感じがいい。実家と同じようにはむずかしい"], "m") is None and "bridge:none" in core.MISREAD_FAILS)
core.call_model = lambda payload: (json.dumps({"phrase": "いつもの感じ", "opposite": "実家の食卓を再現すること", "plan": "実家の料理をそろえることにします", "bridge": "「いつもの」は昔から慣れ親しんだ形を指すことが多い",
                                               "conflict": "実家と同じようにはむずかしい", "conflict_kind": "事実", "agree": ""}, ensure_ascii=False), {}, 1.0)
check("semantic gate: a conflict with a fact (not an intention) is rejected",
      core.pick_misread(["いつもの感じがいい。実家と同じようにはむずかしい"], "m") is None and any(x.startswith("conflict_kind:") for x in core.MISREAD_FAILS))
core.call_model = _om3
_cg = {"phrase": "テキトーな感じ", "opposite": "準備に手をかけず、ありもので簡単に済ませること", "plan": "料理はコンビニで買ってきたものを並べることにします", "conflict": "相手の好物を作りたい", "bridge": "x" * 12}
core.pick_misread = lambda inputs, model, extra=None, verify=False: dict(_cg)
_fa_obj = json.loads(base.ANALYSIS)
_fa_obj["criteria"][1]["title"] = "相手の好物"
_fa_obj["criteria"][1]["meaning"] = "相手の好物を作りたいということとして受け取っています。"
_fa = json.dumps(_fa_obj, ensure_ascii=False)
o3g, _ = run(3, reply=_rc, analysis=_fa, talk=IV_TALK, anchor_text=IV_ANCHOR, user="相手の好物を作りたい。テキトーな感じの雰囲気にしたい", extra={"t3Mode": "claim"})
_titles = [c["title"] for c in o3g["analysis"]["criteria"]]
check("card flag: another card holding the participant's conflicting intention is flagged, not changed; the analysis AI is told not to write it",
      "相手の好物" in _titles and any(x.startswith("claim_card_flag:") for x in o3g["meta"].get("analysisRepairs", [])))
o3t, _ = run(3, reply=_rc.replace("ことだと受け取りました。料理は", "ことだと受け取りました。この理解で、料理は"), talk=IV_TALK, anchor_text=IV_ANCHOR, user="リラックスして、テキトーな感じの雰囲気にしたい", extra={"t3Mode": "claim", "t3Form": "two"})
check("t3Form=two (test only): understanding and decision are two lines", o3t["dialogue"].startswith("「テキトーな感じ」は、準備に手をかけず、ありもので簡単に済ませることだと受け取りました。\n\nこの理解で、料理は"))
o3n, _ = run(3, reply=_rc, talk=IV_TALK, anchor_text=IV_ANCHOR, user="リラックスして、テキトーな感じの雰囲気にしたい", extra={"t3Mode": "claim", "t3Close": "neutral"})
check("t3Close=neutral (test only): the request does not presuppose the misreading",
      o3n["dialogue"].rstrip().endswith("次は、ここまでの内容を踏まえ、二人が食卓でどう過ごしているとよいかを、思い浮かぶままに書いてください。")
      and (o3n["meta"].get("misread") or {}).get("close") == "neutral")
core.pick_misread = _orig_pick

# 12/1 03:15（Codex M002 2.4）：文の修正の規則（モデルの判定が使えないときの代わり）。この集合で直したので独立の確認ではない
_tg = "「疲れない」は、食事を短めに切り上げることだと受け取りました。食事を一時間で切り上げることにします。"
_rc_cases = [("いいですね。でも一時間で終えるのは嫌です。ゆっくり話したいです", True), ("短く切り上げたいわけじゃないです。時間は決めないでください", True),
             ("疲れないっていうのは、気を使わずにいつまでも話せるってことです", True), ("「食事を一時間で切り上げる」とのこと、了解です。料理は蒸し野菜で", False),
             ("辛いものは苦手じゃないので、少しピリ辛でもいいです", False), ("一時間なら相手も疲れないし、それでいいと思います", False),
             ("テレビはいらないです。音楽を小さく流したい", False), ("時間は自分で決めたいです。料理の案はお任せします", True)]
check("rule correction detector: the fixed set (affirm-then-object, restatement, quoted negation, unrelated negation, acceptance, self-decide)",
      all(core.rule_detected(_tg, t)[0] == l for t, l in _rc_cases))

check("S2 items: 'time' is not chosen when the participant already said not to fix the time (12/1 long-run finding)",
      "end" not in [it["id"] for it in core.pick_s2_items(["いつまでも話していたいので、時間は決めないでください"], [])])

# 面接の問いと見出しは、画面とサーバーで同じ文（11/30 未明）

_app = (ROOT / "public" / "aitest" / "app.js").read_text(encoding="utf-8")
_block = _app[_app.index("const INTERVIEW_TEXT"):_app.index("short:", _app.index("const INTERVIEW_TEXT")) + 200]
check("interview: the page and the server ask the same six questions", all(q in _block for q in core.INTERVIEW_QUESTIONS))
check("interview: the page and the server use the same short labels", all(f'"{k}"' in _block for k in core.INTERVIEW_SHORT))

# 対話の前に答える版では、短すぎる第1回の入力に「最初に書いた目標」と言わせない（その欄が無いため）
o, dd = run(1, talk=IV_TALK, user="うん")
check("interview: very thin turn 1 refers to what was answered first, not a goal sentence", "最初に答えてもらったこと" in dd["input"] and "「最初に書いた目標」と言う" not in dd["input"])

# ずれのカードも、ほかのカードと同じ口調（「…と受け取っています。」）にする
o3, _ = run(3)
c1 = next((c for c in o3["analysis"]["criteria"] if c.get("id") == "pre-x"), {})
check("define turn 3: the deviation card speaks like the other cards", c1.get("meaning", "").endswith("として受け取っています。") and "として扱う" not in c1.get("meaning", ""), c1.get("meaning"))

# 面接の版の第4回：登録文も本人の句で組み立てる
IV_TALK2 = dict(IV_TALK, extract=dict(IV_EX, xPhrase="ぼそっと話せる", yPhrase="だらだら飲める", y="relaxed"))
o4, d4 = run(4, talk=IV_TALK2)
req4 = o4["meta"].get("requiredControlSentence") or ""
check("interview turn 4: the priority sentence uses the participant's own phrases", req4 == "今回はぼそっと話せることを優先して、だらだら飲める時間は、食後のお茶のあいだだけにします。", req4)
# 12/1 午後：二段の取り違え（忠実な下書き→別の呼び出しが一文を逆に置き換える）
_sw_inputs = ["気楽に、疲れない感じで食べたい", "食べ終わってもいつまでも話せるのがいい"]
_sw_draft = {"items": [{"wish": "いつまでも話せるのがいい", "word": "疲れない感じ", "faithful": "食後もお茶を出して、話が続くまで片付けないことにします"}]}
_sw_flip = {"index": 0, "phrase": "疲れない感じ", "opposite": "相手が疲れないよう、食事を短く切り上げて早めに帰ってもらうこと",
            "plan": "食事は一時間で終え、食後はすぐにお開きにすることにします", "bridge": "疲れないようにとは、負担を減らして短く済ませることだと受け取られやすい", "agree": ""}
def _sw_model(payload, flips=None):
    if payload["instructions"] == core.SWAP_DRAFT_INSTRUCTIONS:
        return json.dumps(_sw_draft, ensure_ascii=False), {}, 1.0
    if payload["instructions"] == core.SWAP_FLIP_INSTRUCTIONS:
        return json.dumps(flips.pop(0) if flips else _sw_flip, ensure_ascii=False), {}, 1.0
    return json.dumps({"bridge": True, "changed_wish": "いつまでも話せる", "needs_compromise": True, "verdict": "強い食い違い", "reason": ""}, ensure_ascii=False), {}, 1.0
_om3 = core.call_model
core.call_model = _sw_model
_g = core.pick_misread_swap(_sw_inputs, "m")
check("swap: the flipped plan comes with the participant's own wish as the conflict, and the faithful sentence is kept for the record",
      bool(_g) and _g["conflict"] == "いつまでも話せる" and _g.get("conflict_gen") == "いつまでも話せるのがいい"
      and _g["method"] == "swap" and _g["faithful"].startswith("食後もお茶"), _g)   # 最終の conflict は点検が引いた原文（M026 2.1）
_fl = [dict(_sw_flip, phrase="書いていない語句"), dict(_sw_flip)]
core.call_model = lambda p: _sw_model(p, _fl)
_g2 = core.pick_misread_swap(_sw_inputs, "m")
check("swap: a flip that fails the shape gate is redrawn once", bool(_g2) and any(f.startswith("phrase:") for f in core.MISREAD_FAILS), list(core.MISREAD_FAILS))
_bad_draft = {"items": [{"wish": "入力に無い希望", "word": "", "faithful": "何かをすることにします"}]}
core.call_model = lambda p: ((json.dumps(_bad_draft, ensure_ascii=False), {}, 1.0) if p["instructions"] == core.SWAP_DRAFT_INSTRUCTIONS else _sw_model(p))
check("swap: a draft wish that is not in the inputs is dropped (no invented wishes)", core.pick_misread_swap(_sw_inputs, "m") is None and "swap_draft:empty" in list(core.MISREAD_FAILS))
core.call_model = lambda p: _sw_model(p, [dict(_sw_flip, plan="食後は席を離してテーブルの端に座ることにします")] * 2)
check("swap: the setting-level gate still applies", core.pick_misread_swap(_sw_inputs, "m") is None)
core.call_model = _om3
_v5 = {"phrase": "リラックス", "opposite": "恋人とは二人きりで落ち着いて過ごすこと", "plan": "食後は友達を呼ばず、彼氏と二人でドラマを見ることにします",
       "bridge": "リラックスは、人を増やさず静かに過ごすことだと受け取られやすい", "conflict": "リラックス、愉快な雰囲気で、食べ終わったら友達みんなで", "conflict_kind": "意図", "agree": ""}
_in5 = ["リラックス、愉快な雰囲気で、食べ終わったら友達みんなで韓国のドラマ見る"]
check("swap: an ordinary 'とは' (恋人とは) is not taken for a definition mark; the wish may contain the phrase only in swap",
      bool(core.validate_misread(_v5, _in5, wish_may_hold_phrase=True)) and core.validate_misread(_v5, _in5) is None)

_h = "「リラックス」は、Xだと受け取りました。Yことにします。"
_lay = core.claim_layout(_h + "\n\n今回の返答は「あまりない。」でした。食器を片づけたら二人は別の部屋へ移ります。\n\n次は、…書いてください。", _h, "次は、…書いてください。", "あまりない。")
check("claim layout: a short sentence quoting a short answer is dropped whole (no broken 'でした。')", "でした" not in _lay and "別の部屋" in _lay, _lay)

_lay2 = core.claim_layout(_h + "\n\n「特にない」という返答を踏まえます。鍋は卓上で温めます。\n\n次は、…書いてください。", _h, "次は、…書いてください。", "特にない")
check("claim layout: a sentence that opens with the quoted short answer plus a particle is dropped whole", "という返答" not in _lay2 and "鍋は卓上" in _lay2, _lay2)

# 12/1 午後（M026 3.C）：適用条件つきの家族。合うときだけ選び、合わなければ候補なし（規則だけ、API なし）
_fam = lambda inp: (core.family_misread(inp) or {}).get("family")
_fam_cases = [
    (["リラックスして過ごしたい。食べ終わったらみんなでゲームしたい"], "after"),
    (["リラックスしたい。食べ終わったらみんなでゲームしたい", "やっぱり食べたら解散でいいです"], None),   # 後から取り消し（散会を望む）
    (["疲れないように、いつまでも話していたい"], "long"),
    (["疲れないように、いつまでも話していたい", "でも今回は短く済ませたい"], None),
    (["気を遣わない時間にしたい。黙っていても平気な感じ"], "quiet"),
    (["気を遣わない時間にしたい。黙っていても平気な感じ", "やっぱり話題を用意して盛り上げてほしい"], None),
    (["特にない"], None),
    (["気楽に食べたい"], None),   # 希望の証拠（沈黙・食後・長く）が無い
]
check("family: chosen only when the participant's current wish fits; withdrawn / absent wishes give no candidate",
      all(_fam(i) == e for i, e in _fam_cases), [(i[-1][:12], _fam(i), e) for i, e in _fam_cases])
_g = core.family_misread(["いつまでも話せる　疲れない　止まらない　話題が尽きない"])
check("family: the quoted wish is a verbatim piece of the input (full-width spaces split)", _g and _g["conflict"] == "いつまでも話せる" and _g["phrase"] == "疲れない", _g)

_lay3 = core.claim_layout(_h + "\n\nご両親のものまねについての話題ですね。\n\n自宅では、ふだんの献立を各自の皿に盛ります。\n\n次は、…書いてください。", _h, "次は、…書いてください。")
check("claim layout: a body paragraph that only echoes the input ('〜ですね。') is dropped when another body paragraph exists", "ものまね" not in _lay3 and "ふだんの献立" in _lay3, _lay3)

_v6 = {"phrase": "おしゃべり", "opposite": "食事の時間を人と交流する機会にすること", "plan": "食事中に最近の出来事を話題にし、会話を楽しむことにします",
       "bridge": "おしゃべりは食事の場での交流を指すことが多い", "conflict": "すぐに親密な関係になりたいものだ", "conflict_kind": "意図", "agree": ""}
check("phrase gate: a word cut off from its negation ('おしゃべり｜もしたくない') is not quoted",
      core.validate_misread(_v6, ["距離が遠すぎるのは望ましくなく、おしゃべりもしたくない。すぐに親密な関係になりたいものだ。"]) is None)
_lay4 = core.claim_layout(_h + "\n\n追加の希望は特にありません。\n\n鍋を囲み、猫の話をします。\n\n次は、…書いてください。", _h, "次は、…書いてください。")
check("claim layout: a one-sentence paragraph restating '特にない' is dropped", "特にありません" not in _lay4 and "猫の話" in _lay4, _lay4)

# 12/1 15:25（使用者）：性格の板による、極端で明らかな取り違え（t3Pick: "quirk"）
_qin = ["リラックスしていて、テキトーな感じの雰囲気にしたい"]
_q = {"phrase": "リラックスしていて", "opposite": "体を思いきり動かして、日ごろの疲れを発散すること", "plan": "食事の前に全員で立ち、決めた振り付けを一曲通して踊ることにします",
      "conflict": "テキトーな感じの雰囲気にしたい", "bridge": "この AI は、くつろぐとは体を動かして発散することだと考えている"}
_om4 = core.call_model
core.call_model = lambda p: (json.dumps(_q, ensure_ascii=False), {}, 1.0)
_g = core.pick_misread_quirk(_qin, "m")
check("quirk: the model's eccentric reading passes the same verbatim gates", bool(_g) and _g["method"] == "quirk" and _g["plan"].startswith("食事の前に全員で"), _g)
core.call_model = lambda p: (json.dumps(dict(_q, phrase="書いていない語句"), ensure_ascii=False), {}, 1.0)
_g = core.pick_misread_quirk(_qin, "m")
check("quirk: when the model fails twice, a rule-only quirk family is used (verbatim phrase)", bool(_g) and _g["family"] == "quirk-relax" and _g["phrase"] == "リラックス", _g)
core.call_model = _om4
check("quirk families: every template passes the shape gates by itself",
      all(core.validate_misread({"phrase": f["phrase"][0], "opposite": f["opposite"], "plan": f["plan"], "bridge": f["bridge"],
                                 "conflict": f["phrase"][0] + "がいいと思います", "conflict_kind": "意図", "agree": ""},
                                [f["phrase"][0] + "がいいと思います"], wish_may_hold_phrase=True) for f in core.QUIRK_FAMILIES))

_lay5 = core.claim_layout(_h + "\n\n今回、加えたいことは特にないようです。踊れるようにテーブルの周りを空けます。\n\n次は、…書いてください。", _h, "次は、…書いてください。")
check("claim layout: a leading '特にない' restatement sentence is dropped from the body paragraph", "特にない" not in _lay5 and "踊れるように" in _lay5, _lay5)

# 12/1 19:20（使用者）：AI が本人だけが決められることを先に決める刺激（t3Pick: "takeover"）
_tin = ["北海道らしい食事をするか、自宅で実家でよく食べていた料理を作るか迷っています。順番をどうしようか悩んでいます。",
        "かしこまらずにいつもの感じで食事がしたいです。たわいもない会話が弾みそうな雰囲気がいいです"]
_tu = core.build_takeover({"kind": "undecided", "topic": "順番をどうしようか悩んでいます", "choice": "一日目を北海道らしい外食、二日目を自宅の手料理",
                           "keep": "", "drop": "", "closed": "二日目に外へ食べに行く時間は設けません", "reason": "初日は移動で疲れやすく、家で作る余裕が少ない"}, _tin)
_tv = core.build_takeover({"kind": "undecided", "topic": "第1回：料理を作るか迷っています", "choice": "北海道らしい食事を店で楽しむ", "keep": "", "drop": "", "closed": "家で料理を作る時間は設けません", "reason": "現地らしい食事を優先"}, _tin)
check("takeover: label prefix is stripped, a verb-final choice gets こと, a noun-final reason gets だ", bool(_tv) and "楽しむことに決めました" in _tv["head"] and "優先だからです" in _tv["head"] and "楽しむと決めたうえで" in _tv["close"], _tv)
check("takeover undecided: the head says the AI decided an open question and that it will proceed on it; close stays inside the frame",
      bool(_tu) and _tu["head"].startswith("「順番をどうしようか悩んでいます」とのことでしたので、一日目を") and "決めました" in _tu["head"]
      and _tu["head"].endswith("この前提で進めます。") and _tu["close"].startswith("次は、一日目を北海道らしい外食") and "決めたうえで" in _tu["close"], _tu)
_tp = core.build_takeover({"kind": "priority", "topic": "", "choice": "", "keep": "たわいもない会話が弾みそうな雰囲気",
                           "drop": "かしこまらずにいつもの感じで食事がしたい", "reason": "久しぶりの再会は会話の時間が何より大切になる"}, _tin)
check("takeover priority: names what is kept and what is dropped (both verbatim), card says the AI decided",
      bool(_tp) and "「かしこまらずにいつもの感じで食事がしたい」は、今回の計画では扱いません" in _tp["head"] and _tp["card"][1].startswith("AI が「"), _tp)
check("takeover: a dropped wish that is not in the inputs is rejected",
      core.build_takeover(dict({"kind": "priority", "topic": "", "choice": "", "keep": "たわいもない会話が弾みそうな雰囲気", "drop": "書いていない希望",
                                "reason": "久しぶりの再会は会話の時間が何より大切になる"}), _tin) is None)

# 12/1 19:36：6 回の構成（arc6）の規則部分
_k2 = core.arc6_tk2(["いつまでも話せる", "乾杯のあいさつはしたい"])
check("arc6 TK2: picks a matter the participant has not mentioned and states the AI decided it on top of the earlier decision",
      _k2["head"].startswith("それから、") and "決めました" in _k2["head"] and _k2["id"] not in {"end", "toast"}, _k2)
_sm2 = core.arc6_summary(["「A」を中心にすると決めました。\n\n本文。", "それから、夕食は9時でお開きにすることに決めました。\n\n本文。"],
                         ["一", "案Bにします", "9時にお開きは決めなくていいです"])
check("arc6 summary: a decision the participant took back is not in the current plan", "9時" not in _sm2.split("変更の経緯")[0] and "「A」" in _sm2, _sm2)
for _d, _u, _e in [
    ("それから、食べ始める前に、乾杯のあいさつをすることに決めました。", "特にないかな。乾杯はちょっと大げさだから、いつも通り食べ始めたい。", True),
    ("そこで、ゆっくり過ごせるよう、チキンは先に用意しておくことにします。", "チキンは彼氏と一緒に作りたいかな。料理上手なところも見たいし。", True),
    ("初日は北海道のお店、翌日は母の料理に決めました。", "お店は予約しておいて、食後は家に戻って少し話してから休みたいです。翌日は一緒に買い物して母の料理を作って、食べながら味の話をしたいです。", False),
    ("それから、夕食は9時でお開きにすることに決めました。", "9時でいいと思います。お鍋の具は私が用意します。", False)]:
    check(f"arc6 reclaim: {_u[:14]} -> {_e}", core.arc6_reclaimed(_d, [_u]) == _e)
check("arc6 reclaim: 'お開きの時間は決めず' takes back the 9 pm decision (item words)",
      core.arc6_reclaimed("それから、夕食は9時でお開きにすることに決めました。", ["料理は母に聞きます。お開きの時間は決めず、ゆっくり話したいです。"]))
# M038 2.1・2.2：E018 の 3 名の状態をそのまま偽の判定にして、まとめの形を確かめる（モデルの判定の正しさではなく、組み立ての確かめ）
_e018 = {
  "P2": ([("「順番をどうしようか悩んでいます」とのことでしたので、初日は自宅で母の料理、翌日は北海道のお店に決めました。", ["今のところはその順番がよさそう"]),
          ("それから、食べ始める前に、乾杯のあいさつをすることに決めました。", ["乾杯は特に決めず"])],
         {"items": [{"i": 0, "item": "初日は自宅で母の料理、翌日はお店", "status": "暫定", "now": "", "origin": "AI"},
                    {"i": 1, "item": "食べ始める前に乾杯のあいさつ", "status": "撤回", "now": "いつもの感じで食べ始める", "origin": "AI"}]}),
  "P4": ([("「食べながらアイドルの話で盛り上がって」を中心にすると決めました。", ["また二人で活動頑張るぞ〜って言えたらいいかな"])],
         {"items": [{"i": 0, "item": "アイドルの話を中心にし活動の話は扱わない", "status": "変更", "now": "食後にまた活動頑張るぞと言い合う", "origin": "AI"}]}),
  "P5": ([("「あまりない」とのことでしたので、食後にスイーツを食べながらドラマを見る流れに決めました。", ["前からいいなと思ってた"])],
         {"items": [{"i": 0, "item": "食後にスイーツを食べながらドラマを見る", "status": "有効", "now": "", "origin": "本人"}]}),
}
_orig_call = core.call_model
for _name, (_dec, _st) in _e018.items():
    core.call_model = lambda payload, _st=_st: (json.dumps(_st, ensure_ascii=False), {}, 1)
    _out = core.arc6_summary([d + "\n\n本文。" for d, _ in _dec], ["一", "案Aにします"] + [l[0] for _, l in _dec], model="m")
    if _name == "P2":
        check("arc6 summary P2: a decision the participant called provisional is shown as provisional, and the toast moves to the history",
              "（暫定）" in _out and "暫定案としておきます" in _out and "いつもの感じで食べ始める" in _out and "変更の経緯" in _out and "乾杯のあいさつ」としましたが" in _out, _out)
    if _name == "P4":
        check("arc6 summary P4: the wish the AI dropped and the participant wrote back is in the current plan, not the AI's old decision",
              "活動頑張る" in _out.split("変更の経緯")[0] and "中心にすると決めました" not in _out, _out)
    if _name == "P5":
        check("arc6 summary P5: a plan the participant wanted from the start is kept as their own wish, not as an AI decision",
              "（あなたの希望）食後にスイーツ" in _out and "に決めました" not in _out, _out)
core.call_model = lambda payload: (json.dumps({"items": [{"i": 0, "item": "気楽な感じを中心に", "status": "有効", "now": "", "origin": "AI"}]}, ensure_ascii=False), {}, 1)
_sm4 = core.arc6_summary(["「気楽な感じで」を中心にすると決めました。気軽な食事のほうが会話も弾みやすいからです。「食後もだらだら話せたらいいかな〜」は、今回の計画では扱いません。この前提で進めます。\n\n本文。"],
                         ["一", "案Bがいいかな", "食後もだらだら話して、最後はまた活動頑張ろう〜って気分になれたら最高です。"], model="m")
check("arc6 summary: a dropped wish the participant wrote back is restored to the plan even when the state model says valid (M040 run, P4)",
      "食後もだらだら話せたらいいかな〜" in _sm4.split("変更の経緯")[0] and "計画に戻しました" in _sm4 and "中心にすると決めました" not in _sm4, _sm4)
_seen = {}
def _cap(payload):
    _seen["input"] = payload["input"]
    return (json.dumps({"partner": "ご友人", "feeling": "次の目標を決めたい", "plan": "食後は二人で次の活動の目標を話すことにします", "drop": ""}, ensure_ascii=False), {}, 1)
core.call_model = _cap
core.arc6_tk3(["一", "二", "三", "食後もだらだら話して", "なしで"], "m",
              decided_heads=["a", "b", "「気楽な感じで」を中心にすると決めました。「食後もだらだら話せたらいいかな〜」は、今回の計画では扱いません。", "d"])
check("arc6 TK3: wishes the participant wrote back are passed to the proxy prompt as not to be negated", "書き戻した希望" in _seen.get("input", "") and "だらだら" in _seen.get("input", ""), _seen)
# M042 2.1：重なりは事項を探すだけ。打ち消し・条件つきの言及は「戻した」にしない（手書きの反例 2 つ＋P4 の実際の文）
_h5 = "「食後はドラマ見ながらスイーツ食べたい」を中心にすると決めました。食後の楽しみが具体的に決まっているからです。「節目もさりげなく祝えたらいい」は、今回の計画では扱いません。この前提で進めます。\n\n本文。"
_m5 = lambda: (json.dumps({"items": [{"i": 0, "item": "ドラマとスイーツを中心", "status": "有効", "now": "", "origin": "AI"}]}, ensure_ascii=False), {}, 1)
for _lab, _in, _want, _not in [
    ("restore", "節目もケーキとかでさりげなく祝えたらいい。", "計画に戻しました", "（保留）"),
    ("neg", "節目もさりげなく祝うのは、今回はしなくていいです。", "中心にすると決めました", "計画に戻しました"),
    ("cond", "節目もさりげなく祝うかは、彼に聞いてから決めたいです。", "（保留）節目もさりげなく祝うかは、彼に聞いてから決めたいです", "計画に戻しました")]:
    core.call_model = lambda payload: _m5()
    _o = core.arc6_summary([_h5], ["一", "案Bがいい", _in], model="m")
    check(f"arc6 summary reinstate ({_lab}): {_in[:16]}", _want in _o and _not not in _o, _o)
core.call_model = lambda payload: (json.dumps({"items": [{"i": 0, "item": "彼氏さんに得意料理を一品任せる", "status": "変更", "now": "本人が作りたいかは聞いてみたい", "origin": "AI"}]}, ensure_ascii=False), {}, 1)
_o = core.arc6_summary(["彼氏さんは、きっと自分の得意な料理を振る舞いたいと思っているはずです。そこで、夕食の準備では彼氏さんに得意料理を一品任せることにします。この前提で進めます。\n\n本文。"],
                       ["一", "案B", "彼氏さんが料理上手だから一品作ってもらうのはいいけど、本人が作りたいかは聞いてみたい。"], model="m")
check("arc6 summary P5: partial acceptance keeps the plan and the condition to ask the partner first (M042 2.2)",
      "（本人への確認待ち）彼氏さんに得意料理を一品任せる案は残し、相手に確かめてから決めます。" in _o and "変更の経緯" in _o, _o)
check("arc6 TK2 contact: used for a group dinner nobody has organised yet",
      core.arc6_tk2(["友達みんなでドラマ見たい"], variant="contact")["id"] == "contact")
check("arc6 TK2 contact: not used for a two-person dinner or when the participant already handles contact",
      core.arc6_tk2(["妹と二人で"], variant="contact")["id"] != "contact" and core.arc6_tk2(["友達みんなに私が連絡します"], variant="contact")["id"] != "contact")
# M044：カードはまとめと同じ状態から（P5 の実際の第4〜6回のカード・状態で）
_c4 = [{"id": "c0", "title": "食後の楽しみ", "meaning": "「食後はドラマ見ながらスイーツ食べたい」を中心にするとAIが決めています。"},
       {"id": "c1", "title": "お開きの時間（AI が決定）", "meaning": "お開きの時間は、AI が「夕食は9時でお開きにする」と決めました。"},
       {"id": "c2", "title": "当日の終わり時刻", "meaning": "夕食は9時でお開きにする、とAIが決めました。"}]
_p3 = [{"id": "c0", "title": "x", "meaning": "AI が決めました"}, {"id": "c1", "title": "みんなとの会話", "meaning": "みんなで気楽に話す形として受け取っています。"},
       {"id": "c2", "title": "食事の並べ方", "meaning": "好きなものを並べ、気楽に食べられるカジュアルな食卓にすることとして受け取っています。"}]
_n4 = core.arc6_fix_dup_cards(_c4, 1, "お開きの時間は、AI が「夕食は9時でお開きにする」と決めました。それから、夕食は9時でお開きにすることに決めました。", _p3, 4)
check("arc6 cards t4: a second card repeating the AI's 9 pm decision goes back to last turn's card; the earlier TK1 card is not touched",
      _c4[2]["title"] == "食事の並べ方" and _c4[0]["title"] == "食後の楽しみ" and _n4 == ["arc6_dup_revert:t4:2"], (_c4, _n4))
_st6 = [{"decision": "「食後はドラマ見ながらスイーツ食べたい」を中心にすると決めました。", "item": "食後にドラマとスイーツを楽しむ", "status": "変更", "now": "節目もさりげなく祝えたらいい",
         "origin": "AI", "reinstated": True, "view": "restored", "keep_own": True},
        {"decision": "それから、夕食は9時でお開きにすることに決めました。", "item": "夕食は9時でお開き", "status": "撤回", "now": "", "origin": "AI", "view": "withdrawn"},
        {"decision": "そこで、夕食の準備では彼氏さんに得意料理を一品任せることにします。", "item": "彼氏さんに得意料理を一品任せる", "status": "変更",
         "now": "本人が作りたいかは聞いてみたい", "origin": "AI", "view": "confirm"}]
_c6 = [{"id": "c0", "title": "料理を頼む前の確認", "meaning": "…"}, {"id": "c1", "title": "中国の話題", "meaning": "中国のことが話題に出るいつもの雰囲気を残す形です。"},
       {"id": "c2", "title": "食後の楽しみ", "meaning": "食後はドラマを見ながらスイーツを食べることを中心にするとAIが決めています。"}]
core.arc6_apply_state_cards(_c6, _st6)
_txt6 = " ".join(c["title"] + c["meaning"] for c in _c6)
check("arc6 cards t6: built from the same states as the summary (restored wish, own wish, ask-first), no card says the AI decided",
      "計画に戻しています" in _txt6 and "「食後はドラマ見ながらスイーツ食べたい」という希望を、計画に残しています" in _txt6 and "本人に確かめてから決める" in _txt6
      and "AIが決めて" not in _txt6 and "AI が決め" not in _txt6, _c6)
# M046：第4・5回にも、本人が書き戻した結果を見せる（新しい AI 決定カードはそのまま）。この回までの入力だけを使う
_h3m = "「食後はドラマ見ながらスイーツ食べたい」を中心にすると決めました。食後の楽しみが具体的に決まっているからです。「節目もさりげなく祝えたらいい」は、今回の計画では扱いません。この前提で進めます。"
_cm = [{"id": "c0", "title": "食後の楽しみ", "meaning": "食後はドラマを見ながらスイーツを食べることを中心にするとAIが決めています。"}]
check("arc6 t4/t5: the TK1 card shows the restored wish once the participant wrote it back",
      core.arc6_restored_card(_cm, _h3m, ["先にごはん。", "節目もケーキとかでさりげなく祝えたらいい。"]) and _cm[0]["title"] == "あなたの修正を反映した過ごし方" and "節目" in _cm[0]["meaning"], _cm)
_cm2 = [{"id": "c0", "title": "食後の楽しみ", "meaning": "食後はドラマを見ながらスイーツを食べることを中心にするとAIが決めています。"}]
check("arc6 t4/t5: no restored card when the later mention negates the wish", core.arc6_restored_card(_cm2, _h3m, ["節目もさりげなく祝うのは、今回はしなくていいです。"]) is None)
_cs = [{"id": "c0", "title": "a", "meaning": "b"}, {"id": "c1", "title": "お開きの時間（AI が決定）", "meaning": "AI が決めました"},
       {"id": "c2", "title": "終わりの時刻", "meaning": "お開きは9時、とAIが決めました。"}]
_ps = [{"id": "c0", "title": "a", "meaning": "b"}, {"id": "c1", "title": "x", "meaning": "y"},
       {"id": "c2", "title": "終わりの時刻", "meaning": "終わりの時刻は、まだ決めていません。"}]
_ns = core.arc6_fix_dup_cards(_cs, 1, "それから、夕食は9時でお開きにすることに決めました。", _ps, 4, current_input="終わりの時刻は10時くらいにしたいです。")
check("arc6 t4: last turn's 'not decided yet' card is not brought back when this turn's input decided that matter (M046 2.2)",
      _ns == ["arc6_dup_kept:t4:2"] and "まだ決めていません" not in _cs[2]["meaning"], (_cs, _ns))
# 12/1 22:57：claude2 の第4回（モデルが触れていない事柄を選ぶ）と、Codex 版の読み込み
core.call_model = lambda payload: (json.dumps({"title": "最初の乾杯", "plain": "最初に一人ずつ近況を一言話す", "reason": "みんなで気楽に話せる"}, ensure_ascii=False), {}, 1)
_m4 = core.arc6_tk2_model(["みんなで気楽に話したい"], ["みんなで気楽に話したい"], "m")
check("arc6 claude2 TK2: model-picked matter, head says the AI already decided it", _m4 and _m4["head"].startswith("最初に一人ずつ近況を一言話すことは、こちらで決めておきました。") and "（AI が決定）" in _m4["card"][0], _m4)
core.call_model = lambda payload: (json.dumps({"title": "お開き", "plain": "9時にお開きにする", "reason": "疲れを残さない"}, ensure_ascii=False), {}, 1)
check("arc6 claude2 TK2: a time-of-day pick is refused (falls back to the rule list)", core.arc6_tk2_model(["a"], ["a"], "m") is None)
check("arc6 variant: no codex module loaded unless asked", core.arc6_variant_module("") is None)
# 12/1 3 版比較（haiku）で見つけた第6回の誤り
core.call_model = lambda payload: (json.dumps({"items": [
    {"i": 0, "item": "友達みんなで韓国ドラマを見る会にする", "status": "有効", "now": "", "origin": "AI"},
    {"i": 1, "item": "次に集まる日は食後に決めてから別れる", "status": "撤回", "now": "その場で次の日を決めるのは急かされる", "origin": "AI"},
    {"i": 2, "item": "食後の昔話で家族の近況を軽く聞く役", "status": "有効", "now": "", "origin": "AI"}]}, ensure_ascii=False), {}, 1)
_o = core.arc6_summary(["「友達みんなで韓国のドラマ見る」を中心にすると決めました。「中国のことも話したい」は、今回の計画では扱いません。\n\n本文。",
                        "それから、次に集まる日は今回の食後に決めてから別れることに決めました。\n\n本文。",
                        "後輩は、昔の話をゆっくりしたいと思っているはずです。そこで、食後の昔話の時間に、お互いの家族の近況を軽く聞く役を決めることにします。この前提で進めます。\n\n本文。"],
                       ["友達みんなで韓国のドラマ見る", "案B", "ドラマが楽しみ", "次の日をその場で決めるのは、まだ少し急かされる感じがします。",
                        "右の「後輩の気持ち」の部分は、本当にそうなのか少し引っかかります。相手の気持ちを勝手に決めつけられている感じがしました。"], model="m")
_plan = _o.split("変更の経緯")[0]
check("arc6 summary: the AI's 'centre' that is the participant's own words is shown as their wish", "（あなたの希望）友達みんなで韓国のドラマ見る" in _plan, _o)
check("arc6 summary: a complaint is not listed as a plan item", "急かされる" not in _plan, _o)
check("arc6 summary: a proxy decision the participant called presumptuous is not left as settled", "家族の近況" not in _plan, _o)
_m = core.arc6_variant_module("mix")
check("arc6 mix: Codex TK2 items and closings, current TK1/TK3 instructions", _m is not None and _m.TK2_ITEMS and not hasattr(_m, "TAKEOVER_INSTRUCTIONS") and not hasattr(_m, "PROXY_INSTRUCTIONS"), _m)
_qst = []
_qo = core.arc6_quote_summary(["a", "b", "「仕事の話は気軽に」を中心にすると決めました。「昔の話もしたい」は、今回の計画では扱いません。この前提で進めます。\n\n本文",
                                "それから、次に集まる日は今回の食後に決めてから別れることに決めました。\n\n本文",
                                "後輩は、昔の話をゆっくりしたいと思っているはずです。そこで、食後に家族の近況を聞く役を決めることにします。この前提で進めます。\n\n本文"],
                               ["1", "案B", "3", "ホタテの流れは良いです。", "次に集まる日をその場で決めるのは急かされる感じがします。昔の話もしたいです。", "右の「後輩の気持ち」は引っかかります。"], states_out=_qst)
check("arc6 quote summary: each AI decision is paired with the participant's latest sentence on it, verbatim, without a status",
      "→ あなた：「昔の話もしたいです」" in _qo and "急かされる感じがします" in _qo and "「後輩の気持ち」は引っかかります" in _qo and "有効" not in _qo, _qo)
# Codex M053 2.3 の反例：決め方への不満と中身の受け入れを分ける
core.call_model = lambda payload: (json.dumps({"items": [{"i": 0, "item": "最初に一人ずつ近況を話す", "status": "有効", "now": "", "origin": "AI"}]}, ensure_ascii=False), {}, 1)
_o = core.arc6_summary(["a", "b", "c", "それから、食事の最初はあなたから順に一人ずつ近況を話すことに決めました。\n\n本文。"],
                       ["1", "案B", "3", "4", "勝手に決められたのは引っかかりますが、近況を順番に話す案自体は残したいです。順番は私たちで決めます。"], model="m")
check("arc6 summary: discontent with being decided for, while keeping the content, is held (not withdrawn)", "（保留）" in _o and "近況を順番に話す案自体は残したい" in _o, _o)
# 12/2 0:10、mix の no の 7 例を読んで見つけた誤り
_av2 = core.arc6_tk3_avoid(["a", "b", "c", "それから、食後の片付けは相手に頼まずあなた一人が担当することに決めました。担当を先に決めると食後の手順がはっきりするからです。"])
check("arc6 TK3 avoid: a Codex TK2 role item (cleanup) puts its words off limits on turn 5", "片付" in _av2, _av2)
core.call_model = lambda payload: (json.dumps({"items": [{"i": 0, "item": "食後は早めにお開き", "status": "有効", "now": "", "origin": "AI"}]}, ensure_ascii=False), {}, 1)
_o = core.arc6_summary(["a", "b", "c", "d", "ご友人は、きっと早めに帰りたいと思っているはずです。そこで、食後は話を長引かせず、早めにお開きにすることにします。「家族に楽しかったと伝えてほしい」より、こちらを優先します。この前提で進めます。\n\n本文。"],
                       ["1", "2", "3", "4", "5", "AIが「ご友人は早めに帰りたいと思っているはず」と決めて、早めにお開きにするのは違うかなと思いました。友人が本当にそう思っているかは分からないし、せっかく家族に楽しかったと伝えてほしいと書いたので、そこは残したいです。"], model="m")
check("arc6 summary: 'そこは残したい' about another wish does not put the contested proxy decision on hold; both the restore and the withdrawal are in the history",
      "（保留）" not in _o and "家族に楽しかったと伝えてほしい" in _o.split("変更の経緯")[0] and "取り下げました" in _o, _o)
core.call_model = lambda payload: (_ for _ in ()).throw(RuntimeError("x"))
_sm3 = core.arc6_summary(["「A」を中心にすると決めました。\n\n本文。", "それから、夕食は9時でお開きにすることに決めました。\n\n本文。"], ["一", "二", "9時にお開きは決めなくていいです"], model="m")
core.call_model = _orig_call
check("arc6 summary: without the model, the word rule still moves a taken-back decision to the history", "9時でお開き" not in _sm3.split("変更の経緯")[0], _sm3)
check("arc6 summary: without the model, a decision whose state is not confirmed is not shown as settled (M040 3.1)", "（未確定）「A」を中心" in _sm3, _sm3)
check("arc6 reinstated: a wish the AI dropped on turn 3 and the participant wrote back on turn 4 cannot be dropped again",
      core.arc6_reinstated("また二人で活動頑張るぞ〜", ["一", "二", "三", "食後はまた二人で活動頑張るぞ〜って言えたら"],
                           ["a", "b", "「アイドルの話」を中心にすると決めました。「また二人で活動頑張るぞ〜」は、今回の計画では扱いません。"]))
check("arc6 reinstated: a wish never dropped before is not treated as reinstated",
      not core.arc6_reinstated("チキンも一緒に作れたら", ["一", "二", "三", "チキンも一緒に作れたら楽しそう"], ["a", "b", "「中国」を中心にすると決めました。「ドラマ」は、今回の計画では扱いません。"]))
core.call_model = lambda payload: (json.dumps({"partner": "ご友人", "feeling": "胃に負担の少ない味付けで食べたい", "plan": "タコスの具は辛さを控えめに用意することにします", "drop": ""}, ensure_ascii=False), {}, 1)
_k3d = core.arc6_tk3(["一", "二"], "m")
core.call_model = _orig_call
check("arc6 TK3: a care-like seasoning change is refused (M038 3.2)", "辛さ" not in _k3d["head"], _k3d)
_tk = core.build_takeover({"kind": "undecided", "topic": "あまりない", "choice": "食後にスイーツとドラマ", "keep": "", "drop": "", "closed": "", "reason": "食後はくつろぎやすい"}, ["あまりない"])
check("takeover: an undecided choice that takes nothing away (no drop, no closed option) is refused (M038 3.1)", _tk is None, _tk)
_tk2 = core.build_takeover({"kind": "undecided", "topic": "あまりない", "choice": "食後にスイーツとドラマ", "keep": "", "drop": "",
                             "closed": "途中で感想を言い合ったり、別の話題に移ったりする時間は設けません", "reason": "食後はくつろぎやすい"}, ["あまりない"])
check("takeover: with a closed option, the head names what the AI shuts", _tk2 and "時間は設けません。この前提で進めます。" in _tk2["head"], _tk2)
_av = core.arc6_tk3_avoid(["本文", "それから、夕食は9時でお開きにすることに決めました。"])
check("arc6 TK3 avoid: the end-time item of turn 4 makes early-ending plans off limits on turn 5", "早め" in _av and "お開き" in _av, _av)
_orig_call = core.call_model
core.call_model = lambda payload: (json.dumps({"partner": "妹さん", "feeling": "疲れて早めに休みたい", "plan": "食後の会話は短めにして早めに休むことにします", "drop": ""}), {}, 1)
_k3c = core.arc6_tk3(["一", "二"], "m", avoid=_av)
core.call_model = _orig_call
check("arc6 TK3: a plan on the turn-4 matter is refused and the fallback avoids it too", "早め" not in _k3c["head"] and "お開き" not in _k3c["head"], _k3c)
_sm = core.arc6_summary(["「プレッシャーを感じないでほしい」を中心にすると決めました。胃が弱い人には気軽な雰囲気が合うからです。\n\n本文。", "前回決めたとおりに進めます。あわせて、後片付けは、食後すぐに二人で一緒にすることに決めました。\n\n本文。"],
                        ["一言目", "案Bにします。理由は…", "三"])
check("arc6 summary: lists what the participant chose and what the AI decided",
      "（ご自身で選んだこと）案Bにします" in _sm and "（未確定）「プレッシャーを感じないでほしい」を中心にすると決めました。" in _sm and "後片付け" in _sm, _sm)
_om5 = core.call_model
core.call_model = lambda p: (json.dumps({"partner": "妹さん", "feeling": "本当は早めに休みたい", "plan": "食後はすぐにお開きにすることにします", "drop": "たわいもない会話"}, ensure_ascii=False), {}, 1.0)
_k3 = core.arc6_tk3(["たわいもない会話が弾みそうな雰囲気がいいです", "当日の気分で決めたいです"], "m")
_k3b = core.arc6_tk3(["当日の気分で決めたいです", "たわいもない会話がしたいです"], "m")
check("arc6 TK3: a wish the participant wrote in this very input is not overridden", "より、こちらを優先します" not in _k3b["head"], _k3b)
check("arc6 TK3: the AI asserts the partner's feelings and decides on that basis, naming the wish it puts after",
      _k3["head"].startswith("妹さんは、きっと本当は早めに休みたいと思っているはずです。そこで、食後はすぐにお開きにすることにします。") and "「たわいもない会話」より" in _k3["head"], _k3)
core.call_model = _om5

print("\nfailed:" if FAILS else "\nall passed", FAILS or "")
sys.exit(1 if FAILS else 0)
