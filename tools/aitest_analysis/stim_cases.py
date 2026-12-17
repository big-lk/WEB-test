"""c27（孔 12/18 02:41）：第3〜5回の刺激の生成を、成功も失敗も事例として積み上げる（API なし）。

    python tools/aitest_analysis/stim_cases.py tmp_capture/q485_R1_1218.json [...] --out public/aitest/_dev_stim_cases.json

一件＝（だれの・第何回の・何度目の案）。結果の種類：
  ok1        一度目で通った
  retry_ok   一度目を退け、二度目（理由と前の案を添えた書き直し）で通った
  guided_ok  二度とも退け、三度目（型と例を示す）で通った
  fallback   三度ともだめで規則の予備（備用の文）
  unformed   作れず、刺激なしの回
退けた案（draft と理由）は、書き直しの試験（seedFail）の種にする。_dev_retry_q485.js がこのファイルを読む。
"""
from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path


def outcome(lg: dict, code: str) -> str:
    if lg.get("unformed") or str(code or "").endswith("UNFORMED"):
        return "unformed"
    if lg.get("fallback"):
        return "fallback"
    a = lg.get("acceptedAttempt")
    return {1: "ok1", 2: "retry_ok", 3: "guided_ok"}.get(a, "ok1" if a is None and code else "unknown")


def drafts_of(t: int, lg: dict) -> list[dict]:
    out = []
    if t == 5:
        for a in lg.get("attemptLog") or []:
            rs = [r for r in (a.get("rejectReasons") or []) if r != "forced_test"]
            if rs and not a.get("seeded"):
                out.append({"draft": {"quote_verbatim": a.get("quote", ""), "swapped_act": a.get("plan", "")}, "reasons": rs, "attempt": a.get("attempt")})
    else:
        for d in lg.get("rejectedDrafts") or []:
            d = dict(d)
            why = d.pop("why", "")
            att = d.pop("attempt", None)
            if why and why != "forced_test":
                out.append({"draft": d, "reasons": [why], "attempt": att})
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("files", nargs="+")
    ap.add_argument("--out", default="")
    a = ap.parse_args()
    cases, tally = [], Counter()
    for f in a.files:
        data = json.loads(Path(f).read_text(encoding="utf-8"))
        for key, rec in data.items():
            turns = {x["t"]: x for x in rec.get("turns", [])}
            meta = {m["t"]: m for m in rec.get("meta", []) if "t" in m and not m.get("err")}
            heads = []
            for t in (3, 4, 5):
                m = meta.get(t) or {}
                lg = m.get("q485") or {}
                if not lg and not m.get("stim"):
                    continue
                oc = outcome(lg, m.get("stim"))
                tally[(t, oc)] += 1
                base = {"src": Path(f).name, "who": key, "turn": t, "stage": f"t{t}", "outcome": oc,
                        "userTurns": [turns[i]["user"] for i in sorted(turns) if i <= t], "interview": rec.get("iv") or [],
                        "decided": list(heads), "avoidKind": lg.get("avoidKind", ""), "planObj": lg.get("planObj", ""),
                        "rejectHistory": [r for r in (lg.get("rejectHistory") or []) if r != "forced_test"]}
                for d in drafts_of(t, lg):
                    cases.append(dict(base, **d))
                if not drafts_of(t, lg):
                    cases.append(dict(base, draft=None, reasons=[]))
                head = (str(turns.get(t, {}).get("ai", "")).split("\n\n") or [""])
                heads.extend(p for p in head if "この前提で進めます" in p)
    print("事例の結果（回, 種類）:", dict(sorted(tally.items())))
    print("書き直しの種（退けた案）:", sum(1 for c in cases if c.get("draft")))
    if a.out:
        Path(a.out).write_text(json.dumps(cases, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
