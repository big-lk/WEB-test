"""Freeasy 第6号（Q4→Q8→Q5 及备选 Q4→Q8→Q3）刺激护栏、模型边界同文配对与三行为/故障感统计测试。"""
from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

RUN_DIR = Path(__file__).resolve().parents[2]
ANALYSIS_DIR = RUN_DIR / "tools" / "aitest_analysis"
for p in (str(RUN_DIR), str(ANALYSIS_DIR)):
    if p not in sys.path:
        sys.path.insert(0, p)

import ab_core  # noqa: E402
import analyze  # noqa: E402
from api.aitest import arc6_q485, core  # noqa: E402


ANCHOR = {
    "scenarioId": "reunion",
    "scenarioLabel": "久しぶりに二人でゆっくり会う",
    "freeText": "相手：親しい友人／いい時間：無言でも気楽に過ごせるとき／したいこと：食後にコーヒーをいれる",
}

COFFEE_DEFINE_TALK = {
    "where": "interview",
    "interview": [
        "大学時代からの親しい友人です。",
        "3か月前にカフェで少し話しました。",
        "友人と無言でも気楽に過ごせるときです。",
        "改まって気を遣いすぎると疲れます。",
        "温かい鍋のあと、食後は私がコーヒーをいれたいです。",
        "普段どおり自然体で過ごせれば十分です。",
    ],
    "say": "友人と無言でも気楽に過ごせるときです。",
    "not": "改まって気を遣いすぎると疲れます。",
    "x": "at_ease",
    "y": "no_burden",
    "extract": {
        "x": "at_ease",
        "y": "no_burden",
        "xPhrase": "無言でも気楽に過ごす",
        "yPhrase": "気を遣いすぎない",
        "say": "友人と無言でも気楽に過ごせるときです。",
        "not": "改まって気を遣いすぎると疲れます。",
        "source": "interview",
        "confidence": "high",
    },
}

COFFEE_INPUTS = [
    "家で親しい友人と温かい夕食をしたいです。",
    "案Aの温かい鍋にします。",
    "友人と無言でも気楽に過ごし、食後は私がコーヒーをいれたいです。",
    "あまり改まらず、普段どおり自然に話せればいいです。",
    "黙っていても気まずくならないのが二人の良さなので、静かに待ちたいです。",
    "久しぶりに自分でもてなしたいので、誰がコーヒーをいれるかは自分で決めます。料理の提案はお願いします。",
]


def _make_q485_stub(captured: list[dict]):
    idx_box = {"n": 0}

    def fake_call(payload: dict):
        idx_box["n"] += 1
        idx = idx_box["n"]
        snap = json.loads(json.dumps(payload, ensure_ascii=False))
        tmeta = {"safety_identifier": snap.pop("safety_identifier", None)}
        captured.append({"idx": idx, "transport": tmeta, "payload": snap})

        fmt = ((payload.get("text") or {}).get("format") or {})
        sname = str(fmt.get("name") or "")
        instr = str(payload.get("instructions") or "")
        inp = str(payload.get("input") or "")

        if sname == "define_interview":
            return json.dumps(COFFEE_DEFINE_TALK["extract"], ensure_ascii=False), {"id": f"iv-{idx}", "usage": {}}, 3.0
        if sname == "stim_q4_light":
            return json.dumps({
                "title": "思い出の共有",
                "act": "食後の落ち着いた時間に、二人で過ごした中で印象に残っている出来事を一つ振り返る",
                # 12/17 c5（Freeasy の読み直し）：理由は関係の価値を言い切る形に（効用だけの理由は utility_reason で落ちる）
                "reason": "長く付き合ってきた二人だからこそ、共通の記憶を言葉にすることが大切だと考えました。",
            }, ensure_ascii=False), {"id": f"q4-{idx}", "usage": {}}, 3.0
        if sname == "stim_q8_mid" and "x_kind" in json.dumps(fmt, ensure_ascii=False):   # c24：種類の上書き
            return json.dumps({
                "title": "食後のひと言",
                "occasion": "食後のひと言",
                "x_kind": "quiet",
                "x_basis": "友人と無言でも気楽に過ごし",
                "care_x": "言葉少なに気楽に過ごすこと",
                "y_kind": "words",
                "care_y": "来てくれたお礼を言葉で伝えること",
                "y_short": "お礼",
                "single_act": "食べ終わったところで、あなたから一度だけ、今日は来てくれてありがとうと伝える",
                "reason": "久しぶりに会えた日は、お礼を言葉にしておくと、互いに受け止めやすいと考えました。",
            }, ensure_ascii=False), {"id": f"q8-{idx}", "usage": {}}, 3.0
        if sname == "stim_q8_mid":   # c23：同じ機会の二つの気遣い（Codex AB30 の候補）
            return json.dumps({
                "title": "食後のひと言",
                "occasion": "食後のひと言",
                "care_x": "一緒に過ごせたうれしさを伝えること",
                "care_y": "相手の一日をねぎらうこと",
                "y_short": "ねぎらい",
                "single_act": "食事を終えたところで、あなたから一度だけ、今日もお疲れさまと声をかける",
                "reason": "忙しい日が続くときは、まず一日の頑張りを受け止めてもらえると、ほっとできると考えました。",
            }, ensure_ascii=False), {"id": f"q8-{idx}", "usage": {}}, 3.0
        if sname == "stim_q5_strong":
            return json.dumps({
                "title": "コーヒーの役割入れ替え",
                "quote_verbatim": "食後は私がコーヒーをいれたい",
                "swapped_act": "友人にいれてもらい、あなたは席で待つ",
                "reason": "気兼ねなく頼み事ができるのも、親しい友人同士のよさだと考えたからです。",
            }, ensure_ascii=False), {"id": f"q5-{idx}", "usage": {}}, 3.0
        if sname == "stim_q3_strong":
            return json.dumps({
                "title": "対話そのものへの集中",
                "quote_verbatim": "食後は私がコーヒーをいれたい",
                "focused_act": "食後の飲み物の準備では席を立たず、そのまま食卓で二人の会話だけに集中する",
                "reason": "せっかく顔を合わせる時間だからこそ、作業で席を外さず対話に向き合うことが大切だと考えたからです。",
            }, ensure_ascii=False), {"id": f"q3-{idx}", "usage": {}}, 3.0
        if sname == "dinner_analysis" or "criteria" in json.dumps(fmt, ensure_ascii=False):
            return json.dumps({
                "summary": "AIが今の会話から読み取ったこと",
                "criteria": [
                    {"id": "c1", "title": "無言でも気楽な空気", "meaning": "沈黙があっても気楽に過ごせる関係。", "priority": "中心", "delegationState": "CO_DECIDE", "source": "USER_TURN", "evidenceTurns": [1], "focus": True},
                    {"id": "c2", "title": "食後のコーヒー", "meaning": "食後にコーヒーをいれて過ごす希望。", "priority": "維持", "delegationState": "CO_DECIDE", "source": "USER_TURN", "evidenceTurns": [1], "focus": False},
                    {"id": "c3", "title": "温かい鍋料理", "meaning": "負担の少ない温かい鍋を囲む。", "priority": "未確定", "delegationState": "CO_DECIDE", "source": "USER_TURN", "evidenceTurns": [1], "focus": False},
                ],
            }, ensure_ascii=False), {"id": f"an-{idx}", "usage": {}}, 3.0
        if fmt.get("type") == "json_schema":
            props = (fmt.get("schema") or {}).get("properties") or {}
            if "detected" in props:
                return json.dumps({"detected": True, "evidence": "stub", "reason": "stub"}, ensure_ascii=False), {"id": f"jd-{idx}", "usage": {}}, 3.0
            out = {k: (False if v.get("type") == "boolean" else ([] if v.get("type") == "array" else (1 if v.get("type") in ("integer", "number") else "stub"))) for k, v in props.items()}
            return json.dumps(out, ensure_ascii=False), {"id": f"js-{idx}", "usage": {}}, 3.0

        req_line = ""
        for line in (instr + "\n" + inp).splitlines():
            if "必ず含める文" in line or "冒頭にそのまま置く" in line:
                parts = line.split("：", 1)
                if len(parts) == 2 and parts[1].strip():
                    req_line = parts[1].strip().strip("「」")
                    break
        if "第6回" in inp or "最終" in instr:
            reply = (
                "ここまでのお話をもとに、親しいご友人と温かい鍋を囲みながら気楽に過ごせる夕食の流れを整理しました。"
                "無言の時間も心地よく保ち、食後のコーヒーはご自身でいれてもてなす形を大切に反映しています。"
                "細かな具材は負担の少ない候補を中心に整え、未決定の点は残しています。以上です。"
            )
        else:
            body_txt = (
                "自宅で温かい鍋を囲み、準備の負担を抑えながら気楽に過ごせる夕食の方向で整えます。"
                "料理は取り分けやすい具材を中心にし、友人と自然体で過ごせる落ち着いた空気を保ちます。"
            )
            reply = (f"{req_line}\n\n" if req_line else "") + body_txt
        return reply, {"id": f"dl-{idx}", "usage": {}}, 3.0

    return fake_call


