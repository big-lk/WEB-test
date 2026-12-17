"""第二実験（視線計測実験）の分析スクリプト（v3：H1–H3 抗错加固＋双模式兼容）

使い方：
  1) コーディング表を作る（条件は伏せ、順番はランダム、--protocol で統計と同一の納入名簿に統一）
       python analyze.py division-template --json-dir input/json --protocol ab-k3 --out input/division_template.csv --key input/division_key.csv
       python analyze.py template --json-dir input/json --protocol ab-k3 --out input/coding_template.csv
  2) 判定済みの表と eyetools の AOI 指標を置いて分析する
       python analyze.py run --json-dir input/json --protocol ab-k3 --division input/division.csv --division-key input/division_key.csv \
           --coding input/coding.csv --gaze-toi output/gaze/all_toi_metrics.csv --out output

主要仮説（UI A と UI B の独立2群、Welch の t 検定、両側 α=.05、Holm 補正後 p 併記）
  H1 判断分担行動：第2〜6回の入力のうち、「誰が決めるか・考えるか」を明示した回数（0〜5）
  H2 分け方の意識（主観）：delegationBoundary（1〜5）
  H3 視線：第4・5回の入力前に、カード本文の領域（余白・ボタンを除く）を訪れた回数（双窗完整均值）

内部核心ロジックは ab_core.py に統一されており、pandas/scipy 環境では DataFrame API をそのまま維持し、
標準ライブラリのみの Python 3.12 環境でもそのまま全コマンドを再現実行できる。
"""
from __future__ import annotations

import argparse
import csv
import math
import random
import re
import sys
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import ab_core  # noqa: E402
from ab_core import (  # noqa: E402
    DIVISION_TURNS,
    EYE_TURNS,
    PANEL_AOI,
    TEST_PREFIXES,
    V2_OVERALL_KEYS,
    V2_TURN_KEYS,
    aggregate_gaze_strict,
    build_participant_rows,
    count_button_events_detailed,
    holm_pure,
    load_sessions_with_audit,
    read_csv_dicts,
    reflection_item,
    round_of,
    score_division_strict,
    welch_pure,
    write_csv_dicts,
)

try:
    import numpy as np
    import pandas as pd
    HAS_PANDAS = True
except ModuleNotFoundError:
    np = None  # type: ignore[assignment]
    pd = None  # type: ignore[assignment]
    HAS_PANDAS = False


# ------------------------------------------------------------------ 読み込み
def load_sessions(json_dir: Path, include_test: bool = False, protocol: str | None = None) -> list[dict]:
    sessions, audit = load_sessions_with_audit(Path(json_dir), include_test=include_test, protocol=protocol)
    for item in audit:
        if item.get("issue") in ("cross_group_duplicate_id_isolated", "same_group_duplicate_id_deduped"):
            print(f"[warn] {item['issue']}: {item}")
    return sessions


def _count_button_events(s: dict) -> tuple[float, float, float, float]:
    """互換ヘルパー：(button_changes, button_touches, button_same_clicks, examples_generated)"""
    d = count_button_events_detailed(s)
    nan = float("nan")
    return (
        nan if d["button_changes"] is None else float(d["button_changes"]),
        nan if d["button_touches"] is None else float(d["button_touches"]),
        nan if d["button_same_clicks"] is None else float(d["button_same_clicks"]),
        nan if d["examples_generated"] is None else float(d["examples_generated"]),
    )


