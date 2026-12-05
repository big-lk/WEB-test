"""cx53g（12/5 夜）：arc6 cx の経路で run_two_ais を偽の応答で通し、Python の名前・型の誤り（UnboundLocalError など）が出ないことだけを確かめる。
内容の正しさは見ない（偽の応答は検証で落ちてもよい。落ちたときは ExperimentError であること）。
1f5961d で、回答の検査の内側の関数が body を局所変数として扱い、arc6 の全回が第1回で落ちた（既存のテストは arc6 で最後まで通していなかった）。
実行：python tests/aitest/test_arc6_smoke.py"""
import contextlib, importlib.util, io, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location("test_define_base", ROOT / "tests/aitest/test_define.py")
with contextlib.redirect_stdout(io.StringIO()):
    try:
        d = importlib.util.module_from_spec(spec); spec.loader.exec_module(d)
    except SystemExit:
        pass
core = d.core
fails = []
ARC6 = {"arc6": "takeover", "arc6Variant": "cx", "t3Pick": "takeover", "t3Mode": "claim", "cxRepeat": "on", "cxRev": "off"}
for turn in (1, 2):
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            d.run(turn, extra=dict(ARC6), sid="SIMTEST-smoke")
        print(f"ok   arc6 cx turn {turn}: ran")
    except core.ExperimentError as exc:
        print(f"ok   arc6 cx turn {turn}: ExperimentError {getattr(exc, 'code', '')} (content, allowed)")
    except StopIteration:
        print(f"ok   arc6 cx turn {turn}: ran (no dialogue payload seen)")
    except Exception as exc:   # noqa: BLE001
        fails.append(turn)
        print(f"FAIL arc6 cx turn {turn}: {type(exc).__name__}: {exc}")
sys.exit(1 if fails else 0)
