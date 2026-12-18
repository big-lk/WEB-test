#!/usr/bin/env python3
"""静的テスト：記録に残った刺激の案（採った案・退けた案）と第6回の文章に、いまの規則を当て直す。API を使わない。

使い方：python static_replay.py PATH... [--out static.json]
  PATH：Gemini の cases_out ディレクトリ（または JSON）、runner の記録（q485_*.json）

見るもの：
  T3  関わりの行為（Q_RELATION_ACT_RE）・関係の価値の理由（Q_VALUE_REASON_RE）
  T4  行為が Y の言い直しだけか（q8_act_restates_y）
  T5  反転の判定（plan_reverses_wish）
  T6  当日の形を言い直す段落（_dup と同じ式、閾値は arc6_q485 の place_current_plan に合わせる）
出力：前は退けた → いまは通る（救われた）／前は通った → いまは退ける（退化）の一覧。退化は 0 であること。
"""
import argparse, glob, json, os, re, sys
from collections import Counter
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "api", "aitest"))
import arc6_q485 as q


def turns_of(path):
    """[(case_id, turn_no, q485_dict, dialogue, user_turns)]"""
    out = []
    files = sorted(glob.glob(os.path.join(path, "*.json"))) if os.path.isdir(path) else [path]
    for f in files:
        d = json.load(open(f, encoding="utf-8"))
        if isinstance(d, dict) and isinstance(d.get("turns"), list):
            ut = [t.get("userText", "") for t in d["turns"]]
            for t in d["turns"]:
                out.append((d.get("caseId") or os.path.basename(f), t["turn"], t.get("q485") or {}, t.get("dialogue", ""), ut))
        elif isinstance(d, dict):
            for k, r in d.items():
                if not (isinstance(r, dict) and "turns" in r):
                    continue
                ut = [t.get("user", "") for t in r["turns"]]
                for t in r["turns"]:
                    m = next((x for x in r.get("meta", []) if x.get("t") == t["t"] and "ms" in x), {})
                    out.append((k, t["t"], m.get("q485") or {}, t.get("ai", ""), ut))
    return out


def t3_ok(a):
    return bool(q.Q_RELATION_ACT_RE.search(a.get("act", ""))) and bool(q.Q_VALUE_REASON_RE.search(a.get("reason", "")))


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("paths", nargs="+"); ap.add_argument("--out"); a = ap.parse_args()
    rows = [x for p in a.paths for x in turns_of(p)]
    saved, regress, cnt = [], [], Counter()
    for cid, tn, qd, dia, ut in rows:
        drafts = qd.get("attemptLog") or qd.get("rejectedDrafts") or []
        for d in drafts:
            if not isinstance(d, dict):
                continue
            why = d.get("rejectReasons") if "rejectReasons" in d else ([d["why"]] if d.get("why") else [])
            if tn == 5 and "quote" in d and "plan" in d:
                now = q.plan_reverses_wish(d["quote"], d["plan"])
                cnt["T5"] += 1
                if why == ["not_reversed"] and now:
                    saved.append((cid, 5, d["quote"], d["plan"]))
                if not why and not now:
                    regress.append((cid, 5, d["quote"], d["plan"]))
            elif tn == 3 and "act" in d:
                cnt["T3"] += 1
                now = t3_ok(d)
                if why and set(why) <= {"not_relational_act", "utility_reason"} and now:
                    saved.append((cid, 3, d.get("act"), d.get("reason")))
            elif tn == 4 and "single_act" in d:
                cnt["T4"] += 1
                if why == ["act_restates_y"] and not q.q8_act_restates_y(d):
                    saved.append((cid, 4, d.get("single_act"), d.get("care_y")))
        # 採った刺激（記録の先頭段落）は退化の点検に使う
        if tn == 3 and qd.get("act") and qd.get("reason") and not qd.get("fallback"):
            cnt["T3acc"] += 1
            if not t3_ok(qd): regress.append((cid, 3, qd.get("act"), qd.get("reason")))
        if tn == 5 and qd.get("quoteUsed") and qd.get("plan") and not qd.get("fallback"):
            cnt["T5acc"] += 1
            if not q.plan_reverses_wish(qd["quoteUsed"], qd["plan"]): regress.append((cid, 5, qd["quoteUsed"], qd["plan"]))
    # T6：当日の形を言い直す段落
    dup = []
    for cid, tn, qd, dia, ut in rows:
        if tn != 6: continue
        ps = [p.strip() for p in re.split(r"\n\s*\n", dia) if p.strip()]
        blk = next((p for p in ps if p.startswith("当日は")), None)
        if not blk: continue
        cnt["T6"] += 1
        bb = q._cp_bigrams(blk)
        for p in ps:
            if p is blk or re.search(r"AI|以上です|取り下げ|仮のまま|確認|申し訳|・", p): continue
            pg = q._cp_bigrams(p)
            if pg and len(pg & bb) / len(pg) >= 0.3:
                dup.append((cid, round(len(pg & bb) / len(pg), 2), p[:60]))
    print("件数", dict(cnt))
    print(f"救われた（前は退けた→いまは通る） {len(saved)}")
    for x in saved: print("  +", x)
    print(f"退化（前は通った→いまは退ける） {len(regress)}")
    for x in regress: print("  -", x)
    print(f"第6回 いまの規則で外れる言い直し段落 {len(dup)}")
    for x in dup: print("  ~", x)
    if a.out:
        json.dump({"count": cnt, "saved": saved, "regress": regress, "t6dup": dup}, open(a.out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