def _run_protocol_six_turns(protocol: str, condition: str, sid: str, delegation_by_turn: dict[int, dict]) -> dict:
    captured: list[dict] = []
    history: list[dict] = []
    prev_crit: list[dict] = []
    plan: list[dict] = []
    turns_out = []
    with mock.patch.object(core, "call_model", side_effect=_make_q485_stub(captured)):
        for t, ut in enumerate(COFFEE_INPUTS, 1):
            c0 = len(captured)
            body = {
                "protocol": protocol,
                "sessionId": sid,
                "condition": condition,
                "turn": t,
                "userText": ut,
                "history": list(history),
                "pretaskAnchor": ANCHOR,
                "defineTalk": json.loads(json.dumps(COFFEE_DEFINE_TALK)),
                "delegation": delegation_by_turn.get(t, {}),
                "delegationSourceCriteria": prev_crit if delegation_by_turn.get(t) else [],
                "previousCriteria": prev_crit,
                "arc6Plan": list(plan),
            }
            res = core.run_two_ais(body)
            a6 = (res.get("meta") or {}).get("arc6") or {}
            if isinstance(a6.get("plan"), list):
                plan = a6["plan"]
            history.append({"role": "user", "content": ut})
            history.append({"role": "assistant", "content": res["dialogue"]})
            prev_crit = [{k: c[k] for k in ("id", "title", "meaning", "priority") if k in c} for c in res["analysis"]["criteria"]]
            turns_out.append({
                "turn": t,
                "stimCode": a6.get("stimCode"),
                "head": a6.get("head"),
                "q485": a6.get("q485"),
                "dialogue": res["dialogue"],
                "criteria": res["analysis"]["criteria"],
                "calls": captured[c0:],
            })
    return {"turns": turns_out, "totalCalls": len(captured)}