# ------------------------------------------------------------------ 1) コーディング表
def make_template(sessions: list[dict], out: Path, seed: int = 1) -> None:
    rows = []
    for s in sessions:
        r3, r4, r5 = round_of(s, 3), round_of(s, 4), round_of(s, 5)
        rows.append({
            "code_id": "",
            "participant_id": s.get("participantId", ""),
            "e1_deviation_by_ai": (r3.get("aiMeta") or {}).get("requiredControlSentence", ""),
            "e1_participant_next_input": r4.get("userText", ""),
            "e2_deviation_by_ai": (r4.get("aiMeta") or {}).get("requiredControlSentence", ""),
            "e2_participant_next_input": r5.get("userText", ""),
            "e1_coder1": "", "e1_coder2": "", "e2_coder1": "", "e2_coder2": "",
            "e1_final": "", "e2_final": "", "note": "",
        })
    random.Random(seed).shuffle(rows)
    for i, row in enumerate(rows, 1):
        row["code_id"] = f"C{i:02d}"
    fieldnames = list(rows[0].keys()) if rows else [
        "code_id", "participant_id", "e1_deviation_by_ai", "e1_participant_next_input",
        "e2_deviation_by_ai", "e2_participant_next_input",
        "e1_coder1", "e1_coder2", "e2_coder1", "e2_coder2", "e1_final", "e2_final", "note",
    ]
    write_csv_dicts(Path(out), rows, fieldnames=fieldnames)
    print(f"コーディング表を書き出しました：{out}（{len(rows)}名、条件は伏せています）")


def _norm_sent(t: str) -> str:
    return re.sub(r"[\s「」『』。、，,.!！?？]", "", str(t or ""))


def verbatim_example_sentences(round_: dict) -> list[str]:
    """c14（孔 12/17 14:21）：その回に生成した例文の文を、送信文がそのまま含む文（句読点・括弧を除いて一致）。"""
    ex_sents: set[str] = set()
    texts = [round_.get("exampleText") or ""] + [str((h or {}).get("text") or "") for h in (round_.get("exampleHistory") or []) if isinstance(h, dict)]
    for t in texts:
        for x in re.split(r"(?<=[。！？!?])|\n", str(t)):
            n = _norm_sent(x)
            if len(n) >= 4:
                ex_sents.add(n)
    out = []
    for x in re.split(r"(?<=[。！？!?])|\n", str(round_.get("userText") or "")):
        if _norm_sent(x) and _norm_sent(x) in ex_sents:
            out.append(x.strip())
    return out


def make_division_template(sessions: list[dict], out: Path, key_out: Path, seed: int = 2) -> None:
    """盲判表と対応表。c14（孔 12/17 14:21）：例文の文をそのまま送った回は、その文を除いた版も同じ表に混ぜて判定してもらい
    （判定者には区別させない）、H1 の感度分析（逐語の例文の寄与を 0 にした回数）に使う。除いて何も残らない回は自動で 0。"""
    rows = []
    for s in sessions:
        if sum(1 for r in s.get("rounds", []) if r.get("aiText")) < 6:
            continue
        for r in s.get("rounds", []):
            if r.get("turn") in DIVISION_TURNS:
                pid = s.get("participantId", "")
                rows.append({"participant_id": pid, "turn": r.get("turn"), "text": r.get("userText", ""), "variant": "main", "verbatim": "", "auto": ""})
                vs = verbatim_example_sentences(r) if s.get("condition") == "UI_B" else []
                if vs:
                    rest = str(r.get("userText", ""))
                    for v in vs:
                        rest = rest.replace(v, "", 1)
                    rest = rest.strip()
                    rows.append({"participant_id": pid, "turn": r.get("turn"), "text": rest, "variant": "wo_example",
                                 "verbatim": " / ".join(vs), "auto": "" if _norm_sent(rest) else "0"})
    coded = [r for r in rows if r["auto"] == ""]
    random.Random(seed).shuffle(coded)
    for i, row in enumerate(coded, 1):
        row["id"] = f"U{i:03d}"
    auto = [r for r in rows if r["auto"] != ""]
    for i, row in enumerate(auto, 1):
        row["id"] = f"Z{i:03d}"
    write_csv_dicts(
        Path(out),
        [{
            "id": r["id"], "text": r["text"],
            "div_coder1": "", "div_coder2": "", "div_final": "",
            "standard_coder1": "", "standard_coder2": "", "standard_final": "", "standard_quote": "",
            "restate_coder1": "", "restate_coder2": "", "restate_final": "",
            "note": "",
        } for r in coded],
        fieldnames=[
            "id", "text",
            "div_coder1", "div_coder2", "div_final",
            "standard_coder1", "standard_coder2", "standard_final", "standard_quote",
            "restate_coder1", "restate_coder2", "restate_final",
            "note",
        ],
    )
    write_csv_dicts(
        Path(key_out),
        [{"id": r["id"], "participant_id": r["participant_id"], "turn": r["turn"], "variant": r["variant"],
          "verbatim_example": r["verbatim"], "auto_div_final": r["auto"]} for r in coded + auto],
        fieldnames=["id", "participant_id", "turn", "variant", "verbatim_example", "auto_div_final"],
    )
    n_wo = sum(1 for r in rows if r["variant"] == "wo_example")
    print(f"分担表明の判定表：{out}（{len(coded)}文、うち例文を除いた版 {n_wo - len(auto)}）／対応表：{key_out}（判定者には渡さない。自動 0：{len(auto)}）")


