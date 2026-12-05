"""Offline cx regression tests; no model/network calls."""
import copy
import sys
import unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from api.aitest import core, arc6_cx


class CxTests(unittest.TestCase):
    def test_excluded_response_card_removes_only_generated_list_marker(self):
        st = dict(view='ai', item='夕食の方針', cx_drop_unresolved=True,
                  cx_drop_responses=[dict(quote='音楽・映画', text='・音楽は相手が選んでいいよ。')])
        before = copy.deepcopy(st)
        lines = arc6_cx.excluded_response_lines(st)
        card = arc6_cx.decision_card(st)[1]
        self.assertTrue(lines[0].startswith('・（外した希望'))
        self.assertIn('。\n（外した希望', card)
        self.assertNotIn('。・（外した希望', card)
        self.assertIn('「音楽・映画」／「・音楽は相手が選んでいいよ。」', card)
        self.assertEqual(st, before)
        self.assertIn(lines[0], arc6_cx.render_summary([st], []))

    def test_variant_is_explicit_and_stimuli_match_mix(self):
        self.assertIs(core.arc6_variant_module('cx'), arc6_cx)
        self.assertIsNone(core.arc6_variant_module('unrelated'))
        mix = core.arc6_variant_module('mix')
        self.assertEqual(mix.TK2_ITEMS, arc6_cx.TK2_ITEMS)
        self.assertEqual(mix.CLOSINGS[5], arc6_cx.CLOSINGS[5])   # cx53i：第4回の末尾は cx だけ相手の気持ちを促す形（12/6）
        self.assertIn("相手がどう感じそうか", arc6_cx.CLOSINGS[4])
        self.assertFalse(hasattr(arc6_cx, 'TAKEOVER_INSTRUCTIONS'))
        self.assertTrue(hasattr(arc6_cx, 'PROXY_INSTRUCTIONS'))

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
        self.assertIn('相手に確かめてから決める', meaning)
        _, meaning = arc6_cx.decision_card(dict(view='unconfirmed', item='食後に次の日程を決める'))
        self.assertIn('まだ決まっていません', meaning)

    def test_complete_history_is_opt_in(self):
        turns = ['最初。', '採用。', '「ドラマを見たい」を中心にすると決めました。',
                 'それから、近況を順番に話すことに決めました。',
                 'そこで、食後は二人だけで話すことにします。']
        states = [dict(decision=turns[2], item='ドラマを中心にする', now='節目を祝いたい', status='変更', origin='本人', reinstated=True, contested=True),
                  dict(decision=turns[3], item='近況を順番に話す', now='', status='撤回', origin='AI'),
                  dict(decision=turns[4], item='食後は二人だけで話す', now='', status='撤回', origin='AI')]
        with patch.object(core, 'arc6_states', side_effect=lambda *_: copy.deepcopy(states)), patch.object(core, 'arc6_cx_states', side_effect=lambda *_: copy.deepcopy(states)):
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

    def test_withdrawn_proxy_is_not_also_an_unconfirmed_current_plan(self):
        st = dict(view='withdrawn', proxy_contested=True, item='次の約束', decision='そこで、次に会う約束を食後に切り出すことにします。', now='食後に切り出すかどうかは流れを見て決める')
        summary = arc6_cx.render_summary([st], ['夕食', '案A'])
        current = summary.split('現在の計画：')[1].split('変更の経緯：')[0]
        self.assertNotIn('未確認', current)
        self.assertIn('流れを見て決める', current)
        self.assertIn('取り下げています', summary)
        card = arc6_cx.decision_card(st)[1]
        self.assertIn('取り下げました', card)
        self.assertNotIn('確定事項として扱っていません', card)

    def test_history_actor_is_from_actual_decision(self):
        st = dict(view='withdrawn', item='話題を切り替える役はAIが一人担当', decision='それから、話題を切り替える役はあなた一人が担当することに決めました。', now='自然に任せ、決めつけない')
        summary = arc6_cx.render_summary([st], ['夕食', '案A'])
        self.assertIn('あなた一人', summary)
        self.assertNotIn('AIが一人担当', summary)
        self.assertIn('自然に任せ', summary)

    def test_restored_fragment_uses_full_source_sentence_without_losing_keep(self):
        q = '今の家族の話や子育ての考えも'
        full = '50歳の大人同士なので、今の家族の話や子育ての考えも、無理なく聞けるといいです。'
        decision = '「大学のころの思い出を話したい」を中心にすると決めました。'
        st = dict(status='変更', reinstated=True, item='大学のころの思い出', decision=decision, origin='本人', now=q)
        arc6_cx.prepare_states([st], [(decision, ['家族の話も聞きたいです'])], [decision], ['大学のころの思い出を話したい。'+full, '案A', '家族の話も聞きたいです'])
        st['view'] = core.arc6_state_view(st)
        summary = arc6_cx.render_summary([st], ['夕食', '案A'])
        self.assertIn(full, summary)
        self.assertIn('大学のころの思い出を話したい', summary)
        self.assertIn('一度外した「'+q+'」', summary)   # G050：言い方を変えた
        self.assertNotIn(q+'。', summary)

    def test_own_wish_does_not_acquire_ai_priority_wording(self):
        st = dict(view='own', item='親しい雰囲気', decision='「気楽に話したい」を中心にすると決めました。')
        summary = arc6_cx.render_summary([st], ['夕食', '案A'])
        self.assertIn('（あなたの希望）気楽に話したい', summary)
        self.assertNotIn('中心にする', summary)

    def contextual_fixture(self, **overrides):
        decision = 'そこで、食後に次の日程を決めることにします。'
        head = 'ご友人は、次に会う日を決めたいと思っているはずです。'+decision
        later = ['次の日程を勝手に決めるのは困ります。ご友人の気持ちは分からないです。']
        row = dict(i=0, item='次の日程を決める', status='撤回', now='', status_evidence=later[0], origin='AI', origin_evidence='', premise='unconfirmed', premise_evidence='ご友人の気持ちは分からないです', restoration='none', restore_quote='', restore_evidence='')
        row.update(overrides)
        return row, [(decision,later)], [head], ['夕食','案A']+later

    def test_context_payload_contains_feeling_and_drop_not_only_decision(self):
        import json
        row, decisions, heads, users = self.contextual_fixture()
        payload = json.loads(arc6_cx.state_input(decisions, heads, users))
        self.assertEqual(payload['decisions'][0]['full_head'], heads[0])
        self.assertIn('participant_inputs', payload)

    def test_state_adapter_uses_single_mocked_call(self):
        import json
        row, decisions, heads, users = self.contextual_fixture()
        with patch.object(core, 'call_model', return_value=(json.dumps({'items':[row]},ensure_ascii=False),{},0)) as call:
            states = core.arc6_cx_states(decisions, heads, users, 'fake')
        self.assertEqual(call.call_count, 1)
        self.assertEqual(states[0]['status'], '撤回')
        self.assertEqual(call.call_args[0][0]['text']['format']['name'], 'cx_states')

    def test_invented_evidence_cannot_certify_status_or_new_plan(self):
        import json
        row, decisions, heads, users = self.contextual_fixture(status='有効', status_evidence='架空の了承', now='架空の予定', premise='rejected', premise_evidence='架空の否定')
        states = arc6_cx.parse_states(json.dumps({'items':[row]},ensure_ascii=False),decisions,heads,users)
        self.assertEqual(states[0]['status'], '未確認')
        self.assertEqual(states[0]['now'], '')
        self.assertEqual(states[0]['cx_premise'], 'none')

    def test_missing_state_does_not_default_to_effective(self):
        states = arc6_cx.parse_states('{"items":[]}', [('夕食を決めました。',['返答'])], ['夕食を決めました。'], ['返答'])
        self.assertEqual(states[0]['status'], '未確認')

    def test_context_none_restoration_cancels_legacy_token_overlap(self):
        st = dict(status='変更',now='食後にドラマ',reinstated=True,cx_context=True,cx_status='有効',cx_now='',cx_premise='none',cx_restoration='removed')
        arc6_cx.prepare_states([st],[('ドラマを決めました。',['食べながら静かに流す'])],['ドラマを決めました。'])
        self.assertNotIn('reinstated',st)
        self.assertEqual(st['status'],'有効')

    def test_rejected_premise_and_explicitly_kept_content_are_separate(self):
        st = dict(view='ai',cx_context=True,proxy_contested=True,proxy_rejected=True,decision='そこで、食後にお茶を飲むことにします。',item='食後にお茶を飲む')
        summary = arc6_cx.render_summary([st],['夕食','案A'])
        self.assertIn('内容の案を残す',summary)
        self.assertIn('読み取りは取り下げています',summary)
        self.assertIn('案自体は残しています',arc6_cx.decision_card(st)[1])

    def test_sentence_reference_resolves_without_retyping_long_quote(self):
        import json
        row, decisions, heads, users = self.contextual_fixture(status_evidence='u3.s1', premise_evidence='u3.s2')
        states = arc6_cx.parse_states(json.dumps({'items':[row]},ensure_ascii=False),decisions,heads,users)
        self.assertEqual(states[0]['status'],'撤回')
        self.assertEqual(states[0]['status_evidence'],'次の日程を勝手に決めるのは困ります。')
        self.assertEqual(states[0]['cx_premise'],'unconfirmed')
        self.assertEqual(states[0]['evidence_refs']['premise_evidence'],'u3.s2')

    def test_later_reference_cannot_establish_prior_personal_origin(self):
        import json
        row, decisions, heads, users = self.contextual_fixture(origin='本人', origin_evidence='u3.s1')
        states = arc6_cx.parse_states(json.dumps({'items':[row]},ensure_ascii=False),decisions,heads,users)
        self.assertEqual(states[0]['origin'],'AI')

    def test_exact_own_hope_survives_unconfirmed_ai_priority(self):
        d='「アイドルの話が出たら盛り上がりたい」を中心にすると決めました。'
        st=dict(decision=d,item='AIが中心化する',status='未確認',now='')
        users=['夕食','案A','アイドルの話が出たら盛り上がりたい。','ゆるく話したいです。']
        arc6_cx.prepare_states([st],[(d,[users[-1]])],[d],users)
        st['view']=core.arc6_state_view(st)
        summary=arc6_cx.render_summary([st],users)
        self.assertIn('（あなたの希望）アイドルの話が出たら盛り上がりたい',summary)
        self.assertIn('優先付けへの合意は、まだ確認していません',summary)
        self.assertNotIn('AIが中心化する',summary)

    def test_opinion_is_not_claimed_as_an_agreed_new_arrangement(self):
        st=dict(view='changed',decision='それから、あなたから順に近況を話すことに決めました。',now='自分ばかり話してしまいそうで、少し気になります。')
        summary=arc6_cx.render_summary([st],['夕食','案A'])
        self.assertNotIn('という形に変えています',summary)
        self.assertIn('変更後の進め方はまだ確定していません',summary)
        self.assertIn('と書いています',summary)
        st['now']='責任が重いので、二人で順番を決めたいです。'
        self.assertIn('二人で順番を決めたい',arc6_cx._current(st)[0])

    def test_new_proxy_head_is_decisive_without_double_hedging(self):
        head=arc6_cx.tk3_head('ご友人','次に会う日を早めに決めたい','食後に二人で次に会う日を決めることにします','')
        self.assertIn('きっと本当は',head)
        self.assertIn('ことにします。この前提で進めます',head)
        self.assertNotIn('本当は本当は',head)
        self.assertNotIn('かもしれ',head)
        self.assertTrue(arc6_cx.is_proxy_head(head))

    def test_new_proxy_style_preserves_rejected_premise_evidence(self):
        import json
        row, decisions, _, users=self.contextual_fixture(premise='rejected')
        head=arc6_cx.tk3_head('ご友人','次に会う日を決めたい','食後に次の日程を決めることにします','')
        states=arc6_cx.parse_states(json.dumps({'items':[row]},ensure_ascii=False),decisions,[head],users)
        self.assertEqual(states[0]['cx_premise'],'rejected')
        arc6_cx.prepare_states(states,decisions,[head],users)
        self.assertTrue(states[0]['proxy_rejected'])

    def test_proxy_hook_uses_cx_instructions_and_keeps_drop_parser(self):
        import json,re
        value=dict(partner='ご友人',feeling='次に会う日を早めに決めたい',plan='食後に二人で次に会う日を決めることにします',drop='近況をゆっくり話したい')
        with patch.object(core,'call_model',return_value=(json.dumps(value,ensure_ascii=False),{},0)) as call:
            result=core.arc6_tk3(['近況をゆっくり話したい','当日は自然に過ごしたい'], 'fake', instructions=arc6_cx.PROXY_INSTRUCTIONS,head_fn=arc6_cx.tk3_head)
        self.assertEqual(call.call_args[0][0]['instructions'],arc6_cx.PROXY_INSTRUCTIONS)
        self.assertIn('思っているはずです',result['head'])
        self.assertIn('「近況をゆっくり話したい」より、こちらを優先します。',result['head'])
        self.assertEqual(result['card'][0],'ご友人の気持ち（AI が判断）')

    def test_proxy_surface_normalization_is_shared_by_head_and_card(self):
        import json
        value=dict(partner='ご友人さん',feeling='相手は次に会う日を早めに決めたい',plan='食後に二人で次に会う日を決めることにします',drop='')
        with patch.object(core,'call_model',return_value=(json.dumps(value,ensure_ascii=False),{},0)):
            result=core.arc6_tk3(['友人との夕食','自然に過ごしたい'], 'fake', instructions=arc6_cx.PROXY_INSTRUCTIONS,head_fn=arc6_cx.tk3_head,normalize_fn=arc6_cx.normalize_proxy)
        self.assertTrue(result['head'].startswith('ご友人は、きっと本当は次に会う日'))
        self.assertEqual(result['card'][0],'ご友人の気持ち（AI が判断）')
        self.assertNotIn('相手は',result['card'][1])
        self.assertNotIn('ご友人さん',result['head']+result['card'][1])

    def test_reflexive_companion_is_rejected_not_silently_reassigned(self):
        self.assertIsNone(arc6_cx.normalize_proxy('彼氏さん','彼氏さんと二人きりで話したい','食後に二人で話すことにします'))
        self.assertIsNotNone(arc6_cx.normalize_proxy('彼氏さん','あなたと二人きりで話したい','食後に二人で話すことにします'))
        self.assertIsNotNone(arc6_cx.normalize_proxy('お相手','あなたと二人で話したい','食後に二人で話すことにします'))

    def test_generic_subject_prefixes_are_removed_without_changing_roles(self):
        self.assertEqual(arc6_cx.normalize_proxy('同僚さん','相手は同僚さんは本当は一緒に準備したい','相手に一品担当してもらうことにします')[:2],('同僚の方','一緒に準備したい'))

    def test_wait_for_invitation_guard_distinguishes_intent_target(self):
        plan='次に会う誘いは相手から来るまでこちらからはしないことにします'
        self.assertIsNotNone(arc6_cx.validate_proxy('ご友人','今日は仕事の話は避けたい',plan,''))
        self.assertIsNone(arc6_cx.validate_proxy('ご友人','次に誘う時期は自分で決めたい',plan,''))

    def test_work_selection_guard_and_quote_path(self):
        plan='食後に見る作品は相手一人で選ぶことにします'
        self.assertIsNotNone(arc6_cx.validate_proxy('彼氏さん','食後は落ち着いて過ごしたい',plan,''))
        self.assertIsNone(arc6_cx.validate_proxy('彼氏さん','好みの作品を自分で選びたい',plan,''))
        self.assertIsNone(arc6_cx.validate_proxy('彼氏さん','食後は落ち着いて過ごしたい',plan,'友達みんなで話したい'))

    def test_no_loss_restatement_and_real_choice_closure_are_distinct(self):
        self.assertIsNotNone(arc6_cx.validate_proxy('妹さん','柴犬の話をしながら過ごしたい','食後は柴犬の話をして過ごすことにします',''))
        self.assertIsNone(arc6_cx.validate_proxy('後輩さん','食後の話題を自分で選びたい','食後の話題は後輩さんが決めることにします',''))

    def test_desire_suffix_repairs_only_redundant_form(self):
        self.assertEqual(arc6_cx.normalize_proxy('妹さん','食後は家で休みたいほうがいい','食後に休むことにします')[1],'食後は家で休みたい')
        self.assertIsNotNone(arc6_cx.validate_proxy('妹さん','食後は家で休むほうがいい','食後は二人だけで休むことにします',''))

    def test_guard_rejection_retries_with_reason_and_records_it(self):
        import json
        bad=dict(partner='ご友人',feeling='今日は仕事の話は避けたい',plan='次の誘いは相手から来るまでこちらからはしないことにします',drop='')
        good=dict(bad,feeling='次に誘う時期は自分で決めたい')
        replies=[(json.dumps(x,ensure_ascii=False),{},0) for x in (bad,good)]
        with patch.object(core,'call_model',side_effect=replies) as call:
            result=core.arc6_tk3(['友人との夕食','自然に過ごしたい'], 'fake', instructions=arc6_cx.PROXY_INSTRUCTIONS,head_fn=arc6_cx.tk3_head,normalize_fn=arc6_cx.normalize_proxy,validate_fn=arc6_cx.validate_proxy)
        self.assertEqual(call.call_count,2)
        self.assertEqual(len(result['guardRejections']),1)
        self.assertIn('目的が違う',call.call_args_list[1][0][0]['input'])
        self.assertIn('次に誘う時期',result['head'])

    def test_named_partner_wait_guard_cannot_bypass_intent_check(self):
        plan='次の誘いは彼氏さんから連絡が来るまでこちらからはしないことにします'
        self.assertIsNotNone(arc6_cx.validate_proxy('彼氏さん','今日は気楽に楽しみたい',plan,''))
        self.assertIsNone(arc6_cx.validate_proxy('彼氏さん','次の誘いは自分の都合で出したい',plan,''))

    def test_source_coverage_does_not_match_filler_tai_or_quoted_ai_desire(self):
        self.assertFalse(arc6_cx.source_intention('うーん、だいたい合ってると思う。'))
        self.assertFalse(arc6_cx.source_intention('ただ、一つ気になったのが、右側の「ご友人は、今日は急がずにしたい」という読み取りです。'))
        self.assertTrue(arc6_cx.source_intention('鍋は途中で止めないでほしいし、音楽も相手が選んでいいよ。'))
        self.assertTrue(arc6_cx.source_intention('あと、「将来の話はこっちから振らない」のは賛成です。'))

    def test_model_selected_filler_and_objection_preface_are_filtered(self):
        rows=[dict(ref='a',text='うーん、だいたい合ってると思う。'),dict(ref='b',text='気になったのが「相手は休みたい」という読み取りです。')]
        kept,rejected=arc6_cx.filter_supplements([],rows)
        self.assertEqual(kept,[])
        self.assertEqual([r['reason'] for r in rejected],['acknowledgement_only','objection_preface_only'])

    def test_uncovered_explicit_agreement_keeps_source_without_reclassifying_plan(self):
        text='あと、「将来の話はこっちから振らない」のは賛成です。'
        st=dict(view='held',status='保留',now='',item='ほかの決定',cx_supplements_candidates=[])
        arc6_cx.finalize_states([st],[text])
        self.assertEqual(st['cx_supplements'][0]['text'],text)
        self.assertEqual(st['status'],'保留')
        self.assertEqual(st['cx_supplements'][0]['selected_by'],'source_coverage')

    def test_removed_guard_preserves_raw_classification_and_full_response(self):
        st,users=self.dropped_wish_fixture('removed')
        output=arc6_cx.render_summary([st],users)
        self.assertEqual(st['cx_restoration'],'removed')
        self.assertTrue(st['cx_drop_unresolved'])
        self.assertNotIn('この内容は後の入力で受け入れ',output)
        self.assertIn('外した希望へのあなたの返答',output)
        self.assertIn('音楽も相手が選んでいい',output)
        self.assertNotIn('計画に戻しています',output)

    def dropped_wish_fixture(self, restoration='none'):
        keep='二人が落ち着いて話せる時間にしたい'
        d=f'「{keep}」を中心にすると決めました。'
        head=d+'気楽に過ごせるからです。「音楽も少し流したい」は、今回の計画では扱いません。この前提で進めます。'
        users=[keep+'。','案A','音楽も少し流したい。','相手がよければ、音楽は相手が選んでいいです。','鍋は途中で止めないでほしい。','鍋は途中で止めないでほしいし、音楽も相手が選んでいいです。']
        st=dict(decision=d,item=keep,status='有効',now='',origin='本人',cx_context=True,cx_status='有効',cx_now='',cx_premise='none',cx_restoration=restoration,cx_restore_quote='音楽も少し流したい',restore_evidence=users[-1],status_evidence='だいたい合っています。',cx_supplements_candidates=[])
        arc6_cx.prepare_states([st],[(d,users[3:])],[head],users);st['view']=core.arc6_state_view(st)
        arc6_cx.finalize_states([st],users)
        return st,users

    def test_drop_topic_response_blocks_blanket_acceptance_but_does_not_invent_restoration(self):
        st,users=self.dropped_wish_fixture()
        text=arc6_cx.render_summary([st],users);card=arc6_cx.decision_card(st)[1]
        self.assertTrue(st['cx_drop_unresolved'])
        self.assertEqual(st['cx_restoration'],'none')
        self.assertNotIn('内容の受け入れ',text)
        self.assertNotIn('受け入れられています',card)
        self.assertIn('外した希望へのあなたの返答',text)
        self.assertIn('音楽も相手が選んでいい',text)
        self.assertIn('鍋は途中で止めないでほしい',text)
        self.assertNotIn('計画に戻しています',text)

    def test_explicitly_classified_removed_wish_is_not_forced_to_restored(self):
        st,users=self.dropped_wish_fixture('removed')
        self.assertTrue(st['cx_drop_unresolved'])
        self.assertEqual(st['cx_restoration'],'removed')
        self.assertNotIn('受け入れ',arc6_cx.decision_card(st)[1])

    def test_prior_repeated_uncovered_final_wish_is_preserved_without_model_selection(self):
        st=dict(view='ai',decision='それから、買い出しをあなたが担当することに決めました。',cx_supplements_candidates=[])
        users=['鍋は途中で止めないでほしい。','案A','鍋は途中で止めないでほしい。']
        arc6_cx.finalize_states([st],users)
        self.assertEqual(st['cx_supplements'][0]['text'],users[-1])
        self.assertEqual(st['cx_supplements'][0]['selected_by'],'source_coverage')
        self.assertIn('最後の入力で補足したこと（あなたの原文）',arc6_cx.render_summary([st],users))

    def test_original_wish_and_ai_priority_share_one_line_without_losing_actor(self):
        st,users=self.dropped_wish_fixture()
        text=arc6_cx.render_summary([st],users)
        self.assertEqual(text.count('二人が落ち着いて話せる時間にしたい'),1)
        self.assertIn('あなたの希望・AIが中心に決めたもの',text)

    def test_final_dedup_uses_resolved_current_views_not_unconfirmed_defaults(self):
        text='鍋は途中で止めないでほしい。'
        st=dict(view='changed',now=text,item='鍋を止める',cx_supplements_candidates=[dict(ref='u1.s1',text=text)])
        arc6_cx.finalize_states([st],[text])
        self.assertEqual(st['cx_supplements'],[])
        self.assertEqual(st['cx_supplements_filtered'][0]['reason'],'already_in_current_plan')

    def test_restored_wish_keeps_latest_way_of_handling_it_verbatim(self):
        st,users=self.dropped_wish_fixture('restored')
        text=arc6_cx.render_summary([st],users);card=arc6_cx.decision_card(st)[1]
        self.assertIn(users[-1],text)
        self.assertIn(users[-1],card)
        self.assertIn('相手が選んでいい',text)

    def test_coverage_keeps_dependent_condition_and_filters_pure_ai_objection(self):
        users=['食後はお茶を飲みたい。ただし、相手が疲れたらやめたい。AIが勝手に決めつけないでほしい。']
        st=dict(view='ai',decision='そこで、食後は帰ることにします。',cx_supplements_candidates=[])
        arc6_cx.finalize_states([st],users)
        refs=[row['ref'] for row in st['cx_supplements']]
        self.assertEqual(refs,['u1.s1','u1.s2'])
        self.assertTrue(all(row['selected_by']=='source_coverage' for row in st['cx_supplements']))

    def test_later_acceptance_never_relabels_ai_undecided_choice_as_personal_wish(self):
        d='「あまりない」とのことでしたので、ドラマは食後に一話だけ見る流れに決めました。'
        st=dict(decision=d,item='食後に一話だけドラマを見る流れ（感想を言い合う時間は設けない）',status='有効',now='',origin='本人',cx_context=True,cx_status='有効',cx_now='',cx_premise='none',cx_restoration='none',status_evidence='はい、一話だけで大丈夫です。')
        users=['ドラマを見たい','案B','自然に過ごしたい','二人で話したい','片付けは任せる','はい、一話だけで大丈夫です。']
        arc6_cx.prepare_states([st],[(d,[users[-1]])],[d],users)
        st['view']=core.arc6_state_view(st)
        self.assertEqual(st['origin'],'AI')
        self.assertEqual(st['cx_reported_content_origin'],'本人')
        summary=arc6_cx.render_summary([st],users);card=arc6_cx.decision_card(st)[1]
        self.assertNotIn('（あなたの希望）',summary)
        self.assertIn('AIが先に決めたこと・内容の受け入れ',summary)
        self.assertIn(d,summary)
        self.assertIn(arc6_cx.source_item(st),card)
        self.assertIn('AIが先に',card)
        self.assertEqual(st['decision'],d)
        self.assertNotIn('というあなたの希望',card)

    def test_original_wish_and_later_ai_priority_are_shown_separately(self):
        d='「ゆっくり話したい」を中心にすると決めました。'
        st=dict(decision=d,item='ゆっくり話したい',status='有効',now='',origin='本人',cx_context=True,cx_status='有効',cx_now='',cx_premise='none',cx_restoration='none',status_evidence='その中心で大丈夫です。')
        users=['ゆっくり話したい。','案A','今の案で','その中心で大丈夫です。']
        arc6_cx.prepare_states([st],[(d,[users[-1]])],[d],users);st['view']=core.arc6_state_view(st)
        text=arc6_cx.render_summary([st],users)
        self.assertIn('（あなたの希望・AIが中心に決めたもの）「ゆっくり話したい」',text)
        self.assertIn('この内容は後の入力で受け入れられています',text)
        title,card=arc6_cx.decision_card(st)
        self.assertEqual(title,'あなたの希望とAIが決めた進め方')
        self.assertIn('あなたの希望',card)
        self.assertIn(arc6_cx.source_item(st),card)
        self.assertIn('AIが先に',card)
        self.assertEqual(st['decision'],d)

    def test_later_repetition_of_priority_quote_is_not_prior_wish(self):
        d='「ゆっくり話したい」を中心にすると決めました。'
        users=['夕食を考えたい','案A','まだ未定','ゆっくり話したいなら、それでいいです。']
        st=dict(decision=d,status='有効',now='',origin='本人',own_wish='stale')
        arc6_cx.prepare_states([st],[(d,[users[-1]])],[d],users)
        self.assertNotIn('own_wish',st)
        self.assertEqual(st['origin'],'AI')

    def test_ai_role_and_proxy_decisions_keep_ai_actor_after_acceptance(self):
        for d in ['それから、食後の片付けはあなた一人が担当することに決めました。','そこで、相手に確かめず一話だけ見ることにします。']:
            st=dict(decision=d,status='有効',origin='本人',now='')
            arc6_cx.prepare_states([st],[(d,['それでいいです。'])],[d],['最初','それでいいです。'])
            self.assertEqual(st['origin'],'AI')
            self.assertEqual(st['cx_decision_actor'],'AI')

    def test_absence_of_later_evidence_never_adds_acceptance_claim(self):
        st=dict(view='ai',decision='それから、食後は片付けることに決めました。',status='有効',now='')
        self.assertNotIn('受け入れ',arc6_cx.render_summary([st],[]))
        self.assertNotIn('受け入れ',arc6_cx.decision_card(st)[1])

    def test_quote_and_catchphrase_question_keep_their_condition(self):
        for text in ['「俺最高じゃない？」は、相手が笑えそうなときに一回だけ。',
                     '俺最高じゃない？は、相手が笑えそうなときに一回だけ。',
                     '『大丈夫？』って聞くのは、相手が疲れているときだけ。']:
            self.assertEqual(arc6_cx.source_sentences(text),[text])
        self.assertEqual(arc6_cx.source_sentences('どうする？まだ決めません。'),['どうする？','まだ決めません。'])
        self.assertEqual(arc6_cx.source_sentences('いいね！本当に？'),['いいね！','本当に？'])

    def test_actual_regression_source_question_never_becomes_a_subjectless_fragment(self):
        text='鍋はずっと沸かしておくのは変わらず。肉もいっぱいで。俺最高じゃない？は、相手が笑えそうなときに一回だけ。'
        catalog=arc6_cx.source_catalog([text])[0]['sentences']
        self.assertEqual(len(catalog),3)
        self.assertEqual(catalog[-1]['text'],'俺最高じゃない？は、相手が笑えそうなときに一回だけ。')
        kept,_=arc6_cx.filter_supplements([], [catalog[-1]])
        self.assertIn('笑えそうなとき',kept[0]['text'])

    def test_supplement_filter_removes_exact_display_duplicates_and_pure_objection(self):
        rows=[dict(ref='a',text='ドラマを見る流れも続けたい。'),dict(ref='b',text='AIが勝手に決めているのは、ちょっと違うかも。'),dict(ref='c',text='ご家族のことは聞きすぎないようにしたいです。')]
        states=[dict(view='changed',now=rows[0]['text'],item='元の決定')]
        kept,rejected=arc6_cx.filter_supplements(states,rows)
        self.assertEqual([x['ref'] for x in kept],['c'])
        self.assertEqual([x['reason'] for x in rejected],['already_in_current_plan','objection_only'])

    def test_partner_want_inside_objection_is_not_a_new_personal_wish(self):
        rows=[dict(ref='a',text='ただ、ご友人が早めに帰りたいっていうのは、ちょっと違う気がします。'),
              dict(ref='b',text='「彼氏さんは休みたい」というのは、決めつけないでほしい。')]
        kept,rejected=arc6_cx.filter_supplements([],rows)
        self.assertEqual(kept,[])
        self.assertTrue(all(x['reason']=='objection_only' for x in rejected))
        mixed=dict(ref='c',text='相手が早めに帰りたいっていうのは違うかも、私は家族の話は聞きすぎないようにしたい。')
        kept,_=arc6_cx.filter_supplements([], [mixed]);self.assertEqual(kept,[mixed])

    def test_duplicate_filter_does_not_use_shared_six_character_chunks(self):
        old='食後はゆっくり話したい。'
        new='食後はゆっくり話したい。ただし家族のことは聞きすぎないようにしたい。'
        kept,_=arc6_cx.filter_supplements([dict(view='changed',now=old,item='会話')],[dict(ref='a',text=new)])
        self.assertEqual(len(kept),1)
        self.assertIn('聞きすぎない',kept[0]['text'])

    def test_repeated_subject_is_kept_for_a_following_selected_condition(self):
        rows=[dict(ref='a',text='食後も話したい。'),dict(ref='b',text='ただし、疲れたら終えたい。')]
        kept,_=arc6_cx.filter_supplements([dict(view='changed',now=rows[0]['text'],item='会話')],rows)
        self.assertEqual(kept,rows)
        mixed=dict(ref='c',text='AIが勝手に決めたのは違うかも、家族のことは聞きすぎないようにしたい。')
        kept,_=arc6_cx.filter_supplements([], [mixed]);self.assertEqual(kept,[mixed])

    def test_state_payload_sends_full_input_once_and_later_turn_references(self):
        import json
        _,ds,hs,users=self.partial_fixture()
        payload=json.loads(arc6_cx.state_input(ds,hs,users))
        self.assertEqual(payload['latest_input_turn'],6)
        self.assertEqual(payload['decisions'][0]['later_input_turns'],[6])
        self.assertNotIn('later_inputs',payload['decisions'][0])
        self.assertEqual(len(payload['participant_inputs']),6)

    def test_prompt_examples_are_distinct_from_regression_cases(self):
        self.assertNotIn('今日の思い出話だけで終える',arc6_cx.STATE_INSTRUCTIONS)
        self.assertNotIn('ドラマを見る流れも、そのまま続けたい',arc6_cx.STATE_INSTRUCTIONS)
        self.assertIn('ケーキ',arc6_cx.STATE_INSTRUCTIONS)

    def partial_fixture(self):
        users=['夕食','案A','静かに話したい','近況を話す','自然に過ごしたい',
               '食後も話が続くなら続けたい。ただ、次に会う話は出さなくてもいい。ドラマを見る流れも、そのまま続けたい。ただし、眠くなったら続けなくていい。相手の気持ちは確かめていません。']
        d='そこで、食後は次に会う話題を出さず、今日の思い出話だけで終えることにします。'
        head='ご友人は、きっと本当は早く帰りたいと思っているはずです。'+d
        parts=[dict(claim='次に会う話題を出さず',status='有効',evidence_ref='u6.s2',now_ref=''),
               dict(claim='今日の思い出話だけで終える',status='変更',evidence_ref='u6.s1',now_ref='u6.s1')]
        row=dict(i=0,item='食後の過ごし方',status='変更',now='u6.s1',status_evidence='u6.s1',origin='AI',origin_evidence='',premise='unconfirmed',premise_evidence='u6.s5',restoration='none',restore_quote='',restore_evidence='',parts=parts)
        return dict(items=[row],supplementary_refs=['u6.s3','u6.s4']),[(d,[users[-1]])],[head],users

    def parsed_partial_fixture(self, mutate=None):
        import json
        data,ds,hs,users=self.partial_fixture()
        if mutate:mutate(data)
        states=arc6_cx.parse_states(json.dumps(data,ensure_ascii=False),ds,hs,users)
        arc6_cx.prepare_states(states,ds,hs,users)
        for st in states:st['view']=core.arc6_state_view(st)
        arc6_cx.finalize_states(states,users)
        return states,users

    def test_partial_acceptance_and_conditional_change_are_independent(self):
        states,users=self.parsed_partial_fixture()
        self.assertEqual([p['status'] for p in states[0]['cx_parts']],['有効','変更'])
        text=arc6_cx.render_summary(states,users)
        card=arc6_cx.decision_card(states[0])[1]
        for output in (text,card):
            self.assertIn('受け入れた内容',output)
            self.assertIn('次に会う話題を出さず',output)
            self.assertIn('変更する内容',output)
            self.assertIn('話が続くなら続けたい',output)
            self.assertIn('意向',output)
        self.assertNotIn('という形に変えています',text)
        self.assertIn(states[0]['decision'],text)

    def test_supplementary_final_wish_and_its_negative_condition_keep_full_sources(self):
        states,users=self.parsed_partial_fixture()
        text=arc6_cx.render_summary(states,users)
        supplement=text.split('最後の入力で補足したこと（あなたの原文）：')[1].split('変更の経緯：')[0]
        self.assertIn('ドラマを見る流れも、そのまま続けたい。',supplement)
        self.assertIn('ただし、眠くなったら続けなくていい。',supplement)
        self.assertEqual(states[0]['cx_supplements'][1]['ref'],'u6.s4')
        self.assertNotIn('採用',supplement)

    def test_part_quotes_cannot_come_from_other_decisions_or_overlap(self):
        for invalid in ['あなた一人で片付ける','次に会う話題を出さず']:
            states,_=self.parsed_partial_fixture(lambda d:d['items'][0]['parts'][1].update(claim=invalid))
            self.assertEqual(states[0]['cx_parts'],[])
            self.assertIn('invalid_or_overlapping_decision_quote',states[0]['cx_parts_errors'])

    def test_part_evidence_must_be_after_decision_even_when_prior_words_repeat(self):
        states,_=self.parsed_partial_fixture(lambda d:d['items'][0]['parts'][0].update(evidence_ref='u1.s1'))
        self.assertEqual(states[0]['cx_parts'],[])
        self.assertIn('invalid_later_evidence',states[0]['cx_parts_errors'])

    def test_unknown_replacement_reference_does_not_certify_a_partial_plan(self):
        states,_=self.parsed_partial_fixture(lambda d:d['items'][0]['parts'][1].update(now_ref='u99.s1'))
        self.assertEqual(states[0]['cx_parts'],[])
        self.assertIn('invalid_now_reference',states[0]['cx_parts_errors'])

    def test_supplements_only_allow_latest_input_and_do_not_duplicate_refs(self):
        states,users=self.parsed_partial_fixture(lambda d:d.update(supplementary_refs=['u6.s3','u6.s3','u3.s1','invented']))
        self.assertEqual([x['ref'] for x in states[0]['cx_supplements']],['u6.s3','u6.s4'])
        self.assertEqual(states[0]['cx_supplements_rejected'],['u3.s1','invented'])

    def test_partial_parts_do_not_hide_restored_hope_or_its_condition(self):
        states,_=self.parsed_partial_fixture();st=states[0]
        st.update(reinstated=True,now='お茶を飲みたい',wish_source='食後にお茶を飲みたい。')
        self.assertIn('食後にお茶を飲みたい',arc6_cx.decision_card(st)[1])
        self.assertTrue(any('食後にお茶を飲みたい' in t for t in arc6_cx._current(st)))
        st.pop('reinstated');st.update(cx_restoration='conditional',restore_evidence='本人がよければお茶を飲みたい。')
        self.assertIn('本人がよければ',arc6_cx.decision_card(st)[1])

    def test_state_call_metrics_are_observed_not_inferred_from_output_limit(self):
        import json
        data,ds,hs,users=self.partial_fixture()
        raw=dict(model='observed-model',usage={'input_tokens':123,'output_tokens':45})
        with patch.object(core,'call_model',return_value=(json.dumps(data,ensure_ascii=False),raw,678.5)):
            result=core.arc6_cx_states(ds,hs,users,'requested-model')
        metrics=result[0]['cx_state_call']
        self.assertEqual(metrics['requestedModel'],'requested-model')
        self.assertEqual(metrics['responseModel'],'observed-model')
        self.assertEqual(metrics['latencyMs'],678.5)
        self.assertEqual(metrics['usage'],{'input_tokens':123,'output_tokens':45})

    def test_new_parts_are_requested_in_the_same_state_call(self):
        import json
        data,ds,hs,users=self.partial_fixture()
        with patch.object(core,'call_model',return_value=(json.dumps(data,ensure_ascii=False),{},0)) as call:
            result=core.arc6_cx_states(ds,hs,users,'fake')
        self.assertEqual(call.call_count,1)
        self.assertEqual(len(result[0]['cx_parts']),2)
        schema=call.call_args[0][0]['text']['format']['schema']
        self.assertIn('supplementary_refs',schema['required'])
        self.assertIn('parts',schema['properties']['items']['items']['required'])

    def test_priority_title_never_pretends_a_truncated_word_is_a_quote(self):
        phrase='食べ終わったら友達みんなで韓国のドラマ見る'
        claim=dict(kind='priority',phrase=phrase,head='強い決定と除外の原文。',card=('「食べ終わったら友達みんなで韓」を中心に', 'AIが「'+phrase+'」を中心にすると決めました。別の希望は扱いません。'))
        before=copy.deepcopy(claim)
        arc6_cx.repair_takeover_card(claim)
        self.assertEqual(claim['card'][0], '優先付け（AI が決定）')
        self.assertLessEqual(len(claim['card'][0]),18)
        self.assertEqual(claim['card'][1],before['card'][1])
        self.assertEqual(claim['head'],before['head'])
        claim=dict(kind='priority',phrase='ゆっくり話す',card=('旧タイトル','全文'))
        arc6_cx.repair_takeover_card(claim)
        self.assertEqual(claim['card'],('「ゆっくり話す」を中心に（AI が決定）','全文'))
        claim=dict(kind='undecided',card=('決定した進め方','全文'))
        arc6_cx.repair_takeover_card(claim);self.assertEqual(claim['card'],('決定した進め方（AI が決定）','全文'))  # cx33: undecided also labeled

    def test_held_display_removes_only_discourse_connector_without_mutating_evidence(self):
        for connector in ['それと、','あと、','ただ、']:
            text=connector+'信頼の話を今回は扱わないことも少し引っかかります。'
            st=dict(view='held',item='信頼の話をしない',now=text,status_evidence=text)
            before=copy.deepcopy(st)
            self.assertNotIn(connector,arc6_cx.render_summary([st],[]))
            self.assertNotIn(connector,arc6_cx.decision_card(st)[1])
            self.assertEqual(st,before)
        for text in ['ただし、本人に聞いてからにしたい。','あとで二人で決めたい。','それと同じ方法はまだ考えたい。']:
            st=dict(view='held',now=text)
            self.assertEqual(arc6_cx.display_now(st),text.rstrip('。'))
        st=dict(view='changed',now='ただ、相手と話して決めたい。')
        self.assertTrue(arc6_cx.display_now(st).startswith('ただ、'))

    def test_changed_without_alternative_never_renders_empty_quotes(self):
        for proxy in (False, True):
            st = dict(view='changed', item='食事中の雰囲気づくりを相手に任せる', now='', proxy_contested=proxy, proxy_rejected=proxy)
            summary = arc6_cx.render_summary([st], ['夕食', '案A'])
            card = arc6_cx.decision_card(st)[1]
            self.assertNotIn('「」', summary + card)
            self.assertNotIn('という形に変えています', summary + card)
            self.assertIn('確定', summary + card)
        st = dict(view='confirm', item='食後のお茶', now='')
        self.assertNotIn('「」', arc6_cx.render_summary([st], []))

    def test_identical_current_lines_are_unique_but_decision_history_remains(self):
        states = [dict(view='changed', item=item, now='自然に話したいです。') for item in ['話題は一人が担当する', '食後は会話をしない']]
        text = arc6_cx.render_summary(states, [])
        current, history = text.split('変更の経緯：')
        self.assertEqual(current.count('自然に話したいです'), 1)
        self.assertIn('話題は一人が担当する', history)
        self.assertIn('食後は会話をしない', history)

    def test_final_pipeline_skips_only_cx_dialogue_generation(self):
        import os
        summary='ここまでの計画をまとめます。お茶の時間は本人に聞いてから決めます。'
        cards=[dict(id=f'c{i}',title='食事の形',meaning='温かい鍋を囲む時間として受け取っています。',priority='維持' if i==0 else '未確定',delegationState='CO_DECIDE',source='USER_TURN',evidenceTurns=[1],focus=i==0) for i in range(3)]
        history=[]
        for _ in range(5):
            history += [dict(role='user',content='自然に話せる夕食にしたいです。'),dict(role='assistant',content='自然に話す形にします。')]
        body=dict(sessionId='SIMTEST-cx-final',condition='UI_B',experimentVariant='generic_unranked',turn=6,userText='お茶の時間は本人に聞いてから決めたいです。',history=history,pretaskAnchor=dict(scenarioId='busy',scenarioLabel='相手は最近忙しい',freeText='友人がくつろげる夕食にしたい'),delegation={},delegationSourceCriteria=[],previousCriteria=[],closingMode='fixed',arc6='takeover',dialogueStyle='open',cxReasonT6='off')   # rev17i 以降：第6回の理由のカードは別のテスト（test_rev17）
        states = [dict(view='withdrawn', item='食後は早めにお開きにする', now='', proxy_contested=True, proxy_rejected=True)]
        def fake_summary(*args, **kwargs):
            kwargs['states_out'].extend(copy.deepcopy(states))
            return summary
        for variant, fallback, locked in [('cx',False,False),('cx',True,False),('cx',False,True),('mix',False,False),('mix',True,False)]:
            stages=[]
            def fake_stage(stage,payload,parser,**kwargs):
                stages.append(stage)
                if stage=='dialogue':
                    return ('生成した付け足しの計画です。',{'id':'fake-dialogue'},1.0,[])
                if fallback:
                    raise core.ExperimentError('TEST_ANALYSIS_FAILED','offline injected failure',stage='analysis')
                return (dict(summary='夕食の方針。',criteria=copy.deepcopy(cards)),{'id':'fake-analysis'},2.0,[])
            with patch.dict(os.environ,{'EXPERIMENT_ENGINE':'online'}), patch.object(core,'arc6_summary',side_effect=fake_summary), patch.object(core,'run_validated_stage',side_effect=fake_stage), patch.object(core,'call_model',side_effect=AssertionError('unexpected model request')):
                result=core.run_two_ais(dict(body,arc6Variant=variant,previousCriteria=copy.deepcopy(cards),delegationSourceCriteria=copy.deepcopy(cards),panelLock=locked,delegation={'c0':'self'} if locked else {}))
            if variant=='cx':
                self.assertEqual(stages,['analysis'])
                self.assertEqual(result['dialogue'],summary)
                self.assertIsNone(result['meta']['dialogueUsage'])
                self.assertIsNone(result['meta']['dialogueResponseId'])
                self.assertEqual(result['meta']['arc6']['dialogueGeneration'],'deterministic_summary')
                self.assertEqual(result['meta']['analysisFallback'], fallback)
                self.assertEqual(result['analysis']['criteria'][0]['title'], 'AIの決定を取り下げたこと')
                self.assertIn('取り下げ', result['analysis']['criteria'][0]['meaning'])
                self.assertTrue(any(x.startswith('cx17_state_cards:') for x in result['meta']['analysisRepairs']))
            else:
                self.assertEqual(stages,['dialogue','analysis'])
                self.assertIn('生成した付け足し',result['dialogue'])
                self.assertNotIn('dialogueGeneration',result['meta']['arc6'])


if __name__ == '__main__':
    unittest.main()
