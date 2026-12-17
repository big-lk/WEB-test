"""AOI の定義と注視点の割り当て。

2 つの方式：
1. 動的 AOI（推奨）：ログ強化パッチ版が events に残す "aoi_layout"（描画・スクロール・リサイズの
   たびに各要素の画面座標を記録）を、時刻ごとに使い分ける。
2. 静的 AOI（現行 v5.0.18 の近似）：1920×1080・全画面・倍率 100% で実測した座標。
   現行版はスクロールを記録しないため、左側は「最新回答」と「履歴」を区別できず、
   左側全体を ANSWER として扱う。

座標は CSS px（全画面時は画面座標と一致）。2026-11-17 に preview 画面で実測。
"""
from __future__ import annotations

import re
from bisect import bisect_right
from dataclasses import dataclass

Rect = tuple[float, float, float, float]  # x, y, w, h
AOI_RULE_VERSION = "v2_strict_blank"

# AOI → 分析上のまとまり（両 UI に共通するものだけを群間比較に使う）
GROUP = {
    "AI_LATEST": "ANSWER", "LEFT_CHAT": "ANSWER", "HISTORY": "HISTORY",
    "CARD_1": "PANEL", "CARD_2": "PANEL", "CARD_3": "PANEL",
    "CARD_BLANK_1": "PANEL_BLANK", "CARD_BLANK_2": "PANEL_BLANK", "CARD_BLANK_3": "PANEL_BLANK",
    "INPUT": "INPUT", "GUIDE": "GUIDE", "EXAMPLE": "EXAMPLE_B", "HELP": "PANEL_HELP",
    # v0.2（2026-11-22）：UI B のボタン行。カードより小さい矩形なので、ボタン上の注視はこちらに入り、
    # PANEL はカード本文だけになる（UI B のカードが広い分の混同を避ける。分析計画 H3）
    "BTN_1": "PANEL_BUTTONS", "BTN_2": "PANEL_BUTTONS", "BTN_3": "PANEL_BUTTONS",
    "BTN_1_ai": "PANEL_BUTTONS", "BTN_1_consult": "PANEL_BUTTONS", "BTN_1_self": "PANEL_BUTTONS",
    "BTN_2_ai": "PANEL_BUTTONS", "BTN_2_consult": "PANEL_BUTTONS", "BTN_2_self": "PANEL_BUTTONS",
    "BTN_3_ai": "PANEL_BUTTONS", "BTN_3_consult": "PANEL_BUTTONS", "BTN_3_self": "PANEL_BUTTONS",
    "BTN_GAP_1": "PANEL_BTN_GAP", "BTN_GAP_2": "PANEL_BTN_GAP", "BTN_GAP_3": "PANEL_BTN_GAP",
    # logging-patch-v3（2026-11-26）＋ AB08（2026-12-16）：
    # TEXT_n のみを PANEL（本文）とし、カード内余白は CARD_BLANK_n（PANEL_BLANK）として分離する。
    "TEXT_1": "PANEL", "TEXT_2": "PANEL", "TEXT_3": "PANEL",
    "EXAMPLE_TEXT": "EXAMPLE_B",
    # ?layout=flow2（2026-11-28）：中身のない枠（短い帯）と、送信前の確認。
    # 空の帯は PANEL（カード本文）に数えない。確認は入力欄の上に出るので、入力の領域として数える。
    "EMPTY_1": "PANEL_EMPTY", "EMPTY_2": "PANEL_EMPTY", "EMPTY_3": "PANEL_EMPTY",
    "SEND_CONFIRM": "INPUT",
    # c14（Codex 12/17 14:07 AB08/AB10）：TEXT を記録する版で、カードはあるのにその TEXT_n が無い点は本文に数えない（座標欠落）
    "CARD_NOTEXT_1": "PANEL_MISSING", "CARD_NOTEXT_2": "PANEL_MISSING", "CARD_NOTEXT_3": "PANEL_MISSING",
}

STATIC = {
    "UI_A": {
        "GUIDE": (0, 100, 1358, 119), "LEFT_CHAT": (0, 219, 1358, 701), "INPUT": (0, 920, 1358, 160),
        "HELP": (1383, 100, 515, 38),
        "CARD_1": (1383, 141, 515, 139), "CARD_2": (1383, 290, 515, 139), "CARD_3": (1383, 440, 515, 139),
    },
    "UI_B": {
        "GUIDE": (0, 100, 1358, 119), "LEFT_CHAT": (0, 219, 1358, 701), "INPUT": (0, 920, 1358, 160),
        "HELP": (1383, 100, 515, 56),
        "CARD_1": (1383, 160, 515, 199), "CARD_2": (1383, 369, 515, 199), "CARD_3": (1383, 579, 515, 199),
        "EXAMPLE": (1361, 987, 559, 93),
        # ボタン行（静的近似：各カード下端の約 58px）
        "BTN_1": (1383, 301, 515, 58), "BTN_2": (1383, 510, 515, 58), "BTN_3": (1383, 720, 515, 58),
    },
}


def inside(x: float, y: float, r: Rect, margin: float = 0.0) -> bool:
    rx, ry, rw, rh = r
    return rx - margin <= x <= rx + rw + margin and ry - margin <= y <= ry + rh + margin