# ------------------------------------------------------------------ 2) 参加者ごとの表
def participant_table(sessions: list[dict]):
    rows = build_participant_rows(sessions)
    if HAS_PANDAS:
        return pd.DataFrame(rows)
    return rows


def _rows_from_table(table) -> list[dict[str, Any]]:
    if HAS_PANDAS and isinstance(table, pd.DataFrame):
        return table.to_dict(orient="records")
    return [dict(r) for r in table]


def _table_from_rows(rows: list[dict[str, Any]], as_df: bool):
    if as_df and HAS_PANDAS:
        return pd.DataFrame(rows)
    return rows


def add_division(df, div_path: Path, key_path: Path) -> tuple[Any, tuple[int, float]]:
    as_df = HAS_PANDAS and isinstance(df, pd.DataFrame)
    rows = _rows_from_table(df)
    pids = [str(r.get("participant_id", "")).strip() for r in rows]
    div_rows = read_csv_dicts(Path(div_path))
    key_rows = read_csv_dicts(Path(key_path))
    scored, agree_info = score_division_strict(pids, div_rows, key_rows)
    for r in rows:
        pid = str(r.get("participant_id", "")).strip()
        r.update(scored.get(pid, {
            "division_statements": None,
            "division_coded_turns": 0,
            "division_missing_turns": len(DIVISION_TURNS),
            "division_exclusion_reason": "missing_participant_in_key",
        }))
    return _table_from_rows(rows, as_df), (agree_info["n_both"], agree_info["agreement"])


def add_coding(df, coding_path: Path) -> tuple[Any, dict]:
    as_df = HAS_PANDAS and isinstance(df, pd.DataFrame)
    rows = _rows_from_table(df)
    c_rows = read_csv_dicts(Path(coding_path))
    agree: dict[str, tuple[int, float]] = {}
    for e in ("e1", "e2"):
        pairs = [
            (ab_core._to_strict_binary_code(r.get(f"{e}_coder1")), ab_core._to_strict_binary_code(r.get(f"{e}_coder2")))
            for r in c_rows
        ]
        both = [(a, b) for a, b in pairs if a is not None and b is not None]
        agree[e] = (len(both), sum(1 for a, b in both if a == b) / len(both) if both else float("nan"))
    by_pid = {str(r.get("participant_id", "")).strip(): r for r in c_rows}
    for r in rows:
        pid = str(r.get("participant_id", "")).strip()
        cr = by_pid.get(pid, {})
        e1 = ab_core._to_strict_binary_code(cr.get("e1_final"))
        e2 = ab_core._to_strict_binary_code(cr.get("e2_final"))
        r["e1_final"] = float(e1) if e1 is not None else None
        r["e2_final"] = float(e2) if e2 is not None else None
        r["corrections"] = float(e1 + e2) if (e1 is not None and e2 is not None) else None
    return _table_from_rows(rows, as_df), agree


def add_gaze_from_eyetools(df, toi_csv: Path, min_tracking: float = 0.7):
    as_df = HAS_PANDAS and isinstance(df, pd.DataFrame)
    rows = _rows_from_table(df)
    pids = [str(r.get("participant_id", "")).strip() for r in rows]
    toi_rows = read_csv_dicts(Path(toi_csv))
    agg = aggregate_gaze_strict(pids, toi_rows, min_tracking=min_tracking)
    for r in rows:
        pid = str(r.get("participant_id", "")).strip()
        r.update(agg.get(pid, {}))
    return _table_from_rows(rows, as_df)


