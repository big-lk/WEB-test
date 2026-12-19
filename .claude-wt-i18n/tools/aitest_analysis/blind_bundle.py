"""条件名を伏せた刺激の束を作る（Codex の盲検の採点用。12/4 夜間）。

使い方：python blind_bundle.py CAPTURE.json PERSONAS.json --out bundle.json --key key.json [--seed 1204]
CAPTURE：{"<id>|<版>|<型>": {"turns": [{t, user, ai, cards}], ...}}
束の各項目：item（乱数の番号）、turn、interview（面接の 6 つ）、history（第1〜(t-1)回の参加者の入力と AI の回答の冒頭の段落）、
participant_now（その回の参加者の入力）、ai_reply（その回の AI の回答の全文）、cards（その回の右のカード 3 枚）。
版の名前・刺激の符号・生成側の採点は入れない。対応表（key）は別のファイルにし、採点者には渡さない。
"""
from __future__ import annotations

import argparse
import json
import random
from pathlib import Path


def build(capture: dict, personas: dict, seed: int = 1204) -> tuple[list[dict], dict]:
    iv = {p["id"]: p["iv"] for p in personas.get("P", [])}
    items, key = [], {}
    for k, v in capture.items():
        if not v.get("done") or not v.get("turns"):
            continue
        pid, ver, style = k.split("|")
        turns = {int(t["t"]): t for t in v["turns"]}
        for t in (3, 4, 5):
            if t not in turns:
                continue
            items.append({"_k": k, "_ver": ver, "turn": t, "interview": iv.get(pid) or v.get("iv") or [],
                          "history": [{"t": u, "participant": turns[u]["user"], "ai_first_paragraph": turns[u]["ai"].split("\n\n")[0]}
                                      for u in range(1, t) if u in turns],
                          "participant_now": turns[t]["user"], "ai_reply": turns[t]["ai"], "cards": turns[t]["cards"]})
    rnd = random.Random(seed)
    rnd.shuffle(items)
    out = []
    for n, it in enumerate(items, 1):
        name = f"B{n:03d}"
        key[name] = {"session": it.pop("_k"), "version": it.pop("_ver"), "turn": it["turn"]}
        out.append({"item": name, **it})
    return out, key


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("capture")
    ap.add_argument("personas")
    ap.add_argument("--out", required=True)
    ap.add_argument("--key", required=True)
    ap.add_argument("--seed", type=int, default=1204)
    a = ap.parse_args()
    bundle, key = build(json.loads(Path(a.capture).read_text(encoding="utf-8")), json.loads(Path(a.personas).read_text(encoding="utf-8")), a.seed)
    Path(a.out).write_text(json.dumps({"note": "条件名を伏せた束。版の名前・符号・生成側の採点は含まない。", "items": bundle}, ensure_ascii=False, indent=1),
                           encoding="utf-8")
    Path(a.key).write_text(json.dumps(key, ensure_ascii=False, indent=1), encoding="utf-8")
    print(len(bundle), "items")