def _distance(x: float, y: float, r: Rect) -> float:
    rx, ry, rw, rh = r
    dx, dy = max(rx - x, 0.0, x - (rx + rw)), max(ry - y, 0.0, y - (ry + rh))
    return (dx * dx + dy * dy) ** 0.5


def hit(x: float, y: float, rects: dict[str, Rect], margin: float = 0.0, rule: str = AOI_RULE_VERSION,
        require_text: bool = False) -> str:
    """最も小さい（＝内側の）矩形を優先して返す。どこにもなければ 'OTHER'。

    rule='v2_strict_blank'（既定、AB08 修正）：
      TEXT_n がある動的ログでは、カード内余白（CARD_n の中だが TEXT_n にも BTN_n にも入らない点）を
      'CARD_BLANK_n'（グループ 'PANEL_BLANK'）として分離する。これにより A/B 間で同一座標の本文判定が
      完全に一致し、余白がボタン（BTN_n）や本文（TEXT_n）に誤分類される偏りを防ぐ。
    rule='legacy_nearest'：
      旧版再現用。カード内余白を TEXT_n と BTN_n のうち近い方に割り当てる。
    """
    best, area = "OTHER", float("inf")
    for name, r in rects.items():
        if inside(x, y, r, margin) and r[2] * r[3] < area:
            best, area = name, r[2] * r[3]
    if best.startswith("CARD_"):
        n = best[5:]
        if require_text and f"TEXT_{n}" not in rects and f"EMPTY_{n}" not in rects:
            return f"CARD_NOTEXT_{n}"   # c14：本文の座標が無いカード。本文（PANEL）にも余白にも数えない
        if f"TEXT_{n}" in rects:
            if rule == "legacy_nearest":
                parts = {k: rects[k] for k in (f"TEXT_{n}", f"BTN_{n}") if k in rects}
                best = min(parts, key=lambda k: _distance(x, y, parts[k]))
            else:
                best = f"CARD_BLANK_{n}"
    elif best in ("BTN_1", "BTN_2", "BTN_3") and rule != "legacy_nearest":
        n = best[4:]
        if any(f"BTN_{n}_{v}" in rects for v in ("ai", "consult", "self")):
            best = f"BTN_GAP_{n}"
    return best


@dataclass
class LayoutTimeline:
    """時刻 → その時点の AOI 矩形。"""
    times: list[float]
    layouts: list[dict[str, Rect]]
    is_dynamic: bool = True
    text_aware: bool = False   # c14：本文の矩形（TEXT_n）を記録する版（logging-patch-v3 以降）。このときは本文の座標を必須にする

    def has_layout_before(self, t: float) -> bool:
        if not self.is_dynamic or not self.times:
            return False
        return bisect_right(self.times, t) > 0

    def at(self, t: float) -> dict[str, Rect]:
        i = bisect_right(self.times, t) - 1
        return self.layouts[max(i, 0)]

    def has_valid_panel_rects(self, t: float) -> bool:
        if not self.has_layout_before(t):
            return False
        rects = self.at(t)
        if not rects:
            return False
        prefixes = ("TEXT_",) if self.text_aware else ("TEXT_", "CARD_")
        return any(
            k.startswith(prefixes) and len(r) == 4 and r[2] > 0 and r[3] > 0
            for k, r in rects.items()
        )

    def panel_text_status(self, t0: float, t1: float) -> str:
        """c14（Codex 14:07）：区間の始まりの配置と区間内のすべての配置の変化で、見えているカード（CARD_n）に
        本文の矩形（TEXT_n、空の帯なら EMPTY_n）があるかを見る。一つでも欠ければ 'missing_text_rect'。
        TEXT を記録しない版（text_aware=False）では従来どおり 'ok'。"""
        if not self.text_aware or not self.is_dynamic or not self.times:
            return "ok"
        i0 = max(bisect_right(self.times, t0) - 1, 0)
        i1 = bisect_right(self.times, t1)
        for rects in self.layouts[i0:max(i1, i0 + 1)]:
            for k, r in rects.items():
                if not re.fullmatch(r"CARD_\d+", k) or len(r) != 4 or r[2] <= 0 or r[3] <= 0:
                    continue
                n = k[5:]
                tr = rects.get(f"TEXT_{n}") or rects.get(f"EMPTY_{n}")
                if not tr or len(tr) != 4 or tr[2] <= 0 or tr[3] <= 0:
                    return "missing_text_rect"
        return "ok"


def layout_from_session(session, to_tobii) -> LayoutTimeline:
    """パッチ版ログの aoi_layout イベントから時系列を作る。to_tobii: 壁時計→Pro Lab 時刻 の変換関数。"""
    from .session import parse_ts
    ev = sorted(session.events_of("aoi_layout"), key=lambda e: e["time"])
    if not ev:
        static = STATIC[session.condition]
        return LayoutTimeline([float("-inf")], [static], is_dynamic=False)
    times = [to_tobii(parse_ts(e.get("at") or e["time"])) for e in ev]
    layouts = [{k: tuple(v) for k, v in e["rects"].items()} for e in ev]
    text_aware = any(k.startswith("TEXT_") for lay in layouts for k in lay) or \
        str((session.raw.get("loggingPatch") or {}).get("version", "") if isinstance(session.raw.get("loggingPatch"), dict) else session.raw.get("loggingPatch") or "").startswith("logging-patch-v3")
    return LayoutTimeline(times, layouts, is_dynamic=True, text_aware=bool(text_aware))
