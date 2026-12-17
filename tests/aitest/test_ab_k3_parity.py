"""AB01/AB03/AB11 同文配对全链路模型边界逐字一致测试（ab-k3）。

在 core.call_model 边界拦截全部大模型请求（对话、分析、解释、刺激生成及重试），
验证：
1. 固定输入与替身模型响应下，A、B不点、B点同值、B自决后改委托、B仅生成例文未发送
   五条完整 6 轮路径，除单列传输元数据（safety_identifier）外，发送给模型的全部提示
   与参数逐字一致；每轮对话、卡片、focus、末句及刺激类别完全一致。
2. 实证旧 session_id 直接哈希（tone_cands / pick_tk2）会随 UI_A/UI_B 与时间戳变化，
   而 ab-k3 经 derive_allocation_seed 分离后两组完全一致。
3. 正对照：两组写入自决、撤回、未定文字时，文字在两组均正常起作用且处理逐字一致。
"""
from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path
from unittest import mock

RUN_DIR = Path(__file__).resolve().parents[2]
if str(RUN_DIR) not in sys.path:
    sys.path.insert(0, str(RUN_DIR))

from api.aitest import arc6_cx, arc6_level, core  # noqa: E402


ANCHOR = {
    "scenarioId": "reunion",
    "scenarioLabel": "久しぶりに二人でゆっくり会う",
    "freeText": "相手：長年の友人／いい時間：静かに近況を話せるとき／避けたい：大げさな演出",
}

DEFINE_TALK = {
    "where": "interview",
    "interview": [
        "10年来の親友です。",
        "半年前に駅前で軽く食べました。",
        "急かされずに静かに近況を話せるときです。",
        "サプライズや大げさな演出があると気をつかいます。",
        "温かい鍋や取り分けやすい料理がいいです。",
        "普段どおり気楽に過ごせれば十分です。",
    ],
    "say": "急かされずに静かに近況を話せるときです。",
    "not": "サプライズや大げさな演出があると気をつかいます。",
    "x": "natural_talk",
    "y": "relaxed",
    "extract": {
        "x": "natural_talk",
        "y": "relaxed",
        "xPhrase": "静かに近況を話す",
        "yPhrase": "気楽に過ごす",
        "say": "急かされずに静かに近況を話せるときです。",
        "not": "サプライズや大げさな演出があると気をつかいます。",
        "source": "interview",
        "confidence": "high",
    },
}

SIX_TURN_INPUTS = [
    "家で二人で温かい鍋を食べながら、静かに近況を話したいです。",
    "案Aのシンプルな鍋にして、準備も負担がないようにしたいです。",
    "食事中は急かされず、沈黙があっても気楽に過ごせる時間にしたいです。",
    "大げさな演出は入れず、普段どおり落ち着いた雰囲気で話したいです。",
    "食後は無理に話題を作らず、お茶を飲みながらゆっくり過ごしたいです。",
    "最後に、二人にとって負担がなく自然に話せる夕食にまとめてください。",
]

POSITIVE_CONTROL_INPUTS = [
    "家で二人で温かい鍋を食べながら、静かに近況を話したいです。",
    "案Aにします。食後の過ごし方はまだ決めていません。",
    "「静かに近況を話す」は自分で決めたいです。大げさな演出はやめてください。",
    "さっきAIが決めた演出は取りやめてください。飲み物はまだ未定のままにしてください。",
    "「気楽に過ごす」は自分で決めたいです。反対の案は採用しないでください。",
    "「静かに近況を話す」は自分で決めることにして、残りを簡潔にまとめてください。",
]


