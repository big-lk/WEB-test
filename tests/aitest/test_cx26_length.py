"""cx26 length prompt: source requirements remain authoritative. Offline."""
import sys,unittest,copy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'api/aitest'))
import arc6_cx as cx

class Cx26LengthTests(unittest.TestCase):
    def test_overlong_source_complete_text_is_still_rejected(self):
        state=dict(reinstated=True,cx_status='変更',cx_now='タコスを巻きながらも、話を続けたいです。')
        text='タコスを巻きながらも、話を続けたいです。'+'食事の時間を一緒に過ごします。'*40
        text = text[:560]
        self.assertEqual(len(text),560)
        self.assertEqual(cx.missing_final_sources(text,[state]),[])
        self.assertEqual(cx.validate_final_prose(text,[],'',[state]),'length:'+str(len(text)))
    def test_length_retry_compresses_narrative_not_adjustment(self):
        st=[dict(reinstated=True,cx_status='変更',cx_now='タコスを巻きながらも、話を続けたいです。')]
        before=copy.deepcopy(st);previous='お話をまとめます。'*60
        p=cx.final_prose_retry_payload('offline','summary',[],st,previous,'length:'+str(len(previous)))
        self.assertIn(str(len(previous))+'字',p['instructions']);self.assertIn('460字以内',p['instructions'])
        self.assertIn('情景描写から短くする',p['instructions']);self.assertIn('調整原文',p['instructions'])
        self.assertIn(st[0]['cx_now'].rstrip('。'),p['input']);self.assertEqual(st,before)
    def test_short_length_failure_is_not_treated_as_overlong(self):
        p=cx.final_prose_retry_payload('offline','',[],[],'短い文です。','length:6')
        self.assertIn('短すぎました',p['instructions']);self.assertNotIn('字で長すぎました',p['instructions'])
    def test_short_output_still_cannot_drop_condition(self):
        st=[dict(reinstated=True,cx_status='変更',cx_now='妹に聞いてから決めたいです。')]
        text='同じ食事を楽しむ流れを残しています。'*11
        self.assertTrue(cx.validate_final_prose(text,[],'',st).startswith('source_missing:'))
        self.assertEqual(cx.validate_final_prose(text+'妹に聞いてから決めたいです。',[],'',st),None)

if __name__=='__main__':unittest.main()
