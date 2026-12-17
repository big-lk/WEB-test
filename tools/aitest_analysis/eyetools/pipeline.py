"""1 名分の処理：完全ログ JSON ＋ Pro Lab TSV → 同期 → TOI → 視線指標表 ＋ 品質チェック。"""
from __future__ import annotations

from dataclasses import asdict
from pathlib import Path

import pandas as pd

from .aoi import layout_from_session
from .extra_metrics import reading_extras
from .gaze import GazeExport, load_prolab_tsv
from .metrics import assign_aoi, toi_metrics
from .session import Session, build_tois, load_session, parse_ts, session_layout, session_settings, validate
from .sync import estimate_offset

CLICK_EVENTS = ("input_first_focus", "delegation_changed", "example_generated", "pointer_down")


def web_click_times(session: Session) -> list[float]:
    # pointer_down（押した瞬間）が記録されていれば、それだけを使う。ほかの 3 種はボタンを離した時に記録されるので、
    # 押した時刻と混ぜると同期の残差が数十ミリ秒に広がる（TEST-01 の実データで確認：混在 17.6 ms → pointer_down のみ 1 ms 未満）。
    kinds = ("pointer_down",) if any(e.get("type") == "pointer_down" for e in session.events) else CLICK_EVENTS
    out = []
    for e in session.events:
        if e.get("type") in kinds:
            ts = parse_ts(e.get("at") or e.get("delegationChangeAt") or e.get("time"))
            if ts:
                out.append(ts)
    return out


def process(session: Session, gaze: GazeExport, margin: float = 0.0,
            expected_variant: str | None = None) -> tuple[pd.DataFrame, dict]:
    issues = validate(session, expected_variant)
    web = web_click_times(session)
    tob = list(gaze.mouse_events.t)
    prior = None
    if gaze.recording_start_wall is not None:
        prior = 0.0 + gaze.recording_start_wall  # offset ≈ 記録開始の壁時計
    sync = estimate_offset(web, tob, prior=prior)
    if not sync.ok and prior is not None:  # 時差設定の違いなどで事前推定が外れた場合は全探索
        sync = estimate_offset(web, tob)
    to_tobii = lambda wall: wall - sync.offset
    timeline = layout_from_session(session, to_tobii)
    fix = assign_aoi(gaze.fixations, timeline, margin) if sync.ok else gaze.fixations.iloc[0:0].copy()
    if not sync.ok:
        fix["aoi"] = []
        fix["group"] = []
        fix["aoi_rule_version"] = timeline.is_dynamic
        fix["aoi_is_dynamic"] = bool(timeline.is_dynamic)
    rows = []
    from .aoi import AOI_RULE_VERSION
    for toi in build_tois(session):
        t_start = to_tobii(toi.start) if sync.ok else float("nan")
        t_end = to_tobii(toi.end) if sync.ok else float("nan")
        has_before = timeline.has_layout_before(t_start) if sync.ok else False
        has_rects = timeline.has_valid_panel_rects(t_start) if (sync.ok and has_before) else False
        invalid_reason = ""
        if not sync.ok:
            invalid_reason = "sync_failed"
        elif not timeline.is_dynamic:
            invalid_reason = "missing_dynamic_layout"
        elif not has_before:
            invalid_reason = "no_layout_before_toi"
        elif not has_rects:
            invalid_reason = "empty_rects"
        elif timeline.panel_text_status(t_start, t_end) != "ok":
            invalid_reason = "missing_text_rect"   # c14（Codex 14:07）：カードはあるが本文の座標が欠けた区間は 0 回ではなく欠測

        if invalid_reason:
            m = {
                "n_fix": None, "ans_panel_transitions": None, "panel_visits": None,
                "button_visits": None, "first_panel_s": None, "fix_time_s": None,
                "tracking_ratio": None,
                "aoi_rule_version": AOI_RULE_VERSION,
                "aoi_is_dynamic": bool(timeline.is_dynamic),
            }
        else:
            m = toi_metrics(fix, t_start, t_end, gaze.samples)
            if toi.kind == "reading":  # 追加の指標（記述・探索用）
                m.update(reading_extras(session, fix, toi, to_tobii))
            if m.get("tracking_ratio") is None:
                invalid_reason = "no_gaze_samples"

        rows.append({
            "participant": session.participant, "condition": session.condition, "turn": toi.turn,
            "toi": toi.kind, "duration_s": toi.duration, "start_source": toi.start_source,
            "phase": "after_deviation" if toi.turn in (4, 5) else ("baseline" if toi.turn in (2, 3) else "other"),
            "sync_ok": bool(sync.ok), "sync_offset_s": sync.offset, "sync_matches": sync.n_matched,
            "sync_residual_sd_ms": sync.residual_sd_ms, "sync_note": sync.note,
            "has_layout_before_toi": bool(has_before), "has_valid_rects": bool(has_rects),
            "toi_valid": not bool(invalid_reason), "toi_invalid_reason": invalid_reason,
            "panel_text_status": (timeline.panel_text_status(t_start, t_end) if sync.ok else "unknown"),
            **m,
        })
    table = pd.DataFrame(rows)
    qa = {"participant": session.participant, "condition": session.condition,
          "variant": session.raw.get("experimentVariant"), "layout": session_layout(session),
          "settings": session_settings(session),
          "sync": asdict(sync), "gaze": gaze.info, "issues": [i.as_row() for i in issues],
          "n_reading_toi": int((table.toi == "reading").sum()) if len(table) else 0}
    return table, qa


def process_files(session_json: str | Path, prolab_tsv: str | Path,
                  expected_variant: str | None = None) -> tuple[pd.DataFrame, dict]:
    session = load_session(session_json)
    return process(session, load_prolab_tsv(prolab_tsv, recording=session.participant), expected_variant=expected_variant)


def participant_summary(table: pd.DataFrame, min_tracking: float = 0.7) -> dict:
    """H2 の参加者単位の値：ずれ後（第4・5回）の往復回数 − 基線（第2・3回）の往復回数（対数 1+x の平均差）。"""
    import numpy as np
    r = table[(table.toi == "reading") & (table.tracking_ratio >= min_tracking)]
    base = np.log1p(r[r.phase == "baseline"].ans_panel_transitions)
    post = np.log1p(r[r.phase == "after_deviation"].ans_panel_transitions)
    return {"n_base": len(base), "n_post": len(post),
            "delta_log_transitions": (float(post.mean() - base.mean()) if len(base) and len(post) else None)}
