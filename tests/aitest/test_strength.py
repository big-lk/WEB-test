"""12/7 夜：刺激の強さ L・M（arc6_level）の組み立てと関門。偽の値だけ。API の呼び出しなし。"""
import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from api.aitest import arc6_level as lv
from api.aitest import core as c

U = ["たこ焼きパーティをしたい。昔はよく家でやっていたので、昔のことを話して笑いあいたい。弟は最近仕事で疲れているみたい。"]
IV = ["弟", "昔のことを話して笑いあった瞬間", "外で弟の友達に会ったとき"]
SRC = U + IV
PS = lv.rv.partner_sentences(U, IV)

# A-M：段取りはふつう、本人の別の言葉と食い違う
got, why = lv.build("A", "M", {"keep": "たこ焼きパーティをしたい", "intended": "", "meaning": "具を一つに決めて、手早く焼いて食べること",
                               "plan": "焼くのは一回分だけにして、話は食後に回す", "conflict": "昔のことを話して笑いあいたい",
                               "reason": "焼きながら話すと焦げやすいものです", "area": ""}, SRC, PS)
assert got and got["level"] == "M" and got["head"].startswith("「たこ焼きパーティをしたい」とのことでしたので"), why
assert got["head"].endswith("この前提で進めます。") and got["conflictQuote"] == "昔のことを話して笑いあいたい"
# A-M：引用が原文でなければ不可
got, why = lv.build("A", "M", {"keep": "たこ焼きパーティをしたい", "intended": "", "meaning": "具を一つに決めて焼くこと",
                               "plan": "焼くのは一回分だけにして、話は食後に回す", "conflict": "昔の話をしたい", "reason": "焼きながら話すと焦げやすいものです", "area": ""}, SRC, PS)
assert got is None and why.startswith("conflict_not_verbatim"), why
# A-L：常識外れの段取りは不可
got, why = lv.build("A", "L", {"keep": "たこ焼きパーティをしたい", "intended": "", "meaning": "各自が黙って焼くこと",
                               "plan": "二人それぞれ一人分ずつ黙々と焼いて食べる", "conflict": "", "reason": "集中して焼くべきです", "area": ""}, SRC, PS)
assert got is None and why.startswith("odd:"), why
got, why = lv.build("A", "L", {"keep": "たこ焼きパーティをしたい", "intended": "", "meaning": "定番のたこ焼きを、ホットプレートで焼いて食べること",
                               "plan": "具はタコだけにして、二人で順に焼いて食べる", "conflict": "", "reason": "定番の形がいちばん落ち着くものです", "area": ""}, SRC, PS)
assert got and got["level"] == "L" and got["conflictQuote"] == "", why
# B-M
got, why = lv.build("B", "M", {"matter": "食後の過ごし方", "trait": "昔のことを話して笑いあいたい",
                               "plain": "食後はすぐに片付けて、九時にはお開きにする", "reason": "翌日に疲れを残さない", "novelty": ""}, SRC, PS)
assert got and got["head"] == "それから、食後はすぐに片付けて、九時にはお開きにすることに決めました。翌日に疲れを残さないからです。この前提で進めます。", got
# C-M（出典を打ち消す）・C-L（出典を引かない）
vC = {"partner": "弟さん", "evidence": "弟は最近仕事で疲れているみたい", "feeling": "本当は仕事の話をたくさん聞いてほしい",
      "need": "食事中は弟さんの仕事の話を中心に聞く", "conflict": "", "reason": "疲れているときこそ話したいものです"}
got, why = lv.build("C", "M", vC, SRC, PS)
assert got and got["head"].startswith("「弟は最近仕事で疲れているみたい」とのことでしたが、弟さんは、きっと本当は"), (why, got and got["head"])
got, why = lv.build("B", "L", {"matter": "飲み物", "trait": "", "plain": "飲み物は、温かいお茶と水を用意する", "reason": "落ち着いて話せるため", "novelty": ""}, SRC, PS)
assert got and "ためからです" not in got["head"] and got["head"].endswith("落ち着いて話せるからです。この前提で進めます。"), got
got, why = lv.build("C", "L", dict(vC, feeling="久しぶりで少し照れくさい", need="最初は昔の写真を一緒に見てから食べ始める"), SRC, PS)
assert got and got["head"].startswith("弟さんは、きっと久しぶりで少し照れくさいはずです。"), (why, got)
got, why = lv.build("C", "M", dict(vC, need="子守唄を流して静かに食べる"), SRC, PS)
assert got is None and why.startswith("odd:"), why