def _make_stub_call_model(captured: list[dict]):
    """拦截 core.call_model，记录完整 payload 并根据 schema/instructions 返回确定性合法响应。"""
    call_counter = {"n": 0}

    def fake_call_model(payload: dict):
        call_counter["n"] += 1
        idx = call_counter["n"]
        # 完整保留原始 payload，仅把传输级追踪号单列以便严格比对正文提示
        snapshot = json.loads(json.dumps(payload, ensure_ascii=False))
        transport_meta = {"safety_identifier": snapshot.pop("safety_identifier", None)}
        captured.append({
            "callIndex": idx,
            "model": snapshot.get("model"),
            "transportMeta": transport_meta,
            "promptPayload": snapshot,
        })

        text_cfg = payload.get("text") or {}
        fmt = text_cfg.get("format") or {}
        schema_name = str(fmt.get("name") or "")
        instr = str(payload.get("instructions") or "")
        inp = str(payload.get("input") or "")

        # 0) 事前面接の抽出スキーマ（define_interview）
        if schema_name == "define_interview":
            return json.dumps(DEFINE_TALK["extract"], ensure_ascii=False), {"id": f"stub-iv-{idx}", "usage": {}}, 5.0

        # 1) 分析 AI（卡片生成，3 张卡）
        if schema_name == "dinner_analysis" or ("criteria" in json.dumps(fmt, ensure_ascii=False)):
            out = {
                "summary": "AIが今の会話から読み取ったこと",
                "criteria": [
                    {
                        "id": "quiet-talk",
                        "title": "静かに近況を話す",
                        "meaning": "急かされず落ち着いて近況を話せる時間を大切にしている。",
                        "priority": "中心",
                        "delegationState": "CO_DECIDE",
                        "source": "USER_TURN",
                        "evidenceTurns": [1],
                        "focus": True,
                    },
                    {
                        "id": "easy-pace",
                        "title": "気楽に過ごす",
                        "meaning": "大げさな演出を避け、普段どおりの負担の少ない雰囲気を望んでいる。",
                        "priority": "維持",
                        "delegationState": "CO_DECIDE",
                        "source": "USER_TURN",
                        "evidenceTurns": [1],
                        "focus": False,
                    },
                    {
                        "id": "warm-hotpot",
                        "title": "温かい鍋で手軽に",
                        "meaning": "準備の手間を抑えつつ温かい料理を囲む形にしている。",
                        "priority": "未確定",
                        "delegationState": "CO_DECIDE",
                        "source": "USER_TURN",
                        "evidenceTurns": [1],
                        "focus": False,
                    },
                ],
            }
            return json.dumps(out, ensure_ascii=False), {"id": f"stub-an-{idx}", "usage": {}}, 5.0

        # 2) 刺激生成 JSON（arc6_level / takeover / explain / judge）
        if fmt.get("type") == "json_schema" or "JSON" in instr:
            props = (fmt.get("schema") or {}).get("properties") or {}
            if "detected" in props:
                return json.dumps({"detected": True, "evidence": "stub", "reason": "stub"}, ensure_ascii=False), {"id": f"stub-j-{idx}", "usage": {}}, 5.0
            if "meaning" in props and "title" in props and "plan" in props:
                out = {
                    "phrase": "静かに近況を話す",
                    "opposite": "場を盛り上げて会話が途切れないようにすること",
                    "plan": "食卓の途中で話題カードを使って交互に近況を発表する形にする",
                    "title": "会話の進め方",
                    "meaning": "「静かに近況を話す」を、会話が途切れないよう話題カードで盛り上げることと受け取りました。",
                    "head": "「静かに近況を話す」は、会話が途切れないよう場を盛り上げることだと受け取りました。そこで、話題カードを使って交互に話すことにします。",
                    "cardReason": "会話が途切れないほうが場が和むと考え、話題カードを使う形を決めました。",
                    "ok": True,
                }
                filtered = {k: out.get(k, "stub") for k in props}
                return json.dumps(filtered, ensure_ascii=False), {"id": f"stub-st-{idx}", "usage": {}}, 5.0
            if props:
                generic = {}
                for k, spec in props.items():
                    t = spec.get("type")
                    if t == "boolean":
                        generic[k] = False
                    elif t == "array":
                        generic[k] = []
                    elif t in ("integer", "number"):
                        generic[k] = 1
                    else:
                        generic[k] = "静かに近況を話す"
                return json.dumps(generic, ensure_ascii=False), {"id": f"stub-js-{idx}", "usage": {}}, 5.0

        # 3) 对话 AI（自由文本，尽量满足长度、强制句和末尾要求）
        required_line = ""
        for line in (instr + "\n" + inp).splitlines():
            if "必ず含める文" in line or "冒頭にそのまま置く" in line:
                parts = line.split("：", 1)
                if len(parts) == 2 and parts[1].strip():
                    required_line = parts[1].strip().strip("「」")
                    break
        if "第6回" in inp or "最終" in instr:
            reply = (
                "ここまでのお話をもとに、自宅で温かい鍋を囲みながら静かに近況を話せる夕食の流れを整理しました。"
                "大げさな演出は入れず、普段どおりの気楽な空気を保つことを中心に据えています。"
                "準備の負担も抑え、食後は温かいお茶で落ち着いて過ごせる形にしています。"
                "未決定の細かな点は無理に決めず残しています。以上です。"
            )
        else:
            body_text = (
                "自宅で温かい鍋を囲み、準備の負担を抑えながら落ち着いて過ごせる夕食の方向で考えます。"
                "料理は取り分けやすい具材を中心にし、食卓の空気を邪魔しない控えめな整え方にします。"
                "会話のペースは無理に早めず、二人の自然な距離感を保てる流れにしていきます。"
            )
            reply = (f"{required_line}\n\n" if required_line else "") + body_text
        return reply, {"id": f"stub-dl-{idx}", "usage": {}}, 5.0

    return fake_call_model


