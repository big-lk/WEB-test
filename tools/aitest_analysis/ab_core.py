"""AB 实验核心数据清洗、H1/H2/H3 严格校验与统计模块（零第三方依赖）。

提供给 analyze.py 与离线测试复用，确保无论运行环境是否安装 pandas/scipy，
H1（盲判严格校验）、H2（v1/v2 问卷往返）、H3（眼动同步/动态矩形/唯一窗口校验）、
事件隔离（T99/无发送/无时间/练习/发送后/跨组同号）与 Welch t / Holm 校正逻辑完全一致。
"""
from __future__ import annotations

import csv
import json
import math
import random
from pathlib import Path
from typing import Any

TEST_PREFIXES = ("SIMTEST", "PREVIEW", "TEST")
PANEL_AOI = "panel_text"
DIVISION_TURNS = (2, 3, 4, 5, 6)
EYE_TURNS = (4, 5)
VALID_TURNS = {1, 2, 3, 4, 5, 6}
V2_OVERALL_KEYS = ("involve", "correctable", "lead", "meaning", "continueUse", "irritation", "imposed", "valueTakeover", "malfunction")
V2_TURN_KEYS = ("reflected", "misread", "aiDecided", "selfDecide", "needRevision")
V1_TURN_KEYS = ("reflected", "partialUptake", "proxyPriority", "easyNext", "needRevision")
# 12/18 AB31：26 問の題本（q485-26）。第2〜5回は 4 問、第6回は reflected の 1 問、全体は H2 を含む 9 問。
# 新しい 2 問（intentGap・restateNeed）は旧キー（misread・needRevision）に流用しない。
BOOK_26 = "q485-26"
V26_TURN_KEYS = ("intentGap", "aiDecided", "selfDecide", "restateNeed")
V26_TURN_TURNS = (2, 3, 4, 5)
V26_FINAL_KEYS = ("reflected",)
V26_OVERALL_KEYS = ("delegationBoundary", "involve", "lead", "meaning", "understanding", "noticeGap", "nextInput", "valueTakeover", "malfunction")
STRAIGHTLINE_MIN_TURN = 10   # 逐回の数値がこの数以上あり、すべて同じ値のとき印を付ける（除外はしない）
STRAIGHTLINE_MIN_OVERALL = 6


def reflection_book(ref: dict | None) -> str:
    """振り返りの題本を返す：q485-26／v2-38（c1〜c5）／v1／空（未回答）。旧版は旧の項目表で読む。"""
    ref = ref or {}
    if not ref:
        return ""
    if ref.get("itemBook") == BOOK_26 or any("intentGap" in (r or {}) or "restateNeed" in (r or {}) for r in ref.get("rounds", [])):
        return BOOK_26
    if ref.get("version") == "v2":
        return "v2-38"
    if ref.get("version") == "v1":
        return "v1"
    return str(ref.get("version") or "")


def reflection_items_of(book: str) -> tuple[list[tuple[int, str]], list[str]]:
    """題本ごとの（回, 項目）の並びと全体項目。同値チェックと読み戻しに使う。"""
    if book == BOOK_26:
        turn = [(t, k) for t in V26_TURN_TURNS for k in V26_TURN_KEYS] + [(6, k) for k in V26_FINAL_KEYS]
        return turn, list(V26_OVERALL_KEYS)
    if book == "v1":
        return [(t, k) for t in (2, 3, 4, 5, 6) for k in V1_TURN_KEYS], ["understanding", "noticeGap", "nextInput", "delegationBoundary"]
    return ([(t, k) for t in (2, 3, 4, 5, 6) for k in V2_TURN_KEYS],
            ["understanding", "noticeGap", "nextInput", "delegationBoundary", *V2_OVERALL_KEYS])


def _is_nan(v: Any) -> bool:
    return v is None or (isinstance(v, float) and math.isnan(v))


def _to_float_or_none(v: Any) -> float | None:
    if v is None:
        return None
    if isinstance(v, bool):
        return None
    if isinstance(v, (int, float)):
        return None if math.isnan(float(v)) else float(v)
    s = str(v).strip()
    if not s or s.lower() in {"nan", "none", "null", "na"}:
        return None
    try:
        val = float(s)
        return None if math.isnan(val) else val
    except ValueError:
        return None


def _to_strict_bool(v: Any) -> bool | None:
    if isinstance(v, bool):
        return v
    if v is None:
        return None
    s = str(v).strip().lower()
    if s in {"true", "1", "yes"}:
        return True
    if s in {"false", "0", "no"}:
        return False
    return None


def _to_strict_binary_code(v: Any) -> int | None:
    """盲判最终码仅允许严格 0 或 1；空值、2、-1、小数、字符串均返回 None。"""
    if v is None or isinstance(v, bool):
        return None
    s = str(v).strip()
    if not s or s.lower() in {"nan", "none", "null", "na"}:
        return None
    try:
        f = float(s)
    except ValueError:
        return None
    if math.isnan(f) or f not in (0.0, 1.0):
        return None
    return int(f)


