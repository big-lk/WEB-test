"""cx24: grounded TK3 overlap, source-preserving prose retry. Offline only."""
import copy,json,sys,unittest,ast,time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'api'/'aitest'))
import arc6_cx as cx

class Cx24Tests(unittest.TestCase):
    def setUp(self):
        self.head='ご友人は、きっと早く休みたいと思っているはずです。そこで、真面目な話は早めに切り上げることにします。「真面目な話も流れに任せたい」より、こちらを優先します。この前提で進めます。'
        self.cards=[dict(title='将来の話',meaning='真面目な話も流れに任せたいという希望として受け取っています。'),dict(title='食事',meaning='タコスを巻きながら食べる形です。'),dict(title='ご友人の気持ち（AIが判断）',meaning='AIが、ご友人は早く休みたいと判断し、真面目な話は早めに切り上げることにします。')]
        self.new='真面目な話も流れに任せたいという希望は残しつつ、今回は真面目な話は早めに切り上げる形にしています。'
    def raw(self,new=None,old=None,n=1):
        return json.dumps({'cards':[dict(n=n,action='fix',reason='同回の決定と対応',old=old or self.cards[n-1]['meaning'],new=new or self.new)]},ensure_ascii=False)
    def test_grounded_overlap_only_with_verified_current_TK3(self):
        for head,dialogue,allowed in [(self.head,self.head,True),('',self.head,False),(self.head,'別の回です。',False),(self.head,self.head.replace('早めに','遅く'),False)]:
            cards=copy.deepcopy(self.cards); fixed=copy.deepcopy(cards[2]);logs=cx.apply_reconcile(cards,self.raw(),2,dup=lambda *_:True,dialogue=dialogue,takeover_head=head)
            self.assertEqual('after' in logs[0],allowed);self.assertEqual(cards[2],fixed)
            if allowed:self.assertEqual(logs[0]['overlap'],'same_turn_tk3');self.assertIn('希望は残しつつ',cards[0]['meaning'])
    def test_no_new_AI_claim_unrelated_edit_or_full_fixed_copy(self):
        for new in ['AIが真面目な話は早めに切り上げると決めました。','今回は真面目な話は早めに切り上げるので、料理は中華の形にしています。',self.cards[2]['meaning']]:
            cards=copy.deepcopy(self.cards);logs=cx.apply_reconcile(cards,self.raw(new),2,dup=lambda *_:True,dialogue=self.head,takeover_head=self.head)
            self.assertIn('refused',logs[0]);self.assertEqual(cards,self.cards)
    def test_title_strip_is_exact_and_fixed_immutable(self):
        cards=copy.deepcopy(self.cards);logs=cx.apply_reconcile(cards,self.raw('真面目な話も流れに任せたいという希望を残しています。','将来の話｜'+self.cards[0]['meaning']),2)
        self.assertTrue(logs[0]['old_title_stripped'])
        cards=copy.deepcopy(self.cards);logs=cx.apply_reconcile(cards,self.raw(old='別の見出し｜'+self.cards[0]['meaning']),2)
        self.assertEqual(logs[0]['refused'],'old_not_found')
        self.assertEqual(cx.apply_reconcile(cards,self.raw(n=3),2),[])
    def test_payload_has_only_verified_current_decision(self):
        args=('offline',self.cards,2,[],'希望を残したい',self.head)
        p=cx.reconcile_payload(*args,takeover_head=self.head)
        self.assertIn('【この回のAIの決定',p['input']);self.assertIn('真面目な話も流れに任せたい',p['input'])
        self.assertNotIn('【この回のAIの決定',cx.reconcile_payload(*args)['input'])
    def test_punctuation_only_supplement_and_explicit_nochange(self):
        states=[dict(cx_supplements=[dict(text='鍋は賛成。'),dict(text='変えたいことは、特にないです。')])]
        before=copy.deepcopy(states)
        self.assertEqual(cx.missing_final_sources('鍋は「賛成」とのことです。',states),[])
        self.assertTrue(cx.missing_final_sources('鍋に反対です。',states))
        for t in ['変えたいことは特にないですが、手伝いは断りたくないです。','妹が本当に食後も話したいかは、会ってみないとわからないので。','ありません。']:
            self.assertFalse(cx.supplement_is_acknowledgement(t))
        self.assertEqual(cx.final_prose_requirements(states)[1]['text'],'変えたいことは、特にないです');self.assertEqual(states,before)
    def test_exact_adjustment_remains_required(self):
        st=dict(reinstated=True,cx_status='変更',cx_now='タコスを巻きながらも、話を続けたいです。')
        missing=cx.missing_final_sources('タコスを巻きながらも話を続けたいです。',[st])
        self.assertTrue(any(x['label'].endswith('調整原文') for x in missing))
    def test_actual_core_retry_targets_missing_sources(self):
        source=(Path(__file__).resolve().parents[2]/'api'/'aitest'/'core.py').read_text()
        begin=source.index('    cx_final_prose: dict[str, Any] | None = None');end=source.index('    # v2.5:',begin)
        code='def invoke(dialogue):\n'+source[begin:end]+'    return dialogue,cx_final_prose\n'
        st=[dict(cx_supplements=[dict(text='手伝いを断るような感じにはしたくないです。')])]
        cards=[dict(title='夕食',meaning='鍋を囲んでゆっくり話す形にしています。')]
        base='鍋を囲んでゆっくり話す形にしています。'+'料理が煮える様子を見ながら、食事を楽しむ形は残しています。'*5
        good=base+'手伝いを断るような感じにはしたくないです。'
        for replies,used in [([base,good],True),([base,base],False)]:
            calls=[];answers=iter(replies)
            def call(payload):calls.append(payload);return next(answers),{},0
            env=dict(arc6=True,turn=6,cx_final_deterministic=True,analysis={'criteria':cards},analysis_fallback=False,body={'arc6Variant':'cx'},arc6_variant_module=lambda _:cx,time=time,arc6_info={'summary':'保存一覧','states':st},analysis_model='offline',dialogue='保存一覧',call_model=call)
            exec(compile(code,'actual-core-final-prose','exec'),env)
            text,meta=env['invoke']('保存一覧');self.assertEqual(meta['used'],used);self.assertEqual(len(calls),2)
            self.assertIn('【前の草案で不足した具体的な原文】',calls[1]['input']);self.assertIn('手伝いを断るような感じにはしたくないです',calls[1]['input'])
            self.assertEqual(text,good if used else '保存一覧')

if __name__=='__main__':unittest.main()