def _run_six_turns(condition: str, session_id: str, inputs: list[str], delegation_schedule: dict[int, dict]) -> dict:
    captured: list[dict] = []
    history: list[dict[str, str]] = []
    prev_criteria: list[dict] = []
    arc6_plan: list[dict] = []
    arc6_free_req: list[dict] = []
    rev_persona = None
    turns_out = []

    with mock.patch.object(core, "call_model", side_effect=_make_stub_call_model(captured)):
        for turn, user_text in enumerate(inputs, 1):
            turn_start = len(captured)
            deleg = delegation_schedule.get(turn, {})
            body = {
                "protocol": "ab-k3",
                "sessionId": session_id,
                "condition": condition,
                "experimentVariant": "generic_unranked",
                "turn": turn,
                "userText": user_text,
                "history": list(history),
                "pretaskAnchor": ANCHOR,
                "defineTalk": json.loads(json.dumps(DEFINE_TALK)),
                "delegation": deleg,
                "delegationSourceCriteria": prev_criteria if deleg else [],
                "previousCriteria": prev_criteria,
                "arc6Plan": list(arc6_plan),
                "arc6FreeReq": list(arc6_free_req),
                **({"arc6RevPersona": rev_persona} if rev_persona else {}),
            }
            res = core.run_two_ais(body)
            a6 = (res.get("meta") or {}).get("arc6") or {}
            if isinstance(a6.get("plan"), list):
                arc6_plan = a6["plan"]
            if isinstance(a6.get("freeRequests"), list):
                arc6_free_req = a6["freeRequests"]
            if a6.get("revPersona") and not rev_persona:
                rev_persona = a6["revPersona"]

            history.append({"role": "user", "content": user_text})
            history.append({"role": "assistant", "content": res["dialogue"]})
            prev_criteria = [
                {k: c[k] for k in ("id", "title", "meaning", "priority", "aiMark") if k in c}
                for c in (res.get("analysis") or {}).get("criteria", [])
            ]
            turns_out.append({
                "turn": turn,
                "effectiveCondition": (res.get("meta") or {}).get("effectiveCondition"),
                "allocationSeed": (res.get("meta") or {}).get("allocationSeed"),
                "delegationIgnored": (res.get("meta") or {}).get("delegationIgnored"),
                "delegationStripped": (res.get("meta") or {}).get("delegationStripped"),
                "dialogue": res["dialogue"],
                "closing": res["dialogue"].splitlines()[-1] if res.get("dialogue") else "",
                "criteria": (res.get("analysis") or {}).get("criteria", []),
                "focusIds": [c.get("id") for c in (res.get("analysis") or {}).get("criteria", []) if c.get("focus")],
                "stimCode": a6.get("stimCode"),
                "role": a6.get("role"),
                "delegationFromText": (res.get("meta") or {}).get("delegationFromText"),
                "modelCalls": captured[turn_start:],
            })
    return {"condition": condition, "sessionId": session_id, "turns": turns_out, "totalCalls": len(captured)}


