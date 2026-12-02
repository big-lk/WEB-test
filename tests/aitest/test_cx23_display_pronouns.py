"""cx23: source-preserving state display and cx-only second-turn pronoun retry."""
import ast
import copy
import json
import sys
import unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from api.aitest import arc6_cx as cx, core


class DisplayTests(unittest.TestCase):
    def test_each_display_branch_keeps_the_state_and_source(self):
        path=Path(__file__).resolve().parent/'fixtures/cx23_display_states.json'
        cases=json.loads(path.read_text())
        self.assertGreaterEqual(len(cases),20)
        for case in cases:
            with self.subTest(case=case['name']):
                state=case['state'];before=copy.deepcopy(state)
                title,text=cx.decision_card(state)
                self.assertEqual(state,before)
                self.assertTrue(title and text)
                self.assertNotIn('入力の引用部分',text)
                self.assertNotIn('確定事項として扱っていません',text)
                self.assertNotIn('AIが先に示した内容：',text)
                self.assertNotIn('にに決めました',text)

    def test_double_suffix_repair_is_display_only(self):
        st=dict(view='ai',decision='「できれば両方」とのことでしたので、鍋を途中の一品にに決めました。')
        before=copy.deepcopy(st)
        text=cx.decision_card(st)[1]
        self.assertIn('AIが先に「鍋を途中の一品」と決めています',text)
        self.assertNotIn('にに',text)
        self.assertEqual(st,before)
        self.assertIn('にに',cx.source_item(dict(decision='「にに」は口ぐせと決めました。')))

    def test_decision_vs_wish_and_acceptance_conditions_do_not_change(self):
        for accepted in [False,True]:
            st=dict(view='ai',decision='「話したい」を中心にすると決めました。',own_wish='話したい',cx_context=True,status_evidence='それでいい' if accepted else '')
            before=copy.deepcopy(st);title,text=cx.decision_card(st)
            self.assertIn('あなたの希望',text)
            self.assertIn('AIが先に',text)
            self.assertEqual('受け入れられています' in text,accepted)
            self.assertEqual(st,before)
        st['cx_drop_unresolved']=True
        self.assertNotIn('受け入れられています',cx.decision_card(st)[1])

    def test_restore_reply_person_and_adjustment_source_preserved(self):
        st=dict(view='restored',reinstated=True,now='食後にも話したい',restore_evidence='食後も話したいです。',cx_status='変更',cx_now='ただし、相手に聞いてから。')
        text=cx.decision_card(st)[1]
        self.assertIn('あなたの返答：',text)
        self.assertIn('調整についてのあなたの原文：「ただし、相手に聞いてから。」',text)
        self.assertNotIn('本人の返答',text)


class PronounTests(unittest.TestCase):
    def test_copied_first_person_and_quote_boundaries(self):
        sources=['私が作れるもの、僕の料理。']
        for text in ['私が作れる料理を中心にします。','僕の料理を出します。','「ありがとう。私が作ります。']:
            self.assertTrue(cx.copied_first_person(text,sources),text)
        for text in ['あなたが作れるものを中心にします。','「私が作れるもの」とのご希望ですね。','「『僕の料理』を出したい」とのことですね。','私立大学の話をしましょう。']:
            self.assertFalse(cx.copied_first_person(text,sources),text)
        self.assertFalse(cx.copied_first_person('私が作ります。',['作れるものにしたい。']))

    def namespace(self,variant='cx',turn=2):
        source=(Path(core.__file__)).read_text();tree=ast.parse(source)
        functions={node.name:node for node in ast.walk(tree) if isinstance(node,ast.FunctionDef) and node.name in {'cx_pronoun_codes','parse_dialogue_candidate','soft_accept_dialogue'}}
        module=ast.Module(body=list(functions.values()),type_ignores=[])
        ctx=dict(Any=core.Any,arc6=True,turn=turn,body={'arc6Variant':variant},anchor={'freeText':'家で夕食','scenarioId':'busy'},user_text='私が作れるものにします。',history=[],arc6_variant_module=core.arc6_variant_module,
            finish_ending=lambda t:t,drop_participant_voice=lambda t,*a:t,strip_quoted_question_marks=lambda t:t,
            closing_mode='fixed',personal_closing=None,closing_problems=lambda t:False,sturn=turn,
            required_control_sentence=None,fixed_rule=False,gen_rel_untouched=False,relation_untouched=False,
            arc6_codes=lambda codes:codes,dialogue_validation_codes=lambda *a,**k:[],min_chars=0,max_extra=0,experiment_variant='generic_unranked',
            HARD_DIALOGUE_CODES=core.HARD_DIALOGUE_CODES,split_sentences_outside_quotes=core.split_sentences_outside_quotes,
            DIALOGUE_FORBIDDEN_TERMS=core.DIALOGUE_FORBIDDEN_TERMS,re=core.re)
        exec(compile(module,'<actual-cx23-dialogue-validation>','exec'),ctx)
        return ctx

    def test_retry_rewrites_the_pronoun_without_changing_default_or_other_turns(self):
        bad='では、私が作れるものを中心にしますね。';good='では、あなたが作れるものを中心にしますね。'
        ctx=self.namespace();calls=[];outputs=iter([bad,good])
        def call(payload):
            calls.append(payload)
            return next(outputs),{},0
        with patch.object(core,'call_model',side_effect=call):
            value,_,_,attempts=core.run_validated_stage('dialogue',{'instructions':'採用を述べる'},ctx['parse_dialogue_candidate'],max_attempts=3,soft_accept=ctx['soft_accept_dialogue'])
        self.assertEqual(value,good)
        self.assertIn(cx.CX_USER_PRONOUN_CODE,attempts[0]['validationCodes'])
        self.assertIn('AIの一人称として写さず',calls[1]['instructions'])
        for variant,t in [('mix',2),('',2),('cx',1),('cx',3)]:
            self.assertEqual(self.namespace(variant,t)['cx_pronoun_codes'](bad),[])

    def test_soft_accept_and_sanitizer_cannot_reintroduce_a_pronoun_failure(self):
        ctx=self.namespace()
        with patch.object(core,'call_model',return_value=('では、私が作れるものを中心にしますね。',{},0)):
            with self.assertRaises(core.ExperimentError):
                core.run_validated_stage('dialogue',{'instructions':'採用を述べる'},ctx['parse_dialogue_candidate'],max_attempts=3,soft_accept=ctx['soft_accept_dialogue'])
        self.assertIn(cx.CX_USER_PRONOUN_CODE,core.HARD_DIALOGUE_CODES)
        self.assertIn('参加者の原文',cx.TURN_DIRECTIVES[2])
        self.assertNotEqual(cx.TURN_DIRECTIVES[2],cx.baseline.TURN_DIRECTIVES[2])


if __name__=='__main__':unittest.main()