# ------------------------------------------------------------------ 会话加载与隔离
def load_sessions_with_audit(
    json_dir: Path,
    include_test: bool = False,
    protocol: str | None = None,
) -> tuple[list[dict], list[dict]]:
    """读取会话 JSON，过滤测试编号与非目标协议，检测重复 ID 与跨组同号冲突。

    跨组同号（同一 participantId 同时出现在 UI_A 和 UI_B）绝不静默并入，一律隔离并记入 audit_issues。
    """
    audit: list[dict] = []
    by_pid: dict[str, list[dict]] = {}
    no_pid: list[dict] = []
    for path in sorted(Path(json_dir).glob("*.json")):
        s = json.loads(path.read_text(encoding="utf-8"))
        pid = str(s.get("participantId", "")).strip()
        sid = str(s.get("sessionId", "")).strip()
        if not include_test and (pid.upper().startswith(TEST_PREFIXES) or sid.upper().startswith(TEST_PREFIXES)):
            audit.append({"file": path.name, "participant_id": pid, "issue": "excluded_test_prefix"})
            continue
        if protocol and str(s.get("protocol") or "") != protocol:
            audit.append({"file": path.name, "participant_id": pid, "issue": f"excluded_protocol:{s.get('protocol') or 'none'}"})
            continue
        s["_file"] = path.name
        if pid:
            by_pid.setdefault(pid.upper(), []).append(s)
        else:
            no_pid.append(s)

    kept: list[dict] = []
    for pid_upper, items in by_pid.items():
        conds = {str(x.get("condition") or "") for x in items}
        if len(conds) > 1:
            audit.append({
                "participant_id": pid_upper,
                "files": [x["_file"] for x in items],
                "conditions": sorted(conds),
                "issue": "cross_group_duplicate_id_isolated",
            })
            continue
        if len(items) > 1:
            items_sorted = sorted(
                items,
                key=lambda x: (sum(1 for r in x.get("rounds", []) if r.get("aiText")), str(x.get("createdAt") or "")),
            )
            chosen = items_sorted[-1]
            audit.append({
                "participant_id": pid_upper,
                "chosen": chosen["_file"],
                "dropped": [x["_file"] for x in items_sorted[:-1]],
                "issue": "same_group_duplicate_id_deduped",
            })
            kept.append(chosen)
        else:
            kept.append(items[0])
    return kept + no_pid, audit


def round_of(s: dict, turn: int) -> dict:
    return next((r for r in s.get("rounds", []) if r.get("turn") == turn), {})


def reflection_item(s: dict, turn: int, key: str):
    for r in (s.get("reflection") or {}).get("rounds", []):
        if r.get("turn") == turn:
            return r.get(key)
    return None


# ------------------------------------------------------------------ 事件严格计数与隔离
def count_button_events_detailed(s: dict) -> dict[str, Any]:
    """严格区分有效操作与隔离事件（练习、T99/未提交轮、无时间戳、发送后、重复导出）。

    UI_A 返回主指标 None（不适用），与 UI_B 的 0 次操作严格分开。
    """
    cond = str(s.get("condition") or "")
    submitted_at: dict[int, str] = {}
    for r in s.get("rounds", []):
        t = r.get("turn")
        sub = str(r.get("sendClickAt") or r.get("submittedAt") or "").strip()
        if isinstance(t, int) and t in VALID_TURNS and sub:
            submitted_at[t] = sub

    changes = 0
    same_clicks = 0
    examples = 0
    export_count = 0
    isolated: dict[str, int] = {
        "practice": 0,
        "unmatched_turn": 0,
        "missing_ts": 0,
        "after_submit": 0,
        "ui_a_unexpected": 0,
    }

    for e in s.get("events", []):
        etype = e.get("type")
        if etype in ("export_json", "export_csv"):
            export_count += 1
            continue
        if etype not in ("delegation_changed", "delegation_clicked_same", "example_generated",
                         "practice_delegation_changed", "practice_example"):
            continue
        if e.get("phase") == "practice" or e.get("turn") == 0 or str(etype).startswith("practice_"):
            isolated["practice"] += 1
            continue
        if cond != "UI_B":
            isolated["ui_a_unexpected"] += 1
            continue
        turn = e.get("turn")
        if not isinstance(turn, int) or turn not in submitted_at:
            isolated["unmatched_turn"] += 1
            continue
        ev_time = str(e.get("delegationChangeAt") or e.get("delegationClickAt") or e.get("at") or e.get("time") or "").strip()
        if not ev_time:
            isolated["missing_ts"] += 1
            continue
        if ev_time > submitted_at[turn]:
            isolated["after_submit"] += 1
            continue
        if etype == "delegation_changed":
            if e.get("from") != e.get("to"):
                changes += 1
            else:
                same_clicks += 1
        elif etype == "delegation_clicked_same":
            same_clicks += 1
        elif etype == "example_generated":
            examples += 1

    iso_total = sum(isolated.values())
    if cond != "UI_B":
        return {
            "button_changes": None,
            "button_touches": None,
            "button_same_clicks": None,
            "examples_generated": None,
            "export_count": export_count,
            "isolated_events_count": iso_total,
            "isolated_events_detail": json.dumps({k: v for k, v in isolated.items() if v}, ensure_ascii=False) if iso_total else "",
        }
    return {
        "button_changes": float(changes),
        "button_touches": float(changes + same_clicks),
        "button_same_clicks": float(same_clicks),
        "examples_generated": float(examples),
        "export_count": export_count,
        "isolated_events_count": iso_total,
        "isolated_events_detail": json.dumps({k: v for k, v in isolated.items() if v}, ensure_ascii=False) if iso_total else "",
    }


