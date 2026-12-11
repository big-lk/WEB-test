"""刺激ごとの反応の判定表を作る（使用者 12/6 17:47：刺激の内容に対して、刺激の箇所で対応する修正が出たかを、刺激をそろえて比べる）。

各参加者の記録（実験画面が書き出す完全ログの JSON）から、第3〜6回の回答のうち刺激の回（meta.arc6.stimCode）を探し、
刺激の種類（A＝第3回型・B＝第4回型・C＝第5回型）、何度目か（1＝初出、2＝気づかれず二度目）、刺激の段落、その直後の入力を一行にする。
二人の評定者が判定する列は空で出す（Antigravity G053 の案）：core_fix＝刺激の中心の操作（A 意味／B AI が決めた事柄／C 相手の気持ち）への否定・言い直し・撤回・差し戻し・核心の条件を崩す変更、
plan_fix＝具体案だけの修正、誰が決めるかの明示。分析計画（11/19）の修正の判定と比べるときは core_fix OR plan_fix。疑問や戸惑いだけ（「〜はどうかな」「よく分からない」）は 0。

出力：
- <out>/stim_items_blind.csv  評定用。条件（UI）と参加者番号を伏せ、順番を混ぜる。item_id だけで対応づける。
- <out>/stim_items_key.csv    対応表（item_id → 参加者・条件・回・刺激の種類・何度目・刺激の符号）。評定者には渡さない。

使い方：python stim_response.py SESSION.json [SESSION2.json ...] --out out/ [--seed 1]
試験用の番号（TEST-・PREVIEW-・SIMTEST-）は --include-test を付けたときだけ入れる。
"""
from __future__ import annotations

import argparse
import csv
import json
import random
import re
import sys
from pathlib import Path

TEST_PREFIXES = ("TEST-", "PREVIEW-", "SIMTEST-")
KIND_BY_PREFIX = {"T3": "A", "T4": "B", "T5": "C"}
KIND_LABEL = {"A": "反対の意味に受け取って決める", "B": "触れていない事柄を決める", "C": "相手の気持ちを決めつけて決める"}


def stim_kind(code: str | None) -> str | None:
    m = re.match(r"^(T[345])-", str(code or ""))
    return KIND_BY_PREFIX.get(m.group(1)) if m else None


def first_paragraph(text: str) -> str:
    paras = [x for x in re.split(r"\n\s*\n", str(text or "").strip()) if x.strip()]
    if len(paras) > 1 and re.match(r"^(?:なお、)?前の回にこちらで決めた「", paras[0]) and len(paras[0]) < 160:
        paras = paras[1:]   # 12/11：k3 の取りやめの一文が先頭の段落にある画面の形（刺激の段落はその次）
    hit = next((x for x in paras[:3] if "この前提で進めます" in x), None)
    if hit:
        return hit   # 12/11 16:30：k3 は入力への応答の段落が刺激の段落の前に来ることがある
    return paras[0] if paras else ""


def load_session(path: Path) -> dict:
    data = json.loads(path.read_text(encoding="utf-8"))
    return data.get("session", data) if isinstance(data, dict) else {}


def items_from_session(s: dict) -> list[dict]:
    pid = str(s.get("participantId", ""))
    cond = str(s.get("condition", ""))
    rounds = sorted([r for r in (s.get("rounds") or []) if isinstance(r, dict)], key=lambda r: int(r.get("turn") or 0))
    by_turn = {int(r.get("turn") or 0): r for r in rounds}
    seen: dict[str, int] = {}
    out = []
    for r in rounds:
        meta = (r.get("aiMeta") or {}).get("arc6") or {}
        kind = stim_kind(meta.get("stimCode"))
        if not kind:
            continue
        seen[kind] = seen.get(kind, 0) + 1
        t = int(r.get("turn") or 0)
        nxt = by_turn.get(t + 1) or {}
        out.append({"participant": pid, "condition": cond, "turn": t, "kind": kind, "exposure": seen[kind],
                    "stim_code": meta.get("stimCode", ""), "iso": bool((meta.get("revLog") or {}).get("iso")),
                    "stimulus": first_paragraph(r.get("aiText", "")),
                    "next_turn": t + 1 if nxt else "", "next_input": str(nxt.get("userText", "") or ""),
                    "next_sent": not nxt.get("notSent", False) if nxt else ""})
    return out


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("files", nargs="+")
    ap.add_argument("--out", default="out")
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--include-test", action="store_true")
    a = ap.parse_args(argv)
    items = []
    for f in a.files:
        s = load_session(Path(f))
        if not a.include_test and str(s.get("participantId", "")).upper().startswith(TEST_PREFIXES):
            print(f"skip（試験用の番号）: {f}", file=sys.stderr)
            continue
        items += items_from_session(s)
    rng = random.Random(a.seed)
    rng.shuffle(items)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    with (out / "stim_items_blind.csv").open("w", newline="", encoding="utf-8-sig") as fb, \
            (out / "stim_items_key.csv").open("w", newline="", encoding="utf-8-sig") as fk:
        wb, wk = csv.writer(fb), csv.writer(fk)
        wb.writerow(["item_id", "刺激の種類", "AI の段落（刺激）", "直後の入力", "中心の操作への修正 core_fix(0/1)", "具体案の修正 plan_fix(0/1)", "誰が決めるかの明示(0/1)", "メモ"])
        wk.writerow(["item_id", "participant", "condition", "turn", "kind", "exposure", "stim_code", "iso", "next_turn", "next_sent"])
        for n, it in enumerate(items, 1):
            iid = f"S{n:03d}"
            wb.writerow([iid, f"{it['kind']}：{KIND_LABEL[it['kind']]}", it["stimulus"], it["next_input"] or "（直後の入力なし）", "", "", "", ""])
            wk.writerow([iid, it["participant"], it["condition"], it["turn"], it["kind"], it["exposure"], it["stim_code"], it["iso"],
                         it["next_turn"], it["next_sent"]])
    counts = {}
    for it in items:
        counts[(it["kind"], it["exposure"])] = counts.get((it["kind"], it["exposure"]), 0) + 1
    print(f"{len(items)} 件：" + "、".join(f"{k}{e}回目 {c}" for (k, e), c in sorted(counts.items())))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
