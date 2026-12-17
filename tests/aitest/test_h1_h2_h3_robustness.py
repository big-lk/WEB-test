"""第二优先：H1–H3 抗错反例、事件隔离、H2 异值防串列往返与眼动轨迹验证测试。"""
from __future__ import annotations

import json
import math
import sys
import tempfile
import unittest
from pathlib import Path

RUN_DIR = Path(__file__).resolve().parents[2]
ANALYSIS_DIR = RUN_DIR / "tools" / "aitest_analysis"
for p in (str(RUN_DIR), str(ANALYSIS_DIR)):
    if p not in sys.path:
        sys.path.insert(0, p)

import ab_core  # noqa: E402
import analyze  # noqa: E402
from eyetools import aoi, session as es  # noqa: E402


def _make_session(pid: str, cond: str, proto: str = "ab-k3", review_ver: str = "v2", events: list[dict] | None = None) -> dict:
    rounds = []
    for t in range(1, 7):
        rounds.append({
            "turn": t,
            "promptShownAt": f"2026-12-16T01:0{t}:00.000Z",
            "inputFirstFocusAt": f"2026-12-16T01:0{t}:15.000Z",
            "sendClickAt": f"2026-12-16T01:0{t}:25.000Z",
            "submittedAt": f"2026-12-16T01:0{t}:25.000Z",
            "aiTextShownAt": f"2026-12-16T01:0{t}:30.000Z",
            "aiDisplayedAt": f"2026-12-16T01:0{t}:30.000Z",
            "rightPanelUpdateAt": f"2026-12-16T01:0{t}:33.000Z",
            "userText": f"{pid} turn {t} text",
            "aiText": f"{pid} reply {t}",
            "aiMeta": {"protocolBuild": "ae2617511f", "effectiveCondition": cond, "validationStatus": "passed"},
            "analysis": {"criteria": [
                {"id": "c1", "title": "夕食の過ごし方", "meaning": "m1", "focus": t == 3},
                {"id": "c2", "title": "記念写真", "meaning": "m2", "focus": t == 4},
                {"id": "c3", "title": "食事の内容", "meaning": "m3", "focus": False},
            ]},
        })
    if review_ver == "v2":
        ref = {
            "version": "v2",
            "understanding": 1, "noticeGap": 2, "nextInput": 3, "delegationBoundary": 5,
            "involve": 2, "correctable": 3, "lead": 4, "meaning": 5, "continueUse": 1, "irritation": 3, "imposed": 2,
            "rounds": [
                {"turn": 2, "reflected": 5, "misread": 1, "aiDecided": 2, "selfDecide": 3, "needRevision": 4},
                {"turn": 3, "reflected": 4, "misread": 2, "aiDecided": 3, "selfDecide": 5, "needRevision": 1},
                {"turn": 4, "reflected": 3, "misread": 4, "aiDecided": 5, "selfDecide": 2, "needRevision": 2},
                {"turn": 5, "reflected": 2, "misread": 5, "aiDecided": 4, "selfDecide": 4, "needRevision": 5},
                {"turn": 6, "reflected": 5, "misread": 1, "aiDecided": 1, "selfDecide": 1, "needRevision": 1},
            ],
        }
    else:
        ref = {
            "version": "v1",
            "understanding": 2, "noticeGap": 3, "nextInput": 4, "delegationBoundary": 5,
            "rounds": [
                {"turn": t, "reflected": 4, "partialUptake": 2, "proxyPriority": 3, "easyNext": 5, "needRevision": 1}
                for t in (2, 3, 4, 5, 6)
            ],
        }
    return {
        "version": 8,
        "frontendVersion": "ab-k3-20261216-v2",
        "protocol": proto,
        "condition": cond,
        "experimentVariant": "generic_unranked",
        "entryMeta": {"protocol": proto, "condition": cond, "reviewVersion": review_ver, "afterVersion": "v2",
                      "stimulusVersion": "k3-fixed-v1", "closingVersion": "k3-20261214"},
        "participantId": pid,
        "sessionId": f"{pid}-{cond}-generic_unranked-1700000001",
        "status": "waiting",
        "environment": {"viewportWidth": 1920, "viewportHeight": 1080, "pixelRatio": 1},
        "reflection": ref,
        "rounds": rounds,
        "events": events or [],
    }