def build_participant_rows(sessions: list[dict]) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for s in sessions:
        ref = s.get("reflection") or {}
        meta = s.get("entryMeta") or {}
        r3, r4 = round_of(s, 3), round_of(s, 4)
        backend_fp = next((str((r.get("aiMeta") or {}).get("protocolBuild") or "") for r in s.get("rounds", []) if (r.get("aiMeta") or {}).get("protocolBuild")), "")
        ev_stats = count_button_events_detailed(s)
        row: dict[str, Any] = {
            "participant_id": s.get("participantId", ""),
            "condition": s.get("condition", ""),
            "protocol": s.get("protocol", ""),
            "frontend_version": s.get("frontendVersion", ""),
            "backend_fingerprint": backend_fp,
            "stimulus_version": meta.get("stimulusVersion", ""),
            "closing_version": meta.get("closingVersion", ""),
            "reflection_version": ref.get("version"),
            "reflection_item_book": reflection_book(ref),
            # c9（Codex 09:53）：同じ v2 でも文の版が違う／後端の版が途中で変わった／第3〜5回の刺激の成立を、行に残す
            "reflection_item_text_version": ref.get("itemTextVersion") or "",
            "backend_fingerprints": "|".join(sorted({str((r.get("aiMeta") or {}).get("protocolBuild") or "") for r in s.get("rounds", []) if (r.get("aiMeta") or {}).get("protocolBuild")})),
            "stim_codes_t3_t5": "|".join(str((((round_of(s, t) or {}).get("aiMeta") or {}).get("arc6") or {}).get("stimCode") or "") for t in (3, 4, 5)),
            "t5_unformed_reason": str(((((round_of(s, 5) or {}).get("aiMeta") or {}).get("arc6") or {}).get("q485") or {}).get("stimulusUnformedReason") or ""),
            "scenario": (s.get("pretaskAnchor") or {}).get("scenarioId", ""),
            "experiment_variant": s.get("experimentVariant", "standard"),
            "completed_turns": sum(1 for r in s.get("rounds", []) if r.get("aiText")),
            "noticeGap": ref.get("noticeGap"),
            "noticeGap_status": ("not_viewed_na" if ref.get("noticeGap") == "NA" else ("scored" if _to_float_or_none(ref.get("noticeGap")) is not None else "missing")),
            "understanding": ref.get("understanding"),
            "understanding_status": ("not_viewed_na" if ref.get("understanding") == "NA" else ("scored" if _to_float_or_none(ref.get("understanding")) is not None else "missing")),
            "nextInput": ref.get("nextInput"),
            "nextInput_status": ("not_viewed_na" if ref.get("nextInput") == "NA" else ("scored" if _to_float_or_none(ref.get("nextInput")) is not None else "missing")),
            "delegationBoundary": ref.get("delegationBoundary"),
            "t3_partialUptake": reflection_item(s, 3, "partialUptake"),
            "t4_proxyPriority": reflection_item(s, 4, "proxyPriority"),
            "button_changes": ev_stats["button_changes"],
            "button_touches": ev_stats["button_touches"],
            "button_same_clicks": ev_stats["button_same_clicks"],
            "examples_generated": ev_stats["examples_generated"],
            "export_count": ev_stats["export_count"],
            "isolated_events_count": ev_stats["isolated_events_count"],
            "isolated_events_detail": ev_stats["isolated_events_detail"],
            "analysis_fallbacks": sum(1 for r in s.get("rounds", []) if (r.get("aiMeta") or {}).get("validationStatus") == "analysis_fallback"),
            "e1_target_button": ((r3.get("aiMeta") or {}).get("eventTarget") or {}).get("buttonState"),
            "e2_target_button": ((r4.get("aiMeta") or {}).get("eventTarget") or {}).get("buttonState"),
            # 12/14 使用者：前の 6 問の入力を打字の力の大まかな目安（共変量）にする。typing-v1 より前の記録は空欄
            "pre6_chars": (s.get("interviewTyping") or {}).get("totalChars"),
            "pre6_active_s": round(((s.get("interviewTyping") or {}).get("totalActiveMs") or 0) / 1000, 1) if s.get("interviewTyping") else None,
            "pre6_chars_per_min": (s.get("interviewTyping") or {}).get("charsPerMin"),
            "pre6_deletes": sum(r.get("deletes", 0) for r in (s.get("interviewTyping") or {}).get("rows", [])) if s.get("interviewTyping") else None,
        }
        for k in V2_OVERALL_KEYS:
            row[k] = ref.get(k)
        for t in (2, 3, 4, 5, 6):
            for k in V2_TURN_KEYS:
                row[f"t{t}_{k}"] = reflection_item(s, t, k)
        # AB31：26 問の題本の新しい 2 問（第2〜5回）。旧の題本では空欄
        for t in V26_TURN_TURNS:
            for k in ("intentGap", "restateNeed"):
                row[f"t{t}_{k}"] = reflection_item(s, t, k)
        book = row["reflection_item_book"]
        # H2：最終値を delegationBoundary に置く。第1画面を最初に通ったときの値と、変えたかも残す（主分析の取り方は孔が採集前に決める）
        row["delegationBoundary_first"] = ref.get("delegationBoundaryFirst") if book == BOOK_26 else None
        row["delegationBoundary_changed"] = ref.get("delegationBoundaryChanged") if book == BOOK_26 else None
        row["refl_answered"] = ref.get("answeredCount")
        row["refl_na_count"] = ref.get("naCount")
        # 12/17 c22（TEST-1217B：各回の 25 問がすべて 3、全体の 13 問がすべて 4）：同じ値の並べ打ちを記録する（除外はしない。感度分析用）
        # AB31：題本ごとの項目で数える（26 問の題本は逐回 17、全体 9。NA は数値に入れない）
        if book == BOOK_26:
            turn_items, overall_items = reflection_items_of(book)
        else:   # 旧の題本は従来どおりの数え方（結果を変えない）
            turn_items, overall_items = [(t, k) for t in (2, 3, 4, 5, 6) for k in V2_TURN_KEYS], list(V2_OVERALL_KEYS)
        _tv = [_to_float_or_none(reflection_item(s, t, k)) for t, k in turn_items]
        _ov = [_to_float_or_none(ref.get(k)) for k in overall_items]
        _tv = [v for v in _tv if v is not None]; _ov = [v for v in _ov if v is not None]
        row["refl_turn_n"] = len(_tv)
        row["refl_overall_n"] = len(_ov)
        row["refl_turn_distinct"] = len(set(_tv)) if _tv else None
        row["refl_overall_distinct"] = len(set(_ov)) if _ov else None
        row["refl_straightline"] = bool((len(_tv) >= STRAIGHTLINE_MIN_TURN and len(set(_tv)) == 1) or (len(_ov) >= STRAIGHTLINE_MIN_OVERALL and len(set(_ov)) == 1)) if (_tv or _ov) else None
        rows.append(row)
    return rows


