"""c32（12/19）：第6回の「当日の形」の段落と、代わりの形の言い方の揺れ。"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "api" / "aitest"))
import arc6_q485 as q  # noqa: E402
import arc6_cx as cx  # noqa: E402

USERS = ["これまでの２５年のブランクを埋め、家族の話で懐かしさの共有をしたり、近年の企業の就職事情を共有できるとよい",
         "B案を基本に検討してください。",
         "鮭とジャガイモを中心にしてよいです。私はお酒が飲めませんが、相手には気兼ねなくお酒を飲んで欲しいです。",
         "お互いに社会的な立場を背う状況になっていますが、学生時代のようなフランクな雰囲気にしたい。",
         "昔話に加え、互いの組織が考える現在のデザインに対する考え方を共有するための、簡単な資料の共有ができるとよいです。",
         "私はお酒を飲めないので、相手のみが気軽にのめる状況を作る方法を提案してください。"]
EX = ["相手にあなたのお酒を注いでもらう", "最近見つけたお気に入りをお互いに一つずつ紹介し合う"]


def test_validate():
    ok = ("当日は、鮭とジャガイモを中心にした料理を囲み、あなたはお酒を飲まず、相手には気兼ねなくお酒を飲んでもらいます。"
          "家族の話や昔話に加え、互いの組織のデザインについての簡単な資料を共有し、学生時代のようなフランクな雰囲気で過ごします。")
    assert q.validate_current_plan(ok, USERS, EX) is None
    assert q.validate_current_plan("今回は" + ok[3:], USERS, EX) == "start"
    assert q.validate_current_plan(ok.replace("学生時代", "「学生時代」"), USERS, EX) == "banned"
    assert q.validate_current_plan(ok.replace("家族の話や昔話に加え", "最近見つけたお気に入りをお互いに一つずつ紹介し合い"), USERS, EX) == "uses_ai_plan"
    bad = "当日は、ラーメンと餃子をテイクアウトして、ボードゲームで盛り上がり、最後に花火を見ながら記念撮影をします。夜景の見える公園まで散歩して、帰りにコンビニでアイスを買い、翌朝は早起きして温泉に行きます。"
    assert q.validate_current_plan(bad, USERS, EX) == "not_grounded"


def test_place():
    apo = "先ほどは、あなたのご希望に沿わずこちらで先に決めてしまい、申し訳ありません。ご指摘に合わせて直します。"
    body = apo + "\n\nAIが先に決めた「…」は取り下げました。計画の中心は、あなたが書いた「鮭」のままです。ここまでの計画の整理は以上です。\n\n乾杯のときに伝える形にします。"
    out = q.place_current_plan(body, "当日は、鮭を囲みます。", [apo], ["乾杯のときに伝える形にします。"])
    paras = out.split("\n\n")
    assert paras[0] == apo
    assert paras[1] == "当日は、鮭を囲みます。乾杯のときに伝える形にします。"
    assert "計画の中心" not in out and out.rstrip().endswith("以上です。")


def test_exclude():
    st = [{"decision": "「二人で静かに乾杯します」とのことでしたが、今回はその希望は採らず、二人でにぎやかに乾杯することにします。", "origin": "AI", "status": "撤回"},
          {"decision": "x", "item": "鍋の話", "status": "引用", "view": "quote"}]
    ex = q.t6_exclude_items(st, [])
    assert any("にぎやかに乾杯" in e for e in ex) and not any("鍋の話" in e for e in ex)


def test_topic_norm():
    alt = cx.topic_alternatives("食卓では会話を控える", "食事中も何気ない話をしたいです。黙って食べるより、のんびり話せたらと思います。")
    assert alt and alt[0][0].startswith("食事中も何気ない話")


def test_choice_only_and_you():
    s = "前\n最初の形についての返答（第2回のあなたの入力）：\nB案を基本に検討してください。\n現在の計画：\n最初の形についての返答（第2回のあなたの入力）："
    out = cx.strip_choice_only(s)
    assert "B案" not in out and out.startswith("前") and out.endswith("：")
    assert "鍋にしたい" in cx.strip_choice_only("最初の形についての返答（第2回のあなたの入力）：\n鍋にしたいです。")
    out = q.place_current_plan("A\n\n以上です。", "当日は、X。", ["A"], ["始めに「私は飲めない」と伝え、私は水で過ごすという形にします。"])
    assert "「私は飲めない」" in out and "あなたは水で過ごす" in out
    ok = ("当日は、鮭とジャガイモを中心にした料理を囲み、私はお酒を飲まず、相手には気兼ねなくお酒を飲んでもらいます。"
          "家族の話や昔話に加え、互いの組織のデザインについての簡単な資料を共有し、学生時代のようなフランクな雰囲気で過ごします。")
    assert q.validate_current_plan(ok, USERS, EX) == "banned"
    P = "当日は、鮭を囲み、あなたはお酒を飲まず、相手は気兼ねなくお酒を飲める形にします。"
    out = q.place_current_plan("A\n\nAIが先に決めた「相手にお酒を勧めない」は取り下げ、この点は決めずに残しています。以上です。", P, ["A"], [])
    assert "取り下げました。この点は、上に書いた当日の形のとおりです。" in out
    out = q.place_current_plan("A\n\nAIが先に決めた「食後に散歩に出る」は取り下げ、この点は決めずに残しています。", P, ["A"], [])
    assert "決めずに残しています" in out


if __name__ == "__main__":
    for f in (test_validate, test_place, test_exclude, test_topic_norm, test_choice_only_and_you):
        f()
        print("ok", f.__name__)
    print("0 failure(s)")
