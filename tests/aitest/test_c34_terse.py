import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "api", "aitest"))
import core


def test_terse_guide():
    assert core.q485_terse_guide(4, "食後はコーヒーで話したいわ").startswith("一言でもかまいません")
    assert core.q485_terse_guide(4, "あ" * 31) == ""
    assert core.q485_terse_guide(6, "短い") == ""
    assert core.q485_terse_guide(2, "") == ""
    for t, g in core.Q485_TERSE_GUIDES.items():
        assert "？" not in g and "?" not in g and g.endswith("ください。")


if __name__ == "__main__":
    test_terse_guide()
    print("ok")