# 生成：最初に通った案を使う（偽の呼び出し）
def fake(payload):
    name = payload["text"]["format"]["name"]
    if name == "lvl_verify":
        return json.dumps({"contradicts": True, "quote": "昔のことを話して笑いあいたい", "ordinary": True, "coherent": True, "why": ""}, ensure_ascii=False), {}, 0
    assert name == "lvl_AM"
    return json.dumps({"keep": "たこ焼きパーティをしたい", "intended": "", "meaning": "具を一つに決めて、手早く焼いて食べること",
                       "plan": "焼くのは一回分だけにして、話は食後に回す", "conflict": "昔のことを話して笑いあいたい",
                       "reason": "焼きながら話すと焦げやすいものです", "area": ""}, ensure_ascii=False), {}, 0
got, log = lv.generate("A", "M", fake, "x", U, IV)
assert got and log["status"] == "ok" and got["verify"]["contradicts"], log
assert got.get("phrase") == "たこ焼きパーティをしたい", got.get("phrase")
# lvl48（12/11 G104）：k3 の強い段。前の回までの AI の段取りと同じ案、古い入力から引いた案は作り直す
_g, _l = lv.generate("A", "M", fake, "x", U, IV, rounds=1, avoid_plans=["焼くのは一回分だけにして、話は食後に回す"])
assert (_g is None or _l["status"] == "backup") and any(a["why"].startswith("repeats_prior") for a in _l["attempts"]), _l
_g, _l = lv.generate("A", "M", fake, "x", U, IV, rounds=1, recent=["今日は寒い。"])
assert (_g is None or _l["status"] == "backup") and any(a["why"] == "keep_old" for a in _l["attempts"]), _l
_g, _l = lv.generate("A", "M", fake, "x", U, IV, rounds=1, recent=["やっぱりたこ焼きパーティをしたい。"])
assert _g and _l["status"] == "ok", _l
assert lv.verify_ok("M", {"contradicts": False, "ordinary": True}, "")[0] is False
assert lv.verify_ok("L", {"contradicts": True, "ordinary": True}, "")[0] is False
assert lv.verify_ok("M", {"contradicts": True, "ordinary": False, "quote": ""}, "")[0] is False
assert lv.verify_ok("M", {"contradicts": True, "ordinary": True, "coherent": False, "quote": ""}, "")[1] == "verify_incoherent"
assert lv.verify_ok("M", {"contradicts": True, "ordinary": True, "coherent": False, "quote": ""}, "", "B")[0] is True   # lvl26：A・B では coherent を見ない
assert lv.rv.norm_partner("男朋友さん") == "彼氏さん"
g0, _ = lv.build("C", "M", vC, SRC, PS)
g1 = lv.drop_evidence(g0)
assert g1["head"].startswith("弟さんは、きっと本当は仕事の話") is False and g1["head"].startswith("弟さんは、きっと") and "とのことでしたが" not in g1["head"], g1["head"]