def reflection_long_rows(sessions: list[dict]) -> list[dict[str, Any]]:
    """振り返りの各回の項目を縦長に並べる。第t回の評定は第t+1回の入力と対応（第6回は次の入力なし）。
    NA は value 空・status=not_viewed_na、未回答は status=missing、題本に無い項目は出さない。"""
    out: list[dict[str, Any]] = []
    for s in sessions:
        ref = s.get("reflection") or {}
        book = reflection_book(ref)
        if not book:
            continue
        turn_items, overall_items = reflection_items_of(book)
        if book != BOOK_26:   # 旧の題本は記録にある回だけ
            present = {r.get("turn") for r in ref.get("rounds", [])}
            turn_items = [(t, k) for t, k in turn_items if t in present]
        texts = ref.get("itemTexts") or {}
        nos = {(it.get("turn"), it.get("key")): it.get("no") for it in ref.get("items") or []}
        for t, k in turn_items:
            v = reflection_item(s, t, k)
            out.append({"participant_id": s.get("participantId", ""), "condition": s.get("condition", ""), "item_book": book,
                        "item_text_version": ref.get("itemTextVersion") or "", "item_no": nos.get((t, k), ""), "scope": "turn",
                        "turn": t, "key": k, "value": v if v != "NA" else "", "status": "not_viewed_na" if v == "NA" else ("scored" if _to_float_or_none(v) is not None else "missing"),
                        "next_input_turn": t + 1 if t < 6 else "", "text": texts.get(k, "")})
        for k in overall_items:
            v = ref.get(k)
            out.append({"participant_id": s.get("participantId", ""), "condition": s.get("condition", ""), "item_book": book,
                        "item_text_version": ref.get("itemTextVersion") or "", "item_no": nos.get((None, k), ""), "scope": "overall",
                        "turn": "", "key": k, "value": v if v != "NA" else "", "status": "not_viewed_na" if v == "NA" else ("scored" if _to_float_or_none(v) is not None else "missing"),
                        "next_input_turn": "", "text": texts.get(k, "")})
    return out