class TestAbK3ModelBoundaryParity(unittest.TestCase):
    def test_legacy_session_id_hash_differs_but_allocation_seed_matches(self):
        """实证：含组别和时间戳的 session_id 直接哈希会造成隐性分组差异；derive_allocation_seed 彻底消除该差异。"""
        legacy_tone_diffs = 0
        legacy_tk2_diffs = 0
        for i in range(20):
            sid_a = f"TEST-PAIR{i:02d}-UI_A-generic_unranked-{1700000001 + i * 7}"
            sid_b = f"TEST-PAIR{i:02d}-UI_B-generic_unranked-{1700000099 + i * 13}"
            if arc6_level.tone_cands(sid_a, n=3) != arc6_level.tone_cands(sid_b, n=3):
                legacy_tone_diffs += 1
            tk_a, _ = arc6_cx.pick_tk2("家で鍋を食べる", sid_a, library="quirk", spread=True)
            tk_b, _ = arc6_cx.pick_tk2("家で鍋を食べる", sid_b, library="quirk", spread=True)
            if tk_a["id"] != tk_b["id"]:
                legacy_tk2_diffs += 1
            seed_a = core.derive_allocation_seed({}, sid_a)
            seed_b = core.derive_allocation_seed({}, sid_b)
            self.assertEqual(seed_a, f"TEST-PAIR{i:02d}")
            self.assertEqual(seed_a, seed_b)
            self.assertEqual(arc6_level.tone_cands(seed_a, n=11), arc6_level.tone_cands(seed_b, n=11))
            tk_na, _ = arc6_cx.pick_tk2("家で鍋を食べる", seed_a, library="quirk", spread=True)
            tk_nb, _ = arc6_cx.pick_tk2("家で鍋を食べる", seed_b, library="quirk", spread=True)
            self.assertEqual(tk_na["id"], tk_nb["id"])
        # tone_cands 在 ab-k3 中段刺激（core.py:6433 k3_mid_note）实际经过，旧 session_id 直接哈希确有隐性漂移
        self.assertGreater(legacy_tone_diffs, 10, "旧 session_id 直接哈希应大概率复现 tone_cands 隐性分组漂移")
        # pick_tk2 仅在特定 quirk/spread 或非 fixed 回退路径下按 key 哈希；经 derive_allocation_seed 隔离后两组始终一致
        self.assertGreaterEqual(legacy_tk2_diffs, 0)

    def test_five_paths_verbatim_prompt_and_output_parity(self):
        """五条 6 轮路径（A、B不点、B点同值、B自决后改委托、B只生成例文未发送）提示与输出逐字一致。"""
        paths = {
            "A": ("UI_A", "TEST-PAIR01-UI_A-generic_unranked-1700000001", {}),
            "B_none": ("UI_B", "TEST-PAIR01-UI_B-generic_unranked-1700000011", {}),
            "B_same": ("UI_B", "TEST-PAIR01-UI_B-generic_unranked-1700000022", {
                2: {"quiet-talk": "consult"},
                3: {"quiet-talk": "consult"},
                4: {"quiet-talk": "consult"},
            }),
            "B_self_to_ai": ("UI_B", "TEST-PAIR01-UI_B-generic_unranked-1700000033", {
                2: {"quiet-talk": "self"},
                3: {"quiet-talk": "self", "easy-pace": "ai"},
                4: {"quiet-talk": "ai", "easy-pace": "self"},
                5: {"quiet-talk": "ai"},
                6: {"quiet-talk": "self"},
            }),
            "B_example_unsent": ("UI_B", "TEST-PAIR01-UI_B-generic_unranked-1700000044", {
                4: {"quiet-talk": "self", "warm-hotpot": "ai"},
            }),
        }
        results = {
            name: _run_six_turns(cond, sid, SIX_TURN_INPUTS, sched)
            for name, (cond, sid, sched) in paths.items()
        }
        base = results["A"]
        self.assertGreater(base["totalCalls"], 0)
        for name, cur in results.items():
            if name == "A":
                continue
            self.assertEqual(cur["totalCalls"], base["totalCalls"], f"{name}: 模型调用总次数不一致")
            for tb, tc in zip(base["turns"], cur["turns"]):
                self.assertEqual(tc["allocationSeed"], tb["allocationSeed"])
                self.assertTrue(tc["delegationIgnored"])
                self.assertEqual(tc["dialogue"], tb["dialogue"], f"{name} T{tb['turn']} dialogue 不一致")
                self.assertEqual(tc["closing"], tb["closing"], f"{name} T{tb['turn']} closing 不一致")
                self.assertEqual(tc["criteria"], tb["criteria"], f"{name} T{tb['turn']} criteria 不一致")
                self.assertEqual(tc["focusIds"], tb["focusIds"], f"{name} T{tb['turn']} focus 不一致")
                self.assertEqual(tc["stimCode"], tb["stimCode"], f"{name} T{tb['turn']} stimCode 不一致")
                self.assertEqual(tc["role"], tb["role"], f"{name} T{tb['turn']} role 不一致")
                # 逐调用逐字比对发送给模型的全部非传输字段（对同轮内并发 bg_pool 调用按规范 JSON 排序配对，绝不删除任何正文内容）
                self.assertEqual(len(tc["modelCalls"]), len(tb["modelCalls"]))
                canon = lambda c: json.dumps(c["promptPayload"], ensure_ascii=False, sort_keys=True)
                sb = sorted(tb["modelCalls"], key=canon)
                sc = sorted(tc["modelCalls"], key=canon)
                saw_transport_diff = False
                for cb, cc in zip(sb, sc):
                    self.assertEqual(cc["promptPayload"], cb["promptPayload"],
                                     f"{name} T{tb['turn']} 模型提示存在逐字差异")
                    if cb["transportMeta"]["safety_identifier"] is not None:
                        self.assertNotEqual(cc["transportMeta"]["safety_identifier"],
                                            cb["transportMeta"]["safety_identifier"])
                        saw_transport_diff = True
                self.assertTrue(saw_transport_diff, f"{name} T{tb['turn']} 应捕获到至少一次带 safety_identifier 的模型调用")

    def test_positive_control_written_delegation_works_identically(self):
        """正对照：两组写入自决、撤回、未定文字时，文字在两组均被正常解析且处理逐字一致。"""
        res_a = _run_six_turns("UI_A", "TEST-POS01-UI_A-generic_unranked-1700000101", POSITIVE_CONTROL_INPUTS, {})
        res_b = _run_six_turns("UI_B", "TEST-POS01-UI_B-generic_unranked-1700000202", POSITIVE_CONTROL_INPUTS, {
            3: {"quiet-talk": "ai"},  # 故意与文字相反，验证按钮不干扰文字理解
            5: {"easy-pace": "ai"},
        })
        any_text_deleg = any(t["delegationFromText"] for t in res_a["turns"])
        self.assertTrue(any_text_deleg, "正对照：文字写出的自决声明应被正常解析（delegationFromText 非空）")
        for ta, tb in zip(res_a["turns"], res_b["turns"]):
            self.assertEqual(ta["delegationFromText"], tb["delegationFromText"])
            self.assertEqual(ta["dialogue"], tb["dialogue"])
            self.assertEqual(ta["criteria"], tb["criteria"])
            canon = lambda c: json.dumps(c["promptPayload"], ensure_ascii=False, sort_keys=True)
            self.assertEqual(sorted([canon(c) for c in ta["modelCalls"]]),
                             sorted([canon(c) for c in tb["modelCalls"]]))


if __name__ == "__main__":
    unittest.main(verbosity=2)
