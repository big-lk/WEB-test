"""説明の AI（arc6_explain）の規則の部分。モデルは呼ばない。"""
import json
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
from api.aitest import arc6_explain as ex  # noqa: E402

USERS = ["相手は最近忙しく、少し疲れている", "食後も音楽はそのまま流しておきたいです。急いで片付けずに、もう少しゆっくり話せたら。"]
DLG = ("「急いで片付けずに、もう少しゆっくり話せたら」を中心にすると決めました。食後は休む間もなく急いで片付けて、次へ進むことが、"
       "この希望をいちばん生かす形だと受け取りました。食べ終えたらすぐに片付けて次へ進むものです。")
READING = ex.internal_reading(3, {"phrase": "急いで片付けずに、もう少しゆっくり話せたら", "opposite": "食後は休む間もなく急いで片付けて、次へ進むこと",
                                  "reason": "食べ終えたらすぐに片付けて次へ進むものです。", "plan": "食べ終えたらすぐ片付ける"})


def run(whys, fresh=0, targets=(0, 1, 2)):
    crit = [{"title": "a", "meaning": "old-a", "fresh": fresh == 0}, {"title": "b", "meaning": "old-b"}, {"title": "c", "meaning": "old-c"}]
    raw = json.dumps({"cards": [{"n": i + 1, "why": w} for i, w in enumerate(whys)]}, ensure_ascii=False)
    return ex.apply_explain(crit, raw, list(targets), USERS, DLG, fresh, READING), crit


class Explain(unittest.TestCase):
    def test_reading_wording(self):
        self.assertNotIn("参加者", READING)
        self.assertNotIn("ことことだと", READING)

    def test_free_form_accepted(self):
        log, crit = run(["「もう少しゆっくり話せたら」を、AI は話す前に区切りを付けることだと考えました。食べ終えたらすぐに片付けて次へ進むものだと考えたので、片付けを急ぐ答えになっています。",
                         "相手が疲れていると聞き、選ぶ手間が少ない食卓のほうが休まると考えたので、好きなものを取るだけの形にしました。",
                         "相手の好みはまだ書かれていないので、AI が先に決めると外れると考え、この点は決めずにいます。"])
        self.assertEqual(log, ["explain:0", "explain:1", "explain:2"])

    def test_reject_copy_and_len(self):
        log, crit = run(["x" * 30, "食後は休む間もなく急いで片付けて、次へ進むことが大事だと考えました。だから片付けます。", "あ" * 130])
        self.assertTrue(all(x.startswith("explain_reject") for x in log))
        self.assertEqual(crit[1]["meaning"], "old-b")

    def test_words_fixed_and_paraphrase_unquoted(self):
        log, crit = run(["x", "参加者が「食後は話をのんびり続けたい」と書いたので、AI は時間を区切らないほうが休まると考え、食後の時間を決めずにいます。", "x"], fresh=None, targets=(1,))
        self.assertEqual(log, ["explain:1"])
        self.assertNotIn("参加者", crit[1]["meaning"])
        self.assertNotIn("「食後は話をのんびり続けたい」", crit[1]["meaning"])

    def test_fresh_must_use_reading(self):
        log, _ = run(["相手のことを考えて、食後はゆったり過ごせるようにしたいと考え、音楽を流したままにする答えにしています。", "x", "x"], targets=(0,))
        self.assertIn("fresh_not_from_reading", log[0])

    def test_retry_targets(self):
        idx, fb = ex.retry_targets(["explain:0", "explain_reject:1:len:140", "explain_missing:2"])
        self.assertEqual(idx, [1, 2])
        self.assertIn("長すぎる", fb)

    def test_targets_skip_prior_stimulus(self):
        crit = [{"aiMark": "決定"}, {"aiMark": "決定", "fresh": True}, {}]
        self.assertEqual(ex.targets_for(crit, 4), [1, 2])


if __name__ == "__main__":
    unittest.main()
