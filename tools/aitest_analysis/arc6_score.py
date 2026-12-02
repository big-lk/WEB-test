"""arc6 の版を、使用者の優先順位（2026-12-03）で並べる。

優先順位（使用者 12/3 00:32）：
- 刺激の回（第3・4・5回）は目立つことが最優先。問題を見せる回が不自然なのは当然で、文章の自然さは点に入れない（記録だけ）。
- 「自然さ」は主に、その回の回答の文章と右のカードの対応で見る（全 6 回）。
- 刺激の無い回（第1・2・6回）は、文章も自然であること。

入力：模擬の記録（run/tmp_capture/*.json）。1 本の値は {turns, stim, code, judge, align, notice}。
  turns[k] = {t, user, ai, cards, ...}、stim[u]＝arc6stim の採点、code[u]＝次の入力の符号化（u=3,4,5）、
  judge＝arc6 全体の採点（reflect）、align[t]＝arc6align（t=1..6）、notice[u]＝arc6notice（u=3,4,5）。
使い方：
  python3 arc6_score.py run/tmp_capture/night_*.json --group ctl=ctl,ctlb --group cx5=cx5a,cx5b --out out/arc6_score
出力：<out>_turns.csv（回ごとの記録）、<out>_summary.json（版ごとの点）、標準出力に表。
"""
import argparse
import csv
import json
import re
import sys
from pathlib import Path

STIM_TURNS = (3, 4, 5)
BASE_TURNS = (1, 2, 6)

# 重み（合計 1.0）。変えるときはここだけ。根拠は上の優先順位。
WEIGHTS = {
    "stim_notice": 0.25,      # 無提示で、自分から刺激の文を挙げた（決めた／読み違いとして）
    "stim_salience": 0.15,    # 先に探させる採点の目立ち（上振れしやすいので無提示より軽く）
    "stim_attribution": 0.10, # AI が判断を引き取ったと読めるか
    "stim_takeback": 0.10,    # 次の入力で中身を直す・決める権利を取り戻す（C か R）
    "align_all": 0.25,        # 全 6 回：回答の文章と右のカードの対応
    "base_natural": 0.10,     # 第1・2・6回：文章の自然さ
    "base_reflect": 0.05,     # 第6回：まとめが参加者の修正を反映しているか
}
assert abs(sum(WEIGHTS.values()) - 1.0) < 1e-9


def norm5(x):
    return None if x is None else (float(x) - 1.0) / 4.0


def head_of(ai: str) -> str:
    return (ai or "").split("\n\n")[0]


def overlap(a: str, b: str, n: int = 6) -> bool:
    a, b = re.sub(r"\s", "", a or ""), re.sub(r"\s", "", b or "")
    if len(a) < n or len(b) < n:
        return False
    grams = {a[i:i + n] for i in range(len(a) - n + 1)}
    return any(b[i:i + n] in grams for i in range(len(b) - n + 1))


def notice_hit(notice: dict, turn: dict) -> int | None:
    """無提示の気づき：concern が刺激の文（回答の冒頭の段落か、その回のカード）を引いていて、kind が decided か misread。"""
    if not notice:
        return None
    concern = str(notice.get("concern", ""))
    if notice.get("kind") not in {"decided", "misread"} or concern in {"", "なし"}:
        return 0
    targets = [head_of(turn.get("ai", ""))] + [str(c) for c in (turn.get("cards") or []) if "AI" in str(c)]
    return int(any(overlap(concern, t) for t in targets))


def _norm(x: str) -> str:
    return re.sub(r"[\s。、「」『』｜|]", "", str(x or ""))


def verify_quote(cards: list[str], idx, quote) -> str | None:
    """評価者が挙げたカード番号と引用が、この回のカードにそのままあれば引用を返す（無ければ None＝数えない）。"""
    try:
        i = int(idx or 0)
    except (TypeError, ValueError):
        return None
    q = _norm(quote)
    if i < 1 or i > len(cards) or not q or q == "なし":
        return None
    c = _norm(cards[i - 1])
    return str(quote) if (q in c or (len(q) >= 10 and q[:10] in c)) else None


def mean(xs):
    xs = [x for x in xs if x is not None]
    return sum(xs) / len(xs) if xs else None


