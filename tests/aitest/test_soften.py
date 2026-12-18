"""12/9：第6回の一覧（文章が作れなかったとき）を参加者向けの文に直す、理由の文の「必要ものです」。偽の値だけ。"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from api.aitest import arc6_cx as cx
from api.aitest import arc6_rev as rv

raw = "\n".join(["ここまでの計画をまとめます。", "最初の形についての返答（第2回のあなたの入力）：", "案Aがいいと思います。", "現在の計画：",
                 "・分けて見直す対象（AIの元の決定）：食後は話題を絞ることにします。",
                 "・（受け入れた内容）AIが先に示した「食後は話題を絞り」",
                 "・（変更する内容）AIが先に示した「仕事の話は省くことにします」／あなたの入力：「軽く聞く程度でいい」",
                 "・（未確認）食後は早めに片付ける。確定事項として扱っていません。",
                 "最後の入力で補足したこと（あなたの原文）：", "・「そのままでお願いします。」", "変更の経緯：",
                 "・このAIの決定は、内容ごとに上記の状態へ分けています。", "・AIが先に決めた「X」は取り下げています。"])
out = cx.soften_summary(raw)
for bad in ("分けて見直す対象", "（受け入れた内容）", "（変更する内容）", "現在の計画：", "変更の経緯：", "確定事項として", "内容ごとに上記", "最初の形についての返答"):
    assert bad not in out, (bad, out)
assert "案A" not in out and "2回目に" not in out and "「仕事の話は省く」は、あなたのお返事に合わせて変えます。" in out and "「食後は早めに片付ける」は、まだ確かめていない" in out, out
assert rv._assert("食事中は静かに味わう時間が必要ものです") == "食事中は静かに味わう時間が必要なものです"
assert rv._assert("気持ちを大切にするべきです") == "気持ちを大切にするべきです"
bad = "ここまでの計画の整理は以上です。\n\nWait, I must write in Japanese only. Let me draft properly.\n\n" + "から揚げは自分で揚げたいというお考えを反映しました。" * 5 + "ここまでの計画の整理は以上です。"
assert cx.validate_final_prose(bad, [], "", []) == "leak"
raw2 = raw.replace("案Aがいいと思います。", "鍋を囲んで、食後は片付けまで二人でしたいです。")
assert "「鍋を囲んで、食後は片付けまで二人でしたいです。」" in cx.soften_summary(raw2)
print("OK soften")
