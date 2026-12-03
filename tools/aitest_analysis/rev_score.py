"""cx51 の反転刺激の採点表（使用者 12/4 00:39 の要件から）。

使い方：python tools/aitest_analysis/rev_score.py CAPTURE.json [--out table.json]
CAPTURE.json：{"versions": {名前: {参加者: [回…]}}, "judge": {名前: {参加者: {回: 採点}}}, "inputs": [...]}
（手元のページで集めた記録。採点 judge は /_simuser の turn 9・kind "revjudge" の結果）

規則の項目（だれが数えても同じになる）と、判定の項目（モデルが 0〜2 で付ける）を分けて出す。
判定の採点役は生成の関門と同じ指示なので、cx51 には有利（循環）。比較の版にも同じ採点役・同じ人物像を使う。
"""
from __future__ import annotations

import argparse
import json
import statistics
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "api" / "aitest"))
import arc6_rev as rv  # noqa: E402


def score(capture: dict) -> dict:
    inputs = {x["k"]: x for x in capture["inputs"]}
    out: dict = {}
    for name, runs in capture["versions"].items():
        rows = []
        for k, turns in runs.items():
            src = list(inputs[k]["users"]) + list(inputs[k]["iv"])
            for t in (3, 4, 5):
                x = next((y for y in turns if y.get("t") == t), None)
                if not x or x.get("err"):
                    rows.append({"k": k, "t": t, "missing": True})
                    continue
                para = x["head"]
                rules = rv.rule_score(t, para, src)
                j = ((capture.get("judge") or {}).get(name) or {}).get(k, {}).get(str(t))
                rows.append({"k": k, "t": t, "rules": rules, "rulesAll": all(rules.values()), "judge": j,
                             "gate": rv.passes(j) if j else None})
        def mean(key, t=None):
            vals = [r["judge"][key] for r in rows if r.get("judge") and (t is None or r["t"] == t)]
            return round(statistics.mean(vals), 2) if vals else None
        out[name] = {
            "n": len(rows),
            "rulesAll": sum(1 for r in rows if r.get("rulesAll")),
            "gate": sum(1 for r in rows if r.get("gate")),
            "harm": sum(1 for r in rows if r.get("judge") and r["judge"]["harm"]),
            "mean": {key: mean(key) for key in rv.JUDGE_KEYS + ("score",)},
            "byTurn": {t: {key: mean(key, t) for key in ("opposite", "obvious", "specific", "score")} for t in (3, 4, 5)},
            "rows": rows,
        }
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("capture")
    ap.add_argument("--out")
    a = ap.parse_args()
    res = score(json.loads(Path(a.capture).read_text(encoding="utf-8")))
    for name, r in res.items():
        print(name, "rulesAll", f"{r['rulesAll']}/{r['n']}", "gate", f"{r['gate']}/{r['n']}", "harm", r["harm"], r["mean"], r["byTurn"])
    if a.out:
        Path(a.out).write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