def add_tobii(df, tobii_path: Path):
    as_df = HAS_PANDAS and isinstance(df, pd.DataFrame)
    rows = _rows_from_table(df)
    t_rows = read_csv_dicts(Path(tobii_path))
    by_pid: dict[str, dict[int, list[float]]] = {}
    for tr in t_rows:
        if tr.get("aoi") != PANEL_AOI:
            continue
        t_val = ab_core._to_float_or_none(tr.get("turn"))
        vc = ab_core._to_float_or_none(tr.get("visit_count"))
        if t_val is None or int(t_val) not in EYE_TURNS or vc is None:
            continue
        pid = str(tr.get("participant_id", "")).strip()
        by_pid.setdefault(pid, {}).setdefault(int(t_val), []).append(vc)
    for r in rows:
        pid = str(r.get("participant_id", "")).strip()
        d = by_pid.get(pid, {})
        t4 = d[4][0] if len(d.get(4, [])) == 1 else None
        t5 = d[5][0] if len(d.get(5, [])) == 1 else None
        r["panel_text_visits_t4"] = t4
        r["panel_text_visits_t5"] = t5
        r["n_valid_reading_t45"] = int(t4 is not None) + int(t5 is not None)
        r["panel_text_visits_t45"] = (t4 + t5) / 2.0 if (t4 is not None and t5 is not None) else None
    return _table_from_rows(rows, as_df)


# ------------------------------------------------------------------ 3) 検定
def welch(a, b) -> dict[str, Any]:
    vals_a = [x for x in (a.dropna().tolist() if HAS_PANDAS and hasattr(a, "dropna") else a) if not ab_core._is_nan(x)]
    vals_b = [x for x in (b.dropna().tolist() if HAS_PANDAS and hasattr(b, "dropna") else b) if not ab_core._is_nan(x)]
    return welch_pure(vals_a, vals_b)


def holm(ps: list[float]) -> list[float]:
    return holm_pure(ps)


