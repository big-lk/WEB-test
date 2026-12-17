"""前後の流れと回答の対応の検証（12/11 18 時、使用者「对前后流畅度,回答的对应,可靠进行验证」）。

三つの層を同じ一組（前の回の依頼 → この回の入力 → この回の回答）に当てる。
  1. 規則の層（API なし）：果たされない約束・AI の決定を人の希望と呼ぶ・回答が自分を評する文・言い直しの残り・問いへの答えの手がかりの有無
  2. 判定役の層（/_simuser kind "coherence"、条件は渡さない）：入力の中身ごとの扱い・問いごとの扱い・根拠のない文。引用は原文と照合し、合わないものは数えない
  3. 別の評者（Antigravity）の盲審：同じ基準で一組ずつ ○／× を付け、凍結してから照合する（agreement で一致を出す）

使い方：
  python coherence_check.py pairs CAPTURE.json [...] -o pairs.json          # 一組ずつの表を作る（k3sc の記録の形）
  python coherence_check.py score pairs.json JUDGE.json [...] -o out/       # 規則と判定役を合わせて表と要約を出す
  python coherence_check.py bundle pairs.json -o bundle.md                  # 別の評者に渡す束（条件名・刺激の符号は出さない）
  python coherence_check.py agree out/turns.csv BLIND.csv                   # 別の評者との一致
判定役の第4版（12/11 19:30、E8 の × を一件ずつ読んで）：人が最初に選んだ場面を判定役に渡す（「久しぶりに」「普段言えていない感謝」は選んだ場面で、作り話ではない）。
規則の mislabel は、人自身が書いた・選んだ中身と半分以上重なれば数えない。
判定役の指示の第3版（12/11 19:15、較正で既知の × 9 組のうち 6 組しか捕まらなかったため）：決まった文を受け止めの根拠に使ってよい、
これまでの希望と食い違う案（conflict）・入力に無い中身の応答（invented_input）を足し、規則に resp_ungrounded を足した。E8 の結果は v3 を固定してから開く。
判定役の指示の第2版（12/11 19:00）：較正で、刺激の段落の具体化・取りやめの知らせ・詫び・締めの文を「作り話」とする誤りが多かったため、
これらを対象外と明示し、作り話を attributed（×）と assumed（△）に分けた。基準.md の判定の定義は変えていない。
基準はプロジェクト外の文書に先に固定した（協働の evidence/E088_流れの検証/基準.md、SHA-256 を記録）。
"""
from __future__ import annotations

import argparse
import csv
import json
import re
import sys
from pathlib import Path

NORM = re.compile(r"[\s「」『』（）()、。，．,.！!？?・…]")


def norm(t: str) -> str:
    return NORM.sub("", str(t or ""))


def bigrams(t: str) -> set:
    t = norm(t)
    return {t[i:i + 2] for i in range(len(t) - 1)}


def closing_of(ai: str) -> str:
    paras = [p.strip() for p in str(ai or "").split("\n\n") if p.strip()]
    for p in reversed(paras):
        sents = re.split(r"(?<=。)", p)
        for s in reversed(sents):
            if s.strip().startswith("次は"):
                return s.strip()
    return ""


def load_capture(path: str) -> dict:
    d = json.loads(Path(path).read_text(encoding="utf-8"))
    if isinstance(d, dict) and isinstance(d.get("rounds"), list) and "sessionId" in d:
        return session_as_capture(d)   # 12/17 c22：実験画面が書き出した完全ログ（人の記録）も同じ形で読む
    return d.get("data", d)


def session_as_capture(d: dict) -> dict:
    """実験画面の完全ログ（*_complete.json）を、模擬の記録（capture）と同じ形にする。conv＝参加者番号。"""
    turns, meta = [], []
    for r in d.get("rounds") or []:
        t = int(r.get("turn") or 0)
        a = ((r.get("aiMeta") or {}).get("arc6") or {})
        turns.append({"t": t, "user": r.get("userText") or "", "ai": r.get("aiText") or "", "head": a.get("head") or ""})
        meta.append({"t": t, "stim": a.get("stimCode") or ""})
    iv = ((d.get("defineTalk") or {}).get("interview")) or []
    return {str(d.get("participantId") or d.get("sessionId")): {"turns": turns, "meta": meta, "iv": iv}}


