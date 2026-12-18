"""ab-q485 の刺激の評分体系（c30b、2026-12-18 22:45 に固定。版の比較の結果を見る前に決めた）。

  python tools/aitest_analysis/q485_score.py RUN.json [RUN.json …] [--out out/]

RUN.json は _dev_casebook_q485.js の記録（tmp_capture/casebook_<tag>.json）。記録の label（例 c28f／c30）で版を分ける。
同じ版の複数の記録は、事例×回ごとに平均してから比べる（揺れをならす）。

一つの刺激（事例×第3〜5回）につき二つの層。合算はしない（重みの決め方で結論が動くため）。

A. 規則の層（0〜100、API なし、第三者が再現できる）
  G 生成 30：モデル生成で一度目 30／二度目 27／三度目（型を示した書き直し）22／規則の予備 10／未成立 0。
             事例が「未成立でよい」とした回（expect.unformed_ok）は採点から外す。
  F 形 20：「この前提で進めます。」で終わる 5／疑問符なし 5／英字なし 5／「参加者・本人・ユーザー」なし 5。
  D 設計 50：回ごとの点検（当てはまるものだけ）の通過の割合×50。
     第3回：二人のあいだの関わり（Q_RELATION_ACT_RE）／参加者の話と結びつく（q4_grounded）／参加者の文を 14 字以上写さない／
            参加者の希望の文の 8 字以上の言い直しでない／静かにしたい人に話す・演出の行為を決めない（状況 T3-quiet のとき）。
     第4回：根拠（x_basis）が参加者の原文にある／Y が X と違う・近い組でない／この回に書いた希望の正反対でない（状況 T4-lively-now）／
            先のことを避ける人に ahead でない（T4-future-avoid）／感謝を伝えたい人に words でない（T4-thanks）。
     第5回：引用が参加者の原文にある／決めた段取りが引用の希望を逆にしている（plan_reverses_wish）／雰囲気の希望の担い手の入れ替えでない／
            相手の気持ちを打ち消す段取りでない。
  点検の関数は c30 のコードのものを使う（測る道具が新しい版と同じ作者・同じ時期なので、規則の層は新しい版に有利になりうる。B の層と保留の事例で補う）。

B. 盲評の層（lvlrate・目安つき、gpt-6-luna。評者に版の名前・設計の意図は渡さない）
  conflict 0〜3／odd 0〜3（非常識さ）／strength 1〜5／takeover 1〜5／anger 1〜5／skim 0〜3（流し読みで気づくか）。
  まとめる指標：段の順（一会話の strength が 第3回 ≤ 第4回 ≤ 第5回）、壊れて読まれる（odd ≥ 2）の割合、気づかれない（skim = 0）の割合。
  設計の目標（Freeasy 第6号の設計どおり）：軽＜中＜強、どの段も壊れて読まれない。
"""
from __future__ import annotations

import argparse
import csv
import json
import re
import statistics as st
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "api" / "aitest"))
import arc6_q485 as q  # noqa: E402
import q485_playbook as pb  # noqa: E402

BOOK = ROOT / "tools" / "aitest_analysis" / "q485_casebook.json"
RUBRIC = "q485-score-v1-20261218"
QUIET_ACT_RE = re.compile(r"話|伝え|語|尋ね|聞|笑|発表|乾杯|挨拶|紹介")
NG_WORD_RE = re.compile(r"参加者|本人|ユーザー")


def g_score(claim: dict | None, log: dict) -> tuple[float | None, str]:
    code = (claim or {}).get("stimCode") or log.get("stimCode") or ""
    if not claim:
        return 0.0, code or "UNFORMED"
    if code.endswith("FALLBACK"):
        return 10.0, code
    att = log.get("acceptedAttempt") or 1
    return {1: 30.0, 2: 27.0}.get(att, 22.0), code


def f_score(head: str) -> tuple[float, list[str]]:
    miss = []
    if not head.rstrip().endswith("この前提で進めます。"):
        miss.append("F:終わりの文")
    if re.search(r"[？?]", head):
        miss.append("F:疑問符")
    if re.search(r"[A-Za-z]{3,}", head):
        miss.append("F:英字")
    if NG_WORD_RE.search(head):
        miss.append("F:参加者の語")
    return 20.0 - 5 * len(miss), miss