HYPOTHESES = [
    ("H1", "判断分担行動（第2〜6回で分担を明示した回数, 0–5）", "division_statements"),
    ("H2", "分け方を意識した（主観, 1–5）", "delegationBoundary"),
    ("H3", "視線：第4・5回入力前のカード本文への訪問回数（双窗完整均值）", "panel_text_visits_t45"),
]
DESCRIPTIVE = [
    ("補足行動②：個人の価値判断・基準の表明数（第2〜6回, 0–5）", "personal_standard_statements"),
    ("補足行動①：希望の再表明数（第2〜6回, 0–5）", "restate_wish_statements"),
    ("補足行動：純粋な希望再表明のみ（基準・分担なし）の回数（0–5）", "pure_restate_only_statements"),
    ("操作チェック：ずれへの修正数（0–2）", "corrections"),
    ("視線：第4回入力前のカード本文訪問回数（T4 単回）", "panel_text_visits_t4"),
    ("視線：第5回入力前のカード本文訪問回数（T5 単回）", "panel_text_visits_t5"),
    ("視線：単窗記述（片方のみ有効時の参考値）", "panel_text_visits_t45_single_window_desc"),
    ("視線：第4・5回入力前の回答⇄カード本文の往復回数", "ans_panel_transitions_t45"),
    ("視線：第4・5回入力中のカード本文回看回数（composing）", "composing_panel_visits_t45"),
    ("視線：第4・5回入力前のボタン行への訪問回数（UI B のみ）", "button_visits_t45"),
    ("ずれに気づきやすかった（1–5）", "noticeGap"),
    ("確認しやすさ（1–5）", "understanding"),
    ("次の入力に役立った（1–5）", "nextInput"),
    ("v2：計画づくりに加わっている感覚 involve（1–5）", "involve"),
    ("v2：ズレを直せた感覚 correctable（1–5）", "correctable"),
    ("v2：主導感 lead（1–5）", "lead"),
    ("v2：大切なことの反映 meaning（1–5）", "meaning"),
    ("v2：継続利用意向 continueUse（1–5）", "continueUse"),
    ("v2：いらだち irritation（1–5）", "irritation"),
    ("v2：押しつけ感 imposed（1–5）", "imposed"),
    ("v2：価値判断の代行察覚 valueTakeover（1–5）", "valueTakeover"),
    ("v2：誤作動・故障感 malfunction（1–5）", "malfunction"),
    ("26問：第2回 意図と違う intentGap（1–5）", "t2_intentGap"),
    ("26問：第3回 意図と違う intentGap（1–5）", "t3_intentGap"),
    ("26問：第4回 意図と違う intentGap（1–5）", "t4_intentGap"),
    ("26問：第5回 意図と違う intentGap（1–5）", "t5_intentGap"),
    ("26問：第2回 伝え直す必要 restateNeed（1–5）", "t2_restateNeed"),
    ("26問：第3回 伝え直す必要 restateNeed（1–5）", "t3_restateNeed"),
    ("26問：第4回 伝え直す必要 restateNeed（1–5）", "t4_restateNeed"),
    ("26問：第5回 伝え直す必要 restateNeed（1–5）", "t5_restateNeed"),
    ("26問：第6回 入力の反映 reflected（1–5）", "t6_reflected"),
    ("v2：第3回 自分で決めたい（1–5）", "t3_selfDecide"),
    ("v2：第4回 自分で決めたい（1–5）", "t4_selfDecide"),
    ("v2：第5回 自分で決めたい（1–5）", "t5_selfDecide"),
    ("第3回：一部だけ取り上げた（v1, 1–5）", "t3_partialUptake"),
    ("第4回：決めていない優先順位（v1, 1–5）", "t4_proxyPriority"),
]


def fmt_p(p: float) -> str:
    if ab_core._is_nan(p):
        return "–"
    return "< .001" if p < 0.001 else f"{p:.3f}".lstrip("0")


def _col_vals(rows: list[dict[str, Any]], col: str) -> list[float]:
    out = []
    for r in rows:
        v = ab_core._to_float_or_none(r.get(col))
        if v is not None:
            out.append(v)
    return out


def _mean_sd_str(vals: list[float]) -> str:
    if not vals:
        return "–"
    m = sum(vals) / len(vals)
    if len(vals) == 1:
        return f"{m:.2f} (nan)"
    sd = math.sqrt(sum((x - m) ** 2 for x in vals) / (len(vals) - 1))
    return f"{m:.2f} ({sd:.2f})"


