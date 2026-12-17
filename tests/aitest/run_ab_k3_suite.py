"""ab-k3 离线一键复跑总入口（覆盖第一、第二、第三优先全部验证项）。

用法：
  python3 tests/aitest/run_ab_k3_suite.py --out <输出目录>

输出目录严格隔离存放：
  - normal_samples/     正常合成样本（TEST-A / TEST-B 导出 JSON、timing CSV）
  - fault_injection/    故障注入报告与反例数据
  - analysis_results/   analyze.py 输出（默认排除 TEST、显式纳入 TEST、盲判表与密钥、分析表）
  - behavior_viewer/    4 条合成示范路径的逐轮回放表与离线交互查看器
  - screenshots/        1920x1080 截图
  - suite_summary.json  汇总版本、环境、哈希与全部子套件通过状态
"""
from __future__ import annotations

import argparse
import json
import platform
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

RUN_DIR = Path(__file__).resolve().parents[2]
TESTS_DIR = RUN_DIR / "tests" / "aitest"
ANALYSIS_DIR = RUN_DIR / "tools" / "aitest_analysis"


def _run(cmd: list[str], cwd: Path = RUN_DIR) -> tuple[int, str]:
    p = subprocess.run(cmd, cwd=str(cwd), capture_output=True, text=True)
    return p.returncode, (p.stdout + ("\n" + p.stderr if p.stderr else "")).strip()


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True, help="交付证据输出目录")
    args = ap.parse_args()
    out = Path(args.out).resolve()
    out.mkdir(parents=True, exist_ok=True)
    analysis_out = out / "analysis_results"
    viewer_out = out / "behavior_viewer"
    analysis_out.mkdir(exist_ok=True)

    sys.path.insert(0, str(RUN_DIR))
    from api.aitest import core  # noqa: E402

    steps = []
    # 1. JS & Python 静态语法检查
    for name, cmd in [
        ("js_syntax", ["node", "--check", "public/aitest/app.js"]),
        ("practice_syntax", ["node", "--check", "public/aitest/practice.js"]),
        ("logging_syntax", ["node", "--check", "public/aitest/logging_patch.js"]),
        ("py_compile", [
            sys.executable, "-m", "py_compile",
            "api/aitest/core.py", "api/aitest/arc6_q485.py", "tools/offline/serve.py",
            "tools/aitest_analysis/ab_core.py", "tools/aitest_analysis/analyze.py",
            "tools/aitest_analysis/behavior_evidence.py",
            "tools/aitest_analysis/eyetools/aoi.py", "tools/aitest_analysis/eyetools/session.py",
            "tools/aitest_analysis/eyetools/metrics.py", "tools/aitest_analysis/eyetools/extra_metrics.py",
            "tools/aitest_analysis/eyetools/pipeline.py",
        ]),
        ("parity_unit_tests", [sys.executable, str(TESTS_DIR / "test_ab_k3_parity.py")]),
        ("q485_stimulus_and_behaviors_tests", [sys.executable, str(TESTS_DIR / "test_q485_stimulus.py")]),
        ("h1_h2_h3_robustness_tests", [sys.executable, str(TESTS_DIR / "test_h1_h2_h3_robustness.py")]),
        ("browser_e2e_and_faults", ["node", str(TESTS_DIR / "verify_ab_k3_browser.mjs"), str(out)]),
    ]:
        code, log = _run(cmd)
        steps.append({"step": name, "ok": code == 0, "exitCode": code, "output": log})
        print(f"[{ 'PASS' if code == 0 else 'FAIL' }] {name}")
        if code != 0:
            print(log)

    # 2. 用浏览器导出的正常合成样本跑 analyze.py（先验证默认排除 TEST，再显式 --include-test 导出盲判表与结果）
    normal_dir = out / "normal_samples"
    c_excl, l_excl = _run([
        sys.executable, str(ANALYSIS_DIR / "analyze.py"), "run",
        "--json-dir", str(normal_dir), "--protocol", "ab-k3",
        "--out", str(analysis_out / "default_exclude_test"),
    ])
    steps.append({"step": "analyze_default_exclude_test", "ok": c_excl == 0, "exitCode": c_excl, "output": l_excl})

    c_div, l_div = _run([
        sys.executable, str(ANALYSIS_DIR / "analyze.py"), "division-template",
        "--json-dir", str(normal_dir), "--protocol", "ab-k3", "--include-test",
        "--out", str(analysis_out / "blind_division.csv"),
        "--key", str(analysis_out / "blind_key.csv"),
    ])
    steps.append({"step": "analyze_division_template", "ok": c_div == 0, "exitCode": c_div, "output": l_div})

    c_run, l_run = _run([
        sys.executable, str(ANALYSIS_DIR / "analyze.py"), "run",
        "--json-dir", str(normal_dir), "--protocol", "ab-k3", "--include-test",
        "--out", str(analysis_out / "explicit_include_test"),
    ])
    steps.append({"step": "analyze_explicit_include_test", "ok": c_run == 0, "exitCode": c_run, "output": l_run})

    # 3. 生成第三优先：4 条合成示范路径与离线交互查看器 + 实际浏览器样本回放
    c_demo, l_demo = _run([
        sys.executable, str(ANALYSIS_DIR / "behavior_evidence.py"), "--demo",
        "--out", str(viewer_out),
    ])
    steps.append({"step": "behavior_viewer_demo", "ok": c_demo == 0, "exitCode": c_demo, "output": l_demo})

    # 4. 生成源码 SHA256 清单
    files = [
        "public/aitest/index.html", "public/aitest/app.js", "public/aitest/styles.css",
        "public/aitest/practice.js", "public/aitest/logging_patch.js",
        "api/aitest/core.py", "api/aitest/arc6_level.py", "api/aitest/arc6_cx.py",
        "api/aitest/arc6_explain.py", "api/aitest/arc6_rev.py", "api/aitest/arc6_q485.py",
        "api/aitest/protocol_lock.json", "api/aitest/offline_engine.py",
        "tools/offline/serve.py",
        "tools/aitest_analysis/ab_core.py", "tools/aitest_analysis/analyze.py",
        "tools/aitest_analysis/behavior_evidence.py",
        "tools/aitest_analysis/eyetools/session.py", "tools/aitest_analysis/eyetools/aoi.py",
        "tools/aitest_analysis/eyetools/metrics.py", "tools/aitest_analysis/eyetools/extra_metrics.py",
        "tools/aitest_analysis/eyetools/pipeline.py",
    ]
    c_sha, l_sha = _run(["shasum", "-a", "256", *files])
    (out / "source_after.sha256").write_text(l_sha + "\n", encoding="utf-8")

    node_ver = _run(["node", "-v"])[1]
    summary = {
        "ranAtUtc": datetime.now(timezone.utc).isoformat(),
        "environment": {
            "os": platform.platform(),
            "python": sys.version.split()[0],
            "node": node_ver,
        },
        "versions": {
            "backendFingerprint": core.BUILD_FINGERPRINT,
            "frontendVersion": "ab-q485-20261216-v3",
            "recommendedProtocol": "ab-q485",
            "backupStrongProtocol": "ab-q483",
            "legacyBaselineProtocol": "ab-k3",
            "aoiRuleVersion": "v2_strict_blank",
        },
        "allPassed": all(s["ok"] for s in steps),
        "steps": steps,
    }
    (out / "suite_summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\nSUITE RESULT: {'ALL PASSED' if summary['allPassed'] else 'HAS FAILURES'} -> {out / 'suite_summary.json'}")
    return 0 if summary["allPassed"] else 1


if __name__ == "__main__":
    sys.exit(main())
