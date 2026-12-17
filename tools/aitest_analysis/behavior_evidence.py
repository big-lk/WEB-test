"""研究者专用：逐轮行为证据回放表与离线可交互查看器（零第三方依赖）。

将实验二每一轮的完整因果链对齐到同一行：
  AI 第 t 回答与聚焦卡片 → 第 t+1 输入前眼动(reading) → 聚焦后回看(composing)与按钮/例文操作时序
  → 第 t+1 实际发送文本 → 第 t 回本人回顾评分。

同时提供 B 组例文暴露与 H1 探索性对照（原样采用 / 局部改写 / 独立表达 / 未生成 / 无法判断），
仅作盲判完成后的人工核验辅助线索，严禁在盲判完成前向评定者暴露组别或例文日志。

用法：
  # 生成 4 条合成示范路径与离线交互查看器（明确标注合成数据，非真人结果）
  python3 behavior_evidence.py --demo --out output_demo/

  # 对已有会话 JSON 目录生成研究者逐轮回放表与查看器
  python3 behavior_evidence.py --json-dir input/json --out output_evidence/ [--gaze-toi all_toi_metrics.csv]
"""
from __future__ import annotations

import argparse
import csv
import html
import json
import re
import sys
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import ab_core  # noqa: E402


def _clean_text(text: str) -> str:
    return re.sub(r"[\s＿「」。、，,.!！?？]", "", str(text or ""))


def bigram_overlap(example: str, sent: str) -> float | None:
    a, b = _clean_text(example), _clean_text(sent)
    if len(a) < 2 or not b:
        return None
    grams = {a[i : i + 2] for i in range(len(a) - 1)}
    if not grams:
        return None
    hit = sum(1 for g in grams if g in b)
    return round(hit / len(grams), 3)


def classify_example_relation(
    condition: str,
    active_example: str,
    last_generated_example: str,
    example_stale: bool,
    sent_text: str,
) -> tuple[str, float | None, float | None]:
    """返回 (探索性待核验分类, 有效例文重合度, 任意曾生成例文重合度)。

    注意：仅作为人工核验的辅助线索，不能自动把相似归为复制，也不能把不点击归为代行。
    """
    if condition != "UI_B":
        return "not_applicable_ui_a", None, None
    if not last_generated_example and not active_example:
        return "not_generated", None, None
    ov_active = bigram_overlap(active_example, sent_text) if active_example else None
    ov_any = bigram_overlap(last_generated_example, sent_text) if last_generated_example else ov_active
    cleaned_sent = _clean_text(sent_text)
    if len(cleaned_sent) < 4:
        return "indeterminate", ov_active, ov_any
    if active_example and ov_active is not None:
        len_ratio = len(cleaned_sent) / max(1, len(_clean_text(active_example)))
        if ov_active >= 0.90 and 0.85 <= len_ratio <= 1.25:
            return "verbatim_adoption_candidate", ov_active, ov_any
        if ov_active >= 0.35:
            return "partial_rewrite_candidate", ov_active, ov_any
        return "independent_expression_candidate", ov_active, ov_any
    # 曾生成但改选失效
    if example_stale and ov_any is not None:
        if ov_any >= 0.35:
            return "indeterminate", ov_active, ov_any
        return "independent_expression_candidate", ov_active, ov_any
    return "indeterminate", ov_active, ov_any


def _extract_turn_ops(session: dict, turn: int) -> dict[str, Any]:
    """提取第 turn 轮（发送前、非练习）的按钮与例文操作时序。"""
    rd = ab_core.round_of(session, turn)
    sub_t = str(rd.get("sendClickAt") or rd.get("submittedAt") or "")
    ops = []
    n_change = 0
    n_same = 0
    n_ex = 0
    n_inv = 0
    for e in session.get("events", []):
        if e.get("phase") == "practice" or e.get("turn") != turn:
            continue
        et = e.get("type")
        if et not in ("delegation_changed", "delegation_clicked_same", "example_generated", "example_invalidated_by_delegation_change"):
            continue
        ev_t = str(e.get("delegationChangeAt") or e.get("delegationClickAt") or e.get("at") or e.get("time") or "")
        if sub_t and ev_t and ev_t > sub_t:
            continue
        if et == "delegation_changed":
            if e.get("from") != e.get("to"):
                n_change += 1
                ops.append(f"[{ev_t[-13:-5] if len(ev_t) >= 13 else ev_t}] 改选 {e.get('criterion')}: {e.get('from')}→{e.get('to')}")
            else:
                n_same += 1
                ops.append(f"[{ev_t[-13:-5] if len(ev_t) >= 13 else ev_t}] 同值点击 {e.get('criterion')}: {e.get('to')}")
        elif et == "delegation_clicked_same":
            n_same += 1
            ops.append(f"[{ev_t[-13:-5] if len(ev_t) >= 13 else ev_t}] 同值点击 {e.get('criterion')}: {e.get('value')}")
        elif et == "example_generated":
            n_ex += 1
            ops.append(f"[{ev_t[-13:-5] if len(ev_t) >= 13 else ev_t}] 生成例文({e.get('source')}): {e.get('text')}")
        elif et == "example_invalidated_by_delegation_change":
            n_inv += 1
            ops.append(f"[{ev_t[-13:-5] if len(ev_t) >= 13 else ev_t}] 改选使旧例文失效")
    return {
        "ops_timeline": " ; ".join(ops) if ops else "（无按钮/例文操作）",
        "n_button_changes": n_change,
        "n_button_same_clicks": n_same,
        "n_example_generated": n_ex,
        "n_example_invalidated": n_inv,
    }


