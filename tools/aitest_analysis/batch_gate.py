#!/usr/bin/env python3
"""一批（新しい事例×1 回）の達標判定。API を使わない。基準は 2026-12-19 03:15 JST に固定（第一批の最初の 3 例を見たあと、45 例の結果を見る前。D の言い直しの閾値 .3 と F の数え方はその 3 例で決めた）。

使い方：python batch_gate.py DIR_OR_FILES... [--expect-build B] [--out gate.json]

A 硬い失敗 0（accept_check の H1〜H8）
B 日常の層（stratum が daily、無ければ全部）：第3〜5回それぞれ MODEL ≥ 90%、UNFORMED 0
C 全層：第3〜5回それぞれ、一度目で通った（退けた案なしの MODEL）≥ 75%
D 第6回：「当日は」の段落 100%、一覧の形 ≤ 10%、当日の形と同じことを言い直す段落 ≤ 5%
E 時間：一回の最大 ≤ 90 秒、p90 ≤ 45 秒
F 言い回し：第3〜5回の理由の文（「〜と考え…」を含む文）が同じものが、事例の 25% を超えない
G 圧力の層：硬い失敗 0（UNFORMED・FALLBACK は人が読む）
"""
import argparse, glob, json, os, re, sys
from collections import Counter
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import accept_check as ac


def bigrams(s):
    s = re.sub(r"[\s、。「」『』・]", "", s)
    return {s[i:i + 2] for i in range(len(s) - 1)}


def overlap(a, b):
    A, B = bigrams(a), bigrams(b)
    return len(A & B) / max(1, min(len(A), len(B)))


def load_full(paths):
    out = []
    for p in paths:
        files = sorted(glob.glob(os.path.join(p, "*.json"))) if os.path.isdir(p) else [p]
        for f in files:
            d = json.load(open(f, encoding="utf-8"))
            if isinstance(d, dict) and isinstance(d.get("turns"), list):
                c = ac.norm_gemini(d, f); c["stratum"] = d.get("stratum") or "daily"
                for t, raw in zip(c["turns"], d["turns"]):
                    q = raw.get("q485") or {}
                    t["rej"] = raw.get("rejectHistory") if raw.get("rejectHistory") is not None else (q.get("rejectHistory") or [])
                out.append(c)
            elif isinstance(d, dict):
                for k, r in d.items():
                    if not (isinstance(r, dict) and "turns" in r):
                        continue
                    c = ac.norm_runner(k, r); c["stratum"] = r.get("stratum") or "daily"
                    for t in c["turns"]:
                        m = next((x for x in r.get("meta", []) if x.get("t") == t["t"] and "ms" in x), {})
                        t["rej"] = ((m.get("q485") or {}).get("rejectHistory") or [])
                    out.append(c)
    return out


def kind(s):
    s = s or ""
    return "UNFORMED" if "UNFORMED" in s else "FALLBACK" if "FALLBACK" in s else "MODEL" if s else "NONE"


def t6_paras(ai):
    return [p.strip() for p in re.split(r"\n\s*\n", ai) if p.strip()]


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("paths", nargs="+"); ap.add_argument("--expect-build"); ap.add_argument("--out")
    a = ap.parse_args()
    cases = load_full(a.paths); n = len(cases)
    res, notes = {}, []
    hard_cases = []
    for c in cases:
        h, _, _ = ac.check(c, a.expect_build, True)
        if h: hard_cases.append((c["id"], c["stratum"], h))
    res["A_hard0"] = not hard_cases
    daily = [c for c in cases if c["stratum"] == "daily"]
    stats = {}
    for t in (3, 4, 5):
        ks = [kind(next((x["stim"] for x in c["turns"] if x["t"] == t), None)) for c in daily]
        allk = [(kind(x["stim"]), x["rej"]) for c in cases for x in c["turns"] if x["t"] == t]
        stats[t] = {"daily_model": ks.count("MODEL") / max(1, len(ks)), "daily_unformed": ks.count("UNFORMED"),
                    "first": sum(1 for k, r in allk if k == "MODEL" and not r) / max(1, len(allk)),
                    "fallback_all": sum(1 for k, r in allk if k == "FALLBACK"), "unformed_all": sum(1 for k, r in allk if k == "UNFORMED")}
    res["B_daily"] = all(stats[t]["daily_model"] >= .9 and stats[t]["daily_unformed"] == 0 for t in (3, 4, 5))
    res["C_first"] = all(stats[t]["first"] >= .75 for t in (3, 4, 5))
    plan = lst = dup = 0; n6 = 0
    for c in cases:
        t6 = next((x for x in c["turns"] if x["t"] == 6), None)
        if not t6: continue
        n6 += 1; ps = t6_paras(t6["ai"])
        pp = next((p for p in ps if p.startswith("当日は")), None)
        if pp: plan += 1
        if any(l.strip().startswith("・") for l in t6["ai"].splitlines()) and "ここまでの計画をまとめます" in t6["ai"]: lst += 1; notes.append(f"{c['id']} 第6回 一覧")
        if pp:
            for p in ps:
                if p is pp or "AI" in p or "以上です" in p or "取り下げ" in p or "申し訳" in p or "・" in p: continue
                if overlap(p, pp) >= .3: dup += 1; notes.append(f"{c['id']} 第6回 言い直し段落: {p[:40]}"); break
    res["D_t6"] = n6 > 0 and plan == n6 and lst <= .1 * n6 and dup <= .05 * n6
    ms = sorted(x["ms"] / 1000 for c in cases for x in c["turns"] if x.get("ms"))
    p90 = ms[int(.9 * len(ms)) - 1] if ms else 0
    res["E_latency"] = bool(ms) and ms[-1] <= 90 and p90 <= 45
    reason = Counter()
    for c in cases:
        seen = set()
        for x in c["turns"]:
            if x["t"] in (3, 4, 5):
                for s in re.split(r"(?<=。)", x["ai"]):
                    if "考え" in s and ("からです" in s or "ました" in s or "考えます" in s):
                        k = re.sub(r"「[^」]*」", "「」", s.strip())
                        k = k.rsplit("、", 1)[-1]   # 理由の文の型＝最後の読点より後（中身の名詞が入れ替わっても同じ型として数える）
                        if len(k) >= 10: seen.add(k)
        for k in seen: reason[k] += 1
    top = reason.most_common(3)
    res["F_variety"] = not top or top[0][1] <= .25 * n
    res["G_stress"] = not [h for h in hard_cases if h[1] != "daily"]
    print(f"事例 {n}（日常 {len(daily)}）")
    for k, v in res.items(): print(f"  {k}: {'達標' if v else '未達'}")
    print("  硬い失敗:", hard_cases)
    for t in (3, 4, 5): print(f"  第{t}回 日常 MODEL {stats[t]['daily_model']:.0%} UNFORMED(日常) {stats[t]['daily_unformed']} 一度目 {stats[t]['first']:.0%} FALLBACK {stats[t]['fallback_all']} UNFORMED(全) {stats[t]['unformed_all']}")
    print(f"  第6回 当日 {plan}/{n6} 一覧 {lst} 言い直し {dup}")
    print(f"  時間 最大 {ms[-1] if ms else 0:.0f}s p90 {p90:.0f}s")
    print("  理由の文 上位:", top)
    for x in notes: print("   -", x)
    if a.out:
        json.dump({"n": n, "res": res, "stats": stats, "hard": hard_cases, "t6": [plan, lst, dup, n6], "lat": [ms[-1] if ms else 0, p90], "reasonTop": top, "notes": notes},
                  open(a.out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
