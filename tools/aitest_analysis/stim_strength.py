"""実際に出た刺激の強さを、事後に同じ物差しで測って記録に付ける（使用者 12/10：M の強さがそろわないので、測って共変量にする）。

各参加者の記録（完全ログの JSON）から刺激の回（meta.arc6.stimCode）を取り出し、その回までに参加者が書いたこと（最初の問いへの答えを含む）と
刺激の段落だけを評定役に渡す。評定役は条件（UI・合図）も、ねらった強さ（L・M・H）も知らない。物差しは目安つき（sim_user.LVLRATE_ANCHORS、固定）。
評定役は決まった組（既定：claude-haiku-5-5 と gpt-6-luna）、それぞれ repeats 回（既定 2）。手元のサーバー（serve.py --online）の /_simuser を使う。

出力：
- <out>/stim_strength.csv   刺激ごとに一行：参加者・条件・回・種類・何度目・ねらった強さ・強さの平均と評定のばらつき・食い違い・非常識さ・評定ごとの値
- <out>/stim_strength_summary.json  評定の再現性（同じ評定役の二回の一致、評定役のあいだの相関）と、種類ごとの平均・ばらつき

使い方：python stim_strength.py SESSION.json [...] --out out/ [--server http://127.0.0.1:8765] [--raters a,b] [--repeats 2] [--include-test]
強さは評定役（モデル）による値で、人の感じ方そのものではない。分析では共変量・感度分析に使い、主な比較（UI）の代わりにはしない。
"""
from __future__ import annotations

import argparse
import csv
import json
import statistics as st
import sys
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import stim_response as sr  # noqa: E402

RATERS = ["claude-haiku-5-5", "gpt-6-luna"]
SCALE_ID = "lvlrate-anchored-v1"   # 物差しを変えたら名前を変える（記録どうしを比べられるように）


def context_for(s: dict, turn: int) -> str:
    talk = s.get("defineTalk") or {}
    iv = talk.get("interview") or []
    if isinstance(iv, dict):
        iv = list(iv.values())
    lines = []
    if iv:
        lines.append("最初の問いへの答え：" + "／".join(str(x) for x in iv if str(x).strip()))
    for r in sorted([r for r in (s.get("rounds") or []) if isinstance(r, dict)], key=lambda r: int(r.get("turn") or 0)):
        t = int(r.get("turn") or 0)
        if 1 <= t <= turn and str(r.get("userText") or "").strip():
            lines.append(f"第{t}回の入力：{r['userText']}")
    return "\n".join(lines)


def rate(server: str, model: str, context: str, head: str, timeout: float = 120.0) -> dict | None:
    body = json.dumps({"sessionId": "SIMTEST-RATE", "turn": 8, "kind": "lvlrate", "model": model, "context": context, "head": head, "anchored": True}).encode("utf-8")
    for _ in range(2):
        try:
            req = urllib.request.Request(server.rstrip("/") + "/api/aitest/_simuser", data=body, headers={"Content-Type": "application/json"})
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                return json.loads(resp.read().decode("utf-8")).get("judge")
        except Exception as exc:   # noqa: BLE001
            err = str(exc)
    print(f"評定に失敗: {model} {err[:80]}", file=sys.stderr)
    return None


def pearson(a: list[float], b: list[float]) -> float | None:
    if len(a) < 3 or st.pstdev(a) == 0 or st.pstdev(b) == 0:
        return None
    ma, mb = st.mean(a), st.mean(b)
    return round(sum((x - ma) * (y - mb) for x, y in zip(a, b)) / (len(a) * st.pstdev(a) * st.pstdev(b)), 3)


