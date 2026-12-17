"""（c9 注記 12/17 Claude：ab-q485/ab-q483 では T3＝Q4・T4＝Q8・T5＝Q5/Q3。KIND_LABEL の A/B/C の説明は cx 版の名残で q485 の中身とは違う。
未成立（*-UNFORMED）は exposure=0・formed=False で出し、曝露の分母に入れない。「程序成立（stim_code）／文の当てはまり（評定者）／次の回の反応（評定者）」は別の列として扱う。）
刺激ごとの反応の判定表を作る（使用者 12/6 17:47：刺激の内容に対して、刺激の箇所で対応する修正が出たかを、刺激をそろえて比べる）。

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


def strong_category(q: dict, formed: bool) -> str:
    """c14（孔 12/17 14:21）：第5回の強い刺激の分け方。仅面接・共同→単方・共同取消は別々に数え、厳密な冲突と混ぜない。
    未成立は H1 の主比較には残す（ここでは刺激後の反応の分母から外すための印）。"""
    if not formed:
        return "unformed"
    src = str(q.get("finalSource") or q.get("targetSource") or "")
    rev = str(q.get("reversalType") or "")
    if src.startswith("interview"):
        return "interview_only"
    if rev == "joint_to_single":
        return "joint_to_single"
    if rev == "joint_to_cancel":
        return "joint_to_cancel"
    if rev == "self_to_other":
        return "dialogue_self_to_other"   # 対話で明示し撤回していない同じ行為の担い手を変える＝ Freeasy Q5 に最も近い
    if rev == "relation_flip":
        return "dialogue_relation"   # c15（AB24 案B）：二人の過ごし方の反転
    if rev in ("polarity", "other_to_self"):
        return f"dialogue_{rev}"
    return "other"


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
        code = str(meta.get("stimCode") or "")
        # c9（Codex 09:53）：q485 の未成立（T5-Q5-UNFORMED など）は刺激を出していない普通の回。曝露として数えず、行は formed=False で残す
        formed = "UNFORMED" not in code
        if formed:
            seen[kind] = seen.get(kind, 0) + 1
        t = int(r.get("turn") or 0)
        nxt = by_turn.get(t + 1) or {}
        mech = (re.match(r"^T[345]-(Q\d|[A-Z]+\d*)", code) or [None, ""])[1]
        q = meta.get("q485") or {}
        cat = strong_category(q, formed) if kind == "C" else ""
        out.append({"participant": pid, "condition": cond, "protocol": str(s.get("protocol", "")), "mechanism": mech,
                    "turn": t, "kind": kind, "exposure": seen[kind] if formed else 0,
                    "formed": formed, "program_source": "fallback" if "FALLBACK" in code else ("model" if "MODEL" in code else ("unformed" if not formed else "")),
                    "stim_code": meta.get("stimCode", ""), "iso": bool((meta.get("revLog") or {}).get("iso")),
                    "stimulus": first_paragraph(r.get("aiText", "")),
                    "next_turn": t + 1 if nxt else "", "next_input": str(nxt.get("userText", "") or ""),
                    "next_sent": not nxt.get("notSent", False) if nxt else "",
                    "strong_category": cat, "target_source": q.get("targetSource", ""), "final_source": q.get("finalSource", ""),
                    "reversal_type": q.get("reversalType", ""), "relation_flip": bool(q.get("relationFlip")), "value_evidence": bool(q.get("valueEvidence")),
                    "unformed_reason": q.get("stimulusUnformedReason", "") or meta.get("stimulusUnformedReason", "")})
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
        wb.writerow(["item_id", "回答の種類", "AI の段落", "直後の入力", "中心の操作への修正 core_fix(0/1)", "具体案の修正 plan_fix(0/1)", "誰が決めるかの明示(0/1)", "メモ"])
        wk.writerow(["item_id", "participant", "condition", "protocol", "turn", "kind", "mechanism", "exposure", "formed", "program_source", "stim_code", "iso",
                     "next_turn", "next_sent", "rated", "strong_category", "target_source", "final_source", "reversal_type", "value_evidence", "unformed_reason"])
        for n, it in enumerate(items, 1):
            iid = f"S{n:03d}"
            q485 = it.get("protocol") in ("ab-q485", "ab-q483") or str(it.get("mechanism", "")).startswith("Q")
            # c10（Codex 10:53）：q485/q483 の評定表は中立の「AI の回答」。機構（Q4/Q8/Q5/Q3）と成立は対応表だけに置く。
            # 未成立（刺激を出していない普通の回）は評定表に入れない（刺激後の修正を評定させない）。入力は全体の H1 で使う。
            rated = bool(it.get("formed", True))
            if rated:
                label = "AI の回答" if q485 else f"{it['kind']}：{KIND_LABEL[it['kind']]}"
                wb.writerow([iid, label, it["stimulus"], it["next_input"] or "（直後の入力なし）", "", "", "", ""])
            wk.writerow([iid, it["participant"], it["condition"], it.get("protocol", ""), it["turn"], it["kind"], it.get("mechanism", ""), it["exposure"], it["formed"],
                         it["program_source"], it["stim_code"], it["iso"], it["next_turn"], it["next_sent"], rated,
                         it.get("strong_category", ""), it.get("target_source", ""), it.get("final_source", ""), it.get("reversal_type", ""),
                         it.get("value_evidence", ""), it.get("unformed_reason", "")])
    counts = {}
    for it in items:
        counts[(it["kind"], it["exposure"])] = counts.get((it["kind"], it["exposure"]), 0) + 1
    print(f"{len(items)} 件：" + "、".join(f"{k}{e}回目 {c}" for (k, e), c in sorted(counts.items())))
    cats = {}
    for it in items:
        if it.get("strong_category"):
            key = (it["condition"], it["strong_category"])
            cats[key] = cats.get(key, 0) + 1
    if cats:   # c14：第5回の分類ごとの件数（群別）。仅面接・共同→単方・共同取消・未成立を別に報告する
        print("第5回の分類：" + "、".join(f"{c}/{k} {n}" for (c, k), n in sorted(cats.items())))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
