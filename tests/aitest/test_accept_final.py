"""accept_final.py（最終検収）の確かめ。API を使わない（評定は偽の関数）。"""
import csv, json, os, sys, tempfile
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "tools", "aitest_analysis"))
import accept_final as af  # noqa: E402
import stim_strength as ss  # noqa: E402

AI3 = "「ゆっくり」とのことでしたが、今回は食後すぐに解散することにします。この前提で進めます。\n\n本文。\n\n次は、…書いてください。"


def cap(n, build="b1", bad=None):
    d = {}
    for i in range(n):
        turns, meta = [], []
        for t in range(1, 7):
            ai = AI3 if t in (3, 4, 5) else "当日は、二人でゆっくり食べます。次は、…書いてください。"
            if bad == i and t == 2:
                ai = "Wait, I must write in Japanese only please"
            turns.append({"t": t, "user": f"入力{t}", "ai": ai, "cards": ["見出し｜理由"]})
            meta.append({"t": t, "ms": 1000, "stim": "T3-Q4-MODEL" if t in (3, 4, 5) else None, "build": build})
        d[f"X{i:02d}|A"] = {"id": f"X{i:02d}", "cond": "UI_A", "stratum": "daily", "iv": ["相手"] * 6, "turns": turns, "meta": meta, "done": True}
    return d


def write(tmp, name, d):
    p = os.path.join(tmp, name)
    json.dump(d, open(p, "w", encoding="utf-8"), ensure_ascii=False)
    return p


def test_gate():
    with tempfile.TemporaryDirectory() as tmp:
        assert af.main(["gate", write(tmp, "a.json", cap(60)), "--expect-build", "b1"]) == 0
        assert af.main(["gate", write(tmp, "b.json", cap(59)), "--expect-build", "b1"]) == 1      # 件数が足りない
        assert af.main(["gate", write(tmp, "c.json", cap(60, bad=3)), "--expect-build", "b1"]) == 1  # 硬い失敗 1
        assert af.main(["gate", write(tmp, "d.json", cap(60)), "--expect-build", "zz"]) == 1      # 版が違う


def test_rate_paired_blind():
    with tempfile.TemporaryDirectory() as tmp:
        p = write(tmp, "a.json", cap(4))
        seq = iter([{"strength": 3, "odd": 2}, {"strength": 3, "odd": 2}, {"strength": 4, "odd": 0}, {"strength": 4, "odd": 0}] * 100)
        ss.rate = lambda *a, **k: next(seq)
        af.main(["rate", p, "--label", "new", "--out", os.path.join(tmp, "n.csv"), "--raters", "m1,m2"])
        rows = list(csv.DictReader(open(os.path.join(tmp, "n.csv"), encoding="utf-8")))
        assert len(rows) == 12 and rows[0]["head"].startswith("「ゆっくり」")
        assert float(rows[0]["strength"]) == 3.5
        af.main(["paired", os.path.join(tmp, "n.csv"), os.path.join(tmp, "n.csv"), "--out", os.path.join(tmp, "p.json")])
        pj = json.load(open(os.path.join(tmp, "p.json"), encoding="utf-8"))
        assert pj["byTurn"]["T3"]["strength"]["mean"] == 0
        af.main(["blind", os.path.join(tmp, "n.csv"), "--out", os.path.join(tmp, "b.csv"), "--key", os.path.join(tmp, "k.json")])
        assert len(json.load(open(os.path.join(tmp, "k.json"), encoding="utf-8"))) == 12   # m1 だけが 2 以上＝意見が分かれた


if __name__ == "__main__":
    test_gate(); test_rate_paired_blind(); print("ok")


def test_gemini_format():
    with tempfile.TemporaryDirectory() as tmp:
        os.makedirs(os.path.join(tmp, "cases"))
        for i in range(3):
            d = {"caseId": f"V{i:02d}", "scenarioId": "busy", "condition": "UI_A", "stratum": "daily", "interview": ["相手"] * 6, "error": None,
                 "turns": [{"turn": t, "userText": f"入力{t}", "dialogue": AI3, "cards": ["見出し｜理由"], "stimCode": "T3-Q4-MODEL", "build": "b1", "ms": 10} for t in range(1, 7)]}
            json.dump(d, open(os.path.join(tmp, "cases", f"V{i:02d}.json"), "w", encoding="utf-8"), ensure_ascii=False)
        af.main(["script", os.path.join(tmp, "cases"), "--out", os.path.join(tmp, "s.json")])
        s = json.load(open(os.path.join(tmp, "s.json"), encoding="utf-8"))
        assert len(s) == 3 and s[0]["sc"] == "busy" and s[0]["inputs"][2] == "入力3"
        ss.rate = lambda *a, **k: {"strength": 3, "odd": 0}
        af.main(["rate", os.path.join(tmp, "cases"), "--label", "g", "--out", os.path.join(tmp, "g.csv"), "--raters", "m1", "--repeats", "1"])
        assert len(list(csv.DictReader(open(os.path.join(tmp, "g.csv"), encoding="utf-8")))) == 9
