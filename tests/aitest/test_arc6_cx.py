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


if __name__ == '__main__':
    unittest.main()
