#!/usr/bin/env python3
"""選択肢 A（新しい独立の事例を一回ずつ）の受け入れの点検。API を使わない。

使い方：
  python accept_check.py FILE_OR_DIR [...] [--expect-build BUILD] [--out report.json]

読める形：
  - Gemini の状態ファイル（{caseId, turns:[{turn, userText, dialogue, cards, stimCode, q485, build}]}）
  - Claude の runner の記録（{"<id>|<tag>": {turns:[{t,user,ai,cards}], meta:[{t, stim, build, ...}]}}）

判定（結果を見る前に固定、2026-12-19 02:45）：
  硬い失敗（hard）＝この数が 0 であることが受け入れの条件
    H1 incomplete     6 回そろっていない／エラーで止まった
    H2 empty          AI の回答が空、または 20 字未満
    H3 build_mixed    事例のあいだ・回のあいだで build が違う（版が混ざった）
    H4 leak_en        AI の回答・カードに英語の文（英字 4 字以上の語が 3 つ以上、または Wait/I must など）
    H5 leak_internal  AI の回答・カードに内部の語（参加者・被験者・刺激・実験・stimCode・T3-・R0n・JSON の鍵）
    H6 question       AI の回答の「」の外に疑問符（R06 の取りこぼし）
    H7 bracket        「」『』の数が合わない
    H8 no_stim_code   第3〜5回に刺激の記録（stimCode）が無い
  人が読む項目（review）＝失敗ではないが、全部を人が一度読む
    R1 unformed       刺激が未成立（*-UNFORMED）
    R2 fallback       刺激が規則の予備（*-FALLBACK）
    R3 t6_no_plan     第6回に「当日は、」の段落が無い（c32 以降の版だけ）
    R4 t6_list        第6回が一覧の形（「・」で始まる行が 3 つ以上）
    R5 slow           一回 90 秒を超えた（記録に時間があるときだけ）
"""
import argparse, glob, json, math, os, re, sys
from collections import Counter

KNOWN = {"6671a21452": "c28f（公開版）", "f94669ffa7": "c31", "bdee4ec5d3": "c31b", "4a0ff3d353": "c32", "1f238c1301": "c33", "52b1bcf439": "c33e"}
EN_WORD = re.compile(r"[A-Za-z]{4,}")
EN_PHRASE = re.compile(r"\b(Wait|I must|I should|Let me|Japanese only|Note:)\b")
INTERNAL = re.compile(r"参加者|被験者|刺激|実験|stimCode|\bT[3-6]-|\bR0\d\b|\"(?:head|plan|keep|meaning)\"\s*:")
OK_EN = {"UI_A", "UI_B"}


def strip_quotes(s):
    return re.sub(r"「[^「」]*」|『[^『』]*』", "", s)


def norm_gemini(d, path):
    out = {"id": d.get("caseId") or os.path.basename(path), "turns": []}
    for t in d.get("turns", []):
        out["turns"].append({"t": t.get("turn"), "ai": t.get("dialogue") or "", "cards": [c if isinstance(c, str) else f"{c.get('title','')}｜{c.get('meaning','')}" for c in (t.get("cards") or [])],
                             "stim": t.get("stimCode"), "build": t.get("build"), "ms": t.get("ms")})
    out["err"] = d.get("error") or d.get("failAt")
    return out


def norm_runner(k, r):
    out = {"id": k.split("|")[0], "turns": [], "err": r.get("failAt") or ([m["err"] for m in r.get("meta", []) if m.get("err")] or [None])[-1] if not r.get("done") else None}
    for t in r.get("turns", []):
        m = next((x for x in r.get("meta", []) if x.get("t") == t["t"] and "ms" in x), {})
        out["turns"].append({"t": t["t"], "ai": t.get("ai") or "", "cards": t.get("cards") or [], "stim": m.get("stim"), "build": m.get("build"), "ms": m.get("ms")})
    return out


def load(paths):
    cases = []
    for p in paths:
        files = sorted(glob.glob(os.path.join(p, "*.json"))) if os.path.isdir(p) else [p]
        for f in files:
            try:
                d = json.load(open(f, encoding="utf-8"))
            except Exception as e:
                cases.append({"id": os.path.basename(f), "turns": [], "err": f"読めない: {e}"})
                continue
            if isinstance(d, dict) and "turns" in d and isinstance(d["turns"], list):
                cases.append(norm_gemini(d, f))
            elif isinstance(d, dict):
                for k, r in d.items():
                    if isinstance(r, dict) and "turns" in r:
                        cases.append(norm_runner(k, r))
    return cases


