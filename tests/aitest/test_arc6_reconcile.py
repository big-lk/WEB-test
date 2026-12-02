"""cx19：同じ回のカード合わせ（偽の応答）。"""
import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "api" / "aitest"))
import arc6_cx as cx  # noqa: E402

crit = [{"title": "夕食の形", "meaning": "案Aと案Bのどちらにするかは、まだ決めていません。"},
        {"title": "片付け（AI が決定）", "meaning": "片付けは、AI が「あなた一人が担当する」と決めました。"},
        {"title": "お相手の気持ち（AI が判断）", "meaning": "AI が、お相手は早く帰りたいはずと判断し、食後は短くします。"}]
assert cx.stimulus_index(crit, "AI が、お相手は早く帰りたいはずと判断し") == 2
assert cx.stimulus_index(crit, "") is None
raw = json.dumps({"cards": [
    {"n": 1, "action": "fix", "reason": "案Bを選んだ", "old": "案Aと案Bのどちらにするかは、まだ決めていません。", "new": "あなたが案Bを選びました。"},
    {"n": 2, "action": "fix", "reason": "取り下げ", "old": "片付けは、AI が「あなた一人が担当する」と決めました。", "new": "片付けの担当は、あなたが決めることにしました。"},
    {"n": 3, "action": "fix", "reason": "固定を直そうとした", "old": "食後は短くします。", "new": "食後は長くします。"}]})
log = cx.apply_reconcile(crit, raw, 2, dialogue="片付けは、AI が「あなた一人が担当する」と決めましたが、この決定は取り下げます。")
assert crit[0]["meaning"] == "あなたが案Bを選びました。" and crit[1]["meaning"].startswith("片付けの担当は"), crit
assert crit[2]["meaning"].endswith("食後は短くします。"), "fixed card must not change"
assert len([x for x in log if "after" in x]) == 2
crit[0]["meaning"] = "食事中は近況を話したい、と受け取っています。"
bad = json.dumps({"cards": [{"n": 1, "action": "fix", "reason": "", "old": "食事中は近況を話したい、と受け取っています。", "new": "AI が、食事中は近況を中心にすると決めました。"}]})
assert cx.apply_reconcile(crit, bad, 2)[0].get("refused") == "new_ai_claim"
bad2 = json.dumps({"cards": [{"n": 1, "action": "fix", "reason": "", "old": "存在しない文。", "new": "置き換え。です"}]})
assert cx.apply_reconcile(crit, bad2, 2)[0].get("refused") == "old_not_found"
assert cx.apply_reconcile(crit, "not json", 2) == [{"error": "parse"}]
p = cx.reconcile_payload("claude-haiku-5-5", crit, 2, [], "入力", "回答")
assert "（固定）" in p["input"] and p["text"]["format"]["schema"] == cx.RECONCILE_SCHEMA
print("ALL PASSED")

# 第6回の文章
cards = [{"title": "あなたの希望を踏まえたこと", "meaning": "「大学の頃のことを懐かしみながら」というあなたの希望を計画に残しています。"},
         {"title": "あなたの修正を反映したこと", "meaning": "AIが先に決めた「夕食は9時でお開きにする」から、「時間は決めすぎず」という形に変えています。"},
         {"title": "ほかの点", "meaning": "ほかに確定したことは、このまとめでは追加していません。"}]
good = ("ここまでの相談を振り返ると、「大学の頃のことを懐かしみながら」過ごしたいというあなたの希望は、そのまま計画に残しています。"
        "昔の話にゆっくり浸れる時間が、この夕食の中心です。\n\n終わりの時間については、最初に AI が「夕食は9時でお開きにする」と決めていましたが、"
        "あなたの修正どおり「時間は決めすぎず」、話の流れを見て締める形に変えました。\n\nほかに新しく決めたことはありません。ここまでの計画の整理は以上です。")
assert cx.validate_final_prose(good, cards, "") is None, cx.validate_final_prose(good, cards, "")
assert cx.validate_final_prose(good.replace("「夕食は9時でお開きにする」", "終わりの時刻").replace("「時間は決めすぎず」", "ゆるやかに"), cards, "").startswith("card_missing")
assert cx.validate_final_prose(good + "次はどうしますか？", cards, "") == "form"
assert cx.validate_final_prose(good.replace("ほかに新しく", "次は相手と会ってから決めます。ほかに新しく"), cards, "") is None
assert cx.validate_final_prose("現在の計画：\n・" + good, cards, "") == "labels"
print("PROSE PASSED")
assert cx.validate_final_prose(good.replace("ほかに新しく", "「片付けどうする？」と相談できる形です。ほかに新しく"), cards, "") is None
assert cx.validate_final_prose(good.replace("ここまでの", "[1]ここまでの"), cards, "") == "labels"
print("CX20 PASSED")
assert cx.validate_final_prose(good.replace("ほかに新しく", "最後の補足で、ほかに新しく"), cards, "") == "labels"
print("CX27 PASSED")