class TestH1H2H3Robustness(unittest.TestCase):
    def test_h1_strict_scoring_and_fault_injection(self):
        pids = ["P01", "P02", "P03", "P04", "P05", "P06"]
        # P01: 全 1 -> 5.0
        # P02: 全 0 -> 0.0
        # P03: 重复 T5 缺 T6 -> None (invalid_turn_set)
        # P04: 含非法码 2 -> None (invalid_code_not_0_1)
        # P05: 含空码 -> None (missing_code)
        # P06: 缺行（只有 T2..T5）-> None (invalid_turn_set)
        key_rows, div_rows = [], []
        uid = 1
        for pid, turns, codes in [
            ("P01", [2, 3, 4, 5, 6], ["1", "1", "1", "1", "1"]),
            ("P02", [2, 3, 4, 5, 6], ["0", "0", "0", "0", "0"]),
            ("P03", [2, 3, 4, 5, 5], ["1", "1", "1", "1", "1"]),
            ("P04", [2, 3, 4, 5, 6], ["2", "2", "2", "2", "2"]),
            ("P05", [2, 3, 4, 5, 6], ["1", "", "0", "1", "0"]),
            ("P06", [2, 3, 4, 5], ["1", "0", "1", "0"]),
        ]:
            for t, c in zip(turns, codes):
                rid = f"U{uid:03d}"
                uid += 1
                key_rows.append({"id": rid, "participant_id": pid, "turn": str(t)})
                div_rows.append({"id": rid, "div_coder1": c if c in ("0", "1") else "1",
                                 "div_coder2": "0" if (pid == "P01" and t == 3) else (c if c in ("0", "1") else "1"),
                                 "div_final": c})
        # 加入错人（不在分析名单里）
        key_rows.append({"id": "U999", "participant_id": "WRONG_PID", "turn": "2"})
        div_rows.append({"id": "U999", "div_coder1": "1", "div_coder2": "1", "div_final": "1"})

        scored, agree = ab_core.score_division_strict(pids, div_rows, key_rows)
        self.assertEqual(scored["P01"]["division_statements"], 5.0)
        self.assertEqual(scored["P02"]["division_statements"], 0.0)
        self.assertIsNone(scored["P03"]["division_statements"])
        self.assertIn("invalid_turn_set", scored["P03"]["division_exclusion_reason"])
        self.assertIsNone(scored["P04"]["division_statements"])
        self.assertIn("invalid_code_not_0_1", scored["P04"]["division_exclusion_reason"])
        self.assertIsNone(scored["P05"]["division_statements"])
        self.assertIn("missing_code", scored["P05"]["division_exclusion_reason"])
        self.assertIsNone(scored["P06"]["division_statements"])
        self.assertIn("invalid_turn_set", scored["P06"]["division_exclusion_reason"])
        self.assertEqual(agree["n_disagree"], 1)
        self.assertEqual(agree["n_adjudicated"], 1)
        self.assertIn("WRONG_PID", agree["unknown_key_pids"])

    def test_h1_division_template_respects_protocol_filter(self):
        with tempfile.TemporaryDirectory() as d:
            jdir = Path(d) / "json"
            jdir.mkdir()
            (jdir / "p1.json").write_text(json.dumps(_make_session("P01", "UI_A", "ab-k3")), encoding="utf-8")
            (jdir / "p2.json").write_text(json.dumps(_make_session("P02", "UI_B", "k3")), encoding="utf-8")
            out_div, out_key = Path(d) / "blind.csv", Path(d) / "key.csv"
            sessions = analyze.load_sessions(jdir, include_test=False, protocol="ab-k3")
            analyze.make_division_template(sessions, out_div, out_key)
            keys = ab_core.read_csv_dicts(out_key)
            self.assertEqual(len(keys), 5)
            self.assertEqual({k["participant_id"] for k in keys}, {"P01"})

    def test_h2_varied_values_no_column_swap_and_v1_missing(self):
        s_v2 = _make_session("P10", "UI_B", review_ver="v2")
        s_v1 = _make_session("P11", "UI_A", review_ver="v1")
        rows = ab_core.build_participant_rows([s_v2, s_v1])
        r2, r1 = rows[0], rows[1]
        # v2 每题不同值精确校验（绝非全填 4）
        self.assertEqual(r2["understanding"], 1)
        self.assertEqual(r2["noticeGap"], 2)
        self.assertEqual(r2["nextInput"], 3)
        self.assertEqual(r2["delegationBoundary"], 5)
        self.assertEqual(r2["involve"], 2)
        self.assertEqual(r2["correctable"], 3)
        self.assertEqual(r2["lead"], 4)
        self.assertEqual(r2["meaning"], 5)
        self.assertEqual(r2["continueUse"], 1)
        self.assertEqual(r2["irritation"], 3)
        self.assertEqual(r2["imposed"], 2)
        self.assertEqual([r2[f"t{t}_selfDecide"] for t in (2, 3, 4, 5, 6)], [3, 5, 2, 4, 1])
        self.assertEqual([r2[f"t{t}_aiDecided"] for t in (2, 3, 4, 5, 6)], [2, 3, 5, 4, 1])
        self.assertIsNone(r2["t3_partialUptake"])
        self.assertEqual(r2["backend_fingerprint"], "ae2617511f")
        self.assertEqual(r2["stimulus_version"], "k3-fixed-v1")
        # v1 未施测项保持 None
        for k in ab_core.V2_OVERALL_KEYS:
            self.assertIsNone(r1[k])
        self.assertIsNone(r1["t3_selfDecide"])
        self.assertEqual(r1["t3_partialUptake"], 2)
        self.assertEqual(r1["t4_proxyPriority"], 3)

    def test_h3_strict_gaze_fault_injection_and_valid_zero(self):
        base_row = {"participant": "P1", "turn": "4", "toi": "reading", "tracking_ratio": "0.95",
                    "panel_visits": "7", "button_visits": "0", "ans_panel_transitions": "1",
                    "sync_ok": "True", "aoi_is_dynamic": "True", "has_layout_before_toi": "True",
                    "has_valid_rects": "True", "toi_valid": "True"}
        r4 = dict(base_row)
        r5 = dict(base_row, turn="5")

        # 1) failed_sync -> None
        res_sync = ab_core.aggregate_gaze_strict(["P1"], [dict(r4, sync_ok="False"), dict(r5, sync_ok="False")])["P1"]
        self.assertIsNone(res_sync["panel_text_visits_t45"])
        self.assertEqual(res_sync["n_valid_reading_t45"], 0)
        self.assertIn("sync_failed", res_sync["h3_missing_reason"])

        # 2) missing aoi_is_dynamic column -> None
        r4_nodyn = {k: v for k, v in r4.items() if k != "aoi_is_dynamic"}
        r5_nodyn = {k: v for k, v in r5.items() if k != "aoi_is_dynamic"}
        res_nodyn = ab_core.aggregate_gaze_strict(["P1"], [r4_nodyn, r5_nodyn])["P1"]
        self.assertIsNone(res_nodyn["panel_text_visits_t45"])
        self.assertIn("missing_aoi_is_dynamic_column", res_nodyn["h3_missing_reason"])

        # 3) no_layout_before_toi & empty_rects -> None
        res_nobef = ab_core.aggregate_gaze_strict(["P1"], [dict(r4, has_layout_before_toi="False"), dict(r5, has_valid_rects="False")])["P1"]
        self.assertIsNone(res_nobef["panel_text_visits_t45"])
        self.assertIn("no_layout_before_toi", res_nobef["h3_missing_reason"])
        self.assertIn("empty_rects", res_nobef["h3_missing_reason"])

        # 4) dup_t4 (两条 T4 无 T5) -> 拒绝，绝不冒充 2 窗
        res_dup = ab_core.aggregate_gaze_strict(["P1"], [r4, dict(r4)])["P1"]
        self.assertIsNone(res_dup["panel_text_visits_t45"])
        self.assertEqual(res_dup["n_valid_reading_t45"], 0)
        self.assertIn("duplicate_turn_row", res_dup["h3_missing_reason"])

        # 5) only_t4 (单窗) -> 主 H3 为 None，单窗描述单列 7.0
        res_one = ab_core.aggregate_gaze_strict(["P1"], [r4])["P1"]
        self.assertIsNone(res_one["panel_text_visits_t45"])
        self.assertEqual(res_one["n_valid_reading_t45"], 1)
        self.assertEqual(res_one["panel_text_visits_t4"], 7.0)
        self.assertIsNone(res_one["panel_text_visits_t5"])
        self.assertEqual(res_one["panel_text_visits_t45_single_window_desc"], 7.0)
        self.assertIn("single_window_only", res_one["h3_missing_reason"])

        # 6) valid_zero -> 有效且未访问才为 0.0
        res_zero = ab_core.aggregate_gaze_strict(["P1"], [dict(r4, panel_visits="0"), dict(r5, panel_visits="0")])["P1"]
        self.assertEqual(res_zero["panel_text_visits_t45"], 0.0)
        self.assertEqual(res_zero["n_valid_reading_t45"], 2)
        self.assertEqual(res_zero["h3_missing_reason"], "")

    def test_events_isolation_and_cross_group_duplicate(self):
        # 构造故障事件：T99、无时间戳、练习、发送后、重复导出、有效同值、有效真实变更
        events = [
            {"type": "practice_delegation_changed", "phase": "practice", "turn": 0, "time": "2026-12-16T01:00:01.000Z", "from": "consult", "to": "self"},
            {"type": "delegation_changed", "turn": 99, "time": "2026-12-16T01:03:10.000Z", "from": "consult", "to": "self"},  # T99
            {"type": "delegation_changed", "turn": 3, "from": "consult", "to": "ai"},  # 无时间戳
            {"type": "delegation_changed", "turn": 3, "time": "2026-12-16T01:03:29.000Z", "from": "consult", "to": "self"},  # 发送后 (>25s)
            {"type": "delegation_clicked_same", "turn": 4, "time": "2026-12-16T01:04:20.000Z", "value": "consult"},  # 有效同值
            {"type": "delegation_changed", "turn": 4, "time": "2026-12-16T01:04:21.000Z", "from": "consult", "to": "self"},  # 有效变更
            {"type": "export_json", "turn": 6, "time": "2026-12-16T01:07:00.000Z"},
            {"type": "export_json", "turn": 6, "time": "2026-12-16T01:07:05.000Z"},
        ]
        s_b = _make_session("P20", "UI_B", events=events)
        stats_b = ab_core.count_button_events_detailed(s_b)
        self.assertEqual(stats_b["button_changes"], 1.0)
        self.assertEqual(stats_b["button_same_clicks"], 1.0)
        self.assertEqual(stats_b["button_touches"], 2.0)
        self.assertEqual(stats_b["export_count"], 2)
        self.assertEqual(stats_b["isolated_events_count"], 4)  # practice + T99 + missing_ts + after_submit

        # 空 rounds 注入 T99 绝不计入
        s_empty = _make_session("P21", "UI_B", events=[
            {"type": "delegation_changed", "turn": 99, "time": "2026-12-16T01:03:10.000Z", "from": "consult", "to": "self"}
        ])
        s_empty["rounds"] = []
        self.assertEqual(ab_core.count_button_events_detailed(s_empty)["button_changes"], 0.0)

        # UI_A 不适用 (None) vs UI_B 零点击 (0.0)
        self.assertIsNone(ab_core.count_button_events_detailed(_make_session("P22", "UI_A"))["button_changes"])
        self.assertEqual(ab_core.count_button_events_detailed(_make_session("P23", "UI_B"))["button_changes"], 0.0)

        # 跨组同号隔离
        with tempfile.TemporaryDirectory() as d:
            jdir = Path(d)
            (jdir / "a.json").write_text(json.dumps(_make_session("P99", "UI_A")), encoding="utf-8")
            (jdir / "b.json").write_text(json.dumps(_make_session("P99", "UI_B")), encoding="utf-8")
            kept, audit = ab_core.load_sessions_with_audit(jdir)
            self.assertEqual(len(kept), 0)
            self.assertTrue(any(x.get("issue") == "cross_group_duplicate_id_isolated" for x in audit))

    def test_eye_artificial_trajectory_regions_and_early_reply_timing(self):
        rects_b = {
            "INPUT": (22, 892, 1157, 210),
            "CARD_1": (1204, 166, 716, 198),
            "TEXT_1": (1221, 181, 458, 59),
            "BTN_1": (1735, 181, 168, 168),
            "BTN_1_ai": (1735, 181, 168, 50),
            "BTN_1_consult": (1735, 240, 168, 50),
            "BTN_1_self": (1735, 299, 168, 50),
        }
        # 人工轨迹：文字、空白、按钮块内间隙(y=235 在 ai 和 consult 之间)、按钮、输入框
        cases = [
            (1300, 200, "TEXT_1", "PANEL"),
            (1670, 345, "CARD_BLANK_1", "PANEL_BLANK"),
            (1800, 235, "BTN_GAP_1", "PANEL_BTN_GAP"),
            (1800, 320, "BTN_1_self", "PANEL_BUTTONS"),
            (500, 950, "INPUT", "INPUT"),
        ]
        for x, y, exp_aoi, exp_group in cases:
            got = aoi.hit(x, y, rects_b)
            self.assertEqual(got, exp_aoi, f"point ({x},{y})")
            self.assertEqual(aoi.GROUP.get(got, got), exp_group)

        # 目标窗之前无动态布局应判 False
        tl = aoi.LayoutTimeline(times=[100.0, 120.0], layouts=[rects_b, rects_b], is_dynamic=True)
        self.assertFalse(tl.has_layout_before(95.0))
        self.assertFalse(tl.has_valid_panel_rects(95.0))
        self.assertTrue(tl.has_layout_before(100.0))
        self.assertTrue(tl.has_valid_panel_rects(100.0))

        # 早出正文（aiTextShownAt 30s < rightPanelUpdateAt 33s）：T4 reading 必须从 33s 起算，绝不提前计入 30-33s
        sess_obj = es.Session(_make_session("P30", "UI_B"))
        tois = es.build_tois(sess_obj)
        t4_read = [x for x in tois if x.turn == 4 and x.kind == "reading"][0]
        t4_comp = [x for x in tois if x.turn == 4 and x.kind == "composing"][0]
        self.assertEqual(t4_read.start_source, "rightPanelUpdateAt")
        # 01:03:33 -> 01:04:15 = 42.0s (而非 01:03:30 -> 01:04:15 = 45.0s)
        self.assertAlmostEqual(t4_read.duration, 42.0, places=2)
        self.assertAlmostEqual(t4_comp.duration, 10.0, places=2)

    def test_pure_welch_and_holm_accuracy(self):
        # 已知对照值（与 scipy.stats.ttest_ind(..., equal_var=False) 对比）
        res = ab_core.welch_pure([1.0, 2.0, 1.0, 2.0], [4.0, 5.0, 4.0, 5.0])
        self.assertAlmostEqual(res["diff"], 3.0, places=6)
        self.assertAlmostEqual(res["t"], 7.348469, places=4)
        self.assertAlmostEqual(res["df"], 6.0, places=4)
        self.assertLess(res["p"], 0.001)
        # 缺组拒绝检验
        res_one = ab_core.welch_pure([1.0], [4.0, 5.0])
        self.assertTrue(math.isnan(res_one["p"]))
        self.assertIn("群比較不可", res_one["note"])
        # Holm 校正
        self.assertEqual(ab_core.holm_pure([0.01, 0.04, 0.03]), [0.03, 0.06, 0.06])


if __name__ == "__main__":
    unittest.main(verbosity=2)