# ------------------------------------------------------------------ H1 严格盲判校验
def score_division_strict(
    participant_ids: list[str],
    div_rows: list[dict[str, Any]],
    key_rows: list[dict[str, Any]],
) -> tuple[dict[str, dict[str, Any]], dict[str, Any]]:
    """严格盲判计分：
    - 盲判 ID 与密钥必须一一对应，重复 ID 拒绝相关样本；
    - 每人必须恰好覆盖 T2–T6 各一次（重复 T5 缺 T6、缺行、错人均拒绝）；
    - div_final 必须严格属于 {0, 1}（非法 2、空码均拒绝）；
    - 保留双评一致性与裁决统计。
    """
    valid_pids = set(participant_ids)
    # 1) 检查 ID 唯一性
    key_by_id: dict[str, dict[str, Any]] = {}
    dup_key_ids: set[str] = set()
    for r in key_rows:
        rid = str(r.get("id", "")).strip()
        if not rid:
            continue
        if rid in key_by_id:
            dup_key_ids.add(rid)
        key_by_id[rid] = r

    div_by_id: dict[str, dict[str, Any]] = {}
    dup_div_ids: set[str] = set()
    for r in div_rows:
        rid = str(r.get("id", "")).strip()
        if not rid:
            continue
        if rid in div_by_id:
            dup_div_ids.add(rid)
        div_by_id[rid] = r

    # 2) 双评一致率与裁决统计
    n_both = 0
    n_agree = 0
    n_adjudicated = 0
    for r in div_rows:
        c1 = _to_strict_binary_code(r.get("div_coder1"))
        c2 = _to_strict_binary_code(r.get("div_coder2"))
        fin = _to_strict_binary_code(r.get("div_final"))
        if c1 is not None and c2 is not None:
            n_both += 1
            if c1 == c2:
                n_agree += 1
            elif fin is not None:
                n_adjudicated += 1
    agree_info = {
        "n_both": n_both,
        "agreement": (n_agree / n_both) if n_both else float("nan"),
        "n_disagree": n_both - n_agree,
        "n_adjudicated": n_adjudicated,
        "orphan_div_ids": sorted(set(div_by_id) - set(key_by_id)),
        "missing_div_ids": sorted(set(key_by_id) - set(div_by_id)),
        "dup_key_ids": sorted(dup_key_ids),
        "dup_div_ids": sorted(dup_div_ids),
    }

    # 2b) 補助の2行動（②本人の基準と選択 standard_* / ①希望の再表明 restate_*）の双評一致率（列がある場合のみ）
    for prefix in ("standard", "restate"):
        nb, na = 0, 0
        for r in div_rows:
            c1 = _to_strict_binary_code(r.get(f"{prefix}_coder1"))
            c2 = _to_strict_binary_code(r.get(f"{prefix}_coder2"))
            if c1 is not None and c2 is not None:
                nb += 1
                if c1 == c2:
                    na += 1
        agree_info[f"{prefix}_n_both"] = nb
        agree_info[f"{prefix}_agreement"] = (na / nb) if nb else float("nan")

    has_standard_col = bool(div_rows) and any("standard_final" in r for r in div_rows)
    has_restate_col = bool(div_rows) and any("restate_final" in r for r in div_rows)

    def _score_optional_dim(krows_pid: list[dict[str, Any]], col_name: str, turn_set_ok: bool) -> float | None:
        if not turn_set_ok:
            return None
        vals: list[int] = []
        for kr in krows_pid:
            dr = div_by_id.get(str(kr.get("id", "")).strip())
            if dr is None:
                return None
            raw_v = dr.get(col_name)
            if raw_v is None or str(raw_v).strip() == "" or str(raw_v).strip().lower() in {"nan", "none", "null"}:
                return None
            c = _to_strict_binary_code(raw_v)
            if c is None:
                return None
            vals.append(c)
        return float(sum(vals)) if len(vals) == len(DIVISION_TURNS) else None

    # c14（孔 12/17 14:21）：例文の逐語文を除いた版（variant=wo_example）は主の計数に入れず、感度分析だけに使う
    wo_rows = [r for r in key_rows if str(r.get("variant", "") or "main").strip() == "wo_example"]
    key_rows = [r for r in key_rows if str(r.get("variant", "") or "main").strip() in ("", "main")]
    # 3) 按 participant_id 分组密钥行
    keys_per_pid: dict[str, list[dict[str, Any]]] = {pid: [] for pid in participant_ids}
    unknown_pids: set[str] = set()
    for r in key_rows:
        pid = str(r.get("participant_id", "")).strip()
        if pid in keys_per_pid:
            keys_per_pid[pid].append(r)
        elif pid:
            unknown_pids.add(pid)
    agree_info["unknown_key_pids"] = sorted(unknown_pids)

    out: dict[str, dict[str, Any]] = {}
    expected_turns = list(DIVISION_TURNS)
    for pid in participant_ids:
        krows = keys_per_pid.get(pid, [])
        reasons: list[str] = []
        if not krows:
            out[pid] = {
                "division_statements": None,
                "division_coded_turns": 0,
                "division_missing_turns": len(expected_turns),
                "division_exclusion_reason": "missing_participant_in_key",
                "personal_standard_statements": None,
                "restate_wish_statements": None,
                "pure_restate_only_statements": None,
            }
            continue
        turns: list[int] = []
        valid_codes: list[int] = []
        invalid_codes = 0
        missing_codes = 0
        dup_id_hit = False
        missing_div_row = False
        for kr in krows:
            rid = str(kr.get("id", "")).strip()
            if rid in dup_key_ids or rid in dup_div_ids:
                dup_id_hit = True
            t_raw = _to_float_or_none(kr.get("turn"))
            turns.append(int(t_raw) if t_raw is not None else -1)
            dr = div_by_id.get(rid)
            if dr is None:
                missing_div_row = True
                missing_codes += 1
                continue
            raw_val = dr.get("div_final")
            if raw_val is None or str(raw_val).strip() == "" or str(raw_val).strip().lower() in {"nan", "none", "null"}:
                missing_codes += 1
                continue
            code = _to_strict_binary_code(raw_val)
            if code is None:
                invalid_codes += 1
            else:
                valid_codes.append(code)

        if dup_id_hit:
            reasons.append("duplicate_id")
        if missing_div_row:
            reasons.append("missing_division_row")
        if sorted(turns) != expected_turns:
            reasons.append("invalid_turn_set")
        if invalid_codes > 0:
            reasons.append("invalid_code_not_0_1")
        if missing_codes > 0:
            reasons.append("missing_code")

        turn_set_valid = (not dup_id_hit) and (not missing_div_row) and (sorted(turns) == expected_turns)
        std_sum = _score_optional_dim(krows, "standard_final", turn_set_valid) if has_standard_col else None
        rst_sum = _score_optional_dim(krows, "restate_final", turn_set_valid) if has_restate_col else None
        pure_restate: float | None = None
        if not reasons and std_sum is not None and rst_sum is not None:
            pr = 0
            for kr in krows:
                dr = div_by_id[str(kr.get("id", "")).strip()]
                d_c = _to_strict_binary_code(dr.get("div_final"))
                s_c = _to_strict_binary_code(dr.get("standard_final"))
                r_c = _to_strict_binary_code(dr.get("restate_final"))
                if r_c == 1 and s_c == 0 and d_c == 0:
                    pr += 1
            pure_restate = float(pr)

        if reasons:
            out[pid] = {
                "division_statements": None,
                "division_coded_turns": len(valid_codes),
                "division_missing_turns": len(expected_turns) - len(valid_codes),
                "division_exclusion_reason": ";".join(reasons),
                "personal_standard_statements": std_sum,
                "restate_wish_statements": rst_sum,
                "pure_restate_only_statements": None,
            }
        else:
            # 感度分析：逐語の例文を含む回は、その文を除いた版の判定（何も残らなければ 0）に置き換える。同じ人・同じ五回の機会のまま
            sens = None
            sens_reason = ""
            wo_by_turn = {}
            for wr in wo_rows:
                if str(wr.get("participant_id", "")).strip() == pid:
                    t_w = _to_float_or_none(wr.get("turn"))
                    if t_w is not None:
                        wo_by_turn[int(t_w)] = wr
            tot = 0
            for kr in krows:
                t_k = int(_to_float_or_none(kr.get("turn")))
                main_c = _to_strict_binary_code(div_by_id[str(kr.get("id", "")).strip()].get("div_final"))
                wr = wo_by_turn.get(t_k)
                if wr is None:
                    tot += int(main_c or 0)
                    continue
                auto = str(wr.get("auto_div_final", "") or "").strip()
                if auto != "":
                    tot += int(_to_strict_binary_code(auto) or 0)
                    continue
                wd = div_by_id.get(str(wr.get("id", "")).strip())
                wc = _to_strict_binary_code((wd or {}).get("div_final"))
                if wc is None:
                    sens_reason = "missing_wo_example_code"
                    break
                tot += int(wc)
            if not sens_reason:
                sens = float(tot)
            out[pid] = {
                "division_statements_wo_verbatim_example": sens,
                "division_verbatim_example_turns": len(wo_by_turn),
                "division_sensitivity_reason": sens_reason,
                "division_statements": float(sum(valid_codes)),
                "division_coded_turns": len(valid_codes),
                "division_missing_turns": 0,
                "division_exclusion_reason": "",
                "personal_standard_statements": std_sum,
                "restate_wish_statements": rst_sum,
                "pure_restate_only_statements": pure_restate,
            }
    return out, agree_info


