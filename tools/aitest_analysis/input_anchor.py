"""c25（12/18 孔）：各回の入力が、直前の AI の依頼文に答えているか／前触れの無い語（その回に初めて出る名詞）を持ち込んでいないかを並べる。

模擬の参加者の入力に、次の刺激のために足したような句（それまでに出ていない「洗い物は私」など）が混ざっていないかを見るための道具。
人の記録にも使える（人なら初出の語は自然に出る。模擬では依頼に無い初出の行為が続けば、刺激のための強引な文を疑う）。

python tools/aitest_analysis/input_anchor.py SESSION.json [...]
SESSION.json は実験画面が保存する記録（rounds[].userText / aiText、defineTalk.interview）か、/api/aitest/turn の本文（history・userText）。
"""
import json
import re
import sys

_TOK = re.compile(r"[一-龯々]{2,}|[ァ-ヴー]{2,}")
_ACT = re.compile(r"[^。、]{0,12}(?:私|わたし|二人|ふたり|相手)(?:が|で)[^。、]{1,16}?(?:ます|たい|る|て)|[^。、]{2,12}(?:は|も)(?:私|わたし)(?:が|で)?[^。、]{0,10}(?:ます|たい|。|$)")


def toks(t):
    return set(_TOK.findall(str(t or "")))


def closing_of(ai_text):
    sents = re.split(r"(?<=。)", str(ai_text or ""))
    c = [s.strip() for s in sents if s.strip().startswith("次は")]
    return c[-1] if c else ""


def turns_of(d):
    if "rounds" in d:
        out = [(r.get("userText", ""), r.get("aiText", "")) for r in d["rounds"]]
        iv = ((d.get("defineTalk") or {}).get("interview")) or []
    else:
        h = list(d.get("history") or []) + [{"role": "user", "content": d.get("userText", "")}]
        out, cur = [], None
        for m in h:
            if m["role"] == "user":
                cur = m["content"]
                out.append([cur, ""])
            elif out:
                out[-1][1] = m["content"]
        iv = ((d.get("defineTalk") or {}).get("interview")) or []
        iv = list(iv) + [str((d.get("pretaskAnchor") or {}).get("freeText", ""))]
    return out, iv


def audit(d):
    turns, iv = turns_of(d)
    seen = toks(" ".join(str(x) for x in iv))
    prev_ai = ""
    rows = []
    for i, (u, a) in enumerate(turns, 1):
        new = sorted(toks(u) - seen)
        clo = closing_of(prev_ai)
        acts = _ACT.findall(str(u))
        # 依頼が行為を尋ねていないのに、その回に初めて出る行為の文がある
        asked_act = bool(re.search(r"すること|具体的に", clo))
        fresh_act = [x for x in acts if "決め" not in x and toks(x) - seen - {"自分"}]
        fresh_act = fresh_act or [x for x in acts if "決め" not in x and i >= 4 and not asked_act and x not in " ".join(str(t[0]) for t in turns[:i - 1])]
        rows.append({"turn": i, "closing": clo, "input": u, "newTerms": new,
                     "freshActs": fresh_act, "unaskedFreshAct": bool(fresh_act and not asked_act)})
        seen |= toks(u) | toks(a)
        prev_ai = a
    return rows


def main(paths):
    for p in paths:
        d = json.load(open(p, encoding="utf-8"))
        for key, body in ((d.items()) if all(isinstance(v, dict) and ("history" in v or "rounds" in v) for v in d.values()) else [(p, d)]):
            print("==", key)
            for r in audit(body):
                flag = "  ★依頼に無い初出の行為" if r["unaskedFreshAct"] else ""
                print(f"T{r['turn']} 依頼：{r['closing'][:50] or '-'}")
                print(f"   入力：{r['input'][:90]}")
                print(f"   初出の語：{r['newTerms']}  初出の行為：{r['freshActs']}{flag}")


if __name__ == "__main__":
    main(sys.argv[1:])