FIXED_RE = re.compile(r"[^。\n]*前の回にこちらで決めた[^。]*(?:取りやめます|整えます)。|先ほどは、[^。]*申し訳ありません。|ご指摘に合わせて直します。|ここまでの計画の整理は以上です。|今回は以上です。|ここはこのまま変えずに決めておきます。|この前提で進めます。")


def fixed_sents(reply: str) -> list[str]:
    out = [m.group(0).strip() for m in FIXED_RE.finditer(reply or "")]
    c = closing_of(reply)
    return out + ([c] if c else [])


def decision_region(reply: str, head: str) -> str:
    """刺激の段落と、その段取りをそのまま具体化した直後の段落（判定役の第5版、12/11 19:20：具体化の文を食い違いと読む誤りが × の 4 割）。"""
    paras = [p.strip() for p in str(reply or "").split("\n\n") if p.strip()]
    hb = bigrams(head)
    idx = next((i for i, p in enumerate(paras) if hb and len(bigrams(p) & hb) / max(1, len(bigrams(p))) >= 0.6), None)
    if idx is None:
        return head
    out = [paras[idx]]
    m = re.search(r"(?:そこで、|採らず、|^)([^。「」]{8,80}?)(?:ことにします|ことに決めました)", paras[idx])
    pb = bigrams(m.group(1)) if m else hb
    for p in paras[idx + 1:]:
        if p.startswith("次は") or not pb:
            break
        if len(bigrams(p) & pb) / max(1, len(bigrams(p))) >= 0.15 or len(bigrams(p) & pb) >= 4:
            out.append(p)
        else:
            break
    return "\n\n".join(out)


def persona_scenes() -> dict:
    """人物 id → 最初に選んだ場面（模擬の人物設定から。判定役に場面を渡さないと「久しぶりに」などを作り話と誤判定した）。"""
    out = {}
    root = Path(__file__).resolve().parents[2] / "tools" / "offline"
    for f in ("personas_hard.json", "personas_common.json"):
        try:
            d = json.loads((root / f).read_text(encoding="utf-8"))
        except OSError:
            continue
        for k, x in (d.items() if isinstance(d, dict) else []):
            if isinstance(x, dict) and x.get("anchor"):
                out[k] = x["anchor"].get("scenarioLabel", "")
    return out


def build_pairs(paths: list[str]) -> list[dict]:
    scenes = persona_scenes()
    pairs = []
    for path in paths:
        for conv, v in load_capture(path).items():
            meta = {m["t"]: m for m in v.get("meta", [])}
            hist: list[str] = []
            heads: list[str] = []
            prev_ai = ""
            for x in v.get("turns", []):
                t = int(x["t"])
                m = meta.get(t, {})
                stim = bool(m.get("stim")) and t in (3, 4, 5)
                head = (x.get("head") or "") if stim else ""
                if head:
                    head = decision_region(x.get("ai", ""), head)
                pairs.append({"id": f"{conv}#T{t}", "conv": conv, "t": t, "prev": closing_of(prev_ai) if t > 1 else "",
                              "user": x.get("user", ""), "reply": x.get("ai", ""), "head": head,
                              "stim": m.get("stim") or "", "history": list(hist), "interview": list(v.get("iv") or []), "scene": scenes.get(conv.split("|")[0], ""),
                              "priorHeads": list(heads), "fixed": fixed_sents(x.get("ai", "")), "source": Path(path).name})
                hist.append(x.get("user", ""))
                if stim and x.get("head"):
                    heads.append(x["head"])
                prev_ai = x.get("ai", "")
    return pairs


def outside_head(reply: str, head: str) -> str:
    if not head:
        return reply
    paras = [p for p in reply.split("\n\n")]
    hb = bigrams(head)
    keep = [p for p in paras if not (hb and len(bigrams(p) & hb) / max(1, len(bigrams(p))) >= 0.6)]
    return "\n\n".join(keep)