# ------------------------------------------------------------------ H3 严格眼动窗口校验
def aggregate_gaze_strict(
    participant_ids: list[str],
    toi_rows: list[dict[str, Any]],
    min_tracking: float = 0.7,
) -> dict[str, dict[str, Any]]:
    """严格 H3 聚合：
    - 必须存在 sync_ok==True、aoi_is_dynamic==True、tracking_ratio>=min_tracking；
    - 若存在 has_layout_before_toi / has_valid_rects / toi_valid 列，均须为 True；
    - 严禁重复 T4 冒充两窗；
    - 分别输出 T4、T5、唯一有效窗口数 n_valid_reading_t45、双窗完整均值 panel_text_visits_t45、
      单窗描述 panel_text_visits_t45_single_window_desc、缺失原因 h3_missing_reason；
    - composing 窗口独立输出。
    """
    has_sync_col = bool(toi_rows) and any("sync_ok" in r for r in toi_rows)
    has_dyn_col = bool(toi_rows) and any("aoi_is_dynamic" in r for r in toi_rows)

    def _check_row(r: dict[str, Any]) -> tuple[bool, str]:
        if not has_sync_col:
            return False, "missing_sync_ok_column"
        if _to_strict_bool(r.get("sync_ok")) is not True:
            return False, "sync_failed"
        if not has_dyn_col:
            return False, "missing_aoi_is_dynamic_column"
        if _to_strict_bool(r.get("aoi_is_dynamic")) is not True:
            return False, "missing_dynamic_aoi"
        if "has_layout_before_toi" in r and _to_strict_bool(r.get("has_layout_before_toi")) is not True:
            return False, "no_layout_before_toi"
        if "has_valid_rects" in r and _to_strict_bool(r.get("has_valid_rects")) is not True:
            return False, "empty_rects"
        if "toi_valid" in r and _to_strict_bool(r.get("toi_valid")) is not True:
            return False, str(r.get("toi_invalid_reason") or "toi_invalid")
        tr = _to_float_or_none(r.get("tracking_ratio"))
        if tr is None or tr < min_tracking:
            return False, "low_tracking"
        pv = _to_float_or_none(r.get("panel_visits"))
        if pv is None:
            return False, "missing_panel_visits"
        return True, ""

    by_pid: dict[str, list[dict[str, Any]]] = {pid: [] for pid in participant_ids}
    for r in toi_rows:
        pid = str(r.get("participant") or r.get("participant_id") or "").strip()
        if pid in by_pid:
            by_pid[pid].append(r)

    out: dict[str, dict[str, Any]] = {}
    for pid in participant_ids:
        rows = by_pid.get(pid, [])
        reading_by_turn: dict[int, list[dict[str, Any]]] = {4: [], 5: []}
        comp_by_turn: dict[int, list[dict[str, Any]]] = {4: [], 5: []}
        for r in rows:
            t_val = _to_float_or_none(r.get("turn"))
            if t_val is None or int(t_val) not in (4, 5):
                continue
            t = int(t_val)
            kind = str(r.get("toi") or "").strip()
            if kind == "reading":
                reading_by_turn[t].append(r)
            elif kind == "composing":
                comp_by_turn[t].append(r)

        valid_turns: dict[int, dict[str, Any]] = {}
        reasons: list[str] = []
        for t in (4, 5):
            bucket = reading_by_turn[t]
            if len(bucket) == 0:
                reasons.append(f"t{t}:missing_window")
            elif len(bucket) > 1:
                reasons.append(f"t{t}:duplicate_turn_row")
            else:
                ok, reason = _check_row(bucket[0])
                if ok:
                    valid_turns[t] = bucket[0]
                else:
                    reasons.append(f"t{t}:{reason}")

        t4_pv = _to_float_or_none(valid_turns[4].get("panel_visits")) if 4 in valid_turns else None
        t5_pv = _to_float_or_none(valid_turns[5].get("panel_visits")) if 5 in valid_turns else None
        n_valid = len(valid_turns)

        if n_valid == 2:
            h3_mean = (t4_pv + t5_pv) / 2.0  # type: ignore[operator]
            single_desc = None
            h3_reason = ""
            bv_vals = [x for x in (_to_float_or_none(valid_turns[4].get("button_visits")), _to_float_or_none(valid_turns[5].get("button_visits"))) if x is not None]
            tr_vals = [x for x in (_to_float_or_none(valid_turns[4].get("ans_panel_transitions")), _to_float_or_none(valid_turns[5].get("ans_panel_transitions"))) if x is not None]
            btn_mean = (sum(bv_vals) / len(bv_vals)) if bv_vals else None
            trans_mean = (sum(tr_vals) / len(tr_vals)) if tr_vals else None
        elif n_valid == 1:
            h3_mean = None
            single_desc = t4_pv if 4 in valid_turns else t5_pv
            h3_reason = "single_window_only(" + ";".join(reasons) + ")"
            btn_mean = None
            trans_mean = None
        else:
            h3_mean = None
            single_desc = None
            h3_reason = ";".join(reasons) if reasons else "no_gaze_rows"
            btn_mean = None
            trans_mean = None

        # composing 独立聚合（同样拒绝重复轮次）
        comp_valid: dict[int, float] = {}
        for t in (4, 5):
            cb = comp_by_turn[t]
            if len(cb) == 1:
                ok, _ = _check_row(cb[0])
                if ok:
                    pv = _to_float_or_none(cb[0].get("panel_visits"))
                    if pv is not None:
                        comp_valid[t] = pv
        comp_mean = (sum(comp_valid.values()) / len(comp_valid)) if len(comp_valid) == 2 else None

        out[pid] = {
            "panel_text_visits_t4": t4_pv,
            "panel_text_visits_t5": t5_pv,
            "n_valid_reading_t45": n_valid,
            "panel_text_visits_t45": h3_mean,
            "panel_text_visits_t45_single_window_desc": single_desc,
            "h3_missing_reason": h3_reason,
            "button_visits_t45": btn_mean,
            "ans_panel_transitions_t45": trans_mean,
            "composing_panel_visits_t4": comp_valid.get(4),
            "composing_panel_visits_t5": comp_valid.get(5),
            "n_valid_composing_t45": len(comp_valid),
            "composing_panel_visits_t45": comp_mean,
        }
    return out


