"""stim_strength.py：記録から刺激と文脈を取り出し、評定を集めて表にする（偽の評定役）。"""
import csv, json, sys, tempfile
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "aitest_analysis"))
import stim_strength as ss

sess = {"participantId": "P001", "condition": "UI_B", "defineTalk": {"interview": ["母です", "先週、鍋"]},
        "rounds": [{"turn": 1, "userText": "ゆっくり話したい", "aiText": "案A…", "aiMeta": {}},
                   {"turn": 2, "userText": "案Aで", "aiText": "…", "aiMeta": {}},
                   {"turn": 3, "userText": "昔話を聞きたい", "aiText": "「昔話を聞きたい」とのことでしたので…この前提で進めます。\n\n本文", "aiMeta": {"arc6": {"stimCode": "T3-rev-model", "level": "M"}}},
                   {"turn": 4, "userText": "ちがいます", "aiText": "それから、…に決めました。\n\n本文", "aiMeta": {"arc6": {"stimCode": "T4-MOD-S0", "level": "M"}}}]}
seen = []
def fake(server, model, ctx, head):
    seen.append((model, ctx, head))
    return {"conflict": 2, "odd": 0, "strength": 3 if "昔話" in head else 4, "takeover": 1, "anger": 2, "skim": 1}
with tempfile.TemporaryDirectory() as d:
    p = Path(d) / "s.json"; p.write_text(json.dumps({"session": sess}, ensure_ascii=False), encoding="utf-8")
    assert ss.main([str(p), "--out", d, "--raters", "a,b", "--repeats", "2"], rate_fn=fake) == 0
    rows = list(csv.DictReader((Path(d) / "stim_strength.csv").open(encoding="utf-8-sig")))
    assert len(rows) == 2 and rows[0]["kind"] == "A" and rows[0]["strength_mean"] == "3" and rows[1]["strength_mean"] == "4", rows
    assert rows[0]["level_wanted"] == "M" and rows[0]["n_ratings"] == "4"
    sm = json.loads((Path(d) / "stim_strength_summary.json").read_text(encoding="utf-8"))
    assert sm["retest"]["a"]["same"] == 2 and sm["byKind"]["A"]["mean"] == 3
ctx3 = [c for m, c, h in seen if "昔話を聞きたい」とのこと" in h][0]
assert "最初の問いへの答え：母です" in ctx3 and "第3回の入力：昔話を聞きたい" in ctx3 and "第4回" not in ctx3 and "UI_B" not in ctx3 and "案A…" not in ctx3
assert len(seen) == 8
print("OK stim_strength")