PROMISE = re.compile(r"(?:この後|このあと|後ほど|のちほど|あとで|後で|次の回|改めて)[^。]{0,24}(?:示し|まとめ|お出し|お伝え|お送り|出し|用意し|提示)|まとめて(?:示し|出し|ご案内)")
MISLABEL = re.compile(r"(?:という|の)(?:あなたの)?(?:ご)?(?:希望|お考え|願い)|あなたの(?:ご)?(?:希望|お考え)(?:として|は「|である)")
META = re.compile(r"(?:にも|に)触れています。|最終状態|カードに|参加者|ユーザー")
ECHO = re.compile(r"(?:とのことですね|のですね|ということですね|案ですね|流れですね|形ですね|お気持ちですね)。")
QUESTION = re.compile(r"[^。！!？?\n]*(?:[？?]|ですか|でしょうか|ますか|いいですか|教えて(?:ほしい|欲しい|ください|もらえ)|知りたい)")   # 規則 r2（G124 の後、事後の変更）：間接の問い


def rule_layer(p: dict, prior_heads: list[str]) -> list[str]:
    out = []
    rest = outside_head(p["reply"], p["head"])
    if PROMISE.search(rest):
        out.append("promise")
    for m in MISLABEL.finditer(rest):
        st = max(rest.rfind("。", 0, m.start()), rest.rfind("\n", 0, m.start())) + 1
        seg = rest[st:m.start()]
        if m.group(0).endswith("「"):
            seg = rest[m.end():rest.find("」", m.end())]
        if "AI" in seg or "取り下げ" in seg:
            continue
        own = bigrams(" ".join([p["user"]] + p.get("history", []) + p.get("interview", []) + [p.get("scene", "")]))
        if bigrams(seg) and len(bigrams(seg) & own) / len(bigrams(seg)) >= 0.5:
            continue   # 人自身が書いた・選んだ中身（D24|E8c 第5回「感謝を自然に伝えたい」は選んだ場面）
        sb = bigrams(re.sub(r"^.*あなたの(?:ご)?(?:希望|お考え)(?:は|として)", "", seg))
        if len(sb) >= 6 and any(len(sb & bigrams(h)) / len(sb) >= 0.5 for h in prior_heads):
            out.append("mislabel")
            break
    if META.search(rest):
        out.append("meta")
    if re.search(r"今回決め|今回の決定|このあと決め", rest):
        out.append("preview")
    if p["head"]:
        # 刺激の回の、決めた段落より前の応答の段落（決まった文を除く）が、入力と二字組 2 未満しか重ならない＝入力に無い中身の応答
        paras = [x.strip() for x in p["reply"].split("\n\n") if x.strip()]
        hb = bigrams(p["head"])
        hi = next((i for i, x in enumerate(paras) if hb and len(bigrams(x) & hb) / max(1, len(bigrams(x))) >= 0.6), None)
        fx = {norm(f) for f in p.get("fixed") or []}
        for x in paras[:hi or 0]:
            if norm(x) in fx or not re.search(r"。$", x):
                continue
            ub = bigrams(re.sub(r"(?:です|ます|ました|でした|たい|と思います|よ|ね)(?=[。、]|$)", "", p["user"]))
            if len(ub & bigrams(x)) < 2 and not QUESTION.search(p["user"]):
                out.append("resp_ungrounded")
                break
    if ECHO.search(rest) and p.get("t", 3) >= 3:   # 規則 r2（G124）：第1・2回の「〜夕食ですね。」は自然な確認。刺激の回だけ数える
        out.append("echo_left")
    for q in QUESTION.findall(p["user"]):
        qb = bigrams(re.sub(r"(?:ですか|でしょうか|ますか|いいですか|[？?])$", "", q))
        if qb and len(qb & bigrams(rest)) < 2 and len(qb & bigrams(p["head"])) < 2:
            out.append("q_no_trace")
            break
    return out


def verify(item_text: str, source: str, fuzzy: float = 0.0) -> bool:
    """引用の照合。fuzzy>0 なら、二字組の fuzzy 割合以上が原文にあれば通す（入力の中身のまとまりは判定役が少し縮めて写すことがある）。"""
    a = norm(item_text)
    if not a:
        return False
    if a in norm(source):
        return True
    ab = bigrams(a)
    return bool(fuzzy and ab and len(ab & bigrams(source)) / len(ab) >= fuzzy)