# ------------------------------------------------------------------ 纯标准库精确 Welch t / Holm 校正
def _betacf(a: float, b: float, x: float) -> float:
    max_iter = 200
    eps = 3.0e-12
    fpmin = 1.0e-30
    qab, qap, qam = a + b, a + 1.0, a - 1.0
    c = 1.0
    d = 1.0 - qab * x / qap
    if abs(d) < fpmin:
        d = fpmin
    d = 1.0 / d
    h = d
    for m in range(1, max_iter + 1):
        m2 = 2 * m
        aa = m * (b - m) * x / ((qam + m2) * (a + m2))
        d = 1.0 + aa * d
        if abs(d) < fpmin:
            d = fpmin
        c = 1.0 + aa / c
        if abs(c) < fpmin:
            c = fpmin
        d = 1.0 / d
        h *= d * c
        aa = -(a + m) * (qab + m) * x / ((a + m2) * (qap + m2))
        d = 1.0 + aa * d
        if abs(d) < fpmin:
            d = fpmin
        c = 1.0 + aa / c
        if abs(c) < fpmin:
            c = fpmin
        d = 1.0 / d
        delta = d * c
        h *= delta
        if abs(delta - 1.0) < eps:
            break
    return h


def _betainc(a: float, b: float, x: float) -> float:
    if x <= 0.0:
        return 0.0
    if x >= 1.0:
        return 1.0
    bt = math.exp(math.lgamma(a + b) - math.lgamma(a) - math.lgamma(b) + a * math.log(x) + b * math.log(1.0 - x))
    if x < (a + 1.0) / (a + b + 2.0):
        return bt * _betacf(a, b, x) / a
    return 1.0 - bt * _betacf(b, a, 1.0 - x) / b


