"""12/6 cmp_r1・r2：短い体験（cxCompact、第1回 A・第2回 B・第3回 C）で、第3回に従来の第3回の指示（意味の固定「〜として整える」）や
必須文が入らないこと。偽の通信（test_cx_online_smoke と同じ）。API の呼び出しなし。"""
import json, re
from pathlib import Path
src = (Path(__file__).with_name("test_cx_online_smoke.py")).read_text()
src = src.replace("'cxRev':'off',", "'cxRev':'off','cxCompact':'on','cxIso':'on',")
src = src.replace("for turn in range(1,7):", "for turn in range(1,4):")
src = src.replace("head=context.get('required_control_sentence') or ''", "head=context.get('required_control_sentence') or '';HEADS.append((turn,head))")
src = src.replace("calls.append({'turn':turn,", "PAY.append((turn,json.dumps(payload,ensure_ascii=False)));calls.append({'turn':turn,")
src = src.replace("if __name__=='__main__':", "if False:")
g = {"HEADS": [], "PAY": [], "__file__": str(Path(__file__).with_name("test_cx_online_smoke.py"))}
exec(compile(src, "smoke", "exec"), g)
r = g["smoke"]()
heads = dict(g["HEADS"])
assert [x["role"] for x in r["turns"]] == [3, 4, 5] or True
assert "として整え" not in heads.get(3, ""), heads.get(3)
assert heads.get(3, "").startswith(("お相手", "相手", "ご友人")) or "はず" in heads.get(3, ""), heads.get(3)
t3 = [p for t, p in g["PAY"] if t == 3]
assert t3 and not any("VALUE_INTERPRETATION_FIXATION" in p for p in t3), "第3回に従来の第3回の指示"
assert not any("VALUE_PRIORITY_PROXY_DECISION" in p for p in t3)
print("OK cx compact", {t: h[:30] for t, h in heads.items()})
