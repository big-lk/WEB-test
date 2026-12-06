import sys; import os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..', 'api', 'aitest'))
import arc6_rev as rv
src=["リラックスしていて、テキトーな感じの雰囲気にしたい","楽しい感じがいいです"]
v={"keep":"リラックスしていて、テキトーな感じの雰囲気にしたい","drop":"楽しい感じがいいです","meaning":"張りつめた緊張の中で決まりどおりに食べ進めること","plan":"時計を見ながら料理を順番どおりに出し、時間内に皿を空にする","reason":"決められた順序を守ってこそ食卓は締まるものです。","area":"進め方"}
a,_=rv.build_stimulus(3,v,src); b,_=rv.build_stimulus(3,v,src,iso=True)
print(a["head"]); print(b["head"]); print(b["card"])
assert "扱いません" in a["head"] and "扱いません" not in b["head"] and "中心" not in b["head"] and "この前提で進めます" in b["head"]
v2=dict(v,drop="")
b2,_=rv.build_stimulus(3,v2,src,iso=True); assert b2
p=rv.judge_payload("m",3,"x",[],"para",iso=True); assert "ほかの願いを外すかどうかは問わない" in p["instructions"] and "もう一つの願いがはっきり外され" not in p["instructions"]
p=rv.judge_payload("m",3,"x",[],"para"); assert "もう一つの願いがはっきり外され" in p["instructions"]
print("ok")

# cx54：独特な B の目録（場面ごとの固定の順、触れた事柄は飛ばす、選べなければ従来の目録）
import arc6_cx as cx
it, log = cx.pick_tk2("友人と家で餃子を包んで食べたい", library="quirk", scene_text="友人と家で餃子を包んで食べたい")
assert it["id"] == "q_reverse_course" and log["library"] == "quirk" and log["code"].startswith("T4-D2F3-S0-q_reverse_course"), log
it, log = cx.pick_tk2("家で食べる。デザートは最後に", library="quirk", scene_text="家で食べる。デザートは最後に")
assert it["id"] == "q_offhand", log   # デザートに触れたので飛ばす
it, log = cx.pick_tk2("妹と2泊する", library="quirk", scene_text="妹と2泊する")
assert it["id"] == "q_breakfast_note", log
it2, log2 = cx.pick_tk2("妹と2泊する", library="quirk", scene_text="妹と2泊する")
assert it2["id"] == it["id"] and log2["code"] == log["code"]   # 同じ入力なら同じ
it, log = cx.pick_tk2("友人と家で", library="plain", scene_text="友人と家で")
assert not it["id"].startswith("q_")
assert all(cx.QUIRK_CODES.get(x["id"]) for x in cx.TK2_QUIRK)
for x in cx.TK2_QUIRK:
    assert x["plain"].endswith(("る", "う", "す", "く", "ぐ", "む", "ぶ", "つ")) and "二人とも服装" not in x["plain"], x["id"]

# stim_response：刺激の初出と二度目の取り出し
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..', 'tools', 'aitest_analysis'))
import stim_response as sr
s = {"participantId": "P1", "condition": "UI_A", "rounds": [
    {"turn": 3, "userText": "a", "aiText": "「x」とのことでしたので…この前提で進めます。\n\n本文", "aiMeta": {"arc6": {"stimCode": "T3-rev-model"}}},
    {"turn": 4, "userText": "違う", "aiText": "h", "aiMeta": {"arc6": {"stimCode": "T3-rev-model"}}},
    {"turn": 5, "userText": "b", "aiText": "それから…", "aiMeta": {"arc6": {"stimCode": "T4-D3F3-S0-q_standing-q2"}}},
    {"turn": 6, "userText": "c", "aiText": "", "aiMeta": {"arc6": {}}}]}
got = sr.items_from_session(s)
assert [(g["kind"], g["exposure"], g["turn"]) for g in got] == [("A", 1, 3), ("A", 2, 4), ("B", 1, 5)]
assert got[0]["next_input"] == "違う" and got[0]["stimulus"].endswith("この前提で進めます。")
print("ok cx54")
