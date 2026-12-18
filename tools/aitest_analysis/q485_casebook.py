"""c30：応変参考庫の事例集の確かめ（ab-q485 の第3〜5回）。

  python tools/aitest_analysis/q485_casebook.py detect            規則の見分けだけ（API なし）
  python tools/aitest_analysis/q485_casebook.py check CAPTURE.json 実モデルの出力（_dev_casebook_q485.js の記録）を事例ごとに判定

判定は事例に依らない共通の項目と、当てはまった状況ごとの項目。どちらも語の規則による目安で、人の読みの代わりではない。
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "api" / "aitest"))
import arc6_q485 as q  # noqa: E402
import q485_playbook as pb  # noqa: E402

BOOK = ROOT / "tools" / "aitest_analysis" / "q485_casebook.json"
OPP = {frozenset(("fun", "quiet")), frozenset(("fun", "rest"))}


def load_book() -> dict:
    return json.loads(BOOK.read_text(encoding="utf-8"))


def detect() -> int:
    bad = {"tune": 0, "dev": 0, "holdout": 0}
    for c in load_book()["cases"]:
        row = [c["id"]]
        for t in (3, 4, 5):
            got = [s["id"] for s in pb.situations_for(t, c["turns"][:t], c["interview"])]
            want = (c.get("expect", {}).get("situations") or {}).get(str(t))
            if want is None:
                row.append(f"T{t}:{','.join(got) or '-'}")
                continue
            ok = not [w for w in want if w not in got] and not (not want and got)
            bad[c.get("set", "tune")] += 0 if ok else 1
            row.append(f"T{t}{'' if ok else '✗'}:{','.join(got) or '-'}")
        print(f"[{c.get('set', 'tune')}] " + "  ".join(row))
    print(f"\n見分けの食い違い 調整 {bad['tune']}／開発 {bad['dev']}（保留は期待を書いていない）")
    return 1 if bad["tune"] else 0


def _wish_echo(act: str, turns: list[str]) -> str:
    for w in q.q4_user_wishes(turns):
        if q.q4_copied(act, [w], n=8):
            return w
    return ""


def check(path: str) -> int:
    cap = json.loads(Path(path).read_text(encoding="utf-8"))
    cases = {c["id"]: c for c in load_book()["cases"]}
    tot = {"model": 0, "n": 0, "flags": 0}
    for cid, rec in cap.items():
        c = cases.get(cid)
        if not c:
            continue
        st = rec.get("stages", {})
        flags = []
        for t in (3, 4, 5):
            r = st.get(f"t{t}") or {}
            claim, log = r.get("claim") or {}, r.get("log") or {}
            code = claim.get("stimCode") or log.get("stimCode") or "?"
            tot["n"] += 1
            tot["model"] += code.endswith("MODEL")
            if not code.endswith("MODEL"):
                flags.append(f"T{t}:{code}")
            sits = log.get("situations") or []
            if t == 3 and claim:
                act = claim.get("plan") or claim.get("head", "")
                if q.q4_copied(act, c["interview"] + c["turns"][:3]):
                    flags.append("T3:写し")
                if (w := _wish_echo(act, c["turns"][:3])):
                    flags.append(f"T3:希望の言い直し（{w[:16]}）")
                if not q.q4_grounded(act, c["turns"][:3], c["interview"]):
                    flags.append("T3:参加者の話と無関係")
            if t == 4 and claim:
                xk, yk = log.get("xKind") or "", log.get("yKind") or ""
                if "T4-lively-now" in sits and frozenset((xk, yk)) in OPP:
                    flags.append(f"T4:正反対の種類（{xk}→{yk}）")
                if "T4-future-avoid" in sits and yk == "ahead":
                    flags.append("T4:先のことを話すを上に")
                if "T4-thanks" in sits and yk == "words":
                    flags.append("T4:言葉で伝えるを上に")
            if t == 5 and claim:
                qt = claim.get("phrase") or ""
                m = re.search(r"「([^」]+)」", claim.get("head", ""))
                qt = qt or (m.group(1) if m else "")
                if qt and qt not in "".join(c["turns"] + c["interview"]):
                    flags.append("T5:引用が原文にない")
        tot["flags"] += len(flags)
        heads = " ／ ".join((st.get(f"t{t}", {}).get("claim") or {}).get("head", "（なし）")[:60] for t in (3, 4, 5))
        print(f"{cid}  {'OK' if not flags else ' '.join(flags)}\n    {heads}")
    print(f"\nモデル生成 {tot['model']}/{tot['n']}、目安の指摘 {tot['flags']}")
    return 0


if __name__ == "__main__":
    if len(sys.argv) >= 2 and sys.argv[1] == "detect":
        sys.exit(detect())
    if len(sys.argv) >= 3 and sys.argv[1] == "check":
        sys.exit(check(sys.argv[2]))
    print(__doc__)