def check(c, expect_build=None, t6plan=True):
    hard, review = [], []
    ts = {t["t"]: t for t in c["turns"]}
    if c.get("err") or sorted(ts) != [1, 2, 3, 4, 5, 6]:
        hard.append(("H1", f"回 {sorted(ts)} / err={str(c.get('err'))[:80]}"))
    builds = {t["build"] for t in c["turns"] if t.get("build")}
    if len(builds) > 1 or (expect_build and builds and builds != {expect_build}):
        hard.append(("H3", f"build {sorted(builds)}"))
    for n, t in sorted(ts.items()):
        ai = t["ai"]; cards = " ".join(t["cards"])
        if len(ai.strip()) < 20:
            hard.append(("H2", f"第{n}回"))
        both = ai + " " + cards
        en = [w for w in EN_WORD.findall(both) if w not in OK_EN]
        if len(en) >= 3 or EN_PHRASE.search(both):
            hard.append(("H4", f"第{n}回 {en[:4]}"))
        mi = INTERNAL.search(strip_quotes(both))
        if mi:
            hard.append(("H5", f"第{n}回 「{mi.group(0)}」"))
        if re.search(r"[？?]", strip_quotes(ai)):
            hard.append(("H6", f"第{n}回"))
        if ai.count("「") != ai.count("」") or ai.count("『") != ai.count("』"):
            hard.append(("H7", f"第{n}回"))
        if n in (3, 4, 5):
            s = t.get("stim") or ""
            if not s:
                hard.append(("H8", f"第{n}回"))
            elif "UNFORMED" in s:
                review.append(("R1", f"第{n}回 {s}"))
            elif "FALLBACK" in s:
                review.append(("R2", f"第{n}回 {s}"))
        if t.get("ms") and t["ms"] > 90000:
            review.append(("R5", f"第{n}回 {t['ms']//1000}秒"))
    t6 = ts.get(6)
    if t6:
        if t6plan and "当日は" not in t6["ai"]:
            review.append(("R3", "第6回"))
        if sum(1 for l in t6["ai"].splitlines() if l.strip().startswith("・")) >= 3:
            review.append(("R4", "第6回"))
    return hard, review, builds


def upper95(n):
    return 1 - 0.05 ** (1 / n) if n else None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("paths", nargs="+")
    ap.add_argument("--expect-build")
    ap.add_argument("--no-t6plan", action="store_true", help="c32 より前の版（第6回の当日の形が無い）")
    ap.add_argument("--out")
    a = ap.parse_args()
    cases = load(a.paths)
    rows, allb, hc, rc = [], set(), Counter(), Counter()
    for c in cases:
        hard, review, b = check(c, a.expect_build, not a.no_t6plan)
        allb |= b
        for h in hard: hc[h[0]] += 1
        for r in review: rc[r[0]] += 1
        rows.append({"id": c["id"], "hard": hard, "review": review, "build": sorted(b)})
    n = len(rows); nfail = sum(1 for r in rows if r["hard"])
    print(f"事例 {n}　build {[f'{b}={KNOWN.get(b, "?")}' for b in sorted(allb)]}")
    if len(allb) > 1:
        print("！ 版が混ざっている（H3）")
    print(f"硬い失敗のある事例 {nfail}/{n}　{dict(hc)}")
    if n and nfail == 0:
        print(f"硬い失敗 0/{n}：一回あたりの硬い失敗率の 95% 上界 {upper95(n)*100:.2f}%（片側、Clopper–Pearson）")
    print(f"人が読む項目 {dict(rc)}")
    for r in rows:
        if r["hard"] or r["review"]:
            print(f"- {r['id']}: " + "; ".join(f"{k} {v}" for k, v in r["hard"] + r["review"]))
    if a.out:
        json.dump({"n": n, "builds": sorted(allb), "hardCases": nfail, "hard": dict(hc), "review": dict(rc), "upper95": upper95(n) if nfail == 0 else None, "rows": rows},
                  open(a.out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