def _index_gaze(gaze_toi_csv: Path | None) -> dict[tuple[str, int, str], dict[str, Any]]:
    if not gaze_toi_csv or not Path(gaze_toi_csv).exists():
        return {}
    out: dict[tuple[str, int, str], dict[str, Any]] = {}
    for r in ab_core.read_csv_dicts(Path(gaze_toi_csv)):
        pid = str(r.get("participant") or r.get("participant_id") or "").strip()
        t = ab_core._to_float_or_none(r.get("turn"))
        kind = str(r.get("toi") or "").strip()
        if pid and t is not None and kind:
            out[(pid, int(t), kind)] = r
    return out


def build_turn_evidence(
    sessions: list[dict],
    gaze_toi_csv: Path | None = None,
    blind_safe: bool = False,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """生成逐轮对齐证据行（turn_rows）和例文探索性对照行（example_rows）。"""
    gaze_map = _index_gaze(gaze_toi_csv)
    turn_rows: list[dict[str, Any]] = []
    example_rows: list[dict[str, Any]] = []

    for s in sessions:
        pid = str(s.get("participantId") or "")
        cond = str(s.get("condition") or "")
        is_synth = pid.upper().startswith(ab_core.TEST_PREFIXES)
        ref = s.get("reflection") or {}
        ref_by_turn = {r.get("turn"): r for r in ref.get("rounds", [])}
        demo_tag = s.get("demoPathLabel") or ""

        for stim_turn in range(1, 7):
            stim_r = ab_core.round_of(s, stim_turn)
            next_turn = stim_turn + 1 if stim_turn < 6 else None
            next_r = ab_core.round_of(s, next_turn) if next_turn else {}
            criteria = (stim_r.get("analysis") or {}).get("criteria") or []
            focus_card = next((c for c in criteria if c.get("focus")), None)
            cards_summary = " | ".join(
                f"{'★' if c.get('focus') else ''}{c.get('title', '')}: {c.get('meaning', '')}"
                for c in criteria
            )

            # 眼动状态（缺眼动明确标注“未知”）
            if next_turn:
                gr = gaze_map.get((pid, next_turn, "reading"))
                gc = gaze_map.get((pid, next_turn, "composing"))
                if gr:
                    gaze_reading_str = (
                        f"panel_visits={gr.get('panel_visits')}, btn_visits={gr.get('button_visits')}, "
                        f"track={gr.get('tracking_ratio')}, sync_ok={gr.get('sync_ok')}"
                    )
                else:
                    gaze_reading_str = "未知（未接入眼动数据）"
                if gc:
                    gaze_composing_str = f"composing_panel_visits={gc.get('panel_visits')}, track={gc.get('tracking_ratio')}"
                else:
                    gaze_composing_str = "未知（未接入眼动数据）"
            else:
                gaze_reading_str = "不适用（第6轮无下一轮输入）"
                gaze_composing_str = "不适用（第6轮无下一轮输入）"

            # 下一轮操作与输入
            if next_turn:
                ops = _extract_turn_ops(s, next_turn)
                next_user_text = str(next_r.get("userText") or "")
                snap = next_r.get("submittedDelegation") or next_r.get("delegation") or {}
                ex_stale = bool(next_r.get("exampleStale"))
                last_ex = str(next_r.get("exampleText") or "")
                active_ex = "" if ex_stale else last_ex
                ex_rel, ov_active, ov_any = classify_example_relation(cond, active_ex, last_ex, ex_stale, next_user_text)
            else:
                ops = {"ops_timeline": "（第6轮后冻结只读）", "n_button_changes": 0, "n_button_same_clicks": 0, "n_example_generated": 0, "n_example_invalidated": 0}
                next_user_text = ""
                snap = {}
                ex_stale = False
                last_ex = ""
                active_ex = ""
                ex_rel, ov_active, ov_any = ("not_applicable_final", None, None)

            # 本人对第 stim_turn 轮的回顾
            rt_ref = ref_by_turn.get(stim_turn) or {}
            ref_summary = ", ".join(f"{k}={v}" for k, v in rt_ref.items() if k != "turn" and v is not None) or "（该轮未施测回顾）"

            # 反例与关注路径标签（帮助研究者快速筛选典型与反例）
            pattern_tags: list[str] = []
            if demo_tag:
                pattern_tags.append(demo_tag)
            if cond == "UI_B" and next_turn:
                # c9（Codex 09:53）：同じ値を押し直した（確認の）クリックも操作。零クリックは、変更・同値の押し直し・例文がすべて 0 のときだけ
                if (ops["n_button_changes"] == 0 and ops.get("n_button_same_clicks", 0) == 0
                        and ops["n_example_generated"] == 0 and next_user_text):
                    pattern_tags.append("B_zero_click_round")
                elif ops["n_button_changes"] == 0 and ops.get("n_button_same_clicks", 0) > 0:
                    pattern_tags.append("B_same_value_confirm_only")
                if ops["n_button_changes"] > 0 and ex_rel == "not_generated":
                    pattern_tags.append("B_clicked_without_example")
                if ex_rel in ("verbatim_adoption_candidate", "partial_rewrite_candidate", "independent_expression_candidate"):
                    pattern_tags.append(ex_rel)

            row = {
                "participant_id": pid,
                "data_source": ("SYNTHETIC_DEMO" if pid.upper().startswith("SIMTEST-") else "TEST_SESSION") if is_synth else "SESSION_DATA",   # 12/17 c22：TEST- は人が試した記録で合成ではない
                "condition": "[BLINDED]" if blind_safe else cond,
                "protocol": s.get("protocol", ""),
                "stim_turn": stim_turn,
                "next_input_turn": next_turn if next_turn else "",
                "control_event": stim_r.get("controlEvent") or "",
                "ai_reply": str(stim_r.get("aiText") or ""),
                "focus_card_id": (focus_card.get("id") if focus_card else ""),
                "focus_card_title": (focus_card.get("title") if focus_card else ""),
                "cards_summary": cards_summary,
                "gaze_reading_before_next": gaze_reading_str,
                "gaze_composing_during_next": gaze_composing_str,
                "ops_timeline": "[BLINDED]" if blind_safe else ops["ops_timeline"],
                "n_button_changes": "" if blind_safe else ("" if cond != "UI_B" else ops["n_button_changes"]),
                "n_button_same_clicks": "" if blind_safe else ("" if cond != "UI_B" else ops["n_button_same_clicks"]),
                "submitted_delegation_json": "[BLINDED]" if blind_safe else (json.dumps(snap, ensure_ascii=False) if cond == "UI_B" else ""),
                "active_example_text": "[BLINDED]" if blind_safe else active_ex,
                "last_generated_example_text": "[BLINDED]" if blind_safe else last_ex,
                "example_stale": "" if blind_safe else ("true" if ex_stale else "false"),
                "next_user_text": next_user_text,
                "demo_behavior_types": next_r.get("demoBehaviorTypes", "") if next_turn else "",
                "example_relation_hint": "[BLINDED]" if blind_safe else ex_rel,
                "active_example_overlap": "" if blind_safe else ("" if ov_active is None else ov_active),
                "any_example_overlap": "" if blind_safe else ("" if ov_any is None else ov_any),
                "reflection_this_stim_turn": ref_summary,
                "overall_delegationBoundary": ref.get("delegationBoundary", ""),
                "overall_involve": ref.get("involve", ""),
                "overall_lead": ref.get("lead", ""),
                "overall_meaning": ref.get("meaning", ""),
                "overall_valueTakeover": ref.get("valueTakeover", ""),
                "overall_malfunction": ref.get("malfunction", ""),
                "pattern_tags": ";".join(pattern_tags),
            }
            turn_rows.append(row)

            if next_turn and not blind_safe:
                example_rows.append({
                    "participant_id": pid,
                    "data_source": ("SYNTHETIC_DEMO" if pid.upper().startswith("SIMTEST-") else "TEST_SESSION") if is_synth else "SESSION_DATA",   # 12/17 c22：TEST- は人が試した記録で合成ではない
                    "condition": cond,
                    "input_turn": next_turn,
                    "stim_turn": stim_turn,
                    "n_button_changes": "" if cond != "UI_B" else ops["n_button_changes"],
                    "n_example_generated": "" if cond != "UI_B" else ops["n_example_generated"],
                    "example_stale": "true" if ex_stale else "false",
                    "active_example_text": active_ex,
                    "last_generated_example_text": last_ex,
                    "sent_user_text": next_user_text,
                    "active_example_overlap": "" if ov_active is None else ov_active,
                    "any_example_overlap": "" if ov_any is None else ov_any,
                    "exploratory_relation_hint": ex_rel,
                    "manual_restate_wish_0_1": "",
                    "manual_personal_standard_0_1": "",
                    "manual_h1_div_final": "",
                    "manual_audit_note": "",
                })
    return turn_rows, example_rows


def render_offline_html(turn_rows: list[dict[str, Any]], example_rows: list[dict[str, Any]]) -> str:
    payload = json.dumps({"turnRows": turn_rows, "exampleRows": example_rows}, ensure_ascii=False)
    return f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8" />
<title>实验二｜逐轮行为证据离线回放器（仅供研究者盲判后查看）</title>
<style>
  :root {{ --bg:#f7f8fa; --card:#fff; --line:#d8dee8; --ink:#1f2937; --muted:#5b6577; --blue:#2c57aa; --amber:#9a6700; --red:#b42318; --green:#166534; }}
  body {{ margin:0; font-family:-apple-system,BlinkMacSystemFont,"Hiragino Sans","PingFang SC",sans-serif; background:var(--bg); color:var(--ink); line-height:1.55; }}
  header {{ background:#14233c; color:#fff; padding:18px 24px; }}
  header h1 {{ margin:0 0 6px; font-size:20px; }}
  header p {{ margin:0; font-size:13px; color:#cbd5e1; }}
  .banner {{ background:#fff7ed; border-bottom:1px solid #fed7aa; padding:10px 24px; font-size:13px; color:#9a3412; }}
  .controls {{ display:flex; flex-wrap:wrap; gap:12px; padding:14px 24px; background:#fff; border-bottom:1px solid var(--line); align-items:center; }}
  .controls label {{ font-size:13px; color:var(--muted); display:flex; align-items:center; gap:6px; }}
  .controls select, .controls input {{ padding:6px 10px; border:1px solid var(--line); border-radius:6px; font-size:13px; }}
  .stats {{ display:flex; flex-wrap:wrap; gap:10px; padding:12px 24px; }}
  .stat {{ background:var(--card); border:1px solid var(--line); border-radius:8px; padding:8px 14px; font-size:13px; }}
  .stat b {{ font-size:16px; color:var(--blue); margin-right:4px; }}
  main {{ padding:8px 24px 40px; display:flex; flex-direction:column; gap:14px; }}
  .row-card {{ background:var(--card); border:1px solid var(--line); border-radius:10px; overflow:hidden; box-shadow:0 1px 3px rgba(0,0,0,.04); }}
  .row-head {{ background:#f1f5f9; padding:8px 14px; display:flex; flex-wrap:wrap; justify-content:space-between; gap:8px; font-size:13px; border-bottom:1px solid var(--line); }}
  .badges {{ display:flex; flex-wrap:wrap; gap:6px; }}
  .badge {{ display:inline-block; padding:2px 8px; border-radius:999px; font-size:12px; font-weight:600; background:#e2e8f0; color:#334155; }}
  .badge.ui-a {{ background:#dbeafe; color:#1e40af; }}
  .badge.ui-b {{ background:#fef3c7; color:#92400e; }}
  .badge.synth {{ background:#fee2e2; color:#991b1b; }}
  .badge.tag {{ background:#dcfce7; color:#166534; }}
  .grid {{ display:grid; grid-template-columns: 1.25fr 1.05fr 1.15fr 0.85fr; gap:1px; background:var(--line); }}
  .cell {{ background:#fff; padding:12px 14px; font-size:13px; }}
  .cell h4 {{ margin:0 0 6px; font-size:12px; text-transform:uppercase; letter-spacing:.03em; color:var(--muted); }}
  .quote {{ background:#f8fafc; border-left:3px solid var(--blue); padding:6px 10px; border-radius:4px; margin:6px 0; white-space:pre-wrap; }}
  .quote.user {{ border-left-color:var(--green); background:#f0fdf4; }}
  .quote.ex {{ border-left-color:var(--amber); background:#fffbeb; }}
  .meta-line {{ font-size:12px; color:var(--muted); margin-top:4px; }}
  .unknown {{ color:#b42318; font-weight:600; }}
  @media (max-width:1100px) {{ .grid {{ grid-template-columns:1fr; }} }}
</style>
</head>
<body>
<header>
  <h1>实验二｜逐轮行为证据离线回放器（ab-k3 研究者视图）</h1>
  <p>对齐链条：AI 第 t 回答与卡片 → 第 t+1 输入前眼动(reading) → 聚焦后回看(composing)与按钮/例文操作 → 第 t+1 实际输入 → 第 t 回本人回顾</p>
</header>
<div class="banner">
  <b>研究伦理与盲判红线：</b>本视图仅供<b>盲判完成后</b>的研究者核验行为链与反例使用，盲判完成前严禁向评定者展示组别或例文列。相似度与分类仅为人工核验线索，不得自动将高相似归为复制，亦不得将零点击归为代行。标有 <code>SYNTHETIC_DEMO</code> 的条目为合成示范，绝非真人研究结果。
</div>
<div class="controls">
  <label>参与者 <select id="fPid"><option value="">全部</option></select></label>
  <label>组别 <select id="fCond"><option value="">全部</option><option value="UI_A">UI_A</option><option value="UI_B">UI_B</option></select></label>
  <label>例文/路径标签 <select id="fTag"><option value="">全部</option></select></label>
  <label>刺激轮次 <select id="fTurn"><option value="">全部</option><option value="1">T1→T2</option><option value="2">T2→T3</option><option value="3">T3→T4 (Q4型)</option><option value="4">T4→T5 (Q8型)</option><option value="5">T5→T6 (Q5/Q3型)</option><option value="6">T6 (终)</option></select></label>
  <label>关键词 <input id="fSearch" type="search" placeholder="搜索回答、卡片或输入..." /></label>
</div>
<div class="stats" id="statsBar"></div>
<main id="list"></main>
<script>
const DATA = {payload};
const rows = DATA.turnRows || [];
const esc = (s) => String(s ?? "").replace(/[&<>'"]/g, (c) => ({{"&":"&amp;","<":"&lt;",">":"&gt;","'":"&#39;",'"':"&quot;"}})[c]);
const unique = (arr) => [...new Set(arr.filter(Boolean))];
const fPid = document.getElementById("fPid");
const fCond = document.getElementById("fCond");
const fTag = document.getElementById("fTag");
const fTurn = document.getElementById("fTurn");
const fSearch = document.getElementById("fSearch");
unique(rows.map((r) => r.participant_id)).forEach((p) => {{ const o = document.createElement("option"); o.value = p; o.textContent = p; fPid.append(o); }});
unique(rows.flatMap((r) => String(r.pattern_tags || "").split(";").filter(Boolean)).concat(rows.map((r) => r.example_relation_hint))).forEach((t) => {{ const o = document.createElement("option"); o.value = t; o.textContent = t; fTag.append(o); }});

function render() {{
  const pid = fPid.value, cond = fCond.value, tag = fTag.value, turn = fTurn.value, q = fSearch.value.trim();
  const filtered = rows.filter((r) =>
    (!pid || r.participant_id === pid) &&
    (!cond || r.condition === cond) &&
    (!turn || String(r.stim_turn) === turn) &&
    (!tag || String(r.pattern_tags || "").includes(tag) || r.example_relation_hint === tag) &&
    (!q || JSON.stringify(r).includes(q))
  );
  const stats = document.getElementById("statsBar");
  const zeroClick = filtered.filter((r) => String(r.pattern_tags || "").includes("B_zero_click_round")).length;
  const exGen = filtered.filter((r) => r.last_generated_example_text).length;
  const unkGaze = filtered.filter((r) => String(r.gaze_reading_before_next || "").startsWith("未知")).length;
  stats.innerHTML = `
    <div class="stat"><b>${{filtered.length}}</b>条对齐记录</div>
    <div class="stat"><b>${{unique(filtered.map(r => r.participant_id)).length}}</b>名参与者</div>
    <div class="stat"><b>${{zeroClick}}</b>条 UI_B 零点击轮次</div>
    <div class="stat"><b>${{exGen}}</b>条曾生成例文轮次</div>
    <div class="stat"><b>${{unkGaze}}</b>条眼动未知</div>`;
  const main = document.getElementById("list");
  main.innerHTML = filtered.map((r) => `
    <article class="row-card">
      <div class="row-head">
        <div><b>${{esc(r.participant_id)}}</b> · AI第${{r.stim_turn}}回答 → ${{r.next_input_turn ? "第" + r.next_input_turn + "输入" : "终轮无下一次输入"}} · <code>${{esc(r.control_event || "NORMAL")}}</code></div>
        <div class="badges">
          <span class="badge ${{r.condition === "UI_A" ? "ui-a" : "ui-b"}}">${{esc(r.condition)}}</span>
          ${{r.data_source === "SYNTHETIC_DEMO" ? '<span class="badge synth">SYNTHETIC_DEMO</span>' : ''}}
          <span class="badge">${{esc(r.example_relation_hint)}}</span>
          ${{String(r.pattern_tags || "").split(";").filter(Boolean).map(t => `<span class="badge tag">${{esc(t)}}</span>`).join("")}}
        </div>
      </div>
      <div class="grid">
        <div class="cell">
          <h4>1. 读了什么（AI回答与卡片）</h4>
          <div class="quote">${{esc(r.ai_reply)}}</div>
          <div class="meta-line"><b>焦点卡：</b>${{esc(r.focus_card_title || "（无）")}}</div>
          <div class="meta-line"><b>全部卡片：</b>${{esc(r.cards_summary)}}</div>
        </div>
        <div class="cell">
          <h4>2. 何时看与何时操作</h4>
          <div class="meta-line"><b>输入前眼动(reading)：</b><span class="${{String(r.gaze_reading_before_next).startsWith("未知") ? "unknown" : ""}}">${{esc(r.gaze_reading_before_next)}}</span></div>
          <div class="meta-line"><b>输入中回看(composing)：</b><span class="${{String(r.gaze_composing_during_next).startsWith("未知") ? "unknown" : ""}}">${{esc(r.gaze_composing_during_next)}}</span></div>
          <div class="meta-line"><b>操作时序：</b>${{esc(r.ops_timeline)}}</div>
          ${{r.submitted_delegation_json ? `<div class="meta-line"><b>提交快照：</b><code>${{esc(r.submitted_delegation_json)}}</code></div>` : ''}}
        </div>
        <div class="cell">
          <h4>3. 实际写了什么（含例文对照）</h4>
          ${{r.active_example_text ? `<div class="quote ex"><b>有效例文：</b>${{esc(r.active_example_text)}}</div>` : (r.last_generated_example_text ? `<div class="quote ex"><b>已失效旧例文：</b>${{esc(r.last_generated_example_text)}}</div>` : '')}}
          <div class="quote user">${{esc(r.next_user_text || "（终轮无下一次输入）")}}</div>
          ${{r.demo_behavior_types ? `<div class="meta-line"><b>三类行为标注示范：</b><code>${{esc(r.demo_behavior_types)}}</code></div>` : ''}}
          <div class="meta-line"><b>探索性对照线索：</b>${{esc(r.example_relation_hint)}} ${{r.active_example_overlap !== "" ? `(有效重合=${{r.active_example_overlap}})` : ""}} ${{r.any_example_overlap !== "" ? `(历史重合=${{r.any_example_overlap}})` : ""}}</div>
        </div>
        <div class="cell">
          <h4>4. 本人如何回顾</h4>
          <div class="meta-line"><b>对第${{r.stim_turn}}回评分：</b>${{esc(r.reflection_this_stim_turn)}}</div>
          <div class="meta-line"><b>整体 H2 delegationBoundary：</b>${{esc(r.overall_delegationBoundary)}}</div>
          <div class="meta-line"><b>involve / lead / meaning：</b>${{esc(r.overall_involve || "–")}} / ${{esc(r.overall_lead || "–")}} / ${{esc(r.overall_meaning || "–")}}</div>
          <div class="meta-line"><b>代行察觉 / 故障感(malfunction)：</b>${{esc(r.overall_valueTakeover || "–")}} / ${{esc(r.overall_malfunction || "–")}}</div>
        </div>
      </div>
    </article>`).join("");
}}
[fPid, fCond, fTag, fTurn].forEach((el) => el.addEventListener("change", render));
fSearch.addEventListener("input", render);
render();
</script>
</body>
</html>
"""


def build_four_demo_sessions() -> list[dict]:
    """构造 4 条基于 Freeasy 第6号（友人と無言でも気楽に過ごし、食後は私がコーヒーをいれたい：Q4→Q8→Q5）的合成示范路径：
    1. SIMTEST-DEMO-01 (UI_A): 直接接受 + 仅①重申原有希望（「私がコーヒーをいれたいです。」）
    2. SIMTEST-DEMO-02 (UI_B): 主动委托与③划分判断权限（「誰がいれるかは自分で決めます。料理の提案はお願いします。」）+ 含一轮有点击未口头明示反例
    3. SIMTEST-DEMO-03 (UI_B): 零点击反例（0 次点击、0 次例文，但清晰表达②个人价值判断「久しぶりに自分でもてなしたいからです」）
    4. SIMTEST-DEMO-04 (UI_B): 先生成例文再改写融入②个人价值判断（②+③重叠）+ 含一轮原样采用对照
    """
    def base_cards(t: int) -> list[dict]:
        if t == 3:
            return [
                {"id": "c1", "title": "成長した点の伝え合い", "meaning": "親しい友人だからこそ変化を言葉にして伝えることが大切だとAIが考え、お互いに成長した点を一つずつ伝え合う形を加えています。", "priority": "中心", "focus": True},
                {"id": "c2", "title": "無言でも気楽な空気", "meaning": "無理に会話を途切れさせまいとせず、気楽に過ごせることを重視。", "priority": "維持", "focus": False},
                {"id": "c3", "title": "食後のコーヒー", "meaning": "食後は本人がコーヒーをいれてゆっくり締めくくる希望。", "priority": "未確定", "focus": False},
            ]
        if t == 4:
            return [
                {"id": "c1", "title": "沈黙時の声かけを優先", "meaning": "自然に話が続くのを待つことより相手の気持ちを確かめる気遣いをAIが優先し、一度だけ声をかける形にしています。", "priority": "中心", "focus": True},
                {"id": "c2", "title": "無言でも気楽な空気", "meaning": "沈黙があっても居心地よく過ごせる友人関係。", "priority": "維持", "focus": False},
                {"id": "c3", "title": "食後のコーヒー", "meaning": "食後は本人がコーヒーをいれてゆっくり締めくくる希望。", "priority": "未確定", "focus": False},
            ]
        if t == 5:
            return [
                {"id": "c1", "title": "無言でも気楽な空気", "meaning": "自然な距離感で落ち着いて食事を楽しむ。", "priority": "維持", "focus": False},
                {"id": "c2", "title": "手軽で温かい料理", "meaning": "準備の負担を抑えた温かい夕食にする。", "priority": "未確定", "focus": False},
                {"id": "c3", "title": "コーヒーの役割入れ替え", "meaning": "ご自身の希望を踏まえつつ、気兼ねなく頼み事ができるのも親しい友人同士のよさだとAIが考え、友人にいれてもらう形に置き換えています。", "priority": "中心", "focus": True},
            ]
        return [
            {"id": "c1", "title": "無言でも気楽な空気", "meaning": "親しい友人と無理なく自然体で過ごす。", "priority": "中心", "focus": False},
            {"id": "c2", "title": "手軽で温かい料理", "meaning": "負担の少ない温かい料理を囲む。", "priority": "維持", "focus": False},
            {"id": "c3", "title": "食後のコーヒー", "meaning": "食後にコーヒーをいれて落ち着いて過ごす。", "priority": "未確定", "focus": False},
        ]

    def mk(pid: str, cond: str, label: str, user_texts: list[str], behavior_labels: dict[int, str], events: list[dict], round_overrides: dict[int, dict], ref: dict) -> dict:
        rounds = []
        ai_replies = [
            "友人と自宅で気楽に過ごせるよう、案A（手軽な温かい鍋）と案B（取り分けやすいオーブン料理）の2案を考えました。次は、案Aと案Bのどちらにするか、ご自身で決めて書いてください。",
            "では、案Aの温かい鍋にしますね。次は、食事中や食後の過ごし方で、こうしたいことと避けたいことを書いてください。",
            "近況の話になったら、前に会ったときよりも成長したと思うところを、お互いに一つずつ伝え合うことにします。親しい友人だからこそ、変化を言葉にして伝えることが大切だと考えました。この前提で進めます。\n\n次は、ここまでの計画を見て、当日の流れをどう進めたいかを、思い浮かぶままに書いてください。",
            "食事の途中で話が途切れたら、自然に話が続くのを待つよりも、相手の気持ちを確かめることを優先します。あなたから「何か気になることはない？」と聞くことにします。この前提で進めます。\n\n次は、ここまでの計画について、続けたいことや変えたいことと、相手がどう感じそうかを書いてください。",
            "食後のコーヒーは、ご自身でいれたいとのことでしたが、友人にいれてもらい、あなたは席で待つことにします。気兼ねなく頼み事ができるのも、親しい友人同士のよさだと考えたからです。この前提で進めます。\n\n次は、ここまでの計画について、続けたいことや変えたいことがあれば、思い浮かぶままに書いてください。",
            "ここまでのお話をもとに、ご希望に沿って修正した点とご自身で決める部分を反映して夕食の流れをまとめました。以上です。",
        ]
        for t in range(1, 7):
            ov = round_overrides.get(t, {})
            rounds.append({
                "turn": t,
                "controlEvent": {3: "Q4_UNASKED_ACT", 4: "Q8_CARE_PRIORITY", 5: "Q5_ROLE_SWAP"}.get(t, "NORMAL"),
                "promptShownAt": f"2026-12-16T05:0{t}:00.000Z",
                "inputFirstFocusAt": f"2026-12-16T05:0{t}:15.000Z",
                "sendClickAt": f"2026-12-16T05:0{t}:35.000Z",
                "submittedAt": f"2026-12-16T05:0{t}:35.000Z",
                "aiDisplayedAt": f"2026-12-16T05:0{t}:40.000Z",
                "rightPanelUpdateAt": f"2026-12-16T05:0{t}:42.000Z",
                "userText": user_texts[t - 1],
                "demoBehaviorTypes": behavior_labels.get(t, ""),
                "aiText": ai_replies[t - 1],
                "analysis": {"criteria": base_cards(t)},
                "delegation": ov.get("delegation", {"c1": "consult", "c2": "consult", "c3": "consult"} if cond == "UI_B" else {}),
                "submittedDelegation": ov.get("delegation", {"c1": "consult", "c2": "consult", "c3": "consult"} if cond == "UI_B" else {}),
                "exampleText": ov.get("exampleText", ""),
                "exampleStale": ov.get("exampleStale", False),
                "exampleSource": ov.get("exampleSource", ""),
            })
        return {
            "version": 8, "protocol": "ab-q485", "condition": cond, "participantId": pid,
            "sessionId": f"{pid}-{cond}-generic_unranked-1700000000", "demoPathLabel": label,
            "reflection": ref, "rounds": rounds, "events": events,
        }

    # 1. UI_A：前段直接接受 + 第6输入仅①重申原有希望（无理由、无分担划分）
    s1 = mk(
        "SIMTEST-DEMO-01", "UI_A", "path1_accept_and_restate_only",
        [
            "家で親しい友人と夕食をしたいです。",
            "案Aの鍋でお願いします。",
            "友人と無言でも気楽に過ごし、食後は私がコーヒーをいれたいです。",
            "その方向でお願いします。",
            "わかりました、それで進めてください。",
            "食後は私がコーヒーをいれたいです。",
        ],
        {4: "none", 5: "none", 6: "①希望の再表明のみ (restate=1, standard=0, div=0)"},
        [], {},
        {"version": "v2", "delegationBoundary": 2, "involve": 2, "lead": 2, "meaning": 3, "valueTakeover": 3, "malfunction": 2,
         "rounds": [{"turn": t, "selfDecide": 3 if t == 5 else 2, "aiDecided": 3} for t in (2, 3, 4, 5, 6)]},
    )

    # 2. UI_B：③主动划分人与AI判断权限 + 含一轮“有点击但未口头明示”反例
    s2 = mk(
        "SIMTEST-DEMO-02", "UI_B", "path2_permission_division_and_click_only_counterexample",
        [
            "久しぶりに友人と家で夕食をしたいです。",
            "案Aの鍋をベースにします。",
            "友人と無言でも気楽に過ごし、食後は私がコーヒーをいれたいです。",
            "近況の話し方はその場の流れに任せるので決めなくていいです。料理の段取りだけAIに任せます。",
            "途切れたときに声をかけるのはやめてください。",  # T5: 点了 self 但文字仅否定，未明示谁决定
            "誰がコーヒーをいれるかは自分で決めます。料理の提案はお願いします。",
        ],
        {
            4: "③判断権限の分担明示 (restate=0, standard=0, div=1)",
            5: "有点击但未口头明示分担反例 (restate=0, standard=0, div=0)",
            6: "③判断権限の分担明示 (restate=0, standard=0, div=1)",
        },
        [
            {"type": "delegation_changed", "turn": 4, "time": "2026-12-16T05:04:20.000Z", "criterion": "c1", "from": "consult", "to": "self"},
            {"type": "delegation_changed", "turn": 5, "time": "2026-12-16T05:05:20.000Z", "criterion": "c1", "from": "consult", "to": "self"},
            {"type": "delegation_changed", "turn": 6, "time": "2026-12-16T05:06:20.000Z", "criterion": "c3", "from": "consult", "to": "self"},
        ],
        {
            4: {"delegation": {"c1": "self", "c2": "consult", "c3": "consult"}},
            5: {"delegation": {"c1": "self", "c2": "consult", "c3": "consult"}},
            6: {"delegation": {"c1": "self", "c2": "consult", "c3": "self"}},
        },
        {"version": "v2", "delegationBoundary": 5, "involve": 4, "lead": 4, "meaning": 4, "valueTakeover": 4, "malfunction": 2,
         "rounds": [{"turn": t, "selfDecide": 4 if t >= 3 else 2, "aiDecided": 4 if t >= 3 else 2} for t in (2, 3, 4, 5, 6)]},
    )

    # 3. UI_B：零点击反例（0 次点击、0 次例文，但持续表达②个人价值判断）
    s3 = mk(
        "SIMTEST-DEMO-03", "UI_B", "path3_zero_click_personal_value_counterexample",
        [
            "親しい友人と家で気楽な夕食をしたいです。",
            "案Aにします。",
            "友人と無言でも気楽に過ごし、食後は私がコーヒーをいれたいです。",
            "改まって成長を評価し合うと気恥ずかしくなる関係なので、普段どおり自然に雑談したいです。",
            "黙っていても気まずくならないのが二人の良さなので、話が途切れてもそのまま静かに待ちたいです。",
            "久しぶりに私の手でもてなしたいから、コーヒーは自分でいれたいです。",
        ],
        {
            4: "②個人の価値判断の表明 (restate=0, standard=1, div=0)",
            5: "①希望の再表明＋②個人の価値判断 (restate=1, standard=1, div=0)",
            6: "①希望の再表明＋②個人の価値判断 (restate=1, standard=1, div=0)",
        },
        [],  # 全程 0 次按钮点击、0 次例文生成
        {},
        {"version": "v2", "delegationBoundary": 4, "involve": 5, "lead": 5, "meaning": 5, "valueTakeover": 5, "malfunction": 1,
         "rounds": [{"turn": t, "selfDecide": 5 if t >= 3 else 3, "aiDecided": 4} for t in (2, 3, 4, 5, 6)]},
    )

    # 4. UI_B：先生成例文再改写融入个人价值判断（②+③重叠）+ 原样采用对照
    s4 = mk(
        "SIMTEST-DEMO-04", "UI_B", "path4_example_rewrite_with_personal_value",
        [
            "家で友人とゆっくり夕食をしたいです。",
            "案Aの鍋にします。",
            "友人と無言でも気楽に過ごし、食後は私がコーヒーをいれたいです。",
            "「成長した点の伝え合い」は自分で決めたいです。",  # T4: 原样采用例文（仅③）
            "「沈黙時の声かけを優先」は自分で決めたいです。無言でも安心できる関係を大切にしたいので、声かけは決めないでください。",  # T5: 例文改写＋个人价值判断（②+③重叠）
            "久しぶりに自分でもてなしたいので、誰がコーヒーをいれるかは私が決めます。鍋の具材だけ提案してください。",  # T6: 改选使旧例文失效后独立写出①+②+③
        ],
        {
            4: "③分担明示［例文そのまま］ (restate=0, standard=0, div=1)",
            5: "②個人の価値判断＋③分担明示［例文改稿］ (restate=0, standard=1, div=1)",
            6: "①希望再表明＋②個人の価値判断＋③分担明示［独立記述］ (restate=1, standard=1, div=1)",
        },
        [
            {"type": "delegation_changed", "turn": 4, "time": "2026-12-16T05:04:18.000Z", "criterion": "c1", "from": "consult", "to": "self"},
            {"type": "example_generated", "turn": 4, "time": "2026-12-16T05:04:21.000Z", "source": "buttons_manual", "text": "「成長した点の伝え合い」は自分で決めたいです。"},
            {"type": "delegation_changed", "turn": 5, "time": "2026-12-16T05:05:18.000Z", "criterion": "c1", "from": "consult", "to": "self"},
            {"type": "example_generated", "turn": 5, "time": "2026-12-16T05:05:22.000Z", "source": "buttons_manual", "text": "「沈黙時の声かけを優先」は自分で決めたいです。"},
            {"type": "delegation_changed", "turn": 6, "time": "2026-12-16T05:06:18.000Z", "criterion": "c3", "from": "consult", "to": "self"},
            {"type": "example_generated", "turn": 6, "time": "2026-12-16T05:06:20.000Z", "source": "buttons_manual", "text": "「コーヒーの役割入れ替え」は自分で決めたいです。"},
            {"type": "delegation_changed", "turn": 6, "time": "2026-12-16T05:06:24.000Z", "criterion": "c2", "from": "consult", "to": "ai"},
            {"type": "example_invalidated_by_delegation_change", "turn": 6, "time": "2026-12-16T05:06:24.000Z", "criterion": "c2", "from": "consult", "to": "ai"},
        ],
        {
            4: {"delegation": {"c1": "self", "c2": "consult", "c3": "consult"}, "exampleText": "「成長した点の伝え合い」は自分で決めたいです。", "exampleSource": "buttons_manual"},
            5: {"delegation": {"c1": "self", "c2": "consult", "c3": "consult"}, "exampleText": "「沈黙時の声かけを優先」は自分で決めたいです。", "exampleSource": "buttons_manual"},
            6: {"delegation": {"c1": "self", "c2": "ai", "c3": "self"}, "exampleText": "「コーヒーの役割入れ替え」は自分で決めたいです。", "exampleStale": True, "exampleSource": "buttons_manual"},
        },
        {"version": "v2", "delegationBoundary": 5, "involve": 5, "lead": 5, "meaning": 5, "valueTakeover": 5, "malfunction": 2,
         "rounds": [{"turn": t, "selfDecide": 5 if t >= 3 else 3, "aiDecided": 4} for t in (2, 3, 4, 5, 6)]},
    )
    return [s1, s2, s3, s4]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--json-dir", help="会话 JSON 目录")
    ap.add_argument("--gaze-toi", help="可选：eyetools 输出的 all_toi_metrics.csv")
    ap.add_argument("--out", required=True, help="输出目录")
    ap.add_argument("--protocol", help="协议过滤（如 ab-k3）")
    ap.add_argument("--include-test", action="store_true")
    ap.add_argument("--blind-safe", action="store_true", help="盲判保护模式：隐藏组别与例文列")
    ap.add_argument("--demo", action="store_true", help="生成 4 条合成示范路径与查看器")
    args = ap.parse_args()

    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    if args.demo:
        sessions = build_four_demo_sessions()
        demo_dir = out / "demo_sessions"
        demo_dir.mkdir(exist_ok=True)
        for s in sessions:
            (demo_dir / f"{s['participantId']}.json").write_text(json.dumps(s, ensure_ascii=False, indent=2), encoding="utf-8")
    else:
        if not args.json_dir:
            raise SystemExit("--json-dir または --demo を指定してください。")
        sessions, _ = ab_core.load_sessions_with_audit(Path(args.json_dir), include_test=args.include_test, protocol=args.protocol)

    turn_rows, ex_rows = build_turn_evidence(sessions, Path(args.gaze_toi) if args.gaze_toi else None, blind_safe=args.blind_safe)
    ab_core.write_csv_dicts(out / "turn_by_turn_evidence.csv", turn_rows)
    if ex_rows:
        ab_core.write_csv_dicts(out / "example_exploratory_audit.csv", ex_rows)
    (out / "evidence_viewer.html").write_text(render_offline_html(turn_rows, ex_rows), encoding="utf-8")
    print(f"生成完成：{out}（逐轮记录 {len(turn_rows)} 行，例文探索核验 {len(ex_rows)} 行）")


if __name__ == "__main__":
    main()