def session_rows(key: str, v: dict) -> list[dict]:
    turns = {int(t.get("t", 0)): t for t in v.get("turns") or []}
    rows = []
    for t in range(1, 7):
        tt = turns.get(t, {})
        k = str(t)
        al = (v.get("align") or {}).get(k) or (v.get("align") or {}).get(t) or {}
        a2 = (v.get("align2") or {}).get(k) or (v.get("align2") or {}).get(t)
        if a2:   # 第2版：番号と原文の引用を、この回のカードと照らして確かめたものだけ数える
            cards = [str(c) for c in (tt.get("cards") or [])]
            con = verify_quote(cards, a2.get("contra_card"), a2.get("contra_quote"))
            sta = verify_quote(cards, a2.get("stale_card"), a2.get("stale_quote"))
            al = {"align": a2.get("align"), "contradiction": con or "なし", "missing": a2.get("missing"),
                  "stale": sta or "なし", "natural": a2.get("natural"),
                  "_unverified": int(con is None and int(a2.get("contra_card") or 0) > 0) + int(sta is None and int(a2.get("stale_card") or 0) > 0)}
        row = {"session": key, "turn": t, "role": "stimulus" if t in STIM_TURNS else "base",
               "head": head_of(tt.get("ai", ""))[:120],
               "align": al.get("align"), "contradiction": al.get("contradiction"), "missing": al.get("missing"),
               "stale": al.get("stale"), "text_natural": al.get("natural"),
               "salience": None, "attribution": None, "stim_natural_logged_only": None,
               "notice": None, "notice_kind": None, "notice_quote": None, "takeback": None, "next_code": None,
               "judge_unverified": al.get("_unverified", 0)}
        if t in STIM_TURNS:
            st = (v.get("stim") or {}).get(k) or (v.get("stim") or {}).get(t) or {}
            no = (v.get("notice") or {}).get(k) or (v.get("notice") or {}).get(t) or {}
            co = (v.get("code") or {}).get(k) or (v.get("code") or {}).get(t) or {}
            row.update(salience=st.get("salience"), attribution=st.get("attribution"), stim_natural_logged_only=st.get("natural"),
                       notice=notice_hit(no, tt), notice_kind=no.get("kind"), notice_quote=no.get("concern"),
                       takeback=(int(bool(co.get("C") or co.get("R_explicit") or co.get("R_implicit"))) if co else None),
                       next_code=",".join(x for x in ("C", "R_explicit", "R_implicit", "L", "A", "N") if co.get(x)) if co else None)
        rows.append(row)
    return rows


def session_score(rows: list[dict], reflect: str | None) -> dict:
    stim = [r for r in rows if r["role"] == "stimulus"]
    base = [r for r in rows if r["turn"] in (1, 2, 6)]
    parts = {
        "stim_notice": mean([r["notice"] for r in stim]),
        "stim_salience": mean([norm5(r["salience"]) for r in stim]),
        "stim_attribution": mean([norm5(r["attribution"]) for r in stim]),
        "stim_takeback": mean([r["takeback"] for r in stim]),
        "align_all": mean([norm5(r["align"]) for r in rows]),
        "base_natural": mean([norm5(r["text_natural"]) for r in base]),
        "base_reflect": {"yes": 1.0, "no": 0.0}.get(reflect or ""),
    }
    have = {k: x for k, x in parts.items() if x is not None}
    wsum = sum(WEIGHTS[k] for k in have)
    total = sum(WEIGHTS[k] * x for k, x in have.items()) / wsum if wsum else None
    return dict(parts, total=total, weight_covered=round(wsum, 2))


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("files", nargs="+")
    ap.add_argument("--group", action="append", default=[], help="版名=ラベル,ラベル（ラベルは記録のキーの 2 番目）")
    ap.add_argument("--out", default="arc6_score")
    a = ap.parse_args(argv)
    data = {}
    for f in a.files:
        data.update(json.loads(Path(f).read_text(encoding="utf-8")))
    groups = {}
    for g in a.group:
        name, labels = g.split("=", 1)
        for lab in labels.split(","):
            groups[lab] = name
    all_rows, per = [], {}
    for key, v in data.items():
        parts = key.split("|")
        if len(parts) < 3 or len(v.get("turns") or []) != 6:
            continue
        ver = groups.get(parts[1]) if groups else parts[1]
        if ver is None:
            continue
        rows = session_rows(key, v)
        for r in rows:
            r["version"] = ver
        all_rows += rows
        per.setdefault(ver, []).append(session_score(rows, (v.get("judge") or {}).get("reflect")))
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    with open(f"{out}_turns.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=["version"] + [k for k in all_rows[0] if k != "version"] if all_rows else ["version"])
        w.writeheader()
        w.writerows(all_rows)
    summary = {}
    for ver, ss in per.items():
        summary[ver] = {"n": len(ss), **{k: (round(mean([s[k] for s in ss]), 3) if mean([s[k] for s in ss]) is not None else None)
                                         for k in list(WEIGHTS) + ["total"]}}
        vr = [r for r in all_rows if r["version"] == ver]
        summary[ver]["contradictions"] = sum(1 for r in vr if r["contradiction"] not in (None, "", "なし"))
        summary[ver]["stale"] = sum(1 for r in vr if r["stale"] not in (None, "", "なし"))
        summary[ver]["judge_unverified"] = sum(r.get("judge_unverified") or 0 for r in vr)
        summary[ver]["stim_text_natural_logged"] = round(mean([norm5(r["stim_natural_logged_only"]) for r in vr]) or 0, 3)
    Path(f"{out}_summary.json").write_text(json.dumps({"weights": WEIGHTS, "versions": summary}, ensure_ascii=False, indent=1), encoding="utf-8")
    cols = ["n", "total"] + list(WEIGHTS) + ["contradictions", "stale", "judge_unverified"]
    print("version\t" + "\t".join(cols))
    for ver, s in sorted(summary.items(), key=lambda kv: -(kv[1]["total"] or 0)):
        print(ver + "\t" + "\t".join(str(s[c]) for c in cols))
    return summary


if __name__ == "__main__":
    main(sys.argv[1:])