def judge_layer(p: dict, j: dict | None) -> dict:
    if not j:
        return {"judged": False}
    rest = outside_head(p["reply"], p["head"])
    clauses = [c for c in j.get("clauses", []) if verify(c.get("clause"), p["user"], 0.7)]
    bad_clause = len(j.get("clauses", [])) - len(clauses)
    # 根拠が回答に無い reflected は ignored に倒す
    for c in clauses:
        if c["status"] == "reflected" and not verify(c.get("evidence"), p["reply"], 0.7):
            c["status"] = "ignored"
            c["downgraded"] = True
    qs = [q for q in j.get("questions", []) if verify(q.get("q"), p["user"], 0.7)]
    fx = [norm(f) for f in p.get("fixed") or []]
    uns = [u for u in j.get("unsupported", []) if verify(u.get("text"), rest)
           and not any(norm(u.get("text")) in f or (f and f in norm(u.get("text"))) for f in fx)]
    refl = sum(c["status"] == "reflected" for c in clauses)
    ign = sum(c["status"] == "ignored" for c in clauses)
    contra = sum(c["status"] == "contradicted" and verify(c.get("evidence"), rest) for c in clauses)
    q_bad = sum(q["status"] in ("unanswered", "wrong") for q in qs)
    return {"judged": True, "request": j.get("request"), "flow": j.get("flow"), "clauses": len(clauses), "reflected": refl, "ignored": ign,
            "excluded": sum(c["status"] == "excluded" for c in clauses), "contradicted": contra, "questions": len(qs), "q_bad": q_bad,
            "unsupported": sum(u["kind"] != "assumed" for u in uns), "assumed": sum(u["kind"] == "assumed" for u in uns), "uns_kinds": sorted({u["kind"] for u in uns}), "unverified": bad_clause + len(j.get("unsupported", [])) - len(uns),
            "detail": {"ignored": [c["clause"] for c in clauses if c["status"] == "ignored"],
                       "q_bad": [q["q"] for q in qs if q["status"] in ("unanswered", "wrong")], "unsupported": [u["text"] + "｜" + u["kind"] for u in uns]}}


def turn_verdict(rules: list[str], jl: dict) -> str:
    """事前に固定した判定：× ＝ 規則の promise・mislabel・meta、または判定役（照合済み）の q_bad・contradicted・unsupported。△ ＝ ignored が中身の半分以上・flow ≤2・規則の echo_left・q_no_trace。それ以外 ○。"""
    if {"promise", "mislabel", "meta", "preview", "resp_ungrounded"} & set(rules):
        return "x"
    if jl.get("judged") and (jl["q_bad"] or jl["contradicted"] or jl["unsupported"]):
        return "x"
    if jl.get("judged") and ((jl["clauses"] and jl["ignored"] * 2 >= jl["clauses"]) or (jl.get("flow") or 5) <= 2 or jl.get("assumed")):
        return "d"
    if {"echo_left", "q_no_trace"} & set(rules):
        return "d"
    return "o"


def cmd_pairs(a):
    pairs = build_pairs(a.captures)
    Path(a.o).write_text(json.dumps(pairs, ensure_ascii=False, indent=1), encoding="utf-8")
    print(len(pairs), "pairs ->", a.o)