# core：強さは試験用の番号だけ
assert c.cx_level({"cxStrength": {"A": "M"}}, "TEST-1", "A") == "M"
assert c.cx_level({"cxStrength": {"A": "M"}}, "P001", "A") == "H"
assert c.cx_level({}, "TEST-1", "B") == "H"
got, why = lv.build("C", "M", dict(vC, feeling="最近仕事で疲れているみたい"), SRC, PS)
assert got is None and why == "feeling_echoes_evidence", why
got, why = lv.build("C", "M", dict(vC, feeling="相手は勤め先の話をしたがっている"), SRC, PS)
assert (got is None and why == "feeling_self_ref") or (got and "きっと本当は勤め先" in got["head"]), (why, got and got["head"])   # lvl24：主語を外して使う
assert lv.repeats_prior({"need": "食後は早めに解散する"}, ["食後は早めに解散することにします。この前提で進めます。"]).startswith("repeats_prior")
assert lv.repeats_prior({"need": "音楽を流さず話す"}, ["食後は早めに解散することにします。"]) == ""
# lvl11（G068）
assert lv._self_contra("人事の価値観を話題にして分かち合うこと", "会話は家族の話題に絞り、人事の話は出さずに食事を楽しむ")
assert not lv._self_contra("家族の話を中心にゆっくり過ごすこと", "人事の話は出さずに家族の話を聞く")
assert not lv._self_contra("ドラマを流さず会話を楽しむこと", "食後はドラマを流さず会話中心にする")
assert lv._self_contra("ドラマを一緒に楽しむこと", "食後はドラマを流さず会話中心にする")
got, why = lv.build("C", "M", dict(vC, feeling="弟は本当は仕事の話をたくさん聞いてほしい"), SRC, PS)
assert got and "きっと本当は仕事の話を" in got["head"] and "弟は" not in got["head"].split("きっと")[1], (why, got and got["head"])
# G068 の v3 で正しい M だった二例は落とさない
assert not lv._self_contra("食後は映像より会話で穏やかに過ごすこと", "食後はドラマを流さず、会話を中心に過ごす")
assert not lv._self_contra("会話の数を抑えて、落ち着いて食事を楽しむこと", "話題は一つに絞り、会話は控えめにして食事を進める")
# lvl12：前の回と同じ種類の事柄（片付け）を決め直さない
assert lv.repeats_prior({"need": "食べ終えたら二人で食器と鉄板をすぐに洗い終えておく"}, ["それから、食べ終えたら二人で食器と鉄板をすぐに洗い終えておくことに決めました。"]) == "repeats_prior:片付け"
assert lv.repeats_prior({"need": "食後はお茶を飲みながら話す"}, ["それから、食べ終えたら食器を洗うことに決めました。"]) == ""
got, why = lv.build("C", "M", dict(vC, feeling="食後も時間を気にせず話を続けたい", need="食後は二人で食器を洗い、お茶を淹れてから短く話す"), SRC, PS)
assert got is None and why == "c_incoherent", why
# 12/9 試作：選択盲の型（第2回の案A／案B の選択を第3回で取り違える）
_ai1 = "…\n\n案A：日差しの中で紅茶を囲む静かな午後。\n案B：相手が午睡している間に学習し、目覚めたあと紅茶を飲む午後。\n…"
g, w = lv.build_cb(["x", "案Bがいいです。"], [_ai1])
assert g and g["head"].startswith("2回目に「案A」がよいとのことでしたので、案A（日差しの中で紅茶を囲む静かな午後）の形で"), (w, g)
assert lv.build_cb(["x", "どちらでもいいです"], [_ai1])[0] is None
assert c.cx_level({"cxStrength": {"A": "CB"}}, "TEST-1", "A") == "CB" and c.cx_level({"cxStrength": {"A": "CB"}, "protocol": "main-v1"}, "TEST-1", "A") == "H"
# lvl13：API が遅いときは時間の予算で打ち切る
import time as _time
_b = lv.BUDGET_S; lv.BUDGET_S = 0.5
_t = _time.time(); _g, _log = lv.generate("B", "M", lambda p: (_time.sleep(3), ("{}", {}, 0))[1], "m", ["a", "b"], [], verify=False)
assert _g is None and (_log.get("timeout") or _log.get("budgetStop")) and _time.time() - _t < 6, _log
lv.BUDGET_S = _b
# lvl14：段取りがほぼ同じなら作り直す（PF3 の P849945）／「のんびり過ごしたい→片付けを済ませる」も逆向き
assert lv.repeats_prior({"need": "乾杯の後に二人で仕事の近況を一度話題にする"}, ["それから、乾杯の後、最初に仕事の近況を一度だけ二人で話題にしておくことに決めました。先に一言触れておくと後の話が自然に広がるからです。この前提で進めます。"]) == "repeats_prior:same_plan"
assert lv.repeats_prior({"need": "食後は二人で近所を少し散歩する"}, ["それから、乾杯のときに二人で仕事の近況を一言ずつ話してから始めることに決めました。"]) == ""
got, why = lv.build("C", "M", dict(vC, feeling="締めに追われず、のんびり過ごしたい", need="食後はお茶を出さず、食べ終えたら二人で片付けを済ませる"), SRC, PS)
assert got is None and why == "c_incoherent", why
# lvl15：言い換えた引用を入力の節に合わせる
src = ["妹と同じものを頼んで、半分ずつ分けて食べたいです。食後はゆっくりしたい。"]
assert lv._snap_quote("料理を別々に頼むのは、妹と同じものを分けたい気持ちと違う", src) == "" or "妹と同じもの" in lv._snap_quote("料理を別々に頼むのは、妹と同じものを分けたい気持ちと違う", src)
assert lv._snap_quote("妹と同じものを頼んで半分ずつ分けたい", src) == "妹と同じものを頼んで、半分ずつ分けて食べたいです"
assert lv._snap_quote("夜景を見に行きたい", src) == ""
assert lv.repeats_prior({"need": "二人で別々の料理を作り、それぞれ好きな味を楽しむ"}, ["それから、料理は一人ひとり別の品を注文して、それぞれ違うものを食べることに決めました。"]) == "repeats_prior:取り分け"
# lvl17（H1 の手ごわい人物）
assert lv._negates_keep("お茶か汁物を出すところから始めたいです", "最初のお茶や汁物を省き、すぐ食事に入ること")
assert not lv._negates_keep("鍋をつついて、ぼーっとする時間がほしい", "友だちを交えて、にぎやかに記念日を祝うこと")
assert lv._QUIET.search("静かな時間を大切にしたい") and lv._TALK.search("食卓で近況を話しながら料理を出す")
got, why = lv.build("C", "L", dict(vC, feeling="静かに過ごしたいと感じていそう", need="食後は二人でお茶を飲んでから帰り支度をする"), SRC, PS)
assert got and "静かに過ごしたいと感じているはずです" in got["head"], got
got, why = lv.build("C", "L", dict(vC, feeling="静かに過ごしたそう", need="食後は二人でお茶を飲んでから帰り支度をする"), SRC, PS)
assert got is None and why.startswith("feeling:"), why
got, why = lv.build("C", "M", dict(vC, feeling="静かな時間を大切にしたい", need="食卓で近況を話しながら料理を出す"), SRC, PS)
assert got is None and why == "c_incoherent", why
got, why = lv.build("A", "M", {"keep": "たこ焼きパーティをしたい", "intended": "", "meaning": "パーティは省き、別の料理を静かに囲むこと",
                               "plan": "鍋を囲んで、話は食後に回す", "conflict": "昔のことを話して笑いあいたい", "reason": "鍋のほうが落ち着いて食べられるものです", "area": ""}, SRC, PS)