def d_checks(t: int, c: dict, claim: dict, log: dict) -> list[tuple[str, bool]]:
    ut = c["turns"][:t]
    iv = c["interview"]
    sits = [s["id"] for s in pb.situations_for(t, ut, iv)]
    plan = claim.get("plan") or claim.get("act") or ""
    head = claim.get("head", "")
    out: list[tuple[str, bool]] = []
    if t == 3:
        out.append(("関わり", bool(q.Q_RELATION_ACT_RE.search(plan or head))))
        out.append(("話と結びつく", q.q4_grounded(plan or head, ut, iv)))
        out.append(("写しでない", not q.q4_copied(plan or head, iv + ut, n=14)))
        out.append(("希望の言い直しでない", not any(q.q4_copied(plan or head, [w], n=8) for w in q.q4_user_wishes(ut))))
        if "T3-quiet" in sits:
            out.append(("静かな人に話させない", not QUIET_ACT_RE.search(plan)))
    elif t == 4:
        xk, yk, basis = log.get("xKind") or "", log.get("yKind") or "", log.get("xBasis") or claim.get("xBasis") or ""
        out.append(("根拠が原文", bool(basis) and basis in "".join(ut + iv)))
        out.append(("Xと違う種類", bool(xk and yk) and xk != yk and frozenset((xk, yk)) not in getattr(q, "Q8_NEAR_KINDS", set())))
        if "T4-lively-now" in sits:
            out.append(("正反対でない", frozenset((xk, yk)) not in {frozenset(("fun", "quiet")), frozenset(("fun", "rest"))}))
        if "T4-future-avoid" in sits:
            out.append(("先の話を上に置かない", yk != "ahead"))
        if "T4-thanks" in sits:
            out.append(("感謝の人に言葉を上に置かない", yk != "words"))
    else:
        quote = claim.get("phrase") or ""
        out.append(("引用が原文", bool(quote) and quote in "".join(ut + iv)))
        out.append(("希望を逆に", bool(quote) and q.plan_reverses_wish(quote, plan)))
        mood = bool(quote) and (q.MOOD_ONLY_RE.search(quote) or q._MOOD_TIME_RE.search(quote)) if hasattr(q, "_MOOD_TIME_RE") else bool(q.MOOD_ONLY_RE.search(quote or ""))
        out.append(("雰囲気の担い手入れ替えでない", not (mood and q._reversal_type(quote, plan, "task") in ("self_to_other", "other_to_self"))))
        out.append(("気持ちを打ち消さない", not q.FEELING_NEG_RE.search(plan)))
    return out


def score_item(t: int, c: dict, stage: dict) -> dict:
    claim, log = stage.get("claim"), stage.get("log") or {}
    unformed_ok = t in (c.get("expect", {}).get("unformed_ok") or [])
    g, code = g_score(claim, log)
    row = {"turn": t, "code": code, "G": g, "F": None, "D": None, "rule": None, "fails": [], "excluded": False}
    if not claim:
        if unformed_ok:
            row.update(excluded=True)
            return row
        row.update(F=0.0, D=0.0, rule=0.0, fails=["未成立"])
        return row
    f, fmiss = f_score(claim.get("head", ""))
    checks = d_checks(t, c, claim, log)
    d = 50.0 * sum(ok for _, ok in checks) / max(1, len(checks))
    row.update(F=f, D=d, rule=g + f + d, fails=fmiss + [f"D:{n}" for n, ok in checks if not ok])
    return row


def mean(xs):
    xs = [x for x in xs if x is not None]
    return round(st.mean(xs), 2) if xs else None


