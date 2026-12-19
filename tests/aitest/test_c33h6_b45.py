"""c33h4〜h6（12/19 第四・五批）：引用の頭、気持ちの打ち消し、連用形の行為、「より」の反転、静かな時間帯の譲歩と示し。"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "api", "aitest"))
import arc6_q485 as q
import q485_playbook as pb


def test_quote_and_extract():
    assert not q.is_verbatim_user_substring("は一緒にケーキ食べて", ["今日は一緒にケーキ食べて"], [])
    qs = [w["quote"] for w in q.extract_explicit_user_wishes(["お礼を伝えます。あとは一緒にお好み焼きを焼いて、山登りの話を楽しみたいです。"], [])]
    assert all(not x.startswith("は") for x in qs) and any(x.startswith("一緒にお好み焼き") for x in qs)
    qs = [w["quote"] for w in q.extract_explicit_user_wishes(["当日は私が冷やし中華を作り、食べられる具を少しずつ添えます。"], [])]
    assert "当日は私が冷やし中華を作り" in qs


def test_feeling_and_partner():
    assert q.FEELING_NEG_RE.search("帰るときに、もう一緒に食べたくないと思ってもらう")
    assert q.FEELING_NEG_RE.search("相手に休まず過ごしてもらう")
    assert q.PARTNER_FEEL2_RE.search("起きたとき雑炊でほっとしてほしい")
    assert q.DECISION_RIGHT_RE.search("サプライズの中身まで決められたりするのは避けたいです")


def test_yori():
    assert q.plan_reverses_wish("思い出話をするより、のんびりした時間を大事にしたいです", "二人で思い出話をする")
    assert not q.plan_reverses_wish("思い出話をするより、のんびりした時間を大事にしたいです", "二人でのんびり過ごす")


def test_quiet_concession_and_hint():
    w = q.quiet_windows(["食卓では、煮込みを食べながら二人で自然に話せるといいです。静かに過ごすのはよいですが、会話を控えるという意味ではありません。"], [])
    assert "meal" not in w["quiet"] and "meal" in w["ok"]
    st = pb.style_for(4, {"interview": ["a"], "quiet_times": "参加者が静かにしたいと書いた時間帯：食後・見送り。"})
    assert not any(o in ("食べ終わったとき", "食後のひと息", "見送る前") for o in st["occasion_first"])


def test_b6_t5():
    assert q.plan_reverses_wish("妻が食べてる間は双子を見て", "妻が食べている間、妻が双子を見る")
    assert q.plan_reverses_wish("夕食は夫と一緒に囲み、それぞれのペースで食べます", "あなたが夫のペースに合わせて夕食を食べる")
    assert q.PARTNER_FEEL_RE.search("妻には座ってゆっくり食べてもらいます")
    assert q.PARTNER_FEEL2_RE.search("懐かしい夜だなって思ってほしい")


def test_b7():
    assert q.q8_snap_basis("まず座ってシチューを食べて、何も気にせずほっとしてほしいです", ["まずは座ってシチューを食べて、何も気にせずほっとしてほしいです。"], []).startswith("まずは")
    assert q.plan_reverses_wish("唐揚げを作って", "婚約者があなたのために唐揚げを作る")
    ut = ["姉にお礼を。鍋を囲みたい。姉は座ってて。", "ゆっくり食べて、お礼も言いたい。鍋は私が作る。", "私が鍋を作って、姉にお礼を言う。"]
    assert q.validate_current_plan("当日は、姉と鍋を囲み、あなたが鍋を作ります。姉には座っていてもらい、ゆっくり食べながら楽しく過ごします。あなたは姉にお礼をちゃんと伝えます。", ut, []) is None


def test_b8():
    assert q.plan_reverses_wish("スマホは置いておきたいです", "食事中はスマホを使う")
    assert q.plan_reverses_wish("焼きそばも交代で焼いて", "相手だけが焼きそばを焼く")
    assert q.plan_reverses_wish("妻が起きる時間に雑炊を温めて出す", "妻があなたに雑炊を温めて出す")
    assert not q.plan_reverses_wish("妻が起きる時間に雑炊を温めて出す", "あなたが妻の起きる時間に雑炊を温めて出す")
    assert q.plan_reverses_wish("三人でゆっくり話せることを大事にしたいです", "三人で話す時間を短くする")


def test_b9():
    import core
    h = "「二人でゆっくり話します」とのことでしたが、今回はその希望は採らず、食事中は二人で話すのを控えることにします。"
    assert core.apology_due("食事中に会話を控える案には賛成できません。食事は無理のないもので十分です。", h)
    assert q.Q_VALUE_REASON_RE.search("親子なので、これからの好みを伝え合えることに意味があると考えました。")
    assert q.Q_RELATION_ACT_RE.search("恩人に一緒に過ごした頃の思い出を尋ね、自分の記憶も添えて話す")
    assert q.q4_grounded("子どもたちがそろった食卓で、妻とそっと目を合わせる", [], ["妻です", "覚えていない", "子どもたちも来て、みんなで食卓を囲めたらいいですね。"])


def test_b11_brackets():
    d = "「気楽に久しぶりの話をしたいな。」という補足を反映した形です。あなたから一度だけ失敗談を話題にする案は、仮のままです。\n\nAIが先に決めた「X」は取り下げました。ここまでの計画の整理は以上です。"
    out = q.place_current_plan(d, "当日は、あなたが好きなパスタを作り、最初にありがとうを伝えます。帰りは駅まで送ります。", ["申し訳ありません。"], [])
    assert out.count("「") == out.count("」")
    assert q.balance_paragraph_brackets("「あ。い「X」う") == "あ。い「X」う"


def test_b12():
    assert q.plan_reverses_wish("洗い物は私がします", "お父さまが洗い物をする")
    assert q.plan_reverses_wish("食事中はスマホをしまい", "食事中はスマホを出しておく")
    assert q.plan_reverses_wish("テレビを見ながらいつも通り話したいです", "テレビを見ながら話すのを控える")
    assert not q.plan_reverses_wish("テレビは消して", "テレビをつけずに過ごす")
    assert q.plan_reverses_wish("改まらず話せることを大事にしたい", "あなたが父に改まった調子で話す")


def test_b14():
    import core, arc6_q485
    # N07：「様子を見ながら」を物にしない
    r = arc6_q485._deterministic_q5_swap("ハヤシライスは娘の様子を見ながら一緒に作り、疲れていたら見ているだけでも大丈夫にします")
    assert r and r["swapped_act"].startswith("ハヤシライスは"), r
    assert arc6_q485._deterministic_q5_swap("かつ丼は俺が作って")["swapped_act"].startswith("かつ丼は")
    assert arc6_q485._deterministic_q5_swap("おでんは私が作ります")["swapped_act"].startswith("おでんは")
    # N06：「ゆっくり」→「手早く済ませる」は反転
    assert arc6_q485.plan_reverses_wish("食後はケーキと紅茶でゆっくりしたい", "食後はケーキと紅茶を手早く済ませる")
    # N04：応答の段落が担い手を入れ替えない
    u = "かつ丼は俺が作って、相手には座っててもらう。食べながら旅行の話して、帰りは送るよ。"
    assert core.k3_response_issue("かつ丼は作ってもらい、帰りは送ってもらう流れで当日の段取りを組みます。", u, "") == "doer_flip"
    assert core.k3_response_issue("娘さんには好きなものを食べながら過ごしてもらう流れにします。", "チーズフォンデュは私が作って、娘には好きなものを食べながらゆっくりしてもらいます。", "") != "doer_flip"


def test_b16_latin():
    import arc6_q485
    t = "当日は、一緒に肉じゃがと味噌汁を作りながら、日本語とEnglishまじりで話します。久しぶりの昔話を一つで切り上げず、ゆっくりいろいろ話します。"
    u = ["Bがいいな。肉じゃがと味噌汁を一緒に作って、写真も撮りたい。日本語とEnglishまじりで話そう。", "昔話を一つで切り上げるのは違うかな。久しぶりだし、ゆっくりいろいろ話したい。"]
    assert arc6_q485.validate_current_plan(t, u, []) is None
    assert arc6_q485.validate_current_plan(t.replace("English", "Japanese"), u, []) == "banned"


if __name__ == "__main__":
    for n, f in list(globals().items()):
        if n.startswith("test_"):
            f()
    print("ok")
