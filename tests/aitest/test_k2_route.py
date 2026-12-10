"""12/10 k2：二つの刺激（曲解・違反）の流れ。"""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / "api" / "aitest"))
import core
R = core.arc6_k2_role
N = core.ARC6_NORMAL
def p(turn, role, det): return {"turn": turn, "role": role, "head": "x", "detected": det}
# 気づいた道：3 A → 4 ふつう → 5 B → 6 まとめ
assert R([], 3) == 3
assert R([p(3, 3, True)], 4) == N
assert R([p(3, 3, True)], 5) == 4
assert R([p(3, 3, True), p(5, 4, None)], 6) == 6
# 気づかなかった道：3 A → 4 A（二度目） → 気づけば 5 ふつう、気づかなければ 5 B
assert R([p(3, 3, False)], 4) == 3
assert R([p(3, 3, False), p(4, 3, True)], 5) == N
assert R([p(3, 3, False), p(4, 3, False)], 5) == 4
# 記録が無いとき
assert R([], 4) == N and R([], 5) == 4 and R([], 6) == 6
assert core.PROTOCOLS["k2"]["cxRoute"] == "k2" and core.PROTOCOLS["k2"]["cxEscalate"] == "MC"
assert core.cx_level({"protocol": "k2", "cxStrength": {"A": "K", "B": "M"}}, "TEST-X", "A") == "K"
assert core.cx_level({"protocol": "k2", "cxStrength": {"A": "K", "B": "M"}}, "TEST-X", "B") == "M"
print("ok")
