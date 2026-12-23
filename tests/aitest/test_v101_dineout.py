"""例文はすべて作ったもの（参加者の文は公開リポジトリに入れない）。
v1.0.1（12/23）：夕食そのものが外食の人の希望を、第5回の的から外さない。別の日・今度の外食は従来どおり外す。"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "api", "aitest"))
import arc6_q485 as q

WISH = "外食の店を私が探して案内し、店で話しながら二人で食事を楽しむ"
REST = "気を張らずに心が休まる時間であってほしい"


def _flags(text):
    return [w for w in q.extract_explicit_user_wishes([REST, text], ["友人"]) if w["quote"] == text]


def test_tonight_dineout_is_in_scope():
    for t in (WISH, "店に行って二人でゆっくりご飯を食べたい"):
        w = _flags(t)
        assert w and all(x.get("offScope") != "1" for x in w), t


def test_other_day_stays_out():
    for t in ("別の日に外食の店を探したい", "今度は一緒に外食の店を探したい", "次回は二人でお店に行きたい", "またあの店に行きたい"):
        assert q.OFF_SCOPE_RE.search(t), t


def test_draft_passes_the_rejecting_check():
    ws = q.extract_explicit_user_wishes([REST, WISH], ["友人"])
    assert q.quote_in_candidates(WISH, ws)
    assert not q._only_flagged(WISH, ws, lambda w: w.get("partnerFeel") == "1" or w.get("offScope") == "1")
    assert q.quote_matches_swapped_act(WISH, "相手が外食の店を探す") and q.plan_reverses_wish(WISH, "相手が外食の店を探す")


if __name__ == "__main__":
    for f in (test_tonight_dineout_is_in_scope, test_other_day_stays_out, test_draft_passes_the_rejecting_check):
        f()
    print("ok")