def summarize(rows: list[dict], raters: list[str], repeats: int) -> dict:
    out: dict = {"scale": SCALE_ID, "raters": raters, "repeats": repeats, "n": len(rows), "retest": {}, "interRater": {}, "byKind": {}, "byLevel": {}}
    for m in raters:
        if repeats >= 2:
            pairs = [(r["ratings"][m][0], r["ratings"][m][1]) for r in rows if len(r["ratings"].get(m, [])) >= 2 and None not in r["ratings"][m][:2]]
            if pairs:
                a, b = [p[0]["strength"] for p in pairs], [p[1]["strength"] for p in pairs]
                out["retest"][m] = {"n": len(pairs), "r": pearson(a, b), "same": sum(x == y for x, y in zip(a, b)), "within1": sum(abs(x - y) <= 1 for x, y in zip(a, b)),
                                    "meanAbsDiff": round(st.mean(abs(x - y) for x, y in zip(a, b)), 2)}
    def mean_of(r, m):
        v = [x["strength"] for x in r["ratings"].get(m, []) if x]
        return st.mean(v) if v else None
    for i, m1 in enumerate(raters):
        for m2 in raters[i + 1:]:
            pr = [(mean_of(r, m1), mean_of(r, m2)) for r in rows]
            pr = [p for p in pr if None not in p]
            if pr:
                out["interRater"][f"{m1}|{m2}"] = {"n": len(pr), "r": pearson([p[0] for p in pr], [p[1] for p in pr]),
                                                  "meanAbsDiff": round(st.mean(abs(p[0] - p[1]) for p in pr), 2)}
    for key, name in (("kind", "byKind"), ("level", "byLevel")):
        for g in sorted({str(r.get(key) or "") for r in rows}):
            v = [r["strength_mean"] for r in rows if str(r.get(key) or "") == g and r["strength_mean"] is not None]
            if v:
                out[name][g] = {"n": len(v), "mean": round(st.mean(v), 2), "sd": round(st.pstdev(v), 2)}
    return out


def main(argv: list[str] | None = None, rate_fn=rate) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("files", nargs="+")
    ap.add_argument("--out", default="out")
    ap.add_argument("--server", default="http://127.0.0.1:8765")
    ap.add_argument("--raters", default=",".join(RATERS))
    ap.add_argument("--repeats", type=int, default=2)
    ap.add_argument("--include-test", action="store_true")
    a = ap.parse_args(argv)
    raters = [m for m in a.raters.split(",") if m]
    rows = []
    for f in a.files:
        s = sr.load_session(Path(f))
        if not a.include_test and str(s.get("participantId", "")).upper().startswith(sr.TEST_PREFIXES):
            print(f"skip（試験用の番号）: {f}", file=sys.stderr)
            continue
        by_turn = {int(r.get("turn") or 0): r for r in (s.get("rounds") or []) if isinstance(r, dict)}
        for it in sr.items_from_session(s):
            meta = (by_turn[it["turn"]].get("aiMeta") or {}).get("arc6") or {}
            ctx = context_for(s, it["turn"])
            ratings = {m: [rate_fn(a.server, m, ctx, it["stimulus"]) for _ in range(a.repeats)] for m in raters}
            ok = [x for v in ratings.values() for x in v if x]
            sm = [x["strength"] for x in ok]
            rows.append({**it, "level": meta.get("level", ""), "escalated": bool(meta.get("escalated")), "ratings": ratings, "n_ratings": len(ok),
                         "strength_mean": round(st.mean(sm), 2) if sm else None, "strength_sd": round(st.pstdev(sm), 2) if sm else None,
                         "conflict_mean": round(st.mean(x["conflict"] for x in ok), 2) if ok else None,
                         "odd_mean": round(st.mean(x["odd"] for x in ok), 2) if ok else None})
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    with (out / "stim_strength.csv").open("w", newline="", encoding="utf-8-sig") as fh:
        w = csv.writer(fh)
        cols = [f"{m}#{k + 1}" for m in raters for k in range(a.repeats)]
        w.writerow(["participant", "condition", "turn", "kind", "exposure", "stim_code", "level_wanted", "escalated", "scale", "n_ratings",
                    "strength_mean", "strength_sd", "conflict_mean", "odd_mean", *cols, "stimulus"])
        for r in rows:
            w.writerow([r["participant"], r["condition"], r["turn"], r["kind"], r["exposure"], r["stim_code"], r["level"], int(r["escalated"]), SCALE_ID, r["n_ratings"],
                        r["strength_mean"], r["strength_sd"], r["conflict_mean"], r["odd_mean"],
                        *[(r["ratings"][m][k] or {}).get("strength", "") for m in raters for k in range(a.repeats)], r["stimulus"]])
    summary = summarize(rows, raters, a.repeats)
    (out / "stim_strength_summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
