"""AB31：26 問・3 画面の振り返り。題本（app.js）と分析（ab_core）の読み戻しを確かめる（API なし）。

python tests/aitest/test_ab31_review26.py
"""
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "aitest_analysis"))
import ab_core  # noqa: E402

fails = []


def check(name, ok):
    print(("OK  " if ok else "NG  ") + name)
    if not ok:
        fails.append(name)


# 1) app.js の題本：26 問、1 → 17 → 8、番号・回・キー・NA の対象
src = (ROOT / "public" / "aitest" / "app.js").read_text(encoding="utf-8")
m = re.search(r"const REVIEW_26_ITEMS = (\(\(\) => \{.*?\}\)\(\));", src, re.S)
check("app.js has REVIEW_26_ITEMS", bool(m))
items = json.loads(subprocess.run(["node", "-e", f"console.log(JSON.stringify({m.group(1)}))"], capture_output=True, text=True, check=True).stdout)
check("26 items", len(items) == 26)
check("pages 1/17/8", [sum(1 for it in items if it["page"] == p) for p in (1, 2, 3)] == [1, 17, 8])
check("item 1 is H2 alone on page 1", items[0]["key"] == "delegationBoundary" and items[0]["page"] == 1)
check("items 2-17 are T2-5 x (intentGap, aiDecided, selfDecide, restateNeed)",
      [(it["turn"], it["key"]) for it in items[1:17]] == [(t, k) for t in (2, 3, 4, 5) for k in ab_core.V26_TURN_KEYS])
check("item 18 is T6 reflected only", (items[17]["turn"], items[17]["key"]) == (6, "reflected"))
check("items 19-26 order", [it["key"] for it in items[18:]] == ["involve", "lead", "meaning", "understanding", "noticeGap", "nextInput", "valueTakeover", "malfunction"])
check("NA only on 22-24", [it["no"] for it in items if it["allowNA"]] == [22, 23, 24])
check("no old keys in the new book", not {"misread", "needRevision", "irritation", "imposed", "correctable", "continueUse"} & {it["key"] for it in items})
check("unique item book version", 'REVIEW_26 ? "q485-review-c6-26-20261218"' in src)
check("free-text fields guarded when absent", "if (els.reflectionForm.elements.turningPoint)" in src)

# 2) 分析の読み戻し（Codex の合成入力と同じ値）
UNIFORM = {"rounds": [{"turn": t, **{k: 3 for k in ab_core.V26_TURN_KEYS}} for t in (2, 3, 4, 5)] + [{"turn": 6, "reflected": 3}],
           **{k: 3 for k in ab_core.V26_OVERALL_KEYS}}
VARIED = {"rounds": [{"turn": 2, "intentGap": 2, "aiDecided": 3, "selfDecide": 4, "restateNeed": 5},
                     {"turn": 3, "intentGap": 1, "aiDecided": 2, "selfDecide": 3, "restateNeed": 4},
                     {"turn": 4, "intentGap": 5, "aiDecided": 1, "selfDecide": 2, "restateNeed": 3},
                     {"turn": 5, "intentGap": 4, "aiDecided": 5, "selfDecide": 1, "restateNeed": 2},
                     {"turn": 6, "reflected": 3}],
          "delegationBoundary": 1, "involve": 4, "lead": 5, "meaning": 1, "understanding": "NA", "noticeGap": "NA",
          "nextInput": "NA", "valueTakeover": 5, "malfunction": 1}


def sess(pid, cond, ref):
    r = dict(ref, version="v2", itemBook=ab_core.BOOK_26, itemTextVersion="q485-review-c6-26-20261218",
             delegationBoundaryFirst=ref["delegationBoundary"], delegationBoundaryChanged=False)
    return {"participantId": pid, "condition": cond, "protocol": "ab-q485", "reflection": r,
            "rounds": [{"turn": t, "aiText": "x", "userText": "y"} for t in range(1, 7)]}


for cond in ("UI_A", "UI_B"):
    rows = ab_core.build_participant_rows([sess("TEST-V", cond, VARIED), sess("TEST-U", cond, UNIFORM)])
    v, u = rows
    check(f"{cond} varied: book, H2=1, item18=3", (v["reflection_item_book"], v["delegationBoundary"], v["t6_reflected"]) == (ab_core.BOOK_26, 1, 3))
    check(f"{cond} varied: 8 new values read back",
          [v[f"t{t}_{k}"] for t in (2, 3, 4, 5) for k in ("intentGap", "restateNeed")] == [2, 5, 1, 4, 5, 3, 4, 2])
    check(f"{cond} varied: NA status kept apart", [v[f"{k}_status"] for k in ("understanding", "noticeGap", "nextInput")] == ["not_viewed_na"] * 3)
    check(f"{cond} varied: 17 turn + 6 numeric overall, not flagged", (v["refl_turn_n"], v["refl_overall_n"], v["refl_straightline"]) == (17, 6, False))
    check(f"{cond} uniform: flagged, not removed", u["refl_straightline"] is True and u["participant_id"] == "TEST-U")
    check(f"{cond} new keys not written into old ones", v["t3_misread"] is None and v["t3_needRevision"] is None)
    long = ab_core.reflection_long_rows([sess("TEST-V", cond, VARIED)])
    check(f"{cond} long table: 26 rows, 3 NA, 23 scored", (len(long), sum(r["status"] == "not_viewed_na" for r in long), sum(r["status"] == "scored" for r in long)) == (26, 3, 23))
    check(f"{cond} long table: turn t pairs with input t+1, T6 none",
          {(r["turn"], r["next_input_turn"]) for r in long if r["scope"] == "turn"} == {(2, 3), (3, 4), (4, 5), (5, 6), (6, "")})

# 3) 旧の 38 問は旧の項目表のまま
OLD = {"version": "v2", "itemTextVersion": "q485-review-c5-20261217",
       "rounds": [{"turn": t, **{k: 3 for k in ab_core.V2_TURN_KEYS}} for t in (2, 3, 4, 5, 6)],
       "understanding": 4, "noticeGap": 4, "nextInput": 4, "delegationBoundary": 4, **{k: 4 for k in ab_core.V2_OVERALL_KEYS}}
o = ab_core.build_participant_rows([{"participantId": "TEST-O", "condition": "UI_B", "reflection": OLD, "rounds": []}])[0]
check("old 38: book v2-38, old keys read, flagged as before", (o["reflection_item_book"], o["t3_misread"], o["refl_straightline"]) == ("v2-38", 3, True))
check("old 38: long table 38 rows", len(ab_core.reflection_long_rows([{"participantId": "TEST-O", "condition": "UI_B", "reflection": OLD}])) == 38)

print(f"{len(fails)} failure(s)")
sys.exit(1 if fails else 0)
