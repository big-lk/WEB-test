"""cx28 display-only changes: quotes, partial states, unresolved-source prose."""
import copy,json,sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'api/aitest'))
import arc6_cx as cx
class Cx28DisplayTests(unittest.TestCase):
    def test_ai_embeds_existing_quotes_without_doubled_delimiters(self):
        st=dict(view='ai',decision='「静かな食卓」を中心にすると決めました。')
        before=copy.deepcopy(st);text=cx.decision_card(st)[1]
        self.assertIn('AIが先に「静かな食卓」を中心にすると決めています。',text)
        self.assertNotIn('「「',text);self.assertEqual(st,before)
        self.assertIn('AIが先に「食後のお茶を用意する」と決めています。',cx.decision_card(dict(view='ai',decision='それから、食後のお茶を用意することに決めました。'))[1])
    @unittest.skip("cx31: cx28 sub-line wording reverted (it lengthened T6 drafts; prose used 38 -> 46 of 55 after revert). E055")
    def test_all_six_partial_statuses_and_raw_sources_are_preserved(self):
        endings={'有効':'受け入れた内容','暫定':'仮の案','変更':'変えています','撤回':'取り下げています','保留':'保留にして','未確認':'まだ確かめていません'}
        for status,expected in endings.items():
            st=dict(view='changed',decision='そこで、食後は早く帰ることにします。',cx_parts=[dict(status=status,claim='食後は早く帰る',now='ただし、妹に聞いてから決めたいです。',evidence='妹に聞く必要があります。')])
            before=copy.deepcopy(st);text=cx.decision_card(st)[1]
            self.assertIn(expected,text);self.assertIn(st['decision'],text);self.assertIn(st['cx_parts'][0]['claim'],text)
            if status!='有効':self.assertIn(st['cx_parts'][0]['now'],text)
            self.assertNotIn('AIが先に示した引用部分',text);self.assertNotIn('／本人の入力',text);self.assertEqual(st,before)
    @unittest.skip("cx31: cx28 sub-line wording reverted (it lengthened T6 drafts; prose used 38 -> 46 of 55 after revert). E055")
    def test_unresolved_drop_keeps_bullets_quotes_and_uncertainty(self):
        st=dict(view='ai',decision='食後のお茶を用意することにします。',cx_drop_unresolved=True,cx_drop_responses=[dict(quote='音楽・映画',text='・音楽は相手が選んでいいよ。')])
        before=copy.deepcopy(st);text=cx.decision_card(st)[1]
        self.assertIn('AIが外した希望「音楽・映画」について、あなたは「・音楽は相手が選んでいいよ。」と書いています。',text)
        self.assertIn('まだ確かめる必要があります',text);self.assertNotIn('外した希望への返答・本人の原文',text);self.assertEqual(st,before)
        self.assertTrue(cx.excluded_response_lines(st)[0].startswith('・AIが外した希望'))
    @unittest.skip("cx31: cx28 sub-line wording reverted (it lengthened T6 drafts; prose used 38 -> 46 of 55 after revert). E055")
    def test_conditional_restoration_retains_the_entire_quote(self):
        st=dict(decision='食後は早く帰ることにします。',cx_parts=[dict(status='保留',claim='早く帰る',now='',evidence='相手が眠くなければ、話を続けたいです。')],cx_restoration='conditional',restore_evidence='相手が眠くなければ、話を続けたいです。')
        before=copy.deepcopy(st);text=cx.decision_card(st)[1]
        self.assertIn('希望を戻す条件について、あなたは「'+st['restore_evidence']+'」と書いています。',text);self.assertEqual(st,before)
if __name__=='__main__':unittest.main()