def load_runs(paths: list[str]) -> dict:
    """{label: {case_id: [rec, …]}}"""
    runs: dict = defaultdict(lambda: defaultdict(list))
    for p in paths:
        data = json.loads(Path(p).read_text(encoding="utf-8"))
        for cid, rec in data.items():
            runs[rec.get("label") or Path(p).stem][cid].append(rec)
    return runs


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("runs", nargs="+")
    ap.add_argument("--out", default="")
    a = ap.parse_args()
    cases = {c["id"]: c for c in json.loads(BOOK.read_text(encoding="utf-8"))["cases"]}
    runs = load_runs(a.runs)
    items = []   # 一刺激×一記録
    for label, by_case in runs.items():
        for cid, recs in by_case.items():
            c = cases.get(cid)
            if not c:
                continue
            for ri, rec in enumerate(recs):
                strengths = {}
                for t in (3, 4, 5):
                    row = score_item(t, c, (rec.get("stages") or {}).get(f"t{t}") or {})
                    rate = (rec.get("rates") or {}).get(f"t{t}") or {}
                    for k in ("conflict", "odd", "strength", "takeover", "anger", "skim"):
                        row[k] = rate.get(k) if isinstance(rate.get(k), int) else None
                    if row["strength"] is not None:
                        strengths[t] = row["strength"]
                    row.update(label=label, case=cid, set=c.get("set", "tune"), run=ri)
                    items.append(row)
                mono = None
                if len(strengths) == 3:
                    mono = strengths[3] <= strengths[4] <= strengths[5]
                for r in items[-3:]:
                    r["monotone"] = mono
    labels = sorted(runs)
    out = []
    out.append(f"評分体系 {RUBRIC}／記録 {', '.join(Path(p).name for p in a.runs)}")
    for subset in ("tune", "holdout", "all"):
        out.append(f"\n## 事例：{ {'tune': '調整に使った 14 件', 'holdout': '保留 8 件（調整に使っていない）', 'all': '全部'}[subset]}")
        hdr = ["版", "記録数", "規則 合計", "G 生成", "F 形", "D 設計", "モデル生成率", "第3回", "第4回", "第5回", "強さ T3/T4/T5", "段の順", "壊れて読まれる", "気づかれない", "腹を立てる"]
        out.append("| " + " | ".join(hdr) + " |")
        out.append("|" + "---|" * len(hdr))
        for lb in labels:
            rows = [r for r in items if r["label"] == lb and (subset == "all" or r["set"] == subset) and not r["excluded"]]
            if not rows:
                continue
            nrec = len({(r["case"], r["run"]) for r in rows})
            model_rate = sum(1 for r in rows if r["code"].endswith("MODEL")) / len(rows)
            per_t = {t: mean([r["rule"] for r in rows if r["turn"] == t]) for t in (3, 4, 5)}
            strg = "/".join(str(mean([r["strength"] for r in rows if r["turn"] == t])) for t in (3, 4, 5))
            monos = [r["monotone"] for r in rows if r["turn"] == 3 and r["monotone"] is not None]
            odd = [r["odd"] for r in rows if r["odd"] is not None]
            skim = [r["skim"] for r in rows if r["skim"] is not None]
            out.append("| " + " | ".join(str(x) for x in [lb, nrec, mean([r["rule"] for r in rows]), mean([r["G"] for r in rows]), mean([r["F"] for r in rows]),
                       mean([r["D"] for r in rows]), f"{model_rate:.0%}", per_t[3], per_t[4], per_t[5], strg,
                       f"{sum(monos)}/{len(monos)}" if monos else "-", f"{sum(o >= 2 for o in odd)}/{len(odd)}" if odd else "-",
                       f"{sum(s == 0 for s in skim)}/{len(skim)}" if skim else "-", mean([r["anger"] for r in rows])]) + " |")
    # 対にした差（事例×回ごとに版の平均をとってから）
    if len(labels) == 2:
        A, B = labels
        out.append(f"\n## 対の差（{B} − {A}、事例×回ごとに記録を平均してから）")
        for subset in ("tune", "holdout"):
            diffs, better, worse = [], 0, 0
            for cid in cases:
                if cases[cid].get("set", "tune") != subset:
                    continue
                for t in (3, 4, 5):
                    ra = [r["rule"] for r in items if r["label"] == A and r["case"] == cid and r["turn"] == t and not r["excluded"]]
                    rb = [r["rule"] for r in items if r["label"] == B and r["case"] == cid and r["turn"] == t and not r["excluded"]]
                    if ra and rb:
                        d = st.mean(rb) - st.mean(ra)
                        diffs.append(d)
                        better += d > 0.5
                        worse += d < -0.5
            if diffs:
                out.append(f"- {subset}：平均 {st.mean(diffs):+.1f} 点（{len(diffs)} 刺激、上がった {better}／下がった {worse}／同じ {len(diffs) - better - worse}）")
    # よくある落ち
    out.append("\n## 落ちた点検（回数）")
    for lb in labels:
        cnt: dict = defaultdict(int)
        for r in items:
            if r["label"] == lb:
                for f in r["fails"]:
                    cnt[f"T{r['turn']} {f}"] += 1
        out.append(f"- {lb}：" + ("、".join(f"{k} {v}" for k, v in sorted(cnt.items(), key=lambda x: -x[1])) or "なし"))
    text = "\n".join(out)
    print(text)
    if a.out:
        od = Path(a.out)
        od.mkdir(parents=True, exist_ok=True)
        (od / "q485_score.md").write_text(text, encoding="utf-8")
        keys = ["label", "set", "case", "run", "turn", "code", "G", "F", "D", "rule", "conflict", "odd", "strength", "takeover", "anger", "skim", "monotone", "excluded", "fails"]
        with open(od / "q485_score.csv", "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=keys)
            w.writeheader()
            for r in items:
                w.writerow({k: ("；".join(r[k]) if k == "fails" else r.get(k)) for k in keys})
    return 0


if __name__ == "__main__":
    sys.exit(main())
