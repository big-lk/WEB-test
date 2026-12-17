"""c22（TEST-1217B、12/17 孔の通し）：第5回の取りやめの一文が消えた／第6回の引用に「今回はその希望は採らず、」が残った。"""
import sys, pathlib, unittest
ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "api")); sys.path.insert(0, str(ROOT / "api" / "aitest"))
from aitest import arc6_q485 as q
from aitest import core

HEAD = "「テレビをつけてまま二人でゆくっりしたいです」とのことでしたが、今回はその希望は採らず、二人でゆっくり過ごす間はテレビを消しておくことにします。画面に頼らず休めると考えたからです。この前提で進めます。"
ACK = "なお、前の回にこちらで決めた「あなたから一度だけ、食後にお茶を飲みながらテレビを見るか尋ねる」ことは、ご指摘を受けて取りやめます。"


class T(unittest.TestCase):
    def test_ack_survives_state_drop(self):
        d = HEAD + "\n\n" + ACK + "食後はテレビを見ながら過ごします。夕食後はテレビを消したまま過ごす段取りにします。\n\n次は、自由に書いてください。"
        out, dropped = q.drop_body_contradicting_swap(d, HEAD, "テレビをつけてまま二人でゆくっりしたいです", "二人でゆっくり過ごす間はテレビを消しておく")
        self.assertIn(ACK, out)
        self.assertIn("食後はテレビを見ながら過ごします。", dropped)   # 本文の引用どおりの文は従来どおり外す

    def test_oppose_head_re(self):
        m = core.OPPOSE_HEAD_RE.match(HEAD)
        self.assertTrue(m)
        self.assertEqual(m.group(2), "二人でゆっくり過ごす間はテレビを消しておく")


if __name__ == "__main__":
    unittest.main()
