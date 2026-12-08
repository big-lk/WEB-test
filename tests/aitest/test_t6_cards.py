"""12/9（Antigravity G077）：第6回の状態カードの見出しと説明の食い違い（R1〜R4）。偽の値だけ。"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from api.aitest import core as c

W = ["料理は一品にして、買い物リストは作らず残り物で作ることにします。"]
assert c.t6_card_issue("取り下げたAIの考え", "「献立はもういい」とあったので、そのため先に置いた買い物の案を下げ、残り物で作る形に寄せています。", W) == "revives_withdrawn"
assert c.t6_card_issue("取り下げたAIの考え", "「献立はもういい」とあったので、残り物で作る案は外し、あなたの判断に任せる形にしています。", W) == ""
assert c.t6_card_issue("取り下げたAIの考え", "「席を交ぜる」「片付けを皆で分ける」は前提として守り、変えずに残しています。") == "withdrawn_title_mismatch"
assert c.t6_card_issue("取り下げたAIの考え", "先に置いた祝いの言葉の段取りは外し、いつもどおりの流れを優先しています。") == ""
assert c.t6_card_issue("まだ基準にしていないこと", "まだ確かめていません。そこで食後の昔話は残し、今の話題へつなぐ形を選んでいます。") == "pending_asserts_adopted"
assert c.t6_card_issue("まだ基準にしていないこと", "AI が先に置いた考えは、まだ確かめていないため、判断の基準にはしていません。") == ""
assert c.t6_card_issue("修正した基準", "「AI の案」は、「お茶は二人でいいや」というあなたの考えを基準にしています。") == "meta_quote"
print("OK t6 cards")