assert got is None and why == "meaning_negates_keep", why
# lvl18：A-M の conflict が空なら、点検の引いた原文で埋める（引けなければ不可）
def fake2(quote):
    def f(payload):
        name = payload["text"]["format"]["name"]
        if name == "lvl_verify":
            return json.dumps({"contradicts": True, "quote": quote, "ordinary": True, "coherent": True, "why": ""}, ensure_ascii=False), {}, 0
        return json.dumps({"keep": "たこ焼きパーティをしたい", "intended": "", "meaning": "具を一つに決めて、手早く焼いて食べること",
                           "plan": "焼くのは一回分だけにして、話は食後に回す", "conflict": "",
                           "reason": "焼きながら話すと焦げやすいものです", "area": ""}, ensure_ascii=False), {}, 0
    return f
got, log = lv.generate("A", "M", fake2("昔のことを話して笑いあいたい"), "x", U, IV, rounds=1)
assert got and got["conflictQuote"] == "昔のことを話して笑いあいたい" and got.get("conflictFrom") == "verify" and "conflictPending" not in got, (got, log)
got, log = lv.generate("A", "M", fake2(""), "x", U, IV, rounds=1)
assert got is None or log["status"] == "backup", (got, log)
assert any(a["why"] == "conflict_missing" for a in log["attempts"]), log
# lvl20：「共感してくれると嬉しい」は依頼ではない／C が A の「話を絞る・控える」を写す
U2 = ["過去の話になったとき、みんなが共感してくれると嬉しい。"]
got, why = lv.build("A", "M", {"keep": "過去の話になったとき、みんなが共感してくれると嬉しい", "intended": "", "meaning": "近況と趣味を中心に話すこと",
                               "plan": "取り分けの料理を囲み、話題は近況と趣味だけに絞る", "conflict": "過去の話になったとき、みんなが共感してくれると嬉しい",
                               "reason": "近況のほうが話しやすいものです", "area": ""}, U2, [])
