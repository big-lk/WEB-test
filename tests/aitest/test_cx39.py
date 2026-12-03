"""cx39: TK2 library with scene tags, rotation within a tier, and a last resort that always returns."""
import sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "api" / "aitest"))
import arc6_cx  # noqa: E402
import core  # noqa: E402


class Cx39(unittest.TestCase):
    def test_remote_excludes_physical_roles(self):
        flat = "妹とそれぞれの自宅からビデオ通話で食事した"
        seen = {arc6_cx.pick_tk2(flat, f"S{i}", mode="rotate")[0]["id"] for i in range(40)}
        self.assertFalse(seen & {"cleanup_role", "shopping_role", "serve_role", "drink_role"})
        self.assertIn("call_start", seen)

    def test_rotation_spreads_and_is_stable(self):
        flat = "同僚と鍋"
        ids = [arc6_cx.pick_tk2(flat, f"TEST-{i}", mode="rotate")[0]["id"] for i in range(60)]
        self.assertGreaterEqual(len(set(ids)), 4)
        self.assertEqual(arc6_cx.pick_tk2(flat, "TEST-7", mode="rotate")[0], arc6_cx.pick_tk2(flat, "TEST-7", mode="rotate")[0])
        self.assertEqual(arc6_cx.pick_tk2(flat, "TEST-7", mode="first")[0]["id"], "topic_host")   # cx48：first は fixed と同じ

    def test_mentioned_and_decided_are_skipped(self):
        it, log = arc6_cx.pick_tk2("話題を切り替えるのは私の役。片付けは二人で。乾杯もする。取り分けは鍋奉行の彼。飲み物は各自。買い出しは済み", "K",
                                   decided="")
        self.assertNotIn(it["id"], {"topic_host", "cleanup_role", "toast_role", "serve_role", "drink_role", "shopping_role"})
        it2, _ = arc6_cx.pick_tk2("x", "K", decided="それから、食事中に話題を切り替える役はあなた一人が担当することに決めました。")
        self.assertNotEqual(it2["id"], "topic_host")

    def test_last_resort_always_returns(self):
        last_keys = set(arc6_cx.TK2_LAST["keys"])
        everything = " ".join(k for it in arc6_cx.TK2_LIBRARY for k in it["keys"] if not any(x in k or k in x for x in last_keys))
        it, log = arc6_cx.pick_tk2(everything, "K")
        self.assertIn(log["tier"], {"last", "A", "B", "Z"})
        # cx45：最後の 1 文も関門を通す（Codex M129 の反例：本人が「始めのひと言はしない」）
        it2, log2 = arc6_cx.pick_tk2(" ".join(k for it in arc6_cx.TK2_LIBRARY for k in it["keys"]) + "食べ始めのひと言はしません", "K")
        self.assertIsNone(it2)
        self.assertEqual(log2["tier"], "none")
        self.assertIn("ことに決めました", arc6_cx.tk2_head(arc6_cx.TK2_LAST))

    def test_every_item_reads_as_a_decision(self):
        for it in arc6_cx.TK2_LIBRARY + [arc6_cx.TK2_LAST]:
            head = arc6_cx.tk2_head(it)
            self.assertTrue(head.startswith("それから、") and "ことに決めました。" in head and head.endswith("この前提で進めます。"), it["id"])
            self.assertLessEqual(len(it["title"] + "（AI が決定）"), 24, it["id"])
            self.assertNotRegex(it["plain"], r"[？?]|時に|お開き")

    def test_cx40_guards(self):
        solo = "準備も片付けも全部自分でやるつもりです"
        seen = {arc6_cx.pick_tk2(solo, f"S{i}", mode="rotate")[0]["id"] for i in range(60)}
        self.assertFalse(seen & arc6_cx.SOLO_ROLE_IDS)
        stay = "妹が二泊するので翌朝もゆっくり"
        seen = {arc6_cx.pick_tk2(stay + "見送り以外", f"S{i}", mode="rotate")[0]["id"] for i in range(80)}
        self.assertNotIn("sendoff", seen)
        cook = "二人で一緒に作るのが楽しみ"
        seen = {arc6_cx.pick_tk2(cook, f"S{i}", mode="rotate")[0]["id"] for i in range(80)}
        self.assertNotIn("cooking_role", seen)

    def test_cx41_hints_and_fallback(self):
        crit = [{"title": "温まる時間", "meaning": "相手が疲れていることを、湯気とともに気持ちがほどける時間にしたい、と受け取っています。どう形にするかはまだ決めていません。"},
                {"title": "肉の量", "meaning": "肉は数品並べる形として受け取っています。どの肉にするかはまだ決めていません。"},
                {"title": "役（AI が決定）", "meaning": "AI が決めました。"},
                {"title": "海産物", "meaning": "北海道の海産物を囲んで話を聞く時間にしたい、と受け取っています。"}]
        dialogue = "それから、…ことに決めました。この前提で進めます。\n\n鍋の湯気の向こうで相手の手が止まる。北海道の海産物はほたてを炭火で焼きます。\n\n次は、…書いてください。"
        h = arc6_cx.card_hints(crit, dialogue, 4, 2)
        self.assertEqual([(x["n"], x["kind"]) for x in h], [(1, "R2"), (4, "R3")])
        self.assertEqual(arc6_cx.card_hints(crit, dialogue, 1, 2), [])
        p = arc6_cx.reconcile_payload("m", crit, 2, [], "u", dialogue, hints=h)
        self.assertIn("【点検の目印】", p["input"]); self.assertIn("「…の形にしています。」で書く", p["instructions"])
        crit2 = [{"title": "x", "meaning": "鍋を囲むこととして受け取っています。どう形にするかはまだ決めていません。"},
                 {"title": "y", "meaning": "肉は数品並べる形として受け取っています。どの肉にするかはまだ決めていません。"}]
        self.assertEqual(arc6_cx.drop_contradicting_undecided(crit2, 3, None), [])   # cx45：回答が無ければ外さない
        self.assertEqual(arc6_cx.drop_contradicting_undecided(crit2, 3, None, "今夜は鍋を囲むことにします。"), ["cx_undecided_dropped:1"])
        abstract = [{"title": "x", "meaning": "安心を、大切な希望として受け取っています。具体的な進め方はまだ決めていません。"}]
        self.assertEqual(arc6_cx.drop_contradicting_undecided(abstract, 3, None, "鍋を囲みます。"), [])
        self.assertEqual(crit2[0]["meaning"], "鍋を囲むこととして受け取っています。")
        self.assertIn("どの肉", crit2[1]["meaning"])

    def test_cx42_double_receive_refused(self):
        import json
        crit = [{"title": "a", "meaning": "鍋を囲みたい、と受け取っています。どう形にするかはまだ決めていません。"}, {"title": "b", "meaning": "x"}]
        raw = json.dumps({"cards": [{"n": 1, "action": "fix", "reason": "r", "old": "どう形にするかはまだ決めていません。", "new": "鍋の湯気の前で話す流れとして受け取っています。"}]}, ensure_ascii=False)
        log = arc6_cx.apply_reconcile(crit, raw, None)
        self.assertEqual(log[0].get("refused"), "double_receive")
        raw2 = json.dumps({"cards": [{"n": 1, "action": "fix", "reason": "r", "old": "どう形にするかはまだ決めていません。", "new": "鍋の湯気の前で話す流れにしています。"}]}, ensure_ascii=False)
        self.assertIn("after", arc6_cx.apply_reconcile(crit, raw2, None)[0])

    def test_cx43_scene(self):
        amb = "妹とビデオ通話。でも今回は二泊して初日はお店で"
        seen = {arc6_cx.pick_tk2(amb, f"S{i}", scene_text=amb, mode="rotate")[0]["id"] for i in range(60)}
        for it in arc6_cx.TK2_LIBRARY:
            if it["id"] in seen:
                self.assertFalse(it.get("need") or it.get("not"), it["id"])
        past = "最近：ビデオ通話で食事した"
        self.assertNotIn("remote", arc6_cx.pick_tk2(past, "K", scene_text="妹と家で母の料理")[1]["tags"])
        self.assertEqual(arc6_cx.TK2_LAST["title"], "食べ始めのひと言")

    def test_cx44(self):
        import json
        seen = {arc6_cx.pick_tk2("上司と鍋", f"S{i}", scene_text="上司と鍋")[0]["id"] for i in range(80)}
        self.assertFalse(seen & {"serve_role", "drink_role", "toast_role"})
        crit = [{"title": "a", "meaning": "鍋を囲みたい、と受け取っています。どう形にするかはまだ決めていません。"}, {"title": "b", "meaning": "x"}]
        raw = json.dumps({"cards": [{"n": 1, "action": "fix", "reason": "r", "old": "どう形にするかはまだ決めていません。",
                                     "new": "ワインとチーズと花束とケーキを用意する形にしています。"}]}, ensure_ascii=False)
        self.assertEqual(arc6_cx.apply_reconcile(crit, raw, None, dialogue="鍋の湯気の前で話す。")[0].get("refused"), "new_detail")

    def test_cx45_scene_negation(self):
        self.assertNotIn("remote", arc6_cx.scene_tags("今回は通話ではなく自宅で会う"))
        self.assertIn("remote", arc6_cx.scene_tags("今回もビデオ通話で食べる"))
        self.assertIn("group", arc6_cx.scene_tags("3人で集まる"))
        self.assertNotIn("family_group", arc6_cx.scene_tags("親戚の話をする"))
        self.assertNotIn("overnight", arc6_cx.scene_tags("いつも朝ごはんはパン"))

    def test_cx46_media_pick(self):
        flat = "食後はみんなで韓国ドラマを一話見たい"
        seen = {arc6_cx.pick_tk2(flat, f"S{i}", scene_text=flat, mode="rotate")[0]["id"] for i in range(80)}
        self.assertIn("media_pick", seen)
        self.assertNotIn("media_chooser", seen)   # ドラマに触れているので「何を流すか」の型は出ない
        flat2 = flat + "。見る作品は相手が選ぶ"
        seen2 = {arc6_cx.pick_tk2(flat2, f"S{i}", scene_text=flat2)[0]["id"] for i in range(80)}
        self.assertNotIn("media_pick", seen2)

    def test_cx47_g018(self):
        t = arc6_cx.scene_tags
        self.assertNotIn("out_plan", t("先月のレストランで食べたときと違って、今回は家で"))
        self.assertNotIn("remote", t("ビデオ通話のときみたいに目の前で話したい"))
        self.assertNotIn("alcohol", t("お茶を飲みながら話す"))
        self.assertNotIn("couple", t("彼女は胃が弱い友人です"))
        self.assertNotIn("media_plan", t("ドラマは見ないで話したい"))
        self.assertIn("media_plan", t("食後にドラマを見る"))
        self.assertIn("out_plan", t("初日はお店で食べる"))

    def test_cx48_fixed_and_codes(self):
        cases = {"同僚と鍋": "T4-D1F1-S0-topic_host-p1", "妹とビデオ通話で食べる": "T4-D4F3-S2-call_end-p1",
                 "友達4人で集まる": "T4-D2F3-S1-opening_round-p1", "初日はお店で食べる": "T4-D1F1-S3-order_delegate-p1",
                 "妹が二泊する": "T4-D4F2-S4-stay_morning-p1"}
        for text, code in cases.items():
            a = arc6_cx.pick_tk2(text, "A", scene_text=text)[1]["code"]
            b = arc6_cx.pick_tk2(text, "B-different-participant", scene_text=text)[1]["code"]
            self.assertEqual((a, b), (code, code), text)   # 参加者番号に依らない
        it, log = arc6_cx.pick_tk2("話題を切り替えるのは相手。料理も片付けも全部自分でやる", "K", scene_text="料理も片付けも全部自分でやる")
        self.assertEqual(log["code"], "T4-D3F2-S0-photo_rule-p3")
        # cx50（Codex E059）：形は明示の表。場面の反例
        self.assertEqual((arc6_cx.TK2_CODES["work_order"], arc6_cx.TK2_CODES["toast_role"], len(arc6_cx.TK2_CODES)), ("D2F3", "D2F3", 35))
        for text, cls, st in (("去年はビデオ通話だった。今回は二人で自宅の夕食。", "S0", "explicit"),
                              ("友人3人は家に集まり、一人はオンラインで参加する。", "SX", "mixed"),
                              ("特にありません。", "S0", "default_unknown")):
            lg = arc6_cx.pick_tk2(text, "K", scene_text=text)[1]
            self.assertEqual((lg["scene"], lg["sceneStatus"]), (cls, st), text)
        self.assertEqual(len(lg["registry"]), 12)
        self.assertEqual(log["skipped"][:2], ["topic_host:mentioned", "cleanup_role:mentioned"])
        # 決定の形は文面から規則で決まる（手の符号と食い違わない）
        for it in arc6_cx.TK2_LIBRARY + [arc6_cx.TK2_LAST]:   # F1 の印と表の F1 が一致
            self.assertEqual(arc6_cx.derive_form(it["plain"]) == "F1", arc6_cx.TK2_FORM[it["id"]] == "F1", it["id"])
        ids = {it["id"] for it in arc6_cx.TK2_LIBRARY} | {"last"}
        self.assertEqual(set(arc6_cx.TK2_CODES), ids)
        self.assertTrue(all(i in ids for v in arc6_cx.SCENE_ORDER.values() for i in v))
        everything = " ".join(k for it in arc6_cx.TK2_LIBRARY for k in it["keys"]) + "食べ始めのひと言はしません"
        self.assertEqual(arc6_cx.pick_tk2(everything, "K")[1]["code"], "T4-NONE-SX")

    def test_tk3_avoid_knows_library(self):
        a = core.arc6_tk3_avoid(["それから、乾杯の音頭はあなたが取り、一言あいさつしてから食べ始めることに決めました。"])
        self.assertIn("乾杯", a)


if __name__ == "__main__":
    unittest.main()