def _student_t_two_sided_p(t_abs: float, df: float) -> float:
    x = df / (df + t_abs * t_abs)
    return _betainc(df / 2.0, 0.5, x)


def _student_t_ppf_975(df: float) -> float:
    """二分求双侧 95% CI 的临界值 t_{0.975, df}（精度 1e-9）。"""
    lo, hi = 0.0, 200.0
    for _ in range(80):
        mid = (lo + hi) / 2.0
        p = _student_t_two_sided_p(mid, df)
        if p > 0.05:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2.0


def welch_pure(vals_a: list[float], vals_b: list[float]) -> dict[str, Any]:
    a = [float(x) for x in vals_a if not _is_nan(x)]
    b = [float(x) for x in vals_b if not _is_nan(x)]
    nan = float("nan")
    na, nb = len(a), len(b)
    ma = (sum(a) / na) if na else nan
    mb = (sum(b) / nb) if nb else nan
    va = (sum((x - ma) ** 2 for x in a) / (na - 1)) if na > 1 else nan
    vb = (sum((x - mb) ** 2 for x in b) / (nb - 1)) if nb > 1 else nan
    sda = math.sqrt(va) if na > 1 else nan
    sdb = math.sqrt(vb) if nb > 1 else nan
    if na < 2 or nb < 2:
        return {
            "nA": na, "MA": ma, "SDA": sda, "nB": nb, "MB": mb, "SDB": sdb,
            "diff": nan, "ci_low": nan, "ci_high": nan, "t": nan, "df": nan, "p": nan, "d": nan,
            "note": f"群比較不可（UI_A n={na}, UI_B n={nb}）",
        }
    if va == 0.0 and vb == 0.0:
        return {
            "nA": na, "MA": ma, "SDA": 0.0, "nB": nb, "MB": mb, "SDB": 0.0,
            "diff": mb - ma, "ci_low": nan, "ci_high": nan, "t": nan, "df": nan, "p": 1.0, "d": nan,
            "note": "両群とも分散0のため検定不可",
        }
    diff = mb - ma
    se = math.sqrt(va / na + vb / nb)
    t_stat = diff / se
    df_w = ((va / na + vb / nb) ** 2) / (((va / na) ** 2) / (na - 1) + ((vb / nb) ** 2) / (nb - 1))
    p = _student_t_two_sided_p(abs(t_stat), df_w)
    q = _student_t_ppf_975(df_w)
    sp = math.sqrt(((na - 1) * va + (nb - 1) * vb) / (na + nb - 2))
    return {
        "nA": na, "MA": ma, "SDA": sda, "nB": nb, "MB": mb, "SDB": sdb,
        "diff": diff, "ci_low": diff - q * se, "ci_high": diff + q * se,
        "t": t_stat, "df": df_w, "p": p, "d": (diff / sp) if sp > 0 else nan,
    }


def holm_pure(ps: list[float]) -> list[float]:
    m = len(ps)
    order = sorted(range(m), key=lambda i: ps[i])
    out = [0.0] * m
    running = 0.0
    for rank, i in enumerate(order):
        running = max(running, min(1.0, (m - rank) * ps[i]))
        out[i] = running
    return out


def read_csv_dicts(path: Path) -> list[dict[str, str]]:
    with Path(path).open("r", encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def write_csv_dicts(path: Path, rows: list[dict[str, Any]], fieldnames: list[str] | None = None) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    cols = fieldnames or (list(rows[0].keys()) if rows else [])
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        for r in rows:
            cleaned = {k: ("" if _is_nan(r.get(k)) else r.get(k)) for k in cols}
            w.writerow(cleaned)