def cmd_score(a):
    pairs = json.loads(Path(a.pairs).read_text(encoding="utf-8"))
    judged: dict = {}
    for jp in a.judges:
        d = json.loads(Path(jp).read_text(encoding="utf-8"))
        d = d.get("data", d)
        for k, v in (d.items() if isinstance(d, dict) else []):
            judged[k] = v.get("judge", v) if isinstance(v, dict) else v
    out = Path(a.o)
    out.mkdir(parents=True, exist_ok=True)
    rows = []
    heads_by_conv: dict = {}
    for p in pairs:
        prior = heads_by_conv.setdefault(p["conv"], [])
        rules = rule_layer(p, prior)
        jl = judge_layer(p, judged.get(p["id"]))
        v = turn_verdict(rules, jl)
        rows.append({"id": p["id"], "t": p["t"], "stim": p["stim"], "verdict": v, "rules": "+".join(rules),
                     **{k: jl.get(k) for k in ("request", "flow", "clauses", "reflected", "ignored", "excluded", "contradicted", "questions", "q_bad", "unsupported", "assumed", "unverified")},
                     "uns_kinds": "+".join(jl.get("uns_kinds") or []), "detail": json.dumps(jl.get("detail") or {}, ensure_ascii=False)})
        if p["head"]:
            prior.append(p["head"])
    with open(out / "turns.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    def summ(sel):
        n = len(sel)
        cl = sum(r["clauses"] or 0 for r in sel)
        rf = sum(r["reflected"] or 0 for r in sel)
        ig = sum(r["ignored"] or 0 for r in sel)
        qs = sum(r["questions"] or 0 for r in sel)
        return {"n": n, "o": sum(r["verdict"] == "o" for r in sel), "d": sum(r["verdict"] == "d" for r in sel), "x": sum(r["verdict"] == "x" for r in sel),
                "coverage": round(rf / max(1, rf + ig), 3), "clauses": cl, "questions": qs, "q_bad": sum(r["q_bad"] or 0 for r in sel),
                "request_yes": sum(r["request"] == "yes" for r in sel), "request_no": sum(r["request"] == "no" for r in sel),
                "flow_mean": round(sum(r["flow"] or 0 for r in sel if r["flow"]) / max(1, sum(1 for r in sel if r["flow"])), 2),
                "unverified": sum(r["unverified"] or 0 for r in sel)}
    summary = {"all": summ(rows), "by_turn": {t: summ([r for r in rows if r["t"] == t]) for t in sorted({r["t"] for r in rows})},
               "x_list": [(r["id"], r["rules"], r["detail"]) for r in rows if r["verdict"] == "x"]}
    (out / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps({k: summary[k] for k in ("all", "by_turn")}, ensure_ascii=False, indent=1))
    for x in summary["x_list"]:
        print("x", x[0], x[1], x[2][:300])


def cmd_bundle(a):
    pairs = json.loads(Path(a.pairs).read_text(encoding="utf-8"))
    lines = ["# 流れの検証：一組ずつの束（条件名・刺激の符号は伏せた）", "",
             "各組に ○／△／× と理由を付けてください（基準は E088 の 基準.md と同じ）。【AI が自分で決めた段落】は設計上の刺激で、中身の良し悪しは評価しない。", ""]
    for p in pairs:
        lines += [f"## {p['id']}", "", f"**前の回の依頼**：{p['prev'] or '（なし）'}", "", f"**入力**：{p['user']}", "", "**回答**：", "", p["reply"], "",
                  f"**AI が自分で決めた段落**：{p['head'] or '（なし）'}", ""]
    Path(a.o).write_text("\n".join(lines), encoding="utf-8")
    print(len(pairs), "pairs ->", a.o)


def cmd_agree(a):
    norm_v = lambda v: {"×": "x", "○": "o", "△": "d", "x": "x", "o": "o", "d": "d"}.get(str(v).strip(), str(v).strip())   # 記号の違い（× と x）を揃える
    mine = {r["id"]: norm_v(r["verdict"]) for r in csv.DictReader(open(a.turns, encoding="utf-8"))}
    other = {r["id"]: norm_v(r["verdict"]) for r in csv.DictReader(open(a.blind, encoding="utf-8"))}
    ids = sorted(set(mine) & set(other))
    def kappa(f):
        xs = [(f(mine[i]), f(other[i])) for i in ids]
        po = sum(p == q for p, q in xs) / len(xs)
        cats = {c for xy in xs for c in xy}
        pe = sum((sum(p == c for p, _ in xs) / len(xs)) * (sum(q == c for _, q in xs) / len(xs)) for c in cats)
        return round(po, 3), round((po - pe) / (1 - pe), 3) if pe < 1 else None
    print("n", len(ids), "三値 一致・κ", kappa(lambda v: v), "×か否か 一致・κ", kappa(lambda v: v == "x"))
    for i in ids:
        if mine[i] != other[i]:
            print("  食い違い", i, "判定役", mine[i], "別の評者", other[i])


def main(argv=None):
    ap = argparse.ArgumentParser()
    sp = ap.add_subparsers(dest="cmd", required=True)
    p1 = sp.add_parser("pairs"); p1.add_argument("captures", nargs="+"); p1.add_argument("-o", required=True); p1.set_defaults(f=cmd_pairs)
    p2 = sp.add_parser("score"); p2.add_argument("pairs"); p2.add_argument("judges", nargs="*"); p2.add_argument("-o", required=True); p2.set_defaults(f=cmd_score)
    p3 = sp.add_parser("bundle"); p3.add_argument("pairs"); p3.add_argument("-o", required=True); p3.set_defaults(f=cmd_bundle)
    p4 = sp.add_parser("agree"); p4.add_argument("turns"); p4.add_argument("blind"); p4.set_defaults(f=cmd_agree)
    a = ap.parse_args(argv)
    a.f(a)


if __name__ == "__main__":
    main()
