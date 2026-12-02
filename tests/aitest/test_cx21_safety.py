"""Counterexamples for cx21 source completeness and stimulus preservation; offline."""
import ast
import copy
import json
import sys
import textwrap
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from api.aitest import arc6_cx as cx


class SafetyTests(unittest.TestCase):
    def test_title_repair_and_punctuation_do_not_unprotect_current_stimulus(self):
        cards = [dict(title='優先付け（AIが決定）', meaning='AI が「楽しく話す」を中心にすると決め、「歌いたい」は外します。')]
        self.assertEqual(cx.stimulus_index(cards, 'AIが「楽しく話す」を中心にすると決め、「歌いたい」は外します。'), 0)
        duplicate = cards + copy.deepcopy(cards)
        self.assertIsNone(cx.stimulus_index(duplicate, cards[0]['meaning']))

    def test_core_skips_reconcile_when_stimulus_not_identified(self):
        source = (Path(__file__).resolve().parents[2] / 'api/aitest/core.py').read_text()
        start = source.index('    cx_reconcile: dict')
        end = source.index('    event_delegation = None', start)
        body = source[start:end]
        module = ast.parse('def invoke():\n' + ''.join('    '+line+'\n' for line in textwrap.dedent(body).splitlines()) + '    return cx_reconcile\n')
        import time
        called=[]
        context=dict(arc6=True,turn=3,body={'arc6Variant':'cx'},analysis_fallback=False,
            analysis={'criteria':[dict(title='修復済',meaning='別の文'),dict(title='別',meaning='希望')]},
            claim={'card':['旧タイトル','元の刺激の意味はこれです']},arc6_info={},time=time,
            arc6_variant_module=lambda x:cx,previous_criteria=[],user_text='取り下げてほしい',dialogue='この前提で進めます。',
            analysis_model='offline',analysis_repairs=[],arc6_card_dup=None,
            call_model=lambda p:called.append(p))
        exec(compile(module,'<actual-core-reconcile-block>','exec'),context)
        result=context['invoke']()
        self.assertEqual(called,[])
        self.assertIn('stimulus_unresolved',result['log'][0]['error'])

    def test_reconcile_cannot_delegate_away_an_unwithdrawn_AI_decision(self):
        cards=[dict(title='片付け（AIが決定）',meaning='AIが片付けはあなた一人が担当すると決めました。')]
        before=copy.deepcopy(cards)
        raw=json.dumps({'cards':[dict(n=1,action='fix',reason='本人の要望',old=cards[0]['meaning'],new='片付けの担当はあなたが決めることにしました。')]})
        log=cx.apply_reconcile(cards,raw,None,dialogue='片付けはあなた一人が担当します。この前提で進めます。')
        self.assertEqual(cards,before)
        self.assertEqual(log[0]['refused'],'unacknowledged_takeback')
        log=cx.apply_reconcile(cards,raw,None,dialogue='AIが片付けはあなた一人が担当すると決めましたが、この決定は取り下げます。')
        self.assertIn('after',log[0])

    def test_generic_card_overlap_cannot_hide_a_separate_pending_decision(self):
        cards=[dict(meaning='「近況を順に話す」という点を保留しています。確定事項として扱っていません。')]
        states=[dict(view='held',decision='次に会う日は相手から誘われるまでこちらからは誘わないことにします。',now='相手に聞いて一緒に決めたいです。')]
        text='近況を順に話すという点を保留しています。確定事項として扱っていません。' + '夕食の計画はここまでです。'*12
        self.assertIsNone(cx.validate_final_prose(text,cards,''))
        self.assertTrue(cx.validate_final_prose(text,cards,'',states).startswith('source_missing:'))
        text+='次に会う日は相手から誘われるまでこちらからは誘わない点は、相手に聞いて一緒に決めたいです。というご希望を踏まえ保留にしています。'
        self.assertIsNone(cx.validate_final_prose(text,cards,'',states))

    def test_core_prose_checks_sources_and_retries_without_state_changes(self):
        source=(Path(__file__).resolve().parents[2]/'api/aitest/core.py').read_text()
        start=source.index('    cx_final_prose: dict')
        end=source.index('    # v2.5: 事象',start)
        code='def invoke(dialogue):\n'+''.join('    '+line+'\n' for line in textwrap.dedent(source[start:end]).splitlines())+'    return dialogue,cx_final_prose\n'
        import time
        state=dict(view='held',decision='次に会う日は相手から誘われるまでこちらからは誘わないことにします。',now='相手に聞いて一緒に決めたいです。')
        cards=[dict(meaning='近況を順に話すという点を保留しています。確定事項として扱っていません。')]
        bad='近況を順に話すという点を保留しています。確定事項として扱っていません。'+'夕食の計画はここまでです。'*12
        good=bad+'次に会う日は相手から誘われるまでこちらからは誘わない点は、相手に聞いて一緒に決めたいです。というご希望を踏まえ保留にしています。'
        for outputs,used in [([bad,good],True),([bad,bad],False)]:
            replies=iter(outputs);calls=[];states=[copy.deepcopy(state)];before=copy.deepcopy(states)
            def call(payload):
                calls.append(payload)
                return next(replies),{},0
            context=dict(arc6=True,turn=6,cx_final_deterministic=True,analysis={'criteria':cards},analysis_fallback=False,
                         body={'arc6Variant':'cx'},arc6_variant_module=lambda v:cx,time=time,
                         arc6_info={'summary':'保存された状態の一覧', 'states':states},analysis_model='offline',dialogue='保存された状態の一覧',call_model=call)
            exec(compile(code,'<actual-core-final-prose-block>','exec'),context)
            text,meta=context['invoke']('保存された状態の一覧')
            self.assertEqual(meta['used'],used)
            self.assertTrue(meta['rejected'][0].startswith('source_missing:'))
            self.assertEqual(len(calls),2)
            self.assertIn('次に会う日は相手から誘われるまでこちらからは誘わない',calls[0]['input'])
            self.assertEqual(states,before)
            self.assertEqual(text,good if used else '保存された状態の一覧')

    def test_pending_fallback_keeps_which_AI_decision_is_pending(self):
        state=dict(view='held',proxy_contested=True,proxy_rejected=True,
                   decision='そこで、次に会う日は相手から誘われるまでこちらからは誘わないことにします。',
                   now='相手に聞いて一緒に決めたいです。')
        for text in [cx.decision_card(state)[1],cx.render_summary([state],[])]:
            self.assertIn('次に会う日は相手から誘われるまでこちらからは誘わない',text)
            self.assertIn('一緒に決めたい',text)

    def test_restored_wish_preserves_the_later_adjustment_without_reclassifying(self):
        state=dict(view='restored',status='変更',cx_status='変更',reinstated=True,
                   decision='「食後に話す」とのことでしたので、食後は話さないことに決めました。',
                   now='食後に話す',wish_source='食後に話す。',restore_evidence='食後に話したいです。',
                   cx_now='食後だけでなく、タコスを巻きながらも話したいです。')
        before=copy.deepcopy(state)
        self.assertIn('タコスを巻きながら',cx.decision_card(state)[1])
        self.assertIn('タコスを巻きながら',cx.render_summary([state],[]))
        self.assertIn('タコスを巻きながら',cx.final_prose_payload('offline','',[],[state])['input'])
        self.assertEqual(state,before)
        state['proxy_contested']=True
        self.assertIn('タコスを巻きながら',cx.decision_card(state)[1])


if __name__=='__main__': unittest.main()