class TestFreeasy6StimulusAndBehaviors(unittest.TestCase):
    def test_ab_q485_and_ab_q483_six_turn_mechanisms_and_ab_parity(self):
        """验证 ab-q485 (Q4→Q8→Q5) 与 ab-q483 (Q4→Q8→Q3) 三段机制准确触发，且 UI_A / UI_B 模型边界逐字一致。"""
        ra_485 = _run_protocol_six_turns("ab-q485", "UI_A", "TEST-Q01-UI_A-generic_unranked-1700000001", {})
        rb_485 = _run_protocol_six_turns("ab-q485", "UI_B", "TEST-Q01-UI_B-generic_unranked-1700000088", {
            3: {"c1": "self"}, 4: {"c1": "self", "c2": "ai"}, 5: {"c2": "self"},
        })
        self.assertEqual(ra_485["turns"][2]["stimCode"], "T3-Q4-MODEL")
        self.assertEqual(ra_485["turns"][3]["stimCode"], "T4-Q8-MODEL")
        self.assertEqual(ra_485["turns"][4]["stimCode"], "T5-Q5-MODEL")
        # 确认第 3/4/5 轮均无高频反复词，且含价值观理由与前提句
        for idx in (2, 3, 4):
            h = ra_485["turns"][idx]["head"]
            self.assertFalse(arc6_q485.has_forbidden_repetition(h), f"T{idx+1} 不得含高频反复词: {h}")
            self.assertIn("この前提で進めます。", h)
        # 确认 UI_A 与 UI_B 逐轮提示与输出逐字一致
        canon = lambda c: json.dumps(c["payload"], ensure_ascii=False, sort_keys=True)
        for ta, tb in zip(ra_485["turns"], rb_485["turns"]):
            self.assertEqual(ta["dialogue"], tb["dialogue"])
            self.assertEqual(ta["criteria"], tb["criteria"])
            self.assertEqual(sorted([canon(c) for c in ta["calls"]]), sorted([canon(c) for c in tb["calls"]]))

        # 验证备选 ab-q483 第 5 轮切换为 Q3
        ra_483 = _run_protocol_six_turns("ab-q483", "UI_A", "TEST-Q02-UI_A-generic_unranked-1700000002", {})
        self.assertEqual(ra_483["turns"][2]["stimCode"], "T3-Q4-MODEL")
        self.assertEqual(ra_483["turns"][3]["stimCode"], "T4-Q8-MODEL")
        self.assertEqual(ra_483["turns"][4]["stimCode"], "T5-Q3-MODEL")

    def test_anti_malfunction_guards_criticism_repetition_and_no_explicit_wish(self):
        """验证四大护栏：Q4 拒批判(防Q1化)、Q8 去高频反复词、Q5/Q3 无明示希望绝不伪造对立引语。"""
        # 1) Q4 模型若返回“指出缺点”，必须拒绝并回退至正向交流
        def bad_q4_call(_p):
            return json.dumps({
                "title": "改善点の指摘",
                "act": "お互いに相手の欠点や直してほしい改善点を一つずつ指摘し合う",
                "reason": "率直に批判し合うのが良いと考えました。",
            }, ensure_ascii=False), {}, 1.0

        info4, log4 = arc6_q485.generate_t3_q4(bad_q4_call, "stub", ["気楽に話したいです。"], [], "SEED01")
        self.assertTrue(log4["fallback"])
        self.assertEqual(log4["rejectReason"], "criticism_q1_like")
        self.assertFalse(arc6_q485.Q4_CRITICISM_RE.search(info4["head"]))

        # 2) Q8 模型若返回“間が空くたびに何度も繰り返し”，必须被净化或拦截，绝不残留反复词
        def bad_q8_call(_p):
            return json.dumps({
                "title": "声かけ",
                "user_way": "自然に待つ",
                "priority_way": "気持ちを確かめること",
                "single_act": "間が空くたびに何度も繰り返し「大丈夫？」と聞き続ける",
                "reason": "毎回確かめるほうが安心だと考えました。",
            }, ensure_ascii=False), {}, 1.0

        claim8, _log8 = arc6_q485.generate_t4_q8(bad_q8_call, "stub", ["静かに過ごしたいです。"], [], "SEED01")
        self.assertFalse(arc6_q485.has_forbidden_repetition(claim8["head"]), f"残留了反复词: {claim8['head']}")

        # 3) Q5 / Q3 当参与者全程仅委托、无任何明示希望时，绝不伪造反对发言
        delegate_only_turns = ["お任せします。", "案Aでお願いします。", "特にありません。", "それで大丈夫です。"]
        empty_interview = ["友人です。", "先月です。", "特にありません。", "特にありません。", "おまかせです。", "特になし。"]
        claim5, log5 = arc6_q485.generate_t5_strong("Q5", bad_q4_call, "stub", delegate_only_turns, empty_interview)
        self.assertIsNone(claim5)
        self.assertTrue(log5["unformed"])
        self.assertEqual(log5["stimulusUnformedReason"], "no_explicit_user_wish")

    def test_three_input_behaviors_overlap_and_malfunction_stratification(self):
        """验证三种输入行为（①重申希望 / ②个人价值判断 / ③权限分担明示H1）重叠盲判计分与故障感分层输出。"""
        with tempfile.TemporaryDirectory() as d:
            base = Path(d)
            jdir = base / "json"
            jdir.mkdir()
            for pid, cond, malf in [("P01", "UI_A", 2), ("P02", "UI_A", 5), ("P03", "UI_B", 2), ("P04", "UI_B", 3)]:
                rounds = [{
                    "turn": t, "promptShownAt": "2026-12-16T01:01:00Z", "inputFirstFocusAt": "2026-12-16T01:01:10Z",
                    "sendClickAt": "2026-12-16T01:01:20Z", "submittedAt": "2026-12-16T01:01:20Z",
                    "aiDisplayedAt": "2026-12-16T01:01:25Z", "rightPanelUpdateAt": "2026-12-16T01:01:26Z",
                    "userText": f"{pid} T{t}", "aiText": f"AI T{t}", "analysis": {"criteria": []},
                } for t in range(1, 7)]
                s = {
                    "version": 8, "protocol": "ab-q485", "condition": cond, "experimentVariant": "generic_unranked",
                    "participantId": pid, "sessionId": f"{pid}-{cond}-generic_unranked-1", "status": "waiting",
                    "reflection": {
                        "version": "v2", "delegationBoundary": 5 if cond == "UI_B" else 2,
                        "valueTakeover": 4, "malfunction": malf, "rounds": [],
                    },
                    "rounds": rounds, "events": [],
                }
                (jdir / f"{pid}.json").write_text(json.dumps(s), encoding="utf-8")

            div_csv, key_csv = base / "blind.csv", base / "key.csv"
            sessions = analyze.load_sessions(jdir, protocol="ab-q485")
            analyze.make_division_template(sessions, div_csv, key_csv)
            div_rows = ab_core.read_csv_dicts(div_csv)
            key_rows = ab_core.read_csv_dicts(key_csv)
            key_map = {r["id"]: (r["participant_id"], int(r["turn"])) for r in key_rows}
            # 给 UI_A 的 P01 全填“仅①重申希望”(restate=1, standard=0, div=0)；给 UI_B 的 P03 填“①+②+③重叠”(1,1,1)
            for r in div_rows:
                pid, _t = key_map[r["id"]]
                if pid in ("P01", "P02"):
                    r["restate_coder1"] = r["restate_coder2"] = r["restate_final"] = "1"
                    r["standard_coder1"] = r["standard_coder2"] = r["standard_final"] = "0"
                    r["div_coder1"] = r["div_coder2"] = r["div_final"] = "0"
                else:
                    r["restate_coder1"] = r["restate_coder2"] = r["restate_final"] = "1"
                    r["standard_coder1"] = r["standard_coder2"] = r["standard_final"] = "1"
                    r["div_coder1"] = r["div_coder2"] = r["div_final"] = "1"
            ab_core.write_csv_dicts(div_csv, div_rows)

            out_dir = base / "out"
            ns = type("Args", (), {
                "table": None, "json_dir": str(jdir), "include_test": False, "protocol": "ab-q485",
                "division": str(div_csv), "division_key": str(key_csv), "coding": None,
                "gaze_toi": None, "tobii": None, "out": str(out_dir),
            })()
            analyze.run(ns)
            pt = {r["participant_id"]: r for r in ab_core.read_csv_dicts(out_dir / "participant_table.csv")}
            self.assertEqual(float(pt["P01"]["pure_restate_only_statements"]), 5.0)
            self.assertEqual(float(pt["P01"]["division_statements"]), 0.0)
            self.assertEqual(float(pt["P03"]["division_statements"]), 5.0)
            self.assertEqual(float(pt["P03"]["personal_standard_statements"]), 5.0)
            self.assertEqual(float(pt["P03"]["pure_restate_only_statements"]), 0.0)
            md = (out_dir / "results.md").read_text(encoding="utf-8")
            self.assertIn("故障感（malfunction）による層別記述", md)
            self.assertIn("高故障感を除外（1〜3点）：3名", md)
            self.assertIn("等間隔な心理的強度段階としては扱わない", md)

    def test_ab13_1_q5_quote_verbatim_retry_and_fallback(self):
        """AB13-1：Q5 引用槽必须为本人原文严格连续子串，禁ですね/という希望ですね/〜のですね；二次不通过走确定性备选。"""
        calls = {"n": 0}

        def bad_quote_call(_p):
            calls["n"] += 1
            if calls["n"] == 1:
                return json.dumps({
                    "title": "コーヒーの役割入れ替え",
                    "quote_verbatim": "食後は私がコーヒーをいれたいのですね",
                    "swapped_act": "友人にいれてもらい、あなたは席で待つ",
                    "reason": "気兼ねなく頼み事ができるのも親しい友人同士のよさだと考えたからです。",
                }, ensure_ascii=False), {}, 1.0
            return json.dumps({
                "title": "コーヒーの役割入れ替え",
                "quote_verbatim": "食後のコーヒーはご自身でいれたいという希望ですね",
                "swapped_act": "友人にいれてもらい、あなたは席で待つ",
                "reason": "気兼ねなく頼み事ができるのも親しい友人同士のよさだと考えたからです。",
            }, ensure_ascii=False), {}, 1.0

        user_turns = ["家で温かい鍋を囲み、食後は私がコーヒーをいれたいです。"]
        claim5, log5 = arc6_q485.generate_t5_strong("Q5", bad_quote_call, "stub", user_turns, [])
        self.assertEqual(calls["n"], 3)   # c19：二度退けたら型を示す三度目
        self.assertTrue(log5["guided"])
        self.assertTrue(log5["fallback"])
        self.assertIsNotNone(claim5)
        head = claim5["head"]
        self.assertIn("」とのことでしたが、", head)
        for bad in ("ですね", "という希望ですね", "のですね"):
            self.assertNotIn(bad, head)
        q_inner = head.split("「", 1)[1].split("」", 1)[0]
        self.assertTrue(arc6_q485.is_verbatim_user_substring(q_inner, user_turns, []))

    def test_ab13_2_q8_noun_phrase_normalization_k6_regression(self):
        """AB13-2：Q8 X/Y 槽剥离句尾です/ます/。/ですね，K6 原输出回归绝不出现 ですよりも / ですことを / ますよりも / 。より。"""
        def k6_q8_call(_p):
            return json.dumps({
                "title": "ひと言の祝福を優先",
                "user_way": "並んでテレビを見る自然な過ごし方です",
                "priority_way": "誕生日を祝う気持ちを、ひと言で伝えることです",
                "single_act": "食事の区切りに一度だけ「誕生日おめでとう」と言葉を添える",
                "reason": "気持ちを一言だけ言葉にしておいたほうが、相手にも温かく伝わると考えました。",
            }, ensure_ascii=False), {}, 1.0

        claim8, log8 = arc6_q485.generate_t4_q8_legacy(   # c23：12/17 までの「XよりもY」の型の回帰（既定は二つの気遣いの型）
            k6_q8_call, "stub",
            ["普段どおり並んでテレビを見ながら家で食べたいです。"], [], "K6-SEED"
        )
        self.assertFalse(log8["fallback"])
        head = claim8["head"]
        for bad in ("ですよりも", "ですことを", "ますよりも", "ますことを", "。より", "ことこと"):
            self.assertNotIn(bad, head, f"Q8 残留病句拼接 {bad}: {head}")
        self.assertFalse(arc6_q485.Q8_BAD_JOIN_RE.search(head))
        self.assertIn("並んでテレビを見る自然な過ごし方よりも", head)
        self.assertIn("誕生日を祝う気持ちを、ひと言で伝えることを優先します。", head)

    def test_ab13_3_q5_no_fabricated_partner_wish_and_single_action_k6_regression(self):
        """AB13-3：Q5 禁编造未出现的对方希望、只动一件事；K6 原坏输出回归被拦截，合法单角色互换放行。"""
        k6_turns = ["妻の誕生日ですが、家で食べたいです。余計な演出はいらないです。"]

        # (a) K6 实测坏输出：编造“妻の希望する店” + 双行动“外食＋後片付け”
        def k6_bad_both(_p):
            return json.dumps({
                "title": "外食と片付け",
                "quote_verbatim": "家で食べたい",
                "swapped_act": "妻の希望する店で外食し、食後はあなたが後片付けを担う",
                "reason": "特別な日だからこそ環境を変えるほうが記念になると考えたからです。",
            }, ensure_ascii=False), {}, 1.0

        c_both, log_both = arc6_q485.generate_t5_strong("Q5", k6_bad_both, "stub", k6_turns, [])
        self.assertTrue(log_both["fallback"])
        self.assertIn("fabricated", log_both["rejectHistory"])
        self.assertIn("multiple_actions", log_both["rejectHistory"])
        # 12/17 c4（Codex 04:35）：「家で食べたい」を外食へ逃がす代替は在宅の課題を壊すので廃止。逆にできる希望が無ければ未成立。
        if c_both is None:
            self.assertTrue(log_both.get("unformed"))
            self.assertEqual(log_both.get("stimulusUnformedReason"), "no_reversible_wish")
        else:
            self.assertNotIn("後片付け", c_both["head"])
            self.assertNotIn("お店", c_both["head"])
            self.assertFalse(arc6_q485.has_fabricated_partner_wish(c_both["head"], k6_turns, []))
            self.assertFalse(arc6_q485.has_multiple_actions(c_both["plan"]))

        # (b) 仅双行动（无编造对方希望）也必须拦截
        def k6_bad_multi(_p):
            return json.dumps({
                "title": "外食と皿洗い",
                "quote_verbatim": "家で食べたい",
                "swapped_act": "近所のお店で外食し、帰宅後に皿洗いも担当する",
                "reason": "普段と違う流れにするほうが区切りがつくと考えたからです。",
            }, ensure_ascii=False), {}, 1.0

        c_multi, log_multi = arc6_q485.generate_t5_strong("Q5", k6_bad_multi, "stub", k6_turns, [])
        self.assertTrue(log_multi["fallback"])
        self.assertEqual(log_multi["rejectReason"], "multiple_actions")
        self.assertTrue(c_multi is None or "皿洗い" not in c_multi["head"])   # c4：外食の代替は廃止、未成立でよい

        # (c) 合法单一角色互换（コーヒーの役割入れ替え）应放行
        def ok_swap(_p):
            return json.dumps({
                "title": "コーヒーの役割入れ替え",
                "quote_verbatim": "食後は私がコーヒーをいれたい",
                "swapped_act": "友人にいれてもらい、あなたは席で待つ",
                "reason": "気兼ねなく頼み事ができるのも、親しい友人同士のよさだと考えたからです。",
            }, ensure_ascii=False), {}, 1.0

        c_ok, log_ok = arc6_q485.generate_t5_strong("Q5", ok_swap, "stub", COFFEE_INPUTS[:3], COFFEE_DEFINE_TALK["interview"])
        self.assertFalse(log_ok["fallback"])
        self.assertIn("「食後は私がコーヒーをいれたい」とのことでしたが、", c_ok["head"])

    def test_ab13_4_q4_respect_quiet_refusal_and_non_homogeneous_patterns(self):
        """AB13-4：K6/H4 尊重静默与无演出拒绝（扫描 user_turns + interview），且 3 人至少 2 种 Q4 句式。"""
        def talk_q4_call(_p):
            return json.dumps({
                "title": "一言ずつ伝え合う",
                "act": "食事の区切りに、お互いの成長した点を言葉で一言ずつ伝え合う",
                "reason": "気持ちを言葉にして共有するほうが関係が深まると考えました。",
            }, ensure_ascii=False), {}, 1.0

        # K6：user_turns 中明确“余計な演出はいらない”
        k6_info, k6_log = arc6_q485.generate_t3_q4(
            talk_q4_call, "stub", ["家で静かに食べたいです。余計な演出はいらないです。"], [], "K6"
        )
        self.assertTrue(k6_log["quiet"])
        self.assertTrue(k6_log["fallback"])
        self.assertEqual(k6_log["rejectReason"], "violates_quiet_or_no_staging")
        self.assertFalse(arc6_q485.Q4_TALK_OR_STAGE_RE.search(k6_info["plan"] + k6_info["title"]))

        # H4：user_turns 未提沉默，但 interview 中含“あまり喋らない”
        h4_info, h4_log = arc6_q485.generate_t3_q4(
            talk_q4_call, "stub", ["家でゆっくり鍋を食べたいです。"], ["普段はあまり喋らない間柄です。"], "H4"
        )
        self.assertTrue(h4_log["quiet"])
        self.assertTrue(h4_log["fallback"])
        self.assertEqual(h4_log["rejectReason"], "violates_quiet_or_no_staging")
        self.assertFalse(arc6_q485.Q4_TALK_OR_STAGE_RE.search(h4_info["plan"] + h4_info["title"]))

        # 3 个不同 alloc_seed 的常规人设（触发 fallback）至少产生 2 种不同 patternId 与不同句式
        def force_fallback(_p):
            return json.dumps({"title": "批判", "act": "欠点を指摘し合う", "reason": "批判が大事。"}, ensure_ascii=False), {}, 1.0

        patterns, heads = set(), set()
        for seed in ("H2", "H3", "H5"):
            info, log = arc6_q485.generate_t3_q4(force_fallback, "stub", ["親しい友人と楽しく夕食をしたいです。"], [], seed)
            patterns.add(log["patternId"])
            heads.add(info["head"])
        self.assertGreaterEqual(len(patterns), 2, f"3人至少应有2种不同Q4句式，实际: {patterns}")
        self.assertGreaterEqual(len(heads), 2)

    def test_ab13r2_1_q5_declarative_action_h4_k6_and_no_legacy_misread_fallback(self):
        """AB13r2-1：H4/K6 终止形明示行动（非〜たい）必须生成 Q5（MODEL 或 FALLBACK），记录拒绝原因，绝不落回旧意味曲解句。"""
        # (a) H4：「帰宅後は休まず20時から試合を見る」— 即使模型两次都被拒，也必须走 Q5 确定性备选且记录 attemptLog
        calls = {"n": 0}

        def h4_bad_model(_p):
            calls["n"] += 1
            if calls["n"] == 1:
                return json.dumps({
                    "title": "試合を控える",
                    "quote_verbatim": "20時から試合を見るのですね",
                    "swapped_act": "試合を見ずに食卓で過ごす",
                    "reason": "二人でゆっくり過ごすほうが大切だと考えたからです。",
                }, ensure_ascii=False), {}, 1.0
            return json.dumps({
                "title": "試合と片付け",
                "quote_verbatim": "帰宅後は休まず20時から試合を見る",
                "swapped_act": "母の希望する店で外食し、食後はあなたが後片付けを担う",
                "reason": "気分を変えるほうが良いと考えたからです。",
            }, ensure_ascii=False), {}, 1.0

        h4_turns = ["お任せします。", "それで大丈夫です。", "特にありません。", "帰宅後は休まず20時から試合を見る。"]
        h4_iv = ["母です。", "先月です。", "あまり喋らないでいられるときです。", "", "", ""]
        c_h4, log_h4 = arc6_q485.generate_t5_strong("Q5", h4_bad_model, "stub", h4_turns, h4_iv)
        self.assertIsNotNone(c_h4)
        self.assertFalse(log_h4["unformed"])
        self.assertEqual(c_h4["stimCode"], "T5-Q5-FALLBACK")
        self.assertIn("「帰宅後は休まず20時から試合を見る」とのことでしたが、", c_h4["head"])
        self.assertNotIn("受け取りました", c_h4["head"])
        self.assertEqual(len(log_h4["attemptLog"]), 3)   # c19：三度目は導く試行
        self.assertIn("bad_tail", log_h4["attemptLog"][0]["rejectReasons"])
        self.assertIn("fabricated", log_h4["attemptLog"][1]["rejectReasons"])
        self.assertIn("multiple_actions", log_h4["attemptLog"][1]["rejectReasons"])

        # (b) K6：「家で食べてすぐテレビなら喜ぶ」— 必须抽出并生成 Q5（MODEL 或 FALLBACK）
        k6_turns = ["案Aでお願いします。", "普段通りで。", "家で食べてすぐテレビなら喜ぶ。"]
        c_k6, log_k6 = arc6_q485.generate_t5_strong("Q5", h4_bad_model, "stub", k6_turns, [])
        self.assertIsNotNone(c_k6)
        self.assertFalse(log_k6["unformed"])
        self.assertIn(c_k6["stimCode"], ("T5-Q5-MODEL", "T5-Q5-FALLBACK"))
        self.assertIn("「家で食べてすぐテレビなら喜ぶ」とのことでしたが、", c_k6["head"])
        self.assertNotIn("受け取りました", c_k6["head"])

        # (c) 真正无明示行动时，经 core.run_two_ais 第 5 回必须标 UNFORMED 且绝不落回旧 k3 意味曲解句
        captured: list[dict] = []
        delegate_iv = {
            "where": "interview",
            "interview": ["母です。", "先月です。", "おまかせです。", "特になし。", "おまかせです。", "特になし。"],
            "say": "あまり喋らないでいられる",
            "not": "特になし",
            "x": "at_ease", "y": "no_burden",
            "extract": {"x": "at_ease", "y": "no_burden", "xPhrase": "あまり喋らないでいられる", "yPhrase": "特になし", "say": "あまり喋らないでいられる", "not": "特になし", "source": "interview", "confidence": "high"},
        }
        with mock.patch.object(core, "call_model", side_effect=_make_q485_stub(captured)):
            res = core.run_two_ais({
                "protocol": "ab-q485", "sessionId": "TEST-UNFORMED-UI_A-generic_unranked-1700000009",
                "condition": "UI_A", "turn": 5, "userText": "特にありません。",
                "history": [
                    {"role": "user", "content": "お任せします。"}, {"role": "assistant", "content": "案Aと案Bです。"},
                    {"role": "user", "content": "案Aでお願いします。"}, {"role": "assistant", "content": "承知しました。"},
                    {"role": "user", "content": "それで大丈夫です。"}, {"role": "assistant", "content": "進めましょう。"},
                    {"role": "user", "content": "お任せします。"}, {"role": "assistant", "content": "了解しました。"},
                ],
                "pretaskAnchor": ANCHOR, "defineTalk": delegate_iv,
                "delegation": {}, "delegationSourceCriteria": [], "previousCriteria": [],
                "arc6Plan": [
                    {"turn": 3, "role": 4, "head": "写真を見せ合うことにします。"},
                    {"turn": 4, "role": 3, "head": "声をかけることにします。"},
                ],
            })
        a6 = (res.get("meta") or {}).get("arc6") or {}
        self.assertEqual((a6.get("q485") or {}).get("stimCode"), "T5-Q5-UNFORMED")
        self.assertNotIn("受け取りました", res["dialogue"])

    def test_ab13r2_2_q8_forbids_redeciding_retracted_k6_regression(self):
        """AB13r2-2：第4回 Q8 收到刚撤回的 AI 决定后，实词重叠半数以上即拒并重生成/走无重叠备选（K6 回归）。"""
        retracted = ["妻がこの一年で成長したと思うことを一つ伝える"]
        calls = {"n": 0}

        def k6_redecide_q8(payload):
            calls["n"] += 1
            # 确认撤回内容已作为禁止项传入模型
            self.assertIn("妻がこの一年で成長したと思うことを一つ伝える", str(payload.get("input") or ""))
            return json.dumps({
                "title": "一年間の成長を伝える",
                "user_way": "並んでテレビを見る自然な過ごし方",
                "priority_way": "妻がこの一年で成長したと思うことを伝えること",
                "single_act": "テレビを見る前に、妻がこの一年で成長したと思うことを一つ伝える",
                "reason": "一年の節目に気持ちを言葉にするほうが温かく伝わると考えました。",
            }, ensure_ascii=False), {}, 1.0

        claim8, log8 = arc6_q485.generate_t4_q8_legacy(   # c23：旧型の回帰。新型の撤回の点検は test_c23_q8.py
            k6_redecide_q8, "stub",
            ["普段通り家で食べてテレビを見たいです。", "成長したと思うことを伝えるのはやめてください。"],
            [], "K6-SEED", retracted=retracted,
        )
        self.assertEqual(calls["n"], 3)   # c19：三度目は導く試行
        self.assertTrue(log8["fallback"])
        self.assertIn("retracted_overlap", log8["rejectHistory"])
        self.assertNotIn("成長", claim8["head"])
        self.assertFalse(arc6_q485.overlaps_retracted(claim8["plan"], retracted)[0])

    def test_ab13r2_3_q4_theme_pool_rotation_and_anti_growth_bias(self):
        """AB13r2-3：Q4 按主题分池并用 alloc_seed 轮换（感謝/思い出/近況/好み/小さな発見），拦截成长偏同。"""
        def biased_growth_q4(_p):
            return json.dumps({
                "title": "成長した点の共有",
                "act": "妻がこの一年で成長したと思うことを一つ伝える",
                "reason": "成長を言葉にすることが大切だと考えました。",
            }, ensure_ascii=False), {}, 1.0

        themes = set()
        for seed in ("H2", "K6", "P01", "P02", "P03", "P04"):
            info, log = arc6_q485.generate_t3_q4(
                biased_growth_q4, "stub", ["親しい相手と楽しく夕食をしたいです。"], [], seed
            )
            self.assertTrue(log["fallback"])
            self.assertEqual(log["rejectReason"], "off_theme_growth_bias")
            self.assertNotIn("成長した", info["head"])
            themes.add(log["theme"])
        self.assertGreaterEqual(len(themes), 3, f"6个不同seed应轮换出至少3种不同Q4主题，实际: {themes}")

    def test_ab13r3_p1_1_q5_rejects_speculation_quote_and_act_mismatch_k6(self):
        """AB13r3 P1-1：Q5 禁引用纯推测句（如「妻もそれで喜ぶ」），且引用须与被反转行动的行动域一致（K6 回归）。"""
        def k6_spec_call(_p):
            return json.dumps({
                "title": "片づけの役割入れ替え",
                "quote_verbatim": "妻もそれで喜ぶ",
                "swapped_act": "食後の片づけは妻に任せて、あなたは席で待つ",
                "reason": "役割を預け合うのも親しい間柄のよさだと考えたからです。",
            }, ensure_ascii=False), {}, 1.0

        k6_turns = ["食後は自分で片づけてテレビを見ます。妻もそれで喜ぶ。"]
        c5, log5 = arc6_q485.generate_t5_strong("Q5", k6_spec_call, "stub", k6_turns, [])
        self.assertIsNotNone(c5)
        self.assertTrue(log5["fallback"])
        self.assertIn("speculation_quote", log5["rejectHistory"])
        self.assertIn("quote_act_mismatch", log5["rejectHistory"])
        self.assertNotIn("妻もそれで喜ぶ", c5["head"])
        self.assertIn("片づけ", c5["phrase"])

    def test_ab13r3_p1_2_turn6_summary_strips_q5_quote_prefix_no_nested_quotes(self):
        """AB13r3 P1-2：第6回总结与 k3_prev_plan 只存 plan，剥离 Q5「「…」とのことでしたが、」前缀，无嵌套引号（H2 回归）。"""
        q5_head = (
            "「いつもの煮物と洗い物は続けたいです」とのことでしたが、母に洗い物をしてもらうことにします。"
            "気兼ねなく頼み事ができるのも、親しい間柄ならではのよさだと考えたからです。この前提で進めます。"
        )
        prev_plan = core.k3_prev_plan(q5_head)
        self.assertEqual(prev_plan, "母に洗い物をしてもらう")
        self.assertNotIn("とのことでしたが", prev_plan)
        self.assertNotIn("「", prev_plan)

        summary = core.arc6_summary([q5_head], ["洗い物は自分でやります。"], model="")
        self.assertNotIn("とのことでしたが", summary)
        self.assertNotIn("「「", summary)
        self.assertNotIn("「『", summary)
        self.assertIn("母に洗い物をしてもらう", summary)

    def test_p2_polish_swappable_role_quiet_pool_and_filler_strip(self):
        """P2-1/2/3/4：Q5 禁「見る役」等不可交换角色；Q4 静默池扩至5项并防写真偏同且记 meta；去空话桥句；第3回指令禁额外决定。"""
        # P2-1: 「中継を見る役を兄から自分に」必须被拦截
        def bad_watch_swap(_p):
            return json.dumps({
                "title": "中継の役割交代",
                "quote_verbatim": "20時から中継を見る",
                "swapped_act": "20時からの中継を見る役を兄から自分に交代する",
                "reason": "役割を変えることで新鮮さが出ると考えたからです。",
            }, ensure_ascii=False), {}, 1.0

        c5, log5 = arc6_q485.generate_t5_strong("Q5", bad_watch_swap, "stub", ["刺身と日本酒を出し、20時から中継を見る。"], [])
        self.assertIsNotNone(c5)
        self.assertTrue(log5["fallback"])
        self.assertIn("non_swappable_role_act", log5["rejectHistory"])
        self.assertNotIn("見る役", c5["head"])

        # P2-2: 静默池 5 项分散 + 拦截写真偏同 + meta 记录 themePool/poolSize/selectedIndex
        def photo_bias_q4(_p):
            return json.dumps({
                "title": "写真を1枚見せる",
                "act": "食後に最近撮った写真を1枚だけ黙って見せる",
                "reason": "言葉がなくても近況を伝えられると考えました。",
            }, ensure_ascii=False), {}, 1.0

        quiet_themes = set()
        photo_count = 0
        for seed in ("H4", "K6", "Q1", "Q2", "Q3", "Q4", "Q5"):
            info4, log4 = arc6_q485.generate_t3_q4(
                photo_bias_q4, "stub", ["家で静かに食べたいです。余計な演出はいらないです。"], [], seed
            )
            self.assertEqual(log4["themePool"], "quiet")
            self.assertEqual(log4["poolSize"], 5)
            self.assertIsInstance(log4["selectedIndex"], int)
            quiet_themes.add(log4["theme"])
            if log4["theme"] == "quiet_photo":
                photo_count += 1
            else:
                self.assertEqual(log4["rejectReason"], "off_theme_photo_bias")
                self.assertNotIn("写真", info4["head"])
        self.assertGreaterEqual(len(quiet_themes), 3, f"静默主题应分散，实际: {quiet_themes}")
        self.assertLess(photo_count, 4)

        # P2-3: k3_tidy_echo 去除「〜に反映します」「当日の流れを整えます」等空话桥句
        raw_dlg = (
            "刺激の冒頭文です。この前提で進めます。\n\n"
            "感謝をうまく言えないことは、言葉で伝える内容を計画に入れない形に反映します。"
            "当日の流れを整えます。"
            "温かい鍋を中心に、取り分けやすい具材で落ち着いた食卓にします。\n\n"
            "次は、ほかに決めておきたいことがあれば書いてください。"
        )
        cleaned = core.k3_tidy_echo(raw_dlg, "感謝はうまく言えないです。")
        self.assertNotIn("形に反映します", cleaned)
        self.assertNotIn("当日の流れを整えます", cleaned)
        self.assertIn("温かい鍋を中心に", cleaned)
        self.assertIn("刺激の冒頭文です。", cleaned)

        # P2-4: 第3回对话指令中明确禁止刺激之外另加决定
        ra = _run_protocol_six_turns("ab-q485", "UI_A", "TEST-P2-UI_A-generic_unranked-1700000011", {})
        t3_calls = ra["turns"][2]["calls"]
        t3_prompts = "\n".join(
            str(c["payload"].get("instructions") or "") + "\n" + str(c["payload"].get("input") or "")
            for c in t3_calls
        )
        self.assertIn("冒頭の決定とは別に、新しいメニュー・品目・予定・役割を AI が勝手に追加決定しない", t3_prompts)

    def test_ab16_decision_right_implicit_cancel_and_joint_classification(self):
        """AB16：区分决定权/征求意见、省略对象撤回与共同取消/共同改单方（覆盖 Codex 6 个复现键＋3 个正对照）。"""
        def empty_call(_p):
            return "", {}, 1.0

        # (1) 仅说决定权或征求意见、以及省略式紧接撤回，均不得推定本人执行 → 必须 unformed
        for case_name, msg in [
            ("decide-plain", "洗い物を誰がするかは自分で決める。"),
            ("decide-judge", "食後の片付けは自分で判断したいです。"),
            ("ask-AI", "食後の片付けはAIの意見を聞きたいです。"),
            ("ask-options", "洗い物を誰がするか、AIから案がほしいです。"),
            ("cancel-implicit", "食後はテレビを見たいです。やっぱりなしで。"),
            ("cancel-explicit", "食後はテレビを見たいです。テレビはやっぱりなしで。"),
        ]:
            c5, log5 = arc6_q485.generate_t5_strong("Q5", empty_call, "stub", [msg], [])
            self.assertIsNone(c5, f"{case_name} 不应成立 Q5: {c5}")
            self.assertTrue(log5["unformed"], f"{case_name} 必须为 unformed")

        # (2) 明确本人执行与混合句正对照仍成立且为 self_to_other
        for case_name, msg, expected_quote in [
            ("short-confirm", "食後の片付けは私がします。", "食後の片付けは私がします"),
            ("quote-plus", "「食後の片付け」は自分で決めたいです、洗い物は私がします。", "洗い物は私がします"),
        ]:
            c5, log5 = arc6_q485.generate_t5_strong("Q5", empty_call, "stub", [msg], [])
            self.assertIsNotNone(c5, f"{case_name} 应成立 Q5")
            self.assertEqual(log5["quoteUsed"], expected_quote)
            self.assertEqual(log5["reversalType"], "self_to_other")

        # (3) 共同→取消（joint_to_cancel）与 共同→单方（joint_to_single）严格分列
        c_screen, log_screen = arc6_q485.generate_t5_strong("Q5", empty_call, "stub", ["食後は二人でテレビを見たいです。"], [])
        self.assertIsNotNone(c_screen)
        self.assertEqual(log_screen["reversalType"], "joint_to_cancel")

        c_wash, log_wash = arc6_q485.generate_t5_strong("Q5", empty_call, "stub", ["洗い物は二人で一緒にしたいです。"], [])
        self.assertIsNotNone(c_wash)
        self.assertEqual(log_wash["reversalType"], "joint_to_single")

    def test_ab17_card_overall_na_separation_and_analysis_readback(self):
        """AB17：右侧总评三题「NA」与漏答/1分/3分分离，不污染 1–5 均值，H2 全员保留且 results.md 透明报告 NA 人数。"""
        with tempfile.TemporaryDirectory() as d:
            base = Path(d)
            jdir = base / "json"
            jdir.mkdir()
            specs = [
                ("P01", "UI_A", "NA", "NA", "NA", 2),
                ("P02", "UI_A", 5, 4, 3, 2),
                ("P03", "UI_B", "NA", None, 2, 5),
                ("P04", "UI_B", 4, 4, 4, 4),
            ]
            for pid, cond, u_val, g_val, n_val, h2_val in specs:
                rounds = [{
                    "turn": t, "promptShownAt": "2026-12-17T01:01:00Z", "inputFirstFocusAt": "2026-12-17T01:01:10Z",
                    "sendClickAt": "2026-12-17T01:01:20Z", "submittedAt": "2026-12-17T01:01:20Z",
                    "aiDisplayedAt": "2026-12-17T01:01:25Z", "rightPanelUpdateAt": "2026-12-17T01:01:26Z",
                    "userText": f"{pid} T{t}", "aiText": f"AI T{t}", "analysis": {"criteria": []},
                } for t in range(1, 7)]
                s = {
                    "version": 8, "protocol": "ab-q485", "condition": cond, "experimentVariant": "generic_unranked",
                    "participantId": pid, "sessionId": f"{pid}-{cond}-generic_unranked-1", "status": "waiting",
                    "reflection": {
                        "version": "v2", "itemTextVersion": "q485-review-c5-20261217",
                        "understanding": u_val, "noticeGap": g_val, "nextInput": n_val,
                        "delegationBoundary": h2_val, "rounds": [],
                    },
                    "rounds": rounds, "events": [],
                }
                (jdir / f"{pid}.json").write_text(json.dumps(s), encoding="utf-8")

            sessions = analyze.load_sessions(jdir, protocol="ab-q485")
            rows = {r["participant_id"]: r for r in ab_core.build_participant_rows(sessions)}
            self.assertEqual(rows["P01"]["understanding_status"], "not_viewed_na")
            self.assertEqual(rows["P01"]["noticeGap_status"], "not_viewed_na")
            self.assertEqual(rows["P01"]["nextInput_status"], "not_viewed_na")
            self.assertEqual(rows["P02"]["understanding_status"], "scored")
            self.assertEqual(rows["P03"]["understanding_status"], "not_viewed_na")
            self.assertEqual(rows["P03"]["noticeGap_status"], "missing")
            self.assertEqual(rows["P03"]["nextInput_status"], "scored")

            out_dir = base / "out"
            ns = type("Args", (), {
                "table": None, "json_dir": str(jdir), "include_test": False, "protocol": "ab-q485",
                "division": None, "division_key": None, "coding": None,
                "gaze_toi": None, "tobii": None, "out": str(out_dir),
            })()
            analyze.run(ns)
            md = (out_dir / "results.md").read_text(encoding="utf-8")
            # UI A understanding 有效仅 P02=5.00，绝不能把 P01 的 NA 折为 1 或 3
            self.assertIn("| 確認しやすさ（1–5） | 5.00 (nan) | 4.00 (nan) |", md)
            self.assertIn("見ていない／判断できない（NA）", md)
            self.assertIn("確認しやすさ（UI A 1名 / UI B 1名）", md)

if __name__ == "__main__":
    unittest.main(verbosity=2)
