#!/usr/bin/env python3
"""最終検収（c34 を凍結して一度だけ）。基準は結果を見る前に固定（2026-12-19 20:40）。

外部の審査（12/19 夜、検定力の指摘）を受けた形：
- 合否は一つだけ：硬い失敗（accept_check.py の H1〜H8）が 0/n、かつ n ≥ 60（片側 95% 上界 4.87% 以下）。
- 一度目で通る割合・MODEL の割合などは合算で記録するだけで、合否に使わない（30 件の批の合否はほぼ偶然で決まるため）。
- 第3〜5回の強さは連続の点数のまま、同じ参加者の入力で c34 と c28f を対で比べる（記述と 95% 区間。合否には使わない）。
- 「壊れて見える」は自動では数えず、評定役の意見が分かれた刺激を人が盲検で読む表にする。

サブコマンド（API を使うのは rate だけ。手元のサーバー serve.py --online の /_simuser を呼ぶ）：
  gate   CAPTURE.json [...] --expect-build BUILD [--n-min 60]      合否と、記録だけの合算値
  script CAPTURE.json --out script.json                           c28f で再生する台本（面接の答え＋6 回の入力）
  rate   CAPTURE.json [...] --label c34 --out rated_c34.csv [--server URL] [--raters a,b] [--repeats 2]
  paired rated_c34.csv rated_c28f.csv [--out paired.json]        同じ参加者×回の対の比較と、段の順
  blind  rated_c34.csv rated_c28f.csv --out blind.csv --key key.json   評定役の意見が分かれた刺激の盲検の表

注意：c28f の再生では、第4〜6回の入力は c34 の回答を読んで書かれたもの。第3回の刺激（面接と第1〜3回の入力だけで決まる）が最もきれいな対になる。
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import random
import statistics as st
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import accept_check as ac  # noqa: E402
from stim_response import first_paragraph  # noqa: E402

FROZEN_AT = "2026-12-19 20:40"
N_MIN = 60
IVL = ["相手", "最近の食事", "いい時間だった瞬間", "気をつかうとき", "作ってみたいもの", "よく出る話題・口ぐせ"]
RATERS = ["gpt-6-luna", "gpt-6.1-terra"]   # Anthropic の残高が無いときの組（異なる会社の評者ではない）


def from_gemini(d):
    """Gemini の事例ファイル（{caseId, interview, turns:[{turn, userText, dialogue, stimCode, build, ms}]}）を runner の形にそろえる。"""
    iv = d.get("interview") or []
    if isinstance(iv, dict):
        iv = [iv.get(k, "") for k in IVL] if any(k in iv for k in IVL) else list(iv.values())
    turns, meta = [], []
    for t in d.get("turns") or []:
        turns.append({"t": t.get("turn"), "user": t.get("userText") or "", "ai": t.get("dialogue") or "", "cards": t.get("cards") or []})
        meta.append({"t": t.get("turn"), "ms": t.get("ms"), "stim": t.get("stimCode"), "build": t.get("build")})
    return {"id": d.get("caseId"), "sc": d.get("scenarioId"), "cond": d.get("condition"), "stratum": d.get("stratum"),
            "iv": iv, "turns": turns, "meta": meta, "done": not d.get("error") and len(turns) == 6}


def load_capture(paths):
    """runner の記録（{"<id>|<tag>": {...}}）と Gemini の事例ファイル（一件ずつ、またはそのフォルダ）の両方を読む。"""
    import glob, os
    recs = {}
    for p in paths:
        files = sorted(glob.glob(os.path.join(p, "*.json"))) if os.path.isdir(p) else [p]
        for f in files:
            d = json.load(open(f, encoding="utf-8"))
            if isinstance(d, dict) and isinstance(d.get("turns"), list):
                g = from_gemini(d)
                recs[g["id"]] = g
                continue
            for k, v in d.items():
                if isinstance(v, dict) and "turns" in v:
                    recs[k] = v
    return recs


# ---------- gate ----------
def cmd_gate(a):
    cases = ac.load(a.paths)
    rows, builds, nfail = [], set(), 0
    hc = {}
    for c in cases:
        hard, review, b = ac.check(c, a.expect_build, True)
        builds |= b
        if hard:
            nfail += 1
            for h in hard:
                hc[h[0]] = hc.get(h[0], 0) + 1
        rows.append({"id": c["id"], "hard": hard, "review": review})
    n = len(rows)
    ok = n >= a.n_min and nfail == 0 and (not a.expect_build or builds == {a.expect_build})
    print(f"基準（{FROZEN_AT} 固定）：硬い失敗 0/n かつ n ≥ {a.n_min}")
    print(f"事例 {n}　build {sorted(builds)}　硬い失敗のある事例 {nfail}　{hc}")
    if nfail == 0 and n:
        print(f"95% 上界（片側）{ac.upper95(n)*100:.2f}%")
    print("判定：", "合格" if ok else "不合格")
    for r in rows:
        if r["hard"]:
            print(f"- {r['id']}: " + "; ".join(f"{k} {v}" for k, v in r["hard"]))
    print("\n--- 以下は記録だけ（合否に使わない）---")
    subprocess.run([sys.executable, str(HERE / "batch_gate.py"), *a.paths] + (["--expect-build", a.expect_build] if a.expect_build else []))
    if a.out:
        json.dump({"frozenAt": FROZEN_AT, "n": n, "builds": sorted(builds), "hardCases": nfail, "hard": hc,
                   "upper95": ac.upper95(n) if nfail == 0 else None, "pass": ok, "rows": rows},
                  open(a.out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    return 0 if ok else 1


# ---------- script ----------
def cmd_script(a):
    recs = load_capture(a.paths)
    out = []
    for k, r in sorted(recs.items()):
        if not r.get("done"):
            continue
        ins = [t["user"] for t in sorted(r["turns"], key=lambda t: t["t"])]
        out.append({"id": r["id"], "sc": r.get("sc") or a.sc_map.get(r["id"], ""), "cond": r.get("cond"), "stratum": r.get("stratum"),
                    "iv": r.get("iv"), "inputs": ins})
    if a.personas:
        sc = {p["id"]: p["sc"] for p in json.load(open(a.personas, encoding="utf-8"))}
        for x in out:
            x["sc"] = x["sc"] or sc.get(x["id"], "")
    missing = [x["id"] for x in out if not x["sc"]]
    if missing:
        print("場面が分からない：", missing, "（--personas で人物ファイルを渡す）", file=sys.stderr)
        return 1
    json.dump(out, open(a.out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"台本 {len(out)} 件 → {a.out}")
    return 0


# ---------- rate ----------
def items_of(recs, label):
    for k, r in sorted(recs.items()):
        meta = {m["t"]: m for m in r.get("meta", []) if "ms" in m}
        turns = {t["t"]: t for t in r.get("turns", [])}
        iv = r.get("iv") or []
        for t in (3, 4, 5):
            if t not in turns:
                continue
            stim = (meta.get(t) or {}).get("stim") or ""
            head = first_paragraph(turns[t]["ai"])
            ctx = ["最初の問いへの答え：" + "／".join(f"{IVL[i]}＝{x}" for i, x in enumerate(iv) if str(x).strip())]
            ctx += [f"第{u}回の入力：{turns[u]['user']}" for u in range(1, t + 1) if u in turns]
            yield {"label": label, "id": r["id"], "cond": r.get("cond"), "stratum": r.get("stratum"), "turn": t, "stim": stim,
                   "formed": bool(stim) and "UNFORMED" not in stim, "context": "\n".join(ctx), "head": head}


def cmd_rate(a):
    import stim_strength as ss
    recs = load_capture(a.paths)
    raters = a.raters.split(",")
    rows = list(items_of(recs, a.label))
    fields = ["label", "id", "cond", "stratum", "turn", "stim", "formed", "strength", "odd", "conflict", "anger", "ratings", "head", "context"]
    with open(a.out, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        for i, it in enumerate(rows, 1):
            rs = {}
            if it["formed"]:
                for m in raters:
                    rs[m] = [ss.rate(a.server, m, it["context"], it["head"]) for _ in range(a.repeats)]
            vals = [x for v in rs.values() for x in v if x]
            def mean(key):
                v = [x.get(key) for x in vals if isinstance(x.get(key), (int, float))]
                return round(st.mean(v), 3) if v else ""
            w.writerow({**{k: it[k] for k in ("label", "id", "cond", "stratum", "turn", "stim", "formed", "head", "context")},
                        "strength": mean("strength"), "odd": mean("odd"), "conflict": mean("conflict"), "anger": mean("anger"),
                        "ratings": json.dumps(rs, ensure_ascii=False)})
            f.flush()
            print(f"{i}/{len(rows)} {it['id']} 第{it['turn']}回", file=sys.stderr)
    return 0


# ---------- paired ----------
def read_rated(p):
    return {(r["id"], int(r["turn"])): r for r in csv.DictReader(open(p, encoding="utf-8"))}


def t_crit(df):
    try:
        from scipy.stats import t
        return float(t.ppf(0.975, df))
    except Exception:   # noqa: BLE001
        return 1.96 + 2.4 / max(df, 1)   # 目安（scipy が無いとき）


def ci(diffs):
    n = len(diffs)
    if n < 2:
        return None
    m, sd = st.mean(diffs), st.stdev(diffs)
    h = t_crit(n - 1) * sd / math.sqrt(n)
    return {"n": n, "mean": round(m, 3), "sd": round(sd, 3), "ci95": [round(m - h, 3), round(m + h, 3)]}


def cmd_paired(a):
    new, old = read_rated(a.new), read_rated(a.old)
    out = {"frozenAt": FROZEN_AT, "note": "記述のみ。合否には使わない。差＝新（c34）−旧（c28f）。", "byTurn": {}, "gradient": {}}
    for t in (3, 4, 5):
        for key in ("strength", "odd", "anger"):
            d = [float(new[k][key]) - float(old[k][key]) for k in new if k[1] == t and k in old and new[k][key] != "" and old[k][key] != ""]
            out["byTurn"].setdefault(f"T{t}", {})[key] = ci(d)
    for lab, src in (("new", new), ("old", old)):
        ids = {k[0] for k in src}
        full = [i for i in ids if all((i, t) in src and src[(i, t)]["strength"] != "" for t in (3, 4, 5))]
        s = {i: [float(src[(i, t)]["strength"]) for t in (3, 4, 5)] for i in full}
        out["gradient"][lab] = {"n": len(full), "monotone": sum(v[0] <= v[1] <= v[2] for v in s.values()),
                                "t5_minus_t3": ci([v[2] - v[0] for v in s.values()]),
                                "t4_minus_t3": ci([v[1] - v[0] for v in s.values()]),
                                "t5_minus_t4": ci([v[2] - v[1] for v in s.values()])}
    print(json.dumps(out, ensure_ascii=False, indent=1))
    if a.out:
        json.dump(out, open(a.out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    return 0


# ---------- blind ----------
def cmd_blind(a):
    items = []
    for p in a.rated:
        for r in csv.DictReader(open(p, encoding="utf-8")):
            rs = json.loads(r["ratings"] or "{}")
            flags = []
            for m, v in rs.items():
                odds = [x.get("odd") for x in v if x and isinstance(x.get("odd"), (int, float))]
                flags.append(bool(odds) and st.mean(odds) >= 2)
            if flags and any(flags) and not all(flags):   # 評定役の意見が分かれた刺激だけ
                items.append(r)
    rng = random.Random(20261219)
    rng.shuffle(items)
    key = {}
    with open(a.out, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["no", "context", "ai_paragraph", "broken_like(0-2)", "memo"])
        for i, r in enumerate(items, 1):
            w.writerow([i, r["context"], r["head"], "", ""])
            key[i] = {"label": r["label"], "id": r["id"], "turn": r["turn"], "stim": r["stim"]}
    json.dump(key, open(a.key, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"盲検の表 {len(items)} 件 → {a.out}（版の対応は {a.key}、読み終わるまで開かない）")
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    g = sub.add_parser("gate"); g.add_argument("paths", nargs="+"); g.add_argument("--expect-build"); g.add_argument("--n-min", type=int, default=N_MIN); g.add_argument("--out")
    s = sub.add_parser("script"); s.add_argument("paths", nargs="+"); s.add_argument("--out", required=True); s.add_argument("--personas"); s.set_defaults(sc_map={})
    r = sub.add_parser("rate"); r.add_argument("paths", nargs="+"); r.add_argument("--label", required=True); r.add_argument("--out", required=True)
    r.add_argument("--server", default="http://127.0.0.1:8765"); r.add_argument("--raters", default=",".join(RATERS)); r.add_argument("--repeats", type=int, default=2)
    p = sub.add_parser("paired"); p.add_argument("new"); p.add_argument("old"); p.add_argument("--out")
    b = sub.add_parser("blind"); b.add_argument("rated", nargs="+"); b.add_argument("--out", required=True); b.add_argument("--key", required=True)
    a = ap.parse_args(argv)
    return {"gate": cmd_gate, "script": cmd_script, "rate": cmd_rate, "paired": cmd_paired, "blind": cmd_blind}[a.cmd](a)


if __name__ == "__main__":
    sys.exit(main())
