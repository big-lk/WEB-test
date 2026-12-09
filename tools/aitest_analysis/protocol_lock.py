"""正式版の凍結（12/9）。

使い方：
  python tools/aitest_analysis/protocol_lock.py            # いまの build と、凍結した正式版の build を表示
  python tools/aitest_analysis/protocol_lock.py --set main-v2   # いまのコードを main-v2 として凍結する（使用者の確認のあとだけ）
  python tools/aitest_analysis/protocol_lock.py SESSION.json ...  # 記録ごとに、どの build で動いたかと、凍結と一致したかを表示

正式版のコードを変えたら build が変わり、記録の meta.protocolBuildMatch が false になる（凍結から外れたことが分かる）。
作業版（?protocol=dev）で直してから、使用者が確かめた版を新しい名前（main-v3 など）で凍結する。
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "api" / "aitest"))
LOCK = ROOT / "api" / "aitest" / "protocol_lock.json"


def main(argv: list[str]) -> int:
    import core  # noqa
    lock = json.loads(LOCK.read_text(encoding="utf-8")) if LOCK.exists() else {}
    if argv[:1] == ["--set"] and len(argv) == 2:
        lock[argv[1]] = core.BUILD_FINGERPRINT
        LOCK.write_text(json.dumps(lock, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"{argv[1]} = {core.BUILD_FINGERPRINT}")
        return 0
    if not argv:
        print(f"いまの build: {core.BUILD_FINGERPRINT}　正式版（?protocol=main）: {core.PROTOCOL_FORMAL}")
        for k, v in lock.items():
            print(f"  凍結 {k}: {v}{'　← いまのコードと同じ' if v == core.BUILD_FINGERPRINT else ''}")
        return 0
    for path in argv:
        s = json.loads(Path(path).read_text(encoding="utf-8"))
        rows = [r.get("aiMeta") or r.get("meta") or {} for r in s.get("rounds", [])]
        builds = sorted({str(m.get("protocolBuild")) for m in rows if m.get("protocolBuild")})
        protos = sorted({str(m.get("protocol")) for m in rows if m.get("protocol")})
        match = [m.get("protocolBuildMatch") for m in rows if m.get("protocol")]
        ok = bool(match) and all(match)
        print(f"{s.get('participantId')}: protocol={'/'.join(protos) or '-'} build={'/'.join(builds) or '-'} 凍結と一致={'はい' if ok else 'いいえ'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
