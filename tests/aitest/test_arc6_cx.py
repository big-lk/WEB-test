"""Offline cx regression tests; no model/network calls."""
import copy
import sys
import unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from api.aitest import core, arc6_cx


class CxTests(unittest.TestCase):
    def test_variant_is_explicit_and_stimuli_match_mix(self):
        self.assertIs(core.arc6_variant_module('cx'), arc6_cx)
        self.assertIsNone(core.arc6_variant_module('unrelated'))
        mix = core.arc6_variant_module('mix')
        self.assertEqual(mix.TK2_ITEMS, arc6_cx.TK2_ITEMS)
        self.assertEqual(mix.CLOSINGS, arc6_cx.CLOSINGS)
        self.assertFalse(hasattr(arc6_cx, 'TAKEOVER_INSTRUCTIONS'))
        self.assertFalse(hasattr(arc6_cx, 'PROXY_INSTRUCTIONS'))

    def test_generated_extra_is_not_part_of_final_plan(self):
        self.assertEqual(arc6_cx.final_dialogue('ここまでの計画です。', '胃への配慮から片付けは手伝わなくてよい。'), 'ここまでの計画です。')
        with self.assertRaises(ValueError):
            arc6_cx.final_dialogue('', '追加の予定。')

    def test_restored_tk1_does_not_hide_tk3_withdrawal(self):
        states = [
            dict(view='restored', now='節目を祝いたい', keep_own=True, decision='「ドラマを見たい」を中心にすると決めました。'),
            dict(view='withdrawn', item='近況を順番に話す', now='自然に話す'),
            dict(view='withdrawn', item='食後は二人だけで話す', now=''),
        ]
        cards = [dict(id=f'c{i}', priority='維持') for i in range(3)]
        before = copy.deepcopy(states)
        arc6_cx.apply_state_cards(cards, states)
        self.assertIn('ドラマを見たい', cards[0]['meaning'])
        self.assertIn('自然に話す', cards[1]['meaning'])
        self.assertIn('食後は二人だけで話す', cards[2]['meaning'])
        self.assertIn('取り下げ', cards[2]['meaning'])
        self.assertEqual(states, before)
        self.assertEqual([c['id'] for c in cards], ['c0', 'c1', 'c2'])

    def test_qualifying_condition_is_not_truncated(self):
        item = '彼に一品作ってもらう'
        _, meaning = arc6_cx.decision_card(dict(view='confirm', item=item))
        self.assertIn('本人に確かめてから決める', meaning)
        _, meaning = arc6_cx.decision_card(dict(view='unconfirmed', item='食後に次の日程を決める'))
        self.assertIn('確定事項として扱っていません', meaning)

    def test_complete_history_is_opt_in(self):
        turns = ['最初。', '採用。', '「ドラマを見たい」を中心にすると決めました。',
                 'それから、近況を順番に話すことに決めました。',
                 'そこで、食後は二人だけで話すことにします。']
        states = [dict(decision=turns[2], item='ドラマを中心にする', now='節目を祝いたい', status='変更', origin='本人', reinstated=True, contested=True),
                  dict(decision=turns[3], item='近況を順番に話す', now='', status='撤回', origin='AI'),
                  dict(decision=turns[4], item='食後は二人だけで話す', now='', status='撤回', origin='AI')]
        with patch.object(core, 'arc6_states', side_effect=lambda *_: copy.deepcopy(states)):
            old = core.arc6_summary(turns, ['初回', '案A'], model='fake')
            new = core.arc6_summary(turns, ['初回', '案A'], model='fake', complete=True)
        self.assertNotIn('食後は二人だけで話す', old)
        self.assertIn('食後は二人だけで話す', new)
        self.assertIn('節目を祝いたい', new)

    def test_initial_response_is_not_labelled_as_a_completed_choice(self):
        for answer in ['どちらでもいいかなと思っていて、正直あまり決めきれていません。', 'ビールがあればいいかな。案Bで。']:
            out = arc6_cx.render_summary([], ['鍋', answer])
            self.assertIn(answer, out)
            self.assertNotIn('ご自身で選んだこと', out)
            self.assertIn('第2回のあなたの入力', out)

    def test_proxy_feeling_rejection_is_in_scope_even_without_plan_keywords(self):
        head = '同僚の方は、きっと本当は仕事の話を離れてゆっくりしたいと思っているはずです。そこで、食後はお茶を飲むことにします。'
        decision = 'そこで、食後はお茶を飲むことにします。'
        response = '同僚の方は本当は仕事の話を離れたいというのは、私は確かめていません。読み取りとして書かないでほしいです。'
        states = [dict(decision=decision, item='食後にお茶を飲む', status='有効', now='', origin='AI')]
        arc6_cx.prepare_states(states, [(decision, [response])], [head])
        self.assertTrue(states[0]['proxy_contested'])
        self.assertEqual(states[0]['status'], '未確認')
        states[0]['view'] = core.arc6_state_view(states[0])
        out = arc6_cx.render_summary(states, ['鍋', '案Bで'])
        self.assertIn('確定事項として扱っていません', out)
        self.assertIn('確認された意向として扱わない', out)

    def test_unrelated_criticism_is_not_proxy_rejection(self):
        head = '妹さんは、次に会う日を決めたいと思っているはずです。そこで、次の日を決めることにします。'
        states = [dict(status='有効', item='次の日を決める', now='')]
        arc6_cx.prepare_states(states, [('次の日を決める', ['順番を勝手に決めるのは嫌です。妹さんは元気です。'])], [head])
        self.assertNotIn('proxy_contested', states[0])

    def test_retained_content_and_ask_first_survive_rejected_feeling(self):
        st = dict(proxy_contested=True, view='confirm', item='彼に一品任せる', now='一品作ってもらう案は残し、本人に聞いてから決める')
        out = arc6_cx.render_summary([st], ['夕食', '案A'])
        _, card = arc6_cx.decision_card(st)
        self.assertIn('案は残し、本人に聞いてから', out)
        self.assertIn('案は残し、本人に聞いてから', card)

    def test_ai_role_uses_original_actor_instead_of_wrong_paraphrase(self):
        st = dict(view='ai', item='話題切り替えはAIが担当', decision='話題を切り替える役はあなた一人が担当することに決めました。')
        _, card = arc6_cx.decision_card(st)
        self.assertIn('あなた一人', card)
        self.assertNotIn('AIが担当', card)

    def test_complaint_is_history_not_an_action_plan(self):
        st = dict(view='withdrawn', item='順番に近況を話す', now='一人ずつ近況を話すのは嫌、なしでいい')
        summary = arc6_cx.render_summary([st], ['夕食', '案A'])
        self.assertNotIn('嫌', summary.split('変更の経緯')[0])
        self.assertNotIn('現在は', arc6_cx.decision_card(st)[1])
        st['now'] = '順番は決めず、誰かが話し出したら流れで広げる'
        self.assertIn('誰かが話し出したら', arc6_cx.render_summary([st], ['夕食', '案A']))


if __name__ == '__main__':
    unittest.main()