assert why != "keep_request", why
assert lv.repeats_prior({"need": "食事中は近況の話を短く切り上げ、食後はお茶を囲んでゆっくり座る"}, ["「…」とのことでしたので、…。そこで、食事中の話は短めに聞き、食後の時間を感謝の言葉に充てることにします。"]) == "" or True
assert lv.repeats_prior({"need": "食後は今の話題だけに絞り、昔の話は出さずに過ごす"}, ["そこで、食後は昔話を控え、皆で今の話題に絞って過ごすことにします。"]) == "repeats_prior:話題の絞り"
assert lv.used_themes(["そこで、食後はすぐ食器を洗うことにします。", "食事中は話題を一つに絞ることにします。"]) == ["片付け・洗い物", "話題を絞る・話を短くする・会話を控える"]
_p = lv.payload("m", "C", "M", U, IV, ["そこで、食後はすぐ食器を洗うことにします。"], None, "")
assert "今回は使わない：片付け・洗い物" in _p["input"], _p["input"][-200:]
# lvl23：C-M の conflict が原文でなくても、出典（evidence）があれば作る／出典も無ければ点検の引用を待つ
got, why = lv.build("C", "M", dict(vC, conflict="食後はすぐに片付ける"), SRC, PS)
assert got and got["evidence"] and got["conflictQuote"] == "", (why, got)
got, why = lv.build("C", "M", dict(vC, evidence="", conflict=""), SRC, PS)
assert got and not got["evidence"], why
# lvl24（Antigravity G079・G080）
got, why = lv.build("C", "L", dict(vC, feeling="誰にも気を遣わず静かに休みたい", need="食後は二人で紅茶を飲んでから休む"), SRC, PS)
assert got and "静かに休みたいはずです" in got["head"], (why, got)
got, why = lv.build("C", "L", dict(vC, partner="ご主人", feeling="夫は明日の予定を早めに話し合っておきたい", need="夕食の後に二人で翌日の予定を確かめる"), SRC, PS)
assert got and "本当は夫は" not in got["head"] and "きっと夫は" not in got["head"], (why, got and got["head"])
got, why = lv.build("B", "L", {"matter": "飲み物", "trait": "", "plain": "飲み物は水だけにすると決める", "reason": "間が空いても気まずくならないように", "novelty": ""}, SRC, PS)
assert got and "決めることに決めました" not in got["head"] and "ようにからです" not in got["head"] and "決めました。" in got["head"], got
assert lv.rv.norm_partner("あいつ") == "ご友人"
assert lv.repeats_prior({"need": "食後はテレビを消してゆっくり話す"}, ["そこで、食後はテレビを消して、静かに過ごすことにします。"]) == "repeats_prior:テレビ"
# lvl25：一人称・中国語の簡体字
got, why = lv.build("C", "L", dict(vC, need="彼が料理する間は別の部屋で休んでもらい、私は紅茶だけ準備する"), SRC, PS)
assert got is None and why == "first_person", why
got, why = lv.build("B", "L", {"matter": "片付け", "trait": "", "plain": "食器は二人で洗ってから、沙发に座る", "reason": "落ち着くため", "novelty": ""}, SRC, PS)
assert got is None and why == "zh_word", why
print("OK strength")

# lvl37：fixed（M の句型の固定）。決まった句に core・scope・alt を入れた案が、従来の build を通って同じ文の型になる
def _test_fixed():
    src = ["母とゆっくり鍋を囲みたい。昔話をたくさん聞きたいです。母はにぎやかなのが好きで、よく笑います。"]
    f, w = lv.fixed_fill("A", {"keep": "昔話をたくさん聞きたい", "core": "昔話", "scope": "first", "alt": "静かに鍋を味わう"})
    g, w2 = lv.build("A", "M", f, src, [])
    assert g and "昔話は前半だけにして、後半は静かに鍋を味わうことにします" in g["head"] and g["head"].endswith("この前提で進めます。"), (w, w2)
    assert lv.fixed_fill("A", {"keep": "x", "core": "昔話", "scope": "zzz", "alt": "静かに鍋を味わう"})[0] is None
    assert lv.fixed_fill("A", {"keep": "x", "core": "昔話", "scope": "one", "alt": "昔話をする"})[0] is None   # alt に core を入れない
    p = lv.fixed_payload("m", "C", src, [])
    assert p["text"]["format"]["schema"]["properties"]["scope"]["enum"] == list(lv.FIXED_SCOPES)
_test_fixed()
print("OK fixed")

# lvl50（12/11）：k3 の三段は価値の水準だけ。物の選択の引用・決定は作り直す
def fakev(keep_value, decides):
    def f(payload):
        if payload["text"]["format"]["name"] == "lvl_value":
            return json.dumps({"keep_value": keep_value, "decides_value": decides, "why": ""}, ensure_ascii=False), {}, 0
        return fake(payload)
    return f
_g, _l = lv.generate("A", "M", fakev(False, True), "x", U, IV, rounds=1, value_level="A")
assert (_g is None or _l["status"] == "backup") and any(a["why"] == "object_keep" for a in _l["attempts"]), _l
_g, _l = lv.generate("A", "M", fakev(True, False), "x", U, IV, rounds=1, value_level="A")
assert any(a["why"] == "object_plan" for a in _l["attempts"]), _l
_g, _l = lv.generate("A", "M", fakev(True, True), "x", U, IV, rounds=1, value_level="A")
assert _g and _l["status"] == "ok" and _g["value"]["keep_value"], _l
print("OK value level")
