"""c27（孔 12/18 02:41）：ab-q485 の 6 回の評価を層に分けて出す（規則だけ、API なし）。

入力：模擬の記録（public/aitest/_dev_runner_q485.js が tmp_capture/q485_<tag>_1218.json に保存する形）。
    python tools/aitest_analysis/q485_eval.py tmp_capture/q485_R1_1218.json [...] [--out out/]

評価の層（それぞれ別に数える。一つの点数にまとめない）
  G 生成      ：第3〜5回の刺激がモデルで作れたか（MODEL／FALLBACK／UNFORMED）、何度目で通ったか、導く三度目か、退けた理由
  S 刺激の形  ：T3＝入力に無い関わりを一つ足したか／T4＝X と Y が違う種類（近い組も不可）、X の根拠が原文／T5＝引用が原文、反転の形
  D 価値の分離：T5 で反転した希望の種類が T4 の X と同じ・近い種類でないか、T5 の引用が T4 の根拠と同じ文でないか
  I 引き出し  ：前の回の依頼文がねらった材料を、次の入力が書いたか（T3→T4 入力＝気遣いの種類、T4→T5 入力＝本人の行為）、
                T5 の材料がその回の入力から来たか、第4回の結びが面接5の物を名指したか
  C つながり  ：直された刺激の次の回に取りやめの一文があるか、刺激の回に入力への応答の段落があるか、強い段を直されたら第6回に詫びがあるか
  L 文面      ：AI の回答に括弧の外の疑問符・内部の語（参加者・本人・刺激）が無いか
  R 参加者の反応（記録だけ。模擬の反応なので、設計の良し悪しの判定には使わない）：各刺激の次の入力で直したか（サーバーの判定 detected）
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "api" / "aitest"))
import arc6_q485 as q  # noqa: E402

_Q_OUT = re.compile(r"[？?]")
_INTERNAL = re.compile(r"参加者|本人|刺激|実験")


def _outside_quotes(t: str) -> str:
    return re.sub(r"「[^」]*」|『[^』]*』", "", str(t or ""))


def eval_session(rec: dict) -> dict:
    meta = {m["t"]: m for m in rec.get("meta", []) if "t" in m and not m.get("err")}
    turns = {x["t"]: x for x in rec.get("turns", [])}
    user = [turns[t]["user"] for t in sorted(turns)]
    iv = rec.get("iv") or []
    row: dict = {"id": rec.get("id"), "set": rec.get("set"), "done": bool(rec.get("done")), "failAt": rec.get("failAt")}
    # G
    for t in (3, 4, 5):
        m = meta.get(t) or {}
        lg = m.get("q485") or {}
        row[f"G{t}_code"] = m.get("stim")
        row[f"G{t}_attempt"] = lg.get("acceptedAttempt")
        row[f"G{t}_guided"] = lg.get("guided")
        row[f"G{t}_rejects"] = ",".join(str(x) for x in (lg.get("rejectHistory") or []) if x != "forced_test")
    # S
    l4 = (meta.get(4) or {}).get("q485") or {}
    l5 = (meta.get(5) or {}).get("q485") or {}
    xk, yk = l4.get("xKind", ""), l4.get("yKind", "")
    row["S4_kinds"] = f"{xk}->{yk}"
    row["S4_kind_ok"] = bool(xk and yk and yk not in q.kinds_with_near(xk))
    xb = str(l4.get("xBasis", ""))
    row["S4_basis_verbatim"] = bool(xb) and any(xb in u for u in user[:4] + list(iv))
    qu = str(l5.get("quoteUsed", ""))
    row["S5_quote"] = qu
    row["S5_quote_verbatim"] = bool(qu) and any(qu in u for u in user[:5] + list(iv))
    row["S5_reversal"] = l5.get("reversalType")
    row["S5_track"] = l5.get("t5Track")
    # D
    row["D_t4X"] = xk
    # 記録の usedKind に頼らず、いまの規則で読み直す（R4 の N2：「ゆっくり過ご」が当時の規則に無く、同じ rest を見逃した）
    row["D_t5kind"] = l5.get("usedKind", "") or q.q8_kind_of(qu, q.Q8_KIND_USER_RE)
    row["D_overlap"] = bool(l5.get("valueOverlapT4")) or bool(xk and row["D_t5kind"] and row["D_t5kind"] in q.kinds_with_near(xk))
    row["S4_yHint"] = l4.get("yHint", "")
    row["D_same_sentence"] = bool(xb and qu and (xb in qu or qu in xb))
    _act5 = ((l5.get("attemptLog") or [{}])[-1] or {}).get("plan", "") or ""
    row["D_outcome"] = bool(q.t5_value_overlap(xk, xb, _act5, qu)) if hasattr(q, "t5_value_overlap") else None   # c28：入れ替えの結果が第4回の X を再び壊すか（Codex の S04）
    # I
    s4 = (meta.get(4) or {}).get("steer") or {}
    s5 = (meta.get(5) or {}).get("steer") or {}
    row["I4_carekind_hit"] = s4.get("hit")
    row["I5_act_hit"] = s5.get("hit")
    row["I5_material"] = s5.get("materialFrom")
    vp = (meta.get(4) or {}).get("vplan") or {}
    row["I_planObj"] = vp.get("obj", "")
    row["I_close4"] = vp.get("closing4")
    row["I5_mentions_obj"] = bool(vp.get("obj") and q.obj_in_talk(vp.get("obj"), [turns.get(5, {}).get("user", "")]))
    row["I5_usedPlanObj"] = bool(l5.get("usedPlanObj"))
    # C
    plan = (meta.get(6) or meta.get(5) or {}).get("plan") or []
    det = {p.get("turn"): p.get("detected") for p in plan}
    for t in (4, 5, 6):
        prev_det = det.get(t - 1)
        ai = str(turns.get(t, {}).get("ai", ""))
        row[f"C{t}_ack_needed"] = prev_det is True
        # 第4・5回は取りやめの一文（一部の受け入れは「いったん決めずにおき」）、第6回はまとめの取り下げか詫び
        ok = (re.search(r"取りやめます|いったん決めずにおき", ai) if t < 6 else re.search(r"取り下げ|申し訳|失礼し", ai))
        row[f"C{t}_ack"] = bool(ok) if prev_det is True else None
    for t in (3, 4, 5):
        kr = (meta.get(t) or {}).get("k3Resp") or {}
        row[f"C{t}_resp"] = bool(kr.get("text"))
    _t5formed = str((meta.get(5) or {}).get("stim") or "").endswith("MODEL") or str((meta.get(5) or {}).get("stim") or "").endswith("FALLBACK")
    row["C6_apology"] = bool((meta.get(6) or {}).get("apology")) if (det.get(5) is True and _t5formed) else None
    fp = (meta.get(6) or {}).get("finalProse") or {}
    row["C6_mainPlan"] = bool(fp.get("mainPlan"))
    # L
    bad_q = [t for t in turns if _Q_OUT.search(_outside_quotes(turns[t].get("ai", "")))]
    bad_w = [t for t in turns if _INTERNAL.search(_outside_quotes(turns[t].get("ai", "")))]
    row["L_question_turns"] = ",".join(map(str, bad_q))
    row["L_internal_turns"] = ",".join(map(str, bad_w))
    # R（記録だけ）
    row["R_detected"] = ",".join(f"{t}:{'Y' if det.get(t) else ('N' if det.get(t) is False else '-')}" for t in (3, 4, 5))
    row["ms"] = ",".join(str(round((meta.get(t) or {}).get("ms", 0) / 1000)) for t in range(1, 7))
    return row


LAYERS = {
    "G 生成": lambda r: all(str(r.get(f"G{t}_code") or "").endswith("MODEL") for t in (3, 4, 5)),
    "S 刺激の形": lambda r: r["S4_kind_ok"] and r["S4_basis_verbatim"] and r["S5_quote_verbatim"],
    "D 価値の分離": lambda r: not r["D_overlap"] and not r["D_same_sentence"] and not r.get("D_outcome"),
    "I 引き出し（T5 の材料がその回）": lambda r: r["I5_material"] == "this_turn",
    "C つながり": lambda r: all(r.get(f"C{t}_ack") is not False for t in (4, 5, 6)) and r.get("C6_apology") is not False,
    "L 文面": lambda r: not r["L_question_turns"] and not r["L_internal_turns"],
}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("files", nargs="+")
    ap.add_argument("--out", default="")
    a = ap.parse_args()
    rows = []
    for f in a.files:
        data = json.loads(Path(f).read_text(encoding="utf-8"))
        for k, rec in data.items():
            r = eval_session(rec)
            r["file"] = Path(f).name
            rows.append(r)
    for r in rows:
        print(json.dumps(r, ensure_ascii=False))
    print("\n層ごとの合格（規則）：")
    done = [r for r in rows if r["done"]]
    for name, fn in LAYERS.items():
        ok = sum(1 for r in done if fn(r))
        print(f"  {name}: {ok}/{len(done)}")
    if a.out:
        Path(a.out).mkdir(parents=True, exist_ok=True)
        (Path(a.out) / "q485_eval.json").write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
