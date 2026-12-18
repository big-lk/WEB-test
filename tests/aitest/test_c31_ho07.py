"""c31（2026-12-18）：保留例 HO07（寡黙な息子）で見つかった二つの不具合。
1) 第3回：言葉を使わない関わり（会釈・うなずき・笑顔）が Q_RELATION_ACT_RE に入らず、三度とも備用の文に落ちた。
2) 第5回：「あなたが息子を休ませない」のような、人への気遣いを打ち消しただけの段取りが通った。"""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from api.aitest import arc6_q485 as q


def test_nonverbal_relational():
    for a in ["正月のことを思い返しながら、息子にそっと笑顔を向ける",
              "正月のことを思い浮かべ、息子と静かにうなずき合う",
              "息子と目を合わせて静かに会釈し合う",
              "娘に感謝を込めて会釈する"]:
        assert q.Q_RELATION_ACT_RE.search(a), a
    for a in ["照明を少し落とす", "好物の唐揚げを用意する", "お茶をいれておく"]:
        assert not q.Q_RELATION_ACT_RE.search(a), a


def test_negation_only():
    assert q.negation_only("息子が疲れてるので休ませたい", "あなたが息子を休ませない")
    assert q.negation_only("相手にくつろいでほしい", "相手をくつろがせない")
    # 設計どおりの肯否・担い手の入れ替えは通す
    assert not q.negation_only("相手には気兼ねなくお酒を飲んで欲しいです", "相手がお酒を飲まない")
    assert not q.negation_only("教わった茶碗蒸しを出したいです", "あなたが教わった茶碗蒸しを出さない")
    assert not q.negation_only("食事中はテレビもつけたくないです", "テレビをつけておく")
    assert not q.negation_only("自分で焼きたい", "相手が焼く")
    assert not q.negation_only("母を座らせたい", "あなたが母に材料を切ってもらう")
    assert "negation_only" in q._Q85_RETRY_NOTES


if __name__ == "__main__":
    test_nonverbal_relational(); test_negation_only(); print("OK")


def test_care_wish_has_fallback():
    """c31b：negation_only で止まる型の希望には、規則の予備（partner_join_swap）が必ずある。"""
    pj = q.partner_join_swap(["姉はたぶん疲れてるけど、最後くらいゆっくり甘えさせてあげたい"], ["来月結婚する姉"])
    assert pj and "姉" in pj["swapped_act"] and pj["quote"] == "最後くらいゆっくり甘えさせてあげたい"
    for w in ["母にはくつろいでほしい", "弟を休ませたい", "父には楽させたい"]:
        assert q._NOBURDEN_RE.search(w), w


if __name__ == "__main__":
    test_care_wish_has_fallback(); print("OK c31b")