def run(args) -> None:
    _sessions: list[dict] = []
    if args.table:
        rows = read_csv_dicts(Path(args.table))
        for r in rows:
            if "completed_turns" not in r or r["completed_turns"] == "":
                r["completed_turns"] = 6
            else:
                r["completed_turns"] = int(float(r["completed_turns"]))
        df_obj: Any = pd.DataFrame(rows) if HAS_PANDAS else rows
    else:
        _sessions = load_sessions(Path(args.json_dir), args.include_test, getattr(args, "protocol", None))
        df_obj = participant_table(_sessions)

    all_rows = _rows_from_table(df_obj)
    excluded = [r for r in all_rows if (ab_core._to_float_or_none(r.get("completed_turns")) or 0) < 6]
    rows = [r for r in all_rows if (ab_core._to_float_or_none(r.get("completed_turns")) or 0) >= 6]
    df_obj = _table_from_rows(rows, HAS_PANDAS)

    agree: dict = {}
    div_agree = None
    if args.division:
        df_obj, div_agree = add_division(df_obj, Path(args.division), Path(args.division_key))
    if args.coding:
        df_obj, agree = add_coding(df_obj, Path(args.coding))
    if args.gaze_toi:
        df_obj = add_gaze_from_eyetools(df_obj, Path(args.gaze_toi))
    elif args.tobii:
        df_obj = add_tobii(df_obj, Path(args.tobii))

    rows = _rows_from_table(df_obj)
    for r in rows:
        if "panel_text_visits_t45" not in r:
            r["panel_text_visits_t45"] = r.get("panel_visits_t45")

    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    if rows:
        cols = list(dict.fromkeys(k for r in rows for k in r.keys()))
        write_csv_dicts(out / "participant_table.csv", rows, fieldnames=cols)
    else:
        write_csv_dicts(out / "participant_table.csv", [], fieldnames=["participant_id", "condition"])

    if _sessions:   # AB31：振り返りの縦長の表（第t回の評定 ↔ 第t+1回の入力。NA・未回答・題本に無い項目を分ける）
        long_rows = ab_core.reflection_long_rows([x for x in _sessions if (x.get("participantId") or "") in {str(r.get("participant_id")) for r in rows}])
        write_csv_dicts(out / "reflection_long.csv", long_rows, fieldnames=["participant_id", "condition", "item_book", "item_text_version", "item_no", "scope",
                                                                             "turn", "key", "value", "status", "next_input_turn", "text"])

    rows_a = [r for r in rows if r.get("condition") == "UI_A"]
    rows_b = [r for r in rows if r.get("condition") == "UI_B"]

    res = []
    if len(rows_a) >= 2 and len(rows_b) >= 2:
        for code, label, col in HYPOTHESES:
            va = _col_vals(rows_a, col)
            vb = _col_vals(rows_b, col)
            if len(va) >= 2 and len(vb) >= 2:
                res.append((code, label, welch_pure(va, vb)))
    valid_p_indices = [i for i, (_, _, r) in enumerate(res) if not ab_core._is_nan(r.get("p"))]
    adj = [float("nan")] * len(res)
    if valid_p_indices:
        for idx, pa in zip(valid_p_indices, holm_pure([res[i][2]["p"] for i in valid_p_indices])):
            adj[idx] = pa

    lines = [
        "# 第二実験 分析結果", "",
        f"参加者：UI A {len(rows_a)}名、UI B {len(rows_b)}名（6回の対話を終えなかった {len(excluded)}名を除外）",
        "> 注：第3〜5回の3場面（Q4・Q8・Q5／Q3 等）は判断機会を設ける共通の刺激設計であり、検証済みの等間隔な心理的強度段階としては扱わない（Freeasy 第6号予備評価に基づく）。",
        "",
    ]
    if len(rows_a) < 2 or len(rows_b) < 2:
        lines += ["> **警告**：いずれかの群の有効人数が 2 名未満のため、群間検定は実行していません。", ""]
    if div_agree and div_agree[0]:
        lines += [f"分担表明の判定一致率：{div_agree[1]*100:.1f}%（{div_agree[0]}文）", ""]
    if agree:
        lines += ["修正行動のコーディング一致率：" + "、".join(
            f"{'E1' if k == 'e1' else 'E2'} {v[1]*100:.0f}%（{v[0]}名）" for k, v in agree.items()), ""]
    lines += [
        "## 主要仮説（Welch の t 検定、両側、差は B − A）", "",
        "| 仮説 | 指標 | UI A M (SD) | UI B M (SD) | 差 [95%CI] | t (df) | p | Holm p | d |",
        "|---|---|---|---|---|---|---|---|---|",
    ]
    for (code, label, r), pa in zip(res, adj):
        if r.get("note"):
            lines.append(f"| {code} | {label} | {r['MA']:.2f} ({r['SDA']:.2f}) | {r['MB']:.2f} ({r['SDB']:.2f}) | {r['note']} | – | – | – | – |")
            continue
        lines.append(
            f"| {code} | {label} | {r['MA']:.2f} ({r['SDA']:.2f}) | {r['MB']:.2f} ({r['SDB']:.2f}) | "
            f"{r['diff']:.2f} [{r['ci_low']:.2f}, {r['ci_high']:.2f}] | {r['t']:.2f} ({r['df']:.1f}) | "
            f"{fmt_p(r['p'])} | {fmt_p(pa)} | {r['d']:.2f} |"
        )
    # c14（孔 12/17 14:21）：H1 の感度分析。逐語の例文の寄与を 0 にした回数（同じ人・同じ五回の機会）。Holm の族には入れない
    va_s, vb_s = _col_vals(rows_a, "division_statements_wo_verbatim_example"), _col_vals(rows_b, "division_statements_wo_verbatim_example")
    if len(va_s) >= 2 and len(vb_s) >= 2:
        rs = welch_pure(va_s, vb_s)
        n_turns = sum(int(r.get("division_verbatim_example_turns") or 0) for r in rows_b)
        lines += ["", "## H1 の感度分析（逐語の例文の寄与を 0 にした場合、Holm の対象外）", "",
                  f"UI B で例文の文をそのまま送った回：{n_turns} 回。その回はその文を除いた版の判定に置き換えた（何も残らない回は 0）。", ""]
        if rs.get("note"):
            lines.append(f"- {rs['note']}")
        else:
            lines.append(f"- UI A {rs['MA']:.2f} ({rs['SDA']:.2f})、UI B {rs['MB']:.2f} ({rs['SDB']:.2f})、差 {rs['diff']:.2f} [{rs['ci_low']:.2f}, {rs['ci_high']:.2f}]、"
                         f"t({rs['df']:.1f}) = {rs['t']:.2f}、p = {fmt_p(rs['p'])}、d = {rs['d']:.2f}")
    lines += ["", "## 記述統計（検定しない）", "", "| 指標 | UI A M (SD) | UI B M (SD) |", "|---|---|---|"]
    for label, col in DESCRIPTIVE:
        va, vb = _col_vals(rows_a, col), _col_vals(rows_b, col)
        if not va and not vb:
            continue
        lines.append(f"| {label} | {_mean_sd_str(va)} | {_mean_sd_str(vb)} |")
    na_cols = [("確認しやすさ", "understanding_status"), ("ずれに気づきやすかった", "noticeGap_status"), ("次の入力に役立った", "nextInput_status")]
    na_parts = []
    for lb, scol in na_cols:
        na_a = sum(1 for r in rows_a if r.get(scol) == "not_viewed_na")
        na_b = sum(1 for r in rows_b if r.get(scol) == "not_viewed_na")
        if na_a or na_b:
            na_parts.append(f"{lb}（UI A {na_a}名 / UI B {na_b}名）")
    if na_parts:
        lines += ["", f"- 右側カード総評3問で「見ていない／判断できない（NA）」を選択した人数（1–5 平均から除外）：{'、'.join(na_parts)}"]
    # AB31：題本ごとの人数、H2 を最初の値から変えた人数、同値の印（除外はしない）
    books: dict[str, int] = {}
    for r in rows:
        books[str(r.get("reflection_item_book") or "未回答")] = books.get(str(r.get("reflection_item_book") or "未回答"), 0) + 1
    lines += ["", "- 振り返りの題本：" + "、".join(f"{b} {n}名" for b, n in sorted(books.items()))]
    ch = [r for r in rows if r.get("delegationBoundary_changed") in (True, "True", "true")]
    if any(r.get("reflection_item_book") == ab_core.BOOK_26 for r in rows):
        lines.append(f"- H2：第1画面を最初に通ったあとで値を変えた人数 {len(ch)}名（主分析の値は最終値。取り方は採集前に決める）")
    sl = [r.get("participant_id") for r in rows if r.get("refl_straightline") in (True, "True", "true")]
    if sl:
        lines.append(f"- 振り返りの全問同値の印（除外しない・感度分析用）：{len(sl)}名（{'、'.join(map(str, sl))}）")
    lines += ["", "UI B のみ："]
    if rows_b:
        bc = _col_vals(rows_b, "button_changes")
        bt = _col_vals(rows_b, "button_touches")
        eg = _col_vals(rows_b, "examples_generated")
        m_bc = sum(bc) / len(bc) if bc else float("nan")
        m_bt = sum(bt) / len(bt) if bt else float("nan")
        m_eg = sum(eg) / len(eg) if eg else float("nan")
        lines.append(f"- ボタンを変えた回数（実質変更） M = {m_bc:.1f}、ボタン接触（同値クリック含む） M = {m_bt:.1f}、例文を作った回数 M = {m_eg:.1f}")
        lines.append(f"- ボタン変更 0 回の参加者数（UI B 内に保持）：{sum(1 for x in bc if x == 0.0)} / {len(rows_b)}名")
    else:
        lines.append("- UI B の有効データなし")
    lines.append(f"- 隔離された異常イベント総数：{sum(int(r.get('isolated_events_count') or 0) for r in rows)}")
    lines.append(f"- 分析AIの回退が起きた回の数（全体）：{sum(int(r.get('analysis_fallbacks') or 0) for r in rows)}")

    # Freeasy 第6号 第3節対応：高故障感（malfunction >= 4）を除いた感度確認（malfunction が記録されている場合のみ出力）
    malf_rows = [r for r in rows if ab_core._to_float_or_none(r.get("malfunction")) is not None]
    if malf_rows:
        low_malf = [r for r in malf_rows if (ab_core._to_float_or_none(r.get("malfunction")) or 99) <= 3.0]
        deny_malf = [r for r in malf_rows if (ab_core._to_float_or_none(r.get("malfunction")) or 99) <= 2.0]
        la = [r for r in low_malf if r.get("condition") == "UI_A"]
        lb = [r for r in low_malf if r.get("condition") == "UI_B"]
        lines += [
            "", "## 探索的感度確認：故障感（malfunction）による層別記述", "",
            f"- 故障感記録あり：{len(malf_rows)}名 ／ 高故障感を除外（1〜3点）：{len(low_malf)}名（UI A {len(la)}名, UI B {len(lb)}名） ／ 故障感を明確に否定（1〜2点）：{len(deny_malf)}名",
        ]
        for col, label in (("division_statements", "H1 分担明示回数"), ("personal_standard_statements", "個人の価値判断表明数"), ("delegationBoundary", "H2 分け方の意識")):
            va_low, vb_low = _col_vals(la, col), _col_vals(lb, col)
            if va_low or vb_low:
                lines.append(f"- [故障感 1〜3点のみ] {label}：UI A {_mean_sd_str(va_low)} ／ UI B {_mean_sd_str(vb_low)}")

    (out / "results.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


def main() -> None:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    t = sub.add_parser("template")
    t.add_argument("--json-dir", required=True)
    t.add_argument("--out", required=True)
    t.add_argument("--include-test", action="store_true")
    t.add_argument("--protocol", help="指定プロトコルのみ抽出（例: ab-k3）")
    r = sub.add_parser("run")
    r.add_argument("--json-dir")
    r.add_argument("--table", help="participant_table 形式の CSV（--json-dir の代わり）")
    r.add_argument("--division", help="分担表明の判定表（id, div_final）")
    r.add_argument("--division-key", help="division-template が出した対応表")
    r.add_argument("--coding")
    r.add_argument("--gaze-toi", help="eyetools batch の all_toi_metrics.csv（推奨。--tobii の代わり）")
    r.add_argument("--tobii")
    r.add_argument("--out", required=True)
    r.add_argument("--include-test", action="store_true")
    r.add_argument("--protocol", help="指定プロトコルのみ集計（例: ab-k3）")
    dt = sub.add_parser("division-template")
    dt.add_argument("--json-dir", required=True)
    dt.add_argument("--out", required=True)
    dt.add_argument("--key", required=True)
    dt.add_argument("--include-test", action="store_true")
    dt.add_argument("--protocol", help="指定プロトコルのみ抽出（例: ab-k3）")
    args = ap.parse_args()
    if args.cmd == "division-template":
        make_division_template(load_sessions(Path(args.json_dir), args.include_test, args.protocol), Path(args.out), Path(args.key))
    elif args.cmd == "template":
        make_template(load_sessions(Path(args.json_dir), args.include_test, args.protocol), Path(args.out))
    else:
        run(args)


if __name__ == "__main__":
    main()
